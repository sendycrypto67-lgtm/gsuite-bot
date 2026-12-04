"""Tests for the 7 Hari + GXP upsell (Sendy, 4 Des 2026).
Mock-based, no RDP, no network, no Telegram. Run: python3 test_upsell_7d_gxp.py

Spec (approved preview 4 Des 2026 07:50 WIB, "Setuju, pasang" 07:51 WIB):
1. Order screen 1 Hari: under the summary, the line
   "💡 7 Hari × <qty> akun cuma Rp<qty*800>. Beli 1 Hari 7 kali habis
   Rp<qty*1400>. Hemat Rp<qty*600>." (numbers follow the buyer qty).
   Only on dur 1, never on 3/7 Hari. (The "⚡ Lihat 7 Hari" button
   that used to sit under the line was removed 4 Des 2026 08:18 —
   it duplicated the 7 Hari button in the duration row.)
2. After 1 Hari accounts are delivered: ONE message per order
   "Akun kamu sudah terkirim, semoga lancar pakainya 😊\n\nBuat order
   berikutnya, coba 7 Hari: Rp800 buat seminggu, jatuhnya Rp114 per
   hari. Beli 1 Hari 7 kali habis Rp1.400, jadi hemat Rp600."
   with a "⚡ Lihat 7 Hari" button (oview7:<qty>). Only for
   regular_1d done orders, exactly once (flag upsell_7d_sent guards
   delivery resends / manual resends). Never for 3d/7d/Hotmail/GXP,
   never for failed/credited orders (they never reach deliver_accounts).
3. Stock-empty broadcast: when a Regular variant is empty, the line
   "Kalau tidak mau menunggu restock, GSuite X Payment (Pre-Order)
   masih bisa dipesan, akun dikirim begitu siap." is appended AFTER
   the rotating 365 template text (templates are NOT edited), with NO
   price, plus a "◈ Lihat GSuite X Payment" button (order_gxp).
   Hotmail-only empty: no GXP line, no button.
4. Promo 10 pcs vs upsell (Sendy 4 Des 2026 08:03): while the promo
   is live (new user, 10 pcs, 1 Hari, promo price Rp190) the nudge
   line stays hidden on the order screen, so the nudge numbers never
   collide with the promo price. Qty 20 and up: the nudge stays as
   approved. Returning user with qty 10 is normalized to 20 first,
   then the nudge shows for 20.
   (Sendy 4 Des 2026 08:18: the "Lihat 7 Hari" button on the 1 Hari
   order screen was REMOVED — it duplicated the 7 Hari button in the
   duration row, and 7 Hari is now the default duration. The nudge
   LINE stays; the after-delivery message keeps its own button.)
"""
import calendar as _cal
import os
import sys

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


NEW = 111111
BUYER = 444444

CATALOG = [
    {"id": "regular_1d", "name": "Regular 1 Hari", "stock": 100, "raw_stock": 100,
     "available": True, "price_per_account": 150},
    {"id": "regular_3d", "name": "Regular 3 Hari", "stock": 100, "raw_stock": 100,
     "available": True, "price_per_account": 350},
    {"id": "regular_7d", "name": "Regular 7 Hari", "stock": 100, "raw_stock": 100,
     "available": True, "price_per_account": 550},
    {"id": "hotmail", "name": "Hotmail", "stock": 100, "raw_stock": 100,
     "available": True, "price_per_account": 800},
    {"id": "gxp_gpy", "name": "GSuite X Payment GPY", "stock": None,
     "raw_stock": None, "available": True, "price_per_account": 1000},
]

# ---------- stubs ----------
sent = []          # (chat_id, text, reply_markup) via send_message
edits = []         # (chat_id, text, reply_markup) via edit_nav
docs = []          # (chat_id, path, caption) via send_document
saved_orders = []  # order dicts via save_one_order
state_store = {}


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


def install_stubs():
    state_store.clear()
    sent.clear()
    edits.clear()
    docs.clear()
    saved_orders.clear()
    b.load_orders = lambda: []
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
    b.send_document = lambda cid, path, caption=None, reply_markup=None, parse_mode=None: (
        docs.append((cid, path, caption)) or {"ok": True})
    b.save_one_order = lambda order: saved_orders.append(dict(order))
    b.tg_call = lambda method, body=None: {"ok": True}
    b.track_user = lambda *a, **k: None
    b.mm_get_account = lambda: {"ok": False,
                                "json": {"error": {"code": 401, "message": "x"}}}


