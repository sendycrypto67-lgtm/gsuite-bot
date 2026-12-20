"""Tes regresi perawatan tengah malam 21 Des 2026: skenario (i)
ceiling/domain cap dan (j) langganan jatuh tempo, sudut data korup
yang tidak boleh memacetkan antrean/langganan valid lain.

Mock-only: tanpa Telegram asli, tanpa getUpdates, tanpa order
supplier, tanpa bot kedua. File data di-pin ke /tmp.
Run: python3 test_maintenance_dec21_midnight.py
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

TMP = "/tmp/test_maintenance_dec21_midnight"
os.makedirs(TMP, exist_ok=True)
for _name, _file in (
        ("ORDERS_FILE", "orders.json"), ("USERS_FILE", "users.json"),
        ("STATES_FILE", "states.json"),
        ("SUBSCRIPTIONS_FILE", "subscriptions.json"),
        ("STOCK_CEILING_FILE", "stock_ceiling.json"),
        ("DOMAIN_CAP_FILE", "domain_caps.json"),
        ("USER_BALANCES_FILE", "balances.json"),
        ("PRICE_TIER_FILE", "price_tier.json"),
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
        "stock": 1000, "raw_stock": 1000, "price_per_account": 150,
        "available": True}

# ---- (i) bentuk korup baru ----
write_ceiling({"regular_1d:urut": [0, NOW],
               "regular_1d:acak": {"n": [0], "at": NOW}})
try:
    check("I1 entri ceiling bukan dict / n list tidak memblokir",
          b.get_stock_ceiling("regular_1d") is None
          and b.effective_stock(PROD, 1000000) == 1000)
except Exception as e:
    check("I1 entri ceiling bukan dict / n list tidak memblokir",
          False, repr(e))

write_ceiling([{"regular_1d:urut": {"n": 0, "at": NOW}}])
try:
    check("I2 file ceiling top-level list tidak memblokir",
          b.effective_stock(PROD, 1000000) == 1000)
except Exception as e:
    check("I2 file ceiling top-level list tidak memblokir", False, repr(e))

# record dengan n korup tidak boleh menciptakan cap 0 yang memblokir.
write_ceiling({})
b.record_stock_ceiling("regular_1d", "abc", tipe="urut")
b.record_stock_ceiling("regular_1d", None, tipe="acak")
check("I3 record ceiling n korup tidak menciptakan cap 0",
      b.get_stock_ceiling("regular_1d", "urut") is None,
      repr(b.load_stock_ceiling()))

write_caps({})
b.record_domain_cap("regular_1d", "priceinuk.com", "abc")
check("I4 record domain cap n korup tidak menciptakan cap 0",
      b._domain_cap_blocks("regular_1d", "priceinuk.com", 10) is False,
      repr(b.load_domain_caps()))

# stok katalog / saldo negatif korup tidak menghasilkan stok efektif negatif.
write_ceiling({})
neg = dict(PROD, stock=-50, raw_stock=-50)
check("I5 stok katalog negatif tidak membuat stok efektif negatif",
      b.effective_stock(neg, 1000000) == 0,
      repr(b.effective_stock(neg, 1000000)))
check("I6 saldo negatif tidak membuat stok efektif negatif",
      b.effective_stock(PROD, -1000) == 0,
      repr(b.effective_stock(PROD, -1000)))

# domain cap: qty korup + domain huruf besar tetap aman.
write_caps({"regular_1d:priceinuk.com": {"n": 5, "at": NOW}})
try:
    check("I7 domain cap qty korup aman, huruf besar tetap kena cap",
          b._domain_cap_blocks("regular_1d", "priceinuk.com", [10]) is False
          and b._domain_cap_blocks("regular_1d", "PriceInUK.com", 10) is True)
except Exception as e:
    check("I7 domain cap qty korup aman", False, repr(e))

# ---- (j) langganan korup tidak memacetkan langganan valid ----
SENT = []
b.send_message = lambda chat_id, text, **k: (
    SENT.append((chat_id, text)),
    {"ok": True, "result": {"message_id": 1}})[1]
write(b.USERS_FILE, {"111": {"username": "pembeli"}})
write(b.STATES_FILE, {})
write(b.PAUSED_FILE, {})
write(b.ORDERS_FILE, [{
    "order_id": "PO-AHEAD", "status": "preorder_waiting",
    "po_regular": True, "product": "regular_7d", "quantity": 50,
    "buyer_chat_id": 222, "created_at": NOW - 3600,
    "modal_total": 27500}])
PROD7 = {"id": "regular_7d", "name": "GSuite Regular 7 Hari",
         "stock": 0, "raw_stock": 0, "price_per_account": 550,
         "available": True}
b.get_products = lambda force=False: [PROD7]
b.is_paused = lambda pid: False
b.get_user_balance = lambda chat_id: 100000
CREATED = []


def fake_create(chat_id, username, is_po=False, show_payment=True):
    CREATED.append(chat_id)
    orders = b.load_orders()
    orders.append({"order_id": "SUB-ORDER-%s" % chat_id,
                   "status": "awaiting_payment_choice",
                   "buyer_chat_id": chat_id, "product": "regular_7d",
                   "quantity": 10, "manual_total": 8800,
                   "created_at": NOW})
    write(b.ORDERS_FILE, orders)
    return {"order_id": "SUB-ORDER-%s" % chat_id,
            "status": "awaiting_payment_choice", "manual_total": 8800}


def fake_pay(chat_id, order_id):
    orders = b.load_orders()
    for o in orders:
        if o["order_id"] == order_id:
            o["status"] = "preorder_waiting"
            o["po_regular"] = True
    write(b.ORDERS_FILE, orders)
    return True


b.create_order_and_show_qris = fake_create
b.pay_with_balance = fake_pay

valid = {"id": "SUB-VALID", "pemilik": 111, "product": "regular_7d",
         "quantity": 10, "tipe": "otomatis", "interval_days": 7,
         "next_due": NOW - 60, "status": "aktif", "last_order_id": None}

# Entri bukan dict + next_due korup di depan langganan valid.
write(b.SUBSCRIPTIONS_FILE, {"subscriptions": [
    "korup",
    dict(valid, id="SUB-BAD-DUE", pemilik=333, next_due="abc"),
    dict(valid),
]})
CREATED.clear()
try:
    paid = b.subscription_sweep_once(NOW)
    check("J1 entri langganan korup tidak memacetkan langganan valid",
          paid == 1 and CREATED == [111], repr((paid, CREATED)))
except Exception as e:
    check("J1 entri langganan korup tidak memacetkan langganan valid",
          False, repr(e))

# quantity + interval korup: siklus dilewati aman, langganan berikut jalan.
write(b.ORDERS_FILE, [])
valid2 = dict(valid, id="SUB-VALID2", pemilik=444)
write(b.USERS_FILE, {"111": {"username": "a"}, "444": {"username": "d"}})
write(b.SUBSCRIPTIONS_FILE, {"subscriptions": [
    dict(valid, id="SUB-BAD-QTY", pemilik=111, quantity="abc",
         interval_days="abc"),
    valid2,
]})
CREATED.clear()
try:
    paid = b.subscription_sweep_once(NOW)
    check("J2 quantity/interval korup tidak memacetkan langganan berikut",
          paid == 1 and CREATED == [444], repr((paid, CREATED)))
except Exception as e:
    check("J2 quantity/interval korup tidak memacetkan langganan berikut",
          False, repr(e))

# firing bukan dict: tidak crash, tidak debit dobel.
write(b.SUBSCRIPTIONS_FILE, {"subscriptions": [
    dict(valid, id="SUB-BAD-FIRING", firing="korup")]})
CREATED.clear()
try:
    paid = b.subscription_sweep_once(NOW)
    check("J3 firing korup aman tanpa order/debit",
          paid == 0 and CREATED == [], repr((paid, CREATED)))
except Exception as e:
    check("J3 firing korup aman tanpa order/debit", False, repr(e))

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
