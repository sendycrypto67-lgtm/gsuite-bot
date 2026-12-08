"""Tests for pengingat kadaluarsa + langganan otomatis
(Sendy 7 Des 2026 06:41 WIB). Voucher umum + poin loyalitas
DIHAPUS 9 Des 2026 (perintah Sendy: untung bersih minimal
Rp50.000 per Rp100.000 modal) — bagiannya dihapus dari file ini.
Harga langganan = harga list; profit dihitung dari harga list.

Mock-based, no RDP, no network, no Telegram. Run: python3 test_four_features.py
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

PASS = []
FAIL = []


def check(name, ok, extra=""):
    if ok:
        PASS.append(name)
        print("PASS %s" % name)
    else:
        FAIL.append(name)
        print("FAIL %s %s" % (name, extra))


NEW = 111111
OLD = 222222
MOD = 5310306538
ADMIN = 581445854

TMP_TIER = "/tmp/test_4f_tier.json"
TMP_BAL = "/tmp/test_4f_balances.json"
TMP_SUB = "/tmp/test_4f_subscriptions.json"
for _f, _orig in ((TMP_TIER, b.PRICE_TIER_FILE), (TMP_BAL, b.USER_BALANCES_FILE),
                  (TMP_SUB, b.SUBSCRIPTIONS_FILE)):
    pass
b.PRICE_TIER_FILE = TMP_TIER
b.USER_BALANCES_FILE = TMP_BAL
b.SUBSCRIPTIONS_FILE = TMP_SUB
# Audit mendalam kedua 7 Des 2026: pin juga file yang dibaca fungsi
# ASLI (bukan fake) saat tes ditulis ulang — ceiling (dipakai
# _resolve_tipe), daily count (next_daily_order_no), states
# (_subscription_fire memulihkan draf via load/save_states).
TMP_CEIL = "/tmp/test_4f_ceiling.json"
TMP_DAILY = "/tmp/test_4f_daily.json"
TMP_STATES = "/tmp/test_4f_states.json"
b.STOCK_CEILING_FILE = TMP_CEIL
b.DAILY_COUNT_FILE = TMP_DAILY
b.STATES_FILE = TMP_STATES
TMP_CREATE = "/tmp/test_4f_create_count.json"
b.DAILY_CREATE_COUNT_FILE = TMP_CREATE
# Fungsi asli yang diganti fake oleh install_stubs — disimpan di sini
# supaya tes yang ditulis ulang bisa memakai yang asli.
_REAL_CREATE = b.create_order_and_show_qris
_REAL_PAY = b.pay_with_balance
_REAL_MM_ACCOUNT = b.mm_get_account
_REAL_MM_CREATE = b.mm_create_order

CATALOG = [
    {"id": "regular_1d", "name": "Regular 1 Hari", "stock": 100, "raw_stock": 100,
     "available": True, "price_per_account": 150},
    {"id": "regular_3d", "name": "Regular 3 Hari", "stock": 100, "raw_stock": 100,
     "available": True, "price_per_account": 350},
    {"id": "regular_7d", "name": "Regular 7 Hari", "stock": 100, "raw_stock": 100,
     "available": True, "price_per_account": 550},
    {"id": "hotmail", "name": "Hotmail", "stock": 500, "raw_stock": 500,
     "available": True, "price_per_account": 800},
    {"id": "gxp_gpy", "name": "GSuite X Payment GPY", "stock": 0, "raw_stock": 0,
     "available": True, "price_per_account": 1000, "pre_order": True},
]

# ---------- stubs ----------
sent = []
edits = []
state_store = {}
orders_now = []
_test_seq = [0]
pay_calls = []
create_calls = []
pay_result = [True]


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


def install_stubs(orders):
    global orders_now
    orders_now = list(orders)
    state_store.clear()
    sent.clear()
    edits.clear()
    pay_calls[:] = []
    create_calls[:] = []
    b.load_orders = lambda: list(orders_now)
    b.save_orders = lambda orders: _set_orders(list(orders))
    b.save_one_order = lambda o: _save_one(o)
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
    b.send_document = lambda *a, **k: {"ok": True}
    b.delete_message = lambda cid, mid: {"ok": True}
    b.mm_get_account = lambda: {"ok": False,
                                "json": {"error": {"code": 401, "message": "x"}}}
    b.load_users = lambda: {str(NEW): {"username": "newuser"},
                            str(OLD): {"username": "olduser"}}
    b.create_order_and_show_qris = fake_create_order
    b.pay_with_balance = fake_pay_with_balance


def _set_orders(orders):
    global orders_now
    orders_now = list(orders)


def _save_one(o):
    global orders_now
    for i, x in enumerate(orders_now):
        if x.get("order_id") == o.get("order_id"):
            orders_now[i] = dict(o)
            return
    orders_now.append(dict(o))


def fake_create_order(chat_id, username, is_po=False, show_payment=True,
                      skip_coupon=False):
    _test_seq[0] += 1
    draft = state_store.get(str(chat_id), {}).get("draft") or {}
    pid = draft.get("product")
    qty = draft.get("quantity") or 0
    prod = next((p for p in CATALOG if p["id"] == pid), None)
    sell = b.sell_price_for_user(pid, qty, chat_id) if prod else 0
    modal = (prod or {}).get("price_per_account", 0) * qty
    topup = modal * 7 // 100 if b.user_price_tier(chat_id) == "old" else 0
    order = {"order_id": "GSB-TEST-%d" % _test_seq[0],
             "buyer_chat_id": chat_id, "buyer_username": username,
             "product": pid, "product_name": (prod or {}).get("name"),
             "quantity": qty, "modal_total": modal,
             "sell_each": sell, "sell_total": sell * qty,
             "topup_cost": topup, "manual_total": sell * qty + topup,
             "pay_total": sell * qty + topup, "pay_fee": 0,
             "price_tier": b.user_price_tier(chat_id),
             "status": "awaiting_payment_choice",
             "created_at": int(time.time()), "is_po": bool(is_po),
             "tipe": draft.get("tipe") or "otomatis"}
    orders_now.append(order)
    create_calls.append(order["order_id"])
    return order


def fake_pay_with_balance(chat_id, order_id):
    pay_calls.append((chat_id, order_id))
    return bool(pay_result[0])


def reset_files():
    for p in (TMP_TIER, TMP_BAL, TMP_SUB,
              TMP_CEIL, TMP_DAILY, TMP_STATES, TMP_CREATE):
        if os.path.exists(p):
            os.remove(p)


def set_tier_file(grandfathered=(), flipped=()):
    b._save_price_tier({"grandfathered": {str(c): True for c in grandfathered},
                        "flipped": {str(c): True for c in flipped}})


def set_balance(cid, amount):
    bals = b._load_balances()
    bals.setdefault("users", {})[str(cid)] = {"balance": amount}
    b._save_json(b.USER_BALANCES_FILE, bals)


def done_order(cid, pid="regular_7d", qty=50, pay=39000, modal=27500,
               created=None, expires=None):
    o = {"order_id": "GSB-DONE-%s-%s" % (cid, pid),
         "buyer_chat_id": cid, "product": pid,
         "product_name": "Regular 7 Hari" if pid == "regular_7d" else pid,
         "quantity": qty, "status": "done", "pay_total": pay,
         "manual_total": pay, "modal_total": modal,
         "created_at": int(created if created is not None else time.time())}
    if expires is not None:
        o["expires_at"] = expires
    return o


# ---------- 10. langganan: buat + validasi ----------
reset_files()
install_stubs([])
sub, err = b.subscription_create(NEW, "regular_7d", 50)
check("S1 langganan 7d x50 dibuat: interval 7, next_due ~7 hari lagi",
      sub is not None and sub["interval_days"] == 7
      and 6 * 86400 < sub["next_due"] - sub["dibuat"] <= 7 * 86400
      and sub["status"] == "aktif", repr(sub))
sub2, err2 = b.subscription_create(NEW, "regular_7d", 20)
check("S2 satu produk satu langganan aktif (duplikat ditolak)",
      sub2 is None and err2 is not None, str(err2))
sub3, err3 = b.subscription_create(NEW, "hotmail", 200)
check("S3 Hotmail tidak bisa dilanggan", sub3 is None, str(err3))
sub4, err4 = b.subscription_create(NEW, "regular_1d", 5)
check("S4 jumlah < 10 ditolak", sub4 is None, str(err4))
sub5, err5 = b.subscription_create(NEW, "regular_1d", 20)
check("S5 produk lain boleh (1d x20, interval 1)",
      sub5 is not None and sub5["interval_days"] == 1, repr(sub5))

# ---------- 11. langganan: sapuan jatuh tempo ----------
# Audit mendalam kedua 7 Des 2026: S6/S7/S12 lama memakai
# fake_create_order/fake_pay_with_balance yang meniru perilaku
# (tidak pernah menjalankan fungsi asli, tidak ada assert saldo
# berubah). Sekarang memakai create_order_and_show_qris +
# pay_with_balance ASLI (hanya mm_get_account yang di-stub ok,
# seperti test lain) + assert saldo benar-benar terpotong.
reset_files()
install_stubs([])
set_tier_file()
set_balance(NEW, 100000)
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": 1000000}}}
b.create_order_and_show_qris = _REAL_CREATE
b.pay_with_balance = _REAL_PAY
sub, _ = b.subscription_create(NEW, "regular_7d", 50)
# buat jatuh tempo sekarang
_data = b._load_subscriptions()
_data["subscriptions"][0]["next_due"] = int(time.time()) - 10
b._save_subscriptions(_data)
n = b.subscription_sweep_once()
_sub = b._load_subscriptions()["subscriptions"][0]
_made = [o for o in orders_now
         if o.get("order_id") == _sub.get("last_order_id")]
check("S6 sapuan (fungsi asli): 1 langganan diproses, order dibuat + dibayar saldo",
      n == 1 and len(_made) == 1
      and _made[0].get("manual_total") == 43500
      and _made[0].get("modal_total") == 27500
      and _made[0].get("status") in ("awaiting_admin", "preorder_waiting")
      and _made[0].get("auto_paid") is True
      and b.get_user_balance(NEW) == 100000 - 43500
      and _sub["last_order_id"] == _made[0]["order_id"],
      repr((_made, b.get_user_balance(NEW), _sub)))
check("S7 next_due maju 7 hari dari sekarang (tanpa kejar ketinggalan)",
      6 * 86400 < _sub["next_due"] - int(time.time()) <= 7 * 86400,
      _sub["next_due"] - int(time.time()))
check("S8 pembeli dikabari langganan jalan",
      any("Langganan jalan" in t for _, t, _ in sent))
# saldo kurang -> lewati + kabari sekali, tanpa order
reset_files()
install_stubs([])
set_tier_file()
set_balance(NEW, 1000)
sub, _ = b.subscription_create(NEW, "regular_7d", 50)
_data = b._load_subscriptions()
_data["subscriptions"][0]["next_due"] = int(time.time()) - 10
b._save_subscriptions(_data)
n = b.subscription_sweep_once()
_sub = b._load_subscriptions()["subscriptions"][0]
check("S9 saldo kurang: tidak ada order, kabari sekali, next_due maju",
      n == 0 and len(create_calls) == 0
      and any("dilewati siklus ini: saldo kamu kurang" in t for _, t, _ in sent)
      and _sub["next_due"] > int(time.time()), repr(_sub))
# pesanan aktif -> lewati tanpa order baru
reset_files()
install_stubs([{"order_id": "GSB-PEND-1", "buyer_chat_id": NEW,
                "product": "regular_1d", "quantity": 20,
                "status": "awaiting_payment_choice",
                "created_at": int(time.time())}])
set_tier_file()
sub, _ = b.subscription_create(NEW, "regular_7d", 50)
_data = b._load_subscriptions()
_data["subscriptions"][0]["next_due"] = int(time.time()) - 10
b._save_subscriptions(_data)
n = b.subscription_sweep_once()
check("S10 ada pesanan aktif: langganan dilewati, tidak ada order baru",
      n == 0 and len(create_calls) == 0)
# belum jatuh tempo -> diam
reset_files()
install_stubs([])
set_tier_file()
sub, _ = b.subscription_create(NEW, "regular_7d", 50)
n = b.subscription_sweep_once()
check("S11 belum jatuh tempo: sapuan 0, tidak ada order",
      n == 0 and len(create_calls) == 0)
# bayar gagal -> order baru dibatalkan (tidak nyangkut)
# (fungsi asli: hanya pemotong saldo yang dibuat gagal — fault
# injection satu primitif, bukan fake seluruh alur bayar)
reset_files()
install_stubs([])
set_tier_file()
set_balance(NEW, 100000)
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": 1000000}}}
b.create_order_and_show_qris = _REAL_CREATE
b.pay_with_balance = _REAL_PAY
_real_debit = b._debit_balance_for_order
b._debit_balance_for_order = lambda *a, **k: False
sub, _ = b.subscription_create(NEW, "regular_7d", 50)
_data = b._load_subscriptions()
_data["subscriptions"][0]["next_due"] = int(time.time()) - 10
b._save_subscriptions(_data)
b.subscription_sweep_once()
b._debit_balance_for_order = _real_debit
_made = [o for o in orders_now if o.get("product") == "regular_7d"]
check("S12 bayar gagal: order baru dibatalkan, next_due tetap maju, saldo utuh",
      _made and _made[0]["status"] == "cancelled"
      and b._load_subscriptions()["subscriptions"][0]["next_due"] > int(time.time())
      and b.get_user_balance(NEW) == 100000,
      repr(_made))
# harga langganan = harga list (diskon lama dihapus 9 Des 2026)
reset_files()
install_stubs([done_order(OLD)])
set_tier_file()
check("S13 harga langganan 7d = harga list 870 (diskon lama dihapus 9 Des 2026)",
      b.sell_price_for_user("regular_7d", 50, OLD) == 870)
check("S14 expected charge 7d x50 = 43500 (tanpa topup tier baru)",
      b._subscription_expected_charge(OLD, "regular_7d", 50, CATALOG[2]) == 43500)
# batal via callback
reset_files()
install_stubs([])
sub, _ = b.subscription_create(NEW, "regular_7d", 50)
b.handle_callback({"id": "q1", "data": "sub:cancel_yes:%s" % sub["id"],
                   "message": {"message_id": 5, "chat": {"id": NEW}},
                   "from": {"username": "newuser"}})
check("S15 batal via callback: status dibatalkan",
      b._load_subscriptions()["subscriptions"][0]["status"] == "dibatalkan")

# ---------- 12. pengingat kadaluarsa ----------
reset_files()
install_stubs([])
NOW = int(time.time())
# habis 12 jam lagi (dari expires_at ISO)
import datetime as _dt
_exp12 = _dt.datetime.fromtimestamp(NOW + 12 * 3600, _dt.timezone.utc).isoformat()
o1 = done_order(NEW, "regular_7d", 50, pay=39000, modal=27500,
                created=NOW - 6 * 86400, expires=_exp12)
install_stubs([o1])
n = b.expiry_reminder_sweep_once(NOW)
check("R1 habis 12 jam lagi -> 1 pengingat terkirim + flag",
      n == 1 and orders_now[0].get("expiry_reminded")
      and any("hampir habis" in t for _, t, _ in sent), repr(sent))
n = b.expiry_reminder_sweep_once(NOW)
check("R2 sapuan kedua: tidak kirim ulang (sekali per order)",
      n == 0)
# habis 30 jam lagi -> belum waktunya
_exp30 = _dt.datetime.fromtimestamp(NOW + 30 * 3600, _dt.timezone.utc).isoformat()
o2 = done_order(NEW, "regular_7d", 50, pay=39000, modal=27500,
                created=NOW - 6 * 86400, expires=_exp30)
install_stubs([o2])
check("R3 habis 30 jam lagi -> belum diingatkan",
      b.expiry_reminder_sweep_once(NOW) == 0)
# sudah habis -> tidak diingatkan
_exp_past = _dt.datetime.fromtimestamp(NOW - 3600, _dt.timezone.utc).isoformat()
o3 = done_order(NEW, "regular_7d", 50, pay=39000, modal=27500,
                created=NOW - 8 * 86400, expires=_exp_past)
install_stubs([o3])
check("R4 sudah habis -> tidak diingatkan",
      b.expiry_reminder_sweep_once(NOW) == 0)
# fallback created_at + durasi (tanpa expires_at): 7d dibuat 6,5 hari lalu
o4 = done_order(NEW, "regular_7d", 50, pay=39000, modal=27500,
                created=NOW - int(6.5 * 86400))
install_stubs([o4])
check("R5 tanpa expires_at: fallback created+7 hari -> diingatkan",
      b.expiry_reminder_sweep_once(NOW) == 1)
# Hotmail tidak punya masa aktif
o5 = done_order(NEW, "hotmail", 200, pay=254000, modal=160000,
                created=NOW - 30 * 86400)
install_stubs([o5])
check("R6 Hotmail tidak diingatkan (tanpa masa aktif)",
      b.expiry_reminder_sweep_once(NOW) == 0)
# order belum done tidak diingatkan
o6 = done_order(NEW, "regular_7d", 50, pay=39000, modal=27500,
                created=NOW - 6 * 86400, expires=_exp12)
o6["status"] = "awaiting_karuhun"
install_stubs([o6])
check("R7 order belum done tidak diingatkan",
      b.expiry_reminder_sweep_once(NOW) == 0)
# tombol order ulang = reorder:<order_id>
install_stubs([o1])
o1.pop("expiry_reminded", None)
b.expiry_reminder_sweep_once(NOW)
_last = sent[-1]
check("R8 pengingat bawa tombol Order Lagi (reorder:<id>)",
      any("reorder:%s" % o1["order_id"] in (btn.get("callback_data") or "")
          for row in (_last[2] or {}).get("inline_keyboard", []) for btn in row),
      repr(_last[2]))

# ---------- 13. profit per akun tetap benar ----------
# Diskon lama dihapus 9 Des 2026: harga jual = harga list, untung
# dihitung dari fungsi bot asli + modal katalog asli + biaya all-in
# (modal x 1,082).
reset_files()
install_stubs([])
set_tier_file()
_sell = b.sell_price_for_user("regular_1d", 20, NEW)
_modal_each = next(p["price_per_account"] for p in CATALOG
                   if p["id"] == "regular_1d")
_all_in_20 = _modal_each * 20 * 1082 // 1000
check("F1 harga list 1d baru: jual 240/akun, untung 77,70/akun",
      _sell == 240 and round(_sell - _all_in_20 / 20, 2) == 77.70,
      "sell=%s all_in_20=%s" % (_sell, _all_in_20))
_sell7 = b.sell_price_for_user("regular_7d", 50, NEW)
_modal7 = next(p["price_per_account"] for p in CATALOG
               if p["id"] == "regular_7d")
_all_in_7 = _modal7 * 20 * 1082 // 1000
check("F2 harga list 7d baru: jual 870/akun, untung 274,90/akun",
      _sell7 == 870 and round(_sell7 - _all_in_7 / 20, 2) == 274.90,
      "sell=%s all_in=%s" % (_sell7, _all_in_7))
# F3: jalur ASLI — buat order 7d x50 lewat create_order_and_show_qris
# asli, cek manual_total/pay_total list dan modal_total tetap.
reset_files()
install_stubs([])
set_tier_file()
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": 1000000}}}
b.create_order_and_show_qris = _REAL_CREATE
b.pay_with_balance = _REAL_PAY
state_store[str(NEW)] = {"draft": {"product": "regular_7d", "quantity": 50,
                                   "dur": "7", "tipe": "otomatis"}}
_o3 = b.create_order_and_show_qris(NEW, "newuser")
check("F3 order asli 7d x50 dibuat (manual 43500 list, modal 27500)",
      _o3 is not None and _o3.get("manual_total") == 43500
      and _o3.get("modal_total") == 27500, repr(_o3))

# ---------- 14. alur callback + input ----------
def cb(data, cid, username="newuser"):
    b.handle_callback({"id": "q1", "data": data,
                       "message": {"message_id": 5, "chat": {"id": cid}},
                       "from": {"id": cid, "username": username}})


reset_files()
install_stubs([])
set_tier_file()
cb("sub:new", NEW)
check("C1 sub:new tampilkan pilih produk",
      "Buat Langganan" in edits[-1][1]
      and any("Regular 7 Hari" in (btn.get("text") or "")
              for row in (edits[-1][2] or {}).get("inline_keyboard", [])
              for btn in row))
cb("sub:prod:regular_7d", NEW)
check("C2 sub:prod tampilkan pilih jumlah",
      "Buat Langganan" in edits[-1][1] and "7 Hari" in edits[-1][1])
cb("sub:qty:regular_7d:50", NEW)
check("C3 sub:qty tampilkan konfirmasi + harga siklus Rp43.500 (pengguna baru = harga list)",
      "Konfirmasi Langganan" in edits[-1][1] and "Rp43.500" in edits[-1][1],
      edits[-1][1][:400])
cb("sub:confirm:regular_7d:50", NEW)
_subs = b._load_subscriptions()["subscriptions"]
check("C4 sub:confirm buat langganan aktif + kabari",
      len(_subs) == 1 and _subs[0]["product"] == "regular_7d"
      and _subs[0]["quantity"] == 50
      and any("Langganan aktif" in t for _, t, _ in sent))
cb("sub:list", NEW)
check("C5 sub:list tampilkan langganan aktif",
      "Regular 7 Hari" in edits[-1][1] and "50 akun" in edits[-1][1])
# menu utama ada tombol Akun Saya; Langganan keluar ke beranda, Testimoni
# masuk ke Akun Saya (tukar posisi, Sendy 8 Des 2026 11:53 WIB)
reset_files()
install_stubs([])
_kb = b.main_menu_keyboard(NEW)
_flat = [btn.get("text") for row in _kb["inline_keyboard"] for btn in row]
check("C11 menu utama ada tombol Akun Saya + Langganan di beranda",
      "👤 Akun Saya" in _flat and "🔁 Langganan" in _flat, repr(_flat))
edits.clear()
b.show_account(NEW)
_flat_acc = [btn.get("text") for row in
             (edits[-1][2] or {}).get("inline_keyboard", []) for btn in row]
check("C11b menu Akun Saya ada tombol Testimoni, Langganan sudah keluar",
      "⭐ Testimoni" in _flat_acc and "🔁 Langganan" not in _flat_acc, repr(_flat_acc))
# batal langganan: pesan konfirmasi diedit jadi daftar (tidak dihapus)
reset_files()
install_stubs([])
set_tier_file()
_sub, _ = b.subscription_create(NEW, "regular_7d", 50)
cb("sub:cancel:%s" % _sub["id"], NEW)
cb("sub:cancel_yes:%s" % _sub["id"], NEW)
check("C12 batal langganan: daftar refresh (tidak ada langganan aktif)",
      "Belum ada langganan aktif" in edits[-1][1]
      and any("Langganan dibatalkan" in t for _, t, _ in sent),
      edits[-1][1][:300])

print("%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED: %s" % FAIL)
    sys.exit(1)