def buttons_of_last_edit():
    kb = edits[-1][2] or {}
    out = []
    for row in kb.get("inline_keyboard") or []:
        for btn in row:
            out.append((btn.get("text"), btn.get("callback_data")))
    return out


def buttons_of_sent(idx):
    kb = sent[idx][2] or {}
    out = []
    for row in kb.get("inline_keyboard") or []:
        for btn in row:
            out.append((btn.get("text"), btn.get("callback_data")))
    return out


def upsell_sends():
    return [s for s in sent if s[1] == b.UPSELL_7D_AFTER_DELIVERY_TEXT]


# ---------- 1. nudge formula ----------
check("U1 nudge qty 20 is the exact approved text",
      b.upsell_7d_nudge_text(20) ==
      "💡 7 Hari × 20 akun cuma Rp16.000. Beli 1 Hari 7 kali habis "
      "Rp28.000. Hemat Rp12.000.",
      repr(b.upsell_7d_nudge_text(20)))
check("U2 nudge qty 10 scales (8000 / 14000 / 6000)",
      b.upsell_7d_nudge_text(10) ==
      "💡 7 Hari × 10 akun cuma Rp8.000. Beli 1 Hari 7 kali habis "
      "Rp14.000. Hemat Rp6.000.",
      repr(b.upsell_7d_nudge_text(10)))
check("U3 nudge qty 50 scales (40000 / 70000 / 30000)",
      b.upsell_7d_nudge_text(50) ==
      "💡 7 Hari × 50 akun cuma Rp40.000. Beli 1 Hari 7 kali habis "
      "Rp70.000. Hemat Rp30.000.",
      repr(b.upsell_7d_nudge_text(50)))
check("U4 after-delivery text is the exact approved text",
      b.UPSELL_7D_AFTER_DELIVERY_TEXT ==
      "Akun kamu sudah terkirim, semoga lancar pakainya 😊\n\n"
      "Buat order berikutnya, coba 7 Hari: Rp800 buat seminggu, "
      "jatuhnya Rp114 per hari. Beli 1 Hari 7 kali habis Rp1.400, "
      "jadi hemat Rp600.")
check("U5 GXP empty line is the exact approved text, no price",
      b.STOCK_EMPTY_GXP_LINE ==
      "Kalau tidak mau menunggu restock, GSuite X Payment (Pre-Order) "
      "masih bisa dipesan, akun dikirim begitu siap."
      and "Rp" not in b.STOCK_EMPTY_GXP_LINE)
check("U6 no banned words in any upsell text",
      all(w not in b.upsell_7d_nudge_text(20)
          + b.UPSELL_7D_AFTER_DELIVERY_TEXT + b.STOCK_EMPTY_GXP_LINE
          for w in ("lebih", "dibanding", "ditahan", "MM Project",
                    "supplier", "garansi")))

# ---------- 2. order screen 1 Hari: nudge + button ----------
install_stubs()
b.show_gsuite_order(NEW, qty=20, dur="1")
check("U7 dur 1 screen shows nudge with buyer qty",
      b.upsell_7d_nudge_text(20) in edits[-1][1],
      repr(edits[-1][1]))
check("U8 dur 1 screen has NO Lihat 7 Hari button (removed 4 Des 2026:"
      " it duplicated the 7 Hari duration button)",
      ("⚡ Lihat 7 Hari", "odur:7") not in buttons_of_last_edit()
      and ("7 Hari", "odur:7") in buttons_of_last_edit(),
      repr(buttons_of_last_edit()))
install_stubs()
b.show_gsuite_order(NEW, qty=50, dur="1")
check("U9 dur 1 qty 50: nudge numbers follow qty",
      "Rp40.000" in edits[-1][1] and "Rp70.000" in edits[-1][1]
      and "Rp30.000" in edits[-1][1])
