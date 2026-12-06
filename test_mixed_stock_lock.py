"""Tests for the mixed-stock lock (Sendy, 6 Des 2026 22:08 WIB).
Mock-based, no RDP, no network, no Telegram.
Run: python3 test_mixed_stock_lock.py

Incident (6 Des 2026 21:58 WIB, order -033, Edward0xx): Regular 1 Hari
x10 promo Rp1.900 dibayar via QRIS, lalu gagal di supplier dan jadi
Pre-Order. Log membuktikan penyebabnya:
  21:58:58 karuhun poll terbayar, penuhi order
  21:59:02 batas stok regular_1d:acak = 6 (dari MM)
  21:59:02 'out_of_stock stok regular 1 hari tidak cukup (tersedia 6).'
Katalog MM saat itu menampilkan 11 — TAPI 11 itu TOTAL campuran
Urut+Random, bukan stok satu tipe. Gerbang bayar menganggap Random
punya seluruh 11 (tidak ada batas belajar untuk Random), padahal
Random cuma punya 6 dan Urut sudah 0 (batas segar). Aturan Sendy:
"kalau ada 11 itu campuran antara urut dan random harusnya nggak
bisa kecuali 11 itu full urut atau random."

Fix (kunci campuran):
- effective_stock(..., strict=True): satu tipe Regular tanpa batas
  belajar segar hanya dianggap punya SETENGAH total katalog (total
  terbagi dua tipe). Batas belajar yang ada tetap menang (bukti).
- _resolve_tipe(..., strict=True) dipakai SEMUA gerbang bayar
  (layar order, buat order, QRIS dinamis, saldo). Sapuan PO dan
  fulfill TIDAK strict: mereka yang membuktikan stok lewat percobaan
  create ke supplier, supaya antrean PO tetap bisa dipenuhi.
- Produk satu pool (Hotmail, YouTube B, GXP) tidak kena cap ini;
  tampilan menu (tanpa tipe) juga tidak berubah.
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b
# Audit mendalam 7 Des 2026, area 5: pin file data ke /tmp supaya
# tes tidak pernah menyentuh file data asli di folder repo.
b.PRICE_TIER_FILE = "/tmp/test_mixed_stock_lock_tier.json"
b.USER_BALANCES_FILE = "/tmp/test_mixed_stock_lock_balances.json"
b.REFERRALS_FILE = "/tmp/test_mixed_stock_lock_referrals.json"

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
    {"id": "regular_1d", "name": "Regular 1 Hari", "stock": 11,
     "raw_stock": 11, "available": True, "price_per_account": 150},
    {"id": "regular_3d", "name": "Regular 3 Hari", "stock": 100,
     "raw_stock": 100, "available": True, "price_per_account": 350},
    {"id": "regular_7d", "name": "Regular 7 Hari", "stock": 100,
     "raw_stock": 100, "available": True, "price_per_account": 550},
    {"id": "hotmail", "name": "Hotmail/Outlook", "stock": 275,
     "raw_stock": 275, "available": True, "price_per_account": 800},
]

# ---------- stubs (mirip test_maintenance_guard) ----------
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
    return "GSB-MX-%04d" % _order_seq[0]


def install_stubs(orders, stock1d=11):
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
    b.get_products = lambda force=False: [
        dict(p, stock=stock1d, raw_stock=stock1d)
        if p["id"] == "regular_1d" else dict(p) for p in CATALOG]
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


def popup_calls():
    return [(m, bd) for m, bd in tg_calls
            if m == "answerCallbackQuery" and (bd or {}).get("show_alert")]


def buttons_of_last_edit():
    kb = edits[-1][2] or {}
    out = []
    for row in kb.get("inline_keyboard") or []:
        for btn in row:
            out.append((btn.get("text"), btn.get("callback_data")))
    return out


def paid_order(oid, chat_id=NEW, qty=10, status="awaiting_payment_choice",
               **kw):
    o = {"order_id": oid, "buyer_chat_id": chat_id,
         "buyer_username": "u%d" % chat_id,
         "product": "regular_1d", "product_name": "Regular 1 Hari",
         "quantity": qty, "modal_total": 150 * qty, "sell_each": 200,
         "sell_total": 200 * qty, "manual_total": 200 * qty + 105,
         "pay_total": 200 * qty + 105, "karuhun_amount": 200 * qty + 110,
         "tipe": "acak", "status": status, "created_at": int(time.time()),
         "paid_source": "karuhun", "new_order_notified": True,
         "processing_message_id": 55, "accounts": []}
    o.update(kw)
    return o


TMP_CEIL = "/tmp/test_mixed_stock_lock_ceiling.json"
if os.path.exists(TMP_CEIL):
    os.remove(TMP_CEIL)
_ORIG_CEIL = b.STOCK_CEILING_FILE
b.STOCK_CEILING_FILE = TMP_CEIL
TMP_TIER = "/tmp/test_mixed_stock_lock_price_tier.json"
with open(TMP_TIER, "w") as _f:
    json.dump({}, _f)
_ORIG_TIER = b.PRICE_TIER_FILE
b.PRICE_TIER_FILE = TMP_TIER


def write_ceiling(data):
    with open(TMP_CEIL, "w") as f:
        json.dump(data, f)
    b._STOCK_CEILING_CACHE["at"] = 0


def reset_ceiling():
    if os.path.exists(TMP_CEIL):
        os.remove(TMP_CEIL)
    b._STOCK_CEILING_CACHE["at"] = 0


def prod(pid="regular_1d", stock=11):
    for p in CATALOG:
        if p["id"] == pid:
            return dict(p, stock=stock, raw_stock=stock)
    return None


NOW = int(time.time())
CEIL_URUT_0 = {"regular_1d:urut": {"n": 0, "at": NOW}}

# ================= A. effective_stock strict =================
reset_ceiling()
check("A1 strict tanpa batas: 11 -> 5 (setengah total)",
      b.effective_stock(prod(), None, "acak", strict=True) == 5,
      repr(b.effective_stock(prod(), None, "acak", strict=True)))
check("A2 tidak strict tanpa batas: 11 tetap 11",
      b.effective_stock(prod(), None, "acak") == 11)
write_ceiling({"regular_1d:acak": {"n": 6, "at": NOW}})
check("A3 strict DENGAN batas 6: batas menang, 6 (tidak dibagi dua)",
      b.effective_stock(prod(), None, "acak", strict=True) == 6)
write_ceiling(CEIL_URUT_0)
check("A4 strict DENGAN batas 0: 0",
      b.effective_stock(prod(), None, "urut", strict=True) == 0)
reset_ceiling()
check("A5 strict Hotmail (satu pool): 275 tetap 275, tidak kena cap",
      b.effective_stock(prod("hotmail", 275), None, "urut",
                        strict=True) == 275)
check("A6 strict tanpa tipe (menu): 11 tetap 11, tampilan tidak berubah",
      b.effective_stock(prod(), None, None, strict=True) == 11)
check("A7 strict katalog 500: 250 (stok sehat tidak terganggu)",
      b.effective_stock(prod(stock=500), None, "acak", strict=True) == 250)
check("A8 strict + saldo kecil: min(5, 1000//150=6) = 5",
      b.effective_stock(prod(), 1000, "acak", strict=True) == 5)

# ================= B. _resolve_tipe strict =================
reset_ceiling()
write_ceiling(CEIL_URUT_0)  # situasi -033: Urut 0 segar, Random tanpa batas
check("B1 skenario -033 strict: katalog 11, qty 10 -> TIDAK ada tipe",
      b._resolve_tipe(prod(), 10, "otomatis", None, strict=True)
      == (None, None),
      repr(b._resolve_tipe(prod(), 10, "otomatis", None, strict=True)))
check("B2 skenario -033 TIDAK strict (sapuan/fulfill): Random, pindah",
      b._resolve_tipe(prod(), 10, "otomatis", None) == ("acak", "urut"),
      repr(b._resolve_tipe(prod(), 10, "otomatis", None)))
reset_ceiling()
check("B3 strict tanpa batas, qty 5: 11//2=5 cukup -> Urut",
      b._resolve_tipe(prod(), 5, "otomatis", None, strict=True)
      == ("urut", None))
check("B4 strict stok sehat 500, qty 50 -> Urut",
      b._resolve_tipe(prod(stock=500), 50, "otomatis", None, strict=True)
      == ("urut", None))
write_ceiling({"regular_1d:urut": {"n": 0, "at": NOW},
               "regular_1d:acak": {"n": 6, "at": NOW}})
check("B5 strict batas 6 vs 0, qty 5 -> Random (batas = bukti), pindah",
      b._resolve_tipe(prod(), 5, "otomatis", None, strict=True)
      == ("acak", "urut"))
check("B6 strict batas 6 vs 0, qty 10 -> TIDAK ada tipe",
      b._resolve_tipe(prod(), 10, "otomatis", None, strict=True)
      == (None, None))
reset_ceiling()
check("B7 strict Hotmail 275, qty 200 -> tetap bisa (tanpa cap)",
      b._resolve_tipe(prod("hotmail", 275), 200, "urut", None,
                      strict=True) == ("urut", None))

# ================= C. gerbang buat order (skenario -033) =================
reset_ceiling()
write_ceiling(CEIL_URUT_0)
install_stubs([], stock1d=11)
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 10,
                                   "dur": "1", "tipe": "otomatis"}}
b._set_current_callback_query_id("test-qid-mx")
b.create_order_and_show_qris(NEW, "newuser")
check("C1 skenario -033 di gerbang buat order: TIDAK ada order dibuat",
      len(orders_now) == 0, repr(orders_now))
check("C2 skenario -033: popup maintenance 1x, teks persis",
      len(popup_calls()) == 1
      and popup_calls()[0][1].get("text") == POPUP_TEXT
      and popup_calls()[0][1].get("show_alert") is True,
      repr(popup_calls()))
check("C3 skenario -033: layar order tampil ulang + tombol Pre-Order",
      any(cb == "po_bayar" for _, cb in buttons_of_last_edit()),
      repr(buttons_of_last_edit()))
b._set_current_callback_query_id(None)
# Stok sehat: order tetap bisa dibuat.
reset_ceiling()
install_stubs([], stock1d=100)
state_store[str(NEW)] = {"draft": {"product": "regular_1d", "quantity": 10,
                                   "dur": "1", "tipe": "otomatis"}}
b.create_order_and_show_qris(NEW, "newuser")
check("C4 stok sehat (katalog 100): order dibuat, tanpa popup",
      len(orders_now) == 1 and popup_calls() == [],
      repr((len(orders_now), popup_calls())))

# ================= D. gerbang QRIS (skenario -033) =================
reset_ceiling()
write_ceiling(CEIL_URUT_0)
install_stubs([paid_order("GSB-MX-Q")], stock1d=11)
_o = orders_now[0]
b._set_current_callback_query_id("test-qid-mxq")
check("D1 gerbang QRIS skenario -033 -> False, order batal, tanpa QRIS",
      b.show_dynamic_qris(NEW, _o, orders_now) is False
      and _o["status"] == "cancelled"
      and karuhun_calls == [],
      repr((_o["status"], karuhun_calls)))
check("D2 gerbang QRIS skenario -033 -> popup + layar PO",
      len(popup_calls()) == 1
      and popup_calls()[0][1].get("text") == POPUP_TEXT
      and any(cb == "po_bayar" for _, cb in buttons_of_last_edit()),
      repr((popup_calls(), buttons_of_last_edit())))
b._set_current_callback_query_id(None)
# Stok sehat: QRIS jalan (tipe pindah Urut, switch line terkirim).
reset_ceiling()
install_stubs([paid_order("GSB-MX-Q2")], stock1d=100)
_o = orders_now[0]
b.show_karuhun_qris = lambda cid, order, orders: (
    order.update({"status": "awaiting_karuhun"}) or True)
check("D3 gerbang QRIS stok sehat -> True, QRIS dibuat",
      b.show_dynamic_qris(NEW, _o, orders_now) is True
      and _o["status"] == "awaiting_karuhun",
      repr(_o))

print()
print("PASS %s, FAIL %s" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED: %s" % FAIL)
    sys.exit(1)

# Pulihkan.
b.STOCK_CEILING_FILE = _ORIG_CEIL
b.PRICE_TIER_FILE = _ORIG_TIER
if os.path.exists(TMP_CEIL):
    os.remove(TMP_CEIL)
if os.path.exists(TMP_TIER):
    os.remove(TMP_TIER)
