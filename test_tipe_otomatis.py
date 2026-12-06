"""Tests for Tipe Otomatis (Sendy, 6 Des 2026, disetujui 01:43 WIB:
" Nah itu bagus, simpel dan gak bikin pembeli bingung"). Mock-based,
no RDP, no network, no Telegram. Run: python3 test_tipe_otomatis.py

Spec:
- Bagian TIPE tetap 3 pilihan: Otomatis paling atas + DEFAULT (hijau
  terpilih), Urut dan Random di bawahnya.
- Otomatis = bot pilih tipe yang stoknya ready. Utamakan Urut, kalau
  habis pindah sendiri ke Random (dan sebaliknya). Order memakai tipe
  hasil pilihan itu (bukan "otomatis" ke supplier).
- Kalau tipe yang dipakai habis: peringatan panjang lama DIHAPUS, yang
  tampil SATU baris pendek tebal-miring (kalimat persis Sendy) — di
  ringkasan order DAN sebagai isi pesan bawah yang terpisah:
  "Akun Berurutan sedang habis, pindah ke Akun Random." /
  "Akun Random sedang habis, pindah ke Akun Berurutan."
  Tanpa angka stok, tanpa sebut durasi lain, tanpa suruhan cek /stok.
- Aturan yang sama kalau pembeli pilih manual Urut/Random dan tipe itu
  habis: langsung pindah ke satunya dengan baris yang sama.
- Kalau KEDUA tipe habis: tampil Habis + Pre-Order (bukan pindah).
- Jarak: kalau baris promo DAN baris pindah sama-sama tampil, ada SATU
  baris kosong di antara keduanya. Kalau hanya baris pindah (tanpa
  promo), tidak perlu baris kosong tambahan.
- Default tipe baru: Otomatis. Draft lama urut/random tetap dihormati.
- YouTube B (dur 35) tidak punya pilihan tipe: tanpa baris Otomatis,
  default tetap Urut.
"""
import os
import sys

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


NEW = 111111
OLD = 222222

LINE_URUT_OUT = ("<b><i>Akun Berurutan sedang habis, pindah ke Akun Random.</i></b>")
LINE_ACAK_OUT = ("<b><i>Akun Random sedang habis, pindah ke Akun Berurutan.</i></b>")

CATALOG = [
    {"id": "regular_1d", "name": "Regular 1 Hari", "stock": 100,
     "raw_stock": 100, "available": True, "price_per_account": 150},
    {"id": "regular_3d", "name": "Regular 3 Hari", "stock": 100,
     "raw_stock": 100, "available": True, "price_per_account": 350},
    {"id": "regular_7d", "name": "Regular 7 Hari", "stock": 100,
     "raw_stock": 100, "available": True, "price_per_account": 550},
    {"id": "youtube_b_35d", "name": "YouTube B 35 Hari", "stock": 100,
     "raw_stock": 100, "available": True, "price_per_account": 2000},
]

# ---------- stubs ----------
sent = []
edits = []
state_store = {}
orders_now = []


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
    global orders_now
    orders_now = [dict(o) for o in (orders or [])]
    state_store.clear()
    sent.clear()
    edits.clear()
    b.load_orders = lambda: [dict(o) for o in orders_now]
    b.save_one_order = lambda o: None
    b.get_products = lambda force=False: [dict(p) for p in CATALOG]
    b.get_prefs = lambda chat_id: {}
    b.get_state = fake_get_state
    b.set_state = fake_set_state
    b.clear_state = lambda chat_id: state_store.pop(str(chat_id), None)
    b.is_paused = lambda product_id: False
    b.load_balance_snapshot = lambda: 1000000
    b.send_message = lambda cid, text, reply_markup=None, parse_mode=None: (
        sent.append((cid, text)) or {"ok": True})
    b.edit_nav = lambda cid, message, text, reply_markup=None, parse_mode=None, **kw: (
        edits.append((cid, text, reply_markup)) or {"ok": True})
    b.tg_call = lambda method, body=None: {"ok": True}
    b.track_user = lambda *a, **k: None


def rows_of_last_edit():
    kb = edits[-1][2] or {}
    return [[(btn.get("text"), btn.get("callback_data"), btn.get("style"))
             for btn in row]
            for row in kb.get("inline_keyboard") or []]


def summary_of_last_edit():
    return edits[-1][1]


# Ceiling file sementara (jangan sentuh data asli).
TMP_CEIL = "/tmp/test_tipe_otomatis_ceiling.json"
if os.path.exists(TMP_CEIL):
    os.remove(TMP_CEIL)
