"""Tes regresi perawatan tengah malam 17 Des 2026: skenario (i)
ceiling stok + domain cap basi/raksasa tidak menahan antrean saat
stok cukup, dan (j) langganan jatuh tempo saat stok habis dan
antrean PO ada.

Bug (i) yang ketemu: entri ceiling/domain cap bertanggal masa
depan (jam korup/skew) tidak pernah kedaluwarsa sehingga menahan
menu/antrean selamanya; nilai n korup ("abc") melempar ValueError
ke pemanggil; n negatif membuat stok efektif negatif.

Mock-only: tanpa Telegram asli, tanpa getUpdates, tanpa order
supplier, tanpa bot kedua. File data di-pin ke /tmp.
Run: python3 test_maintenance_dec17_midnight.py
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

TMP = "/tmp/test_maintenance_dec17_midnight"
os.makedirs(TMP, exist_ok=True)
for _name, _file in (
        ("ORDERS_FILE", "orders.json"), ("USERS_FILE", "users.json"),
        ("STATES_FILE", "states.json"),
        ("SUBSCRIPTIONS_FILE", "subscriptions.json"),
        ("STOCK_CEILING_FILE", "stock_ceiling.json"),
        ("DOMAIN_CAP_FILE", "domain_caps.json"),
        ("USER_BALANCES_FILE", "balances.json"),
        ("PAUSED_FILE", "paused.json")):
    setattr(b, _name, os.path.join(TMP, _file))
b.ADMIN_CHAT_ID = 999
NOW = int(time.time())
PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print("%s %s %s" % ("PASS" if cond else "FAIL", name,
                        "" if cond else extra))


def write(path, data):
    with open(path, "w") as f:
        json.dump(data, f)


def write_ceiling(data):
    write(b.STOCK_CEILING_FILE, data)
    b._STOCK_CEILING_CACHE.update(at=0, data={})


def write_caps(data):
    write(b.DOMAIN_CAP_FILE, data)
    b._DOMAIN_CAP_CACHE.update(at=0, data={})


PROD = {"id": "regular_1d", "name": "GSuite Regular 1 Hari",
        "stock": 1953, "raw_stock": 1953, "price_per_account": 150,
        "available": True}

# ---- (i1) ceiling basi >12 jam tidak menahan stok ----
write_ceiling({"regular_1d:urut": {"n": 0, "at": NOW - 13 * 3600},
               "regular_1d:acak": {"n": 0, "at": NOW - 13 * 3600}})
check("I1 ceiling basi kedaluwarsa, stok efektif penuh",
      b.get_stock_ceiling("regular_1d") is None
      and b.effective_stock(PROD, 340450) == 1953)

# ---- (i2) ceiling raksasa segar tidak memotong stok katalog ----
write_ceiling({"regular_1d:urut": {"n": 999999, "at": NOW},
               "regular_1d:acak": {"n": 999999, "at": NOW}})
check("I2 ceiling raksasa tidak memotong stok",
      b.effective_stock(PROD, 340450) == 1953)

# ---- (i3) ceiling bertanggal masa depan = korup, tidak abadi ----
write_ceiling({"regular_1d:urut": {"n": 0, "at": NOW + 10 * 365 * 86400},
               "regular_1d:acak": {"n": 0, "at": NOW + 10 * 365 * 86400}})
check("I3 ceiling masa depan dibuang, stok tidak terkunci selamanya",
      b.get_stock_ceiling("regular_1d") is None
      and b.effective_stock(PROD, 340450) == 1953)

# ---- (i4) ceiling korup tidak melempar ke pemanggil ----
write_ceiling({"regular_1d:urut": {"n": "abc", "at": NOW},
               "regular_1d:acak": {"n": None, "at": NOW}})
try:
    _v = b.get_stock_ceiling("regular_1d")
    _eff = b.effective_stock(PROD, 340450)
    check("I4 ceiling korup aman, stok katalog tetap jalan",
          _v is None and _eff == 1953, repr((_v, _eff)))
except Exception as e:
    check("I4 ceiling korup aman, stok katalog tetap jalan",
          False, repr(e))

# ---- (i5) ceiling negatif tidak membuat stok efektif negatif ----
write_ceiling({"regular_1d:urut": {"n": -5, "at": NOW},
               "regular_1d:acak": {"n": -5, "at": NOW}})
check("I5 ceiling negatif tidak membuat stok negatif",
      b.effective_stock(PROD, 340450) >= 0,
      repr(b.effective_stock(PROD, 340450)))

# ---- (i6) domain cap basi/raksasa tidak memblokir ----
write_caps({"regular_1d:priceinuk.com": {"n": 0, "at": NOW - 13 * 3600}})
check("I6a domain cap basi tidak memblokir",
      b._domain_cap_blocks("regular_1d", "priceinuk.com", 50) is False)
write_caps({"regular_1d:priceinuk.com": {"n": 999999, "at": NOW}})
check("I6b domain cap raksasa tidak memblokir",
      b._domain_cap_blocks("regular_1d", "priceinuk.com", 50) is False)

# ---- (i7) domain cap masa depan/korup tidak memblokir selamanya ----
write_caps({"regular_1d:priceinuk.com":
            {"n": 0, "at": NOW + 10 * 365 * 86400}})
check("I7a domain cap masa depan dibuang",
      b._domain_cap_blocks("regular_1d", "priceinuk.com", 50) is False)
write_caps({"regular_1d:priceinuk.com": {"n": "abc", "at": NOW}})
try:
    check("I7b domain cap korup aman",
          b._domain_cap_blocks("regular_1d", "priceinuk.com", 50) is False)
except Exception as e:
    check("I7b domain cap korup aman", False, repr(e))

# ---- (j) langganan jatuh tempo: stok habis + antrean PO ada ----
SENT = []
b.send_message = lambda chat_id, text, **k: (
    SENT.append((chat_id, text)),
    {"ok": True, "result": {"message_id": 1}})[1]
write(b.USERS_FILE, {"111": {"username": "pembeli"}})
write(b.STATES_FILE, {})
write(b.PAUSED_FILE, {})
# Antrean PO pembeli lain untuk produk yang sama.
write(b.ORDERS_FILE, [{
    "order_id": "PO-AHEAD", "status": "preorder_waiting",
    "po_regular": True, "product": "regular_7d", "quantity": 50,
    "buyer_chat_id": 222, "created_at": NOW - 3600,
    "modal_total": 27500}])
check("J0 antrean PO terdeteksi di depan",
      "regular_7d" in b._po_ahead_pids())

PROD7 = {"id": "regular_7d", "name": "GSuite Regular 7 Hari",
         "stock": 0, "raw_stock": 0, "price_per_account": 550,
         "available": True}
b.get_products = lambda force=False: [PROD7]
b.is_paused = lambda pid: False
b.get_user_balance = lambda chat_id: 100000
CREATED = []


def fake_create(chat_id, username, is_po=False, show_payment=True):
    CREATED.append({"is_po": is_po, "show_payment": show_payment})
    orders = b.load_orders()
    orders.append({"order_id": "SUB-ORDER", "status":
                   "awaiting_payment_choice", "buyer_chat_id": chat_id,
                   "product": "regular_7d", "quantity": 10,
                   "manual_total": 8800, "created_at": NOW})
    write(b.ORDERS_FILE, orders)
    return {"order_id": "SUB-ORDER",
            "status": "awaiting_payment_choice", "manual_total": 8800}


def fake_pay(chat_id, order_id):
    orders = b.load_orders()
    for o in orders:
        if o["order_id"] == order_id:
            o["status"] = "preorder_waiting"
            o["po_regular"] = True
            o["is_po"] = True
    write(b.ORDERS_FILE, orders)
    return True


b.create_order_and_show_qris = fake_create
b.pay_with_balance = fake_pay
sub = {"id": "SUB-J", "pemilik": 111, "product": "regular_7d",
       "quantity": 10, "tipe": "otomatis", "interval_days": 7,
       "next_due": NOW - 60, "status": "aktif", "last_order_id": None}
write(b.SUBSCRIPTIONS_FILE, {"subscriptions": [sub]})
SENT.clear()
_ok = b._subscription_fire(dict(sub), NOW)
_orders = b.load_orders()
_sub_order = [o for o in _orders if o["order_id"] == "SUB-ORDER"][0]
check("J1 langganan stok habis jadi PO di belakang antrean",
      _ok is True and CREATED and CREATED[0]["is_po"] is True
      and _sub_order["status"] == "preorder_waiting",
      repr((CREATED, _sub_order)))
check("J2 pembeli dikabari jadi Pre-Order, bukan sukses normal saja",
      any("Pre-Order" in t for _c, t in SENT), repr(SENT))

# Siklus sebelumnya masih PO: jangan debit siklus baru.
CREATED.clear()
sub2 = dict(sub, last_order_id="SUB-ORDER", next_due=NOW - 60)
_ok2 = b._subscription_fire(dict(sub2), NOW)
check("J3 siklus sebelumnya masih PO, siklus baru tidak didebit",
      _ok2 is False and CREATED == [], repr(CREATED))

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
