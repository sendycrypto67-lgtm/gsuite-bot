"""Tes regresi perawatan pagi 21 Des 2026: skenario (a) restock
besar dengan antrean PO panjang dan (b) anti-nyalip pembeli baru /
broadcast, sudut data korup di antrean. Satu entri order korup
(bukan dict, quantity/created_at/modal_total bukan angka) tidak
boleh memacetkan sapuan PO valid di belakangnya, dan tidak boleh
melumpuhkan gerbang anti-nyalip.

Mock-only: tanpa Telegram asli, tanpa getUpdates, tanpa order
supplier, tanpa bot kedua. File data di-pin ke /tmp.
Run: python3 test_maintenance_dec21_morning.py
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

TMP = "/tmp/test_maintenance_dec21_morning"
os.makedirs(TMP, exist_ok=True)
for _name in ("ORDERS_FILE", "USERS_FILE", "STATES_FILE",
              "USER_BALANCES_FILE", "STOCK_CEILING_FILE",
              "DOMAIN_CAP_FILE", "MORNING_STATE_FILE",
              "STOCK_WATCHLIST_FILE", "RESTOCK_BROADCAST_STATE_FILE",
              "BROADCAST_QUEUE_FILE", "BROADCAST_PENDING_FILE",
              "PAUSED_FILE", "PREFS_FILE", "PRICE_TIER_FILE"):
    if hasattr(b, _name):
        setattr(b, _name, os.path.join(TMP, _name.lower() + ".json"))
b.ADMIN_CHAT_ID = 999
NOW = int(time.time())
PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print("%s %s %s" % ("PASS" if cond else "FAIL", name,
                        "" if cond else extra))


def write_orders(orders):
    with open(b.ORDERS_FILE, "w") as f:
        json.dump(orders, f)


def po(oid, qty=50, created=NOW - 10000, status="preorder_waiting",
       tipe="otomatis", domain="otomatis"):
    return {"order_id": oid, "buyer_chat_id": 2000,
            "buyer_username": "u" + oid, "product": "regular_1d",
            "product_name": "GSuite Regular 1 Hari", "quantity": qty,
            "modal_total": 150 * qty if isinstance(qty, int) else 7500,
            "status": status, "po_regular": True, "is_po": True,
            "domain": domain, "tipe": tipe, "tipe_selected": tipe,
            "created_at": created, "auto_paid": True,
            "paid_source": "karuhun"}


sent = []
b.send_message = lambda cid, text, **kw: sent.append((cid, text)) or {"ok": True}
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": 10000000}}}


def run_sweep(orders, catalog=600):
    b._STOCK_CEILING_CACHE.update({"at": 0, "data": {}})
    b._DOMAIN_CAP_CACHE.update({"at": 0, "data": {}})
    write_orders(orders)
    with open(b.STOCK_CEILING_FILE, "w") as f:
        json.dump({}, f)
    with open(b.DOMAIN_CAP_FILE, "w") as f:
        json.dump({}, f)
    prod = {"id": "regular_1d", "name": "GSuite Regular 1 Hari",
            "price_per_account": 150, "stock": catalog,
            "raw_stock": catalog, "available": True}
    b.get_products = lambda force=False: [dict(prod)]
    queued = []

    def fake_q(oid, source):
        queued.append(oid)
        return True

    b._queue_fulfill = fake_q
    b.po_regular_resume_once()
    return queued


# ---- (a1) entri korup di depan antrean panjang: PO valid di
# belakang tetap terantre semua dalam satu putaran restock ----
orders = ["korup-bukan-dict", 12345, None]
bad_qty = po("BADQTY", created=NOW - 20000)
bad_qty["quantity"] = "abc"
orders.append(bad_qty)
bad_created = po("BADCREATED", created=NOW - 19000)
bad_created["created_at"] = "abc"
bad_created["modal_total"] = "abc"
orders.append(bad_created)
orders += [po("PO%02d" % i, created=NOW - 10000 + i) for i in range(10)]
try:
    queued = run_sweep(orders, 600)
    check("A1 antrean korup di depan: 10 PO valid + 1 modal korup "
          "terantre, qty korup dilewati",
          len(queued) == 11 and "BADQTY" not in queued
          and "BADCREATED" in queued,
          "queued=%r" % (queued,))
except Exception as e:
    check("A1 antrean korup di depan tidak crash", False, repr(e))

# ---- (a2) order sudah diklaim sapuan dengan quantity korup tidak
# memacetkan sapuan PO berikutnya ----
claimed = po("CLAIMEDBAD", status="awaiting_admin", tipe="urut",
             created=NOW - 30000)
claimed["quantity"] = "abc"
orders = [claimed] + [po("PQ%02d" % i, created=NOW - 10000 + i)
                      for i in range(4)]
try:
    queued = run_sweep(orders, 600)
    check("A2 klaim quantity korup: 4 PO berikutnya tetap terantre",
          len(queued) == 4, "queued=%r" % (queued,))
except Exception as e:
    check("A2 klaim quantity korup tidak crash", False, repr(e))

# ---- (b1) gerbang anti-nyalip tetap menahan walau ada entri korup ----
write_orders(["korup", None, po("B1")])
try:
    check("B1 po_ahead tetap menahan pembeli baru",
          b._po_ahead_pids() == {"regular_1d"})
    check("B1 broadcast blocking tetap menahan",
          b._po_broadcast_blocking_pids() == {"regular_1d"})
except Exception as e:
    check("B1 gerbang anti-nyalip tidak crash", False, repr(e))

# ---- (b2) PO diklaim sapuan + entri korup: tetap menahan ----
write_orders([123, po("B2", status="placing_order")])
try:
    check("B2 PO placing_order + korup tetap menahan pembeli baru",
          b._po_ahead_pids() == {"regular_1d"})
    check("B2 PO placing_order + korup tetap menahan broadcast",
          b._po_broadcast_blocking_pids() == {"regular_1d"})
except Exception as e:
    check("B2 gerbang anti-nyalip tidak crash", False, repr(e))

# ---- (b3) find_order melewati entri korup ----
try:
    check("B3 find_order melewati entri bukan dict",
          b.find_order(["x", None, {"order_id": "Z"}], "Z")
          == {"order_id": "Z"})
except Exception as e:
    check("B3 find_order tidak crash", False, repr(e))

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
