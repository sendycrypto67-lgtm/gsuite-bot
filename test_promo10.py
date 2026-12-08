"""Tests for the 10 pcs PROMO for new users only (Sendy, 2 Des 2026;
narrowed to 1 Hari only 4 Des 2026; display reworked 4 Des 2026 08:18).
Mock-based, no RDP, no network, no Telegram. Run: python3 test_promo10.py

Spec:
- 10 pcs is a PROMO for NEW users only, buyable once, and ONLY for
  Regular 1 Hari (Sendy 4 Des 2026 01:53-01:55 WIB: "fitur beli 10
  khusus pengguna baru hanya untuk beli 10 pcs 1 hari. 3 dan 7 hari
  tidak bisa" / "Tidak ada 10pcs untuk 3 dan 7 hari"). The PRICE rule
  never changed: 10 pcs cannot be BOUGHT on 3/7 Hari.
- DISPLAY (Sendy 4 Des 2026 08:18 WIB): the 10 pcs button stays
  VISIBLE on 3/7 Hari for new users, labelled "🔥 10 PROMO" — tapping
  it moves the duration to 1 Hari (the promo) instead of rejecting.
  Returning users never see the 10 button on any Regular duration.
  When qty 10 is selected, the duration row shows ONLY 1 Hari; at
  qty 20+ all three duration buttons come back.
- The promo LINE is shown only when the promo really applies — the
  same gate as the promo price (Regular 1 Hari + qty 10 + new user).
  A new user on 1 Hari x 20 does NOT see the promo line.
- Only status "done" counts as "has bought". Failed/cancelled/expired
  orders do NOT count.
- Hotmail is NOT affected (min 200, separate flow). YouTube B (dur 35)
  is NOT affected by the promo rules either.
- Exact user-facing strings:
  - button: "🔥 10 PROMO" (new user, all Regular durations)
  - promo line: "🔥 10 pcs/1 hari PROMO khusus pengguna baru, hanya bisa dibeli 1 kali!"
  - rejection (returning user, any duration): "Promo 10 pcs khusus pengguna baru, hanya bisa dibeli 1 kali. Silakan pilih 20 ke atas."
  - rejection (typed "10" on 3/7 Hari, or create gate): "10 pcs hanya tersedia untuk 1 Hari. Silakan pilih 20 ke atas."
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b
# Audit mendalam 7 Des 2026, area 5: pin file data ke /tmp supaya
# tes tidak pernah menyentuh file data asli di folder repo.
b.PRICE_TIER_FILE = "/tmp/test_promo10_tier.json"
b.USER_BALANCES_FILE = "/tmp/test_promo10_balances.json"
b.REFERRALS_FILE = "/tmp/test_promo10_referrals.json"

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

CATALOG = [
    {"id": "regular_1d", "name": "Regular 1 Hari", "stock": 100, "raw_stock": 100,
     "available": True, "price_per_account": 150},
    {"id": "regular_3d", "name": "Regular 3 Hari", "stock": 100, "raw_stock": 100,
     "available": True, "price_per_account": 350},
    {"id": "regular_7d", "name": "Regular 7 Hari", "stock": 100, "raw_stock": 100,
     "available": True, "price_per_account": 550},
    {"id": "hotmail", "name": "Hotmail", "stock": 100, "raw_stock": 100,
     "available": True, "price_per_account": 800},
]


def orders_with(*statuses, who=OLD):
    return [{"order_id": "GSB-T%d" % i, "status": s, "buyer_chat_id": who}
            for i, s in enumerate(statuses)]


# ---------- stubs ----------
sent = []          # (chat_id, text) via send_message
edits = []         # (chat_id, text, reply_markup) via edit_nav
state_store = {}   # fake states.json keyed by str(chat_id)
orders_now = []    # fake orders.json content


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


# ---------- helpers for full order creation (price tests) ----------
# create_order_and_show_qris writes via save_orders and new_order_id;
# stub both so tests never touch the real orders.json / counter file.
_test_seq = [0]


def fake_save_orders(orders):
    global orders_now
    orders_now = list(orders)


def fake_new_order_id():
    _test_seq[0] += 1
    return "GSB-TEST-%04d" % _test_seq[0]


def setup_create(orders):
    """install_stubs + balance OK + in-memory save + test order ids,
    so create_order_and_show_qris runs through to order creation."""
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


def expected_pay(manual):
    if b.KARUHUN_ENABLED and not b.IPAYMU_ENABLED:
        return manual, 0
    return b.ipaymu_gross_up(manual)


def buttons_of_last_edit():
    kb = edits[-1][2] or {}
    out = []
    for row in kb.get("inline_keyboard") or []:
        for btn in row:
            out.append((btn.get("text"), btn.get("callback_data")))
    return out


# ---------- exact strings ----------
check("P0 label exact", b.PROMO10_LABEL == "🔥 10 PROMO")
check("P0 line exact",
      b.PROMO10_LINE == "🔥 10 pcs/1 hari PROMO khusus pengguna baru, hanya bisa dibeli 1 kali!")
check("P0 reject exact",
      b.PROMO10_REJECT_MSG == "Promo 10 pcs khusus pengguna baru, hanya bisa dibeli 1 kali. "
                              "Silakan pilih 20 ke atas.")
check("P0 MIN_GSUITE_QTY stays 10", b.MIN_GSUITE_QTY == 10)
check("P0 DEFAULT_GSUITE_QTY is 50 (not 10)", b.DEFAULT_GSUITE_QTY == 50)

# ---------- has_completed_order ----------
install_stubs([])
check("P1 no orders -> new user", not b.has_completed_order(NEW))
install_stubs(orders_with("failed_api", "cancelled", "expired_karuhun",
                          "awaiting_proof", "awaiting_karuhun", "placing_order",
                          "failed_stock", "failed_balance"))
check("P2 failed/cancelled/expired/pending do NOT count",
      not b.has_completed_order(OLD))
install_stubs(orders_with("done"))
check("P3 one done order -> returning user", b.has_completed_order(OLD))
install_stubs(orders_with("done", who=OTHER))
check("P4 other user's done order does not count", not b.has_completed_order(OLD))
install_stubs(orders_with("cancelled", "done"))
check("P5 done among others counts", b.has_completed_order(OLD))

# ---------- gsuite_quantities_for_user ----------
install_stubs([])
check("P6 new user dur 1 sees 10 (promo)",
      b.gsuite_quantities_for_user(NEW, "1") == [10, 20, 50, 100, 200, 300, 500])
for dur in ("3", "7"):
    check("P6b new user dur %s: 10 shown (tapping it moves to 1 Hari)" % dur,
          b.gsuite_quantities_for_user(NEW, dur) == [10, 20, 50, 100, 200, 300, 500],
          "got %s" % b.gsuite_quantities_for_user(NEW, dur))
install_stubs(orders_with("done"))
for dur in ("1", "3", "7"):
    check("P7 returning user dur %s hides 10" % dur,
          b.gsuite_quantities_for_user(OLD, dur) == [20, 50, 100, 200, 300, 500],
          "got %s" % b.gsuite_quantities_for_user(OLD, dur))
check("P8 returning user dur 35 (YouTube) keeps 10",
      b.gsuite_quantities_for_user(OLD, "35") == [10, 20, 50, 100, 200, 300, 500])

# ---------- show_gsuite_order: button + promo line ----------
install_stubs([])
b.show_gsuite_order(NEW, qty=20, dur="1")
btns = buttons_of_last_edit()
check("P9 new user sees '🔥 10 PROMO' button",
      ("🔥 10 PROMO", "oq:10") in btns, "got %s" % btns)
check("P9b promo line NOT shown for qty 20 (promo needs qty 10)",
      b.PROMO10_LINE not in edits[-1][1])

install_stubs([])
b.show_gsuite_order(NEW, qty=10, dur="1")
check("P9c promo line shown for qty 10 (new text)",
      b.PROMO10_LINE in edits[-1][1]
      and b.PROMO10_LINE == "🔥 10 pcs/1 hari PROMO khusus pengguna baru, hanya bisa dibeli 1 kali!")

install_stubs(orders_with("done"))
for dur in ("1", "3", "7"):
    edits.clear()
    b.show_gsuite_order(OLD, qty=20, dur=dur)
    btns = buttons_of_last_edit()
    check("P10 returning user dur %s: no oq:10 button" % dur,
          not any(cb == "oq:10" for _, cb in btns), "got %s" % btns)
    check("P10b returning user dur %s: no promo line" % dur,
          b.PROMO10_LINE not in edits[-1][1])

# stale draft qty 10 for a returning user -> normalized to 20
install_stubs(orders_with("done"))
state_store[str(OLD)] = {"draft": {"product": "regular_1d", "quantity": 10,
                                   "dur": "1", "tipe": "urut"}}
b.show_gsuite_order(OLD)
btns = buttons_of_last_edit()
check("P11 stale draft 10 normalized: 20 selected, no oq:10",
      ("✓ 20pcs", "oq:20") in btns and not any(cb == "oq:10" for _, cb in btns),
      "got %s" % btns)
check("P11b stale draft 10 normalized: summary shows 20 pcs",
      "Jumlah: 20 pcs" in edits[-1][1])

# new user selecting 10 -> selected label keeps the PROMO mark
install_stubs([])
b.show_gsuite_order(NEW, qty=10, dur="1")
btns = buttons_of_last_edit()
check("P12 new user qty 10 selected label '✓ 🔥 10 PROMO'",
      ("✓ 🔥 10 PROMO", "oq:10") in btns, "got %s" % btns)

# new user on dur 3/7: the oq:10 button IS shown (labelled PROMO),
# tapping it moves the duration to 1 Hari; no promo line on 3/7.
install_stubs([])
for dur in ("3", "7"):
    edits.clear()
    b.show_gsuite_order(NEW, qty=20, dur=dur)
    btns = buttons_of_last_edit()
    check("P12b new user dur %s: oq:10 button shown (PROMO label)" % dur,
          ("🔥 10 PROMO", "oq:10") in btns, "got %s" % btns)
    check("P12c new user dur %s: no promo line" % dur,
          b.PROMO10_LINE not in edits[-1][1])

# ---------- gsuite_summary_text promo line ----------
install_stubs([])
text, _pid = b.gsuite_summary_text(NEW, 10, "1", "urut")
check("P13 summary promo line for new user qty 10", b.PROMO10_LINE in text)
install_stubs([])
text, _pid = b.gsuite_summary_text(NEW, 20, "1", "urut")
check("P13b summary promo line absent for new user qty 20",
      b.PROMO10_LINE not in text)
install_stubs(orders_with("done"))
text, _pid = b.gsuite_summary_text(OLD, 20, "1", "urut")
check("P14 summary promo line absent for returning user", b.PROMO10_LINE not in text)

# ---------- oq: callback: returning user taps stale 10 ----------
install_stubs(orders_with("done"))
state_store[str(OLD)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "dur": "1", "tipe": "urut"}}
b.handle_callback({"id": "q1", "data": "oq:10",
                   "message": {"message_id": 5, "chat": {"id": OLD}},
                   "from": {"username": "olduser"}})
check("P15 stale oq:10 rejected with exact message",
      any(t == b.PROMO10_REJECT_MSG for _, t in sent), "sent=%s" % [t for _, t in sent])
btns = buttons_of_last_edit()
check("P15b stale oq:10 re-renders without 10",
      not any(cb == "oq:10" for _, cb in btns), "got %s" % btns)
check("P15c stale oq:10 creates no order", len(orders_now) == 1)

# oq: callback: new user taps 10 -> allowed, no rejection
install_stubs([])
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "dur": "1", "tipe": "urut"}}
b.handle_callback({"id": "q2", "data": "oq:10",
                   "message": {"message_id": 5, "chat": {"id": NEW}},
                   "from": {"username": "newuser"}})
check("P16 new user oq:10 allowed (no rejection)",
      not any(t == b.PROMO10_REJECT_MSG for _, t in sent))
btns = buttons_of_last_edit()
check("P16b new user oq:10 shows 10 selected",
      ("✓ 🔥 10 PROMO", "oq:10") in btns, "got %s" % btns)

# oq: callback: returning user taps stale 10 on dur 3 -> rejected
# with the PROMO message (the guard runs first, any duration),
# screen re-renders with 20.
install_stubs(orders_with("done"))
state_store[str(OLD)] = {"draft": {"product": "regular_3d", "quantity": 20,
                                   "dur": "3", "tipe": "urut"}}
b.handle_callback({"id": "q3", "data": "oq:10",
                   "message": {"message_id": 5, "chat": {"id": OLD}},
                   "from": {"username": "olduser"}})
check("P16c returning user oq:10 dur 3 rejected (promo message)",
      any(t == b.PROMO10_REJECT_MSG for _, t in sent),
      "sent=%s" % [t for _, t in sent])
btns = buttons_of_last_edit()
check("P16d returning user oq:10 dur 3 re-renders without 10",
      not any(cb == "oq:10" for _, cb in btns), "got %s" % btns)

# oq: callback: NEW user taps 10 on dur 3 -> NOT rejected: the
# duration moves to 1 Hari with qty 10 (promo), no rejection message.
install_stubs([])
state_store[str(NEW)] = {"draft": {"product": "regular_3d", "quantity": 20,
                                   "dur": "3", "tipe": "urut"}}
b.handle_callback({"id": "q4", "data": "oq:10",
                   "message": {"message_id": 5, "chat": {"id": NEW}},
                   "from": {"username": "newuser"}})
check("P16e new user oq:10 dur 3 moves to 1 Hari qty 10 (no rejection)",
      not any(t in (b.QTY10_ONLY_1D_MSG, b.PROMO10_REJECT_MSG)
              for _, t in sent)
      and "Durasi: 1 hari" in edits[-1][1]
      and "Jumlah: 10 pcs" in edits[-1][1]
      and b.PROMO10_LINE in edits[-1][1],
      "sent=%s edits=%s" % ([t for _, t in sent], edits[-1][1] if edits else ""))

# ---------- handle_input_state: manual "10" ----------
install_stubs(orders_with("done"))
state_store[str(OLD)] = {"input": "qty_gsuite",
                         "draft": {"product": "regular_1d", "dur": "1", "tipe": "urut"}}
b.handle_input_state(OLD, "olduser", "10")
check("P17 manual '10' by returning user rejected",
      any(t == b.PROMO10_REJECT_MSG for _, t in sent))
check("P17b manual '10' creates no order", len(orders_now) == 1)
install_stubs([])
state_store[str(NEW)] = {"input": "qty_gsuite",
                         "draft": {"product": "regular_1d", "dur": "1", "tipe": "urut"}}
b.handle_input_state(NEW, "newuser", "10")
check("P18 manual '10' by new user allowed (no rejection)",
      not any(t == b.PROMO10_REJECT_MSG for _, t in sent))

# manual "10" typed on dur 3 -> rejected for ANY user (no 10 on 3/7).
install_stubs([])
state_store[str(NEW)] = {"input": "qty_gsuite",
                         "draft": {"product": "regular_3d", "dur": "3", "tipe": "urut"}}
b.handle_input_state(NEW, "newuser", "10")
check("P18b manual '10' dur 3 by new user rejected (10 hanya 1 Hari)",
      any(t == b.QTY10_ONLY_1D_MSG for _, t in sent),
      "sent=%s" % [t for _, t in sent])

# ---------- create_order_and_show_qris: final gate ----------
install_stubs(orders_with("done"))
state_store[str(OLD)] = {"draft": {"product": "regular_1d", "quantity": 10,
                                   "dur": "1", "tipe": "urut"}}
b.create_order_and_show_qris(OLD, "olduser")
check("P19 create gate rejects 10 for returning user",
      any(t == b.PROMO10_REJECT_MSG for _, t in sent))
check("P19b create gate creates no order", len(orders_now) == 1)
btns = buttons_of_last_edit()
check("P19c create gate re-shows screen without 10",
      not any(cb == "oq:10" for _, cb in btns), "got %s" % btns)

install_stubs([])
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 10,
                                   "dur": "1", "tipe": "urut"}}
b.create_order_and_show_qris(NEW, "newuser")
check("P20 create gate lets new user pass 10 (no promo rejection)",
      not any(t == b.PROMO10_REJECT_MSG for _, t in sent))
check("P20b new user 10 still creates no order here (balance check blocks)",
      len(orders_now) == 0)

# returning user CAN still order 20 (gate only blocks 10)
install_stubs(orders_with("done"))
state_store[str(OLD)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "dur": "1", "tipe": "urut"}}
b.create_order_and_show_qris(OLD, "olduser")
check("P21 returning user ordering 20 is NOT promo-rejected",
      not any(t == b.PROMO10_REJECT_MSG for _, t in sent))

# ---------- create gate per tipe (review 4 Des 2026) ----------
# Stok tampilan adalah max lintas tipe, jadi gerbang lebar di
# create_order lolos padahal tipe pembeli sendiri stoknya kurang.
# Gerbang per tipe harus menolak SEBELUM order dibuat.
_TMP_CEIL = "/tmp/test_promo10_ceiling.json"
if os.path.exists(_TMP_CEIL):
    os.remove(_TMP_CEIL)
_ORIG_CEIL = b.STOCK_CEILING_FILE
b.STOCK_CEILING_FILE = _TMP_CEIL
b._STOCK_CEILING_CACHE["at"] = 0
b.record_stock_ceiling("regular_1d", 15, "acak", catalog_stock=100)
b.record_stock_ceiling("regular_1d", 6, "urut", catalog_stock=100)
# P23: returning user, 20 urut — gerbang lebar lolos (stok 100),
# kedua tipe habis (urut 6 < 20, acak 15 < 20): TIDAK ada order baru,
# layar order tampil lagi dengan tombol Pre-Order, TANPA pesan panjang
# "sedang HABIS" (Pengaman Maintenance, Sendy 6 Des 2026 01:57 WIB).
setup_create(orders_with("done"))
state_store[str(OLD)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "dur": "1", "tipe": "urut"}}
b.create_order_and_show_qris(OLD, "olduser")
check("P23 create gate kedua tipe habis: tanpa order baru, layar PO tampil",
      len(orders_now) == 1
      and any(cb == "po_bayar" for _, cb in buttons_of_last_edit())
      and not any("sedang HABIS" in t for _, t in sent),
      repr((len(orders_now), sent, buttons_of_last_edit())))
# P24: new user, 10 acak — batas acak 15 >= 10, lolos, order dibuat.
setup_create([])
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 10,
                                   "dur": "1", "tipe": "acak"}}
b.create_order_and_show_qris(NEW, "newuser")
check("P24 create gate per tipe meloloskan 10 acak saat batas acak 15",
      created_order(NEW) is not None
      and not any("sedang HABIS" in t for _, t in sent),
      repr((orders_now, sent)))
# P25: new user, 20 acak — kedua tipe habis (acak 15 < 20, urut 6 < 20):
# ditolak tanpa order baru, layar order tampil lagi dengan tombol
# Pre-Order, TANPA pesan panjang "sedang HABIS".
setup_create([])
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "dur": "1", "tipe": "acak"}}
b.create_order_and_show_qris(NEW, "newuser")
check("P25 create gate kedua tipe habis: tanpa order baru, layar PO tampil",
      len(orders_now) == 0
      and any(cb == "po_bayar" for _, cb in buttons_of_last_edit())
      and not any("sedang HABIS" in t for _, t in sent),
      repr((len(orders_now), sent, buttons_of_last_edit())))
if os.path.exists(_TMP_CEIL):
    os.remove(_TMP_CEIL)
b.STOCK_CEILING_FILE = _ORIG_CEIL
b._STOCK_CEILING_CACHE["at"] = 0

# ---------- Hotmail unaffected ----------
install_stubs(orders_with("done"))
b.show_hotmail_order(OLD, qty=200)
btns = buttons_of_last_edit()
check("P22 Hotmail buttons unchanged for returning user",
      ("✓ 200pcs", "ohq:200") in btns and ("500pcs", "ohq:500") in btns,
      "got %s" % btns)
check("P22b Hotmail not in promo products", "hotmail" not in b.PROMO10_PRODUCTS)
check("P22c promo line never in Hotmail summary",
      b.PROMO10_LINE not in edits[-1][1])

# ---------- promo PRICE (Sendy 4 Des 2026: promo HANYA 1 Hari; NAIK 7 Des 2026: Rp230 tier baru / Rp190 tier lama) ----------
check("Q0 PROMO10_PRICE exact",
      b.PROMO10_PRICE == {"regular_1d": 230}
      and b.PROMO10_PRICE_OLD == {"regular_1d": 190},
      "got %s / %s" % (b.PROMO10_PRICE, b.PROMO10_PRICE_OLD))

# ---------- sell_price_for_user helper ----------
install_stubs([])
check("Q1 helper new user 10pcs 1d -> promo 230; 3d/7d -> NORMAL",
      b.sell_price_for_user("regular_1d", 10, NEW) == 230
      and b.sell_price_for_user("regular_3d", 10, NEW) == 560
      and b.sell_price_for_user("regular_7d", 10, NEW) == 870)
install_stubs(orders_with("done"))
check("Q2 helper returning user 10pcs -> NORMAL price",
      b.sell_price_for_user("regular_1d", 10, OLD) == 240
      and b.sell_price_for_user("regular_3d", 10, OLD) == 560
      and b.sell_price_for_user("regular_7d", 10, OLD) == 870)
install_stubs([])
check("Q3 helper new user 20pcs -> NORMAL price (promo only qty 10)",
      b.sell_price_for_user("regular_1d", 20, NEW) == 240
      and b.sell_price_for_user("regular_3d", 20, NEW) == 560
      and b.sell_price_for_user("regular_7d", 20, NEW) == 870)
install_stubs([])
# 9 Des 2026: Hotmail 200 ikut reseller 12% (1120); qty 10 (di bawah
# min) tetap harga list 1270. Promo 10 pcs tetap tidak berlaku.
check("Q4 helper Hotmail never promo (200pcs reseller 1120, 10pcs list 1270)",
      b.sell_price_for_user("hotmail", 200, NEW) == 1120
      and b.sell_price_for_user("hotmail", 10, NEW) == 1270)
install_stubs(orders_with("done"))
# 9 Des 2026: Hotmail 200 ikut reseller 12% tier baru (1120) yang
# menang atas Promo Setia 10% (1140); tetap bukan promo 10 pcs.
check("Q4b helper Hotmail returning user: reseller 1120 (bukan promo 10 pcs)",
      b.sell_price_for_user("hotmail", 200, OLD) == 1120)

# ---------- full create: new user 10 pcs ----------
# 1 Hari: promo (230/2300/0/2300, tier baru tanpa 7%). 3/7 Hari:
# TIDAK ADA 10 pcs — create ditolak, tidak ada order, pesan
# "10 pcs hanya 1 Hari".
setup_create([])
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 10,
                                   "dur": "1", "tipe": "urut"}}
b.create_order_and_show_qris(NEW, "newuser")
o = created_order(NEW)
exp_pay, _fee = expected_pay(2300)
check("Q5 new user 10pcs 1d: sell_each 230",
      o is not None and o.get("sell_each") == 230,
      "got %s" % (o or None))
check("Q5b new user 10pcs 1d: sell_total 2300, topup 0, manual_total 2300",
      o is not None and o.get("sell_total") == 2300
      and o.get("topup_cost") == 0 and o.get("manual_total") == 2300,
      "got %s" % (o or None))
check("Q5c new user 10pcs 1d: pay_total %d" % exp_pay,
      o is not None and o.get("pay_total") == exp_pay,
      "got %s" % (o or None))
check("Q5d new user 10pcs 1d: modal UNCHANGED (modal_total 1500)",
      o is not None and o.get("modal_each") == 150
      and o.get("modal_total") == 1500,
      "got %s" % (o or None))
check("Q5e new user 10pcs 1d: payment screen shows promo amount",
      any(b.rp(2300) in t or b.rp(exp_pay) in t for _, t in sent),
      "sent=%s" % [t for _, t in sent])
for pid, dur in (("regular_3d", "3"), ("regular_7d", "7")):
    setup_create([])
    state_store[str(NEW)] = {"draft": {"product": pid, "quantity": 10,
                                       "dur": dur, "tipe": "urut"}}
    b.create_order_and_show_qris(NEW, "newuser")
    check("Q5f new user 10pcs %s: create DITOLAK, tidak ada order" % pid,
          created_order(NEW) is None
          and any(t == b.QTY10_ONLY_1D_MSG for _, t in sent),
          "got %r" % ((orders_now, sent),))

# ---------- summary shows promo total ----------
install_stubs([])
text, _pid = b.gsuite_summary_text(NEW, 10, "1", "urut")
check("Q6 summary new user 10pcs 1d shows promo Rp230 / Rp2.300",
      "Harga Satuan: Rp230" in text and "Total Produk: Rp2.300" in text,
      "got %r" % text)
text, _pid = b.gsuite_summary_text(NEW, 10, "3", "urut")
check("Q6b summary new user 10pcs 3d shows NORMAL Rp560 / Rp5.600",
      "Harga Satuan: Rp560" in text and "Total Produk: Rp5.600" in text,
      "got %r" % text)
text, _pid = b.gsuite_summary_text(NEW, 10, "7", "urut")
check("Q6c summary new user 10pcs 7d shows NORMAL Rp870 / Rp8.700",
      "Harga Satuan: Rp870" in text and "Total Produk: Rp8.700" in text,
      "got %r" % text)
install_stubs([])
text, _pid = b.gsuite_summary_text(NEW, 20, "1", "urut")
check("Q6d summary new user 20pcs shows NORMAL Rp240 / Rp4.800",
      "Harga Satuan: Rp240" in text and "Total Produk: Rp4.800" in text)
install_stubs(orders_with("done"))
text, _pid = b.gsuite_summary_text(OLD, 20, "1", "urut")
check("Q7 summary returning user 20pcs shows Promo Setia Rp220 / Rp4.400",
      "Harga Satuan: Rp220" in text and "Total Produk: Rp4.400" in text
      and b.REPEAT_LINE in text)
text, _pid = b.gsuite_summary_text(OLD, 10, "1", "urut")
check("Q7b summary returning user qty 10 (direct) shows NORMAL Rp240 / Rp2.400",
      "Harga Satuan: Rp240" in text and "Total Produk: Rp2.400" in text)

# ---------- full create: normal totals (no promo) ----------
# returning user 20 pcs 1d -> Promo Setia: 220/4400/0/4400 (tier baru tanpa 7%)
setup_create(orders_with("done"))
state_store[str(OLD)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "dur": "1", "tipe": "urut"}}
b.create_order_and_show_qris(OLD, "olduser")
o = created_order(OLD)
exp_pay, _fee = expected_pay(4400)
check("Q8 returning user 20pcs 1d: Promo Setia totals 220/4400/0/4400",
      o is not None and o.get("sell_each") == 220 and o.get("sell_total") == 4400
      and o.get("topup_cost") == 0 and o.get("manual_total") == 4400
      and o.get("pay_total") == exp_pay, "got %s" % (o or None))

# new user 20 pcs 1d -> normal too (promo is only qty 10)
setup_create([])
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "dur": "1", "tipe": "urut"}}
b.create_order_and_show_qris(NEW, "newuser")
o = created_order(NEW)
exp_pay, _fee = expected_pay(4800)
check("Q9 new user 20pcs 1d: normal totals (promo only qty 10)",
      o is not None and o.get("sell_each") == 240 and o.get("sell_total") == 4800
      and o.get("topup_cost") == 0 and o.get("manual_total") == 4800
      and o.get("pay_total") == exp_pay, "got %s" % (o or None))

# Hotmail 200 pcs new user -> reseller 12%: 1120/224000/0/224000
# (9 Des 2026: qty 200 = ambang reseller; bukan lagi harga list 1270)
# (catalog stock for Hotmail is 100 in CATALOG, so raise it here:
# the order needs stock >= 200 to pass the live stock check)
setup_create([])
b.get_products = lambda force=False: [
    dict(p, stock=500, raw_stock=500) if p["id"] == "hotmail" else dict(p)
    for p in CATALOG]
state_store[str(NEW)] = {"draft": {"product": "hotmail", "quantity": 200,
                                   "dur": None, "tipe": "urut"}}
b.create_order_and_show_qris(NEW, "newuser")
o = created_order(NEW)
exp_pay, _fee = expected_pay(224000)
check("Q10 Hotmail 200pcs new user: reseller totals, never promo",
      o is not None and o.get("sell_each") == 1120 and o.get("sell_total") == 224000
      and o.get("topup_cost") == 0 and o.get("manual_total") == 224000
      and o.get("pay_total") == exp_pay, "got %s" % (o or None))

# ---------- promo 10 pcs TANPA BATAS untuk @modularbase ----------
# (Sendy, 6 Des 2026 01:24 WIB): akun keduanya boleh beli 10 pcs
# 1 Hari harga promo BERULANG KALI. Akun lain tetap 1 kali.
UNLIMITED = 5310306538  # @modularbase

install_stubs(orders_with("done", who=UNLIMITED))
check("U1 modularbase ada di daftar pengecualian",
      b.promo10_unlimited(UNLIMITED) and 5310306538 in b.PROMO10_UNLIMITED_USERS)
check("U2 akun biasa tidak masuk pengecualian",
      not b.promo10_unlimited(OLD) and not b.promo10_unlimited(NEW))
check("U3 modularbase tetap 'baru' untuk promo walau sudah order selesai",
      b.promo10_is_new(UNLIMITED))
install_stubs(orders_with("done", who=OLD))
check("U4 akun biasa dengan order selesai tetap 'lama' untuk promo",
      not b.promo10_is_new(OLD))
install_stubs(orders_with("done", who=UNLIMITED))
check("U5 modularbase dengan order selesai tetap lihat jumlah 10",
      b.gsuite_quantities_for_user(UNLIMITED, "1") == [10, 20, 50, 100, 200, 300, 500])
check("U6 modularbase dengan order selesai tetap harga promo Rp230",
      b.sell_price_for_user("regular_1d", 10, UNLIMITED) == 230)
check("U7 modularbase qty 20 dapat Promo Setia 220 (promo 10 pcs hanya qty 10)",
      b.sell_price_for_user("regular_1d", 20, UNLIMITED) == 220)

install_stubs(orders_with("done", who=UNLIMITED))
b.show_gsuite_order(UNLIMITED, qty=20, dur="1")
btns = buttons_of_last_edit()
check("U8 modularbase dengan order selesai tetap lihat tombol 🔥 10 PROMO",
      ("🔥 10 PROMO", "oq:10") in btns, "got %s" % btns)

install_stubs(orders_with("done", who=UNLIMITED))
state_store[str(UNLIMITED)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                         "dur": "1", "tipe": "urut"}}
b.handle_callback({"id": "qU", "data": "oq:10",
                   "message": {"message_id": 5, "chat": {"id": UNLIMITED}},
                   "from": {"username": "Modularbase"}})
check("U9 modularbase ketuk 10 tidak ditolak",
      not any(t == b.PROMO10_REJECT_MSG for _, t in sent))
btns = buttons_of_last_edit()
check("U9b modularbase ketuk 10 tampil 10 terpilih",
      ("✓ 🔥 10 PROMO", "oq:10") in btns, "got %s" % btns)

# full create: modularbase dengan order selesai, 10 pcs 1d -> promo
# totals 190/1900/0/1900 (sama seperti pengguna baru, tanpa 7%).
setup_create(orders_with("done", who=UNLIMITED))
state_store[str(UNLIMITED)] = {"draft": {"product": "regular_1d", "quantity": 10,
                                         "dur": "1", "tipe": "urut"}}
b.create_order_and_show_qris(UNLIMITED, "Modularbase")
o = created_order(UNLIMITED)
exp_pay, _fee = expected_pay(2300)
check("U10 modularbase order 10pcs 1d kedua dst: promo totals 230/2300/0/2300",
      o is not None and o.get("sell_each") == 230 and o.get("sell_total") == 2300
      and o.get("topup_cost") == 0 and o.get("manual_total") == 2300
      and o.get("pay_total") == exp_pay, "got %s" % (o or None))

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
