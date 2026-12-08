"""Tests for the new Regular order screen design (Sendy 5 Des 2026,
approved 13:03 WIB): transparent title rows above each group, Bayar
ONE full green row with the dynamic Total Produk, Kembali ONE full
transparent row below it, no red anywhere on this screen.
TIPE OTOMATIS (Sendy 6 Des 2026, approved 01:43 WIB): the TIPE group
now has TWO rows — "✓ Otomatis" full-width on top (default selected),
"Urut | Random" below it. Bayar/Kembali shift one row down.
Mock-based, no RDP, no network, no Telegram. Run:
python3 test_order_screen_design.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

# Audit mendalam kedua 7 Des 2026: pin file data ke /tmp supaya
# tes tidak pernah membaca/menulis data live (PRICE_TIER_FILE
# dibaca fungsi asli, REFERRALS_FILE ditulis kupon_aktif saat
# menemukan kupon kedaluwarsa).
_PIN_TIER = "/tmp/test_order_screen_design_tier.json"
_PIN_REF = "/tmp/test_order_screen_design_referrals.json"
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
    (PASS if cond else FAIL).append(name)
    print("%s %s %s" % ("PASS" if cond else "FAIL", name, extra))


NEW = 111111
OLD = 222222

CATALOG = [
    {"id": "regular_1d", "name": "Regular 1 Hari", "stock": 100, "raw_stock": 100,
     "available": True, "price_per_account": 150},
    {"id": "regular_3d", "name": "Regular 3 Hari", "stock": 100, "raw_stock": 100,
     "available": True, "price_per_account": 350},
    {"id": "regular_7d", "name": "Regular 7 Hari", "stock": 100, "raw_stock": 100,
     "available": True, "price_per_account": 550},
    {"id": "hotmail", "name": "Hotmail", "stock": 100, "raw_stock": 100,
     "available": True, "price_per_account": 800},
    {"id": "gxp_gpy", "name": "GSuite X Payment GPY", "stock": None,
     "raw_stock": None, "available": True, "price_per_account": 1000},
]

sent = []
edits = []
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
    b.load_orders = lambda: [{"buyer_chat_id": OLD, "status": "done"}]
    b.get_products = lambda force=False: [dict(p) for p in CATALOG]
    b.get_prefs = lambda chat_id: {}
    b.get_state = fake_get_state
    b.set_state = fake_set_state
    b.clear_state = lambda chat_id: state_store.pop(str(chat_id), None)
    b.is_paused = lambda product_id: False
    b.send_message = lambda cid, text, reply_markup=None, parse_mode=None: (
        sent.append((cid, text, reply_markup)) or {"ok": True})
    b.edit_nav = lambda cid, message, text, reply_markup=None, parse_mode=None, **kw: (
        edits.append((cid, text, reply_markup)) or {"ok": True})
    b.tg_call = lambda method, body=None: {"ok": True}
    b.track_user = lambda *a, **k: None


def rows_of_last_edit():
    kb = edits[-1][2] or {}
    return [[(btn.get("text"), btn.get("callback_data"), btn.get("style"))
             for btn in row]
            for row in kb.get("inline_keyboard") or []]


def flat_last_edit():
    return [btn for row in rows_of_last_edit() for btn in row]


# ---------- 1. baris keyboard lengkap, urutan persis yang disetujui ----------
install_stubs()
b.show_gsuite_order(OLD, qty=20, dur="1")
rows = rows_of_last_edit()
# 9 Des 2026: baris "📦 Paket Coba" (bundel) disisipkan di antara
# Urut|Random dan Bayar; Bayar/Kembali geser satu baris ke bawah.
check("O1 urutan baris: judul JUMLAH, jumlah 2 baris, judul DURASI, "
      "durasi, judul TIPE, Otomatis, Urut|Random, Paket Coba, Bayar, Kembali",
      [r[0][0] for r in rows] == [
          "📦 ── JUMLAH ──", "✓ 20pcs", "200pcs", "⏱ ── DURASI ──",
          "✓ 1 Hari", "🔀 ── TIPE ──", "✓ Otomatis", "Urut",
          "📦 Paket Coba (30 akun, hemat 10%)",
          "✦ Bayar • Rp4.400", "« Kembali"],
      repr(rows))
check("O2 jumlah: 2 baris x 3 tombol (20/50/100, 200/300/500)",
      [t for t, _, _ in rows[1]] == ["✓ 20pcs", "50pcs", "100pcs"]
      and [t for t, _, _ in rows[2]] == ["200pcs", "300pcs", "500pcs"],
      repr(rows[1:3]))
check("O3 durasi: 1 baris x 3 tombol",
      [t for t, _, _ in rows[4]] == ["✓ 1 Hari", "3 Hari", "7 Hari"],
      repr(rows[4]))
check("O4 tipe: Otomatis 1 baris penuh di atas, Urut|Random 1 baris di bawah",
      [t for t, _, _ in rows[6]] == ["✓ Otomatis"]
      and [t for t, _, _ in rows[7]] == ["Urut", "Random"],
      repr(rows[6:8]))

# ---------- 2. judul transparan, Bayar hijau penuh, Kembali transparan ----------
check("O5 judul kelompok transparan (tanpa style), callback noop",
      all(btn[2] is None and btn[1] == "noop"
          for r in (rows[0], rows[3], rows[5]) for btn in r),
      repr([rows[0], rows[3], rows[5]]))
check("O6 Bayar SATU BARIS PENUH sendiri, hijau, label total dinamis",
      len(rows[9]) == 1 and rows[9][0] == ("✦ Bayar • Rp4.400", "bayar", "success"),
      repr(rows[9]))
check("O7 Kembali SATU BARIS PENUH sendiri di bawah Bayar, transparan",
      len(rows[10]) == 1 and rows[10][0] == ("« Kembali", "order", None),
      repr(rows[10]))
check("O8 merah TIDAK dipakai di layar ini",
      all(btn[2] != "danger" for btn in flat_last_edit()),
      repr(flat_last_edit()))
check("O9 yang dipilih hijau ✓, yang lain biru",
      all(btn[2] == "success" for btn in flat_last_edit()
          if btn[0].startswith("✓"))
      and all(btn[2] == "primary" for btn in flat_last_edit()
              if not btn[0].startswith("✓") and btn[2] is not None
              and btn[1] != "bayar"),
      repr(flat_last_edit()))

# ---------- 3. total Bayar dinamis ikut jumlah + durasi ----------
install_stubs()
b.show_gsuite_order(OLD, qty=50, dur="7")
check("O10 Bayar 50pcs 7 Hari = Rp39.000 (Promo Setia)",
      rows_of_last_edit()[9][0][0] == "✦ Bayar • Rp39.000",
      repr(rows_of_last_edit()[9]))
install_stubs()
b.show_gsuite_order(OLD, qty=20, dur="3")
check("O11 Bayar 20pcs 3 Hari = Rp10.000 (Promo Setia)",
      rows_of_last_edit()[9][0][0] == "✦ Bayar • Rp10.000",
      repr(rows_of_last_edit()[9]))
install_stubs()
b.load_orders = lambda: []  # pengguna baru -> promo 10 pcs Rp230
b.show_gsuite_order(NEW, qty=10, dur="1")
check("O12 Bayar promo 10pcs 1 Hari pengguna baru = Rp2.300",
      rows_of_last_edit()[10][0][0] == "✦ Bayar • Rp2.300",
      repr(rows_of_last_edit()[10]))
check("O12b tombol voucher tampil untuk pengguna baru (baris sebelum Bayar, setelah bundel)",
      rows_of_last_edit()[9][0][1] == "voucher:enter",
      repr(rows_of_last_edit()[9]))

# ---------- 4. judul noop tidak mengubah apa pun saat diketuk ----------
install_stubs()
b.show_gsuite_order(OLD, qty=20, dur="1")
n_edits = len(edits)
n_sent = len(sent)
b.handle_callback({"id": "q1", "data": "noop",
                   "message": {"message_id": 5, "chat": {"id": OLD}},
                   "from": {"username": "olduser"}})
check("O13 ketuk judul (noop): layar tidak berubah, tidak ada pesan baru",
      len(edits) == n_edits and len(sent) == n_sent)

# ---------- 5. caption ringkasan tidak berubah ----------
install_stubs()
b.show_gsuite_order(OLD, qty=20, dur="1")
check("O14 ringkasan + harga + peringatan stok tetap seperti biasa",
      "Jumlah: 20 pcs" in edits[-1][1]
      and "Total Produk: Rp4.400" in edits[-1][1]
      and "Harga Satuan: Rp220" in edits[-1][1],
      edits[-1][1][:300])

print("%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
