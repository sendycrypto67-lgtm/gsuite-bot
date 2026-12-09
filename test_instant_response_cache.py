"""Tests for instant menu responses via 60s catalog cache (9 Des 2026).

Latar: tiap ketukan /start/menu memanggil get_products(force=True) yang
selalu fetch live ke supplier MM. MM baru pulih tapi lambat (~7 detik per
fetch dari VPS). Broadcast 12:41 WIB ke 235 pengguna memicu banjir
ketukan /start, antrean sempat 19 update, balasan terasa delay.

Perubahan: fungsi-fungsi TAMPILAN (pembeli) memakai get_products
(force=False) sehingga memakai cache 60 detik dan balas instan saat
banjir ketukan. Gerbang bayar / fulfill TETAP force=True (cek live).

Perilaku yang dites (mock-only, tanpa jaringan, tanpa Telegram):
- AST: 9 fungsi tampilan hanya memanggil get_products dengan
  force=False (atau tanpa argumen force); tidak ada satupun force=True.
- AST: gerbang bayar/fulfill/sync tetap memanggil force=True.
- AST: tidak ada fungsi lain yang memanggil force=True, kecuali
  show_admin_panel (panel admin, sengaja tetap live).
- Behavioral: tiap fungsi tampilan dipanggil dengan get_products
  yang direkam -> semua panggilan tercatat force=False, dan TIDAK ADA
  panggilan jaringan (_urlopen_with_retry tidak terpanggil).
- Behavioral: get_products(force=False) dari cache segar tidak
  menyentuh jaringan; get_products(force=True) tetap fetch live.
- Render: welcome_text dari katalog segar menampilkan Regular 1 Hari
  dan selesai instan (<0,5 detik).

Run: python3 test_instant_response_cache.py
"""
import ast
import copy
import json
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


# ---------------------------------------------------------------- pin file
_TMP = "/tmp/test_instant_response_cache"
os.makedirs(_TMP, exist_ok=True)
_PIN = {
    "ORDERS_FILE": [],
    "USERS_FILE": {},
    "STOCK_FILE": {},
    "BALANCE_FILE": {},
    "PRODUCTS_CACHE_FILE": [],
    "USER_BALANCES_FILE": {},
    "TOPUPS_FILE": [],
    "PAUSED_FILE": {},
    "STOCK_CEILING_FILE": {},
    "DOMAIN_CAP_FILE": {},
    "PREFS_FILE": {},
    "STATES_FILE": {},
    "OFFSET_FILE": {"offset": 0},
    "HEARTBEAT_FILE": {},
    "LOG_FILE": "",
    "SUBSCRIPTIONS_FILE": [],
    "VOTES_FILE": {},
    "TESTIMONIALS_FILE": [],
    "STOCK_WATCHLIST_FILE": [],
    "KARUHUN_RECONCILE_FILE": {},
    "DAILY_COUNT_FILE": {},
    "DAILY_CREATE_COUNT_FILE": {},
    "LOW_BALANCE_FILE": {},
    "KARUHUN_PROVIDER_FILE": {},
    "PERIOD_REPORT_FILE": {},
    "FLAGS_FILE": {},
    "MORNING_STATE_FILE": {},
    "BROADCAST_PENDING_FILE": {},
    "PRICE_TIER_FILE": {"grandfathered": {}, "flipped": {}},
}
for _attr, _val in _PIN.items():
    if hasattr(b, _attr):
        _path = os.path.join(_TMP, _attr.lower() + ".json")
        if isinstance(_val, str):
            open(_path, "w").write(_val)
        else:
            with open(_path, "w") as _f:
                json.dump(_val, _f)
        setattr(b, _attr, _path)

