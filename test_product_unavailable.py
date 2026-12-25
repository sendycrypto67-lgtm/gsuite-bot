"""Tests for product_unavailable handling (9 Des 2026).
Mock-based, no network, no Telegram, no real MM create. Run:
python3 test_product_unavailable.py

Latar (terverifikasi dari orders.json + log VPS 9 Des 2026):
- 3 order berbayar Regular 1 Hari gagal di MM create dengan error
  code `product_unavailable`, pesan "produk regular 1 hari sedang
  tidak tersedia.", padahal katalog MM menampilkan stok 3949.
  Ketiganya terlanjur dikredit ke dompet karena recognizer
  _is_mm_out_of_stock tidak mengenal kode itu.
- Setelah perbaikan, product_unavailable diperlakukan sejajar
  out_of_stock: order berbayar non-PO jadi Pre-Order (uang tetap
  dipegang untuk antrean), order PO kembali antre — BUKAN dikredit.
- Batas stok TIDAK dipelajari dari product_unavailable tanpa angka
  'tersedia N': pesannya bukan bukti stok dan katalog justru bilang
  stok ada; ceiling 0 palsu akan mengunci tipe 12 jam.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b
# Pin SEMUA file data yang dibaca kode ke fixture /tmp.
b.USER_BALANCES_FILE = "/tmp/test_product_unavailable_balances.json"
b.REFERRALS_FILE = "/tmp/test_product_unavailable_referrals.json"
b.STOCK_CEILING_FILE = "/tmp/test_product_unavailable_ceiling.json"
b.DOMAIN_CAP_FILE = "/tmp/test_product_unavailable_domain_caps.json"
b.DAILY_COUNT_FILE = "/tmp/test_product_unavailable_daily_count.json"

PASS = []
FAIL = []


def check(name, cond, extra=""):
    if cond:
        PASS.append(name)
        print("PASS %s" % name)
    else:
        FAIL.append(name)
        print("FAIL %s %s" % (name, extra))


NEW = 222222
MSG_LIVE = "produk regular 1 hari sedang tidak tersedia."

CATALOG = [
    {"id": "regular_1d", "name": "Regular 1 Hari", "stock": 3949,
     "raw_stock": 3949, "available": True, "price_per_account": 150},
    {"id": "regular_3d", "name": "Regular 3 Hari", "stock": 1446,
     "raw_stock": 1446, "available": True, "price_per_account": 350},
    {"id": "regular_7d", "name": "Regular 7 Hari", "stock": 867,
     "raw_stock": 867, "available": True, "price_per_account": 550},
]

# ---------- stubs ----------
sent = []
edits = []
tg_calls = []
queue_calls = []
karuhun_calls = []
state_store = {}
orders_now = []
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
    return "GSB-PU-%04d" % _order_seq[0]


def install_stubs(orders):
    global orders_now
    orders_now = [dict(o) for o in orders]
    state_store.clear()
    sent.clear()
    edits.clear()
    tg_calls.clear()
    queue_calls.clear()
    karuhun_calls.clear()
    _order_seq[0] = 0
    b.load_orders = lambda: [dict(o) for o in orders_now]
    b.save_orders = fake_save_orders
    b.save_one_order = fake_save_one
    b.new_order_id = fake_new_order_id
    b.get_products = lambda force=False: [dict(p) for p in CATALOG]
    b.get_prefs = lambda chat_id: {}
    b.get_state = fake_get_state
    b.set_state = fake_set_state
    b.clear_state = lambda chat_id: state_store.pop(str(chat_id), None)
    b.is_paused = lambda product_id: False
    b.load_balance_snapshot = lambda: 1000000
    b.mm_get_account = lambda: {"ok": True,
                                "json": {"data": {"balance": 1000000}}}
    b.KARUHUN_ENABLED = True
    b.IPAYMU_ENABLED = False
    b.send_message = lambda cid, text, reply_markup=None, parse_mode=None: (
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
    b.karuhun_create_transaction = lambda *a, **k: (
        karuhun_calls.append(a) or {"ok": False, "json": {}})


def paid_order(oid, chat_id=NEW, qty=10, status="awaiting_admin", **kw):
    o = {"order_id": oid, "buyer_chat_id": chat_id, "buyer_username": "u%d" % chat_id,
         "product": "regular_1d", "product_name": "Regular 1 Hari",
         "quantity": qty, "modal_total": 150 * qty, "sell_each": 240,
         "sell_total": 240 * qty, "manual_total": 240 * qty + 105,
         "pay_total": 240 * qty + 105, "karuhun_amount": 240 * qty + 110,
         "tipe": "acak", "status": status, "created_at": int(time.time()),
         "paid_source": "karuhun", "new_order_notified": True,
         "processing_message_id": 55, "accounts": []}
    o.update(kw)
    return o


def reset_state_files():
    for f in (b.STOCK_CEILING_FILE, b.DOMAIN_CAP_FILE,
              b.USER_BALANCES_FILE, b.DAILY_COUNT_FILE):
        if os.path.exists(f):
            os.remove(f)
    b._STOCK_CEILING_CACHE["at"] = 0
    b._DOMAIN_CAP_CACHE["at"] = 0


# ---------- (R) pengenalan product_unavailable ----------
check("R1 kode product_unavailable dikenali (pesan live 9 Des)",
      b._is_mm_out_of_stock("product_unavailable", MSG_LIVE) is True)
check("R2 kode PRODUCT_UNAVAILABLE huruf besar dikenali",
      b._is_mm_out_of_stock("PRODUCT_UNAVAILABLE", MSG_LIVE) is True)
check("R3 kode di dalam api_error dikenali",
      b._is_mm_out_of_stock(
          "", "product_unavailable " + MSG_LIVE) is True)
check("R4 out_of_stock tetap dikenali",
      b._is_mm_out_of_stock("out_of_stock", "stok tidak cukup (tersedia 9)") is True)
check("R5 insufficient_balance BUKAN stok habis",
      b._is_mm_out_of_stock("insufficient_balance", "saldo kurang (tersedia 5)") is False)
check("R6 invalid_api_key BUKAN stok habis",
      b._is_mm_out_of_stock("invalid_api_key", "kunci salah") is False)
check("R7 http_502 BUKAN stok habis",
      b._is_mm_out_of_stock("http_502", "gateway timeout") is False)
check("R8 still_processing BUKAN stok habis",
      b._is_mm_out_of_stock("still_processing", "masih diproses") is False)
check("R9 pesan stok habis internal = stok habis, pesan kosong bukan",
      b._is_mm_out_of_stock("", "stok GSuite Regular 1 Hari habis") is True
      and b._is_mm_out_of_stock("", "") is False)
check("R10 pesan 'tidak tersedia' TANPA kode product_unavailable BUKAN stok habis",
      b._is_mm_out_of_stock("", MSG_LIVE) is False)

# ---------- (N) note_mm_out_of_stock: tanpa angka -> TIDAK catat ----------
reset_state_files()
b.note_mm_out_of_stock("regular_1d", "product_unavailable", MSG_LIVE, "acak", 3949)
check("N1 product_unavailable tanpa angka: ceiling TIDAK tercatat",
      b.get_stock_ceiling("regular_1d", "acak", 3949) is None
      and b.get_stock_ceiling("regular_1d") is None,
      repr(b.load_stock_ceiling()))
check("N2 product_unavailable tanpa angka: domain cap TIDAK tercatat",
      b.load_domain_caps() == {}, repr(b.load_domain_caps()))
# Kontras: out_of_stock DENGAN angka tetap mencatat (perilaku lama).
reset_state_files()
b.note_mm_out_of_stock("regular_1d", "out_of_stock",
                       "stok regular 1 hari tidak cukup (tersedia 9)", "acak", 3949)
check("N3 out_of_stock (tersedia 9): ceiling 9 TERCATAT (perilaku lama)",
      b.get_stock_ceiling("regular_1d", "acak", 3949) == 9,
      repr(b.load_stock_ceiling()))
# Kontras: product_unavailable DENGAN angka -> angka itu bukti nyata.
reset_state_files()
b.note_mm_out_of_stock("regular_1d", "product_unavailable",
                       "produk tidak tersedia (tersedia 4)", "acak", 3949)
check("N4 product_unavailable (tersedia 4): ceiling 4 tercatat",
      b.get_stock_ceiling("regular_1d", "acak", 3949) == 4,
      repr(b.load_stock_ceiling()))

# ---------- (F) order berbayar gagal create product_unavailable -> PO ----------
reset_state_files()
install_stubs([paid_order("GSB-PU-F", auto_paid=True)])
b.mm_create_order = lambda *a, **k: {
    "ok": False, "json": {"error": {"code": "product_unavailable",
                                    "message": MSG_LIVE}}}
b._fulfill_paid_order_inner("GSB-PU-F", "karuhun")
_o = orders_now[0]
check("F1 gagal product_unavailable -> status preorder_waiting + po_regular",
      _o["status"] == "preorder_waiting"
      and _o.get("po_regular") is True, repr(_o))
check("F2 gagal product_unavailable -> TIDAK ada kredit dompet (saldo 0)",
      b.get_user_balance(NEW) == 0, repr(b.get_user_balance(NEW)))
check("F3 gagal product_unavailable -> pesan konversi terkirim TEPAT 1x",
      sum("otomatis jadi Pre-Order" in t for _, t, _ in sent) == 1,
      repr([t[:80] for _, t, _ in sent]))
check("F4 gagal product_unavailable -> ceiling TIDAK tercatat",
      b.get_stock_ceiling("regular_1d") is None,
      repr(b.load_stock_ceiling()))

# ---------- (P) order PO gagal create product_unavailable -> kembali antre ----------
reset_state_files()
install_stubs([paid_order("GSB-PU-P", auto_paid=True, po_regular=True,
                          is_po=True)])
b.mm_create_order = lambda *a, **k: {
    "ok": False, "json": {"error": {"code": "product_unavailable",
                                    "message": MSG_LIVE}}}
b._fulfill_paid_order_inner("GSB-PU-P", "karuhun")
_o = orders_now[0]
check("P1 PO gagal product_unavailable -> tetap preorder_waiting",
      _o["status"] == "preorder_waiting"
      and _o.get("po_regular") is True, repr(_o))
check("P2 PO gagal product_unavailable -> TIDAK ada kredit dompet",
      b.get_user_balance(NEW) == 0, repr(b.get_user_balance(NEW)))

# ---------- (S) sapuan kredit: failed_api product_unavailable -> PO ----------
reset_state_files()
install_stubs([paid_order("GSB-PU-S", auto_paid=True, status="failed_api",
                          api_error="product_unavailable " + MSG_LIVE)])
b._find_unclaimed_mm_order = lambda *a, **k: None
b._resolve_failed_paid_order(orders_now[0])
_o = orders_now[0]
check("S1 sapuan failed_api product_unavailable -> preorder_waiting + po_regular",
      _o["status"] == "preorder_waiting"
      and _o.get("po_regular") is True, repr(_o))
check("S2 sapuan failed_api product_unavailable -> TIDAK ada kredit dompet",
      b.get_user_balance(NEW) == 0, repr(b.get_user_balance(NEW)))

# ---------- (W) sapuan preorder: trx gagal product_unavailable -> kembali antre ----------
reset_state_files()
install_stubs([paid_order("GSB-PU-W", auto_paid=True, status="preorder_waiting",
                          po_regular=True, is_po=True, trx_id="TRX-PU-1")])
b._poll_mm_order_once = lambda trx: (
    "failed", {"error": {"code": "product_unavailable", "message": MSG_LIVE}})
b._resolve_preorder_waiting(orders_now[0])
_o = orders_now[0]
check("W1 sapuan preorder trx gagal product_unavailable -> tetap preorder_waiting, trx dihapus",
      _o["status"] == "preorder_waiting"
      and _o.get("trx_id") is None, repr(_o))
check("W2 sapuan preorder trx gagal product_unavailable -> TIDAK ada kredit dompet",
      b.get_user_balance(NEW) == 0, repr(b.get_user_balance(NEW)))

# ---------- (E) kontras: gagal non-stok tetap dikredit, BUKAN PO ----------
reset_state_files()
install_stubs([paid_order("GSB-PU-E", auto_paid=True)])
b.mm_create_order = lambda *a, **k: {
    "ok": False, "json": {"error": {"code": "invalid_request",
                                    "message": "email tidak valid"}}}
b._fulfill_paid_order_inner("GSB-PU-E", "karuhun")
_o = orders_now[0]
check("E1 gagal invalid_request -> refunded + kredit, BUKAN PO",
      _o["status"] == "refunded"
      and not _o.get("po_regular")
      and b.get_user_balance(NEW) == 2510,  # karuhun_amount 240*10+110
      repr((_o, b.get_user_balance(NEW))))
check("E2 gagal invalid_request -> TIDAK ada pesan konversi PO",
      not any("otomatis jadi Pre-Order" in t for _, t, _ in sent))

# ---------- bersih-bersih (proses tes terpisah, cukup hapus fixture) ----------
reset_state_files()

print("%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
