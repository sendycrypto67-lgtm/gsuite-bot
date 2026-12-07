"""Tests for /info channel section (Sendy 7 Des 2026, 14:35 WIB):
layar /info memuat info channel @bahangarapan_channel (info promo,
stok ready, giveaway, testimoni) + tombol URL Channel. /start TIDAK
disentuh sama sekali (sudah penuh). TIDAK ada penyebutan grup diskusi
di mana pun (grup dibatalkan total atas permintaan Sendy 14:41 WIB).

Mock-based, no RDP, no network, no Telegram, no bot live. Semua file
data yang dibaca kode dipin ke fixture /tmp dan dipulihkan di akhir
(pelajaran insiden price_tier.json 6 Des 2026: pin SEMUA file, bukan
cuma satu). Run: python3 test_info_channel.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

TMP = "/tmp/test_info_channel"
_PIN_TIER = TMP + "_tier.json"
_PIN_REF = TMP + "_referrals.json"
_PIN_PREFS = TMP + "_prefs.json"
_PIN_USERS = TMP + "_users.json"
_PIN_ORDERS = TMP + "_orders.json"
_PIN_BALANCES = TMP + "_balances.json"
_PIN_POINTS = TMP + "_points.json"
_PIN_SUBS = TMP + "_subscriptions.json"
_PIN_VOUCHERS = TMP + "_vouchers.json"
_PIN_CEILING = TMP + "_stock_ceiling.json"
_PIN_DOMAIN_CAP = TMP + "_domain_caps.json"
_PIN_WATCHLIST = TMP + "_watchlist.json"
_PIN_LOG = TMP + "_bot.log"
_PIN_STATES = TMP + "_states.json"
_PIN_STOCK = TMP + "_stock_snapshot.json"
_PIN_VOTES = TMP + "_votes.json"
_PIN_PAUSED = TMP + "_paused.json"
_PIN_KARUHUN = TMP + "_karuhun.json"

_ORIG = {
    "PRICE_TIER_FILE": b.PRICE_TIER_FILE,
    "REFERRALS_FILE": b.REFERRALS_FILE,
    "PREFS_FILE": b.PREFS_FILE,
    "USERS_FILE": b.USERS_FILE,
    "ORDERS_FILE": b.ORDERS_FILE,
    "USER_BALANCES_FILE": b.USER_BALANCES_FILE,
    "POINTS_FILE": b.POINTS_FILE,
    "SUBSCRIPTIONS_FILE": b.SUBSCRIPTIONS_FILE,
    "VOUCHERS_FILE": b.VOUCHERS_FILE,
    "STOCK_CEILING_FILE": b.STOCK_CEILING_FILE,
    "DOMAIN_CAP_FILE": b.DOMAIN_CAP_FILE,
    "STOCK_WATCHLIST_FILE": b.STOCK_WATCHLIST_FILE,
    "LOG_FILE": b.LOG_FILE,
    "STATES_FILE": b.STATES_FILE,
    "STOCK_FILE": b.STOCK_FILE,
    "VOTES_FILE": b.VOTES_FILE,
    "PAUSED_FILE": b.PAUSED_FILE,
    "KARUHUN_PROVIDER_FILE": b.KARUHUN_PROVIDER_FILE,
}
for _pf in (_PIN_TIER, _PIN_REF, _PIN_PREFS, _PIN_USERS, _PIN_ORDERS,
            _PIN_BALANCES, _PIN_POINTS, _PIN_SUBS, _PIN_VOUCHERS,
            _PIN_CEILING, _PIN_DOMAIN_CAP, _PIN_WATCHLIST, _PIN_LOG,
            _PIN_STATES, _PIN_STOCK, _PIN_VOTES, _PIN_PAUSED, _PIN_KARUHUN):
    try:
        os.remove(_pf)
    except Exception:
        pass
b.PRICE_TIER_FILE = _PIN_TIER
b.REFERRALS_FILE = _PIN_REF
b.PREFS_FILE = _PIN_PREFS
b.USERS_FILE = _PIN_USERS
b.ORDERS_FILE = _PIN_ORDERS
b.USER_BALANCES_FILE = _PIN_BALANCES
b.POINTS_FILE = _PIN_POINTS
b.SUBSCRIPTIONS_FILE = _PIN_SUBS
b.VOUCHERS_FILE = _PIN_VOUCHERS
b.STOCK_CEILING_FILE = _PIN_CEILING
b.DOMAIN_CAP_FILE = _PIN_DOMAIN_CAP
b.STOCK_WATCHLIST_FILE = _PIN_WATCHLIST
b.LOG_FILE = _PIN_LOG
b.STATES_FILE = _PIN_STATES
b.STOCK_FILE = _PIN_STOCK
b.VOTES_FILE = _PIN_VOTES
b.PAUSED_FILE = _PIN_PAUSED
b.KARUHUN_PROVIDER_FILE = _PIN_KARUHUN

PASS = []
FAIL = []


def check(name, cond, extra=""):
    if cond:
        PASS.append(name)
        print("PASS %s" % name)
    else:
        FAIL.append(name)
        print("FAIL %s %s" % (name, extra))


def _fake_products():
    def p(pid, stock=100, available=True):
        return {"id": pid, "stock": stock, "available": available}
    return [p("regular_1d", 3000), p("regular_3d", 1000),
            p("regular_7d", 600), p("youtube_b_35d", 0, False),
            p("hotmail", 275), p("gxp_gpy", 0, True)]


b.bot_stats = lambda: (0, 0, 0, 0)
b.buyer_stats = lambda cid: (0, 0)
b.get_user_balance = lambda cid: 0
b.is_paused = lambda pid: pid == "youtube_b_35d"
b.get_products = lambda force=False: _fake_products()

_captured = {}


def _fake_edit_nav(chat_id, message, text, reply_markup=None,
                   parse_mode=None, fallback_send=True):
    _captured["text"] = text
    _captured["reply_markup"] = reply_markup
    return {"ok": True}


b.edit_nav = _fake_edit_nav

# --- /info ---
b.show_info(12345, "testuser")
_info = _captured.get("text") or ""
_kb = _captured.get("reply_markup") or {}
_rows = _kb.get("inline_keyboard") or []
_flat = [btn for row in _rows for btn in row]

check("C1 /info memuat section Channel",
      "✦ Channel" in _info, _info[-400:])
check("C2 /info menyebut @bahangarapan_channel",
      "@bahangarapan_channel" in _info)
check("C3 /info menyebut isi channel (promo, stok ready, giveaway, testimoni)",
      "info promo, stok ready, giveaway, dan testimoni" in _info)
check("C4 /info TIDAK menyebut grup sama sekali",
      "grup" not in _info.lower() and "diskusi" not in _info.lower(),
      _info[-400:])
check("C5 tombol URL Channel ada, ke t.me/bahangarapan_channel",
      any(btn.get("url") == "https://t.me/bahangarapan_channel"
          and btn.get("text") == "📢 Channel" for btn in _flat),
      json.dumps(_kb))
check("C6 tombol Profil dan Kembali tetap ada",
      any(btn.get("callback_data") == "profil" for btn in _flat)
      and any(btn.get("callback_data") == "menu" for btn in _flat),
      json.dumps(_kb))
check("C7 /info tetap utuh (layanan, Username, Statistik)",
      "Tentang Layanan GSuite" in _info and "Username: @testuser" in _info
      and "Statistik" in _info, _info[-400:])
check("C8 section Channel ada di akhir teks (setelah Statistik)",
      _info.find("✦ Channel") > _info.find("Statistik"))

# --- /start TIDAK disentuh ---
_captured.clear()
_fake_msg = {"message_id": 1, "chat": {"id": 12345, "type": "private"}}
b.show_menu(12345, "testuser", message=_fake_msg)
_menu_text = _captured.get("text") or ""
check("C9 beranda /start TIDAK menyebut channel",
      "bahangarapan_channel" not in _menu_text
      and "Channel" not in _menu_text, _menu_text[:300])
_menu_kb = _captured.get("reply_markup") or {}
_menu_flat = [btn for row in _menu_kb.get("inline_keyboard") or []
              for btn in row]
check("C10 tombol beranda TIDAK ada tombol Channel",
      not any("Channel" in (btn.get("text") or "")
              for btn in _menu_flat), json.dumps(_menu_kb))

# --- deskripsi bot (skrip sekali pakai) ---
_desc_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "set_bot_description_once.py"),
                 encoding="utf-8").read()
_desc_line = [ln for ln in _desc_src.splitlines()
              if "bahangarapan_channel" in ln]
check("C11 skrip deskripsi menyebut channel",
      len(_desc_line) >= 1, _desc_src[:500])
check("C12 skrip deskripsi TIDAK menyebut grup/diskusi",
      "grup" not in _desc_src.lower()
      and "diskusi" not in _desc_src.lower(), _desc_src[:800])

# Pulihkan pin file data.
for _k, _v in _ORIG.items():
    setattr(b, _k, _v)

print("---")
print("PASS %d FAIL %d" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
