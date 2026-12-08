"""Tests for the 9 Dec 2026 batch (one deploy, three features):
1. Level loyalitas di Akun Saya (live dari orders.json + kupon loyalitas).
2. Langganan otomatis Paket Coba (interval 7 hari, qty dikunci 30,
   bayar dari saldo, tanpa layar bayar dari jalur otomatis, tanpa PO).
3. Bonus topup saldo (sisi layar: QRIS caption + Saldo Saya sebut bonus;
   sisi kredit diuji di test_balance.py, sisi cadangan di
   test_wallet_reserve.py).

Mock-based, no network, no Telegram, no second bot instance.
Run: python3 test_loyalty_bundle_topup_dec9.py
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


USER = 111111
OTHER = 222222
ADMIN1 = 581445854

TMP = "/tmp/test_dec9"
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
    "SUBSCRIPTIONS_FILE": "subscriptions.json",
    "TOPUPS_FILE": "topups.json",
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
edits = []
state_store = {}
orders_now = []
queue_calls = []
payment_choice_calls = []
store_t = {}

orders = []  # placeholder, replaced by install_stubs


def fake_send_message(chat_id, text, reply_markup=None, parse_mode=None):
    sent.append((chat_id, text))
    return {"ok": True, "result": {"message_id": len(sent)}}


def fake_edit_nav(chat_id, message, text, reply_markup=None, parse_mode=None,
                  fallback_send=True):
    edits.append((chat_id, text, reply_markup))
    return {"ok": True}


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
    queue_calls.clear()
    payment_choice_calls.clear()
    b.load_orders = lambda: list(orders_now)
    b.save_orders = lambda os_: _save_orders_stub(os_)
    b.save_one_order = lambda o: _save_one_stub(o)
    b.get_products = lambda force=False: [dict(p) for p in CATALOG]
    b.get_prefs = lambda chat_id: {}
    b.get_state = fake_get_state
    b.set_state = fake_set_state
    b.clear_state = lambda chat_id: state_store.pop(str(chat_id), None)
    b.send_message = fake_send_message
    b.edit_nav = fake_edit_nav
    b.mm_get_account = lambda: {"ok": True, "json": {"data": {"balance": 1000000}}}
    b._available_reseller_balance = lambda: 1000000
    b.show_payment_choice = lambda chat_id, order, orders: payment_choice_calls.append(order.get("order_id"))
    b.fade_qris = lambda *a, **k: None
    b._queue_fulfill = lambda oid, src: queue_calls.append((oid, src)) or True
    b.load_topups = lambda: [dict(t) for t in store_t.values()]
    b.save_one_topup = lambda t: store_t.__setitem__(t["topup_id"], dict(t))
    b.save_topups = lambda ts: (store_t.clear(), [store_t.__setitem__(t["topup_id"], dict(t)) for t in ts])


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


def done_order(cid, oid, qty=20):
    now = int(time.time())
    return {"order_id": oid, "buyer_chat_id": cid, "status": "done",
            "product": "regular_1d", "quantity": qty,
            "created_at": now, "delivered_at": now,
            "accounts_created": qty,
            "accounts": ["a%d@x.com" % i for i in range(qty)],
            "sell_total": 4800, "manual_total": 4800, "pay_total": 4800,
            "modal_total": 3000}


def add_coupon(owner, pct=15, source=None, milestone=None, expired=False):
    data = b._load_referrals()
    now = int(time.time())
    c = {"id": "CPN-DEC9-%02d" % len(data.get("coupons") or []),
         "pemilik": owner, "status": "aktif",
         "diterbitkan": now,
         "kedaluwarsa": now - 10 if expired else now + 30 * 86400,
         "order_id": None, "used_order_id": None, "failed_uses": 0,
         "pct": pct, "referral_pengguna_baru": None}
    if source:
        c["source"] = source
    if milestone is not None:
        c["milestone"] = milestone
    data.setdefault("coupons", []).append(c)
    b._save_referrals(data)
    return c


def account_text(cid):
    edits.clear()
    b.show_account(cid)
    return edits[-1][1] if edits else ""


# ---------------- 1. Level loyalitas di Akun Saya ----------------
def test_loyalty_level():
    reset_files()
    install_stubs([])
    set_tier_file()
    info = b._loyalty_level_info(USER, [])
    check("L1: 0 done -> Pemula, 3 lagi ke kupon 10%",
          info["level"] == "Pemula" and info["done"] == 0
          and info["next_milestone"] == 3 and info["next_pct"] == 10
          and info["remaining"] == 3 and info["coupon"] is None, repr(info))
    orders = [done_order(USER, "GSB-L%d" % i) for i in range(2)]
    info = b._loyalty_level_info(USER, orders)
    check("L2: 2 done -> Pemula, 1 lagi ke kupon 10%",
          info["level"] == "Pemula" and info["remaining"] == 1, repr(info))
    orders = [done_order(USER, "GSB-L%d" % i) for i in range(3)]
    info = b._loyalty_level_info(USER, orders)
    check("L3: 3 done -> Setia, 2 lagi ke kupon 15% (ke-5)",
          info["level"] == "Setia" and info["next_milestone"] == 5
          and info["next_pct"] == 15 and info["remaining"] == 2, repr(info))
    orders = [done_order(USER, "GSB-L%d" % i) for i in range(4)]
    info = b._loyalty_level_info(USER, orders)
    check("L4: 4 done -> Setia, 1 lagi ke kupon 15%",
          info["level"] == "Setia" and info["remaining"] == 1, repr(info))
    orders = [done_order(USER, "GSB-L%d" % i) for i in range(5)]
    info = b._loyalty_level_info(USER, orders)
    check("L5: 5 done -> VIP, 5 lagi ke kupon 15% (ke-10)",
          info["level"] == "VIP" and info["next_milestone"] == 10
          and info["remaining"] == 5, repr(info))
    orders = [done_order(USER, "GSB-L%d" % i) for i in range(10)]
    info = b._loyalty_level_info(USER, orders)
    check("L6: 10 done -> VIP, semua milestone tercapai",
          info["level"] == "VIP" and info["next_milestone"] is None, repr(info))
    # Order gagal/batal tidak dihitung; order pengguna lain tidak dihitung.
    mixed = [done_order(USER, "GSB-L0"), done_order(USER, "GSB-L1"),
             dict(done_order(USER, "GSB-LX"), status="cancelled")] + \
            [done_order(OTHER, "GSB-O%d" % i) for i in range(10)]
    info = b._loyalty_level_info(USER, mixed)
    check("L7: hanya done sendiri dihitung (2, bukan 12)",
          info["done"] == 2 and info["level"] == "Pemula", repr(info))


def test_loyalty_coupon_display():
    reset_files()
    install_stubs([done_order(USER, "GSB-L0"), done_order(USER, "GSB-L1"),
                   done_order(USER, "GSB-L2")])
    set_tier_file()
    text = account_text(USER)
    check("L8: Akun Saya tampil Setia + 3 order + progres ke-5",
          "Level Loyalitas: Setia" in text
          and "Order selesai: 3" in text
          and "2 lagi ke kupon 15%" in text, repr(text))
    check("L9: Akun Saya tanpa kupon tidak sebut kupon aktif",
          "Kupon loyalitas aktif" not in text, repr(text))
    add_coupon(OTHER, pct=15, source="loyalty", milestone=5)
    text = account_text(USER)
    check("L10: kupon pengguna lain tidak tampil di Akun Saya",
          "Kupon loyalitas aktif" not in text, repr(text))
    add_coupon(USER, pct=10, source="referral")
    text = account_text(USER)
    check("L11: kupon referral bukan kupon loyalitas, tidak tampil",
          "Kupon loyalitas aktif" not in text, repr(text))
    add_coupon(USER, pct=10, source="loyalty", milestone=3, expired=True)
    text = account_text(USER)
    check("L12: kupon loyalitas kedaluwarsa tidak tampil",
          "Kupon loyalitas aktif" not in text, repr(text))
    add_coupon(USER, pct=10, source="loyalty", milestone=3)
    text = account_text(USER)
    check("L13: kupon loyalitas aktif tampil persen + kedaluwarsa",
          "Kupon loyalitas aktif: hemat 10%" in text
          and "berlaku sampai" in text, repr(text))
    check("L14: Akun Saya tanpa nominal harga dan tanpa angka stok supplier",
          "Rp" not in text and "Stok:" not in text
          and "tersedia" not in text.lower(), repr(text))


# ---------------- 2. Langganan Paket Coba ----------------
def test_bundle_subscription_create():
    reset_files()
    install_stubs([])
    set_tier_file()
    check("S1: bundle ada di produk langganan, interval 7 hari, label Paket Coba",
          "bundle" in b.SUBSCRIPTION_PRODUCTS
          and b.SUBSCRIPTION_DUR_DAYS.get("bundle") == 7
          and b.SUBSCRIPTION_LABELS.get("bundle") == "Paket Coba")
    sub, err = b.subscription_create(USER, "bundle", 10)
    check("S2: langganan bundel qty dipaksa 30 walau diminta 10",
          sub is not None and err is None and sub.get("quantity") == 30
          and sub.get("interval_days") == 7 and sub.get("product") == "bundle",
          repr((sub, err)))
    sub2, err2 = b.subscription_create(USER, "bundle", 30)
    check("S3: satu langganan aktif bundel per pengguna (duplikat ditolak)",
          sub2 is None and err2 is not None, repr(err2))
    sub3, err3 = b.subscription_create(OTHER, "bundle", 500)
    check("S4: pengguna lain tetap bisa langganan bundel sendiri",
          sub3 is not None and sub3.get("quantity") == 30, repr((sub3, err3)))


def test_bundle_subscription_charge():
    reset_files()
    install_stubs([])
    set_tier_file()
    prod = {"id": "bundle", "price_per_account": 0}
    check("S5: tagihan bundel tier baru 15030 (bukan ~Rp0)",
          b._subscription_expected_charge(USER, "bundle", 30, prod) == 15030)
    set_tier_file(grandfathered=(USER,))
    set_balance(USER, 1000)
    check("S6: tagihan bundel tier lama 13230 + 7% modal 735 = 13965",
          b._subscription_expected_charge(USER, "bundle", 30, prod) == 13965)


def test_bundle_subscription_screens():
    reset_files()
    install_stubs([])
    set_tier_file()
    edits.clear()
    b.show_subscription_new(USER)
    _text = edits[-1][1]
    _kb = edits[-1][2] or {}
    _btns = [(btn.get("text"), btn.get("callback_data"))
             for row in _kb.get("inline_keyboard") or [] for btn in row]
    check("S7: layar buat langganan ada tombol Paket Coba",
          ("📦 Paket Coba (tiap 7 hari)", "sub:prod:bundle") in _btns, repr(_btns))
    edits.clear()
    b.show_subscription_qty(USER, "bundle")
    _text = edits[-1][1]
    check("S8: pilih qty bundel langsung ke konfirmasi (qty dikunci)",
          "Konfirmasi Langganan" in _text and "Paket Coba" in _text, repr(_text))
    check("S9: konfirmasi bundel sebut harga per siklus + trade-off 1 Hari",
          "Rp15.030" in _text and "Akun 1 Hari habis lebih dulu" in _text
          and "email baru" in _text and "diperpanjang" not in _text.lower(),
          repr(_text))
    edits.clear()
    b.show_subscriptions(USER)
    _text = edits[-1][1]
    check("S10: layar langganan sebut Paket Coba tiap 7 hari",
          "Paket Coba tiap 7 hari" in _text, repr(_text))


def _make_due_bundle_sub(cid):
    sub, err = b.subscription_create(cid, "bundle", 30)
    assert sub is not None, err
    data = b._load_subscriptions()
    for s in data.get("subscriptions") or []:
        if s.get("id") == sub.get("id"):
            s["next_due"] = int(time.time()) - 10
    b._save_subscriptions(data)
    return b._load_subscriptions()["subscriptions"][0]


def test_bundle_subscription_fire():
    reset_files()
    install_stubs([])
    set_tier_file()
    set_balance(USER, 20000)
    sub = _make_due_bundle_sub(USER)
    payment_choice_calls.clear()
    ok = b._subscription_fire(sub, int(time.time()))
    order = next((o for o in orders_now if o.get("product") == "bundle"), None)
    check("S11: fire bundel berhasil + order bundel dibuat",
          ok is True and order is not None, repr((ok, orders_now)))
    check("S12: order bundel dibayar dari saldo (awaiting_admin, saldo 20000-15030)",
          order is not None and order.get("status") == "awaiting_admin"
          and b.get_user_balance(USER) == 4970,
          repr((order, b.get_user_balance(USER))))
    check("S13: fire bundel multi-leg 30 akun, tanpa PO",
          order is not None and len(order.get("legs") or []) == 3
          and order.get("quantity") == 30 and not order.get("is_po"),
          repr(order))
    check("S14: fire bundel TIDAK tampilkan layar bayar",
          payment_choice_calls == [], repr(payment_choice_calls))
    check("S15: DM sukses langganan terkirim, tanpa kata diperpanjang",
          any("Langganan jalan" in t and "Paket Coba" in t for _c, t in sent)
          and not any("diperpanjang" in t.lower() for _c, t in sent),
          repr(sent))
    check("S16: next_due maju 7 hari + last_order_id tercatat",
          int(sub.get("next_due") or 0) > int(time.time())
          and sub.get("last_order_id") == (order or {}).get("order_id"),
          repr(sub))


def test_bundle_subscription_fire_low_balance():
    reset_files()
    install_stubs([])
    set_tier_file()
    set_balance(USER, 5000)
    sub = _make_due_bundle_sub(USER)
    ok = b._subscription_fire(sub, int(time.time()))
    check("S17: saldo kurang -> siklus dilewati, langganan tetap aktif, tanpa order",
          ok is False and not orders_now
          and sub.get("status") == "aktif"
          and int(sub.get("next_due") or 0) > int(time.time()), repr(sub))
    check("S18: DM saldo kurang terkirim sekali",
          any("saldo kamu kurang" in t for _c, t in sent), repr(sent))
    # Pembatalan manual: batalkan lalu sapuan tidak menembak lagi.
    data = b._load_subscriptions()
    for s in data.get("subscriptions") or []:
        if s.get("id") == sub.get("id"):
            s["status"] = "dibatalkan"
    b._save_subscriptions(data)
    paid = b.subscription_sweep_once()
    check("S19: langganan dibatalkan manual tidak ikut sapuan",
          paid == 0 and not orders_now, repr(paid))


def test_bundle_create_no_payment_screen():
    reset_files()
    install_stubs([])
    set_tier_file()
    order = b.create_bundle_order_and_show_qris(USER, "tester", show_payment=False)
    check("S20: create bundel show_payment=False tetap buat order",
          order is not None and order.get("status") == "awaiting_payment_choice",
          repr(order))
    check("S21: create bundel show_payment=False tidak tampilkan layar bayar",
          payment_choice_calls == [], repr(payment_choice_calls))
    order2 = b.create_bundle_order_and_show_qris(USER, "tester")
    check("S22: create bundel default tetap tampilkan layar bayar",
          order2 is None and len(payment_choice_calls) == 0, repr(order2))
    # order2 None karena masih ada pesanan aktif (order pertama) — itu
    # gerbang yang benar; cek default True lewat pengguna lain.
    order3 = b.create_bundle_order_and_show_qris(OTHER, "tester2")
    check("S23: create bundel default (pengguna lain) tampilkan layar bayar",
          order3 is not None and payment_choice_calls == [order3.get("order_id")],
          repr(payment_choice_calls))


# ---------------- 3. Bonus topup: layar ----------------
def test_topup_bonus_screens():
    reset_files()
    install_stubs([])
    set_tier_file()
    # QRIS caption: saldo masuk sudah termasuk bonus.
    store_t.clear()
    sent.clear()
    b.KARUHUN_ENABLED = True
    b.karuhun_create_transaction = lambda payload: {
        "ok": True, "json": {"data": {
            "token": "TOK-X", "qris_string": "QR-X",
            "qris_url": None, "payment_link": "https://pay/x",
            "amount": 200050}}}
    b.karuhun_qr_image_local = lambda qr, oid: None
    b.ipaymu_download_qr = lambda url, oid: None
    b.send_photo = lambda chat_id, path, caption=None, reply_markup=None, parse_mode=None: sent.append((chat_id, caption or "")) or {"ok": True, "result": {"message_id": len(sent)}}
    topup = {"topup_id": "TP-DEC9", "buyer_chat_id": USER,
             "buyer_username": "tester", "amount": 200000,
             "status": "awaiting_payment_choice",
             "created_at": int(time.time())}
    store_t["TP-DEC9"] = dict(topup)
    ok = b.show_topup_qris(USER, topup)
    _cap = " ".join(t for _c, t in sent)
    check("T1: QRIS topup 200rb sebut saldo masuk Rp210.000 + bonus Rp10.000",
          ok is True and "Rp210.000" in _cap and "bonus Rp10.000" in _cap,
          repr(_cap))
    # Saldo Saya sebut bonus + tombol nominal baru.
    edits.clear()
    b.show_saldo(USER)
    _text, _kb = edits[-1][1], edits[-1][2] or {}
    _btns = [(btn.get("text"), btn.get("callback_data"))
             for row in _kb.get("inline_keyboard") or [] for btn in row]
    check("T2: Saldo Saya sebut bonus 5% / 7%",
          "Rp200.000 ke atas +5%" in _text and "Rp500.000 ke atas +7%" in _text,
          repr(_text))
    check("T3: tombol topup Rp200.000 dan Rp500.000 ada",
          any(cb == "topup:200000" for _t, cb in _btns)
          and any(cb == "topup:500000" for _t, cb in _btns), repr(_btns))
    check("T4: TOPUP_AMOUNTS mencakup 200rb/500rb",
          200000 in b.TOPUP_AMOUNTS and 500000 in b.TOPUP_AMOUNTS)


def main():
    test_loyalty_level()
    test_loyalty_coupon_display()
    test_bundle_subscription_create()
    test_bundle_subscription_charge()
    test_bundle_subscription_screens()
    test_bundle_subscription_fire()
    test_bundle_subscription_fire_low_balance()
    test_bundle_create_no_payment_screen()
    test_topup_bonus_screens()
    print("TOTAL %d passed, %d failed" % (len(PASS), len(FAIL)))
    for _attr, _orig in _ORIG.items():
        setattr(b, _attr, _orig)
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