for dur in ("3", "7"):
    install_stubs()
    b.show_gsuite_order(NEW, qty=20, dur=dur)
    check("U10 dur %s screen: no nudge, no Lihat 7 Hari button" % dur,
          "7 Hari ×" not in edits[-1][1]
          and ("⚡ Lihat 7 Hari", "odur:7") not in buttons_of_last_edit())

# ---------- 3. odur:7 carries qty; oview7 opens 7 Hari with qty ----------
install_stubs()
b.show_gsuite_order(NEW, qty=50, dur="1")
b.handle_callback({"id": "q1", "data": "odur:7",
                   "message": {"chat": {"id": NEW}, "message_id": 7},
                   "from": {"username": "tester", "first_name": "T"}})
check("U11 odur:7 keeps qty 50 and switches to 7 Hari",
      "Jumlah: 50 pcs" in edits[-1][1] and "Durasi: 7 hari" in edits[-1][1]
      and "7 Hari ×" not in edits[-1][1],
      repr(edits[-1][1]))
install_stubs()
b.handle_callback({"id": "q2", "data": "oview7:20",
                   "message": {"chat": {"id": NEW}, "message_id": 8},
                   "from": {"username": "tester", "first_name": "T"}})
check("U12 oview7:20 opens 7 Hari screen with qty 20",
      "Jumlah: 20 pcs" in edits[-1][1] and "Durasi: 7 hari" in edits[-1][1],
      repr(edits[-1][1]))
install_stubs()
b.handle_callback({"id": "q3", "data": "oview7:xx",
                   "message": {"chat": {"id": NEW}, "message_id": 9},
                   "from": {"username": "tester", "first_name": "T"}})
check("U13 oview7 bad qty falls back to default qty",
      "Jumlah: %s pcs" % b.DEFAULT_GSUITE_QTY in edits[-1][1],
      repr(edits[-1][1]))

# ---------- 4. post-delivery upsell: once, only regular_1d ----------
def make_order(product, qty=20):
    return {"order_id": "GSB-T-%s" % product, "product": product,
            "product_name": product, "buyer_chat_id": BUYER,
            "quantity": qty, "accounts": ["a@example.com", "b@example.com"],
            "accounts_created": 2, "bonus_accounts": 0, "trx_id": "RS-TEST",
            "domain_final": "example.com", "password": "pw123",
            "nama": "Test", "tipe": "urut", "created_at": 1796000000,
            "expires_at": None, "status": "done"}


install_stubs()
o1 = make_order("regular_1d", 20)
check("U14 deliver 1d returns True", b.deliver_accounts(o1) is True)
check("U15 deliver 1d sends upsell exactly once",
      len(upsell_sends()) == 1, "got %d" % len(upsell_sends()))
check("U16 upsell button carries order qty (oview7:20)",
      ("⚡ Lihat 7 Hari", "oview7:20") in buttons_of_sent(sent.index(upsell_sends()[0])),
      repr([buttons_of_sent(i) for i in range(len(sent))]))
check("U17 upsell flag set on order",
      o1.get("upsell_7d_sent") is True)
b.deliver_accounts(o1)  # resend simulation (delivery resend / manual)
check("U18 resend does NOT duplicate upsell",
      len(upsell_sends()) == 1, "got %d" % len(upsell_sends()))
for prod in ("regular_3d", "regular_7d", "hotmail", "gxp_gpy"):
    install_stubs()
    o = make_order(prod, 20)
    b.deliver_accounts(o)
    check("U19 deliver %s: no upsell" % prod, len(upsell_sends()) == 0,
          "got %d" % len(upsell_sends()))

# ---------- 5. stock-empty broadcast: GXP line + button ----------
NOW = _cal.timegm((2026, 12, 4, 5, 0, 0, 0, 0, 0))  # 2026-12-04 12:00 WIB
check("U20 empty Regular: GXP line appended after template",
      b.format_stock_empty_broadcast(["GSuite Regular"], now=NOW).endswith(
          "\n\n" + b.STOCK_EMPTY_GXP_LINE),
      repr(b.format_stock_empty_broadcast(["GSuite Regular"], now=NOW)))
_txt_reg = b.format_stock_empty_broadcast(["GSuite Regular"], now=NOW)
check("U21 empty Regular: appended GXP part has no price",
      _txt_reg.endswith("\n\n" + b.STOCK_EMPTY_GXP_LINE)
      and "Rp" not in _txt_reg[_txt_reg.index(b.STOCK_EMPTY_GXP_LINE):])
