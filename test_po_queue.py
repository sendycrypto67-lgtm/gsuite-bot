"""Tests for Layar Antrian Pre-Order (Sendy, 6 Des 2026 02:00 WIB,
disetujui 02:02 WIB "Ya, pasang seperti ini", meniru layar MM
"ANTRIAN PRE-ORDER"). Mock-based, no RDP, no network, no Telegram.
Run: python3 test_po_queue.py

Spec:
- Layar "ANTRIAN PO": "PO GSuite: N antrian" (N = preorder_waiting +
  po_regular=True) dan "PO GSuite X Pay: M antrian" (M = GXP
  preorder_waiting). Angka dihitung LIVE dari orders.json saat layar
  dibuka (angka 7/0 di preview hanya contoh).
- Tombol: "Antri PO GSuite (N)", "Antri PO GSuite X Pay (M)",
  "<< Kembali" (balik ke menu Daftar Pre-Order).
- Detail tiap kategori:
  * PEMBELI: hanya PO MILIKNYA SENDIRI: produk/durasi/tipe/jumlah +
    posisi FIFO ("Antrian ke-3 dari 7") + lama menunggu. Kalau tidak
    punya: "Kamu tidak punya antrian di sini." + tombol ke Pre-Order.
    PRIVASI: pembeli TIDAK BOLEH melihat order pembeli lain.
  * ADMIN (Sendy): SEMUA PO menunggu di kategori itu: pembeli
    (tautan tg://user), produk, jumlah, lama menunggu, posisi.
    Kalau panjang, dipecah per ~3500 karakter.
  * Urutan antrean = FIFO per produk+tipe (Regular) / per produk (GXP).
- Pintu masuk: tombol "Antri Pre-Order" di menu Daftar Pre-Order DAN
  di pesan antrean PO sesudah bayar.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

# Audit mendalam kedua 7 Des 2026: pin file data ke /tmp supaya
# tes tidak pernah membaca/menulis data live (PRICE_TIER_FILE
# dibaca fungsi asli, REFERRALS_FILE ditulis kupon_aktif saat
# menemukan kupon kedaluwarsa).
_PIN_TIER = "/tmp/test_po_queue_tier.json"
_PIN_REF = "/tmp/test_po_queue_referrals.json"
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


BUYER_A = 111111
BUYER_B = 222222
ADMIN = b.ADMIN_CHAT_ID
NOW = int(time.time())

# ---------- stubs ----------
sent = []
edits = []
orders_now = []


def install_stubs(orders):
    global orders_now
    orders_now = [dict(o) for o in orders]
    sent.clear()
    edits.clear()
    b.load_orders = lambda: [dict(o) for o in orders_now]
    b.save_one_order = lambda o: None
    b.send_message = lambda cid, text, reply_markup=None, parse_mode=None: (
        sent.append((cid, text, reply_markup)) or {"ok": True})
    b.edit_nav = lambda cid, message, text, reply_markup=None, parse_mode=None, **kw: (
        edits.append((cid, text, reply_markup)) or {"ok": True})
    b.tg_call = lambda method, body=None: {"ok": True}
    b.track_user = lambda *a, **k: None


def buttons_of_last_edit():
    kb = edits[-1][2] or {}
    out = []
    for row in kb.get("inline_keyboard") or []:
        for btn in row:
            out.append((btn.get("text"), btn.get("callback_data")))
    return out


def all_texts():
    """Semua teks yang tampil (edit terakhir + semua pesan terkirim)."""
    out = [edits[-1][1]] if edits else []
    out += [t for _, t, _ in sent]
    return out


def po_reg(oid, chat_id, username, product="regular_1d", qty=10,
           tipe="acak", created_at=1000, status="preorder_waiting"):
    pname = {"regular_1d": "Regular 1 Hari", "regular_3d": "Regular 3 Hari",
             "regular_7d": "Regular 7 Hari"}.get(product, "Regular")
    return {"order_id": oid, "buyer_chat_id": chat_id,
            "buyer_username": username, "product": product,
            "product_name": pname, "quantity": qty, "modal_total": 150 * qty,
            "tipe": tipe, "status": status, "created_at": created_at,
            "po_regular": True, "is_po": True}


def po_gxp(oid, chat_id, username, qty=20, created_at=1000,
           status="preorder_waiting"):
    return {"order_id": oid, "buyer_chat_id": chat_id,
            "buyer_username": username, "product": "gxp_gpy",
            "product_name": "GSuite X Payment GPY", "quantity": qty,
            "modal_total": 1000 * qty, "tipe": "urut", "status": status,
            "created_at": created_at}


# ---------- 1. jumlah per kategori benar ----------
install_stubs([
    po_reg("GSB-Q1", BUYER_A, "alice", created_at=1000),
    po_reg("GSB-Q2", BUYER_B, "bob", created_at=2000),
    po_reg("GSB-Q3", BUYER_A, "alice", product="regular_3d", qty=20,
           tipe="urut", created_at=3000),
    po_gxp("GSB-Q4", BUYER_A, "alice", created_at=1500),
    po_gxp("GSB-Q5", BUYER_B, "bob", created_at=2500),
    po_reg("GSB-Q6", BUYER_A, "alice", created_at=4000, status="done"),
    po_gxp("GSB-Q7", BUYER_B, "bob", created_at=5000, status="cancelled"),
])
check("Q1 hitung antrean: Regular 3 (done tidak dihitung), GXP 2",
      b._po_queue_counts() == (3, 2),
      repr(b._po_queue_counts()))
b.show_po_queue(BUYER_A)
_txt = edits[-1][1]
_btns = buttons_of_last_edit()
check("Q2 layar antrean: judul + jumlah live per kategori",
      "ANTRIAN PO" in _txt
      and "PO GSuite: 3 antrian" in _txt
      and "PO GSuite X Pay: 2 antrian" in _txt
      and "Pilih antrian yang mau dicek" in _txt, _txt)
check("Q3 layar antrean: tombol cek tiap kategori + Kembali",
      ("⏳ Antrian PO GSuite (3)", "po_queue:regular") in _btns
      and ("⏳ Antrian PO GSuite X Pay (2)", "po_queue:gxp") in _btns
      and ("<< Kembali", "preorder_list") in _btns,
      repr(_btns))

# ---------- 2. pembeli hanya lihat PO sendiri ----------
install_stubs([
    po_reg("GSB-Q1", BUYER_A, "alice", created_at=1000),
    po_reg("GSB-Q2", BUYER_B, "bob", created_at=2000),
])
b.show_po_queue_detail(BUYER_A, "regular")
_txt = edits[-1][1]
check("Q4 pembeli A lihat PO sendiri (GSB-Q1, posisi 1 dari 2)",
      "Antrian ke-1 dari 2" in _txt
      and "Regular 1 Hari - 10 akun (Random)" in _txt, _txt)
check("Q5 pembeli A TIDAK lihat PO pembeli B (tanpa nama/ID/jumlah B)",
      "bob" not in _txt and "GSB-Q2" not in _txt
      and "Antrian ke-2 dari 2" not in _txt, _txt)
check("Q6 detail pembeli: ada lama menunggu",
      "menunggu" in _txt, _txt)
# Pembeli B sebaliknya.
install_stubs([
    po_reg("GSB-Q1", BUYER_A, "alice", created_at=1000),
    po_reg("GSB-Q2", BUYER_B, "bob", created_at=2000),
])
b.show_po_queue_detail(BUYER_B, "regular")
_txt = edits[-1][1]
check("Q7 pembeli B lihat PO sendiri (posisi 2 dari 2), tanpa PO A",
      "Antrian ke-2 dari 2" in _txt
      and "alice" not in _txt and "GSB-Q1" not in _txt, _txt)

# ---------- 3. admin lihat semua ----------
install_stubs([
    po_reg("GSB-Q1", BUYER_A, "alice", created_at=1000),
    po_reg("GSB-Q2", BUYER_B, "bob", created_at=2000),
])
b.show_po_queue_detail(ADMIN, "regular")
_txt = edits[-1][1]
check("Q8 admin lihat SEMUA PO (A + B)",
      "Antrian ke-1 dari 2" in _txt
      and "Antrian ke-2 dari 2" in _txt, _txt)
check("Q9 admin lihat tautan tg://user tiap pembeli",
      "tg://user?id=%d" % BUYER_A in _txt
      and "tg://user?id=%d" % BUYER_B in _txt
      and "@alice" in _txt and "@bob" in _txt, _txt)

# ---------- 4. antrean kosong ----------
install_stubs([])
b.show_po_queue(BUYER_A)
check("Q10 antrean kosong: tampil 0 + 0",
      "PO GSuite: 0 antrian" in edits[-1][1]
      and "PO GSuite X Pay: 0 antrian" in edits[-1][1])
b.show_po_queue_detail(BUYER_A, "regular")
check("Q11 pembeli tanpa antrean: 'Kamu tidak punya antrian di sini.'",
      "Kamu tidak punya antrian di sini." in edits[-1][1])
check("Q12 pembeli tanpa antrean: ada tombol ke Pre-Order + Kembali",
      ("⏳ Pre-Order", "preorder_list") in buttons_of_last_edit()
      and ("<< Kembali", "po_queue") in buttons_of_last_edit(),
      repr(buttons_of_last_edit()))
b.show_po_queue_detail(ADMIN, "regular")
check("Q13 admin antrean kosong: 'Tidak ada antrian di sini.'",
      "Tidak ada antrian di sini." in edits[-1][1])
check("Q14 admin antrean kosong: TIDAK ada tombol Pre-Order (hanya Kembali)",
      ("⏳ Pre-Order", "preorder_list") not in buttons_of_last_edit()
      and ("<< Kembali", "po_queue") in buttons_of_last_edit(),
      repr(buttons_of_last_edit()))

# ---------- 5. nomor posisi FIFO benar ----------
install_stubs([
    po_reg("GSB-Q1", BUYER_A, "alice", created_at=3000),
    po_reg("GSB-Q2", BUYER_A, "alice", created_at=1000),
    po_reg("GSB-Q3", BUYER_A, "alice", created_at=2000),
])
check("Q15 posisi FIFO dihitung dari created_at (bukan urutan file)",
      b.po_regular_queue_position(
          [o for o in orders_now if o["order_id"] == "GSB-Q2"][0]) == (1, 3)
      and b.po_regular_queue_position(
          [o for o in orders_now if o["order_id"] == "GSB-Q3"][0]) == (2, 3)
      and b.po_regular_queue_position(
          [o for o in orders_now if o["order_id"] == "GSB-Q1"][0]) == (3, 3))
b.show_po_queue_detail(BUYER_A, "regular")
_txt = edits[-1][1]
check("Q16 detail tampil 'Antrian ke-1/2/3 dari 3' sesuai FIFO",
      "Antrian ke-1 dari 3" in _txt
      and "Antrian ke-2 dari 3" in _txt
      and "Antrian ke-3 dari 3" in _txt, _txt)
# Antrean dipisah per produk+tipe: 1d acak dan 3d urut hitung sendiri.
install_stubs([
    po_reg("GSB-Q1", BUYER_A, "alice", product="regular_1d", tipe="acak",
           created_at=1000),
    po_reg("GSB-Q2", BUYER_A, "alice", product="regular_1d", tipe="acak",
           created_at=2000),
    po_reg("GSB-Q3", BUYER_A, "alice", product="regular_3d", qty=20,
           tipe="urut", created_at=1500),
])
check("Q17 posisi per produk+tipe: 3d urut = ke-1 dari 1 (grup sendiri)",
      b.po_regular_queue_position(
          [o for o in orders_now if o["order_id"] == "GSB-Q3"][0]) == (1, 1)
      and b.po_regular_queue_position(
          [o for o in orders_now if o["order_id"] == "GSB-Q2"][0]) == (2, 2))

# ---------- 6. kategori GXP hanya tampil PO GXP ----------
install_stubs([
    po_reg("GSB-Q1", BUYER_A, "alice", created_at=1000),
    po_gxp("GSB-Q4", BUYER_A, "alice", created_at=1500),
])
b.show_po_queue_detail(BUYER_A, "gxp")
_txt = edits[-1][1]
check("Q18 kategori GXP: tampil PO GXP saja",
      "GSuite X Payment GPY - 20 akun" in _txt
      and "Antrian ke-1 dari 1" in _txt, _txt)
check("Q19 kategori GXP: TIDAK tampil PO Regular",
      "Regular 1 Hari" not in _txt, _txt)
b.show_po_queue_detail(BUYER_A, "regular")
_txt = edits[-1][1]
check("Q20 kategori Regular: tampil PO Regular saja, bukan GXP",
      "Regular 1 Hari - 10 akun (Random)" in _txt
      and "GSuite X Payment" not in _txt, _txt)
# Posisi GXP dihitung di antrean GXP saja.
install_stubs([
    po_gxp("GSB-Q4", BUYER_A, "alice", created_at=1500),
    po_gxp("GSB-Q5", BUYER_B, "bob", created_at=2500),
    po_reg("GSB-Q1", BUYER_A, "alice", created_at=1000),
])
check("Q21 posisi GXP: ke-1 dari 2 (Regular tidak ikut hitung)",
      b._po_gxp_position(
          [o for o in orders_now if o["order_id"] == "GSB-Q4"][0]) == (1, 2)
      and b._po_gxp_position(
          [o for o in orders_now if o["order_id"] == "GSB-Q5"][0]) == (2, 2))

# ---------- 7. lama menunggu ----------
check("Q22 _po_wait_text: baru saja / menit / jam / hari",
      b._po_wait_text(NOW - 30) == "baru saja"
      and b._po_wait_text(NOW - 45 * 60) == "45 mnt"
      and b._po_wait_text(NOW - (2 * 3600 + 15 * 60)) == "2 jam 15 mnt"
      and b._po_wait_text(NOW - (25 * 3600)) == "1 hari 1 jam")

# ---------- 8. pintu masuk "Antri Pre-Order" ----------
# Di menu Daftar Pre-Order (dicek di test_po_regular.py J4/J8 juga):
# di sini pastikan callback po_queue membuka layar antrean.
install_stubs([
    po_reg("GSB-Q1", BUYER_A, "alice", created_at=1000),
])
b.handle_callback({"id": "q-poq", "data": "po_queue",
                   "message": {"message_id": 3, "chat": {"id": BUYER_A}},
                   "from": {"username": "alice"}})
check("Q23 ketuk 'Antri Pre-Order' -> layar ANTRIAN PO tampil",
      "ANTRIAN PO" in edits[-1][1]
      and "PO GSuite: 1 antrian" in edits[-1][1], edits[-1][1])
b.handle_callback({"id": "q-poq-r", "data": "po_queue:regular",
                   "message": {"message_id": 3, "chat": {"id": BUYER_A}},
                   "from": {"username": "alice"}})
check("Q24 ketuk 'Antri PO GSuite' -> detail Regular tampil",
      "Antri PO GSuite" in edits[-1][1]
      and "Antrian ke-1 dari 1" in edits[-1][1], edits[-1][1])
b.handle_callback({"id": "q-poq-g", "data": "po_queue:gxp",
                   "message": {"message_id": 3, "chat": {"id": BUYER_A}},
                   "from": {"username": "alice"}})
check("Q25 ketuk 'Antri PO GSuite X Pay' -> detail GXP (kosong untuk A)",
      "Antri PO GSuite X Pay" in edits[-1][1]
      and "Kamu tidak punya antrian di sini." in edits[-1][1],
      edits[-1][1])

print("%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
