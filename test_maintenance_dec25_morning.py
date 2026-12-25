"""Tes regresi perawatan pagi 25 Des 2026: skenario (g) pembayaran
terlambat / QRIS kedua / provider selain Karuhun dan (h) pengiriman
akun sebagian gagal di tengah proses.

Sudut baru run ini:
- (g) order expired_karuhun dibayar 2 jam sesudah kedaluwarsa:
  reconcile memulihkan + fulfill tepat sekali; reconcile ulang
  transaksi yang sama tidak membuat akun/kredit dobel.
- (g) QRIS kedua: order done, pembeli membayar token lama hasil
  regen (nominal beda kode unik): dikredit ke dompet tepat sekali,
  tanpa create supplier baru.
- (g) provider selain Karuhun: order expired_ipaymu yang ternyata
  terbayar dipulihkan reconcile iPaymu + auto_paid tercatat.
- (g) topup expired dibayar terlambat dikredit sekali; pembayaran
  kedua topup done dikredit sekali per txid.
- (h) file gagal, chunk tengah gagal, chunk lain sampai: retry
  hanya mengirim chunk yang hilang, header/footer tepat sekali.
- (h) header gagal sesaat tapi file akun sampai: pengiriman belum
  tuntas, sapuan kirim ulang mengirim header yang hilang tanpa
  mengulang file/footer.
- (h) footer gagal sesaat sesudah file sampai: sapuan kirim ulang
  mengirim footer yang hilang tanpa mengulang file/header.

Mock-only: tanpa Telegram asli, tanpa getUpdates, tanpa order
supplier, tanpa bot kedua. Semua file data di-pin ke /tmp.
Run: python3 test_maintenance_dec25_morning.py
"""
import json
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

TMP = "/tmp/test_maintenance_dec25_morning"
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
b.KARUHUN_ENABLED = True
b.IPAYMU_ENABLED = True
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
# Kendali kegagalan kirim: substring teks -> sisa kali gagal.
fail_text = {}
fail_doc = [0]


def fake_send(cid, text, **kw):
    with _lock:
        for marker in list(fail_text):
            if marker in text and fail_text[marker] > 0:
                fail_text[marker] -= 1
                return {"ok": False, "error": "mock gagal sesaat"}
        sent.append((cid, text))
    return {"ok": True, "result": {"message_id": len(sent)}}


def fake_doc(cid, fpath, caption=None, **kw):
    with _lock:
        if fail_doc[0] > 0:
            fail_doc[0] -= 1
            return {"ok": False, "error": "mock dokumen gagal"}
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
_real_sleep = time.sleep
b.time.sleep = lambda s: None

create_calls = []


def fake_create(product, qty, key, domain=None, password=None,
                email_style=None, preorder=False):
    with _lock:
        create_calls.append(key)
    tag = key.replace(":", "-").lower()
    accounts = ["%s-%d@x.com" % (tag, i) for i in range(qty)]
    return {"ok": True, "json": {"data": {
        "status": "success", "trx_id": "TRX-" + tag,
        "accounts": accounts, "accounts_created": qty,
        "bonus_accounts": 0, "password": password or "Pass1234",
        "domain": "x.com", "expires_at": None,
        "charged": 150 * qty, "refunded": 0}}}


b.mm_create_order = fake_create

# Transaksi Karuhun yang dikembalikan API mock.
karuhun_txs = []


def fake_karuhun_request(method, path, body=None, timeout=30,
                         extra_headers=None):
    return {"ok": True, "json": {"data": {
        "transactions": list(karuhun_txs)}}}


b.karuhun_request = fake_karuhun_request


def order(oid, chat, status="awaiting_admin", **over):
    o = {"order_id": oid, "buyer_chat_id": chat,
         "buyer_username": "u%d" % chat, "product": "regular_1d",
         "product_name": "GSuite Regular 1 Hari", "quantity": 10,
         "modal_total": 1500, "manual_total": 2400, "pay_total": 2400,
         "status": status, "domain": "otomatis", "tipe": "acak",
         "tipe_selected": "acak", "created_at": NOW - 7200,
         "new_order_notified": True, "processing_message_id": 1,
         "req_password": "Pass1234", "nama": "Gsuite (Default)"}
    o.update(over)
    return o


def reset(orders, topups=None):
    write(b.ORDERS_FILE, orders)
    write(b.TOPUPS_FILE, topups or [])
    write(b.USER_BALANCES_FILE, {"users": {}, "debits": {},
                            "credited_txids": [], "credits": {}})
    write(b.USERS_FILE, {})
    write(b.STOCK_CEILING_FILE, {})
    if hasattr(b, "_STOCK_CEILING_CACHE"):
        b._STOCK_CEILING_CACHE.update(at=0, data={})
    write(b.DOMAIN_CAP_FILE, {})
    if hasattr(b, "_DOMAIN_CAP_CACHE"):
        b._DOMAIN_CAP_CACHE.update(at=0, data={})
    # Reconcile: file ada (bukan seeding pertama) tapi kosong.
    write(b.KARUHUN_RECONCILE_FILE, {"version": 1, "txids": []})
    write(b.KARUHUN_ORPHANS_FILE, {})
    sent.clear()
    docs.clear()
    create_calls.clear()
    karuhun_txs.clear()
    fail_text.clear()
    fail_doc[0] = 0
    b.FULFILL_IN_PROGRESS.clear()
    while not b._FULFILL_QUEUE.empty():
        b._FULFILL_QUEUE.get_nowait()
        b._FULFILL_QUEUE.task_done()
    b._FULFILL_WORKER_STARTED[0] = False
    b._start_fulfill_worker()


