"""Tests for Promo Setia / repeat buyer (Sendy 7 Des 2026 05:24 WIB):
returning buyers (>= 1 done order) get 10% off every repeat order,
min qty 20, Regular 1/3/7 + Hotmail (no GXP). Discount from the
buyer's tier price, rounded to nearest Rp10 (half up: 945 -> 950).
Tier rule (Sendy 7 Des 2026 05:25 WIB): same as all prices — old tier
(wallet >= Rp200) keeps old promo prices until balance < Rp200, then
new prices, sticky (never flips back).

Mock-based, no RDP, no network, no Telegram. Run: python3 test_repeat_buyer.py
"""
import calendar as _cal
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b
# Audit mendalam 7 Des 2026, area 5: pin file data ke /tmp supaya
# tes tidak pernah menyentuh file data asli di folder repo.
b.REFERRALS_FILE = "/tmp/test_repeat_buyer_referrals.json"

PASS = []
FAIL = []


def check(name, ok, extra=""):
    if ok:
        PASS.append(name)
        print("PASS %s" % name)
    else:
        FAIL.append(name)
        print("FAIL %s %s" % (name, extra))


NEW = 111111
OLD = 222222
MOD = 5310306538

TMP_TIER = "/tmp/test_repeat_buyer.json"
TMP_BAL = "/tmp/test_repeat_buyer_balances.json"
_ORIG_TIER_FILE = b.PRICE_TIER_FILE
_ORIG_BAL_FILE = b.USER_BALANCES_FILE
b.PRICE_TIER_FILE = TMP_TIER
b.USER_BALANCES_FILE = TMP_BAL

CATALOG = [
    {"id": "regular_1d", "name": "Regular 1 Hari", "stock": 100, "raw_stock": 100,
     "available": True, "price_per_account": 150},
    {"id": "regular_3d", "name": "Regular 3 Hari", "stock": 100, "raw_stock": 100,
     "available": True, "price_per_account": 350},
    {"id": "regular_7d", "name": "Regular 7 Hari", "stock": 100, "raw_stock": 100,
     "available": True, "price_per_account": 550},
    {"id": "hotmail", "name": "Hotmail", "stock": 500, "raw_stock": 500,
     "available": True, "price_per_account": 800},
    {"id": "gxp_gpy", "name": "GSuite X Payment GPY", "stock": 0, "raw_stock": 0,
     "available": True, "price_per_account": 1000, "pre_order": True},
]


def reset_files():
    for p in (TMP_TIER, TMP_BAL):
        if os.path.exists(p):
            os.remove(p)


def set_tier_file(grandfathered=(), flipped=()):
    b._save_price_tier({"grandfathered": {str(c): True for c in grandfathered},
                        "flipped": {str(c): True for c in flipped}})


def set_balance(cid, amount):
    bals = b._load_balances()
    bals.setdefault("users", {})[str(cid)] = {"balance": amount}
    b._save_json(b.USER_BALANCES_FILE, bals)


def expected_pay(manual):
    if b.KARUHUN_ENABLED and not b.IPAYMU_ENABLED:
        return manual, 0
    return b.ipaymu_gross_up(manual)


# ---------- stubs ----------
sent = []
edits = []
state_store = {}
orders_now = []
_test_seq = [0]


def fake_get_state(chat_id):
    return state_store.get(str(chat_id)) or {}


def fake_set_state(chat_id, input_state=None, draft=None):
    cur = state_store.get(str(chat_id)) or {}
    if input_state is not None:
        cur["input"] = input_state
    if draft is not None:
        cur["draft"] = draft
    if input_state is None and draft is None:
        cur = {}
    state_store[str(chat_id)] = cur


