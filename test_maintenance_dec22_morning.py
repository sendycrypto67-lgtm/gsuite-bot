"""Tes regresi perawatan pagi 22 Des 2026: skenario (c) saldo
pas-pasan sudut kunci cadangan dompet + snapshot saldo korup, dan
(d) domain terkunci kering di depan antrean sudut field korup.
Satu PO domain kering dengan domain_offer_at korup tidak boleh
memacetkan sapuan PO otomatis di belakangnya; gerbang kunci
cadangan tidak boleh crash / lolos karena modal korup-negatif.
Mock-only, semua file data di-pin ke /tmp.
Run: python3 test_maintenance_dec22_morning.py
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

TMP = "/tmp/test_maintenance_dec22_morning"
os.makedirs(TMP, exist_ok=True)
for _name in list(vars(b)):
    if _name.endswith("_FILE") and isinstance(getattr(b, _name), str):
        setattr(b, _name, os.path.join(TMP, _name.lower() + ".json"))
        for _s in ("", ".bak", ".bak.1", ".bak.2"):
            if os.path.exists(getattr(b, _name) + _s):
                os.remove(getattr(b, _name) + _s)
b.WALLET_RESERVE_LOCK_FLAG = os.path.join(TMP, "wallet_reserve_lock.flag")
if os.path.exists(b.WALLET_RESERVE_LOCK_FLAG):
    os.remove(b.WALLET_RESERVE_LOCK_FLAG)
b.ADMIN_CHAT_ID = 999
NOW = int(time.time())
PASS, FAIL = [], []
sent = []
b.send_message = lambda cid, text, **kw: sent.append((cid, text)) or {"ok": True}

def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print("%s %s %s" % ("PASS" if cond else "FAIL", name, "" if cond else extra))

def write(path, data):
    with open(path, "w") as f:
        json.dump(data, f)
    for _s in (".bak", ".bak.1", ".bak.2"):
        if os.path.exists(path + _s):
            os.remove(path + _s)

def po(oid, created, **kw):
    o = {"order_id": oid, "buyer_chat_id": 2000, "buyer_username": "u",
         "product": "regular_1d", "product_name": "GSuite Regular 1 Hari",
         "quantity": 10, "modal_total": 1500, "status": "preorder_waiting",
         "po_regular": True, "auto_paid": True, "created_at": created,
         "domain": "otomatis", "tipe": "otomatis", "tipe_selected": "otomatis"}
    o.update(kw); return o

PRODUCT = {"id": "regular_1d", "name": "GSuite Regular 1 Hari",
           "price_per_account": 150, "stock": 1000, "raw_stock": 1000,
           "available": True}
b.get_products = lambda force=False: [dict(PRODUCT)]
b.mm_get_account = lambda: {"ok": True, "json": {"data": {"balance": 100000}}}
queued = []
b._queue_fulfill = lambda oid, src: queued.append((oid, src)) or True

# ---- (d1) PO domain kering domain_offer_at korup di depan,
# PO otomatis di belakang tetap diantrekan sapuan ----
write(b.DOMAIN_CAP_FILE, {"regular_1d:kering.example": {"n": 2, "at": NOW}})
if hasattr(b, "_DOMAIN_CAP_CACHE"):
    b._DOMAIN_CAP_CACHE.update({"at": 0, "data": {}})
write(b.ORDERS_FILE, [
    po("D-DRY", NOW - 10000, domain="kering.example", tipe="urut",
       tipe_selected="urut", domain_offer_at="abc",
       domain_offer_auto_ready=False),
    po("D-AUTO", NOW - 9000),
])
try:
    b.po_regular_resume_once()
    check("D1 sapuan tidak crash domain_offer_at korup", True)
except Exception as e:
    check("D1 sapuan tidak crash domain_offer_at korup", False, repr(e))
check("D1 PO otomatis di belakang tetap diantrekan",
      ("D-AUTO", "po_sweep") in queued, "queued=%r" % (queued,))
_orders = {o.get("order_id"): o for o in b.load_orders() if isinstance(o, dict)}
check("D1 PO domain kering tetap menunggu (tidak menghantam supplier)",
      _orders.get("D-DRY", {}).get("status") == "preorder_waiting")

# ---- (d2) quantity korup di _domain_auto_available tidak crash ----
try:
    check("D2 quantity korup tidak crash",
          b._domain_auto_available(dict(PRODUCT), "kering.example", "abc",
                                   100000) is False)
except Exception as e:
    check("D2 quantity korup tidak crash", False, repr(e))

# ---- (c1) snapshot saldo at korup -> tidak diketahui, bukan crash ----
write(b.BALANCE_FILE, {"balance": 50000, "at": "abc"})
try:
    check("C1 snapshot at korup dianggap tidak diketahui",
          b.load_balance_snapshot() is None)
except Exception as e:
    check("C1 snapshot at korup dianggap tidak diketahui", False, repr(e))

# ---- (c2) kunci cadangan: modal korup/negatif tidak crash/lolos ----
write(b.USER_BALANCES_FILE,
      {"users": {"2000": {"balance": 100000, "updated_at": NOW}},
       "debits": {}, "credits": {}})
with open(b.WALLET_RESERVE_LOCK_FLAG, "w") as f:
    f.write("")
write(b.ORDERS_FILE, [])
# saldo live pas: cadangan dompet ~70rb + buffer, modal order 1500
b.mm_get_account = lambda: {"ok": True, "json": {"data": {"balance": 71000}}}
for label, order in [
        ("modal_total korup", {"order_id": "C-A", "product": "regular_1d",
                               "quantity": 10, "modal_total": "abc"}),
        ("modal_total negatif", {"order_id": "C-B", "product": "regular_1d",
                                 "quantity": 10, "modal_total": -99999}),
        ("quantity korup modal hilang",
         {"order_id": "C-C", "product": "regular_1d",
          "quantity": "abc", "modal_total": 0})]:
    try:
        blocked = b._wallet_reserve_lock_blocked(2000, dict(order))
        check("C2 kunci cadangan %s: terblokir, tidak crash" % label,
              blocked is True, "blocked=%r" % (blocked,))
    except Exception as e:
        check("C2 kunci cadangan %s: terblokir, tidak crash" % label,
              False, repr(e))
# saldo live korup dari supplier -> fail-closed, bukan crash
b.mm_get_account = lambda: {"ok": True, "json": {"data": {"balance": "abc"}}}
try:
    check("C3 saldo live korup fail-closed",
          b._wallet_reserve_lock_blocked(
              2000, {"order_id": "C-D", "product": "regular_1d",
                     "quantity": 10, "modal_total": 1500}) is True)
except Exception as e:
    check("C3 saldo live korup fail-closed", False, repr(e))
os.remove(b.WALLET_RESERVE_LOCK_FLAG)

print("PASS %d FAIL %d" % (len(PASS), len(FAIL)))
sys.exit(0 if not FAIL else 1)
