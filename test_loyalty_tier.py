"""Tests Tier Pengguna Setia (Sendy 12 Des 2026 20:11 + 20:12 WIB).

Tangga: Pemula 0-2 (0%), Perunggu 3-5 (3%), Perak 6-9 (3,5%),
Emas 10-24 (5%), Berlian 25-49 (6%), Legenda 50-99 (7%),
Sultan Abadi 100+ (10%). Beranda, Akun Saya, label tier, halaman
Info, pesan naik tier sekali tanpa spam pembeli lama, EN, cadangan
dompet 10%, ringkasan pengguna per tier khusus panel admin.

Mock-only, tanpa jaringan. Semua file data di-pin ke /tmp.
Jalankan: python3 test_loyalty_tier.py
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

PASS = []
FAIL = []


def check(name, cond, extra=""):
    if cond:
        PASS.append(name)
        print("PASS %s" % name)
    else:
        FAIL.append(name)
        print("FAIL %s %s" % (name, extra))


_PIN_ATTRS = [
    "ORDERS_FILE", "USER_BALANCES_FILE", "PREFS_FILE", "STATES_FILE",
    "SUBSCRIPTIONS_FILE", "TOPUPS_FILE", "USERS_FILE",
    "DAILY_COUNT_FILE", "DAILY_CREATE_COUNT_FILE", "PRODUCTS_CACHE_FILE",
    "STOCK_CEILING_FILE", "DOMAIN_CAP_FILE", "PAUSED_FILE", "FLAGS_FILE",
    "BANNER_SEEN_FILE", "TESTIMONIALS_FILE", "STOCK_WATCHLIST_FILE",
    "VOTES_FILE", "STOCK_FILE", "BALANCE_FILE", "LOW_BALANCE_FILE",
    "KARUHUN_PROVIDER_FILE", "PERIOD_REPORT_FILE", "OFFSET_FILE",
    "HEARTBEAT_FILE", "MORNING_STATE_FILE", "BROADCAST_PENDING_FILE",
    "RESTOCK_BROADCAST_STATE_FILE", "KARUHUN_RECONCILE_FILE",
    "_REPEAT_FAIL_ALERT_FILE", "LOYALTY_TIERS_FILE",
]
for _attr in _PIN_ATTRS:
    if hasattr(b, _attr):
        _path = "/tmp/test_tier_%s.json" % _attr.lower()
        for _f in (_path, _path + ".bak", _path + ".bak.1"):
            try:
                os.remove(_f)
            except Exception:
                pass
        setattr(b, _attr, _path)
b._LANG_CACHE.update({"path": None, "mtime": None, "map": {}})

ADMIN = 581445854
b.ADMIN_CHAT_ID = ADMIN

CATALOG = [
    {"id": "regular_1d", "name": "Regular 1 Hari", "stock": 5000,
     "raw_stock": 5000, "available": True, "price_per_account": 150},
    {"id": "regular_3d", "name": "Regular 3 Hari", "stock": 5000,
     "raw_stock": 5000, "available": True, "price_per_account": 350},
    {"id": "regular_7d", "name": "Regular 7 Hari", "stock": 5000,
     "raw_stock": 5000, "available": True, "price_per_account": 550},
    {"id": "hotmail", "name": "Hotmail/Outlook", "stock": 5000,
     "raw_stock": 5000, "available": True, "price_per_account": 800},
    {"id": "gxp_gpy", "name": "GSuite Special", "stock": 500,
     "raw_stock": 0, "available": True, "price_per_account": 1000,
     "pre_order": True},
    {"id": "youtube_b_35d", "name": "YouTube B", "stock": 0,
     "raw_stock": 0, "available": False, "price_per_account": 2000},
]

sent = []
edits = []
karuhun_bodies = []


def _send(chat_id, text, reply_markup=None, parse_mode=None):
    sent.append((chat_id, text, reply_markup, parse_mode))
    return {"ok": True, "result": {"message_id": len(sent)}}


def _edit(chat_id, message, text, reply_markup=None, parse_mode=None, **kw):
    edits.append((chat_id, text, reply_markup, parse_mode))
    return {"ok": True, "result": {"message_id": 5}}


def _karuhun_request(method, path, body=None, extra_headers=None):
    karuhun_bodies.append((method, path, dict(body or {})))
    amt = int((body or {}).get("amount") or 0)
    return {"ok": True, "json": {"data": {
        "token": "tok-test", "amount": amt + 37,
        "qris_string": "000201010212",
        "payment_link": "https://example.invalid/pay",
        "expires_in_seconds": 900}}}


b.send_message = _send
b.edit_nav = _edit
b.tg_call = lambda method, params=None, timeout=30: {"ok": True, "result": {}}
b.get_products = lambda force=False: [dict(p) for p in CATALOG]
b.is_paused = lambda pid: False
b.mm_get_account = lambda: {"ok": True, "json": {"data": {
    "balance": 10000000, "status": "active"}}}
b.karuhun_request = _karuhun_request
b.get_karuhun_provider = lambda: "shopee:shopee-1"
b.karuhun_qr_image_local = lambda qr, oid: None
b._queue_fulfill = lambda order_id, source=None: True
b.KARUHUN_ENABLED = True
b.IPAYMU_ENABLED = False
b.MANUAL_QRIS_ENABLED = True
b.track_user = lambda *a, **k: None
b.load_users = lambda: {}
b.load_paused = lambda: {}
b.get_channel_id = lambda: "-1005769320316"
b.is_dynamic_enabled = lambda: True
b.is_manual_qris_paused = lambda: False


def done_order(chat, i, status="done", total=2400):
    return {"order_id": "GSB-TIER-%s-%d" % (chat, i),
            "buyer_chat_id": chat, "buyer_username": "u%s" % chat,
            "product": "regular_1d", "product_name": "regular_1d",
            "quantity": 10, "status": status, "sell_each": 240,
            "sell_total": total, "manual_total": total,
            "pay_total": total, "modal_total": 1500,
            "created_at": int(time.time()) - 86400, "accounts": []}


def seed(orders):
    b._save_json(b.ORDERS_FILE, orders)


def user_orders(chat, n):
    return [done_order(chat, i) for i in range(n)]


# ---------- 1. batas tiap tier + persen ----------
for _count, _name, _pct in (
        (0, "Pemula", 0), (2, "Pemula", 0), (3, "Perunggu", 3),
        (5, "Perunggu", 3), (6, "Perak", 3.5), (9, "Perak", 3.5),
        (10, "Emas", 5), (24, "Emas", 5), (25, "Berlian", 6),
        (49, "Berlian", 6), (50, "Legenda", 7), (99, "Legenda", 7),
        (100, "Sultan Abadi", 10), (150, "Sultan Abadi", 10)):
    _tier = b.loyalty_tier_for_count(_count)
    check("T1 %d order -> %s %s%%" % (_count, _name, _pct),
          _tier[2] == _name and _tier[4] == _pct
          and b._loyalty_pct_for_count(_count) == _pct)

# ---------- 2. contoh harga + format persen ----------
PERAK = 720006
SULTAN = 720100
seed(user_orders(PERAK, 6) + user_orders(SULTAN, 100))
check("T2 Perak 2400 -> 2316, label 3,5% koma",
      b.loyalty_discounted_total(PERAK, 2400) == 2316
      and b.loyalty_total_text(PERAK, 2400)
      == "<s>Rp2.400</s> <b>Rp2.316</b> (🥈 Perak · Diskon Setia 3,5%)")
check("T3 Sultan 2400 -> 2160, label 10% tanpa desimal",
      b.loyalty_discounted_total(SULTAN, 2400) == 2160
      and b.loyalty_total_text(SULTAN, 2400)
      == "<s>Rp2.400</s> <b>Rp2.160</b> (🏆 Sultan Abadi · Diskon Setia 10%)")
check("T4 format persen: 3,5 / 3 / 10, EN 3.5",
      b._fmt_pct(3.5) == "3,5" and b._fmt_pct(3) == "3"
      and b._fmt_pct(10) == "10" and b._fmt_pct(3.5, True) == "3.5"
      and "3.500000" not in b.loyalty_total_text(PERAK, 2400))

# ---------- 3. QRIS + bayar saldo ikut persen baru ----------
b._save_json(b.USER_BALANCES_FILE, {"users": {}, "debits": {},
                                    "credited_txids": []})
b.set_state(PERAK, draft={"product": "regular_1d", "quantity": 10,
                          "dur": "1", "tipe": "urut"})
_order = b.create_order_and_show_qris(PERAK, "perak")
check("T5 order Perak: total 2316, pct beku 3.5",
      _order and _order.get("manual_total") == 2316
      and _order.get("loyalty_discount_pct") == 3.5, repr(_order))
karuhun_bodies.clear()
_fresh = b.find_order(b.load_orders(), _order["order_id"])
b.show_karuhun_qris(PERAK, _fresh, b.load_orders())
check("T6 QRIS Perak: amount diminta 2316",
      karuhun_bodies and karuhun_bodies[-1][2].get("amount") == 2316,
      repr(karuhun_bodies))
seed(user_orders(SULTAN, 100))
b._save_json(b.USER_BALANCES_FILE, {
    "users": {str(SULTAN): {"balance": 2160,
                            "updated_at": int(time.time())}},
    "debits": {}, "credited_txids": []})
b.set_state(SULTAN, draft={"product": "regular_1d", "quantity": 10,
                           "dur": "1", "tipe": "urut"})
_sorder = b.create_order_and_show_qris(SULTAN, "sultan")
_paid = b.pay_with_balance(SULTAN, _sorder["order_id"])
check("T7 bayar saldo Sultan: terpotong 2160 persis",
      _sorder and _sorder.get("manual_total") == 2160
      and _paid is True and b.get_user_balance(SULTAN) == 0,
      repr((_sorder, _paid)))

# ---------- 4. beranda + Akun Saya ----------
PEMULA = 720001
seed(user_orders(PEMULA, 1) + user_orders(PERAK, 7)
     + user_orders(SULTAN, 105))
_welcome = b.welcome_text(PEMULA, "pemula", [dict(p) for p in CATALOG])
check("T8 beranda Pemula: baris tier + bar 20 blok di bawah sapaan",
      "🌱 Tier Pemula · 1/3 order menuju 🥉 Perunggu" in _welcome
      and ("█" * 7 + "░" * 13) in _welcome
      and _welcome.index("Tier Pemula") < _welcome.index("Stok"),
      _welcome[:300])
check("T9 beranda Perak: diskon aktif + progres ke Emas",
      b.loyalty_home_lines(PERAK)
      == ["🥈 Tier Perak · diskon 3,5% aktif · 7/10 order menuju 🥇 Emas",
          "█" * 14 + "░" * 6])
check("T10 beranda Sultan: level tertinggi, tanpa bar progres",
      b.loyalty_home_lines(SULTAN)
      == ["🏆 Tier Sultan Abadi · diskon 10% aktif · level tertinggi 👑"])
check("T11 Akun Saya Sultan: angka order asli pembeli",
      b.loyalty_status_line(SULTAN)
      == "🏅 Tier Kamu: 🏆 Sultan Abadi\n"
         "Diskon aktif: 10% di semua order\n"
         "105 order selesai. Kamu pelanggan paling setia sepanjang masa! 👑")

# ---------- 5. halaman Info ----------
edits.clear()
b.show_info(PEMULA, "pemula")
_btns = [btn.get("callback_data")
         for row in edits[-1][2]["inline_keyboard"] for btn in row]
check("T12 menu Info: tombol Tier & Promo Setia di atas S&K",
      "loyalty_info" in _btns and "sk" in _btns
      and _btns.index("loyalty_info") < _btns.index("sk")
      and any("Tier & Promo Setia" in (btn.get("text") or "")
              for row in edits[-1][2]["inline_keyboard"] for btn in row),
      repr(_btns))
edits.clear()
b.show_loyalty_info(PEMULA)
_info = edits[-1][1]
check("T13 halaman Info: tangga final + cara kerja + giveaway + kembali",
      "🏅 <b>TIER PENGGUNA SETIA</b> 🏅" in _info
      and "🥈 <b>Perak</b> — 6-9 order selesai · diskon <b>3,5%</b>" in _info
      and "🏆 <b>Sultan Abadi</b> — 100+ order selesai · diskon <b>10%</b>" in _info
      and "Top up saldo tidak ikut didiskon." in _info
      and "Giveaway harian jam 20:00 WIB" in _info
      and "Makin setia, makin hemat. Yuk naik tier! 🚀" in _info
      and [btn.get("callback_data")
           for row in edits[-1][2]["inline_keyboard"] for btn in row]
      == ["info"], _info[:200])

# ---------- 6. pesan naik tier: sekali, tanpa spam lama ----------
try:
    os.remove(b.LOYALTY_TIERS_FILE)
except Exception:
    pass
NAIK = 720200
LAMA = 720300
seed(user_orders(NAIK, 2) + user_orders(LAMA, 30))
b.init_loyalty_tier_state()
sent.clear()
# Pembeli lama tier Berlian order lagi (31): tidak ada pesan selamat.
_orders = user_orders(NAIK, 2) + user_orders(LAMA, 31)
seed(_orders)
check("T14 pembeli lama tier tinggi tidak dibanjiri pesan selamat",
      b.maybe_notify_loyalty_tier_up(_orders[-1]) is False
      and sent == [], repr(sent))
# NAIK melewati ambang Perunggu (order ke-3): tepat satu pesan.
_orders = user_orders(NAIK, 3) + user_orders(LAMA, 31)
seed(_orders)
check("T15 melewati ambang: satu pesan selamat Perunggu 3%",
      b.maybe_notify_loyalty_tier_up(_orders[2]) is True
      and len(sent) == 1 and sent[0][0] == NAIK
      and sent[0][1] == "🎉 Selamat! Kamu naik ke tier 🥉 Perunggu, "
                        "diskon 3% sekarang aktif di semua order kamu!",
      repr(sent))
check("T16 penyelesaian yang sama tidak dobel kirim",
      b.maybe_notify_loyalty_tier_up(_orders[2]) is False
      and len(sent) == 1)
# Naik ke Perak: persen 3,5% format koma.
_orders = user_orders(NAIK, 6) + user_orders(LAMA, 31)
seed(_orders)
check("T17 naik Perak: pesan diskon 3,5%",
      b.maybe_notify_loyalty_tier_up(_orders[5]) is True
      and len(sent) == 2 and "🥈 Perak" in sent[1][1]
      and "diskon 3,5%" in sent[1][1], repr(sent))

# ---------- 7. EN tidak bocor ----------
EN_USER = 720400
seed(user_orders(EN_USER, 7))
b.save_pref(EN_USER, "lang", "en")
b._LANG_CACHE.update({"path": None, "mtime": None, "map": {}})
_en_home = b.loyalty_home_lines(EN_USER)
_en_status = b.loyalty_status_line(EN_USER)
_en_total = b.loyalty_total_text(EN_USER, 2400)
check("T18 EN beranda/status/label: Silver 3.5%, tanpa Indonesia",
      "🥈 Silver Tier · 3.5% discount active · 7/10 orders to 🥇 Gold"
      in _en_home[0]
      and _en_status.startswith("🏅 Your Tier: 🥈 Silver")
      and "Active discount: 3.5% on all orders" in _en_status
      and _en_total == "<s>Rp2.400</s> <b>Rp2.316</b> "
                       "(🥈 Silver · Loyalty Discount 3.5%)"
      and "Diskon" not in (_en_home[0] + _en_status + _en_total),
      repr((_en_home, _en_status, _en_total)))
edits.clear()
b.show_loyalty_info(EN_USER)
check("T19 EN halaman Info: Eternal Sultan 10%, 3.5% titik",
      "🏆 <b>Eternal Sultan</b>" in edits[-1][1]
      and "<b>3.5%</b> discount" in edits[-1][1]
      and "Sultan Abadi" not in edits[-1][1], edits[-1][1][:200])
# Pesan naik tier EN.
try:
    os.remove(b.LOYALTY_TIERS_FILE)
except Exception:
    pass
seed(user_orders(EN_USER, 9))
b.init_loyalty_tier_state()
_orders = user_orders(EN_USER, 10)
seed(_orders)
sent.clear()
check("T20 EN pesan naik tier Gold 5%",
      b.maybe_notify_loyalty_tier_up(_orders[-1]) is True
      and len(sent) == 1 and "🥇 Gold tier" in sent[0][1]
      and "5% discount" in sent[0][1], repr(sent))

# ---------- 8. cadangan dompet 10% ----------
check("T21 cadangan dompet Sultan 10%: worst pair (800, 1143)",
      b._wallet_worst_modal_paid_pair("new") == (800, 1143)
      and b._paid_price_per_account("hotmail", "new") == 1143)

# ---------- 9. panel admin: hitungan per tier, khusus admin ----------
_orders = []
for _chat, _n in ((730001, 1), (730002, 3), (730003, 6), (730004, 10),
                  (730005, 25), (730006, 50), (730007, 100)):
    _orders += user_orders(_chat, _n)
_orders.append(done_order(730008, 0, status="cancelled"))
seed(_orders)
check("T22 hitungan per tier dari fixture orders",
      b.loyalty_tier_counts() == [2, 1, 1, 1, 1, 1, 1],
      repr(b.loyalty_tier_counts()))
sent.clear()
b.show_admin_panel(ADMIN)
_admin_text = sent[-1][1] if sent else ""
check("T23 panel admin menampilkan pengguna per tier",
      "🏅 Pengguna per Tier Setia:" in _admin_text
      and "🌱 Pemula: 2" in _admin_text
      and "🥈 Perak: 1" in _admin_text
      and "🏆 Sultan Abadi: 1" in _admin_text, _admin_text[-400:])
sent.clear()
b.show_admin_panel(730001)
check("T24 non-admin tidak melihat panel / hitungan tier",
      len(sent) == 1 and "Panel ini khusus admin." in sent[0][1]
      and "Tier Setia" not in sent[0][1]
      and "Sultan" not in sent[0][1], repr(sent))

# ---------- 10. layar Profil menampilkan tier asli ----------
seed(user_orders(730003, 6))
edits.clear()
b.show_profil(730003, "perak")
check("T25 Profil: tier asli Perak, bukan Bronze statis",
      "└ Tier: 🥈 Perak" in edits[-1][1]
      and "Bronze" not in edits[-1][1], edits[-1][1])

print()
print("PASS %s, FAIL %s" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED: %s" % FAIL)
    sys.exit(1)
