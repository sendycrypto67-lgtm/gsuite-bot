"""Tes regresi perawatan tengah malam 25 Des 2026: skenario (e)
worker fulfill paralel dan (f) crash/restart di tengah proses.

Sudut baru run ini:
- (e) 6 order produk+jumlah sama dipenuhi 3 worker bersamaan:
  akun tiap pembeli tidak tertukar dan tidak dobel.
- (e) order yang sama diantrekan 3 sumber bersamaan: create
  supplier tepat sekali.
- (e) deliver_accounts order yang sama dari dua thread bersamaan
  (worker fulfill + sapuan kirim ulang done+delivery_pending):
  header dan file akun tepat sekali, bukan dobel.
- (f) crash sesudah status done tersimpan sebelum akun terkirim:
  sapuan kirim ulang mengirim tepat sekali lalu pending bersih.
- (f) crash sesudah kredit refund masuk ledger sebelum status
  order tertutup: penutupan berikutnya tidak mengkredit dua kali.
- (f) crash sesudah debit saldo, order kemudian batal: rekonsiliasi
  mengembalikan debit tepat sekali.
- (f) crash di tengah broadcast persisten: penerima yang sudah
  tercatat tidak dikirimi ulang.
- (f) flag fulfill_queued nyangkut dari proses lama dibersihkan
  dan order berbayar bisa diantrekan lagi.

Mock-only: tanpa Telegram asli, tanpa getUpdates, tanpa order
supplier, tanpa bot kedua. Semua file data di-pin ke /tmp.
Run: python3 test_maintenance_dec25_midnight.py
"""
import json
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

TMP = "/tmp/test_maintenance_dec25_midnight"
os.makedirs(TMP, exist_ok=True)
for _name in list(vars(b)):
    if _name.endswith("_FILE") and isinstance(getattr(b, _name), str):
        setattr(b, _name, os.path.join(TMP, _name.lower() + ".json"))
        for _suffix in ("", ".bak", ".bak.1", ".bak.2"):
            if os.path.exists(getattr(b, _name) + _suffix):
                os.remove(getattr(b, _name) + _suffix)
if hasattr(b, "WALLET_RESERVE_LOCK_FLAG"):
    b.WALLET_RESERVE_LOCK_FLAG = os.path.join(
        TMP, "wallet_reserve_lock.flag")
    if os.path.exists(b.WALLET_RESERVE_LOCK_FLAG):
        os.remove(b.WALLET_RESERVE_LOCK_FLAG)
if hasattr(b, "_REPEAT_FAIL_ALERT_FILE"):
    b._REPEAT_FAIL_ALERT_FILE = os.path.join(TMP, "repeat_fail.json")
b.ADMIN_CHAT_ID = 999
NOW = int(time.time())
PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print("%s %s %s" % ("PASS" if cond else "FAIL", name,
                        "" if cond else extra))


def write(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)
    for _suffix in (".bak", ".bak.1", ".bak.2"):
        if os.path.exists(path + _suffix):
            os.remove(path + _suffix)


sent = []
docs = []
_lock = threading.Lock()


def fake_send(cid, text, **kw):
    with _lock:
        sent.append((cid, text))
    return {"ok": True, "result": {"message_id": len(sent)}}


def fake_doc(cid, fpath, caption=None, **kw):
    try:
        with open(fpath, encoding="utf-8") as f:
            content = f.read()
    except Exception:
        content = ""
    with _lock:
        docs.append((cid, caption, content))
    return {"ok": True, "result": {"message_id": 1}}


b.send_message = fake_send
b.send_document = fake_doc
b.delete_message = lambda *a, **kw: {"ok": True}
b.edit_message = lambda *a, **kw: {"ok": True}
b.edit_message_caption = lambda *a, **kw: {"ok": True}
b.maybe_notify_loyalty_tier_up = lambda order: None
b._check_wallet_reserve_warn = lambda: None
b.check_supplier_prices = lambda products=None: []
b._check_stock_anomaly = lambda products: None
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": 10000000}}}
PROD = {"id": "regular_1d", "name": "GSuite Regular 1 Hari",
        "price_per_account": 150, "stock": 100000,
        "raw_stock": 100000, "available": True, "min_quantity": 10}
b.get_products = lambda force=False: [dict(PROD)]

create_calls = []