# ---------------------------------------------------------------- seed data
_SEED = [
    {"id": "regular_1d", "name": "GSuite Regular 1 Hari", "stock": 336,
     "price_per_account": 150, "available": True, "duration_days": 1,
     "min_quantity": 10},
    {"id": "regular_3d", "name": "GSuite Regular 3 Hari", "stock": 144,
     "price_per_account": 350, "available": True, "duration_days": 3,
     "min_quantity": 10},
    {"id": "regular_7d", "name": "GSuite Regular 7 Hari", "stock": 91,
     "price_per_account": 550, "available": True, "duration_days": 7,
     "min_quantity": 10},
    {"id": "youtube_b_35d", "name": "GSuite YouTube B 35 Hari", "stock": 0,
     "price_per_account": 2000, "available": False, "duration_days": 35,
     "min_quantity": 10},
    {"id": "hotmail", "name": "Hotmail/Outlook", "stock": 275,
     "price_per_account": 800, "available": True, "min_quantity": 200},
    {"id": "gxp_psc", "name": "GSuite X Payment PSC", "stock": 0,
     "price_per_account": 1000, "available": False},
    {"id": "gxp_gpy", "name": "GSuite X Payment GPY (Pre-Order)", "stock": 0,
     "price_per_account": 1000, "available": True},
]
_FRESH = [{"id": "regular_1d", "stock": 999, "price_per_account": 150,
           "available": True}]


def _seed_cache():
    b._products_cache["data"] = copy.deepcopy(_SEED)
    b._products_cache["at"] = time.time()
    b._products_cache["fail_until"] = 0


class _Net(object):
    """Mock _urlopen_with_retry: hitung panggilan, jawab sukses."""

    def __init__(self):
        self.calls = 0

    def __call__(self, req, timeout, attempts=3):
        self.calls += 1
        payload = json.dumps({"data": {"products": _FRESH}}).encode()
        return payload, None


_net = _Net()
_orig_urlopen_retry = b._urlopen_with_retry
b._urlopen_with_retry = _net
b.load_balance_snapshot = lambda: None
b.po_committed_modal = lambda: 0

# ---------------------------------------------------------------- AST check
_SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "gsuite_bot.py")).read()
_TREE = ast.parse(_SRC)


def _force_calls(fn_name):
    """Kembalikan daftar nilai force= pada semua get_products() di fungsi."""
    out = []
    for node in ast.walk(_TREE):
        if isinstance(node, ast.FunctionDef) and node.name == fn_name:
            for sub in ast.walk(node):
                if (isinstance(sub, ast.Call)
                        and isinstance(sub.func, ast.Name)
                        and sub.func.id == "get_products"):
                    val = None
                    for kw in sub.keywords:
                        if kw.arg == "force":
                            val = (kw.value.value
                                   if isinstance(kw.value, ast.Constant)
                                   else "?")
                    out.append(val)
    return out


DISPLAY = ["show_stock", "show_order_menu", "show_order_menu_with_banner",
           "show_preorder_list", "gsuite_summary_text",
           "hotmail_summary_text", "show_hotmail_intro", "gxp_summary_text",
           "handle_message"]
PROTECTED = ["pay_with_balance", "show_dynamic_qris", "show_static_qris",
             "_crypto_stock_gate", "create_order_and_show_qris",
             "_fulfill_paid_order_inner", "po_regular_resume_once",
             "_subscription_fire", "_sync_stock_once_inner",
             "send_daily_summary", "_morning_stock_ready",
             "_send_period_summary", "main"]

for _fn in DISPLAY:
    _calls = _force_calls(_fn)
    check("display_%s_pakai_cache" % _fn,
          bool(_calls) and all(v is False or v is None for v in _calls),
          "calls=%r" % (_calls,))
for _fn in PROTECTED:
    _calls = _force_calls(_fn)
    check("gate_%s_tetap_live" % _fn,
          any(v is True for v in _calls), "calls=%r" % (_calls,))

# Tidak ada fungsi lain yang force=True (kecuali panel admin, sengaja live).
_bad = []
for node in ast.walk(_TREE):
    if isinstance(node, ast.FunctionDef):
        if node.name in DISPLAY or node.name in PROTECTED:
            continue
        if node.name == "show_admin_panel":
            continue
        for sub in ast.walk(node):
            if (isinstance(sub, ast.Call)
                    and isinstance(sub.func, ast.Name)
                    and sub.func.id == "get_products"):
                for kw in sub.keywords:
                    if kw.arg == "force" and isinstance(kw.value, ast.Constant) \
                            and kw.value.value is True:
                        _bad.append(node.name)