def install_stubs(orders):
    global orders_now
    orders_now = list(orders)
    state_store.clear()
    sent.clear()
    edits.clear()
    b.load_orders = lambda: list(orders_now)
    b.get_products = lambda force=False: [dict(p) for p in CATALOG]
    b.get_prefs = lambda chat_id: {}
    b.get_state = fake_get_state
    b.set_state = fake_set_state
    b.clear_state = lambda chat_id: state_store.pop(str(chat_id), None)
    b.is_paused = lambda product_id: False
    b.send_message = lambda cid, text, reply_markup=None, parse_mode=None: (
        sent.append((cid, text)) or {"ok": True})
    b.edit_nav = lambda cid, message, text, reply_markup=None, parse_mode=None, **kw: (
        edits.append((cid, text, reply_markup)) or {"ok": True})
    b.tg_call = lambda method, body=None: {"ok": True}
    b.track_user = lambda *a, **k: None
    b.mm_get_account = lambda: {"ok": False,
                                "json": {"error": {"code": 401, "message": "x"}}}


def fake_save_orders(orders):
    global orders_now
    orders_now = list(orders)


def fake_new_order_id():
    _test_seq[0] += 1
    return "GSB-RB-%04d" % _test_seq[0]


def setup_create(orders):
    install_stubs(orders)
    b.mm_get_account = lambda: {"ok": True,
                                "json": {"data": {"balance": 1000000}}}
    b.save_orders = fake_save_orders
    b.new_order_id = fake_new_order_id


def created_order(chat_id):
    for o in orders_now:
        if o.get("buyer_chat_id") == chat_id and o.get("status") == "awaiting_payment_choice":
            return o
    return None


def orders_with(*statuses, who=OLD):
    return [{"order_id": "GSB-R%d" % i, "status": s, "buyer_chat_id": who}
            for i, s in enumerate(statuses)]


# ================= A. helper: harga repeat buyer per tier =================
reset_files()
install_stubs(orders_with("done"))
check("A1 returning user qty 20 tier baru: 1d 220 / 3d 500 / 7d 780",
      b.sell_price_for_user("regular_1d", 20, OLD) == 220
      and b.sell_price_for_user("regular_3d", 20, OLD) == 500
      and b.sell_price_for_user("regular_7d", 20, OLD) == 780)
check("A2 returning user qty 50 tier baru: 1d 220 (diskon tiap order)",
      b.sell_price_for_user("regular_1d", 50, OLD) == 220)
# 9 Des 2026: Hotmail 200 ikut reseller 12% tier baru (1120) yang
# menang atas Promo Setia 10% (1140).
check("A3 returning user Hotmail 200: reseller 1120",
      b.sell_price_for_user("hotmail", 200, OLD) == 1120)

reset_files()
install_stubs([])
check("A4 pengguna baru qty 20: harga NORMAL 240 (bukan repeat)",
      b.sell_price_for_user("regular_1d", 20, NEW) == 240
      and b.sell_price_for_user("regular_3d", 20, NEW) == 560
      and b.sell_price_for_user("regular_7d", 20, NEW) == 870)

reset_files()
install_stubs(orders_with("done"))
check("A5 returning user qty 10: harga NORMAL 240 (min qty 20)",
      b.sell_price_for_user("regular_1d", 10, OLD) == 240)

reset_files()
install_stubs(orders_with("done"))
check("A6 GXP tidak ikut Promo Setia (repeat tidak berlaku)",
      b.repeat_buyer_applies("gxp_gpy", 20, OLD) is False
      and b.repeat_buyer_applies("gxp_gpy", 50, OLD) is False)

reset_files()
install_stubs(orders_with("cancelled"))
check("A7 order batal saja TIDAK membuat repeat buyer (harus done)",
      b.sell_price_for_user("regular_1d", 20, OLD) == 240)

# ================= B. tier lama =================
reset_files()
set_tier_file(grandfathered=(OLD,))
set_balance(OLD, 500)
install_stubs(orders_with("done"))
check("B1 returning user tier lama qty 20: 1d 180 / 3d 420 / 7d 720",
      b.sell_price_for_user("regular_1d", 20, OLD) == 180
      and b.sell_price_for_user("regular_3d", 20, OLD) == 420
      and b.sell_price_for_user("regular_7d", 20, OLD) == 720)
# 9 Des 2026: reseller 12% (920) menang atas Promo Setia 10% (950).
check("B2 returning user tier lama Hotmail 200: reseller 920",
      b.sell_price_for_user("hotmail", 200, OLD) == 920)
