"""Tests for FLAT pricing (Sendy 9 Des 2026): grandfathering ENDED,
promo GXP Rp1.350 + promo 10 pcs REMOVED, 7 Hari Rp880, GXP Rp1.590.
One list price for every user: 1d 240, 3d 560, 7d 880, Hotmail 1270,
GXP 1590, YouTube B 2100. No 7% topup fee on any order.

Mock-based, no RDP, no network, no Telegram. Run: python3 test_price_tier.py

Rules under test:
- NO tier machine: no SELL_PRICE_PER_ACCOUNT_OLD, no PRICE_TIER_FILE,
  no _load/_save_price_tier, no _price_tier_no_flip, no user_price_tier,
  no _reprice_order_without_coupon, no GRANDFATHERED_MIN_BALANCE.
  tier_sell_price returns the flat table for any tier argument.
- sell_price_for_user / order_price_lines / format_catalog /
  gxp_price_line / upsell are identical for new and returning users.
- GXP is flat Rp1.590 every day (Saturday = Monday).
- Orders store price_tier="new" at creation and keep it.
- OLD stored orders (fixtures with price_tier "old", sell 200,
  manual 4210) keep their stored totals: pay_with_balance still
  deducts the stored manual_total (4210), never repriced.
- Wallet reserve is flat (worst modal/paid pair: Hotmail 800/1143
  sejak Diskon Setia Sultan 10% 12 Des 2026: 1270 x 90% = 1143
  = 66,3% for every user).
- NOTE: stored-order fixtures in older test files intentionally keep
  OLD prices/totals (200/2005 etc.) — they prove old orders keep
  their stored totals. Only live-path assertions use new prices.
"""
import calendar as _cal
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b
# Audit mendalam 7 Des 2026, area 5: pin file data ke /tmp supaya
# tes tidak pernah menyentuh file data asli di folder repo.
# (PRICE_TIER_FILE dihapus 9 Des 2026 bersama mesin tier.)
b.REFERRALS_FILE = "/tmp/test_price_tier_referrals.json"

PASS = []
FAIL = []


def check(name, cond, extra=""):
    if cond:
        PASS.append(name)
        print("PASS %s" % name)
    else:
        FAIL.append(name)
        print("FAIL %s %s" % (name, extra))


NEW = 111111
OLD = 222222
OTHER = 333333

_SAT = _cal.timegm((2026, 12, 5, 5, 0, 0, 0, 0, 0))  # Sabtu
_MON = _cal.timegm((2026, 12, 7, 5, 0, 0, 0, 0, 0))  # Senin

TMP_BAL = "/tmp/test_price_tier_balances.json"
_ORIG_BAL_FILE = b.USER_BALANCES_FILE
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
    if os.path.exists(TMP_BAL):
        os.remove(TMP_BAL)


def set_balance(cid, amount):
    """Set saldo dompet pengguna ke nilai PASTI (tulis langsung ke file
    balances temp, tanpa menghapus saldo pengguna lain)."""
    bals = b._load_balances()
    bals.setdefault("users", {})[str(cid)] = {"balance": amount}
    b._save_json(b.USER_BALANCES_FILE, bals)


def expected_pay(manual):
    if b.KARUHUN_ENABLED and not b.IPAYMU_ENABLED:
        return manual, 0
    return b.ipaymu_gross_up(manual)


# ---------- stubs (order creation + screens) ----------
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
    return "GSB-TIER-%04d" % _test_seq[0]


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
    return [{"order_id": "GSB-T%d" % i, "status": s, "buyer_chat_id": who}
            for i, s in enumerate(statuses)]


def _fake_products():
    def p(pid, stock=100, available=True):
        return {"id": pid, "stock": stock, "available": available}
    return [p("regular_1d", 3000), p("regular_3d", 1000),
            p("regular_7d", 600), p("youtube_b_35d", 0, False),
            p("hotmail", 275), p("gxp_gpy", 0, True)]


# ================= A. mesin tier TIDAK ADA =================
check("A1 tidak ada lagi tabel OLD / file tier / fungsi tier",
      not hasattr(b, "SELL_PRICE_PER_ACCOUNT_OLD")
      and not hasattr(b, "PRICE_TIER_FILE")
      and not hasattr(b, "GRANDFATHERED_MIN_BALANCE")
      and not hasattr(b, "_load_price_tier")
      and not hasattr(b, "_save_price_tier")
      and not hasattr(b, "_price_tier_no_flip")
      and not hasattr(b, "user_price_tier")
      and not hasattr(b, "_reprice_order_without_coupon"))
