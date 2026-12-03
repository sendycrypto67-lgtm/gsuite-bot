"""Tests for the learned stock ceiling (Sendy, 4 Des 2026).
Mock-based, no network, no Telegram. Run: python3 test_stock_ceiling.py

Spec:
- MM's /products catalog can report MORE stock than MM can actually
  create (proven 4 Des 2026 00:24-00:31 WIB: catalog said 27, create
  failed three times with "tersedia 9"). The number in MM's
  "tersedia N" error is the real ceiling and must gate buyers.
- _parse_available_count pulls N from the error message.
- record/get/clear round-trip; entries older than STOCK_CEILING_TTL
  (1800s) are ignored; wrong error codes are not recorded.
- effective_stock caps at the ceiling (balance limit still applies);
  pre-order products (GXP) ignore the ceiling.
"""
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


TMP = "/tmp/test_stock_ceiling.json"
if os.path.exists(TMP):
    os.remove(TMP)
b.STOCK_CEILING_FILE = TMP


def reset_cache():
    b._STOCK_CEILING_CACHE["at"] = 0
    b._STOCK_CEILING_CACHE["data"] = {}


# ---------- _parse_available_count ----------
check("parse: (tersedia 9). -> 9",
      b._parse_available_count(
          "out_of_stock Stok Regular 1 Hari tidak cukup (tersedia 9).") == 9)
check("parse: (tersedia 0). -> 0",
      b._parse_available_count("out_of_stock (tersedia 0).") == 0)
check("parse: tersedia 27 without parens -> 27",
      b._parse_available_count("tersedia 27") == 27)
check("parse: no number -> None",
      b._parse_available_count("out_of_stock stok habis") is None)
check("parse: empty -> None", b._parse_available_count("") is None)

# ---------- record / get / clear ----------
reset_cache()
check("ceiling: unknown product -> None",
      b.get_stock_ceiling("regular_1d") is None)
b.record_stock_ceiling("regular_1d", 9)
check("ceiling: record 9 then get -> 9",
      b.get_stock_ceiling("regular_1d") == 9)
check("ceiling: other product still None",
      b.get_stock_ceiling("regular_3d") is None)
b.record_stock_ceiling("regular_1d", 7)
check("ceiling: re-record lowers to 7",
      b.get_stock_ceiling("regular_1d") == 7)
b.clear_stock_ceiling("regular_1d")
check("ceiling: clear -> None",
      b.get_stock_ceiling("regular_1d") is None)
b.clear_stock_ceiling("regular_1d")  # clearing absent key is safe
check("ceiling: clear absent key is safe",
      b.get_stock_ceiling("regular_1d") is None)

# ---------- expiry ----------
reset_cache()
b._save_stock_ceiling({"regular_1d": {"n": 9,
                                      "at": int(time.time()) - 1801}})
check("ceiling: older than TTL -> None",
      b.get_stock_ceiling("regular_1d") is None)
b._save_stock_ceiling({"regular_1d": {"n": 9,
                                      "at": int(time.time()) - 1799}})
check("ceiling: inside TTL -> 9",
      b.get_stock_ceiling("regular_1d") == 9)

# ---------- note_mm_out_of_stock ----------
reset_cache()
b.note_mm_out_of_stock("regular_1d", "out_of_stock",
                       "Stok Regular 1 Hari tidak cukup (tersedia 9).")
check("note: out_of_stock records 9",
      b.get_stock_ceiling("regular_1d") == 9)
b.note_mm_out_of_stock("regular_3d", "insufficient_balance",
                       "saldo kurang (tersedia 5).")
check("note: other error codes are not recorded",
      b.get_stock_ceiling("regular_3d") is None)
b.note_mm_out_of_stock("regular_3d", "OUT_OF_STOCK",
                       "stok tidak cukup (tersedia 4).")
check("note: code match is case-insensitive",
      b.get_stock_ceiling("regular_3d") == 4)
b.note_mm_out_of_stock("hotmail", "out_of_stock", "stok habis.")
check("note: no number in message -> nothing recorded",
      b.get_stock_ceiling("hotmail") is None)

# ---------- effective_stock applies the ceiling ----------
# Start from a clean slate: earlier sections recorded ceilings.
if os.path.exists(TMP):
    os.remove(TMP)
reset_cache()
prod = {"id": "regular_1d", "raw_stock": 27, "price_per_account": 150}
check("eff: no ceiling, balance 83000 -> 27",
      b.effective_stock(prod, 83000) == 27)
b.record_stock_ceiling("regular_1d", 9)
check("eff: ceiling 9 caps catalog 27 -> 9",
      b.effective_stock(prod, 83000) == 9)
check("eff: ceiling applies with balance None -> 9",
      b.effective_stock(prod, None) == 9)
check("eff: ceiling does not raise a smaller catalog stock",
      b.effective_stock({"id": "regular_1d", "raw_stock": 5,
                         "price_per_account": 150}, 83000) == 5)
check("eff: balance limit still applies under the ceiling",
      b.effective_stock(prod, 1000) == 6)  # 1000 // 150 = 6
pre = {"id": "gxp_gpy", "raw_stock": 0, "price_per_account": 1000,
       "pre_order": True}
b.record_stock_ceiling("gxp_gpy", 9)
check("eff: pre-order ignores the ceiling (balance // price)",
      b.effective_stock(pre, 83000) == 83)
b.clear_stock_ceiling("regular_1d")
b.clear_stock_ceiling("gxp_gpy")
check("eff: ceiling cleared -> catalog value again",
      b.effective_stock(prod, 83000) == 27)

if os.path.exists(TMP):
    os.remove(TMP)

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