check("B3 repeat_buyer_price pembulatan setengah ke atas: 1050 -> 950",
      b.repeat_buyer_price("hotmail", "old") == 950
      and b.repeat_buyer_price("regular_1d", "new") == 220
      and b.repeat_buyer_price("regular_3d", "new") == 500)

# B4: tier lama yang saldonya turun < 200 -> flip ke baru -> harga baru.
reset_files()
set_tier_file(grandfathered=(OLD,))
set_balance(OLD, 500)
install_stubs(orders_with("done"))
check("B4a sebelum flip: tier lama, 1d qty 20 = 180",
      b.sell_price_for_user("regular_1d", 20, OLD) == 180)
set_balance(OLD, 100)
check("B4b setelah saldo < 200: flip ke baru, 1d qty 20 = 220",
      b.user_price_tier(OLD) == "new"
      and b.sell_price_for_user("regular_1d", 20, OLD) == 220)

# ================= C. @modularbase =================
reset_files()
install_stubs(orders_with("done", who=MOD))
check("C1 modularbase qty 10 tetap promo 10 pcs 230 (bukan repeat)",
      b.sell_price_for_user("regular_1d", 10, MOD) == 230)
check("C2 modularbase qty 20 dapat Promo Setia 220",
      b.sell_price_for_user("regular_1d", 20, MOD) == 220)

# ================= D. full create =================
reset_files()
setup_create(orders_with("done"))
state_store[str(OLD)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "dur": "1", "tipe": "urut"}}
b.create_order_and_show_qris(OLD, "olduser")
o = created_order(OLD)
exp_pay, _fee = expected_pay(4400)
check("D1 returning user 1d x20 tier baru: 220/4400/0/4400",
      o is not None and o.get("sell_each") == 220
      and o.get("sell_total") == 4400 and o.get("topup_cost") == 0
      and o.get("manual_total") == 4400 and o.get("pay_total") == exp_pay
      and o.get("price_tier") == "new", "got %s" % (o or None))

reset_files()
set_tier_file(grandfathered=(OLD,))
set_balance(OLD, 500)
setup_create(orders_with("done"))
state_store[str(OLD)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "dur": "1", "tipe": "urut"}}
b.create_order_and_show_qris(OLD, "olduser")
o = created_order(OLD)
check("D2 returning user 1d x20 tier lama: 180/3600, topup 210, manual 3810",
      o is not None and o.get("sell_each") == 180
      and o.get("sell_total") == 3600 and o.get("topup_cost") == 210
      and o.get("manual_total") == 3810 and o.get("price_tier") == "old",
      "got %s" % (o or None))

reset_files()
setup_create([])
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "dur": "1", "tipe": "urut"}}
b.create_order_and_show_qris(NEW, "newuser")
o = created_order(NEW)
check("D3 pengguna baru 1d x20: tetap normal 240/4800",
      o is not None and o.get("sell_each") == 240
      and o.get("sell_total") == 4800 and o.get("manual_total") == 4800,
      "got %s" % (o or None))

# ================= E. baris promo di ringkasan =================
reset_files()
install_stubs(orders_with("done"))
text, _pid = b.gsuite_summary_text(OLD, 20, "1", "urut")
check("E1 ringkasan returning user qty 20: ada baris Promo Setia + Rp220",
      b.REPEAT_LINE in text and "Harga Satuan: Rp220" in text,
      "got %r" % text)

reset_files()
install_stubs([])
text, _pid = b.gsuite_summary_text(NEW, 20, "1", "urut")
check("E2 ringkasan pengguna baru qty 20: TIDAK ada baris Promo Setia",
      b.REPEAT_LINE not in text and "Harga Satuan: Rp240" in text,
      "got %r" % text)

reset_files()
install_stubs(orders_with("done"))
text, _pid = b.gsuite_summary_text(OLD, 10, "1", "urut")
check("E3 ringkasan returning user qty 10: TIDAK ada baris Promo Setia",
      b.REPEAT_LINE not in text and "Harga Satuan: Rp240" in text,
      "got %r" % text)

# restore module-level file paths (test files run in separate
# subprocesses, but keep the module clean anyway)
b.PRICE_TIER_FILE = _ORIG_TIER_FILE
b.USER_BALANCES_FILE = _ORIG_BAL_FILE
reset_files()

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