check("A2 tier_sell_price flat: old = new, produk tak dikenal -> None",
      b.tier_sell_price("regular_1d", "new") == 240
      and b.tier_sell_price("regular_1d", "old") == 240
      and b.tier_sell_price("regular_1d") == 240
      and b.tier_sell_price("gxp_gpy", "new") == 1590
      and b.tier_sell_price("gxp_gpy", "old") == 1590
      and b.tier_sell_price("tidak_ada", "new") is None)

# ================= B. tabel harga flat =================
check("B1 tabel flat 240/560/880/1270/1590/2100",
      b.SELL_PRICE_PER_ACCOUNT["regular_1d"] == 240
      and b.SELL_PRICE_PER_ACCOUNT["regular_3d"] == 560
      and b.SELL_PRICE_PER_ACCOUNT["regular_7d"] == 880
      and b.SELL_PRICE_PER_ACCOUNT["hotmail"] == 1270
      and b.SELL_PRICE_PER_ACCOUNT["gxp_gpy"] == 1590
      and b.SELL_PRICE_PER_ACCOUNT["youtube_b_35d"] == 2100)
check("B2 GXP_LIST_PRICE flat 1590, tanpa konstanta promo",
      b.GXP_LIST_PRICE == 1590
      and not hasattr(b, "GXP_LIST_PRICE_OLD")
      and not hasattr(b, "GXP_PROMO_PRICE")
      and not hasattr(b, "GXP_PROMO_WEEKDAYS")
      and not hasattr(b, "gxp_promo_day")
      and not hasattr(b, "gxp_hemat_pct"))

# ================= C. sell_price_for_user flat =================
reset_files()
install_stubs([])
check("C1 pengguna baru: 240/560/880/1270 qty 20",
      b.sell_price_for_user("regular_1d", 20, NEW) == 240
      and b.sell_price_for_user("regular_3d", 20, NEW) == 560
      and b.sell_price_for_user("regular_7d", 20, NEW) == 880
      and b.sell_price_for_user("hotmail", 200, NEW) == 1270)
install_stubs(orders_with("done"))
check("C2 pengguna lama (ada done): harga SAMA 240/560/880/1270",
      b.sell_price_for_user("regular_1d", 20, OLD) == 240
      and b.sell_price_for_user("regular_3d", 20, OLD) == 560
      and b.sell_price_for_user("regular_7d", 20, OLD) == 880
      and b.sell_price_for_user("hotmail", 200, OLD) == 1270)
install_stubs([])
check("C3 qty 10 harga list juga (bukan promo): 240/560/880",
      b.sell_price_for_user("regular_1d", 10, NEW) == 240
      and b.sell_price_for_user("regular_3d", 10, NEW) == 560
      and b.sell_price_for_user("regular_7d", 10, NEW) == 880)
install_stubs(orders_with("done"))
check("C4 pengguna lama qty 10: 240 (sama seperti baru)",
      b.sell_price_for_user("regular_1d", 10, OLD) == 240)
check("C5 GXP flat 1590 Sabtu dan Senin, baru = lama",
      b.sell_price_for_user("gxp_gpy", 20, NEW) == 1590
      and b.sell_price_for_user("gxp_gpy", 20, OLD) == 1590
      and b.gxp_sell_price(_MON) == 1590
      and b.gxp_sell_price(_SAT) == 1590)

# ================= D. baris harga GXP flat =================
check("D1 gxp_price_line Sabtu: list polos Rp1.590, tanpa coret/hemat",
      b.gxp_price_line(_SAT) ==
      "◈ 🏷 💳 GSuite Special (Support Payment): <b>Rp1.590</b> (Pre-Order)")
check("D2 gxp_price_line Senin: sama persis dengan Sabtu",
      b.gxp_price_line(_MON) ==
      "◈ 🏷 💳 GSuite Special (Support Payment): <b>Rp1.590</b> (Pre-Order)"
      and b.gxp_price_line(_MON) == b.gxp_price_line(_SAT))

# ================= E. layar Order flat =================
reset_files()
install_stubs([])
text_new = "\n".join(b.order_price_lines(NEW))
check("E1 layar Order pengguna baru: 240/560/880/1270, 7 Hari hemat 48%",
      "◈ Regular 1 Hari: <b>Rp240</b>" in text_new
      and "◈ Regular 3 Hari: <b>Rp560</b> <b><i>(hemat 22%)</i></b>" in text_new
      and "◈ Regular 7 Hari: <b>Rp880</b> <b><i>(hemat 48%)</i></b>" in text_new
      and "◈ Hotmail/Outlook: mulai <b>Rp1.270</b>" in text_new,
      text_new[-600:])
reset_files()
install_stubs(orders_with("done"))
text_old = "\n".join(b.order_price_lines(OLD))
check("E2 layar Order pengguna lama: IDENTIK dengan pengguna baru",
      text_old == text_new, text_old[-600:])