def fake_create(product, qty, key, domain=None, password=None,
                email_style=None, preorder=False):
    with _lock:
        create_calls.append(key)
    time.sleep(0.05)
    tag = key.replace(":", "-").lower()
    accounts = ["%s-%d@x.com" % (tag, i) for i in range(qty)]
    return {"ok": True, "json": {"data": {
        "status": "success", "trx_id": "TRX-" + tag,
        "accounts": accounts, "accounts_created": qty,
        "bonus_accounts": 0, "password": password or "Pass1234",
        "domain": "x.com", "expires_at": None,
        "charged": 150 * qty, "refunded": 0}}}


b.mm_create_order = fake_create


def order(oid, chat, status="awaiting_admin", **over):
    o = {"order_id": oid, "buyer_chat_id": chat,
         "buyer_username": "u%d" % chat, "product": "regular_1d",
         "product_name": "GSuite Regular 1 Hari", "quantity": 10,
         "modal_total": 1500, "manual_total": 2400, "pay_total": 2400,
         "karuhun_paid_amount": 2401, "status": status,
         "domain": "otomatis", "tipe": "acak",
         "tipe_selected": "acak", "created_at": NOW - 600,
         "auto_paid": True, "paid_source": "karuhun",
         "new_order_notified": True, "processing_message_id": 1,
         "req_password": "Pass1234", "nama": "Gsuite (Default)"}
    o.update(over)
    return o


def reset(orders):
    write(b.ORDERS_FILE, orders)
    write(b.USER_BALANCES_FILE, {"users": {}, "debits": {},
                            "credited_txids": [], "credits": {}})
    write(b.USERS_FILE, {})
    write(b.STOCK_CEILING_FILE, {})
    if hasattr(b, "_STOCK_CEILING_CACHE"):
        b._STOCK_CEILING_CACHE.update(at=0, data={})
    write(b.DOMAIN_CAP_FILE, {})
    if hasattr(b, "_DOMAIN_CAP_CACHE"):
        b._DOMAIN_CAP_CACHE.update(at=0, data={})
    sent.clear()
    docs.clear()
    create_calls.clear()
    b.FULFILL_IN_PROGRESS.clear()


# ---- (e1) 6 order sama, 3 worker: akun tidak tertukar/dobel ----
reset([order("E1-%d" % i, 5000 + i) for i in range(6)])
while not b._FULFILL_QUEUE.empty():
    b._FULFILL_QUEUE.get_nowait()
    b._FULFILL_QUEUE.task_done()
b._FULFILL_WORKER_STARTED[0] = False
b._start_fulfill_worker()
for i in range(6):
    b._queue_fulfill("E1-%d" % i, "karuhun")
b._FULFILL_QUEUE.join()
_orders = {o["order_id"]: o for o in b.load_orders()}
check("E1 6 order paralel semua done",
      all(_orders["E1-%d" % i]["status"] == "done" for i in range(6)),
      repr([_orders["E1-%d" % i]["status"] for i in range(6)]))
check("E1 create supplier tepat 6x, kunci unik",
      len(create_calls) == 6 and len(set(create_calls)) == 6,
      repr(create_calls))
_ok = True
for i in range(6):
    _mine = [c for cid, cap, c in docs if cid == 5000 + i]
    if len(_mine) != 1 or ("e1-%d-0@x.com" % i) not in _mine[0]:
        _ok = False
    for j in range(6):
        if j != i and _mine and ("e1-%d-" % j) in _mine[0]:
            _ok = False
check("E1 file akun tiap pembeli miliknya sendiri, tepat sekali",
      _ok, repr([(cid, cap) for cid, cap, _c in docs]))

# ---- (e2) order sama dari 3 sumber bersamaan: create sekali ----
reset([order("E2-ONE", 5100)])
_results = []
_threads = [threading.Thread(
    target=lambda s=s: _results.append(b._queue_fulfill("E2-ONE", s)))
    for s in ("karuhun", "balance", "admin")]
for _t in _threads:
    _t.start()
for _t in _threads:
    _t.join()
b._FULFILL_QUEUE.join()
_o = b.find_order(b.load_orders(), "E2-ONE")
check("E2 antre bersamaan hanya satu yang diterima",
      _results.count(True) == 1, repr(_results))
check("E2 create tepat sekali dan order done",
      create_calls == ["E2-ONE"] and _o["status"] == "done",
      repr((create_calls, _o["status"])))

# ---- (e3) deliver order sama dua thread: header+file sekali ----
_o = order("E3-DELIVER", 5200, status="done", delivery_pending=True,
           accounts=["e3-%d@x.com" % i for i in range(10)],
           accounts_created=10, trx_id="TRX-E3")
reset([dict(_o)])
_barrier = threading.Barrier(2)


def _deliver():
    _barrier.wait()
    b.deliver_accounts(dict(_o))


