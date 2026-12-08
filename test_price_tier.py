"""Tests for the new pricing (Sendy 6 Dec 2026): profit exactly Rp50.000
per Rp100.000 modal, 7% topup fee REMOVED for the NEW tier, old prices
kept for grandfathered users (wallet balance >= Rp200 at deploy time).

Mock-based, no RDP, no network, no Telegram. Run: python3 test_price_tier.py

Rules under test:
- NEW tier (default): 1d 240, 3d 560, 7d 870, Hotmail 1270, GXP list
  1580, promo GXP 1350 Fri-Sun, promo10 230 baru. No 7% fee: target =
  sell_total only.
- OLD tier (grandfathered only): 1d 200, 3d 470, 7d 800, Hotmail 1050,
  GXP list 1500, promo GXP 1350, promo10 190 lama. Fee 7% of modal kept.
- user_price_tier: flipped -> new; grandfathered + balance >= 200 ->
  old; grandfathered + balance < 200 -> flip permanently to new
  (sticky, never flips back); exactly 200 -> old; missing/empty/
  corrupt price_tier.json -> new; not grandfathered -> new.
- Orders store price_tier at creation and keep it (never repriced):
  an old-tier order keeps its stored totals after the buyer flips.
- Wallet reserve is per-tier (worst modal/paid pair: new GXP promo
  1000/1350 = 74,1%; old Hotmail 800/1106 = 72,3%).
- Layar Order lines and GXP lines are tier-aware with computed hemat %.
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

_SAT = _cal.timegm((2026, 12, 5, 5, 0, 0, 0, 0, 0))  # Sabtu (promo)
_MON = _cal.timegm((2026, 12, 7, 5, 0, 0, 0, 0, 0))  # Senin (list)

TMP_TIER = "/tmp/test_price_tier.json"
TMP_BAL = "/tmp/test_price_tier_balances.json"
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


def tier_file():
    try:
        with open(TMP_TIER, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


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


# ================= A. tier resolution =================
reset_files()
check("T1 file hilang -> new (saldo berapapun)",
      b.user_price_tier(NEW) == "new" and b.user_price_tier(OLD) == "new")

reset_files()
set_tier_file(grandfathered=(OLD,))
set_balance(OLD, 200)
check("T2 grandfathered + saldo tepat 200 -> old",
      b.user_price_tier(OLD) == "old")

reset_files()
set_tier_file(grandfathered=(OLD,))
set_balance(OLD, 199)
check("T3 grandfathered + saldo 199 -> new + flipped tersimpan permanen",
      b.user_price_tier(OLD) == "new"
      and (tier_file() or {}).get("flipped", {}).get(str(OLD)) is True,
      "file=%s" % tier_file())

set_balance(OLD, 500)
check("T4 flipped tetap new walau top up lagi ke 500 (sticky)",
      b.user_price_tier(OLD) == "new")

reset_files()
set_tier_file(grandfathered=(OLD,))
set_balance(OLD, 201)
check("T5 grandfathered + saldo 201 -> old",
      b.user_price_tier(OLD) == "old")

reset_files()
set_tier_file(grandfathered=(OLD,))
set_balance(NEW, 10000)
check("T6 tidak grandfathered + saldo 10000 -> new",
      b.user_price_tier(NEW) == "new")

reset_files()
b._save_price_tier({})
check("T7 file kosong {} -> new",
      b.user_price_tier(OLD) == "new")

reset_files()
with open(TMP_TIER, "w", encoding="utf-8") as f:
    f.write("{bukan json rusak")
check("T8 file rusak -> new (tidak crash)",
      b.user_price_tier(OLD) == "new")

reset_files()
set_tier_file(grandfathered=(OLD,))
set_balance(OLD, 0)
check("T9 grandfathered + saldo 0 -> new + flipped",
      b.user_price_tier(OLD) == "new"
      and (tier_file() or {}).get("flipped", {}).get(str(OLD)) is True)

reset_files()
set_tier_file(grandfathered=(OLD,))
set_balance(OLD, 100)
check("T10 _price_tier_no_flip: old-eligible saldo <200 -> new TANPA flip",
      b._price_tier_no_flip(OLD) == "new"
      and (tier_file() or {}).get("flipped", {}) == {},
      "file=%s" % tier_file())
check("T10b _price_tier_no_flip: saldo >=200 -> old, file tidak berubah",
      (set_balance(OLD, 300), b._price_tier_no_flip(OLD) == "old"
       and (tier_file() or {}).get("flipped", {}) == {})[1])

# ================= B. price tables =================
check("T11 tabel BARU 240/560/870/1270/1580/2100",
      b.SELL_PRICE_PER_ACCOUNT["regular_1d"] == 240
      and b.SELL_PRICE_PER_ACCOUNT["regular_3d"] == 560
      and b.SELL_PRICE_PER_ACCOUNT["regular_7d"] == 870
      and b.SELL_PRICE_PER_ACCOUNT["hotmail"] == 1270
      and b.SELL_PRICE_PER_ACCOUNT["gxp_gpy"] == 1580
      and b.SELL_PRICE_PER_ACCOUNT["youtube_b_35d"] == 2100)
check("T12 tabel LAMA 200/470/800/1050/1500/2100",
      b.SELL_PRICE_PER_ACCOUNT_OLD["regular_1d"] == 200
      and b.SELL_PRICE_PER_ACCOUNT_OLD["regular_3d"] == 470
      and b.SELL_PRICE_PER_ACCOUNT_OLD["regular_7d"] == 800
      and b.SELL_PRICE_PER_ACCOUNT_OLD["hotmail"] == 1050
      and b.SELL_PRICE_PER_ACCOUNT_OLD["gxp_gpy"] == 1500
      and b.SELL_PRICE_PER_ACCOUNT_OLD["youtube_b_35d"] == 2100)
check("T13 tier_sell_price per tier + produk tak dikenal -> None",
      b.tier_sell_price("regular_1d", "new") == 240
      and b.tier_sell_price("regular_1d", "old") == 200
      and b.tier_sell_price("gxp_gpy", "new") == 1580
      and b.tier_sell_price("gxp_gpy", "old") == 1500
      and b.tier_sell_price("tidak_ada", "new") is None)

reset_files()
install_stubs([])
# 9 Des 2026: Hotmail qty 200 (min qty) ikut diskon reseller 12%
# -> 1120, bukan harga list 1270.
check("T14 sell_price_for_user tier baru: 240/560/870/1120 reseller",
      b.sell_price_for_user("regular_1d", 20, NEW) == 240
      and b.sell_price_for_user("regular_3d", 20, NEW) == 560
      and b.sell_price_for_user("regular_7d", 20, NEW) == 870
      and b.sell_price_for_user("hotmail", 200, NEW) == 1120)
check("T14b sell_price_for_user GXP baru: Senin 1580, Sabtu promo 1350",
      b.sell_price_for_user("gxp_gpy", 20, NEW) == b.gxp_sell_price(tier="new")
      and b.gxp_sell_price(_MON, tier="new") == 1580
      and b.gxp_sell_price(_SAT, tier="new") == 1350)

reset_files()
set_tier_file(grandfathered=(OLD,))
set_balance(OLD, 500)
install_stubs([])
# 9 Des 2026: Hotmail qty 200 tier lama ikut reseller 12% -> 920.
check("T15 sell_price_for_user tier lama: 200/470/800/920 reseller",
      b.sell_price_for_user("regular_1d", 20, OLD) == 200
      and b.sell_price_for_user("regular_3d", 20, OLD) == 470
      and b.sell_price_for_user("regular_7d", 20, OLD) == 800
      and b.sell_price_for_user("hotmail", 200, OLD) == 920)
check("T15b sell_price_for_user GXP lama: Senin 1500, Sabtu promo 1350",
      b.gxp_sell_price(_MON, tier="old") == 1500
      and b.gxp_sell_price(_SAT, tier="old") == 1350)

reset_files()
install_stubs([])
check("T16 promo10 230 tier baru (pengguna baru)",
      b.sell_price_for_user("regular_1d", 10, NEW) == 230)
reset_files()
set_tier_file(grandfathered=(OLD,))
set_balance(OLD, 500)
install_stubs([])
check("T16b promo10 190 tier lama (grandfathered, pengguna baru)",
      b.sell_price_for_user("regular_1d", 10, OLD) == 190)

# ================= C. GXP lines per tier =================
check("T17 gxp_price_line baru Sabtu: list 1580 dicoret + 1350 hemat 15%",
      "<s>Rp1.580</s>" in b.gxp_price_line(_SAT, tier="new")
      and "Rp1.350" in b.gxp_price_line(_SAT, tier="new")
      and "(hemat 15%)" in b.gxp_price_line(_SAT, tier="new"))
check("T18 gxp_price_line lama Sabtu: list 1500 dicoret + 1350 hemat 10%",
      "<s>Rp1.500</s>" in b.gxp_price_line(_SAT, tier="old")
      and "Rp1.350" in b.gxp_price_line(_SAT, tier="old")
      and "(hemat 10%)" in b.gxp_price_line(_SAT, tier="old"))
check("T19 gxp_price_line Senin: list saja (baru 1580 / lama 1500)",
      b.gxp_price_line(_MON, tier="new") ==
      "◈ 🏷 ⭐ GSuite X Payment GPY: <b>Rp1.580</b> (Pre-Order)"
      and b.gxp_price_line(_MON, tier="old") ==
      "◈ 🏷 ⭐ GSuite X Payment GPY: <b>Rp1.500</b> (Pre-Order)")
check("T20 gxp_hemat_pct dihitung dari harga (lama 10, baru 15)",
      b.gxp_hemat_pct("old") == 10 and b.gxp_hemat_pct("new") == 15)

# ================= D. /start lines per tier =================
reset_files()
b.bot_stats = lambda: (0, 0, 0, 0)
b.buyer_stats = lambda cid: (0, 0)
b.is_paused = lambda pid: pid == "youtube_b_35d"
text = "\n".join(b.order_price_lines(NEW))
check("D1 layar Order tier baru: 240/560/870/1270, 7 Hari hemat 48%",
      "◈ Regular 1 Hari: <b>Rp240</b>" in text
      and "◈ Regular 3 Hari: <b>Rp560</b> <b><i>(hemat 22%)</i></b>" in text
      and "◈ Regular 7 Hari: <b>Rp870</b> <b><i>(hemat 48%)</i></b>" in text
      and "◈ Hotmail/Outlook: mulai <b>Rp1.270</b>" in text,
      text[-600:])
reset_files()
set_tier_file(grandfathered=(OLD,))
set_balance(OLD, 500)
text = "\n".join(b.order_price_lines(OLD))
check("D2 layar Order tier lama: 200/470/800/1050, 7 Hari hemat 43%",
      "◈ Regular 1 Hari: <b>Rp200</b>" in text
      and "◈ Regular 3 Hari: <b>Rp470</b> <b><i>(hemat 22%)</i></b>" in text
      and "◈ Regular 7 Hari: <b>Rp800</b> <b><i>(hemat 43%)</i></b>" in text
      and "◈ Hotmail/Outlook: mulai <b>Rp1.050</b>" in text,
      text[-600:])
check("D3 _hemat_vs_1d: 3d 22% kedua tier; 7d 43% lama / 48% baru",
      b._hemat_vs_1d(560, 3, 240) == 22
      and b._hemat_vs_1d(470, 3, 200) == 22
      and b._hemat_vs_1d(870, 7, 240) == 48
      and b._hemat_vs_1d(800, 7, 200) == 43)

# ================= E. order creation: 7% + price_tier =================
# E1: tier baru, 20pcs 1d -> 240/4800/0/4800, price_tier new.
reset_files()
setup_create([])
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "dur": "1", "tipe": "urut"}}
b.create_order_and_show_qris(NEW, "newuser")
o = created_order(NEW)
_exp_pay, _exp_fee = expected_pay(4800)
check("E1 tier baru 20pcs 1d: sell 240/4800, topup 0, manual 4800, tier new",
      o is not None and o.get("sell_each") == 240
      and o.get("sell_total") == 4800 and o.get("topup_cost") == 0
      and o.get("manual_total") == 4800 and o.get("pay_total") == _exp_pay
      and o.get("price_tier") == "new", "got %s" % (o or None))

# E2: tier lama, 20pcs 1d -> 200/4000/210/4210, price_tier old.
reset_files()
set_tier_file(grandfathered=(OLD,))
set_balance(OLD, 500)
setup_create(orders_with("done"))
state_store[str(OLD)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "dur": "1", "tipe": "urut"}}
b.create_order_and_show_qris(OLD, "olduser")
o = created_order(OLD)
check("E2 tier lama 20pcs 1d Promo Setia: sell 180/3600, topup 210, manual 3810, tier old",
      o is not None and o.get("sell_each") == 180
      and o.get("sell_total") == 3600 and o.get("topup_cost") == 210
      and o.get("manual_total") == 3810 and o.get("price_tier") == "old",
      "got %s" % (o or None))

# E3: tier baru, Hotmail 200pcs -> reseller 12%: 1120/224000/0/224000
# (9 Des 2026: qty 200 = ambang reseller, harga list 1270 tidak lagi
# berlaku di qty ini).
reset_files()
setup_create([])
state_store[str(NEW)] = {"draft": {"product": "hotmail", "quantity": 200,
                                   "dur": None, "tipe": "urut"}}
b.create_order_and_show_qris(NEW, "newuser")
o = created_order(NEW)
check("E3 tier baru Hotmail 200pcs reseller: 1120/224000, topup 0, tier new",
      o is not None and o.get("sell_each") == 1120
      and o.get("sell_total") == 224000 and o.get("topup_cost") == 0
      and o.get("manual_total") == 224000 and o.get("price_tier") == "new",
      "got %s" % (o or None))

# E4: tier lama, Hotmail 200pcs -> reseller 12% menang atas Promo
# Setia 10%: 920/184000/11200/195200 (9 Des 2026).
reset_files()
set_tier_file(grandfathered=(OLD,))
set_balance(OLD, 500)
setup_create(orders_with("done"))
state_store[str(OLD)] = {"draft": {"product": "hotmail", "quantity": 200,
                                   "dur": None, "tipe": "urut"}}
b.create_order_and_show_qris(OLD, "olduser")
o = created_order(OLD)
check("E4 tier lama Hotmail 200pcs reseller: 920/184000, topup 11200, tier old",
      o is not None and o.get("sell_each") == 920
      and o.get("sell_total") == 184000 and o.get("topup_cost") == 11200
      and o.get("manual_total") == 195200 and o.get("price_tier") == "old",
      "got %s" % (o or None))

# E5: tier baru, promo 10pcs 1d -> 230/2300/0/2300, tier new.
reset_files()
setup_create([])
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 10,
                                   "dur": "1", "tipe": "urut"}}
b.create_order_and_show_qris(NEW, "newuser")
o = created_order(NEW)
check("E5 tier baru promo 10pcs: 230/2300, topup 0, tier new",
      o is not None and o.get("sell_each") == 230
      and o.get("sell_total") == 2300 and o.get("topup_cost") == 0
      and o.get("manual_total") == 2300 and o.get("price_tier") == "new",
      "got %s" % (o or None))

# E6: order tier lama TIDAK di-repricing setelah pembeli flip ke baru:
# order dibuat saat old (manual 3810, Promo Setia), saldo turun <200
# -> flip new, order tetap manual_total 3810 + price_tier old.
reset_files()
set_tier_file(grandfathered=(OLD,))
set_balance(OLD, 500)
setup_create(orders_with("done"))
state_store[str(OLD)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "dur": "1", "tipe": "urut"}}
b.create_order_and_show_qris(OLD, "olduser")
o = created_order(OLD)
_old_manual = o.get("manual_total") if o else None
set_balance(OLD, 100)
check("E6a setelah flip saldo<200: user_price_tier -> new",
      b.user_price_tier(OLD) == "new")
check("E6b order lama TIDAK di-repricing: manual tetap 3810, tier old",
      o is not None and _old_manual == 3810
      and o.get("manual_total") == 3810
      and o.get("sell_total") == 3600
      and o.get("price_tier") == "old", "got %s" % (o or None))
check("E6c order BARU setelah flip pakai harga baru (220, Promo Setia)",
      b.sell_price_for_user("regular_1d", 20, OLD) == 220)

# ================= F. pay_with_balance: tagihan = manual_total tersimpan =================
# F1: tier baru, saldo cukup -> dipotong manual_total baru (4800).
reset_files()
setup_create([])
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "dur": "1", "tipe": "urut"}}
b.create_order_and_show_qris(NEW, "newuser")
o = created_order(NEW)
b._credit_balance(NEW, 10000, "test")
b._queue_fulfill = lambda oid, src: True
# pay_with_balance butuh load_orders/save_one_order in-memory
_store = {oo["order_id"]: dict(oo) for oo in orders_now}
b.load_orders = lambda: [dict(x) for x in _store.values()]
b.save_one_order = lambda oo: _store.__setitem__(oo["order_id"], dict(oo))
check("F1 pay_with_balance tier baru: potong 4800 (bukan 4210 lama)",
      o is not None and b.pay_with_balance(NEW, o["order_id"]) is True
      and b.get_user_balance(NEW) == 5200,
      "bal=%s" % b.get_user_balance(NEW))

# F2: tier lama, saldo cukup -> dipotong manual_total lama (4210).
reset_files()
set_tier_file(grandfathered=(OLD,))
set_balance(OLD, 500)
setup_create(orders_with("done"))
state_store[str(OLD)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "dur": "1", "tipe": "urut"}}
b.create_order_and_show_qris(OLD, "olduser")
o = created_order(OLD)
b._credit_balance(OLD, 10000, "test")
_store = {oo["order_id"]: dict(oo) for oo in orders_now}
b.load_orders = lambda: [dict(x) for x in _store.values()]
b.save_one_order = lambda oo: _store.__setitem__(oo["order_id"], dict(oo))
check("F2 pay_with_balance tier lama: potong 3810 (sell 3600 + 7%, Promo Setia)",
      o is not None and b.pay_with_balance(OLD, o["order_id"]) is True
      and b.get_user_balance(OLD) == 10500 - 3810,
      "bal=%s" % b.get_user_balance(OLD))

# ================= G. wallet reserve per tier =================
reset_files()
check("G1 worst pair baru: 1 Hari kupon (150, 200)",
      b._wallet_worst_modal_paid_pair("new") == (150, 200))
check("G2 worst pair lama: Hotmail kupon (800, 946)",
      b._wallet_worst_modal_paid_pair("old") == (800, 946))
check("G3 ekuivalen baru 1350 -> 1013; lama 1106 -> 936; 0 -> 0",
      b._wallet_modal_equivalent(1350, "new") == 1013
      and b._wallet_modal_equivalent(1106, "old") == 936
      and b._wallet_modal_equivalent(0, "new") == 0)
# G4 yang benar: OLD harus grandfathered + saldo >=200 supaya tier old.
reset_files()
set_tier_file(grandfathered=(OLD,))
set_balance(OLD, 1106)
set_balance(NEW, 1350)
check("G4 reserve entries per-tier: baru 1350->1013 + lama 1106->936 = 1949",
      b._wallet_reserve_required_entries([(NEW, 1350), (OLD, 1106)]) == 1949,
      "got %s" % b._wallet_reserve_required_entries([(NEW, 1350), (OLD, 1106)]))
check("G5 reserve user baru 4212 -> 3159 (ceil 4212*150/200)",
      b._wallet_modal_equivalent(4212, "new") == 3159)
check("G6 reserve user lama 4212 -> 3562 (ceil 4212*800/946)",
      b._wallet_modal_equivalent(4212, "old") == 3562)

# ================= H. summary + upsell per tier =================
reset_files()
install_stubs([])
text, _pid = b.gsuite_summary_text(NEW, 20, "1", "urut")
check("H1 summary tier baru 20pcs 1d: Rp240 / Rp4.800",
      "Harga Satuan: Rp240" in text and "Total Produk: Rp4.800" in text,
      "got %r" % text)
reset_files()
set_tier_file(grandfathered=(OLD,))
set_balance(OLD, 500)
install_stubs(orders_with("done"))
text, _pid = b.gsuite_summary_text(OLD, 20, "1", "urut")
# Audit mendalam 7 Des 2026, F5: total ringkasan tier lama = yang
# benar-benar ditagih (manual_total 3600 + 7% modal 210 = 3810),
# bukan sell_total saja.
check("H2 summary tier lama 20pcs 1d Promo Setia: Rp180 / Rp3.810",
      "Harga Satuan: Rp180" in text and "Total Produk: Rp3.810" in text,
      "got %r" % text)
check("H3 upsell 7d tier baru: Rp870/Rp124/Rp1.680/hemat Rp810",
      b.upsell_7d_after_delivery_text(NEW) ==
      "Akun kamu sudah terkirim, semoga lancar pakainya 😊\n\n"
      "Buat order berikutnya, coba 7 Hari: Rp870 buat seminggu, "
      "jatuhnya Rp124 per hari. Beli 1 Hari 7 kali habis Rp1.680, "
      "jadi hemat Rp810.")
check("H4 upsell 7d tier lama: Rp800/Rp114/Rp1.400/hemat Rp600",
      b.upsell_7d_after_delivery_text(OLD) ==
      "Akun kamu sudah terkirim, semoga lancar pakainya 😊\n\n"
      "Buat order berikutnya, coba 7 Hari: Rp800 buat seminggu, "
      "jatuhnya Rp114 per hari. Beli 1 Hari 7 kali habis Rp1.400, "
      "jadi hemat Rp600.")
check("H5 upsell default (tanpa chat) = tier baru",
      b.upsell_7d_after_delivery_text() ==
      b.upsell_7d_after_delivery_text(NEW))

# ================= I. katalog tier-aware =================
reset_files()
install_stubs([])
check("I1 format_catalog tier baru: 1 Hari Rp240, Hotmail Rp1.270",
      "Harga Rp240/akun" in b.format_catalog([dict(p) for p in CATALOG], NEW)
      and "Harga Rp1.270/akun" in b.format_catalog([dict(p) for p in CATALOG], NEW))
reset_files()
set_tier_file(grandfathered=(OLD,))
set_balance(OLD, 500)
install_stubs([])
check("I2 format_catalog tier lama: 1 Hari Rp200, Hotmail Rp1.050",
      "Harga Rp200/akun" in b.format_catalog([dict(p) for p in CATALOG], OLD)
      and "Harga Rp1.050/akun" in b.format_catalog([dict(p) for p in CATALOG], OLD))

# restore module-level file paths (test files run in separate
# subprocesses, but keep the module clean anyway)
b.PRICE_TIER_FILE = _ORIG_TIER_FILE
b.USER_BALANCES_FILE = _ORIG_BAL_FILE
reset_files()

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