_ORIG_CEIL = b.STOCK_CEILING_FILE
b.STOCK_CEILING_FILE = TMP_CEIL


def reset_ceiling():
    if os.path.exists(TMP_CEIL):
        os.remove(TMP_CEIL)
    b._STOCK_CEILING_CACHE["at"] = 0


def _prod1d():
    return {"id": "regular_1d", "raw_stock": 100, "price_per_account": 150,
            "available": True}


# ---------- 1. default = Otomatis ----------
check("T0 DEFAULT_PREFS tipe = otomatis",
      b.DEFAULT_PREFS.get("tipe") == "otomatis")
reset_ceiling()
install_stubs([])
b.show_gsuite_order(NEW, qty=20, dur="1")
rows = rows_of_last_edit()
check("T1 Otomatis tampil paling atas + default terpilih (hijau ✓)",
      rows[6] == [("✓ Otomatis", "otipe:otomatis", "success")],
      repr(rows[6:8]))
check("T2 Urut|Random tetap di bawah Otomatis",
      [t for t, _, _ in rows[7]] == ["Urut", "Random"],
      repr(rows[7]))
check("T3 ringkasan: Tipe Urut (otomatis) saat keduanya ready",
      "Tipe: Urut (otomatis)" in summary_of_last_edit(),
      summary_of_last_edit()[:400])
check("T4 ringkasan: ada catatan Otomatis (bot pakai tipe yang stoknya ready)",
      "Otomatis: bot pakai tipe yang stoknya ready." in summary_of_last_edit())

# ---------- 2. Otomatis pilih Urut saat keduanya ready ----------
reset_ceiling()
check("T5 _resolve_tipe otomatis, keduanya ready -> Urut, tanpa pindah",
      b._resolve_tipe(_prod1d(), 20, "otomatis") == ("urut", None))
check("T6 _resolve_tipe manual urut, keduanya ready -> Urut, tanpa pindah",
      b._resolve_tipe(_prod1d(), 20, "urut") == ("urut", None))
check("T7 _resolve_tipe manual acak, keduanya ready -> Random, tanpa pindah",
      b._resolve_tipe(_prod1d(), 20, "acak") == ("acak", None))
check("T8 tanpa pindah -> tidak ada baris switch",
      b._tipe_switch_line(None) is None)

# ---------- 3. Otomatis pindah saat satu tipe habis ----------
reset_ceiling()
b.record_stock_ceiling("regular_1d", 0, "urut")
b.record_stock_ceiling("regular_1d", 27, "acak")
check("T9 otomatis, Urut habis -> pindah ke Random",
      b._resolve_tipe(_prod1d(), 10, "otomatis") == ("acak", "urut"))
check("T10 baris pindah urut->acak persis kalimat Sendy, tebal-miring",
      b._tipe_switch_line("urut") == LINE_URUT_OUT)
reset_ceiling()
b.record_stock_ceiling("regular_1d", 27, "urut")
b.record_stock_ceiling("regular_1d", 0, "acak")
check("T11 otomatis, Random habis tapi Urut ada -> langsung Urut, tanpa pindah",
      b._resolve_tipe(_prod1d(), 10, "otomatis") == ("urut", None),
      "got %r" % (b._resolve_tipe(_prod1d(), 10, "otomatis"),))
check("T12 baris pindah acak->urut persis kalimat Sendy, tebal-miring",
      b._tipe_switch_line("acak") == LINE_ACAK_OUT)

# ---------- 4. pilih manual tipe yang habis -> pindah dengan baris sama ----------
reset_ceiling()
b.record_stock_ceiling("regular_1d", 0, "urut")
b.record_stock_ceiling("regular_1d", 27, "acak")
check("T13 manual Urut yang habis -> pindah ke Random",
      b._resolve_tipe(_prod1d(), 10, "urut") == ("acak", "urut"))
reset_ceiling()
b.record_stock_ceiling("regular_1d", 27, "urut")
b.record_stock_ceiling("regular_1d", 0, "acak")
check("T14 manual Random yang habis -> pindah ke Urut",
      b._resolve_tipe(_prod1d(), 10, "acak") == ("urut", "acak"))

# ---------- 5. ringkasan + pesan bawah saat Urut habis ----------
reset_ceiling()
b.record_stock_ceiling("regular_1d", 0, "urut")
b.record_stock_ceiling("regular_1d", 27, "acak")
install_stubs([])
b.show_gsuite_order(NEW, qty=20, dur="1")
_txt = summary_of_last_edit()
check("T15 ringkasan Urut habis: Tipe Random (otomatis)",
      "Tipe: Random (otomatis)" in _txt, _txt[:400])
