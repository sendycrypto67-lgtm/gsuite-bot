"""Tests for restock-triggered credit sweep of failed paid orders
(Sendy, 2 Des 2026 23:09 WIB: "tidak ada retry lagi").
Mock-based, no RDP, no network, no Telegram. Run: python3 test_retry_on_restock.py

Spec (was: restock-triggered retry, approved 2 Des 2026 20:22 WIB;
CHANGED 2 Des 2026 23:09 WIB): when the bot detects stock coming
back (effective stock 0 -> >0 for a tracked product), it immediately
SWEEPS all failed PAID orders for that product — but the sweep now
CREDITS the money to the buyer's wallet and closes the order, it does
NOT create a new MM order. Same for the old 15-minute timer loop:
it is now a credit sweep, not a retry loop.
- Trigger is the restock TRANSITION only: one episode = one dispatch,
  later syncs with no transition do not sweep again.
- An order whose old retry count already reached 5x is
  still swept (count is ignored now; there is no retry left to count).
- failed_stock orders are resolved the same way (credit + close), not
  parked to awaiting_admin.
- Unpaid orders and products still at 0 are never swept. Admin
  messages, broadcasts, debounce and prices are unchanged.
- A failed order whose MM trx is still "processing" is polled until
  terminal (that is waiting, not retry): success -> accounts sent,
  failed -> wallet credited. An order with no trx and no matching MM
  order is credited right away.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

# Broadcast massal sekarang antre di thread latar (12 Des 2026); di tes
# ini antrean dijalankan sinkron supaya asersi lama tetap memeriksa
# hasil akhir yang sama. Perilaku antrean aslinya dites di
# test_broadcast_background.py.
b.enqueue_broadcast = lambda label, fn=None, job=None: fn() or True
# Audit mendalam 7 Des 2026, area 5: pin file data ke /tmp supaya
# tes tidak pernah menyentuh file data asli di folder repo.
b.REFERRALS_FILE = "/tmp/test_retry_on_restock_referrals.json"
# Perawatan 10 Des 2026: timer debounce broadcast restock kini
# disimpan ke file tiap kali terkirim — pin ke /tmp juga.
b.RESTOCK_BROADCAST_STATE_FILE = "/tmp/test_retry_on_restock_state.json"
# Pantauan satu kali Pre-Order selesai di-pin sudah terkirim (lihat
# test_preorder_done_broadcast.py).
b.PREORDER_DONE_BROADCAST_STATE_FILE = "/tmp/test_retry_on_restock_preorder_done_state.json"
b._save_json(b.PREORDER_DONE_BROADCAST_STATE_FILE, {"armed": False, "sent": True})

# Section A stubs credit_failed_order / _resolve_failed_paid_order with
# lambdas; section B needs the real functions back, so keep references
# before stubbing.
_REAL_CREDIT_FAILED_ORDER = b.credit_failed_order
_REAL_RESOLVE_FAILED_PAID_ORDER = b._resolve_failed_paid_order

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
    else:
        # Order berbayar Karuhun: poll menandai auto_paid saat
        # pembayaran terdeteksi. Tanpa ini gerbang kredit (audit
        # mendalam 7 Des 2026, F6) menolak mengkredit order ini.
        o["auto_paid"] = True
    return o


# ================= A. credit_failed_orders_on_restock: selection ==============
# (nama fungsi dipertahankan; kini sapuan kredit, bukan retry)
store_a = {}
retry_calls = []
resolve_calls = []
queue_calls = []


def _load_a():
    return [dict(o) for o in store_a.values()]


def _save_a(order):
    store_a[order["order_id"]] = dict(order)


b.load_orders = _load_a
b.save_one_order = _save_a
b.credit_failed_order = lambda oid, restock=False: retry_calls.append((oid, restock)) or True
b._resolve_failed_paid_order = lambda o: resolve_calls.append(o["order_id"]) or True
b._queue_fulfill = lambda oid, src: queue_calls.append((oid, src)) or True


def reset_a(orders):
    store_a.clear()
    for o in orders:
        store_a[o["order_id"]] = dict(o)
    retry_calls.clear()
    resolve_calls.clear()
    queue_calls.clear()


# A1: failed_api paid, restocked product -> swept with restock=True.
reset_a([paid_failed("O1", count=0)])
check("restock: failed_api paid restocked -> sweep restock=True",
      b.credit_failed_orders_on_restock(["regular_1d"]) == 1
      and retry_calls == [("O1", True)], repr(retry_calls))

# A2: failed_api paid, count already 5 (exhausted) -> still swept
# (count is ignored now; there is no retry left to count).
reset_a([paid_failed("O2", count=5)])
check("restock: exhausted (5x) failed_api still swept once",
      b.credit_failed_orders_on_restock(["regular_1d"]) == 1
      and retry_calls == [("O2", True)], repr(retry_calls))

# A3: product still at 0 -> not swept.
reset_a([paid_failed("O3", product="regular_3d", count=0)])
check("restock: product still 0 not swept",
      b.credit_failed_orders_on_restock(["regular_1d"]) == 0
      and retry_calls == [], repr(retry_calls))

# A4: unpaid failed_api -> not swept.
reset_a([paid_failed("O4", karuhun_amount=None)])
check("restock: unpaid failed_api not swept",
      b.credit_failed_orders_on_restock(["regular_1d"]) == 0
      and retry_calls == [], repr(retry_calls))

# A5: non-retryable error -> still resolved (credited), not skipped.
reset_a([paid_failed("O5", err="out_of_stock")])
check("restock: non-retryable error still swept (credited)",
      b.credit_failed_orders_on_restock(["regular_1d"]) == 1
      and retry_calls == [("O5", True)], repr(retry_calls))

# A6: failed_stock paid -> resolved via _resolve (credit + close),
# no direct retry, no queue to worker.
reset_a([paid_failed("O6", status="failed_stock")])
check("restock: failed_stock paid resolved, no queue",
      b.credit_failed_orders_on_restock(["regular_1d"]) == 1
      and retry_calls == []
      and resolve_calls == ["O6"]
      and queue_calls == [],
      repr((retry_calls, resolve_calls, queue_calls)))

# A7: failed_stock unpaid -> untouched.
reset_a([paid_failed("O7", status="failed_stock", karuhun_amount=None)])
check("restock: failed_stock unpaid untouched",
      b.credit_failed_orders_on_restock(["regular_1d"]) == 0
      and resolve_calls == [] and queue_calls == []
      and store_a["O7"]["status"] == "failed_stock",
      repr((resolve_calls, queue_calls, store_a.get("O7"))))

# A8: done / cancelled paid orders -> untouched.
reset_a([paid_failed("O8", status="done"), paid_failed("O9", status="cancelled")])
check("restock: done/cancelled untouched",
      b.credit_failed_orders_on_restock(["regular_1d"]) == 0
      and retry_calls == [] and resolve_calls == [] and queue_calls == [],
      repr((retry_calls, resolve_calls, queue_calls)))

# A9: empty restocked list -> 0, no calls.
reset_a([paid_failed("O10", count=0)])
check("restock: empty restocked list -> 0",
      b.credit_failed_orders_on_restock([]) == 0 and retry_calls == [])

# A10: two failed paid orders for the same restocked product -> both.
reset_a([paid_failed("O11", count=1), paid_failed("O12", count=5)])
check("restock: two failed paid orders both swept",
      b.credit_failed_orders_on_restock(["regular_1d"]) == 2
      and retry_calls == [("O11", True), ("O12", True)], repr(retry_calls))

# A11: failed_stock with delivery_parked -> untouched (accounts exist).
_o11 = paid_failed("O13", status="failed_stock")
_o11["delivery_parked"] = True
reset_a([_o11])
check("restock: delivery_parked failed_stock untouched",
      b.credit_failed_orders_on_restock(["regular_1d"]) == 0
      and resolve_calls == [] and queue_calls == []
      and store_a["O13"]["status"] == "failed_stock",
      repr((resolve_calls, queue_calls, store_a.get("O13"))))

# ================= B. credit_failed_order is now a credit sweep (real fn) ===
# (nama fungsi dipertahankan; TIDAK ADA lagi order MM baru di sini)
store_b = {}
admin_b = []
mm_calls = []
TMP_BAL_B = "/tmp/test_restock_balances.json"
if os.path.exists(TMP_BAL_B):
    os.remove(TMP_BAL_B)
b.USER_BALANCES_FILE = TMP_BAL_B


def _load_b():
    return [dict(o) for o in store_b.values()]


def _save_b(order):
    store_b[order["order_id"]] = dict(order)


b.credit_failed_order = _REAL_CREDIT_FAILED_ORDER
b._resolve_failed_paid_order = _REAL_RESOLVE_FAILED_PAID_ORDER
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
# Poll trx tersimpan: default gagal (order MM memang gagal).
b._poll_mm_order_once = lambda trx: ("failed", {
    "status": "failed", "trx_id": trx,
    "error": {"code": "provision_incomplete", "message": "0/10"}})
# mm_create_order TIDAK BOLEH dipanggil lagi oleh jalur ini.
b.mm_create_order = lambda *a, **k: mm_calls.append((a, k)) or {
    "ok": True, "json": {"data": {"status": "success", "trx_id": "RS-NEVER"}}}


def reset_b(order):
    store_b.clear()
    store_b[order["order_id"]] = dict(order)
    admin_b.clear()
    mm_calls.clear()
    if os.path.exists(TMP_BAL_B):
        os.remove(TMP_BAL_B)


# B1: QRIS failed_api, no trx, no unclaimed MM -> wallet credited
# karuhun_amount, status refunded, NO mm_create call.
reset_b(paid_failed("R1", count=5))
check("sweep: QRIS failed no-trx -> credited 2010, refunded, no MM create",
      b.credit_failed_order("R1", restock=True) is True
      and store_b["R1"]["status"] == "refunded"
      and b.get_user_balance(6652444871) == 2010
      and mm_calls == []
      and any("masuk ke dompet kamu" in t for t in admin_b),
      repr((store_b.get("R1"), b.get_user_balance(6652444871), mm_calls)))

# B2: balance order failed_api -> refund of amount debited (2005).
_o2 = paid_failed("R2", count=2)
_o2["paid_via_balance"] = True
_o2["balance_paid"] = 2005
reset_b(_o2)
check("sweep: balance failed_api -> refunded 2005 to wallet",
      b.credit_failed_order("R2") is True
      and store_b["R2"]["status"] == "refunded"
      and b.get_user_balance(6652444871) == 2005
      and mm_calls == [], repr(store_b.get("R2")))

# B3: trx polls "failed" -> credited, no new MM order.
_o3 = paid_failed("R3", count=1)
_o3["trx_id"] = "RS-B3"
reset_b(_o3)
check("sweep: trx poll failed -> credited, no MM create",
      b.credit_failed_order("R3") is True
      and store_b["R3"]["status"] == "refunded"
      and b.get_user_balance(6652444871) == 2010
      and mm_calls == [], repr(store_b.get("R3")))

# B4: trx polls "done" -> accounts delivered, NO credit.
b._poll_mm_order_once = lambda trx: ("done", {
    "status": "success", "trx_id": trx,
    "accounts": ["a%d@test.com:pw" % i for i in range(10)],
    "accounts_created": 10, "bonus_accounts": 0, "password": "pw",
    "domain": "test.com", "expires_at": "2026-12-03",
    "charged": 1500, "refunded": 0})
_o4 = paid_failed("R4", count=0)
_o4["trx_id"] = "RS-B4"
reset_b(_o4)
check("sweep: trx poll done -> delivered, no credit",
      b.credit_failed_order("R4") is True
      and store_b["R4"]["status"] == "done"
      and b.get_user_balance(6652444871) == 0
      and mm_calls == []
      and any("PESANAN API BERHASIL" in t for t in admin_b),
      repr((store_b.get("R4"), b.get_user_balance(6652444871))))

# B5: trx still "processing" -> False, no credit, stays failed_api.
# (sleep di-stub supaya tes tidak menunggu 15x20 detik.)
_orig_sleep = time.sleep
time.sleep = lambda s: None
try:
    b._poll_mm_order_once = lambda trx: ("processing", {"status": "processing"})
    _o5 = paid_failed("R5", count=0)
    _o5["trx_id"] = "RS-B5"
    reset_b(_o5)
    check("sweep: trx still processing -> False, no credit, stays failed_api",
          b.credit_failed_order("R5") is False
          and store_b["R5"]["status"] == "failed_api"
          and b.get_user_balance(6652444871) == 0
          and mm_calls == [], repr(store_b.get("R5")))
finally:
    time.sleep = _orig_sleep

# B6: unpaid failed_api -> untouched (returns False, no credit).
b._poll_mm_order_once = lambda trx: ("failed", {
    "status": "failed", "trx_id": trx,
    "error": {"code": "provision_incomplete", "message": "0/10"}})
reset_b(paid_failed("R6", karuhun_amount=None))
check("sweep: unpaid failed_api untouched",
      b.credit_failed_order("R6") is False
      and store_b["R6"]["status"] == "failed_api"
      and b.get_user_balance(6652444871) == 0, repr(store_b.get("R6")))

# B7: already credited (flag set) -> closed as refunded, no double credit.
_o7 = paid_failed("R7", count=0)
_o7["balance_refunded"] = 2010
_o7["wallet_credited"] = 2010
reset_b(_o7)
b._credit_balance(6652444871, 2010, "sebelumnya")
check("sweep: already credited -> refunded, no double credit",
      b.credit_failed_order("R7") is True
      and store_b["R7"]["status"] == "refunded"
      and b.get_user_balance(6652444871) == 2010, repr(store_b.get("R7")))

# B8: trx polls "failed" but 8 accounts exist -> delivered (partial),
# failed 2 x sell_each credited.
_o8 = paid_failed("R8", count=0)
_o8["trx_id"] = "RS-B8"
_o8["sell_each"] = 190
b._poll_mm_order_once = lambda trx: ("failed", {
    "status": "failed", "trx_id": trx,
    "accounts": ["a%d@test.com:pw" % i for i in range(8)],
    "accounts_created": 8, "bonus_accounts": 0, "password": "pw",
    "domain": "test.com", "expires_at": "2026-12-03",
    "charged": 1200, "refunded": 0,
    "error": {"code": "provision_incomplete", "message": "8/10"}})
reset_b(_o8)
check("sweep: trx failed with 8 accounts -> done + partial credit 380",
      b.credit_failed_order("R8") is True
      and store_b["R8"]["status"] == "done"
      and b.get_user_balance(6652444871) == 380
      and mm_calls == [], repr((store_b.get("R8"), b.get_user_balance(6652444871))))

# B9: restock=True behaves exactly like restock=False (both credit).
b._poll_mm_order_once = lambda trx: ("failed", {
    "status": "failed", "trx_id": trx,
    "error": {"code": "provision_incomplete", "message": "0/10"}})
reset_b(paid_failed("R9", count=0))
check("sweep: restock=True same as False (credit, no MM create)",
      b.credit_failed_order("R9", restock=True) is True
      and store_b["R9"]["status"] == "refunded"
      and b.get_user_balance(6652444871) == 2010
      and mm_calls == [], repr(store_b.get("R9")))

# ================= C. sync_stock_once dispatches restock sweep ==============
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
b.broadcast_stock_ready = lambda products, ready_names=None: ready_c.append(True) or (1, 0)
b.credit_failed_orders_on_restock = lambda pids: retry_c.append(list(pids)) or 1


def reset_c(first_sync=False, enabled=True):
    admin_c.clear()
    empty_c.clear()
    ready_c.clear()
    retry_c.clear()
    b._FIRST_SYNC = first_sync
    b._LAST_STOCK_EMPTY_BROADCAST_AT[0] = 0
    b._LAST_RESTOCK_BROADCAST_AT[0] = 0
    b._RESTOCK_CREDIT_ENABLED[0] = enabled


def wait_dispatch():
    time.sleep(0.5)


# C1: restock 0 -> >0 dispatches retry once; ready broadcast TIDAK
# lagi menyala untuk restock satu produk (aturan baru Sendy 5 Des 2026
# 06:30 WIB: satu-satu diam saja, ready hanya kalau SEMUA produk
# bisa dibeli lagi — di sini 3/7 Hari masih 0).
reset_c()
set_prev_c({"regular_1d": 0}, raw_map={"regular_1d": 0})
set_products_c({"regular_1d": 100}, raw_map={"regular_1d": 500})
b.sync_stock_once()
wait_dispatch()
check("sync: restock dispatches sweep once for regular_1d",
      retry_c == [["regular_1d"]], repr(retry_c))
check("sync: restock satu produk TIDAK memicu ready broadcast (aturan baru)",
      len(ready_c) == 0, repr(ready_c))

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
check("sync: flag off tidak memengaruhi aturan ready (satu produk = diam)",
      len(ready_c) == 0, repr(ready_c))

# C7 (aturan baru Sendy 5 Des 2026): restock yang melengkapi SEMUA
# produk tetap memicu ready broadcast.
reset_c()
set_prev_c({"regular_1d": 0, "regular_3d": 0, "regular_7d": 0, "hotmail": 0},
           raw_map={"regular_1d": 0, "regular_3d": 0, "regular_7d": 0,
                    "hotmail": 0})
set_products_c({"regular_1d": 100, "regular_3d": 100, "regular_7d": 100,
                "hotmail": 200},
               raw_map={"regular_1d": 500, "regular_3d": 500,
                        "regular_7d": 500, "hotmail": 275})
b.sync_stock_once()
wait_dispatch()
check("sync: restock melengkapi semua produk -> ready broadcast menyala",
      len(ready_c) == 1, repr(ready_c))

# C5: restock of another tracked product dispatches for that product.
reset_c()
set_prev_c({"regular_3d": 0}, raw_map={"regular_3d": 0})
set_products_c({"regular_3d": 100}, raw_map={"regular_3d": 500})
b.sync_stock_once()
wait_dispatch()
check("sync: restock regular_3d dispatches sweep for regular_3d",
      retry_c == [["regular_3d"]], repr(retry_c))

# C6: first sync after restart still dispatches retry (fulfillment, not
# a buyer broadcast), while ready broadcast stays suppressed.
reset_c(first_sync=True)
set_prev_c({"regular_1d": 0}, raw_map={"regular_1d": 0})
set_products_c({"regular_1d": 100}, raw_map={"regular_1d": 500})
b.sync_stock_once()
wait_dispatch()
check("sync: first sync still dispatches sweep (recovery after restart)",
      retry_c == [["regular_1d"]], repr(retry_c))
check("sync: first sync still suppresses ready broadcast",
      ready_c == [], repr(ready_c))

b._RESTOCK_CREDIT_ENABLED[0] = False

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
