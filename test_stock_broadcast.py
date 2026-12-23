"""Tests for the stock-update broadcast to all buyers (Sendy, 2 Des 2026;
aturan baru Sendy 5 Des 2026 06:30 WIB). Mock-based, no RDP, no network,
no Telegram. Run: python3 test_stock_broadcast.py

Spec (aturan baru, disetujui 5 Des 2026 06:30 WIB — Sendy: "Terlalu spam
notifikasinya, kabarin kalau semuanya restock. Kalau cuma satu-satu
diam saja."; diubah 6 Des 2026 12:10 + 12:15 WIB — Sendy: "Hotmail
biarin kosong dulu modalnya gede untuk Hotmail" dan "Maksimal per
6 jam saja"):
- TIDAK ADA lagi broadcast habis per produk: produk habis (efektif
  >0 -> 0, maintenance, atau di bawah minimum order) TIDAK memicu
  broadcast apa pun ke pembeli. Admin tetap dapat "Perubahan Stok
  Supplier" seperti biasa.
- Broadcast ready HANYA kalau Regular 1/3/7 Hari SEMUANYA sudah bisa
  dibeli lagi DAN ada transisi restock di putaran ini. Hotmail kosong
  TIDAK menghalangi (syarat Hotmail dihapus 6 Des 2026). Restock
  satu-satu = diam saja.
- Ready broadcast: debounce 6 jam (sebelumnya 1 jam); tidak pernah di
  first sync sesudah bot nyala (restart tidak boleh memicu broadcast).
- _FIRST_SYNC dibersihkan di finally: putaran pertama yang pulang
  lebih awal (katalog gagal / belum ada snapshot) tidak menelan
  broadcast putaran berikut selamanya.
- Fungsi broadcast_stock_empty + format_stock_empty_broadcast +
  tawaran GXP di dalamnya DIPERTAHANKAN apa adanya (Sendy 5 Des 2026
  06:30 WIB) — hanya tidak lagi dipanggil dari sync_stock_once.
  Teks formatnya tetap dites di sini.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

# Broadcast massal sekarang antre di thread latar (12 Des 2026); di tes
# ini antrean dijalankan sinkron supaya asersi lama tetap memeriksa
# hasil akhir yang sama. Perilaku antrean aslinya dites di
# test_broadcast_background.py.
b.enqueue_broadcast = lambda label, fn=None, job=None: fn() or True

# Audit mendalam kedua 7 Des 2026: pin file data ke /tmp supaya
# tes tidak pernah membaca/menulis data live (REFERRALS_FILE ditulis
# kupon_aktif saat menemukan kupon kedaluwarsa; PRICE_TIER_FILE
# dihapus 9 Des 2026 bersama mesin tier).
_PIN_REF = "/tmp/test_stock_broadcast_referrals.json"
_PIN_RB = "/tmp/test_stock_broadcast_restock_state.json"
for _pf in (_PIN_REF, _PIN_RB):
    try:
        os.remove(_pf)
    except Exception:
        pass
b.REFERRALS_FILE = _PIN_REF
# Perawatan 10 Des 2026: timer debounce broadcast restock kini
# disimpan ke file tiap kali terkirim — pin ke /tmp supaya skenario
# di sini tidak menulis state live.
b.RESTOCK_BROADCAST_STATE_FILE = _PIN_RB
# Pantauan broadcast satu kali Pre-Order selesai (13 Des 2026) di-pin
# ke state sudah terkirim: skenario di sini menguji broadcast restock
# umum, bukan pantauan satu kali itu (dites di
# test_preorder_done_broadcast.py).
b.PREORDER_DONE_BROADCAST_STATE_FILE = "/tmp/test_stock_broadcast_preorder_done_state.json"
b._save_json(b.PREORDER_DONE_BROADCAST_STATE_FILE, {"armed": False, "sent": True})

PASS = []
FAIL = []


def check(name, cond, extra=""):
    if cond:
        PASS.append(name)
        print("PASS %s" % name)
    else:
        FAIL.append(name)
        print("FAIL %s %s" % (name, extra))


EXPECTED_ONE = ("❌ STOK HABIS\n\n"
                "Stok GSuite Regular lagi habis, order belum bisa dulu ya.\n\n"
                "Bot akan kabari begitu stok ready. Terima kasih! 🙏")
# 4 Des 2026: teks habis kini memakai template harian dari 365 template
# (disetujui Sendy 02:58 WIB). Teks persis di atas hanya dipakai sebagai
# fallback kalau daftar template tidak ada. Tes di sini memakai tanggal
# tetap supaya template yang dipakai bisa diprediksi.
import calendar as _cal
NOW = _cal.timegm((2026, 12, 4, 5, 0, 0, 0, 0, 0))  # 2026-12-04 12:00 WIB
DAY_TPL = b.STOCK_EMPTY_TEMPLATES[337]  # hari ke-338 dalam setahun
# 4 Des 2026: baris tawaran GXP ditambahkan sesudah teks template
# (Sendy 07:51 WIB) kalau yang habis termasuk Regular. Tawaran ini
# DIPERTAHANKAN di aturan baru (Sendy 5 Des 2026 06:30 WIB).
GXP_SUFFIX = "\n\n" + b.STOCK_EMPTY_GXP_LINE

# ---------- format_stock_empty_broadcast (dipertahankan) ----------
check("empty: single Regular = today's template with product filled",
      b.format_stock_empty_broadcast(["GSuite Regular"], now=NOW) ==
      DAY_TPL.replace("{produk}", "GSuite Regular") + GXP_SUFFIX,
      repr(b.format_stock_empty_broadcast(["GSuite Regular"], now=NOW)))
check("empty: Hotmail name",
      b.format_stock_empty_broadcast(["Hotmail/Outlook"], now=NOW).startswith(
          "❌ STOK HABIS")
      and "Hotmail/Outlook" in b.format_stock_empty_broadcast(
          ["Hotmail/Outlook"], now=NOW))
check("empty: three Regular variants collapse to one name",
      b.format_stock_empty_broadcast(
          ["GSuite Regular", "GSuite Regular 3 Hari",
           "GSuite Regular 7 Hari"], now=NOW).count("GSuite Regular") == 1
      and "GSuite Regular 3 Hari" not in b.format_stock_empty_broadcast(
          ["GSuite Regular", "GSuite Regular 3 Hari",
           "GSuite Regular 7 Hari"], now=NOW))
check("empty: three Regular + Hotmail collapse Regular only",
      "GSuite Regular 1, 3, dan 7 Hari dan Hotmail/Outlook" in
      b.format_stock_empty_broadcast(
          ["GSuite Regular", "GSuite Regular 3 Hari",
           "GSuite Regular 7 Hari", "Hotmail/Outlook"], now=NOW))
check("empty: Regular 3 Hari name",
      "GSuite Regular 3 Hari" in
      b.format_stock_empty_broadcast(["GSuite Regular 3 Hari"], now=NOW))
check("empty: Regular 7 Hari name",
      "GSuite Regular 7 Hari" in
      b.format_stock_empty_broadcast(["GSuite Regular 7 Hari"], now=NOW))
check("empty: two names joined with dan",
      "GSuite Regular dan Hotmail/Outlook" in
      b.format_stock_empty_broadcast(["GSuite Regular", "Hotmail/Outlook"],
                                     now=NOW))
check("empty: three names joined with commas + dan",
      "GSuite Regular, GSuite Regular 3 Hari, dan Hotmail/Outlook" in
      b.format_stock_empty_broadcast(
          ["GSuite Regular", "GSuite Regular 3 Hari", "Hotmail/Outlook"],
          now=NOW))
check("empty: empty list -> empty text",
      b.format_stock_empty_broadcast([], now=NOW) == "")
_orig_templates = b.STOCK_EMPTY_TEMPLATES
b.STOCK_EMPTY_TEMPLATES = []
check("empty: fallback to approved text when templates missing",
      b.format_stock_empty_broadcast(["GSuite Regular"], now=NOW)
      == EXPECTED_ONE + GXP_SUFFIX)
b.STOCK_EMPTY_TEMPLATES = _orig_templates
check("empty: display names mapping",
      b.STOCK_EMPTY_DISPLAY_NAMES == {
          "regular_1d": "GSuite Regular",
          "regular_3d": "GSuite Regular 3 Hari",
          "regular_7d": "GSuite Regular 7 Hari",
          "hotmail": "Hotmail/Outlook"})
check("empty: GXP offer line kept in empty message",
      "GSuite Special (Support Payment)" in b.STOCK_EMPTY_GXP_LINE
      and b.STOCK_EMPTY_GXP_BUTTON == "◈ Lihat GSuite Special")
check("empty: debounce constants are 3600 (habis) / 21600 (ready 6 jam) "
      "and timers separate",
      b.STOCK_EMPTY_BROADCAST_DEBOUNCE == 3600
      and b.RESTOCK_BROADCAST_DEBOUNCE == 21600
      and b._LAST_STOCK_EMPTY_BROADCAST_AT is not b._LAST_RESTOCK_BROADCAST_AT)

# ---------- broadcast_stock_empty: empty list sends nothing ----------
_sent = []
_orig_broadcast = b.broadcast_message
b.broadcast_message = lambda text: _sent.append(text) or (1, 0)
check("empty: broadcast_stock_empty([]) sends nothing",
      b.broadcast_stock_empty([]) == (0, 0) and _sent == [])
b.broadcast_message = _orig_broadcast

# ---------- sync_stock_once with stubs ----------
admin_msgs = []
empty_calls = []
ready_calls = []
one_d_calls = []
store = {}


def prod(pid, name, eff, raw, avail=True):
    return {"id": pid, "name": name, "stock": eff, "raw_stock": raw,
            "available": avail, "price_per_account": 150}


def snap_entry(pid, name, eff, raw, avail=True):
    return {"stock": raw, "eff_stock": eff, "available": avail, "name": name}


CATALOG_NAMES = {"regular_1d": "Regular 1 Hari", "regular_3d": "Regular 3 Hari",
                 "regular_7d": "Regular 7 Hari", "hotmail": "Hotmail"}
CATALOG_RAW = {"regular_1d": 500, "regular_3d": 500, "regular_7d": 500, "hotmail": 275}
CATALOG_EFF = {"regular_1d": 400, "regular_3d": 400, "regular_7d": 400, "hotmail": 200}

_products_now = {}


def set_products(eff_map, avail_map=None, raw_map=None):
    _products_now.clear()
    for pid, name in CATALOG_NAMES.items():
        eff = eff_map.get(pid, CATALOG_EFF[pid])
        raw = (raw_map or {}).get(pid, CATALOG_RAW[pid])
        avail = (avail_map or {}).get(pid, True)
        _products_now[pid] = prod(pid, name, eff, raw, avail)


def set_prev(eff_map, avail_map=None, raw_map=None):
    store.clear()
    for pid, name in CATALOG_NAMES.items():
        eff = eff_map.get(pid, CATALOG_EFF[pid])
        raw = (raw_map or {}).get(pid, CATALOG_RAW[pid])
        avail = (avail_map or {}).get(pid, True)
        store[pid] = snap_entry(pid, name, eff, raw, avail)


ALL_ZERO = {"regular_1d": 0, "regular_3d": 0, "regular_7d": 0, "hotmail": 0}
ALL_OK = {"regular_1d": 400, "regular_3d": 100, "regular_7d": 100, "hotmail": 200}

b.refresh_balance_snapshot = lambda: 62500
b.get_products = lambda force=False: [dict(p) for p in _products_now.values()]
b.load_stock_snapshot = lambda: dict(store)
b.save_stock_snapshot = lambda s: (store.clear(), store.update(s))
b.send_message = lambda cid, text, **kw: admin_msgs.append(text) or {"ok": True}
b.broadcast_stock_empty = lambda names: empty_calls.append(list(names)) or (1, 0)
b.broadcast_stock_ready = lambda products, ready_names=None: ready_calls.append(
    list(ready_names or [])) or (1, 0)
b.broadcast_restock_1d = lambda: one_d_calls.append(1) or (1, 0)
b._check_stock_anomaly = lambda products: None
b._check_wallet_reserve_warn = lambda: None


def reset_run(first_sync=False):
    admin_msgs.clear()
    empty_calls.clear()
    ready_calls.clear()
    one_d_calls.clear()
    b._FIRST_SYNC = first_sync
    b._LAST_STOCK_EMPTY_BROADCAST_AT[0] = 0
    b._LAST_RESTOCK_BROADCAST_AT[0] = 0
    b._LAST_RESTOCK_1D_BROADCAST_AT[0] = 0
    # 11 Des 2026: flag pending restock ikut direset tiap skenario.
    b._PENDING_RESTOCK_BROADCAST[0] = False
    b._PENDING_RESTOCK_1D[0] = False


ALL_NAMES = ["GSuite Regular", "GSuite Regular 3 Hari",
             "GSuite Regular 7 Hari", "Hotmail/Outlook"]
# Nama di teks broadcast ready sejak 6 Des 2026 12:10 WIB: hanya Regular
# (Hotmail dikeluarkan dari syarat, jadi tidak disebut sebagai ready).
REGULAR_NAMES = ["GSuite Regular", "GSuite Regular 3 Hari",
                 "GSuite Regular 7 Hari"]

# 1. Produk habis (efektif 100 -> 0) TIDAK lagi memicu broadcast ke pembeli.
reset_run()
set_prev({"regular_1d": 100})
set_products({"regular_1d": 0}, raw_map={"regular_1d": 0})
b.sync_stock_once()
check("sync: eff 100->0 sends NO buyer broadcast (aturan baru)",
      empty_calls == [] and ready_calls == [],
      repr((empty_calls, ready_calls)))
check("sync: admin still gets Perubahan Stok Supplier",
      len(admin_msgs) == 1 and admin_msgs[0].startswith("📦 Perubahan Stok Supplier"),
      repr(admin_msgs))

# 2. Maintenance saja (available True -> False) juga diam.
reset_run()
set_prev({"regular_1d": 0}, avail_map={"regular_1d": True},
         raw_map={"regular_1d": 100})
set_products({"regular_1d": 0}, avail_map={"regular_1d": False},
             raw_map={"regular_1d": 0})
b.sync_stock_once()
check("sync: maintenance True->False sends NO buyer broadcast",
      empty_calls == [] and ready_calls == [])

# 3. Semua produk habis sekaligus -> tetap diam (tidak ada broadcast habis).
reset_run()
set_prev(ALL_OK)
set_products(ALL_ZERO, raw_map=dict(ALL_ZERO))
b.sync_stock_once()
check("sync: all four empty at once sends NO buyer broadcast",
      empty_calls == [] and ready_calls == [])

# 4. Restock satu produk saja (yang lain masih habis) -> DIAM.
reset_run()
set_prev(ALL_ZERO, raw_map=dict(ALL_ZERO))
set_products(ALL_ZERO, raw_map={"regular_1d": 500, "regular_3d": 0,
                                "regular_7d": 0, "hotmail": 0})
# Hanya 1 Hari yang naik: set_products di atas memberi eff 0 ke semua;
# naikkan 1 Hari saja sesudahnya.
_products_now["regular_1d"] = prod("regular_1d", "Regular 1 Hari", 100, 500)
b.sync_stock_once()
check("sync: single product restock (others still empty) -> silence",
      empty_calls == [] and ready_calls == [],
      repr(ready_calls))

# 5. Restock satu produk, yang lain sudah bisa dibeli -> READY (semua Regular
# bisa dibeli; Hotmail tidak disebut karena bukan syarat lagi).
reset_run()
set_prev({"regular_1d": 0, "regular_3d": 100, "regular_7d": 100,
          "hotmail": 200}, raw_map={"regular_1d": 0, "regular_3d": 500,
                                     "regular_7d": 500, "hotmail": 275})
set_products(ALL_OK)
b.sync_stock_once()
check("sync: last missing product restocks -> ready with Regular names only",
      ready_calls == [REGULAR_NAMES], repr(ready_calls))
check("sync: ready case sends no empty broadcast", empty_calls == [])

# 6. Keempat produk restock bersamaan dari habis -> READY (nama Regular saja).
reset_run()
set_prev(ALL_ZERO, raw_map=dict(ALL_ZERO))
set_products(ALL_OK)
b.sync_stock_once()
check("sync: all four restock together -> ready with Regular names only",
      ready_calls == [REGULAR_NAMES], repr(ready_calls))

# 6b. Kasus pagi 6 Des 2026: ketiga Regular restock, Hotmail TETAP kosong
# (eff 0, saldo tidak cukup untuk min 200) -> READY tetap menyala.
# Inilah bug yang dilaporkan Sendy: notifikasi tidak muncul padahal stok
# Regular sudah banyak.
reset_run()
set_prev(ALL_ZERO, raw_map=dict(ALL_ZERO))
set_products({"regular_1d": 400, "regular_3d": 100, "regular_7d": 100,
              "hotmail": 0},
             raw_map={"regular_1d": 500, "regular_3d": 500,
                      "regular_7d": 500, "hotmail": 275})
b.sync_stock_once()
check("sync: Regulars restock while Hotmail still empty -> ready fires",
      ready_calls == [REGULAR_NAMES], repr(ready_calls))


# 6d. Stok ready tipis 15/14/14 (kasus 17 Des 2026): broadcast umum
# TIDAK terkirim, pending tetap tercatat menunggu stok melimpah.
reset_run()
set_prev(ALL_ZERO, raw_map=dict(ALL_ZERO))
set_products({"regular_1d": 15, "regular_3d": 14, "regular_7d": 14,
              "hotmail": 0},
             raw_map={"regular_1d": 15, "regular_3d": 14,
                      "regular_7d": 14, "hotmail": 0})
b.sync_stock_once()
check("sync: stok tipis 15/14/14 -> broadcast umum diam, pending True",
      ready_calls == [] and one_d_calls == []
      and b._PENDING_RESTOCK_BROADCAST[0] is True,
      repr((ready_calls, one_d_calls, b._PENDING_RESTOCK_BROADCAST[0])))

# 6c. Hotmail restock sendirian saat Regular sudah bisa dibeli -> READY
# tetap menyala (pemicu restock masih mencakup Hotmail; teksnya hanya
# menyebut Regular yang memang ready).
reset_run()
set_prev({"regular_1d": 100, "regular_3d": 100, "regular_7d": 100,
          "hotmail": 0}, raw_map={"regular_1d": 500, "regular_3d": 500,
                                   "regular_7d": 500, "hotmail": 0})
set_products(ALL_OK)
b.sync_stock_once()
check("sync: Hotmail restocks alone while Regulars buyable -> ready fires",
      ready_calls == [REGULAR_NAMES], repr(ready_calls))

# 7. First sync: semua restock tapi tidak broadcast (restart tidak memicu).
reset_run(first_sync=True)
set_prev(ALL_ZERO, raw_map=dict(ALL_ZERO))
set_products(ALL_OK)
b.sync_stock_once()
check("sync: first sync sends no buyer broadcast even when all restock",
      empty_calls == [] and ready_calls == [])
check("sync: first sync still notifies admin", len(admin_msgs) == 1)

# 8. Debounce: ready kedua dalam 6 jam ditekan (Sendy 6 Des 2026 12:15 WIB).
reset_run()
set_prev(ALL_ZERO, raw_map=dict(ALL_ZERO))
set_products(ALL_OK)
b.sync_stock_once()
check("sync: debounce setup, first ready sent", len(ready_calls) == 1)
set_prev(ALL_ZERO, raw_map=dict(ALL_ZERO))
set_products(ALL_OK)
b.sync_stock_once()
check("sync: second all-restock within 6h debounced", len(ready_calls) == 1,
      repr(ready_calls))
b._LAST_RESTOCK_BROADCAST_AT[0] = time.time() - 3601
set_prev(ALL_ZERO, raw_map=dict(ALL_ZERO))
set_products(ALL_OK)
b.sync_stock_once()
check("sync: still debounced after 1h (new rule is 6h)", len(ready_calls) == 1,
      repr(ready_calls))
b._LAST_RESTOCK_BROADCAST_AT[0] = time.time() - 21601
set_prev(ALL_ZERO, raw_map=dict(ALL_ZERO))
set_products(ALL_OK)
b.sync_stock_once()
check("sync: ready broadcasts again after 6h", len(ready_calls) == 2,
      repr(ready_calls))

# 9. Tidak ada perubahan -> tidak ada broadcast.
reset_run()
set_prev(ALL_OK)
set_products(ALL_OK)
b.sync_stock_once()
check("sync: no change sends no buyer broadcast",
      empty_calls == [] and ready_calls == [])

# 10. Produk tidak ter-track habis -> tidak ada broadcast.
reset_run()
store.clear()
store["youtube_b_35d"] = snap_entry("youtube_b_35d", "YouTube B", 10, 10, True)
_products_now.clear()
_products_now["youtube_b_35d"] = prod("youtube_b_35d", "YouTube B", 0, 0, True)
b.sync_stock_once()
check("sync: untracked product empty sends no buyer broadcast",
      empty_calls == [] and ready_calls == [])

# 11. Di bawah minimum order = tidak bisa dibeli (review 4 Des 2026):
# habis -> 9 (di bawah min 10) bukan restock, tidak memicu ready.
reset_run()
set_prev({"regular_1d": 0}, raw_map={"regular_1d": 27})
set_products({"regular_1d": 9}, raw_map={"regular_1d": 27})
b.sync_stock_once()
check("sync: habis -> 9 (masih di bawah min) tidak memicu ready",
      ready_calls == [])
check("sync: habis -> 9 tidak memicu habis (aturan baru)", empty_calls == [])

# 12. Efektif 27 -> 9 (di bawah min) bukan restock dan bukan broadcast.
reset_run()
set_prev({"regular_1d": 27}, raw_map={"regular_1d": 27})
set_products({"regular_1d": 9}, raw_map={"regular_1d": 27})
b.sync_stock_once()
check("sync: eff 27->9 (di bawah min 10) sends no buyer broadcast",
      empty_calls == [] and ready_calls == [])

# 13. _FIRST_SYNC dibersihkan walau putaran pertama pulang lebih awal
# (katalog gagal dibaca) — perbaikan 5 Des 2026: dulu flag nempel True
# dan broadcast putaran berikut tertelan selamanya.
_orig_get_products = b.get_products
b.get_products = lambda force=False: []
b._FIRST_SYNC = True
b.sync_stock_once()
check("sync: _FIRST_SYNC cleared even when get_products returns []",
      b._FIRST_SYNC is False)
b.get_products = _orig_get_products
# Dan sesudah flag bersih, ready berikutnya normal.
reset_run()
set_prev(ALL_ZERO, raw_map=dict(ALL_ZERO))
set_products(ALL_OK)
b.sync_stock_once()
check("sync: ready works after the cleared first sync",
      ready_calls == [REGULAR_NAMES], repr(ready_calls))

# 14. Penutup meriah broadcast ready (Sendy 9 Des 2026 07:28 WIB:
# "lebih meriah dengan emoji"): menempel di teks template, berotasi,
# tanpa harga/angka. Jalur fallback lama tidak berubah.
_ready_text = b.format_stock_ready_broadcast([], ["GSuite Regular"], now=NOW)
_today_tpl = b.STOCK_READY_TEMPLATES[
    b._stock_template_day_index(NOW) % len(b.STOCK_READY_TEMPLATES)]
check("ready-festive: teks template + penutup meriah",
      _ready_text.startswith(
          _today_tpl.replace("{produk}", "GSuite Regular"))
      and _ready_text.endswith(
          b.STOCK_READY_FESTIVE_CLOSERS[
              b._stock_template_day_index(NOW)
              % len(b.STOCK_READY_FESTIVE_CLOSERS)]),
      repr(_ready_text))
check("ready-festive: tanpa harga/angka stok",
      "Rp" not in _ready_text and "Rp1.000" not in _ready_text,
      repr(_ready_text))
check("ready-festive: penutup berotasi per hari",
      b.format_stock_ready_broadcast([], ["GSuite Regular"],
                                     now=NOW + 86400).split("\n\n")[-1]
      != _ready_text.split("\n\n")[-1],
      repr(_ready_text.split("\n\n")[-1]))
_orig_ready_tpl = b.STOCK_READY_TEMPLATES
b.STOCK_READY_TEMPLATES = []
_fallback_text = b.format_stock_ready_broadcast([], ["GSuite Regular"],
                                                now=NOW)
check("ready-festive: jalur fallback lama tidak kena penutup meriah",
      not any(c in _fallback_text
              for c in b.STOCK_READY_FESTIVE_CLOSERS),
      repr(_fallback_text))
b.STOCK_READY_TEMPLATES = _orig_ready_tpl
check("ready-festive: teks khusus 1 Hari persis seperti disetujui",
      b.RESTOCK_1D_ABUNDANT_TEXT == (
          "⚡🎉 GSuite 1 Hari RESTOCK MELIMPAH! 🎉⚡\n\n"
          "✨ Stok 1 Hari sudah kembali banyak!\n"
          "🔥 Yang paling laris, biasanya cepat habis!\n"
          "⏰ Siapa cepat, dia dapat!\n\n"
          "✅ Akun jadi otomatis dalam hitungan menit\n"
          "✅ Bayar QRIS\n\n"
          "👉 Ketik /start dan order sekarang 🚀🎊"),
      repr(b.RESTOCK_1D_ABUNDANT_TEXT))
check("ready-festive: ambang melimpah 1 Hari = 300, debounce sendiri 6 jam",
      b.RESTOCK_1D_ABUNDANT_MIN == 300
      and b.RESTOCK_1D_BROADCAST_DEBOUNCE == 21600
      and b._LAST_RESTOCK_1D_BROADCAST_AT is not b._LAST_RESTOCK_BROADCAST_AT)

# 15. Broadcast khusus 1 Hari (Sendy 9 Des 2026 07:28 WIB). Broadcast
# dikirim di thread daemon, jadi beri jeda singkat sebelum memeriksa.
# 15a. Transisi eff 0 -> 350 saat 3/7 Hari masih 0: khusus jalan, umum diam.
reset_run()
set_prev(ALL_ZERO, raw_map=dict(ALL_ZERO))
set_products(ALL_ZERO, raw_map={"regular_1d": 500, "regular_3d": 0,
                                "regular_7d": 0, "hotmail": 0})
_products_now["regular_1d"] = prod("regular_1d", "Regular 1 Hari", 350, 500)
b.sync_stock_once()
time.sleep(0.2)
check("1d: eff 0->350 saat 3/7 Hari 0 -> khusus jalan, umum diam",
      one_d_calls == [1] and ready_calls == [],
      repr((one_d_calls, ready_calls)))
# 15b. Transisi yang sama tapi ketiga Regular bisa dibeli: umum jalan,
# khusus diam (tidak dobel).
reset_run()
set_prev(ALL_ZERO, raw_map=dict(ALL_ZERO))
set_products(ALL_OK)
b.sync_stock_once()
time.sleep(0.2)
check("1d: umum jalan -> khusus diam (tidak dobel)",
      ready_calls == [REGULAR_NAMES] and one_d_calls == [],
      repr((one_d_calls, ready_calls)))
# 15c. Di bawah ambang melimpah (0 -> 15): khusus diam.
reset_run()
set_prev(ALL_ZERO, raw_map=dict(ALL_ZERO))
set_products(ALL_ZERO, raw_map={"regular_1d": 500, "regular_3d": 0,
                                "regular_7d": 0, "hotmail": 0})
_products_now["regular_1d"] = prod("regular_1d", "Regular 1 Hari", 15, 500)
b.sync_stock_once()
time.sleep(0.2)
check("1d: eff 0->15 (di bawah 300) -> khusus diam",
      one_d_calls == [] and ready_calls == [],
      repr((one_d_calls, ready_calls)))
# 15d. Debounce: transisi kedua dalam 6 jam tidak kirim lagi.
reset_run()
set_prev(ALL_ZERO, raw_map=dict(ALL_ZERO))
set_products(ALL_ZERO, raw_map={"regular_1d": 500, "regular_3d": 0,
                                "regular_7d": 0, "hotmail": 0})
_products_now["regular_1d"] = prod("regular_1d", "Regular 1 Hari", 350, 500)
b.sync_stock_once()
time.sleep(0.2)
check("1d: debounce setup, pertama terkirim", one_d_calls == [1],
      repr(one_d_calls))
set_prev(ALL_ZERO, raw_map=dict(ALL_ZERO))
set_products(ALL_ZERO, raw_map={"regular_1d": 500, "regular_3d": 0,
                                "regular_7d": 0, "hotmail": 0})
_products_now["regular_1d"] = prod("regular_1d", "Regular 1 Hari", 350, 500)
b.sync_stock_once()
time.sleep(0.2)
check("1d: transisi kedua dalam 6 jam di-debounce",
      one_d_calls == [1], repr(one_d_calls))
b._LAST_RESTOCK_1D_BROADCAST_AT[0] = time.time() - 21601
set_prev(ALL_ZERO, raw_map=dict(ALL_ZERO))
set_products(ALL_ZERO, raw_map={"regular_1d": 500, "regular_3d": 0,
                                "regular_7d": 0, "hotmail": 0})
_products_now["regular_1d"] = prod("regular_1d", "Regular 1 Hari", 350, 500)
b.sync_stock_once()
time.sleep(0.2)
check("1d: kirim lagi sesudah 6 jam", one_d_calls == [1, 1],
      repr(one_d_calls))
# 15e. First sync: transisi melimpah tapi tidak kirim.
reset_run(first_sync=True)
set_prev(ALL_ZERO, raw_map=dict(ALL_ZERO))
set_products(ALL_ZERO, raw_map={"regular_1d": 500, "regular_3d": 0,
                                "regular_7d": 0, "hotmail": 0})
_products_now["regular_1d"] = prod("regular_1d", "Regular 1 Hari", 350, 500)
b.sync_stock_once()
time.sleep(0.2)
check("1d: first sync tidak kirim walau transisi melimpah",
      one_d_calls == [] and ready_calls == [],
      repr((one_d_calls, ready_calls)))

# 16. Stok 1 Hari sudah tinggi lalu tetap tinggi (bukan transisi): diam.
reset_run()
set_prev({"regular_1d": 350}, raw_map={"regular_1d": 500})
set_products(ALL_ZERO, raw_map={"regular_1d": 500, "regular_3d": 0,
                                "regular_7d": 0, "hotmail": 0})
_products_now["regular_1d"] = prod("regular_1d", "Regular 1 Hari", 350, 500)
b.sync_stock_once()
time.sleep(0.2)
check("1d: eff tetap 350 (bukan transisi) -> diam",
      one_d_calls == [], repr(one_d_calls))

# 17. Pending umum (Sendy 11 Des 2026 04:02 WIB): restock 10 Des 2026
# 23:08 WIB terjadi tapi di-debounce (baru 5 jam 24 mnt sejak broadcast
# 17:43 WIB) lalu hilang — pengguna tidak dapat kabar sampai pagi.
# 17a. Transisi saat debounce belum lewat: tidak kirim, tapi pending True.
reset_run()
b._LAST_RESTOCK_BROADCAST_AT[0] = time.time()
set_prev(ALL_ZERO, raw_map=dict(ALL_ZERO))
set_products(ALL_OK)
b.sync_stock_once()
check("pending: restock saat debounce -> tidak kirim tapi pending True",
      ready_calls == [] and b._PENDING_RESTOCK_BROADCAST[0] is True,
      repr((ready_calls, b._PENDING_RESTOCK_BROADCAST[0])))
check("pending: flag tersimpan ke file state",
      b._load_restock_broadcast_state().get("pending_general") is True,
      repr(b._load_restock_broadcast_state()))
# 17b. Putaran berikut tanpa transisi, debounce belum lewat: tetap diam.
set_prev(ALL_OK)
set_products(ALL_OK)
b.sync_stock_once()
check("pending: stok tetap ready, debounce belum lewat -> tetap diam",
      ready_calls == [] and b._PENDING_RESTOCK_BROADCAST[0] is True,
      repr(ready_calls))
# 17c. Debounce lewat, stok masih ready, tanpa transisi baru: TERKIRIM.
b._LAST_RESTOCK_BROADCAST_AT[0] = time.time() - 21601
set_prev(ALL_OK)
set_products(ALL_OK)
b.sync_stock_once()
time.sleep(0.2)
check("pending: debounce lewat + stok ready -> broadcast terkirim",
      ready_calls == [REGULAR_NAMES]
      and b._PENDING_RESTOCK_BROADCAST[0] is False,
      repr((ready_calls, b._PENDING_RESTOCK_BROADCAST[0])))
# 17d. Sesudah terkirim, putaran berikut diam (tidak spam tiap 3 menit).
set_prev(ALL_OK)
set_products(ALL_OK)
b.sync_stock_once()
check("pending: sesudah terkirim, putaran berikut diam",
      ready_calls == [REGULAR_NAMES], repr(ready_calls))

# 18. Tanpa masa habis sama sekali, tidak ada broadcast walau debounce
# sudah lewat berjam-jam (pending False = tidak ada kabar yang tertunda).
reset_run()
b._LAST_RESTOCK_BROADCAST_AT[0] = time.time() - 999999
set_prev(ALL_OK)
set_products(ALL_OK)
b.sync_stock_once()
check("pending: stok ready terus tanpa pernah habis -> tetap diam",
      ready_calls == [] and b._PENDING_RESTOCK_BROADCAST[0] is False,
      repr(ready_calls))

# 19. Transisi restock di first sync sesudah restart: tidak kirim
# langsung (aturan 29 Nov 2026), tapi pending True; putaran berikut
# (bukan first sync lagi) langsung terkirim begitu debounce lewat.
reset_run(first_sync=True)
set_prev(ALL_ZERO, raw_map=dict(ALL_ZERO))
set_products(ALL_OK)
b.sync_stock_once()
check("pending: first sync tidak kirim tapi pending True",
      ready_calls == [] and b._PENDING_RESTOCK_BROADCAST[0] is True,
      repr((ready_calls, b._PENDING_RESTOCK_BROADCAST[0])))
b._FIRST_SYNC = False
ready_calls.clear()
set_prev(ALL_OK)
set_products(ALL_OK)
b.sync_stock_once()
time.sleep(0.2)
check("pending: putaran kedua sesudah restart -> terkirim",
      ready_calls == [REGULAR_NAMES]
      and b._PENDING_RESTOCK_BROADCAST[0] is False,
      repr(ready_calls))

# 20. Pending khusus 1 Hari (10 Des 2026 17:04 WIB: transisi 1 Hari
# di-debounce lalu hilang).
# 20a. Transisi 0->350 saat debounce belum lewat: tidak kirim, pending True.
reset_run()
b._LAST_RESTOCK_1D_BROADCAST_AT[0] = time.time()
set_prev(ALL_ZERO, raw_map=dict(ALL_ZERO))
set_products(ALL_ZERO, raw_map={"regular_1d": 500, "regular_3d": 0,
                                "regular_7d": 0, "hotmail": 0})
_products_now["regular_1d"] = prod("regular_1d", "Regular 1 Hari", 350, 500)
b.sync_stock_once()
time.sleep(0.2)
check("pending-1d: transisi saat debounce -> tidak kirim tapi pending True",
      one_d_calls == [] and b._PENDING_RESTOCK_1D[0] is True,
      repr((one_d_calls, b._PENDING_RESTOCK_1D[0])))
# 20b. Debounce lewat, 1 Hari masih >= 300, tanpa transisi baru: TERKIRIM.
b._LAST_RESTOCK_1D_BROADCAST_AT[0] = time.time() - 21601
set_prev(ALL_ZERO, raw_map=dict(ALL_ZERO))
store["regular_1d"] = snap_entry("regular_1d", "Regular 1 Hari", 350, 500)
set_products(ALL_ZERO, raw_map={"regular_1d": 500, "regular_3d": 0,
                                "regular_7d": 0, "hotmail": 0})
_products_now["regular_1d"] = prod("regular_1d", "Regular 1 Hari", 350, 500)
b.sync_stock_once()
time.sleep(0.2)
check("pending-1d: debounce lewat + 1 Hari masih melimpah -> terkirim",
      one_d_calls == [1] and b._PENDING_RESTOCK_1D[0] is False,
      repr((one_d_calls, b._PENDING_RESTOCK_1D[0])))
# 20c. Broadcast umum yang jalan ikut membersihkan pending 1 Hari
# (pengguna sudah dikabari 1 Hari ready lewat broadcast umum).
reset_run()
b._PENDING_RESTOCK_1D[0] = True
set_prev(ALL_ZERO, raw_map=dict(ALL_ZERO))
set_products(ALL_OK)
b.sync_stock_once()
time.sleep(0.2)
check("pending-1d: broadcast umum jalan -> pending 1 Hari ikut bersih",
      ready_calls == [REGULAR_NAMES] and one_d_calls == []
      and b._PENDING_RESTOCK_1D[0] is False,
      repr((ready_calls, one_d_calls, b._PENDING_RESTOCK_1D[0])))

# 21. PO domain terkunci yang kering tidak menahan broadcast ready
# (anomali 15 Des 2026), PO domain otomatis tetap menahan.
b.DOMAIN_CAP_FILE = "/tmp/test_stock_broadcast_domain_caps.json"
b._DOMAIN_CAP_CACHE["at"] = 0
b._save_json(b.DOMAIN_CAP_FILE, {
    "regular_1d:priceinuk.com": {"n": 1, "at": int(time.time())}})
_po_pinned = [{"product": "regular_1d", "po_regular": True,
               "status": "preorder_waiting", "domain": "priceinuk.com",
               "quantity": 50}]
_po_auto = [{"product": "regular_1d", "po_regular": True,
             "status": "preorder_waiting", "domain": "otomatis",
             "quantity": 50}]
# Perawatan 24 Des 2026: PO domain kering juga tidak lagi memaksa
# pembeli baru jadi Pre-Order (dulu _po_ahead_pids tetap menahan,
# semua order baru 23 Des jadi PO padahal stok melimpah).
check("PO domain kering tidak menahan broadcast",
      b._po_broadcast_blocking_pids(_po_pinned) == set()
      and b._po_ahead_pids(_po_pinned) == set())
check("PO domain otomatis tetap menahan broadcast",
      b._po_broadcast_blocking_pids(_po_auto) == {"regular_1d"})

# 22. Antrean PO semata tidak menandai pending baru (analisa 20 Des
# 2026): stok terus melimpah, broadcast restock baru terkirim, lalu PO
# singkat muncul dan selesai. Dulu pending ter-arm lagi sehingga
# broadcast restock berulang tiap 6 jam tanpa restock baru.
_orig_blocking = b._po_broadcast_blocking_pids
reset_run()
b._LAST_RESTOCK_BROADCAST_AT[0] = time.time() - 999999
b._po_broadcast_blocking_pids = lambda orders=None: {"regular_1d"}
set_prev(ALL_OK)
set_products(ALL_OK)
b.sync_stock_once()
check("pending: PO singkat saat stok melimpah -> pending tetap False",
      ready_calls == [] and b._PENDING_RESTOCK_BROADCAST[0] is False,
      repr((ready_calls, b._PENDING_RESTOCK_BROADCAST[0])))
# Pending lama dari masa stok tipis tetap bertahan selama PO menahan,
# lalu terkirim begitu antrean bersih dan debounce lewat.
b._PENDING_RESTOCK_BROADCAST[0] = True
set_prev(ALL_OK)
set_products(ALL_OK)
b.sync_stock_once()
check("pending: pending lama bertahan selama PO menahan",
      ready_calls == [] and b._PENDING_RESTOCK_BROADCAST[0] is True,
      repr((ready_calls, b._PENDING_RESTOCK_BROADCAST[0])))
b._po_broadcast_blocking_pids = lambda orders=None: set()
set_prev(ALL_OK)
set_products(ALL_OK)
b.sync_stock_once()
time.sleep(0.2)
check("pending: antrean bersih -> pending lama terkirim",
      ready_calls == [REGULAR_NAMES]
      and b._PENDING_RESTOCK_BROADCAST[0] is False,
      repr((ready_calls, b._PENDING_RESTOCK_BROADCAST[0])))
b._po_broadcast_blocking_pids = _orig_blocking

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
