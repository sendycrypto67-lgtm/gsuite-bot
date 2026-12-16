"""Tests for Pre-Order Regular (Sendy, 6 Des 2026, draf disetujui 01:28 WIB)
+ Daftar Pre-Order (Regular + GXP, 01:30 WIB) + aturan promo PO
(01:53-01:54 WIB). Mock-based, no RDP, no network, no Telegram.
Run: python3 test_po_regular.py

Spec (draf po_regular_design_draft.md):
- PO Regular: pembeli bayar dulu saat stok habis, bot antre (status
  preorder_waiting + po_regular=True), sapuan 60 detik buatkan akun
  begitu stok kembali (FIFO per produk+tipe, satu per produk+tipe
  per putaran). TANPA BATAS waktu. Pembeli boleh batalkan kapan saja,
  uang kembali penuh ke dompet. Semua durasi 1/3/7 + kedua tipe.
- Menu /start: baris Regular yang Habis ditambah "(bisa Pre-Order)".
- Cadangan modal PO (po_committed_modal): saldo reseller yang bebas
  dipakai order biasa = saldo live - cadangan PO yang sudah dibayar.
- Daftar Pre-Order: Regular DUA mode (stok ada = beli langsung, stok
  habis = Pre-Order), GXP SELALU pre-order only (alur lama, manual).
- Harga PO 10 pcs (promo dihapus 9 Des 2026): semua pengguna PO
  10 pcs 1 Hari dengan harga list Rp240, tanpa pengecualian.
- Rotasi cepat sapuan PO (Sendy, 6 Des 2026 17:30-17:32 WIB): tiap 1 menit
  sapuan cari Urut dan Acak sampai dapat (Urut dulu, kalau belum cukup
  Random; PO Acak sebaliknya). Kalau yang dapat tidak sesuai pilihan
  pembeli, tidak apa-apa — pembeli dikabari permintaan maaf sekali per
  order, karena akunnya sama saja. PO Otomatis tidak perlu dikabari.
- Pesan HABIS panjang DIHAPUS: tidak ada lagi "Coba paket lain",
  "stok live", "minimum order", "Tapi 3/7 Hari masih ada", "/stok".
- Push GXP TIDAK DIUBAH (Sendy 01:31 WIB): STOCK_EMPTY_GXP_LINE +
  STOCK_EMPTY_GXP_BUTTON + tombol GXP di /start tetap seperti semula.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b
# Audit mendalam 7 Des 2026, area 5: pin file data ke /tmp supaya
# tes tidak pernah menyentuh file data asli di folder repo.
b.USER_BALANCES_FILE = "/tmp/test_po_regular_balances.json"
b.REFERRALS_FILE = "/tmp/test_po_regular_referrals.json"
# Perawatan 10 Des 2026: timer debounce broadcast restock kini
# disimpan ke file tiap kali terkirim — pin ke /tmp juga.
b.RESTOCK_BROADCAST_STATE_FILE = "/tmp/test_po_regular_restock_state.json"
# Pantauan satu kali Pre-Order selesai di-pin sudah terkirim (lihat
# test_preorder_done_broadcast.py).
b.PREORDER_DONE_BROADCAST_STATE_FILE = "/tmp/test_po_regular_preorder_done_state.json"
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


NEW = 111111
OLD = 222222
MOD = 5310306538
ADMIN = b.ADMIN_CHAT_ID


def _cat(stock1d):
    return [
        {"id": "regular_1d", "name": "Regular 1 Hari", "stock": stock1d,
         "raw_stock": stock1d, "available": True, "price_per_account": 150},
        {"id": "regular_3d", "name": "Regular 3 Hari", "stock": 100,
         "raw_stock": 100, "available": True, "price_per_account": 350},
        {"id": "regular_7d", "name": "Regular 7 Hari", "stock": 100,
         "raw_stock": 100, "available": True, "price_per_account": 550},
        {"id": "hotmail", "name": "Hotmail", "stock": 100,
         "raw_stock": 100, "available": True, "price_per_account": 800},
        {"id": "gxp_gpy", "name": "GSuite X Payment GPY", "stock": None,
         "raw_stock": 0, "available": True, "price_per_account": 1000,
         "pre_order": True},
    ]


# ---------- stubs ----------
sent = []          # (chat_id, text, reply_markup) via send_message
edits = []         # (chat_id, text, reply_markup) via edit_nav
tg_calls = []      # (method, body) via tg_call
queue_calls = []   # (order_id, source) via _queue_fulfill
state_store = {}   # fake states.json keyed by str(chat_id)
orders_now = []    # fake orders.json content
_order_seq = [0]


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


def fake_save_orders(orders):
    global orders_now
    orders_now = [dict(o) for o in orders]


def fake_save_one(order):
    for i, o in enumerate(orders_now):
        if o.get("order_id") == order.get("order_id"):
            orders_now[i] = dict(order)
            return
    orders_now.append(dict(order))


def fake_new_order_id():
    _order_seq[0] += 1
    return "GSB-PO-%04d" % _order_seq[0]


def install_stubs(orders, stock1d=9):
    global orders_now
    orders_now = [dict(o) for o in orders]
    state_store.clear()
    sent.clear()
    edits.clear()
    tg_calls.clear()
    queue_calls.clear()
    _order_seq[0] = 0
    b.load_orders = lambda: [dict(o) for o in orders_now]
    b.save_orders = fake_save_orders
    b.save_one_order = fake_save_one
    b.new_order_id = fake_new_order_id
    b.get_products = lambda force=False: [dict(p) for p in _cat(stock1d)]
    b.get_prefs = lambda chat_id: {}
    b.get_state = fake_get_state
    b.set_state = fake_set_state
    b.clear_state = lambda chat_id: state_store.pop(str(chat_id), None)
    b.is_paused = lambda product_id: False
    b.load_balance_snapshot = lambda: 1000000
    b.mm_get_account = lambda: {"ok": True,
                                "json": {"data": {"balance": 1000000}}}
    b.send_message = lambda cid, text, reply_markup=None, parse_mode=None, **kw: (
        sent.append((cid, text, reply_markup)) or {"ok": True,
                                                   "result": {"message_id": len(sent)}})
    b.edit_nav = lambda cid, message, text, reply_markup=None, parse_mode=None, **kw: (
        edits.append((cid, text, reply_markup)) or {"ok": True})
    b.tg_call = lambda method, body=None: (
        tg_calls.append((method, body)) or {"ok": True})
    b.track_user = lambda *a, **k: None
    b._queue_fulfill = lambda oid, src: (
        queue_calls.append((oid, src)) or True)
    b.delete_message = lambda *a, **k: {"ok": True}
    b.fade_order_admin_msgs = lambda order: None
    b.fade_qris = lambda chat_id, order=None: None
    b.deliver_accounts = lambda order: True


def buttons_of_last_edit():
    kb = edits[-1][2] or {}
    out = []
    for row in kb.get("inline_keyboard") or []:
        for btn in row:
            out.append((btn.get("text"), btn.get("callback_data")))
    return out


def buttons_of_last_sent():
    kb = sent[-1][2] or {}
    out = []
    for row in kb.get("inline_keyboard") or []:
        for btn in row:
            out.append((btn.get("text"), btn.get("callback_data")))
    return out


def all_sent_buttons():
    """Semua tombol dari semua pesan terkirim (pesan antrean PO ke
    pembeli diikuti pesan admin tanpa tombol — jadi tombolnya tidak
    selalu di pesan terakhir)."""
    out = []
    for _, _, kb in sent:
        for row in (kb or {}).get("inline_keyboard") or []:
            for btn in row:
                out.append((btn.get("text"), btn.get("callback_data")))
    return out


def po_order(oid, chat_id, product="regular_1d", qty=10, tipe="urut",
             status="preorder_waiting", created_at=1000, **kw):
    o = {"order_id": oid, "buyer_chat_id": chat_id, "buyer_username": "u%d" % chat_id,
         "product": product, "product_name": "Regular 1 Hari",
         "quantity": qty, "modal_total": 150 * qty, "sell_each": 200,
         "sell_total": 200 * qty, "manual_total": 200 * qty + 105,
         "pay_total": 200 * qty + 105, "tipe": tipe, "status": status,
         "created_at": created_at, "po_regular": True, "is_po": True,
         "paid_source": "karuhun", "karuhun_amount": 200 * qty + 105,
         "preorder_since": created_at}
    o.update(kw)
    return o


# Ceiling file sementara (jangan sentuh data asli).
TMP_CEIL = "/tmp/test_po_regular_ceiling.json"
if os.path.exists(TMP_CEIL):
    os.remove(TMP_CEIL)
_ORIG_CEIL = b.STOCK_CEILING_FILE
b.STOCK_CEILING_FILE = TMP_CEIL

# Balances sementara (untuk pay_with_balance + batal).
TMP_BAL = "/tmp/test_po_regular_balances.json"
if os.path.exists(TMP_BAL):
    os.remove(TMP_BAL)
_ORIG_BAL = b.USER_BALANCES_FILE
b.USER_BALANCES_FILE = TMP_BAL

# Audit mendalam kedua 7 Des 2026: pin DAILY_COUNT_FILE — fixture
# po_order() tanpa new_order_notified membuat _fulfill_paid_order_inner
# memanggil next_daily_order_no() asli dan menaikkan daily_order_count
# live (38 -> 39) selama suite.
TMP_DAILY = "/tmp/test_po_regular_daily.json"
if os.path.exists(TMP_DAILY):
    os.remove(TMP_DAILY)
_ORIG_DAILY = b.DAILY_COUNT_FILE
b.DAILY_COUNT_FILE = TMP_DAILY


def reset_ceiling():
    if os.path.exists(TMP_CEIL):
        os.remove(TMP_CEIL)
    b._STOCK_CEILING_CACHE["at"] = 0


# ---------- A. menu Habis "(bisa Pre-Order)" ----------
install_stubs([])
check("A1 menu: Regular stok 9 (< min 10) tampil Habis (bisa Pre-Order)",
      b._stock_line("Regular 1 Hari",
                    {"id": "regular_1d", "stock": 9, "available": True}, 10)
      == "◈ Regular 1 Hari: ❌ Habis (bisa Pre-Order)")
check("A2 menu: Regular stok cukup TIDAK ada suffix Pre-Order",
      "(bisa Pre-Order)" not in b._stock_line(
          "Regular 1 Hari",
          {"id": "regular_1d", "stock": 100, "available": True}, 10))
check("A3 menu: produk maintenance (available False) TIDAK ada suffix",
      b._stock_line("Regular 1 Hari",
                    {"id": "regular_1d", "stock": 0, "available": False}, 10)
      == "◈ Regular 1 Hari: ❌ Habis")
check("A4 menu: produk None tetap Habis tanpa suffix",
      b._stock_line("Regular 1 Hari", None, 10)
      == "◈ Regular 1 Hari: ❌ Habis")
check("A5 menu: suffix konstanta persis",
      b.PO_MENU_SUFFIX == " (bisa Pre-Order)")

# ---------- B. tombol PO hanya saat stok habis ----------
reset_ceiling()
install_stubs([])
b.show_gsuite_order(NEW, qty=10, dur="1")
_btns = buttons_of_last_edit()
check("B1 layar order stok habis: tombol Pre-Order (bukan Bayar)",
      any(cb == "po_bayar" for _, cb in _btns)
      and not any(cb == "bayar" for _, cb in _btns),
      repr(_btns))
check("B2 layar order stok habis: label Pre-Order ada harga Rp2.400",
      any(t.startswith("⏳ Pre-Order") and "Rp2.400" in t for t, _ in _btns),
      repr(_btns))
check("B3 ringkasan stok habis: ada peringatan PO persis draf",
      b.PO_SUMMARY_WARN.split("\n")[1] in edits[-1][1]
      and "Pre-Order: bayar dulu" in edits[-1][1],
      edits[-1][1][:400])
install_stubs([], stock1d=100)
b.show_gsuite_order(NEW, qty=10, dur="1")
_btns = buttons_of_last_edit()
check("B4 layar order stok ada: tombol Bayar biasa (bukan Pre-Order)",
      any(cb == "bayar" for _, cb in _btns)
      and not any(cb == "po_bayar" for _, cb in _btns),
      repr(_btns))

# ---------- C. order PO dibuat tanpa gerbang stok, bayar saldo -> antre ----------
reset_ceiling()
install_stubs([])
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 10,
                                   "dur": "1", "tipe": "otomatis"}}
b._credit_balance(NEW, 10000, "topup tes")
b.create_order_and_show_qris(NEW, "newuser", is_po=True)
_created = [o for o in orders_now if o.get("buyer_chat_id") == NEW]
check("C1 PO dibuat tanpa gerbang stok (stok katalog 9 < 10)",
      len(_created) == 1 and _created[0].get("is_po") is True,
      repr(_created))
check("C2 PO baru status awaiting_payment_choice (belum bayar)",
      _created and _created[0].get("status") == "awaiting_payment_choice")
check("C3 PO simpan tipe pilihan (otomatis tetap otomatis, tidak jatuh ke urut)",
      _created and _created[0].get("tipe") == "otomatis"
      and _created[0].get("tipe_selected") == "otomatis",
      repr(_created))
check("C4 layar bayar PO ada blok PRE-ORDER",
      "PRE-ORDER" in sent[-1][1], sent[-1][1][:300])
_oid = _created[0]["order_id"]
check("C5 bayar saldo PO -> masuk antrean (preorder_waiting + po_regular)",
      b.pay_with_balance(NEW, _oid) is True
      and [o for o in orders_now if o["order_id"] == _oid][0]["status"] == "preorder_waiting"
      and [o for o in orders_now if o["order_id"] == _oid][0].get("po_regular") is True,
      repr(orders_now))
check("C6 bayar saldo PO -> pesan antrean terkirim (bukan 'Saldo terpotong')",
      any("Pre-Order Diterima" in t for _, t, _ in sent)
      and not any("Saldo terpotong" in t for _, t, _ in sent),
      repr([t[:60] for _, t, _ in sent]))
check("C7 bayar saldo PO -> TIDAK antre ke worker fulfill",
      queue_calls == [], repr(queue_calls))
check("C8 bayar saldo PO -> tombol Batalkan + Antri ada di pesan antrean",
      any(cb.startswith("po_cancel:") for _, cb in all_sent_buttons())
      and any(cb == "po_queue" for _, cb in all_sent_buttons()),
      repr(all_sent_buttons()))

# ---------- D. PO jadi order biasa kalau stok ternyata cukup ----------
reset_ceiling()
install_stubs([], stock1d=100)
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 10,
                                   "dur": "1", "tipe": "otomatis"}}
b.create_order_and_show_qris(NEW, "newuser", is_po=True)
_created = [o for o in orders_now if o.get("buyer_chat_id") == NEW]
check("D1 PO saat stok cukup -> jadi order BIASA (is_po False)",
      len(_created) == 1 and _created[0].get("is_po") is False,
      repr(_created))
check("D2 order biasa: layar bayar tanpa blok PRE-ORDER",
      "PRE-ORDER" not in sent[-1][1], sent[-1][1][:200])

# ---------- E. sapuan penuhi PO saat stok kembali (FIFO, satu per grup) ----------
reset_ceiling()
install_stubs([
    po_order("GSB-PO-A", NEW, product="regular_1d", qty=10, tipe="acak",
             created_at=1000),
    po_order("GSB-PO-B", NEW, product="regular_1d", qty=10, tipe="acak",
             created_at=2000),
    po_order("GSB-PO-C", OLD, product="regular_3d", qty=20, tipe="urut",
             created_at=1500, modal_total=7000),
], stock1d=100)
b.po_regular_resume_once()
_by_id = {o["order_id"]: o for o in orders_now}
check("E1 sapuan: PO 1d acak paling awal (A) diantrekan ke fulfill",
      ("GSB-PO-A", "po_sweep") in queue_calls
      and _by_id["GSB-PO-A"]["status"] == "awaiting_admin",
      repr((queue_calls, _by_id["GSB-PO-A"])))
check("E2 sapuan cepat: PO 1d acak kedua (B) ikut diantrekan sekaligus",
      _by_id["GSB-PO-B"]["status"] == "awaiting_admin"
      and ("GSB-PO-B", "po_sweep") in queue_calls)
check("E3 sapuan: PO 3d urut (grup lain) ikut diantrekan",
      ("GSB-PO-C", "po_sweep") in queue_calls
      and _by_id["GSB-PO-C"]["status"] == "awaiting_admin")
check("E4 sapuan cepat: semua PO yang stoknya cukup antre sekaligus",
      len(queue_calls) == 3, repr(queue_calls))

# ---------- F. sapuan tetap menunggu saat stok kurang ----------
reset_ceiling()
install_stubs([
    po_order("GSB-PO-D", NEW, product="regular_1d", qty=10, tipe="acak",
             created_at=1000),
], stock1d=9)
b.po_regular_resume_once()
check("F1 sapuan stok 9 < 10: PO tetap menunggu, tanpa antrean",
      orders_now[0]["status"] == "preorder_waiting"
      and queue_calls == [], repr((orders_now, queue_calls)))
# Saldo reseller terlalu kecil -> stok efektif ikut kecil -> menunggu.
reset_ceiling()
install_stubs([
    po_order("GSB-PO-E", NEW, product="regular_1d", qty=10, tipe="acak",
             created_at=1000),
], stock1d=100)
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": 100}}}
b.po_regular_resume_once()
check("F2 sapuan saldo reseller 100: PO tetap menunggu",
      orders_now[0]["status"] == "preorder_waiting"
      and queue_calls == [], repr(orders_now))
# Sapuan tanpa PO menunggu: tidak error, tidak antre.
reset_ceiling()
install_stubs([], stock1d=100)
b.po_regular_resume_once()
check("F3 sapuan tanpa PO: diam, tanpa antrean",
      queue_calls == [] and sent == [])

# ---------- G. PO yang gagal 409 saat fulfill -> kembali antre (bukan kredit) ----------
reset_ceiling()
if os.path.exists(TMP_BAL):
    os.remove(TMP_BAL)
install_stubs([
    po_order("GSB-PO-F", NEW, product="regular_1d", qty=10, tipe="acak",
             status="awaiting_admin", created_at=1000),
], stock1d=100)
b.mm_create_order = lambda *a, **k: {
    "ok": False, "json": {"error": {"code": "out_of_stock",
                                    "message": "stok regular 1 hari tidak cukup (tersedia 9)"}}}
b._fulfill_paid_order_inner("GSB-PO-F", "karuhun")
_o = [o for o in orders_now if o["order_id"] == "GSB-PO-F"][0]
check("G1 PO gagal 409 out_of_stock -> kembali antre, TANPA kredit",
      _o["status"] == "preorder_waiting"
      and b.get_user_balance(NEW) == 0, repr(_o))
check("G2 PO gagal 409 -> batas belajar tercatat (9)",
      b.get_stock_ceiling("regular_1d", "acak") == 9)

# ---------- G3. PO gagal provision_incomplete -> kembali antre ----------
# Perawatan 15 Des 2026: restock 23:56 WIB, PO 300 akun gagal
# provision_incomplete 300/300 lalu direfund terminal dan kehilangan
# antrean, padahal provision_incomplete ditandai error SEMENTARA dan
# jalur stok habis / error sementara lain mengembalikan PO ke antrean.
reset_ceiling()
if os.path.exists(TMP_BAL):
    os.remove(TMP_BAL)
install_stubs([
    po_order("GSB-PO-F2", NEW, product="regular_1d", qty=300, tipe="acak",
             status="awaiting_admin", created_at=1000),
], stock1d=1000)
b.mm_create_order = lambda *a, **k: {
    "ok": True, "json": {"data": {
        "status": "failed", "trx_id": "RS-PO-F2", "accounts": [],
        "error": {"code": "provision_incomplete",
                  "message": "300 dari 300 akun tidak berhasil dibuat"}}}}
b._fulfill_paid_order_inner("GSB-PO-F2", "po_sweep")
_o = [o for o in orders_now if o["order_id"] == "GSB-PO-F2"][0]
check("G3 PO provision_incomplete -> kembali antre, TANPA kredit",
      _o["status"] == "preorder_waiting"
      and b.get_user_balance(NEW) == 0, repr(_o))
# G3b. Kunci idempotency WAJIB dirotasi sesudah penolakan terminal.
# Bukti live 16 Des 2026: kunci order_id yang sama mengembalikan
# kegagalan provision_incomplete lama selamanya walau stok melimpah.
check("G3b provision_incomplete -> kunci idempotency dirotasi",
      _o.get("mm_idempotency_key") == "GSB-PO-F2:retry:1"
      and _o.get("mm_retry_attempt") == 1, repr(_o))
check("G3c tagihan belum direfund -> rotasi tidak aman",
      b._mm_terminal_failure_safe_to_retry(
          {"accounts": [], "accounts_created": 0,
           "charged": 7500, "refunded": 0}) is False)
check("G3d charged 0 + refund penuh -> rotasi aman",
      b._mm_terminal_failure_safe_to_retry(
          {"accounts": [], "accounts_created": 0,
           "charged": 0, "refunded": 7500}) is True)
# G3e. Percobaan berikutnya benar-benar memakai kunci hasil rotasi.
orders_now[0]["status"] = "awaiting_admin"
_seen_keys = []
def _mm_success(*a, **k):
    _seen_keys.append(a[2] if len(a) > 2 else k.get("idempotency_key"))
    return {"ok": True, "json": {"data": {
        "status": "success", "trx_id": "RS-PO-F2-RETRY",
        "accounts": ["a%d@x.test:p" % i for i in range(300)],
        "accounts_created": 300, "bonus_accounts": 0,
        "charged": 45000, "refunded": 0, "domain": "otomatis"}}}
b.mm_create_order = _mm_success
b._fulfill_paid_order_inner("GSB-PO-F2", "po_sweep")
_o = [o for o in orders_now if o["order_id"] == "GSB-PO-F2"][0]
check("G3e retry PO memakai kunci baru dan selesai",
      _seen_keys == ["GSB-PO-F2:retry:1"]
      and _o["status"] == "done", repr((_seen_keys, _o.get("status"))))

# ---------- G4. PO domain terkunci kering tidak memblokir belakangnya ----
# Skenario audit (d): PO paling depan mengunci domain kering (cap 1),
# PO otomatis di belakangnya tetap harus diantrekan saat restock.
reset_ceiling()
b.DOMAIN_CAP_FILE = "/tmp/test_po_regular_domain_caps.json"
if os.path.exists(b.DOMAIN_CAP_FILE):
    os.remove(b.DOMAIN_CAP_FILE)
b._DOMAIN_CAP_CACHE["at"] = 0
b._DOMAIN_CAP_CACHE["data"] = {}
install_stubs([
    po_order("GSB-PO-DOM", NEW, product="regular_1d", qty=50, tipe="acak",
             created_at=1000, domain="priceinuk.com"),
    po_order("GSB-PO-AUTO", OLD, product="regular_1d", qty=10, tipe="acak",
             created_at=2000, domain="otomatis"),
], stock1d=100)
b.record_domain_cap("regular_1d", "priceinuk.com", 1)
b.po_regular_resume_once()
_by_id = {o["order_id"]: o for o in orders_now}
check("G4 PO domain kering di depan dilewati, PO otomatis belakang jalan",
      _by_id["GSB-PO-DOM"]["status"] == "preorder_waiting"
      and _by_id["GSB-PO-AUTO"]["status"] == "awaiting_admin"
      and ("GSB-PO-AUTO", "po_sweep") in queue_calls,
      repr((queue_calls, _by_id)))

# ---------- H. pembeli batalkan PO -> uang kembali penuh ----------
reset_ceiling()
install_stubs([
    po_order("GSB-PO-G", NEW, product="regular_1d", qty=10, tipe="urut",
             created_at=1000, paid_via_balance=True, balance_paid=2005,
             manual_total=2005, pay_total=2005, karuhun_amount=0),
], stock1d=9)
# Saldo mulai dari 0 (file balances tmp dihapus supaya bersih).
if os.path.exists(TMP_BAL):
    os.remove(TMP_BAL)
# Bayar pakai saldo sudah terjadi di dunia nyata: saldo pembeli sudah
# terpotong 2005 saat PO dibuat; simulasikan dengan kredit lalu debit.
b._credit_balance(NEW, 2005, "topup tes")
b._debit_balance_for_order(NEW, "GSB-PO-G", 2005)
check("H0 pra-syarat: saldo pembeli 0 sesudah bayar PO",
      b.get_user_balance(NEW) == 0)
b.handle_callback({"id": "q-cancel", "data": "po_cancel:GSB-PO-G",
                   "message": {"message_id": 7, "chat": {"id": NEW}},
                   "from": {"username": "newuser"}})
check("H1 ketuk Batalkan -> pesan konfirmasi persis draf",
      any("Yakin batalkan pre-order ini?" in t for _, t, _ in sent)
      and any("Uang 2005" in t or "Rp2.005" in t for _, t, _ in sent),
      repr([t[:120] for _, t, _ in sent]))
check("H2 konfirmasi ada tombol Ya/Tidak",
      any(cb == "po_cancel_yes:GSB-PO-G" for _, cb in buttons_of_last_sent())
      and any(cb == "po_cancel_no:GSB-PO-G" for _, cb in buttons_of_last_sent()),
      repr(buttons_of_last_sent()))
check("H3 batal belum dikonfirmasi -> status tetap menunggu, saldo 0",
      orders_now[0]["status"] == "preorder_waiting"
      and b.get_user_balance(NEW) == 0)
b.handle_callback({"id": "q-cancel-yes", "data": "po_cancel_yes:GSB-PO-G",
                   "message": {"message_id": 8, "chat": {"id": NEW}},
                   "from": {"username": "newuser"}})
_o = orders_now[0]
check("H4 konfirmasi Ya -> status refunded + saldo kembali penuh 2005",
      _o["status"] == "refunded"
      and b.get_user_balance(NEW) == 2005, repr((_o, b.get_user_balance(NEW))))
check("H5 konfirmasi Ya -> pesan batal persis draf",
      any("pre-order kamu sudah dibatalkan" in t for _, t, _ in sent)
      and any("kembali ke dompet kamu" in t for _, t, _ in sent),
      repr([t[:100] for _, t, _ in sent]))
check("H6 batal kedua kalinya -> ditolak (sudah refunded)",
      b.handle_callback({"id": "q-cancel-2", "data": "po_cancel_yes:GSB-PO-G",
                         "message": {"message_id": 9, "chat": {"id": NEW}},
                         "from": {"username": "newuser"}}) is None
      and any("sudah tidak bisa dibatalkan" in t for _, t, _ in sent),
      repr([t[:100] for _, t, _ in sent]))
# Pembeli lain tidak bisa batalkan PO orang lain.
reset_ceiling()
install_stubs([
    po_order("GSB-PO-H", NEW, product="regular_1d", qty=10, tipe="urut",
             created_at=1000),
], stock1d=9)
b.handle_callback({"id": "q-cancel-x", "data": "po_cancel:GSB-PO-H",
                   "message": {"message_id": 7, "chat": {"id": OLD}},
                   "from": {"username": "olduser"}})
check("H7 pembeli lain ketuk Batalkan PO orang -> DIAM (tanpa pesan), PO utuh",
      sent == []
      and orders_now[0]["status"] == "preorder_waiting",
      repr([t[:100] for _, t, _ in sent]))

# ---------- I. gerbang saldo memperhitungkan cadangan modal PO ----------
reset_ceiling()
install_stubs([
    po_order("GSB-PO-I", NEW, product="regular_1d", qty=10, tipe="urut",
             created_at=1000, modal_total=1500),
], stock1d=100)
check("I1 po_committed_modal: 1 PO menunggu = Rp1.500",
      b.po_committed_modal() == 1500)
check("I2 po_committed_modal exclude_order_id: PO sendiri tidak dihitung",
      b.po_committed_modal(exclude_order_id="GSB-PO-I") == 0)
check("I3 po_committed_modal before_created_at: PO sesudah waktu itu tidak dihitung",
      b.po_committed_modal(before_created_at=1000) == 0
      and b.po_committed_modal(before_created_at=1001) == 1500)
check("I4 po_committed_modal: order done/refunded tidak dihitung",
      b.po_committed_modal() == 1500)
check("I4b po_committed_modal orders eksplisit mengabaikan orders lokal",
      b.po_committed_modal(orders=[
          {"order_id": "GSB-PO-FRESH", "status": "placing_order",
           "po_regular": True, "auto_paid": True, "created_at": 900,
           "modal_total": 75000}]) == 75000
      and b.po_committed_modal(orders=[]) == 0)
# Order biasa ditolak kalau saldo bebas (live - cadangan) < modal.
reset_ceiling()
install_stubs([
    po_order("GSB-PO-I2", NEW, product="regular_1d", qty=10, tipe="urut",
             created_at=1000, modal_total=1500),
], stock1d=100)
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": 2000}}}
state_store[str(OLD)] = {"draft": {"product": "regular_1d", "quantity": 10,
                                   "dur": "1", "tipe": "otomatis"}}
b.create_order_and_show_qris(OLD, "olduser")
check("I5 antrean PO di depan: order baru ikut Pre-Order, tidak menyalip",
      len([o for o in orders_now if o.get("buyer_chat_id") == OLD and o.get("is_po")]) == 1,
      repr((orders_now, [t[:80] for _, t, _ in sent])))
# Saldo cukup kalau cadangan sudah diperhitungkan.
reset_ceiling()
install_stubs([
    po_order("GSB-PO-I3", NEW, product="regular_1d", qty=10, tipe="urut",
             created_at=1000, modal_total=1500),
], stock1d=100)
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": 5000}}}
state_store[str(OLD)] = {"draft": {"product": "regular_1d", "quantity": 10,
                                   "dur": "1", "tipe": "otomatis"}}
b.create_order_and_show_qris(OLD, "olduser")
check("I6 order biasa lolos: saldo 5000 - cadangan 1500 >= modal 1500",
      len([o for o in orders_now if o.get("buyer_chat_id") == OLD]) == 1)

# ---------- J. Daftar Pre-Order (Regular + GXP) ----------
reset_ceiling()
install_stubs([], stock1d=9)
b.show_preorder_list(NEW)
_txt = edits[-1][1]
_btns = buttons_of_last_edit()
check("J1 daftar: judul + penjelasan netral (tidak bilang GXP otomatis) + perjelas semua durasi",
      "⏳ Pre-Order" in _txt
      and "Pesan dulu, akun dikirim begitu stok kembali" in _txt
      and "Pre-Order berlaku untuk semua durasi (1, 3, dan 7 Hari) yang sedang habis" in _txt
      and "Yang masih ada stok bisa dibeli langsung" in _txt
      and "otomatis" not in _txt.lower(),
      _txt)
check("J2 daftar: Regular 1 Hari habis -> Pre-Order, 3/7 Hari bisa beli langsung",
      "Regular 1 Hari: ❌ Habis — Pre-Order" in _txt
      and "Regular 3 Hari:" in _txt and "bisa dibeli langsung" in _txt
      and "Regular 7 Hari:" in _txt and "bisa dibeli langsung" in _txt,
      _txt)
# Tulisan "Pre-Order" harus ada di baris 3 & 7 Hari juga (Sendy,
# 6 Des 2026 02:55 WIB), bukan cuma di baris 1 Hari yang habis.
_lines = _txt.split("\n")
check("J2b daftar: baris 3 & 7 Hari juga ada tulisan Pre-Order",
      any("Regular 3 Hari" in l and "Pre-Order" in l for l in _lines)
      and any("Regular 7 Hari" in l and "Pre-Order" in l for l in _lines),
      _txt)
check("J3 daftar: GXP selalu Pre-Order only (manual supplier)",
      "GSuite Special (Support Payment): Pre-Order only" in _txt
      and "dikirim admin supplier" in _txt, _txt)
check("J4 daftar: tombol Regular 1/3/7 + GXP + Antri + Kembali",
      ("◈ Regular 1 Hari • Pre-Order", "po_list:1") in _btns
      and ("◈ Regular 3 Hari • Pre-Order", "po_list:3") in _btns
      and ("◈ Regular 7 Hari • Pre-Order", "po_list:7") in _btns
      and ("◈ 💳 GSuite Special • Pre-Order", "order_gxp") in _btns
      and ("⏳ Antri Pre-Order", "po_queue") in _btns
      and ("« Kembali", "menu") in _btns,
      repr(_btns))
# Semua tombol Regular ada tulisan Pre-Order (Sendy, 6 Des 2026
# 03:20 WIB): tombol "Beli" 3 & 7 Hari ditambah tulisan Pre-Order.
check("J6 daftar: semua tombol Regular ada tulisan Pre-Order",
      all("Pre-Order" in t for t, cb in _btns
          if cb.startswith("po_list:")), repr(_btns))
check("J5 daftar: tombol GXP hijau (satu-satunya success di daftar)",
      [t for t, cb in _btns if cb == "order_gxp"] == ["◈ 💳 GSuite Special • Pre-Order"])
# Menekan Regular di daftar -> layar order (dengan tombol Pre-Order kalau habis).
reset_ceiling()
install_stubs([], stock1d=9)
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 10,
                                   "dur": "1", "tipe": "otomatis"}}
b.handle_callback({"id": "q-pl1", "data": "po_list:1",
                   "message": {"message_id": 3, "chat": {"id": NEW}},
                   "from": {"username": "newuser"}})
check("J6 ketuk Regular 1 Hari di daftar -> layar order 1 Hari + tombol Pre-Order",
      any(cb == "po_bayar" for _, cb in buttons_of_last_edit())
      and "Jumlah: 10 pcs" in edits[-1][1],
      repr((buttons_of_last_edit(), edits[-1][1][:200])))
# Menekan GXP di daftar -> alur order GXP yang sudah ada.
reset_ceiling()
install_stubs([], stock1d=9)
b.handle_callback({"id": "q-gxp", "data": "order_gxp",
                   "message": {"message_id": 3, "chat": {"id": NEW}},
                   "from": {"username": "newuser"}})
check("J7 ketuk GXP di daftar -> layar order GXP (alur lama, bukan PO Regular)",
      "GSUITE SPECIAL" in edits[-1][1]
      and "Pre-Order" in edits[-1][1]
      and not any(cb == "po_bayar" for _, cb in buttons_of_last_edit()),
      repr((edits[-1][1][:200], buttons_of_last_edit())))
# Tombol Pre-Order di menu utama HANYA kalau ada Regular yang stoknya
# habis (perapihan beranda, Sendy 7 Des 2026 22:00 WIB): pembeli
# langsung lihat dari /start, tidak perlu masuk layar Order dulu.
# Layar Order tidak lagi menampilkan tombol ini.
reset_ceiling()
install_stubs([], stock1d=9)
_main_rows = []
for _row in (b.main_menu_keyboard(NEW, products=b.get_products()) or {}).get("inline_keyboard") or []:
    _main_rows.append([(_btn.get("text"), _btn.get("callback_data"))
                       for _btn in _row])
check("J8 menu utama: tombol 'Pre-Order' saja di bawah Order kalau 1 Hari habis",
      _main_rows[0] == [("◈ Order", "order")]
      and _main_rows[1] == [("⏳ Pre-Order", "preorder_list")],
      repr(_main_rows))
check("J8a menu utama: Pre-Order SELALU tampil walau semua Regular ada stok",
      any(cb == "preorder_list"
              for _row in (b.main_menu_keyboard(
                  NEW, products=[dict(p) for p in _cat(3000)]) or {}).get("inline_keyboard") or []
              for _btn in _row for cb in [_btn.get("callback_data")]))
# Pre-Order HIJAU seperti Order (Sendy, 6 Des 2026 02:57 WIB).
_kb_raw = (b.main_menu_keyboard(NEW, products=b.get_products()) or {}).get("inline_keyboard") or []
check("J8b menu utama: tombol Pre-Order hijau (success), sama seperti Order",
      _kb_raw[0][0].get("style") == "success"
      and _kb_raw[1][0].get("style") == "success"
      and _kb_raw[1][0].get("callback_data") == "preorder_list",
      repr([[x.get("style") for x in r] for r in _kb_raw]))
b.show_order_menu_with_banner(NEW)
_menu_btns = []
for _row in (edits[-1][2] or {}).get("inline_keyboard") or []:
    for _btn in _row:
        _menu_btns.append((_btn.get("text"), _btn.get("callback_data")))
check("J9 layar Beli: tombol Pre-Order SUDAH PINDAH (tidak ada lagi), GXP tetap ada",
      ("⏳ Pre-Order", "preorder_list") not in _menu_btns
      and ("⏳ Pre-Order (Regular + GXP)", "preorder_list") not in _menu_btns
      and ("◈ 💳 GSUITE SPECIAL (SUPPORT PAYMENT)", "order_gxp") in _menu_btns,
      repr(_menu_btns))

# ---------- K. push GXP TIDAK DIUBAH ----------
check("K1 STOCK_EMPTY_GXP_LINE persis (tidak diubah)",
      b.STOCK_EMPTY_GXP_LINE == "Kalau tidak mau menunggu restock, "
      "GSuite Special (Support Payment) masih bisa dipesan, akun dikirim begitu siap.")
check("K2 STOCK_EMPTY_GXP_BUTTON persis (tidak diubah)",
      b.STOCK_EMPTY_GXP_BUTTON == "◈ Lihat GSuite Special")
_cat_gxp = _cat(9)
_cat_gxp[-1]["stock"] = 161
check("K3 menu /start: GXP stok sesuai saldo (161), bukan 999+ (Sendy 11 Des 2026)",
      "◈ 💳 GSuite Special: <b>161</b> ( <b><i>Pre-Order</i></b>) ✅"
      in b.welcome_text(NEW, "newuser", _cat_gxp)
      and "999+" not in b.welcome_text(NEW, "newuser", _cat_gxp),
      b.welcome_text(NEW, "newuser", _cat_gxp)[:600])

# ---------- L. harga PO 10 pcs = harga list Rp240 (promo dihapus 9 Des 2026) ----------
def _po_price_for(chat_id, orders, qty=10):
    """Harga per akun order PO 10 pcs 1 Hari untuk chat_id ini."""
    reset_ceiling()
    install_stubs(orders, stock1d=9)
    state_store[str(chat_id)] = {"draft": {"product": "regular_1d",
                                           "quantity": qty, "dur": "1",
                                           "tipe": "otomatis"}}
    b.create_order_and_show_qris(chat_id, "u%d" % chat_id, is_po=True)
    _c = [o for o in orders_now if o.get("buyer_chat_id") == chat_id
          and o.get("status") == "awaiting_payment_choice"]
    return _c[0]["sell_each"] if _c else None


# (a) pengguna baru yang ordernya GAGAL -> PO 10 pcs = Rp240.
check("L-a pengguna baru (order gagal) -> PO 10 pcs 1 Hari Rp240",
      _po_price_for(NEW, [{"order_id": "GSB-OLD1", "status": "failed_api",
                           "buyer_chat_id": NEW, "product": "regular_1d",
                           "quantity": 10}]) == 240)
# (b) pengguna lama (sudah ada order done) -> PO 10 pcs = Rp240.
check("L-b pengguna lama (ada done) -> PO 10 pcs 1 Hari Rp240",
      _po_price_for(OLD, [{"order_id": "GSB-OLD2", "status": "done",
                           "buyer_chat_id": OLD, "product": "regular_1d",
                           "quantity": 10}]) == 240)
# (c) modularbase -> PO 10 pcs Rp240 seperti pengguna lain (pengecualian dihapus).
check("L-c modularbase (ada done) -> PO 10 pcs 1 Hari Rp240 (tanpa pengecualian)",
      _po_price_for(MOD, [{"order_id": "GSB-OLD3", "status": "done",
                           "buyer_chat_id": MOD, "product": "regular_1d",
                           "quantity": 10}]) == 240)
# (d) setelah PO "done", harga tetap Rp240 (tidak ada promo kedua).
check("L-d sesudah PO promo done -> harga kembali Rp240 (bukan promo)",
      _po_price_for(NEW, [{"order_id": "GSB-PO-DONE", "status": "done",
                           "buyer_chat_id": NEW, "product": "regular_1d",
                           "quantity": 10, "sell_each": 190}]) == 240)
check("L-d2 modularbase sesudah PO done -> Rp240",
      _po_price_for(MOD, [{"order_id": "GSB-PO-DONE2", "status": "done",
                           "buyer_chat_id": MOD, "product": "regular_1d",
                           "quantity": 10, "sell_each": 230}]) == 240)
# Promo dihapus 9 Des 2026: beli langsung pengguna lama 10 pcs pun
# dibuat dengan harga list Rp240 (dulu ditolak gerbang promo).
reset_ceiling()
install_stubs([{"order_id": "GSB-OLD4", "status": "done",
                "buyer_chat_id": OLD, "product": "regular_1d",
                "quantity": 10}], stock1d=100)
state_store[str(OLD)] = {"draft": {"product": "regular_1d", "quantity": 10,
                                   "dur": "1", "tipe": "otomatis"}}
b.create_order_and_show_qris(OLD, "olduser", is_po=False)
_made = [o for o in orders_now if o.get("buyer_chat_id") == OLD
         and o.get("status") == "awaiting_payment_choice"]
check("L-e beli langsung pengguna lama 10 pcs -> DIBUAT Rp240 (tanpa gerbang promo)",
      len(_made) == 1 and _made[0].get("sell_each") == 240
      and not any("hanya bisa dibeli 1 kali" in t for _, t, _ in sent),
      repr([t[:80] for _, t, _ in sent]))

# ---------- M. pesan HABIS panjang sudah hilang ----------
check("M1 _stock_out_message sudah dihapus",
      not hasattr(b, "_stock_out_message"))
check("M2 _other_available_text sudah dihapus",
      not hasattr(b, "_other_available_text"))
check("M3 _tipe_shortage_text sudah dihapus",
      not hasattr(b, "_tipe_shortage_text"))
_SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "gsuite_bot.py"), encoding="utf-8").read()
check("M4 'Coba paket lain' NOL di kode bot",
      "Coba paket lain" not in _SRC)
check("M5 'cek /stok' NOL di kode bot",
      "cek /stok" not in _SRC)
# Jalur buat order saat kedua tipe habis: tidak ada pesan panjang,
# hanya layar order (tombol Pre-Order).
reset_ceiling()
install_stubs([], stock1d=9)
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 10,
                                   "dur": "1", "tipe": "otomatis"}}
b.create_order_and_show_qris(NEW, "newuser")
check("M6 buat order stok habis: tanpa order baru, tanpa pesan panjang",
      len([o for o in orders_now if o.get("buyer_chat_id") == NEW]) == 0
      and not any("Coba paket lain" in t or "stok live" in t
                  or "minimum order" in t or "/stok" in t
                  for _, t, _ in sent)
      and any(cb == "po_bayar" for _, cb in buttons_of_last_edit()),
      repr((sent, buttons_of_last_edit())))
# Baris pindah dikirim SATU kali per order (dedup flag).
reset_ceiling()
install_stubs([], stock1d=100)
_o = {"order_id": "GSB-DEDUP", "buyer_chat_id": NEW, "status": "awaiting_admin",
      "tipe_switch_noted": False}
orders_now.append(dict(_o))
check("M7 _send_tipe_switch_line: panggilan pertama kirim, kedua diam",
      b._send_tipe_switch_line(NEW, _o, "urut") is True
      and b._send_tipe_switch_line(NEW, _o, "urut") is False
      and sum("Akun Berurutan sedang habis" in t for _, t, _ in sent) == 1,
      repr(sent))
check("M8 isi pesan pindah persis baris pendek tebal-miring",
      sent and sent[-1][1] ==
      "<b><i>Akun Berurutan sedang habis, pindah ke Akun Random.</i></b>",
      repr(sent))

# ---------- N. order biasa tidak terpengaruh ----------
reset_ceiling()
install_stubs([], stock1d=100)
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "dur": "1", "tipe": "otomatis"}}
b.create_order_and_show_qris(NEW, "newuser")
_created = [o for o in orders_now if o.get("buyer_chat_id") == NEW]
check("N1 order biasa stok ada: dibuat normal (is_po False)",
      len(_created) == 1 and _created[0].get("is_po") is False
      and _created[0].get("status") == "awaiting_payment_choice")
check("N2 order biasa: tipe hasil resolusi (otomatis -> urut)",
      _created and _created[0].get("tipe") == "urut")

# ---------- O. PO Otomatis dikirim tipe mana dulu yang ready (Sendy 6 Des 2026 03:08 WIB) ----------
# Dulu PO Otomatis dicatat "urut" dan sapuan cuma cek stok Urut — kalau
# yang kembali cuma Random, PO stuck. Sekarang PO dicatat "otomatis"
# dan sapuan selesaikan per putaran (Urut dulu, kalau belum cukup Random).
reset_ceiling()
install_stubs([], stock1d=9)
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 10,
                                   "dur": "1", "tipe": "acak"}}
b.create_order_and_show_qris(NEW, "newuser", is_po=True)
_created = [o for o in orders_now if o.get("buyer_chat_id") == NEW]
check("O1 PO pilihan Acak tetap Acak (pilihan konkret tidak diubah)",
      _created and _created[0].get("tipe") == "acak"
      and _created[0].get("tipe_selected") == "acak", repr(_created))

# O2: hanya Urut yang kembali -> PO Otomatis dikirim Urut.
reset_ceiling()
install_stubs([
    po_order("GSB-PO-O2", NEW, product="regular_1d", qty=10, tipe="otomatis",
             tipe_selected="otomatis", created_at=1000),
], stock1d=100)
b.record_stock_ceiling("regular_1d", 0, tipe="acak")
b.po_regular_resume_once()
_by_id = {o["order_id"]: o for o in orders_now}
check("O2 sapuan: PO Otomatis + Urut ready -> dikirim Urut (tipe dikunci urut)",
      ("GSB-PO-O2", "po_sweep") in queue_calls
      and _by_id["GSB-PO-O2"]["status"] == "awaiting_admin"
      and _by_id["GSB-PO-O2"]["tipe"] == "urut",
      repr((queue_calls, _by_id["GSB-PO-O2"])))

# O3: hanya Random yang kembali -> PO Otomatis dikirim Random (BUKAN stuck di Urut).
reset_ceiling()
install_stubs([
    po_order("GSB-PO-O3", NEW, product="regular_1d", qty=10, tipe="otomatis",
             tipe_selected="otomatis", created_at=1000),
], stock1d=100)
b.record_stock_ceiling("regular_1d", 0, tipe="urut")
b.po_regular_resume_once()
_by_id = {o["order_id"]: o for o in orders_now}
check("O3 sapuan: PO Otomatis + cuma Random ready -> dikirim Random",
      ("GSB-PO-O3", "po_sweep") in queue_calls
      and _by_id["GSB-PO-O3"]["status"] == "awaiting_admin"
      and _by_id["GSB-PO-O3"]["tipe"] == "acak",
      repr((queue_calls, _by_id["GSB-PO-O3"])))

# O4: keduanya belum kembali -> PO Otomatis tetap menunggu.
reset_ceiling()
install_stubs([
    po_order("GSB-PO-O4", NEW, product="regular_1d", qty=10, tipe="otomatis",
             tipe_selected="otomatis", created_at=1000),
], stock1d=100)
b.record_stock_ceiling("regular_1d", 0, tipe="urut")
b.record_stock_ceiling("regular_1d", 0, tipe="acak")
b.po_regular_resume_once()
check("O4 sapuan: PO Otomatis + dua-duanya habis -> tetap menunggu",
      orders_now[0]["status"] == "preorder_waiting"
      and queue_calls == [], repr((orders_now, queue_calls)))

# O5: PO Urut konkret + cuma Random ready -> dikirim Random + pembeli
# dikabari permintaan maaf (aturan baru Sendy 6 Des 2026 17:30-17:32 WIB;
# dulu O5 menegaskan PO Urut tetap menunggu Urut).
reset_ceiling()
install_stubs([
    po_order("GSB-PO-O5", NEW, product="regular_1d", qty=10, tipe="urut",
             created_at=1000),
], stock1d=100)
b.record_stock_ceiling("regular_1d", 0, tipe="urut")
b.po_regular_resume_once()
_by_id = {o["order_id"]: o for o in orders_now}
check("O5 sapuan: PO Urut + cuma Random ready -> dikirim Random",
      ("GSB-PO-O5", "po_sweep") in queue_calls
      and _by_id["GSB-PO-O5"]["status"] == "awaiting_admin"
      and _by_id["GSB-PO-O5"]["tipe"] == "acak",
      repr((queue_calls, _by_id["GSB-PO-O5"])))
check("O5b sapuan: PO Urut pindah ke Random -> pembeli dikabari permintaan maaf",
      len(sent) == 1 and sent[0][0] == NEW
      and "Mohon maaf" in sent[0][1] and "Random" in sent[0][1]
      and "sama saja" in sent[0][1],
      repr(sent))

# O6: PO hasil konversi dari order Otomatis (tipe urut + tipe_selected
# otomatis) + cuma Random ready -> dikirim Random.
reset_ceiling()
install_stubs([
    po_order("GSB-PO-O6", NEW, product="regular_1d", qty=10, tipe="urut",
             tipe_selected="otomatis", created_at=1000),
], stock1d=100)
b.record_stock_ceiling("regular_1d", 0, tipe="urut")
b.po_regular_resume_once()
_by_id = {o["order_id"]: o for o in orders_now}
check("O6 sapuan: PO konversi dari Otomatis + cuma Random ready -> dikirim Random",
      ("GSB-PO-O6", "po_sweep") in queue_calls
      and _by_id["GSB-PO-O6"]["tipe"] == "acak",
      repr((queue_calls, _by_id["GSB-PO-O6"])))

# O7: label PO Otomatis tampil "Otomatis" (bukan Urut/Random).
_label = b._po_product_label(po_order("GSB-PO-O7", NEW, product="regular_1d",
                                     qty=10, tipe="otomatis",
                                     tipe_selected="otomatis"))
check("O7 label PO Otomatis tampil '(Otomatis)'",
      "Otomatis" in _label and "Urut" not in _label and "Random" not in _label,
      repr(_label))

# ---------- U. Rotasi cepat sapuan PO: cari Urut dan Acak sampai dapat (Sendy 6 Des 2026 17:30-17:32 WIB) ----------
# Tiap 1 menit sapuan cari Urut dulu, kalau belum cukup Random (PO Acak
# sebaliknya). Kalau yang dapat tidak sesuai pilihan pembeli, tidak
# apa-apa — pembeli dikabari permintaan maaf sekali per order, karena
# akunnya sama saja. PO Otomatis tidak perlu dikabari.

# U1: PO Urut + dua-duanya habis -> tetap menunggu, tanpa kabar.
reset_ceiling()
install_stubs([
    po_order("GSB-PO-U1", NEW, product="regular_1d", qty=10, tipe="urut",
             created_at=1000),
], stock1d=100)
b.record_stock_ceiling("regular_1d", 0, tipe="urut")
b.record_stock_ceiling("regular_1d", 0, tipe="acak")
b.po_regular_resume_once()
check("U1 sapuan: PO Urut + dua-duanya habis -> tetap menunggu",
      orders_now[0]["status"] == "preorder_waiting"
      and queue_calls == [] and sent == [],
      repr((orders_now, queue_calls, sent)))

# U2: PO Urut + Urut ready -> dikirim Urut, tanpa kabar.
reset_ceiling()
install_stubs([
    po_order("GSB-PO-U2", NEW, product="regular_1d", qty=10, tipe="urut",
             created_at=1000),
], stock1d=100)
b.po_regular_resume_once()
_by_id = {o["order_id"]: o for o in orders_now}
check("U2 sapuan: PO Urut + Urut ready -> dikirim Urut, tanpa kabar",
      ("GSB-PO-U2", "po_sweep") in queue_calls
      and _by_id["GSB-PO-U2"]["tipe"] == "urut" and sent == [],
      repr((queue_calls, _by_id["GSB-PO-U2"], sent)))

# U3: PO Acak + cuma Urut ready -> dikirim Urut + permintaan maaf.
reset_ceiling()
install_stubs([
    po_order("GSB-PO-U3", NEW, product="regular_1d", qty=10, tipe="acak",
             created_at=1000),
], stock1d=100)
b.record_stock_ceiling("regular_1d", 0, tipe="acak")
b.po_regular_resume_once()
_by_id = {o["order_id"]: o for o in orders_now}
check("U3 sapuan: PO Acak + cuma Urut ready -> dikirim Urut",
      ("GSB-PO-U3", "po_sweep") in queue_calls
      and _by_id["GSB-PO-U3"]["status"] == "awaiting_admin"
      and _by_id["GSB-PO-U3"]["tipe"] == "urut",
      repr((queue_calls, _by_id["GSB-PO-U3"])))
check("U3b sapuan: PO Acak pindah ke Urut -> pembeli dikabari permintaan maaf",
      len(sent) == 1 and sent[0][0] == NEW
      and "Mohon maaf" in sent[0][1] and "Berurutan" in sent[0][1]
      and "sama saja" in sent[0][1],
      repr(sent))

# U4: PO Acak + Acak ready -> dikirim Acak, tanpa kabar.
reset_ceiling()
install_stubs([
    po_order("GSB-PO-U4", NEW, product="regular_1d", qty=10, tipe="acak",
             created_at=1000),
], stock1d=100)
b.record_stock_ceiling("regular_1d", 0, tipe="urut")
b.po_regular_resume_once()
_by_id = {o["order_id"]: o for o in orders_now}
check("U4 sapuan: PO Acak + Acak ready -> dikirim Acak, tanpa kabar",
      ("GSB-PO-U4", "po_sweep") in queue_calls
      and _by_id["GSB-PO-U4"]["tipe"] == "acak" and sent == [],
      repr((queue_calls, _by_id["GSB-PO-U4"], sent)))

# U5: PO Otomatis + cuma Random ready -> dikirim Random, TANPA kabar
# (pembeli memang pilih fleksibel).
reset_ceiling()
install_stubs([
    po_order("GSB-PO-U5", NEW, product="regular_1d", qty=10, tipe="otomatis",
             tipe_selected="otomatis", created_at=1000),
], stock1d=100)
b.record_stock_ceiling("regular_1d", 0, tipe="urut")
b.po_regular_resume_once()
_by_id = {o["order_id"]: o for o in orders_now}
check("U5 sapuan: PO Otomatis + cuma Random ready -> dikirim Random, tanpa kabar",
      ("GSB-PO-U5", "po_sweep") in queue_calls
      and _by_id["GSB-PO-U5"]["tipe"] == "acak" and sent == [],
      repr((queue_calls, _by_id["GSB-PO-U5"], sent)))

# U6: permintaan maaf sekali saja — antre gagal putaran pertama
# (kembali menunggu, tanpa kabar), berhasil putaran kedua -> tepat 1 kabar.
reset_ceiling()
install_stubs([
    po_order("GSB-PO-U6", NEW, product="regular_1d", qty=10, tipe="urut",
             tipe_selected="urut", created_at=1000),
], stock1d=100)
b.record_stock_ceiling("regular_1d", 0, tipe="urut")
_qcalls = [0]


def _flaky_q(oid, src):
    _qcalls[0] += 1
    if _qcalls[0] == 1:
        return False
    queue_calls.append((oid, src))
    return True


b._queue_fulfill = _flaky_q
b.po_regular_resume_once()
check("U6a sapuan: antre gagal putaran pertama -> kembali menunggu, tanpa kabar",
      orders_now[0]["status"] == "preorder_waiting"
      and queue_calls == [] and sent == [],
      repr((orders_now, queue_calls, sent)))
b.po_regular_resume_once()
_by_id = {o["order_id"]: o for o in orders_now}
check("U6b sapuan: putaran kedua berhasil -> dikirim Random + tepat 1 permintaan maaf",
      queue_calls == [("GSB-PO-U6", "po_sweep")]
      and _by_id["GSB-PO-U6"]["tipe"] == "acak"
      and len(sent) == 1 and "Mohon maaf" in sent[0][1],
      repr((queue_calls, _by_id["GSB-PO-U6"], sent)))

# ---------- P. Percobaan ulang (re-test) sapuan PO — pengganti probe cron (Sendy 7 Des 2026 13:24 WIB) ----------
# Masalah: kedua tipe terkunci batas belajar -> sapuan tidak pernah
# mencoba lagi sampai batas kedaluwarsa 12 jam, padahal supplier
# sudah restock. Dulu probe cron yang membuka (beli 10 akun palsu
# Rp1.500 per tipe). Sekarang sapuan mencoba lagi pakai order pembeli
# itu sendiri: katalog naik sejak batas dipelajari (atau batas sudah
# tua) -> antrekan create; gagal tidak dipungut biaya, berhasil
# membuka batas dan mengirim akun. Kunci (batas belajar) TETAP ADA
# sebagai peringatan di gerbang bayar — yang hilang hanya keharusan
# memanggil probe untuk membukanya.
def _po_both_locked(oid, base=None, stock1d=200):
    """Satu PO menunggu + kedua tipe terkunci 0. base=None: tanpa
    angka katalog saat dipelajari; base=N: katalog saat itu N."""
    reset_ceiling()
    install_stubs([
        po_order(oid, NEW, product="regular_1d", qty=10, tipe="urut",
                 created_at=1000),
    ], stock1d=stock1d)
    if base is None:
        b.record_stock_ceiling("regular_1d", 0, tipe="urut")
        b.record_stock_ceiling("regular_1d", 0, tipe="acak")
    else:
        b.record_stock_ceiling("regular_1d", 0, tipe="urut",
                               catalog_stock=base)
        b.record_stock_ceiling("regular_1d", 0, tipe="acak",
                               catalog_stock=base)


# P1: katalog naik 100 -> 200 sejak batas dipelajari -> re-test
# langsung diantrekan (tipe pilihan pembeli, tanpa kabar).
_po_both_locked("GSB-PO-R1", base=100, stock1d=200)
b.po_regular_resume_once()
_by_id = {o["order_id"]: o for o in orders_now}
check("P1 re-test: katalog naik -> PO diantrekan (bukan menunggu)",
      ("GSB-PO-R1", "po_sweep") in queue_calls
      and _by_id["GSB-PO-R1"]["status"] == "awaiting_admin",
      repr((queue_calls, _by_id["GSB-PO-R1"])))
check("P1b re-test: tipe yang dicoba = tipe pilihan (urut)",
      _by_id["GSB-PO-R1"]["tipe"] == "urut")
check("P1c re-test: flag po_retest + tipe tercatat",
      _by_id["GSB-PO-R1"].get("po_retest") is True
      and _by_id["GSB-PO-R1"].get("po_retest_tipe") == "urut")
check("P1d re-test: po_retest_at tercatat (untuk throttle)",
      isinstance(_by_id["GSB-PO-R1"].get("po_retest_at"), int)
      and _by_id["GSB-PO-R1"]["po_retest_at"] > 0)
check("P1e re-test: tipe sama dengan pilihan -> tanpa permintaan maaf",
      sent == [], repr(sent))

# P2: katalog tidak naik dari base tapi stok cukup untuk order -> retest (14 Des).
_po_both_locked("GSB-PO-R2", base=200, stock1d=200)
b.po_regular_resume_once()
check("P2 re-test: stok katalog cukup -> diantrekan walau tidak naik dari base",
      orders_now[0]["status"] == "awaiting_admin"
      and len(queue_calls) == 1, repr((orders_now, queue_calls)))

# P2b: katalog 0 -> tidak ada yang dicoba.
_po_both_locked("GSB-PO-R2b", base=0, stock1d=0)
b.po_regular_resume_once()
check("P2b re-test: katalog 0 -> tetap menunggu, tanpa antrean",
      orders_now[0]["status"] == "preorder_waiting"
      and queue_calls == [], repr((orders_now, queue_calls)))

# P3: batas baru tanpa 'base' -> belum saatnya (perilaku O4/U1 tetap).
_po_both_locked("GSB-PO-R3", base=None, stock1d=100)
b.po_regular_resume_once()
check("P3 re-test: batas baru tanpa base -> tetap menunggu",
      orders_now[0]["status"] == "preorder_waiting"
      and queue_calls == [], repr((orders_now, queue_calls)))

# P4: batas tanpa 'base' tapi sudah tua (700 detik) -> re-test jalan.
_po_both_locked("GSB-PO-R4", base=None, stock1d=100)
_data = b.load_stock_ceiling()
for _k in ("regular_1d:urut", "regular_1d:acak"):
    _data[_k]["at"] = int(time.time()) - 700
b._save_stock_ceiling(_data)
b.po_regular_resume_once()
_by_id = {o["order_id"]: o for o in orders_now}
check("P4 re-test: batas tua tanpa base -> PO diantrekan",
      ("GSB-PO-R4", "po_sweep") in queue_calls
      and _by_id["GSB-PO-R4"]["status"] == "awaiting_admin",
      repr((queue_calls, _by_id["GSB-PO-R4"])))

# P5: throttle — percobaan ulang kedua dalam 5 menit tidak jalan.
_po_both_locked("GSB-PO-R5", base=100, stock1d=200)
b.po_regular_resume_once()
check("P5a throttle: sapuan pertama antrekan re-test",
      queue_calls == [("GSB-PO-R5", "po_sweep")], repr(queue_calls))
_o = [o for o in orders_now if o["order_id"] == "GSB-PO-R5"][0]
_o["status"] = "preorder_waiting"  # simulasi: re-test gagal, kembali antre
b.po_regular_resume_once()
check("P5b throttle: sapuan kedua langsung sesudahnya -> diam (belum 5 menit)",
      queue_calls == [("GSB-PO-R5", "po_sweep")], repr(queue_calls))

# P6: bergantian — re-test kedua (setelah 400 detik) coba tipe lain.
_po_both_locked("GSB-PO-R6", base=100, stock1d=200)
b.po_regular_resume_once()
_by_id = {o["order_id"]: o for o in orders_now}
check("P6a re-test pertama: tipe urut (pilihan pembeli)",
      _by_id["GSB-PO-R6"]["tipe"] == "urut"
      and _by_id["GSB-PO-R6"].get("po_retest_tipe") == "urut")
_o = [o for o in orders_now if o["order_id"] == "GSB-PO-R6"][0]
_o["status"] = "preorder_waiting"
_o["po_retest_at"] = int(time.time()) - 400  # throttle lolos
b.po_regular_resume_once()
_by_id = {o["order_id"]: o for o in orders_now}
check("P6b re-test kedua: bergantian coba acak",
      queue_calls == [("GSB-PO-R6", "po_sweep"),
                      ("GSB-PO-R6", "po_sweep")]
      and _by_id["GSB-PO-R6"]["tipe"] == "acak"
      and _by_id["GSB-PO-R6"].get("po_retest_tipe") == "acak",
      repr((queue_calls, _by_id["GSB-PO-R6"])))

# P7: worker fulfill — flag po_retest mengabaikan batas di pra-cek.
# Tanpa flag, worker memantul di pra-cek (create TIDAK dipanggil).
# Dengan flag, worker memanggil create; gagal stok -> kembali antre
# (tanpa kredit), batas tercatat lagi.
_create_calls = []


def _recording_create(*a, **k):
    _create_calls.append((a, k))
    return {"ok": False, "json": {"error": {"code": "out_of_stock",
                                            "message": "stok regular 1 hari tidak cukup (tersedia 9)"}}}


reset_ceiling()
if os.path.exists(TMP_BAL):
    os.remove(TMP_BAL)
install_stubs([
    po_order("GSB-PO-R7", NEW, product="regular_1d", qty=10, tipe="urut",
             status="awaiting_admin", created_at=1000,
             new_order_notified=True),
], stock1d=100)
b.record_stock_ceiling("regular_1d", 0, tipe="urut")
b.record_stock_ceiling("regular_1d", 0, tipe="acak")
b.mm_create_order = _recording_create
_create_calls.clear()
b._fulfill_paid_order_inner("GSB-PO-R7", "po_sweep")
_o = [o for o in orders_now if o["order_id"] == "GSB-PO-R7"][0]
check("P7a worker tanpa flag: create TIDAK dipanggil (memantul di pra-cek)",
      _create_calls == [], repr(_create_calls))
check("P7b worker tanpa flag: PO kembali antre, tanpa kredit",
      _o["status"] == "preorder_waiting"
      and b.get_user_balance(NEW) == 0, repr(_o))

reset_ceiling()
if os.path.exists(TMP_BAL):
    os.remove(TMP_BAL)
install_stubs([
    po_order("GSB-PO-R7b", NEW, product="regular_1d", qty=10, tipe="urut",
             status="awaiting_admin", created_at=1000,
             new_order_notified=True, po_retest=True),
], stock1d=100)
b.record_stock_ceiling("regular_1d", 0, tipe="urut")
b.record_stock_ceiling("regular_1d", 0, tipe="acak")
b.mm_create_order = _recording_create
_create_calls.clear()
b._fulfill_paid_order_inner("GSB-PO-R7b", "po_sweep")
_o = [o for o in orders_now if o["order_id"] == "GSB-PO-R7b"][0]
check("P7c worker dengan flag: create DIPANGGIL (batas diabaikan)",
      len(_create_calls) == 1, repr(_create_calls))
check("P7d worker re-test gagal stok: kembali antre, tanpa kredit",
      _o["status"] == "preorder_waiting"
      and b.get_user_balance(NEW) == 0, repr(_o))
check("P7e worker re-test gagal: batas tercatat lagi (9)",
      b.get_stock_ceiling("regular_1d", "urut") == 9)
check("P7f worker re-test: flag dipakai sekali (sudah False)",
      _o.get("po_retest") is False, repr(_o))

# ---------- Q. Kabari saya kalau ready (Sendy 7 Des 2026: tiru MM) ----------
# Pembeli ketuk tombol di layar order yang habis -> masuk daftar tunggu
# produk itu (gratis). Begitu produk restock (efektif 0 -> >0), bot
# kabari dia sekali, lalu namanya dihapus. Tanpa menunggu ketiga
# Regular ready dan tanpa debounce broadcast (ini kabar yang dia
# minta sendiri, bukan broadcast).
TMP_WATCH = "/tmp/test_notify_watchlist.json"
TMP_SNAP = "/tmp/test_notify_snap.json"
if os.path.exists(TMP_WATCH):
    os.remove(TMP_WATCH)
_ORIG_WATCH = b.STOCK_WATCHLIST_FILE
b.STOCK_WATCHLIST_FILE = TMP_WATCH
_ORIG_SNAP = b.STOCK_FILE
b.STOCK_FILE = TMP_SNAP
# Bagian P meninggalkan batas belajar di file ceiling sementara —
# reset supaya layar order di sini diuji dari keadaan bersih.
reset_ceiling()


def _watch_now():
    return b._load_watchlist()


def _reset_watch():
    if os.path.exists(TMP_WATCH):
        os.remove(TMP_WATCH)


# Q1: layar order habis -> tombol Kabari saya muncul.
_reset_watch()
install_stubs([], stock1d=9)
b.show_gsuite_order(NEW, qty=10, dur="1")
check("Q1 layar order habis: tombol Kabari saya kalau ready ada",
      ("🔔 Kabari saya kalau ready", "notify:regular_1d")
      in buttons_of_last_edit(),
      repr(buttons_of_last_edit()))
check("Q1b layar order habis: tombol Pre-Order tetap ada di atasnya",
      [cb for _, cb in buttons_of_last_edit()].index("po_bayar")
      < [cb for _, cb in buttons_of_last_edit()].index("notify:regular_1d"),
      repr(buttons_of_last_edit()))

# Q2: layar order stok ada -> tombol Kabari saya TIDAK muncul.
_reset_watch()
install_stubs([], stock1d=100)
b.show_gsuite_order(NEW, qty=10, dur="1")
check("Q2 layar order stok ada: tanpa tombol Kabari saya",
      not any(cb.startswith("notify:") for _, cb in buttons_of_last_edit()),
      repr(buttons_of_last_edit()))

# Q3: ketuk Kabari saya -> terdaftar + pesan konfirmasi.
_reset_watch()
install_stubs([], stock1d=9)
b.handle_callback({"id": "q-n1", "data": "notify:regular_1d",
                   "message": {"message_id": 3, "chat": {"id": NEW}},
                   "from": {"username": "newuser"}})
check("Q3 ketuk Kabari saya: pembeli masuk daftar tunggu 1 Hari",
      _watch_now().get("regular_1d") == [NEW], repr(_watch_now()))
check("Q3b ketuk Kabari saya: pesan konfirmasi terkirim",
      any("Siap, begitu stok Regular 1 Hari ready, bot kabari kamu." in t
          for _, t, _ in sent),
      repr([t[:80] for _, t, _ in sent]))

# Q4: ketuk kedua kalinya -> tidak dobel, pesan sudah masuk daftar.
b.handle_callback({"id": "q-n2", "data": "notify:regular_1d",
                   "message": {"message_id": 4, "chat": {"id": NEW}},
                   "from": {"username": "newuser"}})
check("Q4 ketuk kedua: tidak dobel di daftar tunggu",
      _watch_now().get("regular_1d") == [NEW], repr(_watch_now()))
check("Q4b ketuk kedua: pesan sudah masuk daftar terkirim",
      any("sudah masuk daftar tunggu Regular 1 Hari" in t
          for _, t, _ in sent),
      repr([t[:80] for _, t, _ in sent]))

# Q5: sudah terdaftar -> layar order tampil "Kamu akan dikabari".
install_stubs([], stock1d=9)
b.show_gsuite_order(NEW, qty=10, dur="1")
check("Q5 sudah terdaftar: tombol jadi 'Kamu akan dikabari'",
      ("✅ Kamu akan dikabari", "notify:regular_1d")
      in buttons_of_last_edit(),
      repr(buttons_of_last_edit()))

# Q6: restock -> yang daftar dikabari sekali + dihapus; yang lain tidak.
_reset_watch()
install_stubs([], stock1d=100)
b.watchlist_add("regular_1d", NEW)
b.watchlist_add("regular_3d", OLD)
sent.clear()
check("Q6a kabar ready: terkirim ke 1 pembeli",
      b.watchlist_notify_ready("regular_1d", "Regular 1 Hari") == 1)
check("Q6b kabar ready: pesan ke pembeli yang daftar, bukan yang lain",
      len(sent) == 1 and sent[0][0] == NEW
      and "Stok Regular 1 Hari sudah ready!" in sent[0][1]
      and "Silakan order sekarang" in sent[0][1],
      repr(sent))
check("Q6c kabar ready: tombol Order 1 Hari di pesan",
      ("◈ Order 1 Hari", "po_list:1") in buttons_of_last_sent(),
      repr(buttons_of_last_sent()))
check("Q6d kabar ready: daftar 1 Hari kosong sesudah kabar",
      _watch_now().get("regular_1d") == [], repr(_watch_now()))
check("Q6e kabar ready: daftar 3 Hari utuh (produk lain tidak kena)",
      _watch_now().get("regular_3d") == [OLD], repr(_watch_now()))
sent.clear()
check("Q6f kabar ready kedua: diam (sudah tidak ada yang menunggu)",
      b.watchlist_notify_ready("regular_1d", "Regular 1 Hari") == 0
      and sent == [])

# Q7: hook sync — transisi restock 1 Hari memanggil kabar ready.
_reset_watch()
install_stubs([], stock1d=100)
b.watchlist_add("regular_1d", NEW)
if os.path.exists(TMP_SNAP):
    os.remove(TMP_SNAP)
b.save_stock_snapshot({
    "regular_1d": {"stock": 0, "eff_stock": 0, "available": True,
                   "name": "Regular 1 Hari"},
    "regular_3d": {"stock": 100, "eff_stock": 100, "available": True,
                   "name": "Regular 3 Hari"},
    "regular_7d": {"stock": 100, "eff_stock": 100, "available": True,
                   "name": "Regular 7 Hari"},
    "hotmail": {"stock": 100, "eff_stock": 100, "available": True,
                "name": "Hotmail"},
    "gxp_gpy": {"stock": 0, "eff_stock": 0, "available": True,
                "name": "GSuite X Payment GPY"},
})
_notified = []
_orig_notify = b.watchlist_notify_ready
b.watchlist_notify_ready = lambda pid, name: (
    _notified.append((pid, name)) or 1)
# Debounce broadcast dimatikan untuk tes ini (bukan yang diuji).
b._LAST_RESTOCK_BROADCAST_AT[0] = time.time()
b._sync_stock_once_inner(False)
b.watchlist_notify_ready = _orig_notify
check("Q7 hook sync: restock 1 Hari -> kabar ready dipanggil",
      _notified == [("regular_1d", "Regular 1 Hari")], repr(_notified))

# Q8: hook sync — tanpa transisi restock, kabar tidak dipanggil.
_reset_watch()
install_stubs([], stock1d=100)
b.watchlist_add("regular_1d", NEW)
b.save_stock_snapshot({
    "regular_1d": {"stock": 100, "eff_stock": 100, "available": True,
                   "name": "Regular 1 Hari"},
    "regular_3d": {"stock": 100, "eff_stock": 100, "available": True,
                   "name": "Regular 3 Hari"},
    "regular_7d": {"stock": 100, "eff_stock": 100, "available": True,
                   "name": "Regular 7 Hari"},
    "hotmail": {"stock": 100, "eff_stock": 100, "available": True,
                "name": "Hotmail"},
    "gxp_gpy": {"stock": 0, "eff_stock": 0, "available": True,
                "name": "GSuite X Payment GPY"},
})
_notified2 = []
b.watchlist_notify_ready = lambda pid, name: (
    _notified2.append((pid, name)) or 1)
b._LAST_RESTOCK_BROADCAST_AT[0] = time.time()
b._sync_stock_once_inner(False)
b.watchlist_notify_ready = _orig_notify
check("Q8 hook sync: stok tetap ada -> kabar tidak dipanggil",
      _notified2 == [], repr(_notified2))

if os.path.exists(TMP_WATCH):
    os.remove(TMP_WATCH)
b.STOCK_WATCHLIST_FILE = _ORIG_WATCH
if os.path.exists(TMP_SNAP):
    os.remove(TMP_SNAP)
b.STOCK_FILE = _ORIG_SNAP

if os.path.exists(TMP_CEIL):
    os.remove(TMP_CEIL)
b.STOCK_CEILING_FILE = _ORIG_CEIL
b._STOCK_CEILING_CACHE["at"] = 0
if os.path.exists(TMP_BAL):
    os.remove(TMP_BAL)
b.USER_BALANCES_FILE = _ORIG_BAL

print("%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