check("U22 empty Hotmail only: no GXP line",
      b.STOCK_EMPTY_GXP_LINE not in b.format_stock_empty_broadcast(
          ["Hotmail/Outlook"], now=NOW))
check("U23 empty Regular 3 Hari: GXP line present",
      b.STOCK_EMPTY_GXP_LINE in b.format_stock_empty_broadcast(
          ["GSuite Regular 3 Hari"], now=NOW))
check("U24 empty Regular + Hotmail: GXP line exactly once",
      b.format_stock_empty_broadcast(
          ["GSuite Regular", "Hotmail/Outlook"], now=NOW).count(
              b.STOCK_EMPTY_GXP_LINE) == 1)
check("U25 empty list -> empty text",
      b.format_stock_empty_broadcast([], now=NOW) == "")
check("U26 _stock_empty_has_regular: Regular yes, Hotmail no, empty no",
      b._stock_empty_has_regular(["GSuite Regular 7 Hari"])
      and not b._stock_empty_has_regular(["Hotmail/Outlook"])
      and not b._stock_empty_has_regular([]))

# broadcast_stock_empty attaches the keyboard only for Regular
_bcast = []


def _fake_broadcast(text, reply_markup=None):
    _bcast.append((text, reply_markup))
    return (1, 0)


_orig_broadcast = b.broadcast_message
b.broadcast_message = _fake_broadcast
b.broadcast_stock_empty(["GSuite Regular"])
check("U27 broadcast Regular: GXP button attached (order_gxp)",
      len(_bcast) == 1
      and _bcast[0][1] is not None
      and any(btn.get("text") == "◈ Lihat GSuite X Payment"
              and btn.get("callback_data") == "order_gxp"
              for row in _bcast[0][1].get("inline_keyboard") or []
              for btn in row),
      repr(_bcast))
_bcast.clear()
b.broadcast_stock_empty(["Hotmail/Outlook"])
check("U28 broadcast Hotmail only: no keyboard",
      len(_bcast) == 1 and _bcast[0][1] is None, repr(_bcast))
_bcast.clear()
check("U29 broadcast empty list sends nothing",
      b.broadcast_stock_empty([]) == (0, 0) and _bcast == [])
b.broadcast_message = _orig_broadcast

# ---------- 6. promo 10 pcs vs upsell 7 Hari: no collision ----------
OLD = 222222


def orders_with_done(chat_id):
    return [{"buyer_chat_id": chat_id, "status": "done"}]


install_stubs()
b.show_gsuite_order(NEW, qty=10, dur="1")
check("U30 new user qty 10 dur 1: promo line, no nudge, no button",
      b.PROMO10_LINE in edits[-1][1]
      and "💡 7 Hari" not in edits[-1][1]
      and ("⚡ Lihat 7 Hari", "odur:7") not in buttons_of_last_edit(),
      repr(edits[-1][1]))
check("U30b new user qty 10 dur 1: promo price Rp190 shown",
      "Harga Satuan: Rp190" in edits[-1][1]
      and "Total Produk: Rp1.900" in edits[-1][1],
      repr(edits[-1][1]))
install_stubs()
b.load_orders = lambda: orders_with_done(OLD)
b.show_gsuite_order(OLD, qty=10, dur="1")
check("U31 returning user qty 10 dur 1: normalized to 20, nudge for 20,"
      " no Lihat 7 Hari button",
      "Jumlah: 20 pcs" in edits[-1][1]
      and b.upsell_7d_nudge_text(20) in edits[-1][1]
      and ("⚡ Lihat 7 Hari", "odur:7") not in buttons_of_last_edit(),
      repr(edits[-1][1]))
install_stubs()
b.show_gsuite_order(NEW, qty=20, dur="1")
check("U32 new user qty 20 dur 1: nudge present, no Lihat 7 Hari button",
      b.upsell_7d_nudge_text(20) in edits[-1][1]
      and ("⚡ Lihat 7 Hari", "odur:7") not in buttons_of_last_edit(),
      repr(edits[-1][1]))

print("%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    sys.exit(1)