check("T16 ringkasan Urut habis: baris pindah tebal-miring ada",
      LINE_URUT_OUT in _txt, _txt[:600])
check("T17 ringkasan Urut habis: tanpa angka stok, tanpa durasi lain, tanpa /stok",
      "stok 0" not in _txt and "3 Hari masih ada" not in _txt
      and "7 Hari masih ada" not in _txt and "/stok" not in _txt
      and "minimum order" not in _txt.lower())
# Pesan bawah (preview 3): isi persis baris pendek, tanpa tambahan.
reset_ceiling()
b.record_stock_ceiling("regular_1d", 0, "urut")
b.record_stock_ceiling("regular_1d", 27, "acak")
install_stubs([])
_o = {"order_id": "GSB-T1", "buyer_chat_id": NEW, "status": "awaiting_admin",
      "tipe_switch_noted": False}
orders_now.append(dict(_o))
check("T18 pesan bawah urut->acak: isi PERSIS baris pendek",
      b._send_tipe_switch_line(NEW, _o, "urut") is True
      and sent[-1][1] == LINE_URUT_OUT, repr(sent))
check("T19 pesan bawah urut->acak: tanpa angka stok/durasi lain//stok",
      sent and not any(c.isdigit() for c in sent[-1][1])
      and "3 Hari" not in sent[-1][1] and "7 Hari" not in sent[-1][1]
      and "/stok" not in sent[-1][1])
reset_ceiling()
b.record_stock_ceiling("regular_1d", 27, "urut")
b.record_stock_ceiling("regular_1d", 0, "acak")
install_stubs([])
_o2 = {"order_id": "GSB-T2", "buyer_chat_id": NEW, "status": "awaiting_admin",
       "tipe_switch_noted": False}
orders_now.append(dict(_o2))
check("T20 pesan bawah acak->urut: isi PERSIS baris pendek",
      b._send_tipe_switch_line(NEW, _o2, "acak") is True
      and sent[-1][1] == LINE_ACAK_OUT, repr(sent))

# ---------- 6. jarak promo -> baris kosong -> baris pindah ----------
reset_ceiling()
b.record_stock_ceiling("regular_1d", 0, "urut")
b.record_stock_ceiling("regular_1d", 27, "acak")
install_stubs([])  # pengguna baru -> promo 10 pcs tampil
b.show_gsuite_order(NEW, qty=10, dur="1")
_lines = summary_of_last_edit().split("\n")
_promo_i = next(i for i, l in enumerate(_lines) if b.PROMO10_LINE in l)
_switch_i = next(i for i, l in enumerate(_lines) if LINE_URUT_OUT in l)
check("T21 promo + pindah: promo, SATU baris kosong, lalu baris pindah",
      _switch_i == _promo_i + 2 and _lines[_promo_i + 1] == "",
      repr(_lines[_promo_i:_switch_i + 1]))
# Tanpa promo (qty 20 / pengguna lama): tidak ada baris kosong tambahan.
reset_ceiling()
b.record_stock_ceiling("regular_1d", 0, "urut")
b.record_stock_ceiling("regular_1d", 27, "acak")
install_stubs([{"order_id": "GSB-DONE", "status": "done",
                "buyer_chat_id": OLD}])
b.show_gsuite_order(OLD, qty=20, dur="1")
_lines = summary_of_last_edit().split("\n")
_switch_i = next(i for i, l in enumerate(_lines) if LINE_URUT_OUT in l)
check("T22 tanpa promo: baris pindah tampil tanpa baris kosong sebelumya",
      b.PROMO10_LINE not in summary_of_last_edit()
      and _lines[_switch_i - 1] != "",
      repr(_lines[max(0, _switch_i - 2):_switch_i + 1]))

# ---------- 7. kedua tipe habis -> Habis + Pre-Order (bukan pindah) ----------
reset_ceiling()
b.record_stock_ceiling("regular_1d", 0, "urut")
b.record_stock_ceiling("regular_1d", 0, "acak")
check("T23 kedua tipe habis -> _resolve_tipe None (bukan pindah)",
      b._resolve_tipe(_prod1d(), 10, "otomatis") == (None, None))
install_stubs([])
b.show_gsuite_order(NEW, qty=10, dur="1")
_btns = [(t, cb) for row in rows_of_last_edit() for (t, cb, _) in row]
check("T24 kedua tipe habis -> tombol Pre-Order (bukan Bayar)",
      any(cb == "po_bayar" for _, cb in _btns)
      and not any(cb == "bayar" for _, cb in _btns), repr(_btns))
