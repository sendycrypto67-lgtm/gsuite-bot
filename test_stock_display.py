"""Tests for the per-product stock display (Sendy, 4 Des 2026).
Mock-based, no network, no Telegram. Run: python3 test_stock_display.py

Spec:
- Stock is NOT combined across products anymore: the old menu line
  "GSUITE REGULAR: 45" and the Info Stok line "Regular (1 Hari):
  Tersedia: 45 akun" made buyers think 1 Hari had 45 accounts
  (real: 9, and unorderable at min 10). Each product now shows its
  own real effective stock.
- A product whose effective stock is below its minimum order qty
  cannot be bought, so it shows Habis without a number (1 Hari eff 9
  < min 10; Hotmail eff 103 < min 200).
- The combined "Total Tersedia" block is gone from Info Stok.
- Paused products still show Dijeda per product.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

# Audit mendalam kedua 7 Des 2026: pin file data ke /tmp supaya
# tes tidak pernah membaca/menulis data live (PRICE_TIER_FILE
# dibaca fungsi asli, REFERRALS_FILE ditulis kupon_aktif saat
# menemukan kupon kedaluwarsa).
_PIN_TIER = "/tmp/test_stock_display_tier.json"
_PIN_REF = "/tmp/test_stock_display_referrals.json"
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


def _p(pid, stock, available=True, **kw):
    d = {"id": pid, "stock": stock, "available": available}
    d.update(kw)
    return d


LIVE = [_p("regular_1d", 9), _p("regular_3d", 18), _p("regular_7d", 18),
        _p("youtube_b_35d", 0, False), _p("hotmail", 103),
        _p("gxp_gpy", 83, True, pre_order=True)]
HEALTHY = [_p("regular_1d", 27), _p("regular_3d", 18), _p("regular_7d", 18),
           _p("youtube_b_35d", 0, False), _p("hotmail", 275),
           _p("gxp_gpy", 83, True, pre_order=True)]

b.bot_stats = lambda: (0, 0, 0, 0)
b.buyer_stats = lambda cid: (0, 0)
b.get_user_balance = lambda cid: 0
b.is_paused = lambda pid: False

# ---------- welcome_text: live numbers ----------
text = b.welcome_text(12345, "testuser", [dict(p) for p in LIVE])
check("menu: 1 Hari below min shows Habis, no number",
      "◈ Regular 1 HARI: ❌ Habis" in text, text)
check("menu: 3 Hari shows its own 18",
      "◈ Regular 3 HARI: <b>18</b> ✅" in text, text)
check("menu: 7 Hari shows its own 18",
      "◈ Regular 7 HARI: <b>18</b> ✅" in text, text)
check("menu: Hotmail below min 200 shows Habis",
      "◈ Hotmail: ❌ Habis" in text, text)
check("menu: no combined Regular total line anymore",
      "◈ GSUITE REGULAR: <b>" not in text, text)
check("menu: the number 45 never appears as a stock total",
      "<b>45</b>" not in text, text)
check("menu: still under Telegram photo caption limit 1024",
      len(text) <= 1024, "len=%d" % len(text))
check("menu: Stok header is blockquote with quote mark, no eyes",
      "<blockquote>✦ Stok ❞</blockquote>" in text
      and "👀" not in text, text)
check("menu: Harga header is blockquote with quote mark",
      "<blockquote>✦ Harga ❞</blockquote>" in text, text)

# ---------- welcome_text: healthy numbers ----------
text = b.welcome_text(12345, "testuser", [dict(p) for p in HEALTHY])
check("menu: healthy 1 Hari shows its own 27",
      "◈ Regular 1 HARI: <b>27</b> ✅" in text, text)
check("menu: healthy Hotmail shows 275",
      "◈ Hotmail: <b>275</b> ✅" in text, text)

# ---------- welcome_text: pause is per product ----------
b.is_paused = lambda pid: pid == "regular_1d"
text = b.welcome_text(12345, "testuser", [dict(p) for p in HEALTHY])
check("menu: paused 1 Hari shows Dijeda, 3 Hari still shows number",
      "◈ Regular 1 HARI: ⏸ Dijeda" in text
      and "◈ Regular 3 HARI: <b>18</b> ✅" in text, text)
check("menu: Hotmail is the very bottom stock line, below GXP",
      text.index("◈ Hotmail:") > text.index("GSuite X Payment"), text)
b.is_paused = lambda pid: False

# ---------- show_stock ----------
captured = {}


def fake_edit_nav(chat_id, message, text, reply_markup=None):
    captured["text"] = text
    return {"ok": True}


b.edit_nav = fake_edit_nav


def run_show_stock(prods):
    captured.clear()
    b.get_products = lambda force=False: [dict(p) for p in prods]
    b.show_stock(12345)
    return captured["text"]


text = run_show_stock(LIVE)
check("info: 1 Hari section says Stok Habis",
      "◈ Regular (1 Hari)\n✦ Stok Habis" in text, text)
check("info: 3 Hari section shows its own 18",
      "◈ Regular (3 Hari)\n✦ Stok Tersedia\nTersedia: 18 akun" in text, text)
check("info: 7 Hari section shows its own 18",
      "◈ Regular (7 Hari)\n✦ Stok Tersedia\nTersedia: 18 akun" in text, text)
check("info: no combined 45 anywhere",
      "45 akun" not in text and "Regular: 45" not in text, text)
check("info: Total Tersedia block is gone",
      "Total Tersedia" not in text and "Total:" not in text, text)
check("info: no more Stok Melimpah wording",
      "Stok Melimpah" not in text, text)
check("info: update line and Data fresh still there",
      "Data fresh (baru di-refresh)" in text, text)

text = run_show_stock(HEALTHY)
check("info: healthy 1 Hari shows its own 27",
      "◈ Regular (1 Hari)\n✦ Stok Tersedia\nTersedia: 27 akun" in text, text)

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
