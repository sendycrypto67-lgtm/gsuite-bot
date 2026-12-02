"""Tests for restock-triggered retry of failed paid orders (Sendy, 2 Des 2026).
Mock-based, no RDP, no network, no Telegram. Run: python3 test_retry_on_restock.py

Spec (approved 2 Des 2026 20:22 WIB): when the bot detects stock coming
back (effective stock 0 -> >0 for a tracked product), it immediately
retries all failed PAID orders for that product, instead of waiting for
the next 15-minute timer tick. Max delay becomes ~3 minutes (the stock
sync interval), not 15 minutes.
- Trigger is the restock TRANSITION only: one episode = one dispatch,
  later syncs with no transition do not retry again.
- An order whose normal count already reached AUTO_RETRY_MAX (5x) still
  gets ONE restock attempt; if that fails again, the admin "already
  exhausted" message is sent at most once per order, and the order goes
  back to the normal timer (which skips it, count already at max).
- failed_stock (old data, before the S2 park behaviour) is parked to
  awaiting_admin + auto_paid and queued to the fulfill worker.
- Unpaid orders, non-retryable errors, and products still at 0 are
  never retried. Admin messages, broadcasts, debounce, prices and the
  normal 5x timer are unchanged.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

# Section A stubs retry_failed_order with a lambda; section B needs the
# real function back, so keep a reference before stubbing.
_REAL_RETRY_FAILED_ORDER = b.retry_failed_order

PASS = []
FAIL = []


def check(name, cond, extra=""):
    if cond:
        PASS.append(name)
        print("PASS %s" % name)
    else:
        FAIL.append(name)
        print("FAIL %s %s" % (name, extra))


def paid_failed(oid, product="regular_1d", count=0, err="http_502",
                status="failed_api", karuhun_amount=2010):
    o = {"order_id": oid, "status": status, "product": product,
         "product_name": "GSuite Regular 1 Hari", "quantity": 10,
         "modal_total": 1500, "karuhun_amount": karuhun_amount,
         "karuhun_transaction_id": "TX-%s" % oid,
         "buyer_username": "darkexxxs", "buyer_chat_id": 6652444871,
         "api_error": err, "auto_retry_count": count, "daily_no": 8,
         "tipe": "acak", "req_password": None, "_v": 1}
    if karuhun_amount is None:
        o.pop("karuhun_amount")
        o.pop("karuhun_transaction_id")
    return o


# ================= A. retry_failed_orders_on_restock: selection ==============
store_a = {}
retry_calls = []
queue_calls = []


def _load_a():
    return [dict(o) for o in store_a.values()]


def _save_a(order):
    store_a[order["order_id"]] = dict(order)


b.load_orders = _load_a
b.save_one_order = _save_a
b.retry_failed_order = lambda oid, restock=False: retry_calls.append((oid, restock)) or True
b._queue_fulfill = lambda oid, src: queue_calls.append((oid, src)) or True


def reset_a(orders):
    store_a.clear()
    for o in orders:
        store_a[o["order_id"]] = dict(o)
    retry_calls.clear()
    queue_calls.clear()


# A1: failed_api paid, restocked product -> retried with restock=True.
reset_a([paid_failed("O1", count=0)])
check("restock: failed_api paid restocked -> retry restock=True",
      b.retry_failed_orders_on_restock(["regular_1d"]) == 1
      and retry_calls == [("O1", True)], repr(retry_calls))

# A2: failed_api paid, count already 5 (exhausted) -> still retried once.
reset_a([paid_failed("O2", count=5)])
check("restock: exhausted (5x) failed_api still gets one restock try",
      b.retry_failed_orders_on_restock(["regular_1d"]) == 1
      and retry_calls == [("O2", True)], repr(retry_calls))

# A3: product still at 0 -> not retried.
reset_a([paid_failed("O3", product="regular_3d", count=0)])
check("restock: product still 0 not retried",
      b.retry_failed_orders_on_restock(["regular_1d"]) == 0
      and retry_calls == [], repr(retry_calls))

# A4: unpaid failed_api -> not retried.
reset_a([paid_failed("O4", karuhun_amount=None)])
check("restock: unpaid failed_api not retried",
      b.retry_failed_orders_on_restock(["regular_1d"]) == 0
      and retry_calls == [], repr(retry_calls))

# A5: non-retryable error -> not retried.
reset_a([paid_failed("O5", err="out_of_stock")])
check("restock: non-retryable error not retried",
      b.retry_failed_orders_on_restock(["regular_1d"]) == 0
      and retry_calls == [], repr(retry_calls))

# A6: failed_stock paid -> parked to awaiting_admin + queued to worker.
reset_a([paid_failed("O6", status="failed_stock")])
check("restock: failed_stock paid parked + queued, no direct retry",
      b.retry_failed_orders_on_restock(["regular_1d"]) == 1
      and retry_calls == []
      and queue_calls == [("O6", "karuhun")]
      and store_a["O6"]["status"] == "awaiting_admin"
      and store_a["O6"]["auto_paid"] is True
      and store_a["O6"]["stock_waiting"] is True,
      repr((retry_calls, queue_calls, store_a.get("O6"))))

# A7: failed_stock unpaid -> untouched.
reset_a([paid_failed("O7", status="failed_stock", karuhun_amount=None)])
check("restock: failed_stock unpaid untouched",
      b.retry_failed_orders_on_restock(["regular_1d"]) == 0
      and queue_calls == []
      and store_a["O7"]["status"] == "failed_stock",
      repr((queue_calls, store_a.get("O7"))))

# A8: done / cancelled paid orders -> untouched.
reset_a([paid_failed("O8", status="done"), paid_failed("O9", status="cancelled")])
check("restock: done/cancelled untouched",
      b.retry_failed_orders_on_restock(["regular_1d"]) == 0
      and retry_calls == [] and queue_calls == [], repr((retry_calls, queue_calls)))

# A9: empty restocked list -> 0, no calls.
reset_a([paid_failed("O10", count=0)])
check("restock: empty restocked list -> 0",
      b.retry_failed_orders_on_restock([]) == 0 and retry_calls == [])

# A10: two failed paid orders for the same restocked product -> both.
reset_a([paid_failed("O11", count=1), paid_failed("O12", count=5)])
check("restock: two failed paid orders both retried",
      b.retry_failed_orders_on_restock(["regular_1d"]) == 2
      and retry_calls == [("O11", True), ("O12", True)], repr(retry_calls))

# A11: failed_stock with delivery_parked -> untouched (accounts exist).
_o11 = paid_failed("O13", status="failed_stock")
_o11["delivery_parked"] = True
reset_a([_o11])
check("restock: delivery_parked failed_stock untouched",
      b.retry_failed_orders_on_restock(["regular_1d"]) == 0
      and queue_calls == []
      and store_a["O13"]["status"] == "failed_stock",
      repr((queue_calls, store_a.get("O13"))))

# ================= B. retry_failed_order restock gate (real fn) =============
store_b = {}
admin_b = []
mm_calls = []
mm_mode = {"mode": "ok"}


def _load_b():
    return [dict(o) for o in store_b.values()]


def _save_b(order):
    store_b[order["order_id"]] = dict(order)


b.retry_failed_order = _REAL_RETRY_FAILED_ORDER
b.load_orders = _load_b
b.save_one_order = _save_b
b.mm_get_account = lambda: {"ok": True, "json": {"data": {"balance": 100000}}}
b.get_products = lambda force=False: [
    {"id": "regular_1d", "name": "Regular 1 Hari", "available": True,
     "stock": 500, "raw_stock": 500, "price_per_account": 150}]
b.send_message = lambda cid, text, **kw: admin_b.append(text) or {"ok": True, "result": {"message_id": 1}}
b.deliver_accounts = lambda order: True
b.fade_order_admin_msgs = lambda order: None
b._find_unclaimed_mm_order = lambda order, orders: None
# Poll trx tersimpan: order yang sudah pernah dicoba menyimpan trx_id
# order MM yang gagal; polling sungguhan akan kena jaringan dan
# mengulang 15x20 detik. Di tes, trx gagal langsung dilaporkan gagal
# supaya percobaan berikut melepasnya dan membuat order baru.
b._poll_mm_order_once = lambda trx: ("failed", {"status": "failed", "trx_id": trx})


def _mm_create(*a, **k):
    mm_calls.append((a, k))
    if mm_mode["mode"] == "ok":
        return {"ok": True, "json": {"data": {
            "status": "success", "trx_id": "RS-TEST1",
            "accounts": ["a%d@test.com:pw" % i for i in range(10)],
            "accounts_created": 10, "bonus_accounts": 0,
            "password": "pw", "domain": "test.com",
            "expires_at": "2026-12-03", "charged": 1500, "refunded": 0}}}
    return {"ok": True, "json": {"data": {
        "status": "failed", "trx_id": "RS-FAIL%d" % len(mm_calls),
        "error": {"code": "provision_incomplete",
                  "message": "10 dari 10 akun tidak berhasil dibuat"}}}}


b.mm_create_order = _mm_create


def reset_b(order, mode="ok"):
    store_b.clear()
    store_b[order["order_id"]] = dict(order)
    admin_b.clear()
    mm_calls.clear()
    mm_mode["mode"] = mode


def exhausted_msgs():
    return [t for t in admin_b if t.startswith("⛔ Auto-retry order")]


# B1: exhausted (5x) + restock=True -> succeeds, count 6, restock wording.
reset_b(paid_failed("R1", count=5), mode="ok")
check("gate: exhausted + restock=True succeeds",
      b.retry_failed_order("R1", restock=True) is True
      and store_b["R1"]["status"] == "done"
      and store_b["R1"]["auto_retry_count"] == 6
      and store_b["R1"]["trx_id"] == "RS-TEST1",
      repr(store_b.get("R1")))
check("gate: exhausted restock msg says restock, not 'ke-6 dari 5'",
      any("Retry restock" in t for t in admin_b)
      and not any("percobaan ke-6 dari 5" in t for t in admin_b),
      repr(admin_b))

# B2: exhausted + restock=False (normal timer) -> refused, nothing spent.
reset_b(paid_failed("R2", count=5), mode="ok")
check("gate: exhausted + restock=False refuses, no MM call",
      b.retry_failed_order("R2") is False
      and store_b["R2"]["status"] == "failed_api"
      and store_b["R2"]["auto_retry_count"] == 5
      and mm_calls == [], repr((store_b.get("R2"), mm_calls)))

# B3: count 2 + restock=True -> succeeds, count 3, normal numbering kept.
reset_b(paid_failed("R3", count=2), mode="ok")
check("gate: count 2 + restock succeeds, count 3",
      b.retry_failed_order("R3", restock=True) is True
      and store_b["R3"]["auto_retry_count"] == 3
      and store_b["R3"]["status"] == "done",
      repr(store_b.get("R3")))
check("gate: count 2 restock keeps normal 'percobaan ke-3 dari 5' msg",
      any("percobaan ke-3 dari 5" in t for t in admin_b), repr(admin_b))

# B4: failing restock attempt on exhausted order -> exhausted msg once only.
reset_b(paid_failed("R4", count=5), mode="fail")
check("gate: failing restock attempt returns False, stays failed_api",
      b.retry_failed_order("R4", restock=True) is False
      and store_b["R4"]["status"] == "failed_api"
      and store_b["R4"]["auto_retry_count"] == 6,
      repr(store_b.get("R4")))
check("gate: exhausted msg sent on first failing restock",
      len(exhausted_msgs()) == 1, repr(exhausted_msgs()))
check("gate: second failing restock does not resend exhausted msg",
      b.retry_failed_order("R4", restock=True) is False
      and store_b["R4"]["auto_retry_count"] == 7
      and len(exhausted_msgs()) == 1, repr(exhausted_msgs()))

# ================= C. sync_stock_once dispatches restock retry ==============
admin_c = []
empty_c = []
ready_c = []
retry_c = []
store_c = {}


def prod(pid, name, eff, raw, avail=True):
    return {"id": pid, "name": name, "stock": eff, "raw_stock": raw,
            "available": avail, "price_per_account": 150}


def snap_entry(pid, name, eff, raw, avail=True):
    return {"stock": raw, "eff_stock": eff, "available": avail, "name": name}


CATALOG = {"regular_1d": "Regular 1 Hari", "regular_3d": "Regular 3 Hari",
           "regular_7d": "Regular 7 Hari", "hotmail": "Hotmail"}
CATALOG_RAW = {"regular_1d": 500, "regular_3d": 0, "regular_7d": 0, "hotmail": 275}
CATALOG_EFF = {"regular_1d": 400, "regular_3d": 0, "regular_7d": 0, "hotmail": 200}
_products_c = {}


def set_products_c(eff_map, avail_map=None, raw_map=None):
    _products_c.clear()
    for pid, name in CATALOG.items():
        eff = eff_map.get(pid, CATALOG_EFF[pid])
        raw = (raw_map or {}).get(pid, CATALOG_RAW[pid])
        avail = (avail_map or {}).get(pid, True)
        _products_c[pid] = prod(pid, name, eff, raw, avail)


def set_prev_c(eff_map, avail_map=None, raw_map=None):
    store_c.clear()
    for pid, name in CATALOG.items():
        eff = eff_map.get(pid, CATALOG_EFF[pid])
        raw = (raw_map or {}).get(pid, CATALOG_RAW[pid])
        avail = (avail_map or {}).get(pid, True)
        store_c[pid] = snap_entry(pid, name, eff, raw, avail)


b.refresh_balance_snapshot = lambda: 62500
b.get_products = lambda force=False: [dict(p) for p in _products_c.values()]
b.load_stock_snapshot = lambda: dict(store_c)
b.save_stock_snapshot = lambda s: (store_c.clear(), store_c.update(s))
b.send_message = lambda cid, text, **kw: admin_c.append(text) or {"ok": True}
b.broadcast_stock_empty = lambda names: empty_c.append(list(names)) or (1, 0)
b.broadcast_stock_ready = lambda products: ready_c.append(True) or (1, 0)
b.retry_failed_orders_on_restock = lambda pids: retry_c.append(list(pids)) or 1


def reset_c(first_sync=False, enabled=True):
    admin_c.clear()
    empty_c.clear()
    ready_c.clear()
    retry_c.clear()
    b._FIRST_SYNC = first_sync
    b._LAST_STOCK_EMPTY_BROADCAST_AT[0] = 0
    b._LAST_RESTOCK_BROADCAST_AT[0] = 0
    b._RESTOCK_RETRY_ENABLED[0] = enabled


def wait_dispatch():
    time.sleep(0.5)


# C1: restock 0 -> >0 dispatches retry once, ready broadcast still fires.
reset_c()
set_prev_c({"regular_1d": 0}, raw_map={"regular_1d": 0})
set_products_c({"regular_1d": 100}, raw_map={"regular_1d": 500})
b.sync_stock_once()
wait_dispatch()
check("sync: restock dispatches retry once for regular_1d",
      retry_c == [["regular_1d"]], repr(retry_c))
check("sync: restock still fires ready broadcast",
      len(ready_c) == 1, repr(ready_c))

# C2: next sync with no transition does not dispatch again.
set_prev_c({"regular_1d": 100}, raw_map={"regular_1d": 500})
set_products_c({"regular_1d": 100}, raw_map={"regular_1d": 500})
b.sync_stock_once()
wait_dispatch()
check("sync: no transition -> no second dispatch",
      retry_c == [["regular_1d"]], repr(retry_c))

# C3: stock still 0 -> no dispatch.
reset_c()
set_prev_c({"regular_1d": 0}, raw_map={"regular_1d": 0})
set_products_c({"regular_1d": 0}, raw_map={"regular_1d": 0})
b.sync_stock_once()
wait_dispatch()
check("sync: still 0 -> no dispatch", retry_c == [], repr(retry_c))

# C4: flag off -> restock does not dispatch (test safety guard).
reset_c(enabled=False)
set_prev_c({"regular_1d": 0}, raw_map={"regular_1d": 0})
set_products_c({"regular_1d": 100}, raw_map={"regular_1d": 500})
b.sync_stock_once()
wait_dispatch()
check("sync: flag off -> no dispatch", retry_c == [], repr(retry_c))
check("sync: flag off does not break ready broadcast",
      len(ready_c) == 1, repr(ready_c))

# C5: restock of another tracked product dispatches for that product.
reset_c()
set_prev_c({"regular_3d": 0}, raw_map={"regular_3d": 0})
set_products_c({"regular_3d": 100}, raw_map={"regular_3d": 500})
b.sync_stock_once()
wait_dispatch()
check("sync: restock regular_3d dispatches for regular_3d",
      retry_c == [["regular_3d"]], repr(retry_c))

# C6: first sync after restart still dispatches retry (fulfillment, not
# a buyer broadcast), while ready broadcast stays suppressed.
reset_c(first_sync=True)
set_prev_c({"regular_1d": 0}, raw_map={"regular_1d": 0})
set_products_c({"regular_1d": 100}, raw_map={"regular_1d": 500})
b.sync_stock_once()
wait_dispatch()
check("sync: first sync still dispatches retry (recovery after restart)",
      retry_c == [["regular_1d"]], repr(retry_c))
check("sync: first sync still suppresses ready broadcast",
      ready_c == [], repr(ready_c))

b._RESTOCK_RETRY_ENABLED[0] = False

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