check("T25 kedua tipe habis -> TIDAK ada baris pindah di ringkasan",
      LINE_URUT_OUT not in summary_of_last_edit()
      and LINE_ACAK_OUT not in summary_of_last_edit())
check("T26 kedua tipe habis -> ada peringatan PO di ringkasan",
      "Pre-Order: bayar dulu" in summary_of_last_edit())

# ---------- 8. harga/jumlah/durasi tidak berubah ----------
reset_ceiling()
install_stubs([])
b.show_gsuite_order(OLD, qty=50, dur="7")
check("T27 harga 50pcs 7 Hari tetap Rp43.500",
      "Total Produk: Rp43.500" in summary_of_last_edit()
      and "✦ Bayar • Rp43.500" in [t for row in rows_of_last_edit()
                                   for (t, _, _) in row])
install_stubs([])
b.show_gsuite_order(NEW, qty=10, dur="1")
check("T28 harga promo 10pcs 1 Hari pengguna baru tetap Rp1.900",
      "Total Produk: Rp1.900" in summary_of_last_edit())
reset_ceiling()
install_stubs([])
b.show_gsuite_order(OLD, qty=20, dur="3")
check("T29b 20pcs 3 Hari = Rp11.200, durasi 3 hari",
      "Total Produk: Rp11.200" in summary_of_last_edit()
      and "Durasi: 3 hari" in summary_of_last_edit())

# ---------- 9. peringatan panjang lama hilang di mana-mana ----------
_SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "gsuite_bot.py"), encoding="utf-8").read()
check("T30 _tipe_shortage_text sudah dihapus",
      not hasattr(b, "_tipe_shortage_text"))
check("T31 teks lama 'Sama bagusnya' tidak ada di kode",
      "Sama bagusnya" not in _SRC)
check("T32 teks lama 'coba tipe RANDOM' tidak ada di kode",
      "coba tipe RANDOM" not in _SRC)
check("T33 teks lama 'Coba paket lain' tidak ada di kode",
      "Coba paket lain" not in _SRC)
check("T34 frasa 'stok live' tidak ada di teks ke pembeli (pindah/PO/popup)",
      "stok live" not in LINE_URUT_OUT and "stok live" not in LINE_ACAK_OUT
      and "stok live" not in b.PO_SUMMARY_NOTE
      and "stok live" not in b.MAINTENANCE_POPUP_TEXT)

# ---------- 10. YouTube B: tanpa Otomatis, default Urut ----------
reset_ceiling()
install_stubs([])
b.show_gsuite_order(NEW, qty=20, dur="35")
rows = rows_of_last_edit()
_flat = [(t, cb) for row in rows for (t, cb, _) in row]
check("T35 YouTube B: TIDAK ada tombol Otomatis",
      not any(cb == "otipe:otomatis" for _, cb in _flat), repr(_flat))
check("T36 YouTube B: baris TIPE hanya Urut|Random (Urut terpilih, tanpa Otomatis)",
      [t for t, _, _ in rows[7]] == ["✓ Urut", "Random"], repr(rows[7]))
_tipe_line = next(l for l in summary_of_last_edit().split("\n")
                  if "Tipe:" in l)
check("T37 YouTube B: baris Tipe di ringkasan = Urut (tanpa '(otomatis)')",
      _tipe_line.strip() == "├ Tipe: Urut", _tipe_line)

# ---------- 11. draft lama urut/random tetap dihormati ----------
# (show_gsuite_order tanpa argumen membaca draft; pemanggil nyata
# — oq:/odur:/oview7: — meneruskan tipe draft secara eksplisit.)
reset_ceiling()
install_stubs([])
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "dur": "1", "tipe": "acak"}}
b.show_gsuite_order(NEW)
rows = rows_of_last_edit()
check("T38 draft lama acak: Random tetap terpilih, Otomatis tidak",
      rows[6] == [("Otomatis", "otipe:otomatis", "primary")]
      and [t for t, _, _ in rows[7]] == ["Urut", "✓ Random"],
      repr(rows[6:8]))
_tipe_line = next(l for l in summary_of_last_edit().split("\n")
                  if "Tipe:" in l)
check("T39 draft lama acak: baris Tipe = Random (tanpa '(otomatis)')",
      _tipe_line.strip() == "├ Tipe: Random", _tipe_line)

if os.path.exists(TMP_CEIL):
    os.remove(TMP_CEIL)
b.STOCK_CEILING_FILE = _ORIG_CEIL
b._STOCK_CEILING_CACHE["at"] = 0

print("%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
