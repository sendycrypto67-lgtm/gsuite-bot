"""Tests for /start deep links from the Sendy Store website (3 Des 2026):
t.me/Bahangarapan_bot?start=web_1d / web_3d / web_7d / web_hotmail /
web_gxp (GXP, Sendy 5 Des 2026) opens the order screen for that product
directly, skipping the welcome menu. Unknown payload or plain /start
shows the normal welcome menu.
Mock-based, no RDP, no network, no Telegram. Run: python3 test_web_start.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

# Audit mendalam kedua 7 Des 2026: pin file data ke /tmp supaya
# tes tidak pernah membaca/menulis data live (PRICE_TIER_FILE
# dibaca fungsi asli, REFERRALS_FILE ditulis kupon_aktif saat
# menemukan kupon kedaluwarsa).
_PIN_TIER = "/tmp/test_web_start_tier.json"
_PIN_REF = "/tmp/test_web_start_referrals.json"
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


CHAT = 999001

CATALOG = [
    {"id": "regular_1d", "name": "Regular 1 Hari", "stock": 3000,
     "raw_stock": 3000, "available": True, "price_per_account": 150},
    {"id": "regular_3d", "name": "Regular 3 Hari", "stock": 1000,
     "raw_stock": 1000, "available": True, "price_per_account": 350},
    {"id": "regular_7d", "name": "Regular 7 Hari", "stock": 600,
     "raw_stock": 600, "available": True, "price_per_account": 550},
    {"id": "hotmail", "name": "Hotmail", "stock": 275,
     "raw_stock": 275, "available": True, "price_per_account": 800},
]

sent = []    # (chat_id, text) via send_message
edits = []   # (chat_id, text, reply_markup) via edit_nav
menus = []   # chat_id via send_menu_photo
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
    menus.clear()
    b.load_orders = lambda: []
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
    b.send_menu_photo = lambda cid, username, products=None: (
        menus.append(cid) or {"ok": True})
    b.tg_call = lambda method, body=None: {"ok": True}
    b.track_user = lambda *a, **k: None
    b.bot_stats = lambda: (0, 0, 0, 0)
    b.buyer_stats = lambda cid: (0, 0)
    b.get_user_balance = lambda cid: 0


def start_msg(text):
    return {"message_id": 1, "chat": {"id": CHAT},
            "from": {"id": CHAT, "username": "webbuyer",
                     "first_name": "Web"},
            "text": text}


def last_edit_text():
    return edits[-1][1] if edits else ""


def last_edit_kb():
    return json.dumps(edits[-1][2], ensure_ascii=False) if edits else ""


def draft():
    return (state_store.get(str(CHAT)) or {}).get("draft") or {}


# ---------- web_1d ----------
install_stubs()
b.handle_message(start_msg("/start web_1d"))
check("W1 web_1d masuk layar ringkasan order",
      "Ringkasan Pesanan" in last_edit_text(), last_edit_text()[:200])
check("W2 web_1d durasi 1 hari, harga Rp240",
      "Durasi: 1 hari" in last_edit_text()
      and "Harga Satuan: Rp240" in last_edit_text(), last_edit_text()[:400])
check("W3 web_1d draft produk regular_1d",
      draft().get("product") == "regular_1d", str(draft()))
check("W4 web_1d tombol 1 Hari terpilih",
      "✓ 1 Hari" in last_edit_kb())
check("W5 web_1d tidak tampil menu sambutan",
      not menus)

# ---------- web_3d ----------
install_stubs()
b.handle_message(start_msg("/start web_3d"))
check("W6 web_3d durasi 3 hari, harga Rp560",
      "Durasi: 3 hari" in last_edit_text()
      and "Harga Satuan: Rp560" in last_edit_text(), last_edit_text()[:400])
check("W7 web_3d draft produk regular_3d",
      draft().get("product") == "regular_3d", str(draft()))
check("W8 web_3d tombol 3 Hari terpilih",
      "✓ 3 Hari" in last_edit_kb())

# ---------- web_7d ----------
install_stubs()
b.handle_message(start_msg("/start web_7d"))
check("W9 web_7d durasi 7 hari, harga Rp870",
      "Durasi: 7 hari" in last_edit_text()
      and "Harga Satuan: Rp870" in last_edit_text(), last_edit_text()[:400])
check("W10 web_7d draft produk regular_7d",
      draft().get("product") == "regular_7d", str(draft()))

# ---------- web_hotmail ----------
install_stubs()
b.handle_message(start_msg("/start web_hotmail"))
check("W11 web_hotmail masuk layar Hotmail",
      last_edit_text().startswith("◈ HOTMAIL/OUTLOOK"), last_edit_text()[:200])
# 9 Des 2026: Hotmail min 200 ikut reseller 12% -> layar web tampil
# harga efektif Rp1.120/akun (bukan list Rp1.270).
check("W12 web_hotmail harga Rp1.120 (reseller) dan minimal 200",
      "Rp1.120" in last_edit_text()
      and "Minimal order: 200 akun" in last_edit_text(), last_edit_text()[:300])

# ---------- web_gxp (Sendy 5 Des 2026, push GXP) ----------
install_stubs()
b.handle_message(start_msg("/start web_gxp"))
_today_price = b.rp(b.gxp_sell_price())
check("W18 web_gxp masuk layar intro GXP",
      last_edit_text().startswith("◈ GSUITE X PAYMENT GPY (PRE-ORDER)"),
      last_edit_text()[:200])
check("W19 web_gxp harga hari ini %s dan minimal 20" % _today_price,
      _today_price in last_edit_text()
      and "Minimal order: 20 akun" in last_edit_text(), last_edit_text()[:300])
check("W20 web_gxp tidak tampil menu sambutan",
      not menus)

# ---------- payload tidak dikenal -> menu biasa ----------
install_stubs()
b.handle_message(start_msg("/start web_xyz"))
check("W13 payload tidak dikenal tampil menu sambutan",
      len(menus) == 1 and not edits)
check("W14 payload tidak dikenal tidak buat draft order",
      draft() == {}, str(draft()))

# ---------- /start biasa -> menu biasa ----------
install_stubs()
b.handle_message(start_msg("/start"))
check("W15 /start biasa tampil menu sambutan",
      len(menus) == 1 and not edits)

# ---------- variasi penulisan payload ----------
install_stubs()
b.handle_message(start_msg("/start WEB_3D"))
check("W16 payload huruf besar tetap dikenali",
      "Durasi: 3 hari" in last_edit_text(), last_edit_text()[:200])
install_stubs()
b.handle_message(start_msg("/start@Bahangarapan_bot web_7d"))
check("W17 /start@sufiks bot tetap dikenali",
      "Durasi: 7 hari" in last_edit_text(), last_edit_text()[:200])

print("---")
print("PASS %d FAIL %d" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