def balance(chat):
    return b.get_user_balance(chat)


# ---- (g1) expired_karuhun dibayar 2 jam terlambat: pulih sekali ----
reset([order("G1-LATE", 6100, status="expired_karuhun",
             karuhun_amount=2407, karuhun_token="tok-g1",
             karuhun_expired_at=NOW - 7200)])
karuhun_txs.append({"status": "success", "transactionId": "TX-G1",
                    "amount": 2407, "timestamp": NOW - 3600,
                    "issuer": "SHOPEEPAY"})
b.karuhun_reconcile_once()
b._FULFILL_QUEUE.join()
_o = b.find_order(b.load_orders(), "G1-LATE")
check("G1 pembayaran terlambat expired dipulihkan jadi done",
      _o["status"] == "done" and _o.get("auto_paid")
      and _o.get("karuhun_transaction_id") == "TX-G1",
      repr({k: _o.get(k) for k in
            ("status", "auto_paid", "karuhun_transaction_id")}))
check("G1 create supplier tepat sekali", len(create_calls) == 1,
      repr(create_calls))
b.karuhun_reconcile_once()
b._FULFILL_QUEUE.join()
check("G1 reconcile ulang tidak dobel create/kredit",
      len(create_calls) == 1 and balance(6100) == 0,
      repr((create_calls, balance(6100))))

# ---- (g2) QRIS kedua token lama regen: kredit dompet sekali ----
reset([order("G2-DONE", 6200, status="done", auto_paid=True,
             paid_source="karuhun", karuhun_amount=2411,
             karuhun_paid_amount=2411,
             karuhun_transaction_id="TX-G2-A",
             karuhun_old_tokens=[{"token": "tok-lama", "amount": 2403,
                                  "at": NOW - 7000}],
             karuhun_expired_at=NOW - 6300,
             accounts=["a%d@x.com" % i for i in range(10)],
             accounts_delivered_at=NOW - 6000)])
karuhun_txs.append({"status": "success", "transactionId": "TX-G2-B",
                    "amount": 2403, "timestamp": NOW - 3600,
                    "issuer": "SHOPEEPAY"})
b.karuhun_reconcile_once()
b._FULFILL_QUEUE.join()
check("G2 pembayaran kedua token lama dikredit ke dompet",
      balance(6200) == 2403, repr(balance(6200)))
check("G2 tanpa create supplier baru", len(create_calls) == 0,
      repr(create_calls))
b.karuhun_reconcile_once()
b._FULFILL_QUEUE.join()
check("G2 reconcile ulang tidak mengkredit dua kali",
      balance(6200) == 2403, repr(balance(6200)))

# ---- (g3) iPaymu expired ternyata terbayar: pulih + auto_paid ----
reset([order("G3-IPAY", 6300, status="expired_ipaymu",
             ipaymu_trx_id="IPAY-1", ipaymu_expired_at=NOW - 1800)])
b.ipaymu_check_transaction = lambda trx, timeout=30: {
    "ok": True, "json": {"Status": 200,
                         "Data": {"Status": "berhasil",
                                  "TransactionId": "IPAY-1"}}}
b.ipaymu_reconcile_once()
b._FULFILL_QUEUE.join()
_o = b.find_order(b.load_orders(), "G3-IPAY")
check("G3 iPaymu terlambat dipulihkan jadi done + auto_paid",
      _o["status"] == "done" and _o.get("auto_paid")
      and _o.get("paid_source") == "ipaymu",
      repr({k: _o.get(k) for k in
            ("status", "auto_paid", "paid_source")}))
check("G3 create supplier tepat sekali", len(create_calls) == 1,
      repr(create_calls))

# ---- (g4) topup expired terlambat + pembayaran kedua topup ----
reset([], topups=[
    {"topup_id": "TOP-G4A", "buyer_chat_id": 6400,
     "buyer_username": "u6400", "amount": 10000,
     "status": "expired_karuhun", "created_at": NOW - 7200,
     "karuhun_amount": 10005, "karuhun_expired_at": NOW - 6300},
    {"topup_id": "TOP-G4B", "buyer_chat_id": 6401,
     "buyer_username": "u6401", "amount": 20000, "status": "done",
     "created_at": NOW - 7200, "karuhun_amount": 20007,
     "karuhun_expired_at": NOW - 6300,
     "karuhun_transaction_id": "TX-G4B-1"},
])
karuhun_txs.extend([
    {"status": "success", "transactionId": "TX-G4A",
     "amount": 10005, "timestamp": NOW - 3600, "issuer": "DANA"},
    {"status": "success", "transactionId": "TX-G4B-2",
     "amount": 20007, "timestamp": NOW - 3500, "issuer": "DANA"},
])
b.karuhun_reconcile_once()
check("G4 topup expired terlambat dikredit sekali",
      balance(6400) == 10000, repr(balance(6400)))
