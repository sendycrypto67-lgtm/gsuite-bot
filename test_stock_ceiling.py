"""Tests for the learned stock ceiling (Sendy, 4 Des 2026; aturan baru
Sendy 5 Des 2026 05:18 WIB). Mock-based, no network, no Telegram.
Run: python3 test_stock_ceiling.py

Spec:
- MM's /products catalog can report MORE stock than MM can actually
  create (proven 4 Des 2026 00:24-00:31 WIB: catalog said 27, create
  failed three times with "tersedia 9"). The number in MM's
  "tersedia N" error is the real ceiling and must gate buyers.
- _parse_available_count pulls N from the error message.
- record/get/clear round-trip.
- 12-JAM EXPIRY (Sendy 5 Des 2026): an entry expires 12 hours after
  it was learned unless a new failure re-records it. An entry older
  than 12h is gone; an entry without "at" is stale.
- Catalog rise NEVER clears an entry (Sendy 5 Des 2026): the catalog
  is noise, not proof of restock. 'base' is stored for diagnostics
  only. An entry is cleared only by expiry or by a successful order
  for that tipe.
- Per-tipe (Sendy 4 Des 2026, review): the ceiling is recorded per
  (product, tipe) because MM stock is per tipe too (Urut 0 everywhere
  while Random still has stock). Menu display (no tipe) uses the max
  across tipes ONLY if EVERY tipe has a fresh entry; if one tipe has
  no entry, that tipe is unbounded and the menu is NOT locked by the
  other tipe (Sendy 5 Des 2026).
- _stock_out_message names the stock and the minimum order so buyers
  understand why a product with stock 9 is "habis" (min order 10);
  _other_available_text only suggests products at or above their
  minimum order quantity.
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

# ---------- 12-hour expiry (Sendy 5 Des 2026 05:18 WIB) ----------
# Entri kedaluwarsa 12 jam setelah dipelajari tanpa bukti gagal baru.
reset_cache()
b._save_stock_ceiling({"regular_1d": {"n": 9,
                                      "at": int(time.time()) - 100000}})
check("ttl: entri 100000 detik lalu (> 12 jam) sudah basi",
      b.get_stock_ceiling("regular_1d") is None)
check("ttl: entri basi sudah dihapus dari file",
      "regular_1d" not in b.load_stock_ceiling())
b._save_stock_ceiling({"regular_1d": {"n": 9,
                                      "at": int(time.time()) - 3600}})
check("ttl: entri 1 jam lalu masih berlaku",
      b.get_stock_ceiling("regular_1d") == 9)
b._save_stock_ceiling({"regular_1d": {"n": 9,
                                      "at": int(time.time()) - 12 * 3600}})
check("ttl: entri tepat 12 jam lalu masih berlaku",
      b.get_stock_ceiling("regular_1d") == 9)
b._save_stock_ceiling({"regular_1d": {"n": 9,
                                      "at": int(time.time()) - 12 * 3600 - 1}})
check("ttl: entri 12 jam + 1 detik lalu sudah basi",
      b.get_stock_ceiling("regular_1d") is None)
b._save_stock_ceiling({"regular_1d": {"n": 9}})
check("ttl: entri tanpa 'at' dianggap basi",
      b.get_stock_ceiling("regular_1d") is None)
# Re-record (kegagalan baru) memperbarui "at".
reset_cache()
b.record_stock_ceiling("regular_1d", 9)
b._save_stock_ceiling({"regular_1d": {"n": 9,
                                      "at": int(time.time()) - 13 * 3600}})
check("ttl: entri basi, record baru menghidupkan lagi",
      b.record_stock_ceiling("regular_1d", 5) is None
      and b.get_stock_ceiling("regular_1d") == 5)

# ---------- catalog rise NEVER clears (Sendy 5 Des 2026) ----------
# Katalog itu noise: naik 1 angka sempat menghapus batas lalu 3
# pembeli berurutan bayar untuk stok yang tidak ada (4 Des 2026).
reset_cache()
b._save_stock_ceiling({"regular_1d": {"n": 9, "base": 27,
                                      "at": int(time.time())}})
check("rise: katalog naik 1 di atas base -> batas tetap",
      b.get_stock_ceiling("regular_1d", catalog_stock=28) == 9)
check("rise: katalog naik 100 di atas base -> batas tetap",
      b.get_stock_ceiling("regular_1d", catalog_stock=127) == 9)
check("rise: katalog naik besar tidak menghapus entri dari file",
      "regular_1d" in b.load_stock_ceiling())
check("rise: base tetap disimpan untuk diagnosa",
      (b.load_stock_ceiling().get("regular_1d") or {}).get("base") == 27)
reset_cache()
b.record_stock_ceiling("regular_1d", 9, "acak", catalog_stock=27)
_entry = b.load_stock_ceiling().get("regular_1d:acak") or {}
check("rise: record menyimpan base katalog",
      _entry.get("n") == 9 and _entry.get("base") == 27,
      "got %r" % (_entry,))
check("rise: get acak dengan katalog 38 -> 9 (bukan None)",
      b.get_stock_ceiling("regular_1d", "acak", catalog_stock=38) == 9)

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

# ---------- per-tipe ceiling + menu NOT locked by one tipe ----------
# Stok MM juga per tipe: Urut 0 di semua domain sementara Random masih
# ada. Batas belajar dicatat per (produk, tipe). ATURAN BARU (Sendy
# 5 Des 2026): menu (tanpa tipe) pakai max lintas tipe HANYA kalau
# SEMUA tipe punya batas segar; satu tipe tanpa batas = tipe itu
# tidak terbatas, menu tidak ikut terkunci.
if os.path.exists(TMP):
    os.remove(TMP)
reset_cache()
b.record_stock_ceiling("regular_1d", 9, "acak")
check("tipe: record acak 9, get acak -> 9",
      b.get_stock_ceiling("regular_1d", "acak") == 9)
check("tipe: get urut masih None (belum ada batas urut)",
      b.get_stock_ceiling("regular_1d", "urut") is None)
check("tipe: get tanpa tipe -> None, urut tidak terbatas (menu tidak terkunci)",
      b.get_stock_ceiling("regular_1d") is None)
b.record_stock_ceiling("regular_1d", 0, "urut")
check("tipe: record urut 0, get urut -> 0",
      b.get_stock_ceiling("regular_1d", "urut") == 0)
check("tipe: kedua tipe ada batas -> get tanpa tipe = max (9)",
      b.get_stock_ceiling("regular_1d") == 9)
check("tipe: get acak tetap 9 sesudah urut 0 dicatat",
      b.get_stock_ceiling("regular_1d", "acak") == 9)
b.clear_stock_ceiling("regular_1d", "urut")
check("tipe: clear urut hapus urut saja, acak tetap 9",
      b.get_stock_ceiling("regular_1d", "urut") is None
      and b.get_stock_ceiling("regular_1d", "acak") == 9)
check("tipe: sesudah clear urut, get tanpa tipe -> None lagi",
      b.get_stock_ceiling("regular_1d") is None)
b.clear_stock_ceiling("regular_1d", "acak")
check("tipe: clear acak -> semua None",
      b.get_stock_ceiling("regular_1d") is None
      and b.get_stock_ceiling("regular_1d", "acak") is None)
# Entri lama polos (sebelum per-tipe) dipakai sebagai fallback.
reset_cache()
b._save_stock_ceiling({"regular_1d": {"n": 9,
                                      "at": int(time.time())}})
check("tipe: entri lama polos dipakai fallback untuk acak",
      b.get_stock_ceiling("regular_1d", "acak") == 9)
check("tipe: entri lama polos dipakai fallback untuk urut",
      b.get_stock_ceiling("regular_1d", "urut") == 9)
check("tipe: entri lama polos dipakai untuk tampilan",
      b.get_stock_ceiling("regular_1d") == 9)
# Entri per tipe yang basi (12 jam) tidak dipakai; fallback polos
# yang segar tetap dipakai.
reset_cache()
_old = int(time.time()) - 13 * 3600
b._save_stock_ceiling({"regular_1d:acak": {"n": 9, "base": 27, "at": _old},
                       "regular_1d:urut": {"n": 0, "base": 27,
                                          "at": int(time.time())}})
check("tipe: entri acak basi (>12 jam) -> None",
      b.get_stock_ceiling("regular_1d", "acak") is None)
check("tipe: entri urut segar tetap dipakai",
      b.get_stock_ceiling("regular_1d", "urut") == 0)
check("tipe: menu -> None karena acak tidak terbatas",
      b.get_stock_ceiling("regular_1d") is None)
# note_mm_out_of_stock meneruskan tipe.
reset_cache()
b.note_mm_out_of_stock("regular_1d", "out_of_stock",
                       "stok tidak cukup (tersedia 3).", "urut",
                       catalog_stock=27)
check("tipe: note dengan tipe urut -> batas urut 3",
      b.get_stock_ceiling("regular_1d", "urut") == 3
      and b.get_stock_ceiling("regular_1d", "acak") is None)
check("tipe: note menyimpan base katalog 27",
      (b.load_stock_ceiling().get("regular_1d:urut") or {}).get("base") == 27)
# effective_stock dengan tipe.
if os.path.exists(TMP):
    os.remove(TMP)
reset_cache()
prod = {"id": "regular_1d", "raw_stock": 27, "price_per_account": 150}
b.record_stock_ceiling("regular_1d", 15, "acak")
b.record_stock_ceiling("regular_1d", 0, "urut")
check("eff tipe: acak -> min(27, 15) = 15",
      b.effective_stock(prod, 83000, "acak") == 15)
check("eff tipe: urut -> min(27, 0) = 0",
      b.effective_stock(prod, 83000, "urut") == 0)
check("eff tipe: tanpa tipe -> max = 15 (kedua tipe ada batas)",
      b.effective_stock(prod, 83000) == 15)
b.clear_stock_ceiling("regular_1d", "urut")
check("eff tipe: clear urut, urut kembali ke katalog 27",
      b.effective_stock(prod, 83000, "urut") == 27)
check("eff tipe: tanpa tipe sesudah clear urut -> katalog 27 (menu tidak terkunci)",
      b.effective_stock(prod, 83000) == 27)
# Naiknya katalog TIDAK membuka batas lagi.
if os.path.exists(TMP):
    os.remove(TMP)
reset_cache()
b.record_stock_ceiling("regular_1d", 9, "acak", catalog_stock=27)
check("eff rise: katalog naik ke 38 -> batas 9 tetap dipakai",
      b.effective_stock({"id": "regular_1d", "raw_stock": 38,
                         "price_per_account": 150}, 83000, "acak") == 9)
check("eff rise: katalog turun ke 20 -> batas 9 tetap dipakai",
      b.effective_stock({"id": "regular_1d", "raw_stock": 20,
                         "price_per_account": 150}, 83000, "acak") == 9)

# ---------- peringatan tipe (_tipe_shortage_text) ----------
# Tipe dipilih stoknya kurang, tipe lain cukup -> ada peringatan.
b.get_products = lambda force=False: [
    {"id": "regular_1d", "raw_stock": 27, "price_per_account": 150,
     "available": True}]
b.load_balance_snapshot = lambda: 83000
if os.path.exists(TMP):
    os.remove(TMP)
reset_cache()
b.record_stock_ceiling("regular_1d", 0, "urut")
b.record_stock_ceiling("regular_1d", 27, "acak")
_warn = b._tipe_shortage_text("regular_1d", 10, "urut")
check("warn: urut 0, acak 27, qty 10 -> teks disetujui Sendy 5 Des 12:38",
      _warn == "⚠️ Stok <i>\"URUT\"</i>  kurang untuk 10 akun, coba tipe "
      "<i>\"RANDOM\"</i> (stok 27 akun). Sama bagusnya",
      "got %r" % (_warn,))
check("warn: tipe cukup -> tidak ada peringatan",
      b._tipe_shortage_text("regular_1d", 10, "acak") is None)
check("warn: kedua tipe kurang -> tidak ada peringatan",
      b._tipe_shortage_text("regular_1d", 30, "urut") is None)

# ---------- pesan stok habis + alternatif (Sendy 4 Des 2026) ----------
check("msg: stok 9 minimum 10 -> jelas kenapa habis",
      b._stock_out_message("Regular 1 Hari", 9, 10, "") ==
      "Regular 1 Hari sedang HABIS (stok 9, minimum order 10).\n"
      "Coba paket lain atau cek /stok lagi nanti.")
check("msg: stok 0 -> tetap jelas",
      b._stock_out_message("Hotmail/Outlook", 0, 200, "") ==
      "Hotmail/Outlook sedang HABIS (stok 0, minimum order 200).\n"
      "Coba paket lain atau cek /stok lagi nanti.")
check("msg: tipe Berurut disebut",
      "(tipe Berurut)" in b._stock_out_message(
          "Regular 1 Hari", 0, 10, "", "urut"))
check("msg: tipe Acak disebut",
      "(tipe Acak)" in b._stock_out_message(
          "Regular 1 Hari", 0, 10, "", "acak"))
check("msg: teks alternatif ikut di belakang titik",
      b._stock_out_message("Regular 1 Hari", 9, 10,
                           " Tapi 3 Hari masih ada 18 akun.") ==
      "Regular 1 Hari sedang HABIS (stok 9, minimum order 10)."
      " Tapi 3 Hari masih ada 18 akun.\n"
      "Coba paket lain atau cek /stok lagi nanti.")
# Alternatif: produk di bawah minimum order tidak disarankan.
b.load_balance_snapshot = lambda: 1000000
if os.path.exists(TMP):
    os.remove(TMP)
reset_cache()
_r = [{"id": "regular_1d", "stock": 9, "raw_stock": 9, "available": True,
       "price_per_account": 150, "name": "Regular 1 Hari"},
      {"id": "regular_3d", "stock": 18, "raw_stock": 18, "available": True,
       "price_per_account": 350, "name": "Regular 3 Hari"},
      {"id": "regular_7d", "stock": 18, "raw_stock": 18, "available": True,
       "price_per_account": 550, "name": "Regular 7 Hari"},
      {"id": "hotmail", "stock": 103, "raw_stock": 103, "available": True,
       "price_per_account": 800, "name": "Hotmail"}]
_txt = b._other_available_text(_r, "regular_1d")
check("alt: Hotmail 103 (< min 200) tidak disarankan",
      "Hotmail" not in _txt, "got %r" % _txt)
check("alt: 3 Hari 18 dan 7 Hari 18 tetap disarankan",
      "3 Hari masih ada 18 akun" in _txt
      and "7 Hari masih ada 18 akun" in _txt, "got %r" % _txt)
_r2 = [dict(p, stock=5, raw_stock=5) if p["id"] == "regular_3d" else p
       for p in _r]
check("alt: 3 Hari 5 (< min 10) tidak disarankan",
      "3 Hari" not in b._other_available_text(_r2, "regular_1d"))

if os.path.exists(TMP):
    os.remove(TMP)

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