_threads = [threading.Thread(target=_deliver) for _ in range(2)]
for _t in _threads:
    _t.start()
for _t in _threads:
    _t.join()
_headers = [t for cid, t in sent if cid == 5200 and "Order Selesai" in t]
_files = [c for cid, cap, c in docs if cid == 5200]
check("E3 header pengiriman tepat sekali", len(_headers) == 1,
      repr(len(_headers)))
check("E3 file akun tepat sekali", len(_files) == 1,
      repr(len(_files)))

# ---- (f1) crash sesudah done sebelum kirim: sapuan sekali ----
_o = order("F1-CRASH", 5300, status="done", delivery_pending=True,
           accounts=["f1-%d@x.com" % i for i in range(10)],
           accounts_created=10, trx_id="TRX-F1")
reset([dict(_o)])
b.delivery_failed_resend_once()
_o2 = b.find_order(b.load_orders(), "F1-CRASH")
check("F1 akun terkirim sesudah crash, pending bersih",
      len([c for cid, cap, c in docs if cid == 5300]) == 1
      and not _o2.get("delivery_pending")
      and bool(_o2.get("accounts_delivered_at")),
      repr((_o2.get("delivery_pending"),
            _o2.get("accounts_delivered_at"))))
b.delivery_failed_resend_once()
check("F1 sapuan berikutnya tidak mengirim ulang",
      len([c for cid, cap, c in docs if cid == 5300]) == 1)

# ---- (f2) crash sesudah kredit ledger, status belum tertutup ----
reset([order("F2-CREDIT", 5400, status="failed_api")])
write(b.USER_BALANCES_FILE, {
    "users": {"5400": {"balance": 2401, "updated_at": NOW}},
    "debits": {}, "credited_txids": [],
    "credits": {"refund:F2-CREDIT": {"chat_id": 5400,
                                     "amount": 2401, "at": NOW}}})
_o = b.find_order(b.load_orders(), "F2-CREDIT")
b._refund_balance_order_terminal(_o, "gagal terminal")
_o2 = b.find_order(b.load_orders(), "F2-CREDIT")
check("F2 status tertutup refunded tanpa kredit dobel",
      _o2["status"] == "refunded"
      and b.get_user_balance(5400) == 2401,
      repr((_o2["status"], b.get_user_balance(5400))))

# ---- (f3) crash sesudah debit, order batal: kembali sekali ----
reset([order("F3-DEBIT", 5500, status="cancelled",
             paid_via_balance=True, balance_paid=2400)])
write(b.USER_BALANCES_FILE, {
    "users": {"5500": {"balance": 0, "updated_at": NOW}},
    "debits": {"F3-DEBIT": {"chat_id": 5500, "amount": 2400,
                            "at": NOW - 3600}},
    "credited_txids": [], "credits": {}})
b._reconcile_balance_debits_once(now=NOW)
_bal1 = b.get_user_balance(5500)
b._reconcile_balance_debits_once(now=NOW)
check("F3 debit menggantung dikembalikan tepat sekali",
      _bal1 == 2400 and b.get_user_balance(5500) == 2400,
      repr((_bal1, b.get_user_balance(5500))))

# ---- (f4) crash tengah broadcast: yang tercatat dilewati ----
reset([])
write(b.USERS_FILE, {"6001": {}, "6002": {}, "6003": {}})
write(b.BROADCAST_QUEUE_FILE, [{
    "id": "BC-F4", "label": "tes", "kind": "message",
    "payload": {"text": "halo"}, "dedupe_key": "f4",
    "status": "sending", "created_at": NOW, "attempts": 1,
    "sent_to": ["6001", "6002"]}])
_ok, _fail = b.broadcast_message("halo", _job_id="BC-F4")
check("F4 broadcast lanjut hanya ke penerima belum tercatat",
      [cid for cid, t in sent if t == "halo"] == [6003]
      and _ok == 3 and _fail == 0,
      repr((sent, _ok, _fail)))

# ---- (f5) fulfill_queued nyangkut: dibersihkan, bisa antre ----
reset([order("F5-STALE", 5600, fulfill_queued=True)])
_n = b._clear_stale_fulfill_queued()
_queued = b._queue_fulfill("F5-STALE", "karuhun")
b._FULFILL_QUEUE.join()
_o = b.find_order(b.load_orders(), "F5-STALE")
check("F5 flag nyangkut dibersihkan dan order terpenuhi",
      _n == 1 and _queued and _o["status"] == "done",
      repr((_n, _queued, _o["status"])))

print("PASS %d, FAIL %d" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
