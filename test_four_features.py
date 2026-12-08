"""Tests for the 4 new features (Sendy 7 Des 2026 06:41 WIB):
1. pengingat kadaluarsa, 2. langganan otomatis, 3. voucher umum,
4. poin loyalitas. Profit per akun harus tetap benar di tiap jalur
diskon (voucher 10% = angka yang sama dengan Promo Setia; poin
menukar pay_total, modal tidak berubah; langganan = harga Promo Setia).

Mock-based, no RDP, no network, no Telegram. Run: python3 test_four_features.py
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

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
ADMIN = 581445854

TMP_TIER = "/tmp/test_4f_tier.json"
TMP_BAL = "/tmp/test_4f_balances.json"
TMP_REF = "/tmp/test_4f_referrals.json"
TMP_SUB = "/tmp/test_4f_subscriptions.json"
TMP_VOU = "/tmp/test_4f_vouchers.json"
TMP_PTS = "/tmp/test_4f_points.json"
for _f, _orig in ((TMP_TIER, b.PRICE_TIER_FILE), (TMP_BAL, b.USER_BALANCES_FILE),
                  (TMP_REF, b.REFERRALS_FILE), (TMP_SUB, b.SUBSCRIPTIONS_FILE),
                  (TMP_VOU, b.VOUCHERS_FILE), (TMP_PTS, b.POINTS_FILE)):
    pass
b.PRICE_TIER_FILE = TMP_TIER
b.USER_BALANCES_FILE = TMP_BAL
b.REFERRALS_FILE = TMP_REF
b.SUBSCRIPTIONS_FILE = TMP_SUB
b.VOUCHERS_FILE = TMP_VOU
b.POINTS_FILE = TMP_PTS
# Audit mendalam kedua 7 Des 2026: pin juga file yang dibaca fungsi
# ASLI (bukan fake) saat tes ditulis ulang — ceiling (dipakai
# _resolve_tipe), daily count (next_daily_order_no), states
# (_subscription_fire memulihkan draf via load/save_states).
TMP_CEIL = "/tmp/test_4f_ceiling.json"
TMP_DAILY = "/tmp/test_4f_daily.json"
TMP_STATES = "/tmp/test_4f_states.json"
b.STOCK_CEILING_FILE = TMP_CEIL
b.DAILY_COUNT_FILE = TMP_DAILY
b.STATES_FILE = TMP_STATES
TMP_CREATE = "/tmp/test_4f_create_count.json"
b.DAILY_CREATE_COUNT_FILE = TMP_CREATE
# Fungsi asli yang diganti fake oleh install_stubs — disimpan di sini
# supaya tes yang ditulis ulang bisa memakai yang asli.
_REAL_CREATE = b.create_order_and_show_qris
_REAL_PAY = b.pay_with_balance
_REAL_MM_ACCOUNT = b.mm_get_account
_REAL_MM_CREATE = b.mm_create_order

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

# ---------- stubs ----------
sent = []
edits = []
state_store = {}
orders_now = []
_test_seq = [0]
pay_calls = []
create_calls = []
pay_result = [True]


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
    pay_calls[:] = []
    create_calls[:] = []
    b.load_orders = lambda: list(orders_now)
    b.save_orders = lambda orders: _set_orders(list(orders))
    b.save_one_order = lambda o: _save_one(o)
    b.get_products = lambda force=False: [dict(p) for p in CATALOG]
    b.get_prefs = lambda chat_id: {}
    b.get_state = fake_get_state
    b.set_state = fake_set_state
    b.clear_state = lambda chat_id: state_store.pop(str(chat_id), None)
    b.is_paused = lambda product_id: False
    b.send_message = lambda cid, text, reply_markup=None, parse_mode=None: (
        sent.append((cid, text, reply_markup)) or {"ok": True})
    b.edit_nav = lambda cid, message, text, reply_markup=None, parse_mode=None, **kw: (
        edits.append((cid, text, reply_markup)) or {"ok": True})
    b.tg_call = lambda method, body=None: {"ok": True}
    b.track_user = lambda *a, **k: None
    b.send_document = lambda *a, **k: {"ok": True}
    b.delete_message = lambda cid, mid: {"ok": True}
    b.mm_get_account = lambda: {"ok": False,
                                "json": {"error": {"code": 401, "message": "x"}}}
    b.load_users = lambda: {str(NEW): {"username": "newuser"},
                            str(OLD): {"username": "olduser"}}
    b.create_order_and_show_qris = fake_create_order
    b.pay_with_balance = fake_pay_with_balance


def _set_orders(orders):
    global orders_now
    orders_now = list(orders)


def _save_one(o):
    global orders_now
    for i, x in enumerate(orders_now):
        if x.get("order_id") == o.get("order_id"):
            orders_now[i] = dict(o)
            return
    orders_now.append(dict(o))


def fake_create_order(chat_id, username, is_po=False, show_payment=True,
                      skip_coupon=False):
    _test_seq[0] += 1
    draft = state_store.get(str(chat_id), {}).get("draft") or {}
    pid = draft.get("product")
    qty = draft.get("quantity") or 0
    prod = next((p for p in CATALOG if p["id"] == pid), None)
    sell = b.sell_price_for_user(pid, qty, chat_id) if prod else 0
    modal = (prod or {}).get("price_per_account", 0) * qty
    topup = modal * 7 // 100 if b.user_price_tier(chat_id) == "old" else 0
    order = {"order_id": "GSB-TEST-%d" % _test_seq[0],
             "buyer_chat_id": chat_id, "buyer_username": username,
             "product": pid, "product_name": (prod or {}).get("name"),
             "quantity": qty, "modal_total": modal,
             "sell_each": sell, "sell_total": sell * qty,
             "topup_cost": topup, "manual_total": sell * qty + topup,
             "pay_total": sell * qty + topup, "pay_fee": 0,
             "price_tier": b.user_price_tier(chat_id),
             "status": "awaiting_payment_choice",
             "created_at": int(time.time()), "is_po": bool(is_po),
             "tipe": draft.get("tipe") or "otomatis"}
    orders_now.append(order)
    create_calls.append(order["order_id"])
    return order


def fake_pay_with_balance(chat_id, order_id):
    pay_calls.append((chat_id, order_id))
    return bool(pay_result[0])


def reset_files():
    for p in (TMP_TIER, TMP_BAL, TMP_REF, TMP_SUB, TMP_VOU, TMP_PTS,
              TMP_CEIL, TMP_DAILY, TMP_STATES, TMP_CREATE):
        if os.path.exists(p):
            os.remove(p)


def set_tier_file(grandfathered=(), flipped=()):
    b._save_price_tier({"grandfathered": {str(c): True for c in grandfathered},
                        "flipped": {str(c): True for c in flipped}})


def set_balance(cid, amount):
    bals = b._load_balances()
    bals.setdefault("users", {})[str(cid)] = {"balance": amount}
    b._save_json(b.USER_BALANCES_FILE, bals)


def done_order(cid, pid="regular_7d", qty=50, pay=39000, modal=27500,
               created=None, expires=None):
    o = {"order_id": "GSB-DONE-%s-%s" % (cid, pid),
         "buyer_chat_id": cid, "product": pid,
         "product_name": "Regular 7 Hari" if pid == "regular_7d" else pid,
         "quantity": qty, "status": "done", "pay_total": pay,
         "manual_total": pay, "modal_total": modal,
         "created_at": int(created if created is not None else time.time())}
    if expires is not None:
        o["expires_at"] = expires
    return o


# ---------- 0. harga diskon generik ----------
reset_files()
install_stubs([])
set_tier_file()
check("D1 diskon 10% 1d baru = 220 (== Promo Setia)",
      b.discounted_price("regular_1d", "new", 10) == 220)
check("D2 diskon 10% 3d/7d/Hotmail baru = 500/780/1140",
      (b.discounted_price("regular_3d", "new", 10),
       b.discounted_price("regular_7d", "new", 10),
       b.discounted_price("hotmail", "new", 10)) == (500, 780, 1140))
check("D3 diskon 10% tier lama = 180/420/720/950",
      (b.discounted_price("regular_1d", "old", 10),
       b.discounted_price("regular_3d", "old", 10),
       b.discounted_price("regular_7d", "old", 10),
       b.discounted_price("hotmail", "old", 10)) == (180, 420, 720, 950))
check("D4 diskon 15% 1d baru 200 / lama 170",
      (b.discounted_price("regular_1d", "new", 15),
       b.discounted_price("regular_1d", "old", 15)) == (200, 170))
check("D5 repeat_buyer_price + referral_coupon_price tetap sama",
      b.repeat_buyer_price("regular_1d", "new") == 220
      and b.referral_coupon_price("regular_1d", "new") == 200)

# ---------- 1. voucher: buat + validasi admin ----------
reset_files()
install_stubs([])
v, note = b.voucher_create(ADMIN, "HEMAT10", 10, 20, 30, 100)
check("V1 voucher dibuat default (10%%, min 20, 30 hari, maks 100)",
      v is not None and v["pct"] == 10 and v["min_qty"] == 20
      and v["max_uses"] == 100 and v["status"] == "aktif"
      and 29 * 86400 < v["expires_at"] - v["dibuat"] <= 30 * 86400,
      repr(v))
v2, note2 = b.voucher_create(ADMIN, "GEDE50", 50, 20, 30, 0)
check("V2 persen 50%% dijepit ke batas aman 15%%",
      v2 is not None and v2["pct"] == 15 and "15%" in note2, note2)
v3, note3 = b.voucher_create(ADMIN, "AB", 10, 20, 30, 0)
check("V3 kode terlalu pendek ditolak", v3 is None, note3)
v4, note4 = b.voucher_create(ADMIN, "HEMAT-10", 10, 20, 30, 0)
check("V4 kode karakter aneh ditolak", v4 is None, note4)
v5, note5 = b.voucher_create(ADMIN, "hemat10", 10, 20, 30, 0)
check("V5 kode duplikat (case-insensitive) ditolak", v5 is None, note5)
v6, note6 = b.voucher_create(ADMIN, "MIN5", 10, 5, 30, 0)
check("V6 min qty < 10 dijepit ke 10",
      v6 is not None and v6["min_qty"] == 10, repr(v6))

# ---------- 2. voucher: aturan berlaku ----------
reset_files()
install_stubs([])
b.voucher_create(ADMIN, "HEMAT10", 10, 20, 30, 2)
check("V7 pengguna baru + qty 20 + Regular = berlaku",
      b.voucher_applies("HEMAT10", "regular_1d", 20, NEW))
check("V8 qty di bawah min tidak berlaku",
      not b.voucher_applies("HEMAT10", "regular_1d", 10, NEW))
check("V9 GXP tidak ikut voucher",
      not b.voucher_applies("HEMAT10", "gxp_gpy", 20, NEW))
check("V10 kode tidak ada tidak berlaku",
      not b.voucher_applies("TIDAKADA", "regular_1d", 20, NEW))
install_stubs([done_order(OLD)])
check("V11 pengguna lama (sudah done) tidak berlaku",
      not b.voucher_applies("HEMAT10", "regular_1d", 20, OLD))
install_stubs([])
# kedaluwarsa: buat voucher lalu mundurkan expires_at
data = b._load_vouchers()
data["vouchers"][0]["expires_at"] = int(time.time()) - 10
b._save_vouchers(data)
check("V12 voucher kedaluwarsa tidak berlaku",
      not b.voucher_applies("HEMAT10", "regular_1d", 20, NEW))
data = b._load_vouchers()
data["vouchers"][0]["expires_at"] = int(time.time()) + 86400
data["vouchers"][0]["uses"] = 2
b._save_vouchers(data)
check("V13 kuota maks tercapai tidak berlaku",
      not b.voucher_applies("HEMAT10", "regular_1d", 20, NEW))
data = b._load_vouchers()
data["vouchers"][0]["uses"] = 0
data["vouchers"][0]["used_by"] = [NEW]
b._save_vouchers(data)
check("V14 sudah pernah pakai tidak berlaku lagi",
      not b.voucher_applies("HEMAT10", "regular_1d", 20, NEW))

# ---------- 3. voucher: urutan harga ----------
reset_files()
install_stubs([])
set_tier_file()
b.voucher_create(ADMIN, "HEMAT10", 10, 20, 30, 0)
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "voucher_code": "HEMAT10"}}
check("V15 voucher 10%% 1d baru = 220 (== Promo Setia)",
      b.sell_price_for_user("regular_1d", 20, NEW) == 220)
# 9 Des 2026: Hotmail 200 ikut reseller 12% (1120) yang menang atas
# voucher 10%; 7d qty 20 tetap voucher 10% = 780.
check("V16 voucher 10%% 7d baru = 780, Hotmail 200 reseller = 1120",
      b.sell_price_for_user("regular_7d", 20, NEW) == 780
      and b.sell_price_for_user("hotmail", 200, NEW) == 1120)
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 10,
                                   "voucher_code": "HEMAT10"}}
check("V17 qty 10 tetap promo 10pcs (Rp230), bukan voucher",
      b.sell_price_for_user("regular_1d", 10, NEW) == 230)
state_store[str(NEW)] = {"draft": {"product": "gxp_gpy", "quantity": 20,
                                   "voucher_code": "HEMAT10"}}
check("V18 GXP tidak kena voucher",
      b.sell_price_for_user("gxp_gpy", 20, NEW) == b.gxp_sell_price(tier="new"))
# voucher mengalahkan Promo Setia, tapi kupon referral mengalahkan voucher
install_stubs([done_order(OLD)])
state_store[str(OLD)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "voucher_code": "HEMAT10"}}
check("V19 pengguna lama: voucher tidak berlaku, jatuh ke Promo Setia 220",
      b.sell_price_for_user("regular_1d", 20, OLD) == 220)
# kupon aktif mengalahkan voucher
reset_files()
install_stubs([])
set_tier_file()
b.voucher_create(ADMIN, "HEMAT10", 10, 20, 30, 0)
_ref = b._load_referrals()
_ref["coupons"] = [{"id": "CPN-ABCDEF", "pemilik": NEW, "status": "aktif",
                    "diterbitkan": int(time.time()),
                    "kedaluwarsa": int(time.time()) + 86400,
                    "order_id": None, "used_order_id": None, "failed_uses": 0,
                    "referral_pengguna_baru": None}]
b._save_referrals(_ref)
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "voucher_code": "HEMAT10"}}
check("V20 kupon 15%% (200) mengalahkan voucher 10%% (220)",
      b.sell_price_for_user("regular_1d", 20, NEW) == 200)
check("V21 voucher_price_kind None kalau kupon aktif",
      b.voucher_price_kind("regular_1d", 20, NEW) is None)

# ---------- 4. voucher: hitung pakai saat done + kembalikan saat refund ----------
reset_files()
install_stubs([])
b.voucher_create(ADMIN, "HEMAT10", 10, 20, 30, 0)
o = done_order(NEW, "regular_1d", 20, pay=4400, modal=3000)
o["voucher_code"] = "HEMAT10"
o["voucher_discount"] = True
b._voucher_on_order_delivered(o)
_v = b._voucher_by_code("HEMAT10")
check("V22 done -> uses 1 + used_by berisi pembeli",
      _v["uses"] == 1 and NEW in _v["used_by"] and o.get("voucher_counted"),
      repr(_v))
b._voucher_on_order_delivered(o)
_v = b._voucher_by_code("HEMAT10")
check("V23 hook done idempotent (uses tetap 1)",
      _v["uses"] == 1)
b._voucher_on_order_refunded(o)
_v = b._voucher_by_code("HEMAT10")
check("V24 refund done -> uses kembali 0 + used_by kosong",
      _v["uses"] == 0 and NEW not in _v["used_by"]
      and not o.get("voucher_counted"), repr(_v))

# ---------- 5. voucher: baris ringkasan ----------
reset_files()
install_stubs([])
set_tier_file()
b.voucher_create(ADMIN, "HEMAT10", 10, 20, 30, 0)
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "voucher_code": "HEMAT10"}}
_txt, _pid = b.gsuite_summary_text(NEW, 20, "1", "urut")
check("V25 ringkasan Regular tampil baris voucher 10%%",
      "🎟️ Voucher: hemat 10% untuk order ini!" in _txt, _txt[:400])
# tanpa kode di draf: baris voucher tidak tampil
state_store[str(NEW)] = {"draft": {"product": "hotmail", "quantity": 200}}
_txt2 = b.hotmail_summary_text(NEW, 200)
check("V26 ringkasan Hotmail tanpa kode tidak tampil baris voucher",
      "Voucher" not in _txt2)
state_store[str(NEW)] = {"draft": {"product": "hotmail", "quantity": 200,
                                   "voucher_code": "HEMAT10"}}
_txt3 = b.hotmail_summary_text(NEW, 200)
# 9 Des 2026: Hotmail qty 200 ikut reseller 12% yang menang atas
# voucher 10%, jadi ringkasan tampil baris reseller, bukan voucher.
check("V27 ringkasan Hotmail 200 tampil baris reseller 12%% (voucher 10%% kalah)",
      "🏪 Diskon reseller: hemat 12% untuk order ini!" in _txt3, _txt3[:400])

# ---------- 6. poin: dapat + tukar ----------
reset_files()
install_stubs([])
check("P1 dapat poin = pay_total // 100 (24000 -> 240)",
      (lambda _o: (b._points_on_order_done(_o), b.get_user_points(NEW))[1])(
          done_order(NEW, "regular_1d", 20, pay=24000, modal=3000)) == 240)
check("P2 dapat poin dibulatkan ke bawah (2399 -> 23)",
      (lambda _o: (b._points_on_order_done(_o), b.get_user_points(NEW))[1])(
          done_order(NEW, "regular_1d", 20, pay=2399, modal=3000)) == 240 + 23)
check("P3 tukar: 250 poin + total 5000 -> diskon 2000, butuh 200 poin",
      b._points_redeemable(250, 5000) == (2000, 200))
check("P4 tukar: 90 poin -> tidak bisa (0, 0)",
      b._points_redeemable(90, 5000) == (0, 0))
check("P5 tukar: total < 1000 -> tidak bisa",
      b._points_redeemable(500, 500) == (0, 0))
check("P6 tukar: dibatasi total order (1000 poin, total 2500 -> 2000)",
      b._points_redeemable(1000, 2500) == (2000, 200))
check("P7 tukar: 100 poin pas = Rp1.000",
      b._points_redeemable(100, 10000) == (1000, 100))

# ---------- 7. poin: potong saat done + kembalikan saat refund ----------
reset_files()
install_stubs([])
b._add_points(NEW, 500)
o = done_order(NEW, "regular_7d", 50, pay=39000, modal=27500)
o["points_used"] = 200
o["points_discount"] = 2000
b._points_on_order_done(o)
check("P8 done: pakai 200 + dapat 390 -> saldo 500-200+390 = 690",
      b.get_user_points(NEW) == 690 and o.get("points_deducted")
      and o.get("points_awarded"), b.get_user_points(NEW))
b._points_on_order_done(o)
check("P9 hook done idempotent (saldo tetap 690)",
      b.get_user_points(NEW) == 690)
b._points_on_order_refunded(o)
check("P10 refund done: kembali 200 dipakai + tarik 390 dapat -> saldo 500",
      b.get_user_points(NEW) == 500, b.get_user_points(NEW))

# ---------- 7b. voucher + poin: end-to-end lewat fulfill asli ----------
# Audit mendalam kedua 7 Des 2026: V22-V24/P8-P10 di atas hanya
# memanggil hook langsung. Sekarang jalur penuh: order berbayar ->
# _fulfill_paid_order_inner asli (mm_create_order + mm_get_account
# di-stub ok) -> deliver_accounts asli -> hook voucher/poin.
def _mm_ok(product, quantity, idem, **kw):
    _accts = ["user%03d@x.com:pass%03d" % (i, i) for i in range(quantity)]
    return {"ok": True, "json": {"data": {
        "status": "success", "trx_id": "TRX-E2E-1",
        "accounts": _accts, "accounts_created": quantity,
        "bonus_accounts": 0, "password": "pw123",
        "domain": "x.com", "expires_at": None,
        "charged": 3000 if quantity == 20 else 27500,
        "refunded": 0}}}


reset_files()
install_stubs([])
set_tier_file()
b.voucher_create(ADMIN, "HEMAT10", 10, 20, 30, 0)
o = done_order(NEW, "regular_1d", 20, pay=4400, modal=3000)
o["status"] = "awaiting_admin"
o["auto_paid"] = True
o["paid_source"] = "karuhun"
o["voucher_code"] = "HEMAT10"
o["voucher_discount"] = True
o["sell_each"] = 220
o["topup_each"] = 0
install_stubs([o])
# install_stubs MENIMPA mm_get_account (401) — override SETELAHnya.
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": 1000000}}}
b.mm_create_order = _mm_ok
ok = b._fulfill_paid_order_inner(o["order_id"], "karuhun")
_v = b._voucher_by_code("HEMAT10")
_o = [x for x in orders_now if x["order_id"] == o["order_id"]][0]
check("V22e fulfill asli: order done + voucher uses 1 + used_by berisi pembeli",
      ok is True and _o.get("status") == "done" and _v["uses"] == 1
      and NEW in _v["used_by"], repr((_o.get("status"), _v)))
b.mm_create_order = _REAL_MM_CREATE
# poin end-to-end: pakai 200 + dapat 390 -> 690, lewat fulfill asli
reset_files()
install_stubs([])
set_tier_file()
b._add_points(NEW, 500)
o = done_order(NEW, "regular_7d", 50, pay=39000, modal=27500)
o["status"] = "awaiting_admin"
o["auto_paid"] = True
o["paid_source"] = "karuhun"
o["points_used"] = 200
o["points_discount"] = 2000
o["sell_each"] = 780
o["topup_each"] = 0
install_stubs([o])
# install_stubs MENIMPA mm_get_account (401) — override SETELAHnya.
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": 1000000}}}
b.mm_create_order = _mm_ok
ok = b._fulfill_paid_order_inner(o["order_id"], "karuhun")
_o = [x for x in orders_now if x["order_id"] == o["order_id"]][0]
check("P8e fulfill asli: order done + poin 500-200+390 = 690",
      ok is True and _o.get("status") == "done"
      and b.get_user_points(NEW) == 690, repr((_o.get("status"),
                                                b.get_user_points(NEW))))
b.mm_create_order = _REAL_MM_CREATE

# ---------- 8. poin: layar bayar + tombol pakai/batal ----------
reset_files()
install_stubs([])
set_tier_file()
b._add_points(NEW, 250)
o = {"order_id": "GSB-PAY-1", "buyer_chat_id": NEW, "product": "regular_1d",
     "product_name": "Regular 1 Hari", "quantity": 20,
     "pay_total": 4400, "manual_total": 4400,
     "status": "awaiting_payment_choice", "created_at": int(time.time())}
install_stubs([o])
b.show_payment_choice(NEW, o, orders_now)
_last = sent[-1]
check("P11 layar bayar tampil tombol Pakai Poin (hemat Rp2.000)",
      any("Pakai Poin" in (btn.get("text") or "")
          for row in (_last[2] or {}).get("inline_keyboard", [])
          for btn in row) and "⭐ Poin kamu: 250 poin" in _last[1],
      _last[1][:300])
# ketuk pakai poin lewat callback
b.handle_callback({"id": "q1", "data": "pay:points:GSB-PAY-1",
                   "message": {"message_id": 5, "chat": {"id": NEW}},
                   "from": {"username": "newuser"}})
_o = b.find_order(orders_now, "GSB-PAY-1")
check("P12 pakai poin: total 4400 -> 2400, points_used 200",
      _o["manual_total"] == 2400 and _o["pay_total"] == 2400
      and _o["points_used"] == 200 and _o["points_discount"] == 2000,
      repr(_o))
b.handle_callback({"id": "q2", "data": "pay:points:off:GSB-PAY-1",
                   "message": {"message_id": 5, "chat": {"id": NEW}},
                   "from": {"username": "newuser"}})
_o = b.find_order(orders_now, "GSB-PAY-1")
check("P13 batal pakai poin: total kembali 4400, points_used 0",
      _o["manual_total"] == 4400 and _o["pay_total"] == 4400
      and _o["points_used"] == 0, repr(_o))
# poin < 100: tombol tidak tampil
reset_files()
install_stubs([o])
b._add_points(NEW, 50)
b.show_payment_choice(NEW, o, orders_now)
_last = sent[-1]
check("P14 poin 50: tombol Pakai Poin tidak tampil",
      not any("Pakai Poin" in (btn.get("text") or "")
              for row in (_last[2] or {}).get("inline_keyboard", []) for btn in row))

# ---------- 9. poin: reprice kupon gagal tetap menjaga diskon poin ----------
reset_files()
install_stubs([done_order(OLD)])
set_tier_file()
o = {"order_id": "GSB-REP-1", "buyer_chat_id": OLD, "product": "regular_7d",
     "quantity": 50, "modal_total": 27500, "coupon_id": "CPN-TIDAKADA",
     "points_used": 100, "points_discount": 1000, "price_tier": "new"}
b._reprice_order_without_coupon(o)
# gross-up iPaymu di env tes (Karuhun mati): pay = gross_up(39000 - 1000).
# Audit mendalam kedua 7 Des 2026, R5: diskon poin dikurangi dari NET
# dulu lalu gross-up ulang — dulu pay = gross_up(39000) - 1000, merchant
# rugi fee atas Rp1.000 yang tidak pernah diterima.
_exp_pay, _exp_fee = (b.ipaymu_gross_up(38000)
                      if not (b.KARUHUN_ENABLED and not b.IPAYMU_ENABLED)
                      else (38000, 0))
check("P15 reprice tanpa kupon: harga Promo Setia 780x50=39000 lalu -1000 poin",
      o["sell_each"] == 780 and o["manual_total"] == 38000
      and o["pay_total"] == _exp_pay, repr(o))

# ---------- 10. langganan: buat + validasi ----------
reset_files()
install_stubs([])
sub, err = b.subscription_create(NEW, "regular_7d", 50)
check("S1 langganan 7d x50 dibuat: interval 7, next_due ~7 hari lagi",
      sub is not None and sub["interval_days"] == 7
      and 6 * 86400 < sub["next_due"] - sub["dibuat"] <= 7 * 86400
      and sub["status"] == "aktif", repr(sub))
sub2, err2 = b.subscription_create(NEW, "regular_7d", 20)
check("S2 satu produk satu langganan aktif (duplikat ditolak)",
      sub2 is None and err2 is not None, str(err2))
sub3, err3 = b.subscription_create(NEW, "hotmail", 200)
check("S3 Hotmail tidak bisa dilanggan", sub3 is None, str(err3))
sub4, err4 = b.subscription_create(NEW, "regular_1d", 5)
check("S4 jumlah < 10 ditolak", sub4 is None, str(err4))
sub5, err5 = b.subscription_create(NEW, "regular_1d", 20)
check("S5 produk lain boleh (1d x20, interval 1)",
      sub5 is not None and sub5["interval_days"] == 1, repr(sub5))

# ---------- 11. langganan: sapuan jatuh tempo ----------
# Audit mendalam kedua 7 Des 2026: S6/S7/S12 lama memakai
# fake_create_order/fake_pay_with_balance yang meniru perilaku
# (tidak pernah menjalankan fungsi asli, tidak ada assert saldo
# berubah). Sekarang memakai create_order_and_show_qris +
# pay_with_balance ASLI (hanya mm_get_account yang di-stub ok,
# seperti test lain) + assert saldo benar-benar terpotong.
reset_files()
install_stubs([])
set_tier_file()
set_balance(NEW, 100000)
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": 1000000}}}
b.create_order_and_show_qris = _REAL_CREATE
b.pay_with_balance = _REAL_PAY
sub, _ = b.subscription_create(NEW, "regular_7d", 50)
# buat jatuh tempo sekarang
_data = b._load_subscriptions()
_data["subscriptions"][0]["next_due"] = int(time.time()) - 10
b._save_subscriptions(_data)
n = b.subscription_sweep_once()
_sub = b._load_subscriptions()["subscriptions"][0]
_made = [o for o in orders_now
         if o.get("order_id") == _sub.get("last_order_id")]
check("S6 sapuan (fungsi asli): 1 langganan diproses, order dibuat + dibayar saldo",
      n == 1 and len(_made) == 1
      and _made[0].get("manual_total") == 43500
      and _made[0].get("modal_total") == 27500
      and _made[0].get("status") in ("awaiting_admin", "preorder_waiting")
      and _made[0].get("auto_paid") is True
      and b.get_user_balance(NEW) == 100000 - 43500
      and _sub["last_order_id"] == _made[0]["order_id"],
      repr((_made, b.get_user_balance(NEW), _sub)))
check("S7 next_due maju 7 hari dari sekarang (tanpa kejar ketinggalan)",
      6 * 86400 < _sub["next_due"] - int(time.time()) <= 7 * 86400,
      _sub["next_due"] - int(time.time()))
check("S8 pembeli dikabari langganan jalan",
      any("Langganan jalan" in t for _, t, _ in sent))
# saldo kurang -> lewati + kabari sekali, tanpa order
reset_files()
install_stubs([])
set_tier_file()
set_balance(NEW, 1000)
sub, _ = b.subscription_create(NEW, "regular_7d", 50)
_data = b._load_subscriptions()
_data["subscriptions"][0]["next_due"] = int(time.time()) - 10
b._save_subscriptions(_data)
n = b.subscription_sweep_once()
_sub = b._load_subscriptions()["subscriptions"][0]
check("S9 saldo kurang: tidak ada order, kabari sekali, next_due maju",
      n == 0 and len(create_calls) == 0
      and any("dilewati siklus ini: saldo kamu kurang" in t for _, t, _ in sent)
      and _sub["next_due"] > int(time.time()), repr(_sub))
# pesanan aktif -> lewati tanpa order baru
reset_files()
install_stubs([{"order_id": "GSB-PEND-1", "buyer_chat_id": NEW,
                "product": "regular_1d", "quantity": 20,
                "status": "awaiting_payment_choice",
                "created_at": int(time.time())}])
set_tier_file()
sub, _ = b.subscription_create(NEW, "regular_7d", 50)
_data = b._load_subscriptions()
_data["subscriptions"][0]["next_due"] = int(time.time()) - 10
b._save_subscriptions(_data)
n = b.subscription_sweep_once()
check("S10 ada pesanan aktif: langganan dilewati, tidak ada order baru",
      n == 0 and len(create_calls) == 0)
# belum jatuh tempo -> diam
reset_files()
install_stubs([])
set_tier_file()
sub, _ = b.subscription_create(NEW, "regular_7d", 50)
n = b.subscription_sweep_once()
check("S11 belum jatuh tempo: sapuan 0, tidak ada order",
      n == 0 and len(create_calls) == 0)
# bayar gagal -> order baru dibatalkan (tidak nyangkut)
# (fungsi asli: hanya pemotong saldo yang dibuat gagal — fault
# injection satu primitif, bukan fake seluruh alur bayar)
reset_files()
install_stubs([])
set_tier_file()
set_balance(NEW, 100000)
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": 1000000}}}
b.create_order_and_show_qris = _REAL_CREATE
b.pay_with_balance = _REAL_PAY
_real_debit = b._debit_balance_for_order
b._debit_balance_for_order = lambda *a, **k: False
sub, _ = b.subscription_create(NEW, "regular_7d", 50)
_data = b._load_subscriptions()
_data["subscriptions"][0]["next_due"] = int(time.time()) - 10
b._save_subscriptions(_data)
b.subscription_sweep_once()
b._debit_balance_for_order = _real_debit
_made = [o for o in orders_now if o.get("product") == "regular_7d"]
check("S12 bayar gagal: order baru dibatalkan, next_due tetap maju, saldo utuh",
      _made and _made[0]["status"] == "cancelled"
      and b._load_subscriptions()["subscriptions"][0]["next_due"] > int(time.time())
      and b.get_user_balance(NEW) == 100000,
      repr(_made))
# harga langganan = harga Promo Setia (profit per akun benar)
reset_files()
install_stubs([done_order(OLD)])
set_tier_file()
check("S13 harga langganan 7d = Promo Setia 780 (untung 184,90/akun)",
      b.sell_price_for_user("regular_7d", 50, OLD) == 780)
check("S14 expected charge 7d x50 = 39000 (tanpa topup tier baru)",
      b._subscription_expected_charge(OLD, "regular_7d", 50, CATALOG[2]) == 39000)
# batal via callback
reset_files()
install_stubs([])
sub, _ = b.subscription_create(NEW, "regular_7d", 50)
b.handle_callback({"id": "q1", "data": "sub:cancel_yes:%s" % sub["id"],
                   "message": {"message_id": 5, "chat": {"id": NEW}},
                   "from": {"username": "newuser"}})
check("S15 batal via callback: status dibatalkan",
      b._load_subscriptions()["subscriptions"][0]["status"] == "dibatalkan")

# ---------- 12. pengingat kadaluarsa ----------
reset_files()
install_stubs([])
NOW = int(time.time())
# habis 12 jam lagi (dari expires_at ISO)
import datetime as _dt
_exp12 = _dt.datetime.fromtimestamp(NOW + 12 * 3600, _dt.timezone.utc).isoformat()
o1 = done_order(NEW, "regular_7d", 50, pay=39000, modal=27500,
                created=NOW - 6 * 86400, expires=_exp12)
install_stubs([o1])
n = b.expiry_reminder_sweep_once(NOW)
check("R1 habis 12 jam lagi -> 1 pengingat terkirim + flag",
      n == 1 and orders_now[0].get("expiry_reminded")
      and any("hampir habis" in t for _, t, _ in sent), repr(sent))
n = b.expiry_reminder_sweep_once(NOW)
check("R2 sapuan kedua: tidak kirim ulang (sekali per order)",
      n == 0)
# habis 30 jam lagi -> belum waktunya
_exp30 = _dt.datetime.fromtimestamp(NOW + 30 * 3600, _dt.timezone.utc).isoformat()
o2 = done_order(NEW, "regular_7d", 50, pay=39000, modal=27500,
                created=NOW - 6 * 86400, expires=_exp30)
install_stubs([o2])
check("R3 habis 30 jam lagi -> belum diingatkan",
      b.expiry_reminder_sweep_once(NOW) == 0)
# sudah habis -> tidak diingatkan
_exp_past = _dt.datetime.fromtimestamp(NOW - 3600, _dt.timezone.utc).isoformat()
o3 = done_order(NEW, "regular_7d", 50, pay=39000, modal=27500,
                created=NOW - 8 * 86400, expires=_exp_past)
install_stubs([o3])
check("R4 sudah habis -> tidak diingatkan",
      b.expiry_reminder_sweep_once(NOW) == 0)
# fallback created_at + durasi (tanpa expires_at): 7d dibuat 6,5 hari lalu
o4 = done_order(NEW, "regular_7d", 50, pay=39000, modal=27500,
                created=NOW - int(6.5 * 86400))
install_stubs([o4])
check("R5 tanpa expires_at: fallback created+7 hari -> diingatkan",
      b.expiry_reminder_sweep_once(NOW) == 1)
# Hotmail tidak punya masa aktif
o5 = done_order(NEW, "hotmail", 200, pay=254000, modal=160000,
                created=NOW - 30 * 86400)
install_stubs([o5])
check("R6 Hotmail tidak diingatkan (tanpa masa aktif)",
      b.expiry_reminder_sweep_once(NOW) == 0)
# order belum done tidak diingatkan
o6 = done_order(NEW, "regular_7d", 50, pay=39000, modal=27500,
                created=NOW - 6 * 86400, expires=_exp12)
o6["status"] = "awaiting_karuhun"
install_stubs([o6])
check("R7 order belum done tidak diingatkan",
      b.expiry_reminder_sweep_once(NOW) == 0)
# tombol order ulang = reorder:<order_id>
install_stubs([o1])
o1.pop("expiry_reminded", None)
b.expiry_reminder_sweep_once(NOW)
_last = sent[-1]
check("R8 pengingat bawa tombol Order Lagi (reorder:<id>)",
      any("reorder:%s" % o1["order_id"] in (btn.get("callback_data") or "")
          for row in (_last[2] or {}).get("inline_keyboard", []) for btn in row),
      repr(_last[2]))

# ---------- 13. profit per akun tetap benar ----------
# Audit mendalam kedua 7 Des 2026: F1/F2/F3 lama palsu — F3 hanya
# dict literal + aritmetika (tidak memanggil fungsi bot sama sekali),
# F1/F2 menghitung untung dari angka literal. Sekarang harga jual
# dari fungsi bot asli + modal dari katalog asli + biaya all-in dari
# rumus yang dipakai kode (modal x 1,082, dipakai _points_redeemable).
reset_files()
install_stubs([])
set_tier_file()
b.voucher_create(ADMIN, "HEMAT10", 10, 20, 30, 0)
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "voucher_code": "HEMAT10"}}
_sell = b.sell_price_for_user("regular_1d", 20, NEW)
_modal_each = next(p["price_per_account"] for p in CATALOG
                   if p["id"] == "regular_1d")
_all_in_20 = _modal_each * 20 * 1082 // 1000
check("F1 voucher 10%% 1d baru: jual 220/akun, untung 57,70/akun (== Promo Setia)",
      _sell == 220 and round(_sell - _all_in_20 / 20, 2) == 57.70,
      "sell=%s all_in_20=%s" % (_sell, _all_in_20))
_kupon = b.discounted_price("regular_1d", "old", 15)
check("F2 kupon 15%% 1d tier lama 170 masih untung (biaya all-in 162,30/akun)",
      _kupon == 170 and _kupon - 150 * 1082 // 1000 > 0,
      str(_kupon))
# F3 (ditulis ulang): jalur ASLI — buat order 7d x50 lewat
# create_order_and_show_qris asli, pakai poin lewat callback
# pay:points: asli, lalu cek manual_total/pay_total turun dan
# modal_total tetap.
reset_files()
install_stubs([])
set_tier_file()
b._add_points(NEW, 500)
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": 1000000}}}
b.create_order_and_show_qris = _REAL_CREATE
b.pay_with_balance = _REAL_PAY
state_store[str(NEW)] = {"draft": {"product": "regular_7d", "quantity": 50,
                                   "dur": "7", "tipe": "otomatis"}}
_o3 = b.create_order_and_show_qris(NEW, "newuser")
check("F3a order asli 7d x50 dibuat (manual 43500 list, modal 27500)",
      _o3 is not None and _o3.get("manual_total") == 43500
      and _o3.get("modal_total") == 27500, repr(_o3))
if _o3:
    b.handle_callback({"id": "q1", "data": "pay:points:%s" % _o3["order_id"],
                       "message": {"message_id": 5, "chat": {"id": NEW}},
                       "from": {"id": NEW, "username": "newuser"}})
    _o3b = [o for o in orders_now
            if o["order_id"] == _o3["order_id"]][0]
    check("F3 poin: pay_total berkurang 5000, modal_total tidak berubah",
          _o3b.get("points_used") == 500
          and _o3b.get("points_discount") == 5000
          and _o3b.get("manual_total") == 38500
          and _o3b.get("pay_total") == 39525
          and _o3b.get("modal_total") == 27500, repr(_o3b))

# ---------- 14. alur callback + input ----------
def cb(data, cid, username="newuser"):
    b.handle_callback({"id": "q1", "data": data,
                       "message": {"message_id": 5, "chat": {"id": cid}},
                       "from": {"id": cid, "username": username}})


reset_files()
install_stubs([])
set_tier_file()
cb("sub:new", NEW)
check("C1 sub:new tampilkan pilih produk",
      "Buat Langganan" in edits[-1][1]
      and any("Regular 7 Hari" in (btn.get("text") or "")
              for row in (edits[-1][2] or {}).get("inline_keyboard", [])
              for btn in row))
cb("sub:prod:regular_7d", NEW)
check("C2 sub:prod tampilkan pilih jumlah",
      "Buat Langganan" in edits[-1][1] and "7 Hari" in edits[-1][1])
cb("sub:qty:regular_7d:50", NEW)
check("C3 sub:qty tampilkan konfirmasi + harga siklus Rp43.500 (pengguna baru = harga list)",
      "Konfirmasi Langganan" in edits[-1][1] and "Rp43.500" in edits[-1][1],
      edits[-1][1][:400])
cb("sub:confirm:regular_7d:50", NEW)
_subs = b._load_subscriptions()["subscriptions"]
check("C4 sub:confirm buat langganan aktif + kabari",
      len(_subs) == 1 and _subs[0]["product"] == "regular_7d"
      and _subs[0]["quantity"] == 50
      and any("Langganan aktif" in t for _, t, _ in sent))
# pembeli lama: konfirmasi tampilkan harga Promo Setia Rp39.000
install_stubs([done_order(OLD)])
cb("sub:qty:regular_7d:50", OLD)
check("C4b pembeli lama: konfirmasi tampilkan harga Promo Setia Rp39.000",
      "Rp39.000" in edits[-1][1], edits[-1][1][:400])
cb("sub:list", NEW)
check("C5 sub:list tampilkan langganan aktif",
      "Regular 7 Hari" in edits[-1][1] and "50 akun" in edits[-1][1])
# voucher:enter -> ketik kode -> draf tersimpan + ringkasan tampil voucher
reset_files()
install_stubs([])
set_tier_file()
b.voucher_create(ADMIN, "HEMAT10", 10, 20, 30, 0)
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "dur": "1", "tipe": "otomatis"}}
cb("voucher:enter", NEW)
check("C6 voucher:enter minta ketik kode",
      any("Ketik kode voucher" in t for _, t, _ in sent)
      and state_store[str(NEW)].get("input") == "voucher")
b.handle_input_state(NEW, "newuser", "hemat10")
check("C7 ketik kode (huruf kecil) diterima + ringkasan tampil voucher",
      state_store[str(NEW)].get("draft", {}).get("voucher_code") == "HEMAT10"
      and "🎟️ Voucher: hemat 10% untuk order ini!" in edits[-1][1],
      edits[-1][1][:300])
# kode salah -> pesan gagal, input tetap menunggu
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "dur": "1", "tipe": "otomatis"},
                         "input": "voucher"}
b.handle_input_state(NEW, "newuser", "SALAH99")
check("C8 kode salah: pesan gagal + input tetap menunggu ketik lagi",
      any("tidak ditemukan" in t for _, t, _ in sent)
      and state_store[str(NEW)].get("input") == "voucher")
# admin buat voucher lewat input
reset_files()
install_stubs([])
state_store[str(ADMIN)] = {"input": "voucher_create"}
b.handle_input_state(ADMIN, "admin", "HEMAT10 10 20 30 100")
_v = b._voucher_by_code("HEMAT10")
check("C9 admin ketik HEMAT10 10 20 30 100 -> voucher dibuat",
      _v is not None and _v["pct"] == 10 and _v["max_uses"] == 100
      and state_store.get(str(ADMIN), {}).get("input") is None, repr(_v))
# layar admin voucher
cb("voucher:admin", ADMIN, username="admin")
check("C10 layar admin voucher tampilkan HEMAT10",
      "HEMAT10" in edits[-1][1] and "hemat 10%" in edits[-1][1])
# menu utama ada tombol Akun Saya; Langganan keluar ke beranda, Testimoni
# masuk ke Akun Saya (tukar posisi, Sendy 8 Des 2026 11:53 WIB)
reset_files()
install_stubs([])
_kb = b.main_menu_keyboard(NEW)
_flat = [btn.get("text") for row in _kb["inline_keyboard"] for btn in row]
check("C11 menu utama ada tombol Akun Saya + Langganan di beranda",
      "👤 Akun Saya" in _flat and "🔁 Langganan" in _flat, repr(_flat))
edits.clear()
b.show_account(NEW)
_flat_acc = [btn.get("text") for row in
             (edits[-1][2] or {}).get("inline_keyboard", []) for btn in row]
check("C11b menu Akun Saya ada tombol Testimoni, Langganan sudah keluar",
      "⭐ Testimoni" in _flat_acc and "🔁 Langganan" not in _flat_acc, repr(_flat_acc))
# batal langganan: pesan konfirmasi diedit jadi daftar (tidak dihapus)
reset_files()
install_stubs([])
set_tier_file()
_sub, _ = b.subscription_create(NEW, "regular_7d", 50)
cb("sub:cancel:%s" % _sub["id"], NEW)
cb("sub:cancel_yes:%s" % _sub["id"], NEW)
check("C12 batal langganan: daftar refresh (tidak ada langganan aktif)",
      "Belum ada langganan aktif" in edits[-1][1]
      and any("Langganan dibatalkan" in t for _, t, _ in sent),
      edits[-1][1][:300])
# hapus voucher: pesan konfirmasi diedit jadi daftar (tidak dihapus)
reset_files()
install_stubs([])
b.voucher_create(ADMIN, "HEMAT10", 10, 20, 30, 0)
cb("voucher:del:HEMAT10", ADMIN, username="admin")
cb("voucher:del_yes:HEMAT10", ADMIN, username="admin")
check("C13 hapus voucher: daftar refresh (HEMAT10 hilang)",
      "HEMAT10" not in edits[-1][1]
      and any("dihapus" in t for _, t, _ in sent),
      edits[-1][1][:300])

print("%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED: %s" % FAIL)
    sys.exit(1)