check("E3 _hemat_vs_1d: 3d 22%, 7d 48%",
      b._hemat_vs_1d(560, 3, 240) == 22
      and b._hemat_vs_1d(880, 7, 240) == 48)

# ================= F. order creation: harga list, tier new =================
# F1: pengguna baru, 20pcs 1d -> 240/4800/0/4800, price_tier new.
reset_files()
setup_create([])
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "dur": "1", "tipe": "urut"}}
b.create_order_and_show_qris(NEW, "newuser")
o = created_order(NEW)
_exp_pay, _exp_fee = expected_pay(4800)
check("F1 pengguna baru 20pcs 1d: sell 240/4800, topup 0, manual 4800, tier new",
      o is not None and o.get("sell_each") == 240
      and o.get("sell_total") == 4800 and o.get("topup_cost") == 0
      and o.get("manual_total") == 4800 and o.get("pay_total") == _exp_pay
      and o.get("price_tier") == "new", "got %s" % (o or None))

# F2: pengguna lama (dulu tier old), 20pcs 1d -> kini harga BARU 240/4800.
reset_files()
set_balance(OLD, 500)
setup_create(orders_with("done"))
state_store[str(OLD)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "dur": "1", "tipe": "urut"}}
b.create_order_and_show_qris(OLD, "olduser")
o = created_order(OLD)
check("F2 pengguna lama 20pcs 1d: harga BARU 240/4800, topup 0, tier new",
      o is not None and o.get("sell_each") == 240
      and o.get("sell_total") == 4800 and o.get("topup_cost") == 0
      and o.get("manual_total") == 4800 and o.get("price_tier") == "new",
      "got %s" % (o or None))

# F3: Hotmail 200pcs -> 1270/254000/0/254000, tier new.
reset_files()
setup_create([])
state_store[str(NEW)] = {"draft": {"product": "hotmail", "quantity": 200,
                                   "dur": None, "tipe": "urut"}}
b.create_order_and_show_qris(NEW, "newuser")
o = created_order(NEW)
check("F3 Hotmail 200pcs: 1270/254000, topup 0, tier new",
      o is not None and o.get("sell_each") == 1270
      and o.get("sell_total") == 254000 and o.get("topup_cost") == 0
      and o.get("manual_total") == 254000 and o.get("price_tier") == "new",
      "got %s" % (o or None))

# F4: qty 10 1d -> 240/2400/0/2400, tier new.
reset_files()
setup_create([])
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 10,
                                   "dur": "1", "tipe": "urut"}}
b.create_order_and_show_qris(NEW, "newuser")
o = created_order(NEW)
check("F4 qty 10 1d: 240/2400, topup 0, tier new",
      o is not None and o.get("sell_each") == 240
      and o.get("sell_total") == 2400 and o.get("topup_cost") == 0
      and o.get("manual_total") == 2400 and o.get("price_tier") == "new",
      "got %s" % (o or None))

# F5: GXP 20pcs -> 1590/31800/0/31800, tier new.
reset_files()
setup_create([])
state_store[str(NEW)] = {"draft": {"product": "gxp_gpy", "quantity": 20,
                                   "dur": None, "tipe": "urut"}}
b.create_order_and_show_qris(NEW, "newuser")
o = created_order(NEW)
check("F5 GXP 20pcs: 1590/31800, topup 0, tier new",
      o is not None and o.get("sell_each") == 1590
      and o.get("sell_total") == 31800 and o.get("topup_cost") == 0
      and o.get("manual_total") == 31800 and o.get("price_tier") == "new",
      "got %s" % (o or None))

# ================= G. order LAMA price_tier old: tidak di-reprice =================
# Fixture order lama (dibuat sebelum 9 Des 2026, tier old, sell 200,
# manual 4210): pay_with_balance tetap memotong 4210 yang tersimpan.
reset_files()
set_balance(OLD, 500)
_old_order = {"order_id": "GSB-OLD-0001", "buyer_chat_id": OLD,
              "chat_id": OLD, "product": "regular_1d", "quantity": 20,
              "sell_each": 200, "sell_total": 4000, "topup_cost": 210,
              "manual_total": 4210, "pay_total": 4210,
              "modal_each": 150, "modal_total": 3000,
              "price_tier": "old", "status": "awaiting_payment_choice"}
_store = {_old_order["order_id"]: dict(_old_order)}
b.load_orders = lambda: [dict(x) for x in _store.values()]
b.save_one_order = lambda oo: _store.__setitem__(oo["order_id"], dict(oo))
b._queue_fulfill = lambda oid, src: True
b._credit_balance(OLD, 10000, "test")
check("G1 pay_with_balance order lama old: potong 4210 tersimpan (bukan 4800 baru)",
      b.pay_with_balance(OLD, "GSB-OLD-0001") is True
      and b.get_user_balance(OLD) == 10500 - 4210,
      "bal=%s" % b.get_user_balance(OLD))
