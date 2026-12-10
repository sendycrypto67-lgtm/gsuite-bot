"""Tests for qty 10 at NORMAL list price for ALL users (promo 10 pcs
REMOVED 9 Des 2026, Sendy: "Ya, hapus semua jalur di bawah 50 ribu juga").
Mock-based, no RDP, no network, no Telegram. Run: python3 test_promo10.py

Spec (sejak 9 Des 2026):
- 10 pcs BUKAN promo lagi: harga list normal Rp240/akun (1 Hari),
  untuk pengguna baru maupun lama, termasuk Pre-Order dan langganan.
  Tidak ada lagi label "🔥 10 PROMO", baris promo, gerbang pengguna-baru,
  atau pengecualian @modularbase tanpa batas.
- 10 pcs DIBUKA untuk SEMUA durasi Regular 1/3/7 Hari (Sendy 10 Des
  2026 23:15 WIB, "buka 10 pcs buat semua durasi"): larangan lama
  4 Des 2026 (10 hanya 1 Hari) DICABUT. Tombol 10 di durasi 3/7
  memesan 10 pcs di durasi itu; ketik manual "10" di 3/7 diizinkan;
  create 10 di 3/7 berhasil dengan harga list (560/880 per akun).
- DISPLAY: tombol 10 label jumlah biasa ("10pcs" / "✓ 10pcs") di semua
  durasi untuk semua pengguna. Baris durasi selalu tampil 1/3/7 Hari,
  berapa pun jumlah yang dipilih.
- Hotmail TIDAK terpengaruh (min 200, alur terpisah). YouTube B (dur 35)
  juga tidak terpengaruh.
- Exact user-facing strings:
  - button: "10pcs" (unselected) / "✓ 10pcs" (selected)
  - TIDAK ADA lagi penolakan 10 pcs di 3/7 Hari; pesan lama
    "10 pcs hanya tersedia untuk 1 Hari..." sudah dihapus dari kode.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b
# Audit mendalam 7 Des 2026, area 5: pin file data ke /tmp supaya
# tes tidak pernah menyentuh file data asli di folder repo.
# (PRICE_TIER_FILE dihapus 9 Des 2026 bersama mesin tier.)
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


# ---------- promo 10 pcs GONE (9 Des 2026) ----------
check("P0 tidak ada lagi konstanta/fungsi promo 10 pcs",
      not hasattr(b, "PROMO10_LABEL")
      and not hasattr(b, "PROMO10_LINE")
      and not hasattr(b, "PROMO10_PRICE")
      and not hasattr(b, "PROMO10_PRICE_OLD")
      and not hasattr(b, "PROMO10_REJECT_MSG")
      and not hasattr(b, "PROMO10_PRODUCTS")
      and not hasattr(b, "PROMO10_UNLIMITED_USERS")
      and not hasattr(b, "has_completed_order")
      and not hasattr(b, "promo10_unlimited")
      and not hasattr(b, "promo10_is_new"))
check("P0b QTY10 == 10, MIN_GSUITE_QTY stays 10, DEFAULT 50",
      b.QTY10 == 10 and b.MIN_GSUITE_QTY == 10 and b.DEFAULT_GSUITE_QTY == 50)
check("P0c larangan 10-hanya-1-Hari DICABUT (10 Des 2026)",
      not hasattr(b, "QTY10_FORBIDDEN_DURS")
      and not hasattr(b, "QTY10_FORBIDDEN_PRODUCTS")
      and not hasattr(b, "QTY10_ONLY_1D_MSG"))

# ---------- gsuite_quantities_for_user: full list for everyone ----------
install_stubs([])
for dur in ("1", "3", "7"):
    check("P6 new user dur %s sees full list incl 10" % dur,
          b.gsuite_quantities_for_user(NEW, dur) == [10, 20, 50, 100, 200, 300, 500],
          "got %s" % b.gsuite_quantities_for_user(NEW, dur))
install_stubs(orders_with("done"))
for dur in ("1", "3", "7"):
    check("P7 returning user dur %s sees full list incl 10" % dur,
          b.gsuite_quantities_for_user(OLD, dur) == [10, 20, 50, 100, 200, 300, 500],
          "got %s" % b.gsuite_quantities_for_user(OLD, dur))
check("P8 returning user dur 35 (YouTube) keeps 10",
      b.gsuite_quantities_for_user(OLD, "35") == [10, 20, 50, 100, 200, 300, 500])

# ---------- show_gsuite_order: plain 10 button, no promo line ----------
install_stubs([])
b.show_gsuite_order(NEW, qty=20, dur="1")
btns = buttons_of_last_edit()
check("P9 new user sees plain '10pcs' button (no 🔥)",
      ("10pcs", "oq:10") in btns
      and not any("🔥" in t for t, _ in btns), "got %s" % btns)
check("P9b no promo line for qty 20",
      "🔥" not in edits[-1][1])

install_stubs([])
b.show_gsuite_order(NEW, qty=10, dur="1")
check("P9c qty 10: no promo line, harga list Rp240 / Rp2.400",
      "🔥" not in edits[-1][1]
      and "Harga Satuan: Rp240" in edits[-1][1]
      and "Total Produk: Rp2.400" in edits[-1][1],
      repr(edits[-1][1]))

install_stubs(orders_with("done"))
for dur in ("1", "3", "7"):
    edits.clear()
    b.show_gsuite_order(OLD, qty=20, dur=dur)
    btns = buttons_of_last_edit()
    check("P10 returning user dur %s: oq:10 button shown" % dur,
          any(cb == "oq:10" for _, cb in btns), "got %s" % btns)
    check("P10b returning user dur %s: no promo line" % dur,
          "🔥" not in edits[-1][1])

# stale draft qty 10 for a returning user -> STAYS 10 (no normalization)
install_stubs(orders_with("done"))
state_store[str(OLD)] = {"draft": {"product": "regular_1d", "quantity": 10,
                                   "dur": "1", "tipe": "urut"}}
b.show_gsuite_order(OLD)
btns = buttons_of_last_edit()
check("P11 stale draft 10 stays: 10 selected, oq:10 present",
      ("✓ 10pcs", "oq:10") in btns, "got %s" % btns)
check("P11b stale draft 10 stays: summary shows 10 pcs",
      "Jumlah: 10 pcs" in edits[-1][1])

# new user selecting 10 -> selected label is the plain qty label
install_stubs([])
b.show_gsuite_order(NEW, qty=10, dur="1")
btns = buttons_of_last_edit()
check("P12 new user qty 10 selected label '✓ 10pcs'",
      ("✓ 10pcs", "oq:10") in btns, "got %s" % btns)

# new user on dur 3/7: the oq:10 button IS shown (plain label),
# tapping it moves the duration to 1 Hari; no promo line on 3/7.
install_stubs([])
for dur in ("3", "7"):
    edits.clear()
    b.show_gsuite_order(NEW, qty=20, dur=dur)
    btns = buttons_of_last_edit()
    check("P12b new user dur %s: oq:10 button shown (plain label)" % dur,
          ("10pcs", "oq:10") in btns, "got %s" % btns)
    check("P12c new user dur %s: no promo line" % dur,
          "🔥" not in edits[-1][1])

# qty 10 di dur 3: baris durasi tetap tampil 1/3/7 Hari (10 Des 2026).
install_stubs([])
b.show_gsuite_order(NEW, qty=10, dur="3")
btns = buttons_of_last_edit()
check("P12d qty 10 dur 3: ketiga tombol durasi tampil",
      ("1 Hari", "odur:1") in btns and ("✓ 3 Hari", "odur:3") in btns
      and ("7 Hari", "odur:7") in btns, "got %s" % btns)

# ---------- gsuite_summary_text: no promo line ----------
install_stubs([])
text, _pid = b.gsuite_summary_text(NEW, 10, "1", "urut")
check("P13 summary new user qty 10: no promo line, Rp240 / Rp2.400",
      "🔥" not in text
      and "Harga Satuan: Rp240" in text and "Total Produk: Rp2.400" in text,
      "got %r" % text)
install_stubs([])
text, _pid = b.gsuite_summary_text(NEW, 20, "1", "urut")
check("P13b summary new user qty 20: no promo line",
      "🔥" not in text)
install_stubs(orders_with("done"))
text, _pid = b.gsuite_summary_text(OLD, 20, "1", "urut")
check("P14 summary returning user: no promo line", "🔥" not in text)

# ---------- oq: callback: returning user taps 10 -> ALLOWED ----------
install_stubs(orders_with("done"))
state_store[str(OLD)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "dur": "1", "tipe": "urut"}}
b.handle_callback({"id": "q1", "data": "oq:10",
                   "message": {"message_id": 5, "chat": {"id": OLD}},
                   "from": {"username": "olduser"}})
check("P15 returning user oq:10 allowed (no rejection)",
      not any("hanya bisa dibeli 1 kali" in t for _, t in sent),
      "sent=%s" % [t for _, t in sent])
btns = buttons_of_last_edit()
check("P15b returning user oq:10 shows 10 selected",
      ("✓ 10pcs", "oq:10") in btns, "got %s" % btns)
check("P15c returning user oq:10 creates no order", len(orders_now) == 1)

# oq: callback: new user taps 10 -> allowed
install_stubs([])
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "dur": "1", "tipe": "urut"}}
b.handle_callback({"id": "q2", "data": "oq:10",
                   "message": {"message_id": 5, "chat": {"id": NEW}},
                   "from": {"username": "newuser"}})
check("P16 new user oq:10 allowed (no rejection)",
      not any("hanya bisa dibeli 1 kali" in t for _, t in sent))
btns = buttons_of_last_edit()
check("P16b new user oq:10 shows 10 selected",
      ("✓ 10pcs", "oq:10") in btns, "got %s" % btns)

# oq: callback: returning user taps 10 on dur 3 -> moves to 1 Hari qty 10
install_stubs(orders_with("done"))
state_store[str(OLD)] = {"draft": {"product": "regular_3d", "quantity": 20,
                                   "dur": "3", "tipe": "urut"}}
b.handle_callback({"id": "q3", "data": "oq:10",
                   "message": {"message_id": 5, "chat": {"id": OLD}},
                   "from": {"username": "olduser"}})
check("P16c returning user oq:10 dur 3 STAYS dur 3 qty 10 (10 Des 2026)",
      not any("10 pcs hanya tersedia" in t for _, t in sent)
      and "Durasi: 3 hari" in edits[-1][1]
      and "Jumlah: 10 pcs" in edits[-1][1],
      "sent=%s edits=%s" % ([t for _, t in sent], edits[-1][1] if edits else ""))
btns = buttons_of_last_edit()
check("P16d returning user oq:10 dur 3 shows 10 selected",
      ("✓ 10pcs", "oq:10") in btns, "got %s" % btns)

# oq: callback: NEW user taps 10 on dur 3 -> moves to 1 Hari qty 10.
install_stubs([])
state_store[str(NEW)] = {"draft": {"product": "regular_3d", "quantity": 20,
                                   "dur": "3", "tipe": "urut"}}
b.handle_callback({"id": "q4", "data": "oq:10",
                   "message": {"message_id": 5, "chat": {"id": NEW}},
                   "from": {"username": "newuser"}})
check("P16e new user oq:10 dur 3 STAYS dur 3 qty 10 (10 Des 2026)",
      not any("10 pcs hanya tersedia" in t for _, t in sent)
      and "Durasi: 3 hari" in edits[-1][1]
      and "Jumlah: 10 pcs" in edits[-1][1]
      and "🔥" not in edits[-1][1],
      "sent=%s edits=%s" % ([t for _, t in sent], edits[-1][1] if edits else ""))

# ---------- handle_input_state: manual "10" ----------
install_stubs(orders_with("done"))
state_store[str(OLD)] = {"input": "qty_gsuite",
                         "draft": {"product": "regular_1d", "dur": "1", "tipe": "urut"}}
b.handle_input_state(OLD, "olduser", "10")
check("P17 manual '10' by returning user allowed (no rejection)",
      not any("10 pcs hanya tersedia" in t for _, t in sent))
install_stubs([])
state_store[str(NEW)] = {"input": "qty_gsuite",
                         "draft": {"product": "regular_1d", "dur": "1", "tipe": "urut"}}
b.handle_input_state(NEW, "newuser", "10")
check("P18 manual '10' by new user allowed (no rejection)",
      not any("10 pcs hanya tersedia" in t for _, t in sent))

# manual "10" typed on dur 3 -> ALLOWED for ANY user (10 Des 2026).
install_stubs([])
state_store[str(NEW)] = {"input": "qty_gsuite",
                         "draft": {"product": "regular_3d", "dur": "3", "tipe": "urut"}}
b.handle_input_state(NEW, "newuser", "10")
check("P18b manual '10' dur 3 by new user allowed (10 Des 2026)",
      not any("10 pcs hanya tersedia" in t for _, t in sent)
      and "Durasi: 3 hari" in edits[-1][1]
      and "Jumlah: 10 pcs" in edits[-1][1],
      "sent=%s edits=%s" % ([t for _, t in sent], edits[-1][1] if edits else ""))

# ---------- create_order_and_show_qris: no promo gate ----------
install_stubs(orders_with("done"))
state_store[str(OLD)] = {"draft": {"product": "regular_1d", "quantity": 10,
                                   "dur": "1", "tipe": "urut"}}
b.create_order_and_show_qris(OLD, "olduser")
check("P19 create gate lets returning user pass 10 (no promo rejection)",
      not any("hanya bisa dibeli 1 kali" in t for _, t in sent))
check("P19b returning user 10 still creates no order here (balance check blocks)",
      len(orders_now) == 1)
check("P19c create gate reaches supplier balance check (no promo block)",
      any("Saldo supplier sedang tidak bisa dicek" in t for _, t in sent),
      repr([t[:80] for _, t in sent]))

install_stubs([])
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 10,
                                   "dur": "1", "tipe": "urut"}}
b.create_order_and_show_qris(NEW, "newuser")
check("P20 create gate lets new user pass 10 (no promo rejection)",
      not any("hanya bisa dibeli 1 kali" in t for _, t in sent))
check("P20b new user 10 still creates no order here (balance check blocks)",
      len(orders_now) == 0)

# returning user CAN still order 20 (unchanged)
install_stubs(orders_with("done"))
state_store[str(OLD)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "dur": "1", "tipe": "urut"}}
b.create_order_and_show_qris(OLD, "olduser")
check("P21 returning user ordering 20 is NOT promo-rejected",
      not any("hanya bisa dibeli 1 kali" in t for _, t in sent))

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
# P24: new user, 10 acak — batas acak 15 >= 10, lolos, order dibuat
# dengan harga list Rp240 (bukan promo).
setup_create([])
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 10,
                                   "dur": "1", "tipe": "acak"}}
b.create_order_and_show_qris(NEW, "newuser")
check("P24 create gate per tipe meloloskan 10 acak saat batas acak 15 (harga list 240)",
      created_order(NEW) is not None
      and created_order(NEW).get("sell_each") == 240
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
check("P22b Hotmail min tetap 200 (tidak terpengaruh buka 10 pcs)",
      b.MIN_HOTMAIL_QTY == 200)
check("P22c no promo line in Hotmail summary",
      "🔥" not in edits[-1][1])

# ---------- sell_price_for_user: FLAT list price ----------
install_stubs([])
check("Q1 helper new user 10pcs: list 240/560/880 (no promo)",
      b.sell_price_for_user("regular_1d", 10, NEW) == 240
      and b.sell_price_for_user("regular_3d", 10, NEW) == 560
      and b.sell_price_for_user("regular_7d", 10, NEW) == 880)
install_stubs(orders_with("done"))
check("Q2 helper returning user 10pcs: list 240/560/880 (same as new)",
      b.sell_price_for_user("regular_1d", 10, OLD) == 240
      and b.sell_price_for_user("regular_3d", 10, OLD) == 560
      and b.sell_price_for_user("regular_7d", 10, OLD) == 880)
install_stubs([])
check("Q3 helper new user 20pcs -> list price",
      b.sell_price_for_user("regular_1d", 20, NEW) == 240
      and b.sell_price_for_user("regular_3d", 20, NEW) == 560
      and b.sell_price_for_user("regular_7d", 20, NEW) == 880)
install_stubs([])
check("Q4 helper Hotmail never promo",
      b.sell_price_for_user("hotmail", 200, NEW) == 1270
      and b.sell_price_for_user("hotmail", 10, NEW) == 1270)
install_stubs(orders_with("done"))
check("Q4b helper Hotmail returning user: harga list 1270",
      b.sell_price_for_user("hotmail", 200, OLD) == 1270)

# ---------- full create: new user 10 pcs, harga list ----------
# 1 Hari: list (240/2400/0/2400). 3/7 Hari sejak 10 Des 2026 JUGA
# bisa: 3 Hari 560/5600/modal 3500, 7 Hari 880/8800/modal 5500.
setup_create([])
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 10,
                                   "dur": "1", "tipe": "urut"}}
b.create_order_and_show_qris(NEW, "newuser")
o = created_order(NEW)
exp_pay, _fee = expected_pay(2400)
check("Q5 new user 10pcs 1d: sell_each 240 (list, bukan promo)",
      o is not None and o.get("sell_each") == 240,
      "got %s" % (o or None))
check("Q5b new user 10pcs 1d: sell_total 2400, topup 0, manual_total 2400",
      o is not None and o.get("sell_total") == 2400
      and o.get("topup_cost") == 0 and o.get("manual_total") == 2400,
      "got %s" % (o or None))
check("Q5c new user 10pcs 1d: pay_total %d" % exp_pay,
      o is not None and o.get("pay_total") == exp_pay,
      "got %s" % (o or None))
check("Q5d new user 10pcs 1d: modal UNCHANGED (modal_total 1500)",
      o is not None and o.get("modal_each") == 150
      and o.get("modal_total") == 1500,
      "got %s" % (o or None))
check("Q5e new user 10pcs 1d: payment screen shows list amount",
      any(b.rp(2400) in t or b.rp(exp_pay) in t for _, t in sent),
      "sent=%s" % [t for _, t in sent])
for pid, dur, sell, modal in (("regular_3d", "3", 560, 350),
                               ("regular_7d", "7", 880, 550)):
    setup_create([])
    state_store[str(NEW)] = {"draft": {"product": pid, "quantity": 10,
                                       "dur": dur, "tipe": "urut"}}
    b.create_order_and_show_qris(NEW, "newuser")
    o = created_order(NEW)
    check("Q5f new user 10pcs %s: create BERHASIL harga list" % pid,
          o is not None and o.get("sell_each") == sell
          and o.get("sell_total") == sell * 10
          and o.get("modal_each") == modal
          and o.get("modal_total") == modal * 10
          and not any("10 pcs hanya tersedia" in t for _, t in sent),
          "got %r" % ((orders_now, sent),))

# ---------- summary shows list totals ----------
install_stubs([])
text, _pid = b.gsuite_summary_text(NEW, 10, "1", "urut")
check("Q6 summary new user 10pcs 1d shows list Rp240 / Rp2.400",
      "Harga Satuan: Rp240" in text and "Total Produk: Rp2.400" in text,
      "got %r" % text)
text, _pid = b.gsuite_summary_text(NEW, 10, "3", "urut")
check("Q6b summary new user 10pcs 3d shows list Rp560 / Rp5.600",
      "Harga Satuan: Rp560" in text and "Total Produk: Rp5.600" in text,
      "got %r" % text)
text, _pid = b.gsuite_summary_text(NEW, 10, "7", "urut")
check("Q6c summary new user 10pcs 7d shows list Rp880 / Rp8.800",
      "Harga Satuan: Rp880" in text and "Total Produk: Rp8.800" in text,
      "got %r" % text)
install_stubs([])
text, _pid = b.gsuite_summary_text(NEW, 20, "1", "urut")
check("Q6d summary new user 20pcs shows list Rp240 / Rp4.800",
      "Harga Satuan: Rp240" in text and "Total Produk: Rp4.800" in text)
install_stubs(orders_with("done"))
text, _pid = b.gsuite_summary_text(OLD, 20, "1", "urut")
check("Q7 summary returning user 20pcs shows harga list Rp240 / Rp4.800",
      "Harga Satuan: Rp240" in text and "Total Produk: Rp4.800" in text)
text, _pid = b.gsuite_summary_text(OLD, 10, "1", "urut")
check("Q7b summary returning user qty 10 shows list Rp240 / Rp2.400",
      "Harga Satuan: Rp240" in text and "Total Produk: Rp2.400" in text)

# ---------- full create: normal totals (no promo) ----------
# returning user 20 pcs 1d -> harga list: 240/4800/0/4800
setup_create(orders_with("done"))
state_store[str(OLD)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "dur": "1", "tipe": "urut"}}
b.create_order_and_show_qris(OLD, "olduser")
o = created_order(OLD)
exp_pay, _fee = expected_pay(4800)
check("Q8 returning user 20pcs 1d: harga list totals 240/4800/0/4800",
      o is not None and o.get("sell_each") == 240 and o.get("sell_total") == 4800
      and o.get("topup_cost") == 0 and o.get("manual_total") == 4800
      and o.get("pay_total") == exp_pay, "got %s" % (o or None))

# new user 20 pcs 1d -> list too
setup_create([])
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "dur": "1", "tipe": "urut"}}
b.create_order_and_show_qris(NEW, "newuser")
o = created_order(NEW)
exp_pay, _fee = expected_pay(4800)
check("Q9 new user 20pcs 1d: list totals (no promo)",
      o is not None and o.get("sell_each") == 240 and o.get("sell_total") == 4800
      and o.get("topup_cost") == 0 and o.get("manual_total") == 4800
      and o.get("pay_total") == exp_pay, "got %s" % (o or None))

# Hotmail 200 pcs new user -> normal: 1270/254000/0/254000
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
exp_pay, _fee = expected_pay(254000)
check("Q10 Hotmail 200pcs new user: normal totals, never promo",
      o is not None and o.get("sell_each") == 1270 and o.get("sell_total") == 254000
      and o.get("topup_cost") == 0 and o.get("manual_total") == 254000
      and o.get("pay_total") == exp_pay, "got %s" % (o or None))

# ---------- @modularbase: TANPA pengecualian (dihapus 9 Des 2026) ----------
# Dulu akun 5310306538 boleh beli 10 pcs 1 Hari harga promo berulang
# kali; sekarang diperlakukan persis seperti pengguna biasa: harga list.
UNLIMITED = 5310306538  # @modularbase

check("U1 tidak ada lagi daftar pengecualian promo 10 pcs",
      not hasattr(b, "PROMO10_UNLIMITED_USERS")
      and not hasattr(b, "promo10_unlimited")
      and not hasattr(b, "promo10_is_new"))
install_stubs(orders_with("done", who=UNLIMITED))
check("U5 modularbase dengan order selesai lihat jumlah 10 (seperti semua orang)",
      b.gsuite_quantities_for_user(UNLIMITED, "1") == [10, 20, 50, 100, 200, 300, 500])
check("U6 modularbase dengan order selesai harga list Rp240 (bukan promo)",
      b.sell_price_for_user("regular_1d", 10, UNLIMITED) == 240)
check("U7 modularbase qty 20 harga list 240",
      b.sell_price_for_user("regular_1d", 20, UNLIMITED) == 240)

install_stubs(orders_with("done", who=UNLIMITED))
b.show_gsuite_order(UNLIMITED, qty=20, dur="1")
btns = buttons_of_last_edit()
check("U8 modularbase dengan order selesai lihat tombol 10pcs biasa",
      ("10pcs", "oq:10") in btns, "got %s" % btns)

install_stubs(orders_with("done", who=UNLIMITED))
state_store[str(UNLIMITED)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                         "dur": "1", "tipe": "urut"}}
b.handle_callback({"id": "qU", "data": "oq:10",
                   "message": {"message_id": 5, "chat": {"id": UNLIMITED}},
                   "from": {"username": "Modularbase"}})
check("U9 modularbase ketuk 10 tidak ditolak",
      not any("hanya bisa dibeli 1 kali" in t for _, t in sent))
btns = buttons_of_last_edit()
check("U9b modularbase ketuk 10 tampil 10 terpilih",
      ("✓ 10pcs", "oq:10") in btns, "got %s" % btns)

# full create: modularbase dengan order selesai, 10 pcs 1d -> list
# totals 240/2400/0/2400 (sama seperti pengguna lain).
setup_create(orders_with("done", who=UNLIMITED))
state_store[str(UNLIMITED)] = {"draft": {"product": "regular_1d", "quantity": 10,
                                         "dur": "1", "tipe": "urut"}}
b.create_order_and_show_qris(UNLIMITED, "Modularbase")
o = created_order(UNLIMITED)
exp_pay, _fee = expected_pay(2400)
check("U10 modularbase order 10pcs 1d: list totals 240/2400/0/2400",
      o is not None and o.get("sell_each") == 240 and o.get("sell_total") == 2400
      and o.get("topup_cost") == 0 and o.get("manual_total") == 2400
      and o.get("pay_total") == exp_pay, "got %s" % (o or None))

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
