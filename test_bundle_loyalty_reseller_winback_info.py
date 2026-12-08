"""Tests for the 9 Dec 2026 batch (one deploy, five features):
1. Paket Bundel "Paket Coba" (10+10+10, hemat 10% dari total).
2. Level loyalitas (milestone done 3/5/10 -> kupon 10%/15%/15%).
3. Program reseller (qty >= 200 -> 12%, aturan diskon tertinggi).
4. Bukti Order di /info (live dari orders.json + 5 testimoni terbaru).
5. Broadcast win-back mingguan (skrip send_winback_weekly.py).

Mock-based, no network, no Telegram, no second bot instance.
Run: python3 test_bundle_loyalty_reseller_winback_info.py
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b
import send_winback_weekly as w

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
REPEAT = 333333
FRIEND = 444444
REF = 555555
LOYAL = 666666
ADMIN1 = 581445854
ADMIN2 = 5310306538
BOTID = 8498473221

TMP = "/tmp/test_bundle9"
os.makedirs(TMP, exist_ok=True)
FILES = {
    "PRICE_TIER_FILE": "tier.json",
    "USER_BALANCES_FILE": "balances.json",
    "REFERRALS_FILE": "referrals.json",
    "VOUCHERS_FILE": "vouchers.json",
    "POINTS_FILE": "points.json",
    "TESTIMONIALS_FILE": "testimonials.json",
    "LOYALTY_MILESTONES_FILE": "loyalty_milestones.json",
    "STOCK_CEILING_FILE": "stock_ceiling.json",
    "DOMAIN_CAP_FILE": "domain_caps.json",
    "PAUSED_FILE": "paused.json",
    "DAILY_COUNT_FILE": "daily_order_count.json",
    "DAILY_CREATE_COUNT_FILE": "daily_create_count.json",
    "USERS_FILE": "users.json",
}
_ORIG = {}
for _attr, _fn in FILES.items():
    _ORIG[_attr] = getattr(b, _attr)
    setattr(b, _attr, os.path.join(TMP, _fn))
b._REPEAT_FAIL_ALERT_FILE = os.path.join(TMP, "repeat_fail_alerts.json")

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

sent = []
sent_docs = []
edits = []
state_store = {}
orders_now = []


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


def fake_send_message(chat_id, text, reply_markup=None, parse_mode=None):
    sent.append((chat_id, text))
    return {"ok": True, "result": {"message_id": len(sent)}}


def fake_send_document(chat_id, path, caption=None):
    try:
        with open(path, encoding="utf-8") as f:
            content = f.read()
    except Exception:
        content = ""
    sent_docs.append((chat_id, content, caption))
    return {"ok": True, "result": {"message_id": len(sent_docs)}}


def fake_edit_nav(chat_id, message, text, reply_markup=None, parse_mode=None,
                  fallback_send=True):
    edits.append((chat_id, text))
    return {"ok": True}


def install_stubs(orders):
    global orders_now
    orders_now = list(orders)
    state_store.clear()
    sent.clear()
    sent_docs.clear()
    edits.clear()
    b.load_orders = lambda: list(orders_now)
    b.save_orders = lambda orders: _save_orders_stub(orders)
    b.save_one_order = lambda o: _save_one_stub(o)
    b.get_products = lambda force=False: [dict(p) for p in CATALOG]
    b.get_prefs = lambda chat_id: {}
    b.get_state = fake_get_state
    b.set_state = fake_set_state
    b.clear_state = lambda chat_id: state_store.pop(str(chat_id), None)
    b.send_message = fake_send_message
    b.send_document = fake_send_document
    b.edit_nav = fake_edit_nav
    b.mm_get_account = lambda: {"ok": True, "json": {"data": {"balance": 1000000}}}
    b._available_reseller_balance = lambda: 1000000
    b.show_payment_choice = lambda chat_id, order, orders: None
    b.fade_qris = lambda *a, **k: None


def _save_orders_stub(orders):
    global orders_now
    orders_now = list(orders)


def _save_one_stub(o):
    global orders_now
    for i, x in enumerate(orders_now):
        if x.get("order_id") == o.get("order_id"):
            orders_now[i] = dict(o)
            return
    orders_now.append(dict(o))


def reset_files():
    for fn in FILES.values():
        p = os.path.join(TMP, fn)
        if os.path.exists(p):
            os.remove(p)
    p = b._REPEAT_FAIL_ALERT_FILE
    if os.path.exists(p):
        os.remove(p)


def set_tier_file(grandfathered=(), flipped=()):
    b._save_price_tier({"grandfathered": {str(c): True for c in grandfathered},
                        "flipped": {str(c): True for c in flipped}})


def set_balance(cid, amount):
    bals = b._load_balances()
    bals.setdefault("users", {})[str(cid)] = {"balance": amount}
    b._save_json(b.USER_BALANCES_FILE, bals)


def set_draft(cid, draft):
    state_store[str(cid)] = {"draft": dict(draft)}


def add_coupon(owner, pct=15, source=None, milestone=None):
    data = b._load_referrals()
    now = int(time.time())
    c = {"id": "CPN-TEST%02d" % len(data.get("coupons") or []),
         "pemilik": owner, "status": "aktif",
         "diterbitkan": now, "kedaluwarsa": now + 30 * 86400,
         "order_id": None, "used_order_id": None, "failed_uses": 0,
         "pct": pct, "referral_pengguna_baru": None}
    if source:
        c["source"] = source
    if milestone is not None:
        c["milestone"] = milestone
    data.setdefault("coupons", []).append(c)
    b._save_referrals(data)
    return c


def add_voucher(code, pct, scope="all", min_qty=20):
    now = int(time.time())
    data = b._load_vouchers()
    data.setdefault("vouchers", []).append(
        {"code": code, "pct": pct, "min_qty": min_qty,
         "expires_at": now + 30 * 86400, "max_uses": 0, "uses": 0,
         "used_by": [], "status": "aktif", "dibuat": now,
         "dibuat_oleh": ADMIN1, "scope": scope})
    b._save_vouchers(data)


def done_order(cid, oid, created=None, delivered=None, product="regular_1d",
               qty=20, accounts_created=None):
    now = int(time.time())
    return {"order_id": oid, "buyer_chat_id": cid, "status": "done",
            "product": product, "quantity": qty,
            "created_at": created if created is not None else now,
            "delivered_at": delivered if delivered is not None else now,
            "accounts_created": accounts_created if accounts_created is not None else qty,
            "accounts": ["a%d@x.com" % i for i in range(qty)],
            "sell_total": 4800, "manual_total": 4800, "pay_total": 4800,
            "modal_total": 3000}


# ---------------- 3. Reseller + diskon tertinggi ----------------
def test_reseller_prices():
    reset_files()
    install_stubs([])
    set_tier_file()
    set_balance(NEW, 0)
    check("reseller new 1d 200 -> 210",
          b.sell_price_for_user("regular_1d", 200, NEW) == 210)
    check("reseller new 3d 200 -> 490",
          b.sell_price_for_user("regular_3d", 200, NEW) == 490)
    check("reseller new 7d 200 -> 770",
          b.sell_price_for_user("regular_7d", 200, NEW) == 770)
    check("reseller new hotmail 200 -> 1120",
          b.sell_price_for_user("hotmail", 200, NEW) == 1120)
    check("reseller qty 199 tidak dapat",
          b.sell_price_for_user("regular_1d", 199, NEW) == 240)
    check("reseller GXP dikecualikan",
          b.sell_price_for_user("gxp_gpy", 200, NEW) == b.gxp_sell_price())
    # tier lama
    set_tier_file(grandfathered=(OLD,))
    set_balance(OLD, 500)
    check("reseller old 1d 200 -> 180",
          b.sell_price_for_user("regular_1d", 200, OLD) == 180)
    check("reseller old 3d 200 -> 410",
          b.sell_price_for_user("regular_3d", 200, OLD) == 410)
    check("reseller old 7d 200 -> 700",
          b.sell_price_for_user("regular_7d", 200, OLD) == 700)
    check("reseller old hotmail 200 -> 920",
          b.sell_price_for_user("hotmail", 200, OLD) == 920)


def test_precedence():
    reset_files()
    install_stubs([done_order(REPEAT, "GSB-DONE1")])
    set_tier_file()
    set_balance(REPEAT, 0)
    # reseller 12% menang atas Promo Setia 10%
    check("reseller 12 menang atas Setia 10",
          b.sell_price_for_user("regular_1d", 200, REPEAT) == 210)
    check("winning kind reseller atas Setia",
          b.winning_discount_kind("regular_1d", 200, REPEAT) == "reseller")
    # kupon 15% tetap menang atas reseller 12%
    add_coupon(REPEAT, pct=15)
    check("kupon 15 menang atas reseller 12",
          b.sell_price_for_user("regular_1d", 200, REPEAT) == 200)
    check("winning kind coupon atas reseller",
          b.winning_discount_kind("regular_1d", 200, REPEAT) == "coupon")
    # voucher 10% TIDAK menang atas reseller 12% (perilaku baru)
    reset_files()
    install_stubs([])
    set_tier_file()
    add_voucher("HEMAT10", 10, scope="all")
    set_draft(NEW, {"voucher_code": "HEMAT10"})
    check("voucher 10 kalah dari reseller 12",
          b.sell_price_for_user("regular_1d", 200, NEW) == 210)
    check("winning kind reseller atas voucher 10",
          b.winning_discount_kind("regular_1d", 200, NEW) == "reseller")
    # voucher 15% menang atas reseller 12%
    reset_files()
    install_stubs([])
    set_tier_file()
    add_voucher("HEMAT15", 15, scope="all")
    set_draft(NEW, {"voucher_code": "HEMAT15"})
    check("voucher 15 menang atas reseller 12",
          b.sell_price_for_user("regular_1d", 200, NEW) == 200)
    check("winning kind voucher 15",
          b.winning_discount_kind("regular_1d", 200, NEW) == "voucher")
    # kupon loyalitas 10% kalah dari reseller 12%, dan harganya 10%
    reset_files()
    install_stubs([])
    set_tier_file()
    add_coupon(NEW, pct=10, source="loyalty", milestone=3)
    check("kupon loyalitas 10 harga 220 (qty 20)",
          b.sell_price_for_user("regular_1d", 20, NEW) == 220)
    check("kupon loyalitas 10 kalah dari reseller 12",
          b.sell_price_for_user("regular_1d", 200, NEW) == 210)
    # teman referral 10% kalah dari reseller 12%
    reset_files()
    install_stubs([])
    set_tier_file()
    data = b._load_referrals()
    data["codes"] = {"ABCDEF": REF}
    data["user_codes"] = {str(REF): "ABCDEF"}
    data["referrals"] = [{"pengguna_baru": FRIEND, "kode": "ABCDEF",
                          "pemberi": REF, "status": "pending",
                          "dibuat": int(time.time()), "selesai": None,
                          "order_id": None}]
    b._save_referrals(data)
    check("teman 10 harga 220 (qty 20)",
          b.sell_price_for_user("regular_1d", 20, FRIEND) == 220)
    check("teman 10 kalah dari reseller 12",
          b.sell_price_for_user("regular_1d", 200, FRIEND) == 210)


# ---------------- 1. Bundel ----------------
def test_bundle_prices():
    reset_files()
    install_stubs([])
    check("bundel baru total 15030", b.bundle_sell_total("new") == 15030)
    check("bundel lama total 13230", b.bundle_sell_total("old") == 13230)
    check("bundel modal total 10500", b.bundle_modal_total() == 10500)
    check("bundel list baru 16700", b.bundle_list_total("new") == 16700)
    check("bundel list lama 14700", b.bundle_list_total("old") == 14700)
    shares = [b.bundle_leg_sell_share("new", p) for p, _ in b.BUNDLE_LEGS]
    check("bundel share baru 2160/5040/7830", shares == [2160, 5040, 7830])
    check("bundel share baru jumlah = total", sum(shares) == 15030)
    shares_old = [b.bundle_leg_sell_share("old", p) for p, _ in b.BUNDLE_LEGS]
    check("bundel share lama jumlah = total", sum(shares_old) == 13230)
    # margin positif kedua tier (all-in modal x 1,082 = 11361)
    check("bundel baru untung 3669",
          b.bundle_sell_total("new") - 10500 * 1082 // 1000 == 3669)
    check("bundel lama untung 1869",
          b.bundle_sell_total("old") - 10500 * 1082 // 1000 == 1869)
    # poin tetap boleh, cap modal gabungan: charge 15030, modal 10500
    d, need = b._points_redeemable(100000, 15030, 10500)
    check("poin bundel cap modal 3000", d == 3000)


def test_bundle_stock_ready():
    reset_files()
    install_stubs([])
    ok, leg = b.bundle_stock_ready()
    check("bundel ready kalau semua leg ready", ok is True and leg is None)
    b.get_products = lambda force=False: [
        dict(p, stock=5, raw_stock=5) if p["id"] == "regular_3d" else dict(p)
        for p in CATALOG]
    ok, leg = b.bundle_stock_ready()
    check("bundel ditolak kalau satu leg kurang",
          ok is False and leg == "regular_3d")
    b.get_products = lambda force=False: [
        dict(p, available=False) if p["id"] == "regular_7d" else dict(p)
        for p in CATALOG]
    ok, leg = b.bundle_stock_ready()
    check("bundel ditolak kalau satu leg maintenance",
          ok is False and leg == "regular_7d")


def test_bundle_create():
    reset_files()
    install_stubs([])
    set_tier_file()
    order = b.create_bundle_order_and_show_qris(NEW, "tester")
    check("bundel create hasil order", order is not None)
    check("bundel create product bundle",
          order and order.get("product") == "bundle")
    check("bundel create sell_total 15030",
          order and order.get("sell_total") == 15030)
    check("bundel create modal_total 10500",
          order and order.get("modal_total") == 10500)
    check("bundel create qty 30",
          order and order.get("quantity") == 30)
    check("bundel create tanpa kupon/voucher",
          order and order.get("coupon_id") is None
          and not order.get("voucher_code"))
    check("bundel create discount_kind bundle",
          order and order.get("discount_kind") == "bundle")
    check("bundel create legs 3", order and len(order.get("legs") or []) == 3)
    check("bundel create tersimpan", len(orders_now) == 1)
    # promo-10 tidak menendang bundel: pengguna baru tetap harga bundel
    check("bundel bukan promo 10 pcs",
          b.sell_price_for_user("regular_1d", 10, NEW) == 230
          and order.get("sell_total") == 15030)
    # stok satu leg kurang -> ditolak, tidak ada order baru
    install_stubs([])
    set_tier_file()
    b.get_products = lambda force=False: [
        dict(p, stock=5, raw_stock=5) if p["id"] == "regular_1d" else dict(p)
        for p in CATALOG]
    order2 = b.create_bundle_order_and_show_qris(NEW, "tester")
    check("bundel create ditolak kalau leg kurang", order2 is None)
    check("bundel ditolak tidak buat order", len(orders_now) == 0)


def _mm_ok(product, quantity, key, domain=None, password=None,
           email_style="berurut", preorder=False):
    modal = {"regular_1d": 150, "regular_3d": 350, "regular_7d": 550}[product]
    return {"ok": True, "json": {"data": {
        "status": "success", "trx_id": "TRX-" + product,
        "accounts": ["%s-%d@test.com" % (product, i) for i in range(10)],
        "accounts_created": 10, "charged": modal * 10,
        "password": "pw123", "domain": "test.com"}}}


def _bundle_order(cid=NEW):
    now = int(time.time())
    return {"order_id": "GSB-BUNDLE1", "buyer_chat_id": cid,
            "buyer_username": "tester", "product": "bundle",
            "product_name": "Paket Coba (10+10+10)", "quantity": 30,
            "legs": [{"product": p, "quantity": q} for p, q in b.BUNDLE_LEGS],
            "leg_accounts": {}, "modal_each": 350, "modal_total": 10500,
            "sell_each": 501, "sell_total": 15030, "topup_cost": 0,
            "manual_total": 15030, "pay_total": 15030, "pay_fee": 0,
            "price_tier": "new", "coupon_id": None,
            "referral_friend_discount": False, "voucher_code": None,
            "voucher_discount": False, "reseller_discount": False,
            "discount_kind": "bundle", "domain": "otomatis",
            "req_password": "", "tipe": "otomatis",
            "status": "awaiting_admin", "created_at": now,
            "auto_paid": True, "karuhun_paid_amount": 15030,
            "accounts": []}


def test_bundle_fulfill():
    reset_files()
    install_stubs([])
    set_tier_file()
    b.mm_create_order = _mm_ok
    order = _bundle_order()
    install_stubs([order])
    set_tier_file()
    b.mm_create_order = _mm_ok
    ok = b._fulfill_bundle_order(dict(order), "karuhun")
    got = b.find_order(orders_now, "GSB-BUNDLE1")
    check("bundel fulfill sukses", ok is True)
    check("bundel fulfill status done", got and got.get("status") == "done")
    check("bundel fulfill 30 akun",
          got and got.get("accounts_created") == 30)
    check("bundel fulfill leg_accounts 10/leg",
          got and all(len((got.get("leg_accounts") or {}).get(p) or []) == 10
                      for p, _ in b.BUNDLE_LEGS))
    header = [t for _c, t in sent if "Paket Coba" in t]
    check("bundel header gabungan per leg",
          header and any("Regular 3 Hari" in t for t in header)
          and any("Regular 7 Hari" in t for t in header))
    check("bundel file gabungan header per durasi",
          sent_docs and "=== Regular 7 Hari ===" in sent_docs[0][1]
          and "=== Regular 1 Hari ===" in sent_docs[0][1])
    # expiry leg terpendek (1 hari dari delivered_at)
    now = int(time.time())
    exp = b._order_expiry_epoch(got)
    check("bundel expiry leg terpendek 1 hari",
          exp is not None and abs(exp - (got["delivered_at"] + 86400)) < 5)


def test_bundle_fulfill_partial():
    reset_files()
    install_stubs([])
    set_tier_file()

    def _mm_partial(product, quantity, key, domain=None, password=None,
                    email_style="berurut", preorder=False):
        if product == "regular_7d":
            return {"ok": False, "error": {"code": "out_of_stock",
                                           "message": "stok habis"}}
        return _mm_ok(product, quantity, key, domain, password,
                      email_style, preorder)
    b.mm_create_order = _mm_partial
    order = _bundle_order()
    install_stubs([order])
    set_tier_file()
    b.mm_create_order = _mm_partial
    set_balance(NEW, 0)
    ok = b._fulfill_bundle_order(dict(order), "karuhun")
    got = b.find_order(orders_now, "GSB-BUNDLE1")
    check("bundel partial tetap done", ok is True
          and got and got.get("status") == "done")
    check("bundel partial 20 akun terkirim",
          got and got.get("accounts_created") == 20)
    check("bundel partial kredit leg gagal 7830",
          got and int(got.get("balance_refunded") or 0) == 7830)
    # semua leg gagal -> refund penuh
    b.mm_create_order = lambda *a, **k: {"ok": False, "error": {
        "code": "out_of_stock", "message": "stok habis"}}
    order2 = _bundle_order()
    order2["order_id"] = "GSB-BUNDLE2"
    install_stubs([order2])
    set_tier_file()
    b.mm_create_order = lambda *a, **k: {"ok": False, "error": {
        "code": "out_of_stock", "message": "stok habis"}}
    set_balance(NEW, 0)
    ok2 = b._fulfill_bundle_order(dict(order2), "karuhun")
    got2 = b.find_order(orders_now, "GSB-BUNDLE2")
    check("bundel semua gagal refund penuh",
          ok2 is False and got2 and got2.get("status") == "refunded")


# ---------------- 2. Loyalitas ----------------
def _loyalty_setup(baseline, awarded=None):
    b._save_loyalty({"baseline": baseline,
                     "awarded": awarded or {},
                     "baseline_ready": True})


def test_loyalty():
    reset_files()
    install_stubs([])
    set_tier_file()
    _loyalty_setup({str(LOYAL): 2})
    trig = done_order(LOYAL, "GSB-L3")
    install_stubs([done_order(LOYAL, "GSB-L1"), done_order(LOYAL, "GSB-L2"), trig])
    set_tier_file()
    _loyalty_setup({str(LOYAL): 2})
    b._loyalty_on_order_delivered(dict(trig))
    data = b._load_referrals()
    mine = [c for c in data.get("coupons") or []
            if c.get("pemilik") == LOYAL]
    check("loyalty milestone 3 terbit 1 kupon", len(mine) == 1)
    check("loyalty kupon source loyalty",
          mine and mine[0].get("source") == "loyalty")
    check("loyalty kupon milestone 3",
          mine and mine[0].get("milestone") == 3)
    check("loyalty kupon 10 persen",
          mine and int(mine[0].get("pct") or 0) == 10)
    check("loyalty kupon TTL 30 hari",
          mine and mine[0].get("kedaluwarsa") - mine[0].get("diterbitkan") == 30 * 86400)
    check("loyalty DM sekali tanpa nominal harga",
          len([t for _c, t in sent if "kupon hemat 10%" in t]) == 1
          and not any("Rp15" in t or "Rp1" in t for _c, t in sent))
    # idempotent: dipanggil ulang tidak terbit ganda
    b._loyalty_on_order_delivered(dict(trig))
    data = b._load_referrals()
    mine = [c for c in data.get("coupons") or [] if c.get("pemilik") == LOYAL]
    check("loyalty idempotent tidak ganda", len(mine) == 1)
    # done ke-4 tidak terbit
    reset_files()
    trig4 = done_order(LOYAL, "GSB-L4")
    install_stubs([done_order(LOYAL, "GSB-L1"), done_order(LOYAL, "GSB-L2"),
                   done_order(LOYAL, "GSB-L3"), trig4])
    set_tier_file()
    _loyalty_setup({str(LOYAL): 2}, {str(LOYAL): [3]})
    b._loyalty_on_order_delivered(dict(trig4))
    data = b._load_referrals()
    mine = [c for c in data.get("coupons") or [] if c.get("pemilik") == LOYAL]
    check("loyalty done ke-4 tidak terbit", len(mine) == 0)
    # done ke-5 terbit 15%
    reset_files()
    trig5 = done_order(LOYAL, "GSB-L5")
    install_stubs([done_order(LOYAL, "GSB-L%d" % i) for i in (1, 2, 3, 4)] + [trig5])
    set_tier_file()
    _loyalty_setup({str(LOYAL): 2}, {str(LOYAL): [3]})
    b._loyalty_on_order_delivered(dict(trig5))
    data = b._load_referrals()
    mine = [c for c in data.get("coupons") or [] if c.get("pemilik") == LOYAL]
    check("loyalty milestone 5 terbit 15%",
          len(mine) == 1 and int(mine[0].get("pct") or 0) == 15
          and mine[0].get("milestone") == 5)
    # done ke-10 terbit 15% lagi
    reset_files()
    olds = [done_order(LOYAL, "GSB-L%d" % i) for i in range(1, 10)]
    trig10 = done_order(LOYAL, "GSB-L10")
    install_stubs(olds + [trig10])
    set_tier_file()
    _loyalty_setup({str(LOYAL): 2}, {str(LOYAL): [3, 5]})
    b._loyalty_on_order_delivered(dict(trig10))
    data = b._load_referrals()
    mine = [c for c in data.get("coupons") or [] if c.get("pemilik") == LOYAL]
    check("loyalty milestone 10 terbit 15% lagi",
          len(mine) == 1 and mine[0].get("milestone") == 10)
    # baseline mencegah retroaktif: sudah 10 done saat deploy
    reset_files()
    install_stubs(olds + [trig10])
    set_tier_file()
    _loyalty_setup({str(LOYAL): 10})
    b._loyalty_on_order_delivered(dict(trig10))
    data = b._load_referrals()
    mine = [c for c in data.get("coupons") or [] if c.get("pemilik") == LOYAL]
    check("loyalty baseline 10 tidak retroaktif", len(mine) == 0)
    # tanpa baseline_ready tidak terbit apa pun
    reset_files()
    install_stubs([done_order(LOYAL, "GSB-L1"), done_order(LOYAL, "GSB-L2"), trig])
    set_tier_file()
    b._save_loyalty({"baseline": {}, "awarded": {}, "baseline_ready": False})
    b._loyalty_on_order_delivered(dict(trig))
    data = b._load_referrals()
    mine = [c for c in data.get("coupons") or [] if c.get("pemilik") == LOYAL]
    check("loyalty tanpa baseline tidak terbit", len(mine) == 0)
    # clawback: order pemicu di-refund -> kupon aktif dicabut
    reset_files()
    install_stubs([])
    set_tier_file()
    _loyalty_setup({str(LOYAL): 2})
    trig = done_order(LOYAL, "GSB-L3")
    install_stubs([done_order(LOYAL, "GSB-L1"), done_order(LOYAL, "GSB-L2"), trig])
    set_tier_file()
    _loyalty_setup({str(LOYAL): 2})
    b._loyalty_on_order_delivered(dict(trig))
    data = b._load_referrals()
    cid = [c for c in data.get("coupons") or [] if c.get("pemilik") == LOYAL][0]["id"]
    # tandai trigger_order_id seperti hook (hook sudah menandainya)
    check("loyalty kupon tercatat trigger order",
          [c for c in data.get("coupons") or []
           if c.get("id") == cid][0].get("trigger_order_id") == "GSB-L3")
    b._loyalty_on_order_refunded(dict(trig))
    data = b._load_referrals()
    check("loyalty clawback cabut kupon aktif",
          [c for c in data.get("coupons") or []
           if c.get("id") == cid][0].get("status") == "dicabut")


# ---------------- 4. Bukti Order di /info ----------------
def test_info_proof():
    reset_files()
    install_stubs([])
    set_tier_file()
    now = int(time.time())
    start, _end = b._wib_day_bounds(now)
    yesterday = start - 3600  # kemarin WIB
    orders = [
        done_order(111, "GSB-A", created=now - 100, delivered=now - 100,
                   qty=20, accounts_created=20),
        # PO dibuat kemarin, done hari ini -> terhitung hari ini
        done_order(222, "GSB-B", created=yesterday, delivered=now - 50,
                   qty=50, accounts_created=50),
        # done kemarin -> tidak terhitung hari ini
        done_order(333, "GSB-C", created=yesterday, delivered=yesterday,
                   qty=10, accounts_created=10),
        # dibuat hari ini tapi belum done -> tidak terhitung
        {"order_id": "GSB-D", "buyer_chat_id": 444,
         "status": "awaiting_payment_choice", "product": "regular_1d",
         "quantity": 20, "created_at": now - 10, "delivered_at": None},
    ]
    install_stubs(orders)
    set_tier_file()
    acc, done_today, total = b.order_proof_stats(now)
    check("info proof akun hari ini 70", acc == 70)
    check("info proof done hari ini 2", done_today == 2)
    check("info proof total done 3", total == 3)
    text = b.order_proof_text(now)
    check("info proof teks tanpa data pribadi",
          "GSB-A" not in text and "GSB-B" not in text
          and "111" not in text and "222" not in text)
    check("info proof teks ada angka",
          "70" in text and "3" in text)
    # testimoni: username tersensor, kosong ditangani
    check("info proof tanpa testimoni tetap jalan",
          "Testimoni" not in text)
    b._save_testimonials({"items": [
        {"id": "TESTI-1", "user_id": 999, "username": "sendycrypto",
         "text": "Akun langsung aktif, mantap!", "status": "published",
         "created_at": now - 10, "published_at": now - 10}]})
    text2 = b.order_proof_text(now)
    check("info proof testimoni tersensor",
          "se***o" in text2 and "sendycrypto" not in text2)
    # show_info menampilkan bagian Bukti Order
    b.load_users = lambda: {}
    b.show_info(NEW, "tester")
    check("show_info ada Bukti Order",
          edits and "Bukti Order" in edits[-1][1])
    check("show_info bukti tanpa nomor order",
          edits and "GSB-A" not in edits[-1][1])


# ---------------- 5. Win-back ----------------
def test_winback_select():
    now = int(time.time())
    d = 86400
    orders = [
        done_order(1001, "GSB-W1", delivered=now - 20 * d),   # target
        done_order(1002, "GSB-W2", delivered=now - 13 * d),   # terlalu baru
        done_order(1003, "GSB-W3", delivered=now - 61 * d),   # terlalu lama
        done_order(1004, "GSB-W4", delivered=now - 60 * d),   # batas 60
        done_order(1005, "GSB-W5", delivered=now - 14 * d),   # batas 14
        done_order(1006, "GSB-W6", delivered=now - 30 * d),   # ada order baru
        {"order_id": "GSB-W6B", "buyer_chat_id": 1006,
         "status": "awaiting_payment_choice", "product": "regular_1d",
         "quantity": 20, "created_at": now - 2 * d, "delivered_at": None},
        done_order(1007, "GSB-W7", delivered=now - 30 * d),   # pending aktif
        {"order_id": "GSB-W7B", "buyer_chat_id": 1007,
         "status": "preorder_waiting", "product": "regular_1d",
         "quantity": 20, "created_at": now - 2 * d, "delivered_at": None},
        done_order(ADMIN1, "GSB-W8", delivered=now - 20 * d),  # admin
        done_order(BOTID, "GSB-W9", delivered=now - 20 * d),   # akun bot
        done_order(1010, "GSB-W10", delivered=now - 10 * d),  # debounce
        done_order(1011, "GSB-W11", delivered=now - 40 * d),  # debounce habis
        {"order_id": "GSB-TEST-1", "buyer_chat_id": 1012,
         "status": "done", "product": "regular_1d", "quantity": 20,
         "created_at": now - 20 * d, "delivered_at": now - 20 * d},
        {"order_id": "GSB-W13", "buyer_chat_id": 1013,
         "status": "awaiting_payment_choice", "product": "regular_1d",
         "quantity": 20, "created_at": now - 2 * d, "delivered_at": None},
    ]
    state = {"last_sent": {str(1010): now - 10 * d, str(1011): now - 31 * d}}
    got = w.select_winback_targets(orders, state, now)
    check("winback target benar", got == [1001, 1004, 1005, 1011], str(got))
    check("winback teks tanpa nominal harga",
          "Rp" not in w.TEXT and "15%" in w.TEXT)
    check("winback teks tanpa kalimat minimal 20",
          "minimal" not in w.TEXT.lower()
          and "20 akun" not in w.TEXT)
    check("winback teks sebut kode", "WINBACK15" in w.TEXT)


def test_winback_voucher():
    reset_files()
    install_stubs([])
    vpath = os.path.join(TMP, "winback_vouchers.json")
    if os.path.exists(vpath):
        os.remove(vpath)
    orig_vf = b.VOUCHERS_FILE
    try:
        v, aksi = w.ensure_voucher(vpath)
        check("winback voucher dibuat",
              aksi == "dibuat" and v.get("code") == "WINBACK15")
        check("winback voucher 15 persen", v.get("pct") == 15)
        check("winback voucher min 20", v.get("min_qty") == 20)
        check("winback voucher scope all", v.get("scope") == "all")
        check("winback voucher berlaku 24 jam",
              abs(v.get("expires_at") - (int(time.time()) + 24 * 3600)) < 10)
        v2, aksi2 = w.ensure_voucher(vpath)
        check("winback voucher idempotent dipakai-ulang",
              aksi2 == "dipakai-ulang" and v2.get("code") == "WINBACK15")
        # kedaluwarsa -> diaktifkan ulang 24 jam
        data = b._load_vouchers()
        for vv in data.get("vouchers") or []:
            if vv.get("code") == "WINBACK15":
                vv["expires_at"] = int(time.time()) - 10
        b._save_vouchers(data)
        v3, aksi3 = w.ensure_voucher(vpath)
        check("winback voucher diaktifkan-ulang",
              aksi3 == "diaktifkan-ulang"
              and v3.get("expires_at") - int(time.time()) > 23 * 3600)
    finally:
        b.VOUCHERS_FILE = orig_vf
    # guard hari: main --dry-run di hari Rabu harus SKIP tanpa jaringan
    rc = w.main(["--dry-run"])
    check("winback main skip bukan Senin", rc == 0)


def main():
    test_reseller_prices()
    test_precedence()
    test_bundle_prices()
    test_bundle_stock_ready()
    test_bundle_create()
    test_bundle_fulfill()
    test_bundle_fulfill_partial()
    test_loyalty()
    test_info_proof()
    test_winback_select()
    test_winback_voucher()
    print("TOTAL %d passed, %d failed" % (len(PASS), len(FAIL)))
    for _attr, _orig in _ORIG.items():
        setattr(b, _attr, _orig)
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
