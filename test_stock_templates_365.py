"""Tests for the 365 rotating stock-notification templates (Sendy, 4 Des 2026).

Spec (approved by Sendy 4 Des 2026 02:58 WIB):
- 365 habis templates + 365 ready templates, one per day (day-of-year,
  WIB), so buyers never see the same template twice in a year.
- Each template has exactly one {produk} placeholder, no stock numbers,
  no prices, no "supplier"/"MM"/"harga", no "tahan"/"ditahan" (wording ban).
- Habis templates start with "❌ STOK HABIS", ready with
  "🔥 STOK GSUITE READY! 🔥".
- Product names are joined as before: three Regular variants collapse
  to one "GSuite Regular", two names with "dan", three+ with ", dan".
- If the template lists are missing, the old fixed texts are used.
Mock-based, no RDP, no network, no Telegram. Run: python3 test_stock_templates_365.py
"""
import calendar
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

# Audit mendalam kedua 7 Des 2026: pin file data ke /tmp supaya
# tes tidak pernah membaca/menulis data live (REFERRALS_FILE ditulis
# kupon_aktif saat menemukan kupon kedaluwarsa; PRICE_TIER_FILE
# dihapus 9 Des 2026 bersama mesin tier).
_PIN_REF = "/tmp/test_stock_templates_365_referrals.json"
for _pf in (_PIN_REF,):
    try:
        os.remove(_pf)
    except Exception:
        pass
b.REFERRALS_FILE = _PIN_REF
import stock_templates as st

PASS = []
FAIL = []


def check(name, cond, extra=""):
    if cond:
        PASS.append(name)
        print("PASS %s" % name)
    else:
        FAIL.append(name)
        print("FAIL %s %s" % (name, extra))


def epoch_wib(year, month, day, hour=12):
    """Epoch for the given WIB wall time."""
    return calendar.timegm((year, month, day, hour - 7, 0, 0, 0, 0, 0))


# ---------- the template lists themselves ----------
check("templates: 365 empty + 365 ready",
      len(st.STOCK_EMPTY_TEMPLATES) == 365
      and len(st.STOCK_READY_TEMPLATES) == 365,
      "%d / %d" % (len(st.STOCK_EMPTY_TEMPLATES),
                   len(st.STOCK_READY_TEMPLATES)))
check("templates: module lists match the loaded ones",
      b.STOCK_EMPTY_TEMPLATES == st.STOCK_EMPTY_TEMPLATES
      and b.STOCK_READY_TEMPLATES == st.STOCK_READY_TEMPLATES)
ALL = st.STOCK_EMPTY_TEMPLATES + st.STOCK_READY_TEMPLATES
check("templates: each has exactly one {produk}",
      all(t.count("{produk}") == 1 for t in ALL))
check("templates: no digits, Rp, supplier, MM, harga, tahan",
      all(not re.search(r"\d|Rp|supplier|\bMM\b|harga|tahan", t, re.I)
          for t in ALL))
check("templates: habis starts with headline",
      all(t.startswith("❌ STOK HABIS") for t in st.STOCK_EMPTY_TEMPLATES))
check("templates: ready starts with headline",
      all(t.startswith("🔥 STOK GSUITE READY! 🔥")
          for t in st.STOCK_READY_TEMPLATES))
check("templates: no exact duplicates within each set",
      len(set(st.STOCK_EMPTY_TEMPLATES)) == 365
      and len(set(st.STOCK_READY_TEMPLATES)) == 365)
check("templates: 2-4 content lines each",
      all(3 <= len([ln for ln in t.split("\n") if ln.strip()]) <= 5
          for t in ALL))

# ---------- day index ----------
check("day index: 2026-12-04 WIB (day 338) -> 337",
      b._stock_template_day_index(epoch_wib(2026, 12, 4)) == 337)
check("day index: 2027-01-01 WIB (day 1) -> 0",
      b._stock_template_day_index(epoch_wib(2027, 1, 1)) == 0)
check("day index: 2028-02-29 WIB leap (day 60) -> 59",
      b._stock_template_day_index(epoch_wib(2028, 2, 29)) == 59)
check("day index: 2028-12-31 WIB leap (day 366) wraps -> 0",
      b._stock_template_day_index(epoch_wib(2028, 12, 31)) == 0)
check("day index: 2026-12-31 WIB (day 365) -> 364",
      b._stock_template_day_index(epoch_wib(2026, 12, 31)) == 364)

# ---------- format_stock_empty_broadcast (rotating) ----------
NOW = epoch_wib(2026, 12, 4)  # day 338 -> template #338 (index 337)
EXPECTED_EMPTY = st.STOCK_EMPTY_TEMPLATES[337].replace(
    "{produk}", "GSuite Regular")
check("empty: renders today's template with product filled",
      b.format_stock_empty_broadcast(["GSuite Regular"], now=NOW)
      == EXPECTED_EMPTY + "\n\n" + b.STOCK_EMPTY_GXP_LINE,
      repr(b.format_stock_empty_broadcast(["GSuite Regular"], now=NOW)))
check("empty: no {produk} left, headline kept",
      "{produk}" not in b.format_stock_empty_broadcast(
          ["GSuite Regular"], now=NOW)
      and b.format_stock_empty_broadcast(
          ["GSuite Regular"], now=NOW).startswith("❌ STOK HABIS"))
check("empty: Hotmail name in today's template",
      "Hotmail/Outlook" in b.format_stock_empty_broadcast(
          ["Hotmail/Outlook"], now=NOW))
