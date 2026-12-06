"""Tests for Pengaman Maintenance ala MM (Sendy, 6 Des 2026 01:57 WIB,
" Kamu pake dan pasang Fitur itu, handle semuanya. Aku tidak mau tau.").
Mock-based, no RDP, no network, no Telegram. Run:
python3 test_maintenance_guard.py

Spec:
- Produk Regular dianggap MAINTENANCE (tutup untuk beli langsung)
  kalau: ada ceiling segar n < jumlah, stok katalog < jumlah, stok
  efektif (terbatas saldo) < jumlah, atau produk dijeda. Sama dengan
  kondisi menu tampil Habis.
- Di SEMUA gerbang bayar (buat order, QRIS dinamis, saldo, crypto):
  kalau maintenance, JANGAN buat order yang bisa dibayar dan JANGAN
  kirim pesan panjang lama. Sebagai gantinya: popup ALERT
  (answerCallbackQuery show_alert=True, ala MM) dengan teks singkat
  "Stok <produk> sedang habis. Silakan Pre-Order, akun dikirim begitu
  stok ready." + layar order tampil Habis + tombol Pre-Order.
- Otomatis jadi Pre-Order kalau terlanjur bayar lalu gagal stok:
  order SUDAH DIBAYAR yang gagal di MM dengan out_of_stock
  ("tersedia N", termasuk varian huruf kecil — pengenalan
  case-insensitive + cocok pola "tersedia N") JANGAN dikredit ke
  dompet. Ubah jadi PRE-ORDER (preorder_waiting + po_regular=True),
  uang tetap dipegang untuk antrean, sapuan buatkan begitu stok ready.
  HANYA out_of_stock yang dikonversi; gagal terminal lain (502, API
  error, saldo kurang, dsb) TETAP dikredit (aturan tanpa-retry).
- GXP tidak kena pengaman ini (tetap manual).
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b
# Audit mendalam 7 Des 2026, area 5: pin file data ke /tmp supaya
# tes tidak pernah menyentuh file data asli di folder repo.
b.PRICE_TIER_FILE = "/tmp/test_maintenance_guard_tier.json"
b.USER_BALANCES_FILE = "/tmp/test_maintenance_guard_balances.json"
b.REFERRALS_FILE = "/tmp/test_maintenance_guard_referrals.json"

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
POPUP_TEXT = "Stok Regular 1 Hari sedang habis. Silakan Pre-Order, akun dikirim begitu stok ready."

CATALOG = [
    {"id": "regular_1d", "name": "Regular 1 Hari", "stock": 9,
     "raw_stock": 9, "available": True, "price_per_account": 150},
    {"id": "regular_3d", "name": "Regular 3 Hari", "stock": 100,
     "raw_stock": 100, "available": True, "price_per_account": 350},
    {"id": "regular_7d", "name": "Regular 7 Hari", "stock": 100,
     "raw_stock": 100, "available": True, "price_per_account": 550},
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
    return "GSB-MG-%04d" % _order_seq[0]


def install_stubs(orders, stock1d=9):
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
    b.get_products = lambda force=False: [dict(p) for p in CATALOG] if stock1d == 9 else [
        dict(p, stock=100, raw_stock=100) if p["id"] == "regular_1d" else dict(p)
        for p in CATALOG]
    b.get_prefs = lambda chat_id: {}
    b.get_state = fake_get_state
    b.set_state = fake_set_state
    b.clear_state = lambda chat_id: state_store.pop(str(chat_id), None)
    b.is_paused = lambda product_id: False
    b.load_balance_snapshot = lambda: 1000000
    b.mm_get_account = lambda: {"ok": True,
                                "json": {"data": {"balance": 1000000}}}
    # Jalur QRIS di test env: Karuhun aktif (seperti live), iPaymu mati.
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


def popup_calls():
    """Semua answerCallbackQuery show_alert=True yang terkirim."""
    return [(m, bd) for m, bd in tg_calls
            if m == "answerCallbackQuery" and (bd or {}).get("show_alert")]


def all_sent_buttons():
    """Semua tombol dari semua pesan terkirim."""
    out = []
    for _, _, kb in sent:
        for row in (kb or {}).get("inline_keyboard") or []:
            for btn in row:
                out.append((btn.get("text"), btn.get("callback_data")))
    return out


def buttons_of_last_edit():
    kb = edits[-1][2] or {}
    out = []
    for row in kb.get("inline_keyboard") or []:
        for btn in row:
            out.append((btn.get("text"), btn.get("callback_data")))
    return out


def paid_order(oid, chat_id=NEW, qty=10, status="awaiting_admin", **kw):
    o = {"order_id": oid, "buyer_chat_id": chat_id, "buyer_username": "u%d" % chat_id,
         "product": "regular_1d", "product_name": "Regular 1 Hari",
         "quantity": qty, "modal_total": 150 * qty, "sell_each": 200,
         "sell_total": 200 * qty, "manual_total": 200 * qty + 105,
         "pay_total": 200 * qty + 105, "karuhun_amount": 200 * qty + 110,
         "tipe": "acak", "status": status, "created_at": int(time.time()),
         "paid_source": "karuhun", "new_order_notified": True,
         "processing_message_id": 55, "accounts": []}
    o.update(kw)
    return o


# Ceiling + balances sementara.
TMP_CEIL = "/tmp/test_maintenance_guard_ceiling.json"
if os.path.exists(TMP_CEIL):
    os.remove(TMP_CEIL)
_ORIG_CEIL = b.STOCK_CEILING_FILE
b.STOCK_CEILING_FILE = TMP_CEIL
TMP_BAL = "/tmp/test_maintenance_guard_balances.json"
if os.path.exists(TMP_BAL):
    os.remove(TMP_BAL)
_ORIG_BAL = b.USER_BALANCES_FILE
b.USER_BALANCES_FILE = TMP_BAL


def reset_ceiling():
    if os.path.exists(TMP_CEIL):
        os.remove(TMP_CEIL)
    b._STOCK_CEILING_CACHE["at"] = 0


# ---------- (f) pengenalan out_of_stock — dulu, supaya jelas ----------
check("F1 kode out_of_stock huruf kecil dikenali",
      b._is_mm_out_of_stock("out_of_stock", "stok habis") is True)
check("F2 kode OUT_OF_STOCK huruf besar dikenali (case-insensitive)",
      b._is_mm_out_of_stock("OUT_OF_STOCK", "stok tidak cukup (tersedia 4)") is True)
check("F3 varian huruf kecil 'out_of_stock stok ... (tersedia 9)' dikenali",
      b._is_mm_out_of_stock(
          "", "out_of_stock stok regular 1 hari tidak cukup (tersedia 9)") is True)
check("F4 kode out_of_stock tanpa angka tetap dikenali",
      b._is_mm_out_of_stock("out_of_stock", "") is True)
check("F5 'tersedia N' tanpa kode non-stok dikenali (fallback pola)",
      b._is_mm_out_of_stock("", "stok tidak cukup (tersedia 9)") is True)
check("F6 insufficient_balance + 'tersedia 5' BUKAN stok habis",
      b._is_mm_out_of_stock("insufficient_balance", "saldo kurang (tersedia 5)") is False)
check("F7 api_error berisi kode insufficient_balance BUKAN stok habis",
      b._is_mm_out_of_stock("", "insufficient_balance saldo kurang (tersedia 5)") is False)
check("F8 http_502 BUKAN stok habis",
      b._is_mm_out_of_stock("http_502", "gateway timeout") is False)
check("F9 invalid_api_key BUKAN stok habis",
      b._is_mm_out_of_stock("invalid_api_key", "kunci salah") is False)
check("F10 pesan biasa tanpa kode/pola BUKAN stok habis",
      b._is_mm_out_of_stock("", "stok habis") is False
      and b._is_mm_out_of_stock("", "") is False)
check("F11 teks popup maintenance persis (maks ~200 karakter)",
      b.MAINTENANCE_POPUP_TEXT % "Regular 1 Hari" == POPUP_TEXT
      and len(POPUP_TEXT) <= 200)

# ---------- (a) tekan Bayar saat maintenance -> tanpa order, popup ----------
reset_ceiling()
install_stubs([], stock1d=9)
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 10,
                                   "dur": "1", "tipe": "otomatis"}}
b._set_current_callback_query_id("test-qid-a")
b.create_order_and_show_qris(NEW, "newuser")
check("A1 tekan Bayar stok habis: TIDAK ada order yang dibuat",
      len(orders_now) == 0, repr(orders_now))
check("A2 tekan Bayar stok habis: TIDAK ada pesan panjang",
      not any("Coba paket lain" in t or "sedang HABIS" in t
              or "stok live" in t or "/stok" in t
              for _, t, _ in sent),
      repr([t[:80] for _, t, _ in sent]))
check("A3 tekan Bayar stok habis: popup ALERT terpanggil 1x, teks persis",
      len(popup_calls()) == 1
      and popup_calls()[0][1].get("callback_query_id") == "test-qid-a"
      and popup_calls()[0][1].get("text") == POPUP_TEXT
      and popup_calls()[0][1].get("show_alert") is True,
      repr(popup_calls()))
check("A4 tekan Bayar stok habis: layar order tampil ulang + tombol Pre-Order",
      any(cb == "po_bayar" for _, cb in buttons_of_last_edit()),
      repr(buttons_of_last_edit()))
b._set_current_callback_query_id(None)
# Tanpa callback aktif: layar tetap tampil, tanpa popup.
reset_ceiling()
install_stubs([], stock1d=9)
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 10,
                                   "dur": "1", "tipe": "otomatis"}}
b.create_order_and_show_qris(NEW, "newuser")
check("A5 tanpa callback aktif: layar PO tampil, tanpa popup",
      popup_calls() == []
      and any(cb == "po_bayar" for _, cb in buttons_of_last_edit()))

# ---------- (b) gerbang QRIS menolak saat maintenance ----------
reset_ceiling()
install_stubs([paid_order("GSB-MG-Q", status="awaiting_payment_choice")],
              stock1d=9)
_o = orders_now[0]
b._set_current_callback_query_id("test-qid-q")
check("B1 gerbang QRIS stok habis -> False, order batal, tanpa QRIS",
      b.show_dynamic_qris(NEW, _o, orders_now) is False
      and _o["status"] == "cancelled"
      and karuhun_calls == [],
      repr((_o["status"], karuhun_calls)))
check("B2 gerbang QRIS stok habis -> popup + layar PO, tanpa pesan panjang",
      len(popup_calls()) == 1
      and popup_calls()[0][1].get("text") == POPUP_TEXT
      and any(cb == "po_bayar" for _, cb in buttons_of_last_edit())
      and not any("sedang HABIS" in t or "Coba paket lain" in t
                  for _, t, _ in sent),
      repr((popup_calls(), buttons_of_last_edit(), sent)))
b._set_current_callback_query_id(None)
# Gerbang QRIS dilewati untuk order PO (is_po).
reset_ceiling()
install_stubs([paid_order("GSB-MG-QP", status="awaiting_payment_choice",
                          is_po=True, po_regular=True)], stock1d=9)
_o = orders_now[0]
b.show_karuhun_qris = lambda cid, order, orders: (
    order.update({"status": "awaiting_karuhun"}) or True)
check("B3 gerbang QRIS dilewati untuk order PO (is_po)",
      b.show_dynamic_qris(NEW, _o, orders_now) is True
      and _o["status"] == "awaiting_karuhun",
      repr(_o))

# ---------- (b) gerbang saldo menolak saat maintenance ----------
reset_ceiling()
if os.path.exists(TMP_BAL):
    os.remove(TMP_BAL)
install_stubs([paid_order("GSB-MG-S", status="awaiting_payment_choice",
                          manual_total=2005, pay_total=2005)],
              stock1d=9)
b._credit_balance(NEW, 10000, "topup tes")
_o = orders_now[0]
b._set_current_callback_query_id("test-qid-s")
check("B4 gerbang saldo stok habis -> False, order batal, saldo utuh",
      b.pay_with_balance(NEW, "GSB-MG-S") is False
      and orders_now[0]["status"] == "cancelled"
      and b.get_user_balance(NEW) == 10000
      and queue_calls == [],
      repr((orders_now[0]["status"], b.get_user_balance(NEW), queue_calls)))
check("B5 gerbang saldo stok habis -> popup + layar PO, tanpa pesan panjang",
      len(popup_calls()) == 1
      and popup_calls()[0][1].get("text") == POPUP_TEXT
      and any(cb == "po_bayar" for _, cb in buttons_of_last_edit())
      and not any("sedang HABIS" in t or "Coba paket lain" in t
                  for _, t, _ in sent),
      repr((popup_calls(), buttons_of_last_edit(), sent)))
b._set_current_callback_query_id(None)

# ---------- (b) gerbang crypto menolak saat maintenance ----------
reset_ceiling()
install_stubs([paid_order("GSB-MG-C", status="awaiting_payment_choice")],
              stock1d=9)
_o = orders_now[0]
b._set_current_callback_query_id("test-qid-c")
check("B6 gerbang crypto stok habis -> False, order batal",
      b._crypto_stock_gate(NEW, _o) is False
      and _o["status"] == "cancelled",
      repr(_o))
check("B7 gerbang crypto stok habis -> popup + layar PO, tanpa pesan panjang",
      len(popup_calls()) == 1
      and popup_calls()[0][1].get("text") == POPUP_TEXT
      and any(cb == "po_bayar" for _, cb in buttons_of_last_edit())
      and not any("sedang HABIS" in t or "Coba paket lain" in t
                  for _, t, _ in sent),
      repr((popup_calls(), buttons_of_last_edit(), sent)))
b._set_current_callback_query_id(None)
# Gerbang crypto dilewati untuk order PO.
reset_ceiling()
install_stubs([paid_order("GSB-MG-CP", status="awaiting_payment_choice",
                          is_po=True, po_regular=True)], stock1d=9)
check("B8 gerbang crypto dilewati untuk order PO (is_po)",
      b._crypto_stock_gate(NEW, orders_now[0]) is True
      and orders_now[0]["status"] == "awaiting_payment_choice")

# ---------- (c) order berbayar gagal out_of_stock -> jadi PO ----------
reset_ceiling()
if os.path.exists(TMP_BAL):
    os.remove(TMP_BAL)
install_stubs([paid_order("GSB-MG-F", auto_paid=True)], stock1d=100)
b.mm_create_order = lambda *a, **k: {
    "ok": False, "json": {"error": {"code": "out_of_stock",
                                    "message": "stok regular 1 hari tidak cukup (tersedia 9)"}}}
b._fulfill_paid_order_inner("GSB-MG-F", "karuhun")
_o = orders_now[0]
check("C1 gagal out_of_stock -> status preorder_waiting + po_regular",
      _o["status"] == "preorder_waiting"
      and _o.get("po_regular") is True, repr(_o))
check("C2 gagal out_of_stock -> TIDAK ada kredit dompet (saldo 0)",
      b.get_user_balance(NEW) == 0)
check("C3 gagal out_of_stock -> pesan konversi terkirim TEPAT 1x",
      sum("otomatis jadi Pre-Order" in t for _, t, _ in sent) == 1,
      repr([t[:80] for _, t, _ in sent]))
check("C4 gagal out_of_stock -> pesan konversi ada tombol Batalkan + Antri",
      any(cb == "po_cancel:GSB-MG-F" for _, cb in all_sent_buttons())
      and any(cb == "po_queue" for _, cb in all_sent_buttons()),
      repr(all_sent_buttons()))

# ---------- (d) batal PO hasil konversi -> kredit penuh ----------
b.handle_callback({"id": "q-mg-cancel", "data": "po_cancel:GSB-MG-F",
                   "message": {"message_id": 7, "chat": {"id": NEW}},
                   "from": {"username": "newuser"}})
b.handle_callback({"id": "q-mg-cancel-yes", "data": "po_cancel_yes:GSB-MG-F",
                   "message": {"message_id": 8, "chat": {"id": NEW}},
                   "from": {"username": "newuser"}})
_o = orders_now[0]
check("D1 batal PO hasil konversi -> refunded + kredit penuh karuhun_amount",
      _o["status"] == "refunded"
      and b.get_user_balance(NEW) == 2110,  # karuhun_amount 200*10+110
      repr((_o, b.get_user_balance(NEW))))

# ---------- (e) gagal non-stok -> tetap kredit, TIDAK jadi PO ----------
reset_ceiling()
if os.path.exists(TMP_BAL):
    os.remove(TMP_BAL)
install_stubs([paid_order("GSB-MG-N", auto_paid=True)], stock1d=100)
b.mm_create_order = lambda *a, **k: {
    "ok": False, "json": {"error": {"code": "invalid_request",
                                    "message": "email tidak valid"}}}
b._fulfill_paid_order_inner("GSB-MG-N", "karuhun")
_o = orders_now[0]
check("E1 gagal invalid_request -> refunded + kredit 2110, BUKAN PO",
      _o["status"] == "refunded"
      and not _o.get("po_regular")
      and b.get_user_balance(NEW) == 2110,
      repr((_o, b.get_user_balance(NEW))))
check("E2 gagal invalid_request -> TIDAK ada pesan konversi PO",
      not any("otomatis jadi Pre-Order" in t for _, t, _ in sent))
# Gagal saldo reseller (402) juga tetap kredit, bukan PO.
reset_ceiling()
if os.path.exists(TMP_BAL):
    os.remove(TMP_BAL)
install_stubs([paid_order("GSB-MG-N2", auto_paid=True)], stock1d=100)
b.mm_create_order = lambda *a, **k: {
    "ok": False, "json": {"error": {"code": "insufficient_balance",
                                    "message": "saldo kurang (tersedia 5)"}}}
b._fulfill_paid_order_inner("GSB-MG-N2", "karuhun")
_o = orders_now[0]
check("E3 gagal insufficient_balance -> refunded + kredit, BUKAN PO",
      _o["status"] == "refunded"
      and not _o.get("po_regular")
      and b.get_user_balance(NEW) == 2110,
      repr((_o, b.get_user_balance(NEW))))
check("E4 gagal insufficient_balance -> batas stok TIDAK tercatat",
      b.get_stock_ceiling("regular_1d") is None)

# ---------- (g) jawaban callback TEPAT SATU KALI (review, 6 Des) --------
# Telegram hanya menerima satu answerCallbackQuery per callback_query_id;
# jawaban kedua gagal 400 'query is too old...'. Dulu handle_callback
# menjawab polos di awal, lalu gerbang maintenance menjawab lagi dengan
# popup — popup tidak pernah tampil. Sekarang cabang bayar ditunda
# jawabannya dan menjawab tepat satu kali (popup kalau maintenance,
# polos kalau tidak).
def answer_calls():
    return [(m, bd) for m, bd in tg_calls if m == "answerCallbackQuery"]


# G1-G2: popup dulu, polos sesudahnya diam.
reset_ceiling()
install_stubs([], stock1d=9)
b._set_current_callback_query_id("test-qid-g1")
b._reset_callback_answered()
check("G1 popup dulu -> terkirim 1x",
      b._answer_maintenance_popup("Regular 1 Hari") is True
      and len(popup_calls()) == 1, repr(popup_calls()))
check("G2 polos sesudah popup -> diam, total jawaban tetap 1",
      b._answer_callback_plain_once() is False
      and len(answer_calls()) == 1, repr(answer_calls()))
b._set_current_callback_query_id(None)

# G3-G4: polos dulu, popup sesudahnya diam (skenario bug lama).
reset_ceiling()
install_stubs([], stock1d=9)
b._set_current_callback_query_id("test-qid-g3")
b._reset_callback_answered()
check("G3 polos dulu -> terkirim 1x",
      b._answer_callback_once() is True
      and len(answer_calls()) == 1, repr(answer_calls()))
check("G4 popup sesudah polos -> diam, total jawaban tetap 1",
      b._answer_maintenance_popup("Regular 1 Hari") is False
      and len(answer_calls()) == 1, repr(answer_calls()))
b._set_current_callback_query_id(None)

# G5: handle_callback "bayar" saat maintenance -> TEPAT 1 jawaban,
# dan itu popup alert (bukan polos).
reset_ceiling()
install_stubs([], stock1d=9)
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 10,
                                   "dur": "1", "tipe": "otomatis"}}
b.handle_callback({"id": "test-qid-g5", "data": "bayar",
                   "message": {"message_id": 1, "chat": {"id": NEW}},
                   "from": {"username": "newuser", "first_name": "New"}})
check("G5 Bayar maintenance via handle_callback: 1 jawaban, popup alert",
      len(answer_calls()) == 1
      and answer_calls()[0][1].get("show_alert") is True
      and answer_calls()[0][1].get("text") == POPUP_TEXT
      and len(orders_now) == 0,
      repr((answer_calls(), orders_now)))

# G6: handle_callback "bayar" saat stok ada -> TEPAT 1 jawaban polos.
reset_ceiling()
install_stubs([], stock1d=100)
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 10,
                                   "dur": "1", "tipe": "otomatis"}}
b.handle_callback({"id": "test-qid-g6", "data": "bayar",
                   "message": {"message_id": 1, "chat": {"id": NEW}},
                   "from": {"username": "newuser", "first_name": "New"}})
check("G6 Bayar stok ada via handle_callback: 1 jawaban polos, order dibuat",
      len(answer_calls()) == 1
      and not (answer_calls()[0][1] or {}).get("show_alert")
      and not (answer_calls()[0][1] or {}).get("text")
      and len(orders_now) == 1,
      repr((answer_calls(), orders_now)))

# G7: callback biasa (noop) -> 1 jawaban polos seperti dulu.
reset_ceiling()
install_stubs([], stock1d=100)
b.handle_callback({"id": "test-qid-g7", "data": "noop",
                   "message": {"message_id": 1, "chat": {"id": NEW}},
                   "from": {"username": "newuser", "first_name": "New"}})
check("G7 callback noop: 1 jawaban polos",
      len(answer_calls()) == 1
      and not (answer_calls()[0][1] or {}).get("show_alert"),
      repr(answer_calls()))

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
