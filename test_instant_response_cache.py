"""Tests for instant /start + menu via 180s display cache
(Sendy 9 Des 2026 13:03 WIB, "Gas coba start instant").

Latar: MM masih lambat (~7 detik per /products dari VPS, diukur
13:00 WIB). Cache 60 detik gagal karena sync stok cuma tiap 3 menit,
jadi sebagian besar ketukan tetap kena fetch live 7 detik. Sekarang
jendela cache non-force 180 detik (3 menit, ikut interval sync).

Perilaku yang dites (mock-based, tanpa jaringan, tanpa Telegram):
- AST: 9 fungsi tampilan pakai get_products(force=False); semua
  gerbang bayar/fulfill tetap get_products(force=True).
- _PRODUCTS_CACHE_TTL == 180.
- get_products(force=False) dari cache umur 100 dan 179 detik:
  0 panggilan jaringan. Umur 181 detik: fetch lagi.
- get_products(force=True) selalu fetch walau cache segar.
- Render welcome_text dari cache hangat: 0 panggilan jaringan.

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


# ---------- 1. AST: tampilan force=False, gerbang force=True ----------
SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "gsuite_bot.py"), encoding="utf-8").read()
_TREE = ast.parse(SRC)

_DISPLAY = {"show_stock", "show_order_menu", "show_order_menu_with_banner",
            "show_preorder_list", "gsuite_summary_text",
            "hotmail_summary_text", "show_hotmail_intro",
            "gxp_summary_text", "handle_message"}
_GATES = {"pay_with_balance", "show_dynamic_qris", "show_static_qris",
          "_crypto_stock_gate", "create_order_and_show_qris",
          "_fulfill_paid_order_inner", "po_regular_resume_once",
          "_subscription_fire", "_sync_stock_once_inner",
          "send_daily_summary", "_morning_stock_ready",
          "_send_period_summary", "main", "show_admin_panel"}

_display_calls = {}
_gate_calls = {}
for _node in ast.walk(_TREE):
    if not isinstance(_node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        continue
    for _sub in ast.walk(_node):
        if (isinstance(_sub, ast.Call)
                and isinstance(_sub.func, ast.Name)
                and _sub.func.id == "get_products"):
            _kw = {k.arg: k.value for k in _sub.keywords}
            _force = None
            if "force" in _kw and isinstance(_kw["force"], ast.Constant):
                _force = _kw["force"].value
            if _node.name in _DISPLAY:
                _display_calls.setdefault(_node.name, []).append(_force)
            if _node.name in _GATES:
                _gate_calls.setdefault(_node.name, []).append(_force)

for _fn in sorted(_DISPLAY):
    check("AST tampilan %s pakai force=False" % _fn,
          _fn in _display_calls
          and all(v is False for v in _display_calls[_fn]),
          repr(_display_calls.get(_fn)))
for _fn in sorted(_GATES):
    if _fn == "_fulfill_paid_order_inner":
        # Satu panggilan tanpa kwarg force (default False) di fungsi
        # ini SUDAH ADA sejak dulu: find_product(get_products(), ...)
        # tepat setelah fetch force=True di fungsi yang sama, jadi
        # baca cache yang baru saja di-refresh live. Yang wajib:
        # ada fetch force=True, dan tidak ada force=False eksplisit.
        check("AST gerbang %s tetap force=True" % _fn,
              _fn in _gate_calls
              and True in _gate_calls[_fn]
              and all(v is not False for v in _gate_calls[_fn]),
              repr(_gate_calls.get(_fn)))
        continue
    check("AST gerbang %s tetap force=True" % _fn,
          _fn in _gate_calls
          and all(v is True for v in _gate_calls[_fn]),
          repr(_gate_calls.get(_fn)))

# ---------- 2. Behavioral: TTL 180 detik ----------
check("TTL cache 180 detik", b._PRODUCTS_CACHE_TTL == 180,
      repr(getattr(b, "_PRODUCTS_CACHE_TTL", None)))

_SEED = [{"id": "prod_x", "stock": 7, "price_per_account": 100,
          "modal_price": 50}]
_FRESH = [{"id": "prod_y", "stock": 5, "price_per_account": 100}]


def _seed_cache(age):
    b._products_cache["data"] = copy.deepcopy(_SEED)
    b._products_cache["at"] = time.time() - age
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
_orig_balance = b.load_balance_snapshot
_orig_po_modal = b.po_committed_modal
b.load_balance_snapshot = lambda: None
b.po_committed_modal = lambda: 0
_PIN_CACHE = "/tmp/test_instant_response_cache.json"
_orig_cache_file = b.PRODUCTS_CACHE_FILE
b.PRODUCTS_CACHE_FILE = _PIN_CACHE


def _rm_pin_cache():
    try:
        os.remove(_PIN_CACHE)
    except Exception:
        pass


try:
    _rm_pin_cache()
    for _age, _label in ((100, "umur 100 detik"), (179, "umur 179 detik")):
        _seed_cache(_age)
        _net.calls = 0
        out = b.get_products(force=False)
        check("cache %s: 0 jaringan, data lama" % _label,
              _net.calls == 0 and out and out[0]["id"] == "prod_x",
              "calls=%d out=%r" % (_net.calls, out))
    _seed_cache(181)
    _net.calls = 0
    out = b.get_products(force=False)
    check("cache umur 181 detik: fetch lagi",
          _net.calls == 1 and out and out[0]["id"] == "prod_y",
          "calls=%d out=%r" % (_net.calls, out))
    _seed_cache(0)
    _net.calls = 0
    out = b.get_products(force=True)
    check("force=True cache segar: tetap fetch live",
          _net.calls == 1 and out and out[0]["id"] == "prod_y",
          "calls=%d out=%r" % (_net.calls, out))

    # Render welcome_text dari cache hangat: 0 jaringan.
    _seed_cache(10)
    _net.calls = 0
    _users = "/tmp/test_instant_response_cache_users.json"
    _bal = "/tmp/test_instant_response_cache_balances.json"
    _paused = "/tmp/test_instant_response_cache_paused.json"
    for _pf in (_users, _bal, _paused):
        try:
            os.remove(_pf)
        except Exception:
            pass
    _orig_users = b.USERS_FILE
    _orig_bal = b.USER_BALANCES_FILE
    _orig_paused = b.PAUSED_FILE
    b.USERS_FILE = _users
    b.USER_BALANCES_FILE = _bal
    b.PAUSED_FILE = _paused
    try:
        _txt = b.welcome_text(999, "Tester",
                              b.get_products(force=False))
        check("render welcome_text dari cache hangat: 0 jaringan",
              _net.calls == 0 and "Halo" in _txt,
              "calls=%d" % _net.calls)
    finally:
        b.USERS_FILE = _orig_users
        b.USER_BALANCES_FILE = _orig_bal
        b.PAUSED_FILE = _orig_paused
finally:
    b._urlopen_with_retry = _orig_urlopen_retry
    b.load_balance_snapshot = _orig_balance
    b.po_committed_modal = _orig_po_modal
    b.PRODUCTS_CACHE_FILE = _orig_cache_file
    _rm_pin_cache()

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
