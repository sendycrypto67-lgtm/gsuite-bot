"""Tests for the order-screen rework (Sendy, 4 Des 2026 08:18 WIB,
"Betull, setuju" + image preview approved).
Mock-based, no RDP, no network, no Telegram. Run: python3 test_default_7d.py

Spec (approved preview):
1. Fresh order screen defaults to 1 Hari (Sendy, 7 Des 2026 12:43 WIB,
   diubah dari 7 Hari; pembeli baru langsung diarahkan ke 1 Hari).
   Default qty stays 50, tipe stays Urut. Fresh screen: 1 Hari x 50
   pcs, Harga Satuan Rp240, Total Produk Rp12.000. Regular workspace
   only; YouTube B stays dur 35. Deep links web_1d/web_3d/web_7d keep
   their explicit duration; reorder keeps the old order's duration.
   (Nama file dipertahankan test_default_7d.py walau defaultnya kini
   1 Hari, supaya riwayat push tetap nyambung.)
2. When qty 10 is selected, the duration row shows ONLY 1 Hari
   (3/7 Hari buttons hidden). At qty 20+, all three buttons return.
3. Tapping 10pcs while on 7 Hari (or 3 Hari) moves the duration to
   1 Hari with qty still 10 (promo for new users) — NOT rejected.
   The 10pcs button stays visible on 3/7 Hari for new users, labelled
   "🔥 10 PROMO". Returning users never see the 10 button.
4. Promo line text (Sendy 08:18 WIB): "🔥 10 pcs/1 hari PROMO khusus
   pengguna baru, hanya bisa dibeli 1 kali!" — and it is shown ONLY
   when the promo really applies (Regular 1 Hari + qty 10 + new
   user, same gate as the promo price). New user on 1 Hari x 20
   does NOT see it.
5. The "⚡ Lihat 7 Hari" button on the 1 Hari order screen is
   REMOVED (it duplicated the 7 Hari duration button). The hemat
   nudge LINE stays. The after-delivery message keeps its button.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

# Audit mendalam kedua 7 Des 2026: pin file data ke /tmp supaya
# tes tidak pernah membaca/menulis data live (PRICE_TIER_FILE
# dibaca fungsi asli, REFERRALS_FILE ditulis kupon_aktif saat
# menemukan kupon kedaluwarsa).
_PIN_TIER = "/tmp/test_default_7d_tier.json"
_PIN_REF = "/tmp/test_default_7d_referrals.json"
for _pf in (_PIN_TIER, _PIN_REF):
    try:
        os.remove(_pf)
    except Exception:
        pass
b.PRICE_TIER_FILE = _PIN_TIER
b.REFERRALS_FILE = _PIN_REF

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
    {"id": "youtube_b_35d", "name": "YouTube B 35 Hari", "stock": 100,
     "raw_stock": 100, "available": True, "price_per_account": 100},
]

# ---------- stubs ----------
sent = []          # (chat_id, text, reply_markup) via send_message
edits = []         # (chat_id, text, reply_markup) via edit_nav
menus = []         # chat_id via send_menu_photo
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


def install_stubs(orders=None):
    state_store.clear()
    sent.clear()
    edits.clear()
    menus.clear()
    b.load_orders = lambda: list(orders or [])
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
    b.send_menu_photo = lambda cid, username, products=None: (
        menus.append(cid) or {"ok": True})
    b.tg_call = lambda method, body=None: {"ok": True}
    b.track_user = lambda *a, **k: None
    b.bot_stats = lambda: (0, 0, 0, 0)
    b.buyer_stats = lambda cid: (0, 0)
    b.get_user_balance = lambda cid: 0
    b.mm_get_account = lambda: {"ok": False,
                                "json": {"error": {"code": 401, "message": "x"}}}


def buttons_of_last_edit():
    kb = edits[-1][2] or {}
    out = []
    for row in kb.get("inline_keyboard") or []:
        for btn in row:
            out.append((btn.get("text"), btn.get("callback_data")))
    return out


def start_msg(text, chat_id=NEW):
    return {"message_id": 1, "chat": {"id": chat_id},
            "from": {"id": chat_id, "username": "tester",
                     "first_name": "T"},
            "text": text}


def orders_with_done(chat_id):
    return [{"buyer_chat_id": chat_id, "status": "done"}]


# ---------- 1. fresh order screen defaults to 1 Hari x 50 ----------
install_stubs()
b.show_gsuite_order(NEW)
check("D1 fresh screen: 1 Hari x 50, Rp240 / Rp12.000",
      "Durasi: 1 hari" in edits[-1][1]
      and "Jumlah: 50 pcs" in edits[-1][1]
      and "Harga Satuan: Rp240" in edits[-1][1]
      and "Total Produk: Rp12.000" in edits[-1][1],
      repr(edits[-1][1]))
check("D1b fresh screen: 1 Hari button selected",
      ("✓ 1 Hari", "odur:1") in buttons_of_last_edit(),
      repr(buttons_of_last_edit()))
install_stubs(orders_with_done(OLD))
b.show_gsuite_order(OLD)
check("D1c fresh screen for returning user is also 1 Hari x 50",
      "Durasi: 1 hari" in edits[-1][1]
      and "Jumlah: 50 pcs" in edits[-1][1],
      repr(edits[-1][1]))

# ---------- 2. qty 10: only 1 Hari button, new promo line ----------
install_stubs()
b.show_gsuite_order(NEW, qty=10, dur="1")
check("D2 qty 10: promo line is the NEW exact text",
      b.PROMO10_LINE in edits[-1][1]
      and b.PROMO10_LINE == "🔥 10 pcs/1 hari PROMO khusus pengguna baru, hanya bisa dibeli 1 kali!",
      repr(edits[-1][1]))
check("D2b qty 10: promo price Rp230 / Rp2.300",
      "Harga Satuan: Rp230" in edits[-1][1]
      and "Total Produk: Rp2.300" in edits[-1][1],
      repr(edits[-1][1]))
check("D2c qty 10: duration row shows ONLY 1 Hari",
      ("✓ 1 Hari", "odur:1") in buttons_of_last_edit()
      and ("3 Hari", "odur:3") not in buttons_of_last_edit()
      and ("7 Hari", "odur:7") not in buttons_of_last_edit(),
      repr(buttons_of_last_edit()))

# ---------- 3. qty 20 dur 1: full duration row, no promo line ----------
install_stubs()
b.show_gsuite_order(NEW, qty=20, dur="1")
check("D3 qty 20 dur 1: all three duration buttons back",
      ("✓ 1 Hari", "odur:1") in buttons_of_last_edit()
      and ("3 Hari", "odur:3") in buttons_of_last_edit()
      and ("7 Hari", "odur:7") in buttons_of_last_edit(),
      repr(buttons_of_last_edit()))
check("D3b qty 20 dur 1: promo line NOT shown",
      b.PROMO10_LINE not in edits[-1][1],
      repr(edits[-1][1]))
check("D3c qty 20 dur 1: baris hemat 💡 SUDAH HILANG (dihapus 5 Des 2026)",
      "💡 7 Hari" not in edits[-1][1],
      repr(edits[-1][1]))

# ---------- 4. tap oq:10 from dur 7 / dur 3 -> moves to dur 1 ----------
for _dur, _prod in (("7", "regular_7d"), ("3", "regular_3d")):
    install_stubs()
    state_store[str(NEW)] = {"draft": {"product": _prod, "quantity": 20,
                                       "dur": _dur, "tipe": "urut"}}
    b.handle_callback({"id": "q1", "data": "oq:10",
                       "message": {"message_id": 5, "chat": {"id": NEW}},
                       "from": {"username": "newuser"}})
    check("D4 oq:10 from dur %s moves to 1 Hari qty 10 (no rejection)" % _dur,
          sent == []
          and "Durasi: 1 hari" in edits[-1][1]
          and "Jumlah: 10 pcs" in edits[-1][1]
          and b.PROMO10_LINE in edits[-1][1],
          "sent=%s edits=%s" % ([t for _, t, _ in sent],
                                 edits[-1][1] if edits else ""))
    check("D4b oq:10 from dur %s: draft updated to dur 1 qty 10" % _dur,
          (state_store.get(str(NEW)) or {}).get("draft", {}).get("dur") == "1"
          and (state_store.get(str(NEW)) or {}).get("draft", {}).get("quantity") == 10,
          str(state_store.get(str(NEW))))

# ---------- 5. returning user never sees the 10 button ----------
install_stubs(orders_with_done(OLD))
for _dur in ("1", "3", "7"):
    edits.clear()
    b.show_gsuite_order(OLD, qty=20, dur=_dur)
    check("D5 returning user dur %s: no oq:10 button" % _dur,
          not any(cb == "oq:10" for _, cb in buttons_of_last_edit()),
          repr(buttons_of_last_edit()))

# ---------- 6. Lihat 7 Hari button gone, baris 💡 juga dihapus ----------
install_stubs()
b.show_gsuite_order(NEW, qty=20, dur="1")
check("D6 dur 1 screen: no Lihat 7 Hari button, baris 💡 juga hilang",
      ("⚡ Lihat 7 Hari", "odur:7") not in buttons_of_last_edit()
      and "💡 7 Hari" not in edits[-1][1],
      repr(buttons_of_last_edit()))
check("D6b after-delivery upsell still has its own button",
      b.UPSELL_7D_BUTTON == "⚡ Lihat 7 Hari")

# ---------- 7. YouTube B workspace stays dur 35 ----------
install_stubs()
b.get_prefs = lambda chat_id: {"workspace": "youtube_b_35d"}
b.show_gsuite_order(NEW)
check("D7 YouTube B workspace: default dur stays 35",
      "Durasi: 35 hari" in edits[-1][1],
      repr(edits[-1][1]))

# ---------- 8. deep link web_1d still opens 1 Hari ----------
install_stubs()
b.handle_message(start_msg("/start web_1d"))
check("D8 deep link web_1d still opens 1 Hari",
      "Durasi: 1 hari" in edits[-1][1]
      and "Harga Satuan: Rp240" in edits[-1][1],
      repr(edits[-1][1]) if edits else "no edits")
install_stubs()
b.handle_message(start_msg("/start web_7d"))
check("D8b deep link web_7d still opens 7 Hari",
      "Durasi: 7 hari" in edits[-1][1],
      repr(edits[-1][1]) if edits else "no edits")

print("%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