check("G4 pembayaran kedua topup dikredit sekali",
      balance(6401) == 20000, repr(balance(6401)))
b.karuhun_reconcile_once()
check("G4 reconcile ulang tidak mengkredit dua kali",
      balance(6400) == 10000 and balance(6401) == 20000,
      repr((balance(6400), balance(6401))))


def delivery_order(oid, chat, n=25):
    return order(oid, chat, status="done", auto_paid=True,
                 paid_source="karuhun", quantity=n,
                 accounts=["h-%s-%d@x.com" % (oid.lower(), i)
                           for i in range(n)],
                 accounts_created=n, delivery_pending=True,
                 password="Pass1234", trx_id="TRX-" + oid)


def texts_to(chat, marker):
    return [t for cid, t in sent if cid == chat and marker in t]


# ---- (h1) file gagal + chunk tengah gagal: retry chunk hilang saja ----
reset([delivery_order("H1-CHUNK", 7100)])
fail_doc[0] = 3  # 3 percobaan file gagal -> fallback chunk
fail_text["h-h1-chunk-10@x.com"] = 1  # chunk kedua (10-19) gagal sekali
_o = b.find_order(b.load_orders(), "H1-CHUNK")
_ok1 = b.deliver_accounts(_o)
_o = b.find_order(b.load_orders(), "H1-CHUNK")
check("H1 pengiriman sebagian dinyatakan belum tuntas",
      _ok1 is False and _o.get("delivery_chunks_sent") == [0, 2],
      repr((_ok1, _o.get("delivery_chunks_sent"))))
_ok2 = b.deliver_accounts(_o)
_o = b.find_order(b.load_orders(), "H1-CHUNK")
check("H1 retry menyelesaikan pengiriman", _ok2 is True, repr(_ok2))
check("H1 tiap chunk terkirim tepat sekali",
      len(texts_to(7100, "h-h1-chunk-0@x.com")) == 1
      and len(texts_to(7100, "h-h1-chunk-10@x.com")) == 1
      and len(texts_to(7100, "h-h1-chunk-20@x.com")) == 1,
      repr([t[:40] for _c, t in sent if _c == 7100]))
check("H1 header dan footer tepat sekali",
      len(texts_to(7100, "Order Selesai")) == 1
      and len(texts_to(7100, "Akun di atas aktif")) == 1,
      repr(len(sent)))

# ---- (h2) header gagal sesaat, file sampai: header menyusul ----
reset([delivery_order("H2-HEAD", 7200, n=10)])
fail_text["Order Selesai"] = 1
_o = b.find_order(b.load_orders(), "H2-HEAD")
_ok1 = b.deliver_accounts(_o)
check("H2 header gagal = belum tuntas walau file sampai",
      _ok1 is False and len(docs) == 1, repr((_ok1, len(docs))))
b.delivery_failed_resend_once()
check("H2 sapuan mengirim header yang hilang tepat sekali",
      len(texts_to(7200, "Order Selesai")) == 1,
      repr([t[:40] for _c, t in sent if _c == 7200]))
check("H2 file dan footer tidak diulang",
      len(docs) == 1
      and len(texts_to(7200, "Akun di atas aktif")) == 1,
      repr((len(docs), len(texts_to(7200, "Akun di atas aktif")))))
_o = b.find_order(b.load_orders(), "H2-HEAD")
check("H2 order tuntas sesudah header menyusul",
      _o["status"] == "done" and not _o.get("delivery_pending"),
      repr({k: _o.get(k) for k in ("status", "delivery_pending")}))

# ---- (h3) footer gagal sesaat, file sampai: footer menyusul ----
reset([delivery_order("H3-FOOT", 7300, n=10)])
fail_text["Akun di atas aktif"] = 1
_o = b.find_order(b.load_orders(), "H3-FOOT")
_ok1 = b.deliver_accounts(_o)
check("H3 footer gagal = belum tuntas walau file sampai",
      _ok1 is False and len(docs) == 1, repr((_ok1, len(docs))))
b.delivery_failed_resend_once()
check("H3 sapuan mengirim footer yang hilang tepat sekali",
      len(texts_to(7300, "Akun di atas aktif")) == 1,
      repr([t[:40] for _c, t in sent if _c == 7300]))
check("H3 file dan header tidak diulang",
      len(docs) == 1
      and len(texts_to(7300, "Order Selesai")) == 1,
      repr((len(docs), len(texts_to(7300, "Order Selesai")))))
_o = b.find_order(b.load_orders(), "H3-FOOT")
check("H3 order tuntas sesudah footer menyusul",
      _o["status"] == "done" and not _o.get("delivery_pending"),
      repr({k: _o.get(k) for k in ("status", "delivery_pending")}))

print("PASS %d FAIL %d" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