check("empty: three Regular variants collapse to one name",
      b.format_stock_empty_broadcast(
          ["GSuite Regular", "GSuite Regular 3 Hari",
           "GSuite Regular 7 Hari"], now=NOW).count("GSuite Regular") == 1
      and "GSuite Regular 3 Hari" not in b.format_stock_empty_broadcast(
          ["GSuite Regular", "GSuite Regular 3 Hari",
           "GSuite Regular 7 Hari"], now=NOW))
check("empty: three Regular + Hotmail joined with dan",
      "GSuite Regular 1, 3, dan 7 Hari dan Hotmail/Outlook" in b.format_stock_empty_broadcast(
          ["GSuite Regular", "GSuite Regular 3 Hari",
           "GSuite Regular 7 Hari", "Hotmail/Outlook"], now=NOW))
check("empty: three names joined with commas + dan",
      "GSuite Regular, GSuite Regular 3 Hari, dan Hotmail/Outlook" in
      b.format_stock_empty_broadcast(
          ["GSuite Regular", "GSuite Regular 3 Hari",
           "Hotmail/Outlook"], now=NOW))
check("empty: empty list -> empty text",
      b.format_stock_empty_broadcast([], now=NOW) == "")
check("empty: different day renders a different template",
      b.format_stock_empty_broadcast(["GSuite Regular"], now=NOW)
      != b.format_stock_empty_broadcast(
          ["GSuite Regular"], now=epoch_wib(2026, 12, 5)))

# ---------- format_stock_ready_broadcast (rotating) ----------
EXPECTED_READY = st.STOCK_READY_TEMPLATES[337].replace(
    "{produk}", "GSuite Regular")
# 9 Des 2026 07:28 WIB (Sendy: "lebih meriah dengan emoji"): teks template
# ditambah penutup meriah yang dirotasi per hari.
EXPECTED_CLOSER = b.STOCK_READY_FESTIVE_CLOSERS[
    b._stock_template_day_index(NOW) % len(b.STOCK_READY_FESTIVE_CLOSERS)]
check("ready: renders today's template with product filled",
      b.format_stock_ready_broadcast([], ["GSuite Regular"], now=NOW)
      == EXPECTED_READY + "\n\n" + EXPECTED_CLOSER,
      repr(b.format_stock_ready_broadcast([], ["GSuite Regular"], now=NOW)))
check("ready: no {produk} left, headline kept",
      "{produk}" not in b.format_stock_ready_broadcast(
          [], ["GSuite Regular"], now=NOW)
      and b.format_stock_ready_broadcast(
          [], ["GSuite Regular"], now=NOW).startswith(
              "🔥 STOK GSUITE READY! 🔥"))
check("ready: no stock numbers or prices in rendered text",
      not re.search(r"\d|Rp", b.format_stock_ready_broadcast(
          [], ["GSuite Regular"], now=NOW)))
check("ready: two products joined with dan",
      "GSuite Regular dan Hotmail/Outlook" in b.format_stock_ready_broadcast(
          [], ["GSuite Regular", "Hotmail/Outlook"], now=NOW))
# Sendy 17 Des 2026 sore (preview disetujui): kalau 1, 3, dan 7 Hari
# ready semua, nama produk disebut spesifik, bukan ringkasan
# "GSuite Regular" saja.
_all_regular = ["GSuite Regular", "GSuite Regular 3 Hari",
                "GSuite Regular 7 Hari"]
check("ready: 1/3/7 Hari ready semua disebut spesifik",
      "GSuite Regular 1, 3, dan 7 Hari" in b.format_stock_ready_broadcast(
          [], _all_regular, now=NOW),
      repr(b.format_stock_ready_broadcast([], _all_regular, now=NOW)))
check("ready EN: 1/3/7 Days disebut spesifik",
      b._en_stock_names(_all_regular)
      == "GSuite Regular 1, 3, and 7 Days",
      repr(b._en_stock_names(_all_regular)))
check("ready: different day renders a different template",
      b.format_stock_ready_broadcast([], ["GSuite Regular"], now=NOW)
      != b.format_stock_ready_broadcast(
          [], ["GSuite Regular"], now=epoch_wib(2026, 12, 5)))

# ---------- fallbacks when templates are missing ----------
_orig_empty = b.STOCK_EMPTY_TEMPLATES
_orig_ready = b.STOCK_READY_TEMPLATES
b.STOCK_EMPTY_TEMPLATES = []
check("empty fallback: old approved text when templates missing",
      b.format_stock_empty_broadcast(["GSuite Regular"], now=NOW) == (
          "❌ STOK HABIS\n\n"
          "Stok GSuite Regular lagi habis, order belum bisa dulu ya.\n\n"
          "Bot akan kabari begitu stok ready. Terima kasih! 🙏"
          + "\n\n" + b.STOCK_EMPTY_GXP_LINE))
b.STOCK_EMPTY_TEMPLATES = _orig_empty
b.STOCK_READY_TEMPLATES = []
b.get_domains = lambda force=False: {"by_product": {}, "domains": []}
_products = [{"id": "regular_1d", "name": "Regular 1 Hari", "stock": 553,
              "available": True},
             {"id": "hotmail", "name": "Hotmail", "stock": 275,
              "available": True}]
check("ready fallback: old combined format when templates missing",
      b.format_stock_ready_broadcast(_products, ["GSuite Regular"],
                                     now=NOW).startswith(
          "🔥 STOK GSUITE READY! 🔥")
      and "Regular 1 Hari" in b.format_stock_ready_broadcast(
          _products, ["GSuite Regular"], now=NOW)
      and "Rp240" in b.format_stock_ready_broadcast(
          _products, ["GSuite Regular"], now=NOW))
check("ready fallback: no ready_names -> old combined format",
      "Hotmail/Outlook" in b.format_stock_ready_broadcast(_products,
                                                          now=NOW))
b.STOCK_READY_TEMPLATES = _orig_ready

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