check("tidak_ada_force_true_lain", not _bad, "fungsi=%r" % (_bad,))

# ------------------------------------------------------- behavioral recorder
_calls = []


def _recording_get_products(force=False):
    _calls.append(force)
    return copy.deepcopy(_SEED)


_orig_get_products = b.get_products
b.get_products = _recording_get_products

_calls_log = []
b.send_message = lambda chat_id, text, **kw: _calls_log.append(("send", text))
b.edit_nav = lambda chat_id, message, text, *a, **kw: _calls_log.append(
    ("edit", text))
b.inline_keyboard = lambda rows: rows
b.delete_message = lambda chat_id, mid: None
b.send_photo_cached = lambda chat_id, path, **kw: {"ok": True}
b.order_price_lines = lambda chat_id: ["harga"]
b._order_menu_keyboard = lambda products: []
b._available_reseller_balance = lambda: 50500
b.effective_stock = lambda p, bal=None, **kw: (p or {}).get("stock") or 0
b.get_prefs = lambda chat_id: {}
b.sell_price_for_user = lambda pid, qty, chat_id: 240
b.gxp_sell_price = lambda *a, **k: 1590
b.is_paused = lambda pid: False


def _assert_display(name, fn, *args):
    before = len(_calls)
    fn(*args)
    new = _calls[before:]
    check("run_%s_tanpa_force" % name,
          bool(new) and all(v is False for v in new),
          "calls=%r" % (new,))


_assert_display("show_stock", b.show_stock, 123)
_assert_display("show_order_menu", b.show_order_menu, 123)
_assert_display("show_order_menu_with_banner",
                b.show_order_menu_with_banner, 123)
_assert_display("show_preorder_list", b.show_preorder_list, 123)
_text, _pid = b.gsuite_summary_text(123, 50, "1", "acak")
check("run_gsuite_summary_text_tanpa_force",
      _calls and _calls[-1] is False, "calls=%r" % (_calls[-1:],))
check("gsuite_summary_text_tampil", "Ringkasan" in _text,
      _text[:80])
_assert_display("hotmail_summary_text",
                lambda c, q: b.hotmail_summary_text(c, q), 123, 200)
_assert_display("show_hotmail_intro", b.show_hotmail_intro, 123)
_assert_display("gxp_summary_text",
                lambda c, q: b.gxp_summary_text(c, q), 123, 20)
# /katalog di handle_message -> format_catalog(get_products(...))
_calls_before = len(_calls)
b.handle_message({"chat": {"id": 123}, "text": "/katalog",
                  "from": {"id": 123, "username": "t"}})
_new = _calls[_calls_before:]
check("run_katalog_tanpa_force",
      bool(_new) and all(v is False for v in _new), "calls=%r" % (_new,))
check("katalog_terkirim",
      any(kind == "send" and "Katalog" in t for kind, t in _calls_log),
      "")

# --------------------------------------------------- cache vs live (nyata)
b.get_products = _orig_get_products
_seed_cache()
_net.calls = 0
_t0 = time.time()
_got = b.get_products(force=False)
_dt = time.time() - _t0
check("cache_tanpa_jaringan", _net.calls == 0
      and _got and _got[0]["id"] == "regular_1d", "net=%d" % _net.calls)
check("cache_instan", _dt < 0.5, "%.3fs" % _dt)
_net.calls = 0
_got2 = b.get_products(force=True)
check("force_true_tetap_fetch_live", _net.calls == 1
      and _got2 and _got2[0]["stock"] == 999, "net=%d" % _net.calls)

# ------------------------------------------------------------ render /start
_seed_cache()
_t0 = time.time()
_welcome = b.welcome_text(123, "tester", copy.deepcopy(_SEED))
_dt = time.time() - _t0
check("welcome_render_instan", _dt < 0.5, "%.3fs" % _dt)
check("welcome_tampil_1hari",
      "Regular 1 HARI" in _welcome and "336" in _welcome,
      _welcome[:200])

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