check("G2 order lama tetap price_tier old + manual 4210 setelah dibayar",
      _store["GSB-OLD-0001"].get("price_tier") == "old"
      and _store["GSB-OLD-0001"].get("manual_total") == 4210)
check("G3 order BARU pengguna lama kini pakai harga baru 240",
      b.sell_price_for_user("regular_1d", 20, OLD) == 240)

# ================= H. pay_with_balance: tagihan = manual_total tersimpan =================
reset_files()
setup_create([])
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "dur": "1", "tipe": "urut"}}
b.create_order_and_show_qris(NEW, "newuser")
o = created_order(NEW)
b._credit_balance(NEW, 10000, "test")
b._queue_fulfill = lambda oid, src: True
_store = {oo["order_id"]: dict(oo) for oo in orders_now}
b.load_orders = lambda: [dict(x) for x in _store.values()]
b.save_one_order = lambda oo: _store.__setitem__(oo["order_id"], dict(oo))
check("H1 pay_with_balance order baru: potong 4800",
      o is not None and b.pay_with_balance(NEW, o["order_id"]) is True
      and b.get_user_balance(NEW) == 5200,
      "bal=%s" % b.get_user_balance(NEW))

# ================= I. wallet reserve flat =================
reset_files()
check("I1 worst pair flat (baru = lama): Hotmail (800, 1143)",
      b._wallet_worst_modal_paid_pair("new") == (800, 1143)
      and b._wallet_worst_modal_paid_pair("old") == (800, 1143))
check("I2 ekuivalen: 1350 -> 945; 1106 -> 775; 0 -> 0",
      b._wallet_modal_equivalent(1350, "new") == 945
      and b._wallet_modal_equivalent(1106, "old") == 775
      and b._wallet_modal_equivalent(0, "new") == 0)
check("I3 reserve entries: 1350->945 + 1106->775 = 1720",
      b._wallet_reserve_required_entries([(NEW, 1350), (OLD, 1106)]) == 1720,
      "got %s" % b._wallet_reserve_required_entries([(NEW, 1350), (OLD, 1106)]))
check("I4 reserve 4212 -> 2949 (ceil 4212*800/1143)",
      b._wallet_modal_equivalent(4212, "new") == 2949
      and b._wallet_modal_equivalent(4212, "old") == 2949)

# ================= J. summary + upsell flat =================
reset_files()
install_stubs([])
text, _pid = b.gsuite_summary_text(NEW, 20, "1", "urut")
check("J1 summary pengguna baru 20pcs 1d: Rp240 / Rp4.800",
      "Harga Satuan: Rp240" in text and "Total Produk: Rp4.800" in text,
      "got %r" % text)
install_stubs(orders_with("done"))
text, _pid = b.gsuite_summary_text(OLD, 20, "1", "urut")
check("J2 summary pengguna lama 20pcs 1d: SAMA Rp240 / Rp4.800",
      "Harga Satuan: Rp240" in text and "Total Produk: Rp4.800" in text,
      "got %r" % text)
_upsell = ("Akun kamu sudah terkirim, semoga lancar pakainya 😊\n\n"
           "Buat order berikutnya, coba 7 Hari: Rp880 buat seminggu, "
           "jatuhnya Rp125 per hari. Beli 1 Hari 7 kali habis Rp1.680, "
           "jadi hemat Rp800.")
check("J3 upsell 7d pengguna baru: Rp880/Rp125/hemat Rp800",
      b.upsell_7d_after_delivery_text(NEW) == _upsell)
check("J4 upsell 7d pengguna lama: SAMA (flat)",
      b.upsell_7d_after_delivery_text(OLD) == _upsell)
check("J5 upsell default (tanpa chat) = flat",
      b.upsell_7d_after_delivery_text() == _upsell)

# ================= K. katalog flat =================
reset_files()
install_stubs([])
check("K1 format_catalog pengguna baru: 1 Hari Rp240, Hotmail Rp1.270",
      "Harga Rp240/akun" in b.format_catalog([dict(p) for p in CATALOG], NEW)
      and "Harga Rp1.270/akun" in b.format_catalog([dict(p) for p in CATALOG], NEW))
install_stubs(orders_with("done"))
check("K2 format_catalog pengguna lama: SAMA Rp240 / Rp1.270",
      "Harga Rp240/akun" in b.format_catalog([dict(p) for p in CATALOG], OLD)
      and "Harga Rp1.270/akun" in b.format_catalog([dict(p) for p in CATALOG], OLD))

# restore module-level file paths (test files run in separate
# subprocesses, but keep the module clean anyway)
b.USER_BALANCES_FILE = _ORIG_BAL_FILE
reset_files()

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
