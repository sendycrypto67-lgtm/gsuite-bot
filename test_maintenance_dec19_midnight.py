"""Tes regresi perawatan tengah malam 19 Des 2026: skenario (e)
worker fulfill paralel (order produk+jumlah sama bersamaan, tidak
ada akun terkirim dobel atau tertukar pembeli) dan (f) crash/restart
di tengah bayar, fulfill, kredit refund, debit saldo, dan broadcast.

Temuan run ini: PO Regular yang sudah diklaim sapuan (status
awaiting_admin, po_regular) lalu bot crash sebelum worker jalan
nyangkut selamanya — sapuan PO hanya mengambil preorder_waiting dan
paid_waiting_resume melewati po_regular. Perbaikan: paid_waiting
mengantrekan ulang PO terklaim itu dengan source po_sweep.

Mock-only: tanpa Telegram asli, tanpa getUpdates, tanpa order
supplier, tanpa bot kedua. Semua file data di-pin ke /tmp.
Run: python3 test_maintenance_dec19_midnight.py
"""
import json
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

TMP = "/tmp/test_maintenance_dec19_midnight"
os.makedirs(TMP, exist_ok=True)
for _name in list(vars(b)):
    if _name.endswith("_FILE") and isinstance(getattr(b, _name), str):
        setattr(b, _name, os.path.join(TMP, _name.lower() + ".json"))
        for _suffix in ("", ".bak", ".bak.1", ".bak.2"):
            if os.path.exists(getattr(b, _name) + _suffix):
                os.remove(getattr(b, _name) + _suffix)
b.WALLET_RESERVE_LOCK_FLAG = os.path.join(TMP, "wallet_reserve_lock.flag")
if os.path.exists(b.WALLET_RESERVE_LOCK_FLAG):
    os.remove(b.WALLET_RESERVE_LOCK_FLAG)
b.ADMIN_CHAT_ID = 999
NOW = int(time.time())
PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print("%s %s %s" % ("PASS" if cond else "FAIL", name,
                        "" if cond else extra))


sent = []
docs = []
_sent_lock = threading.Lock()


def _send(cid, text, **kw):
    with _sent_lock:
        sent.append((cid, text))
        return {"ok": True, "result": {"message_id": len(sent)}}


def _doc(cid, fpath, caption=None, **kw):
    with open(fpath, encoding="utf-8") as f:
        content = f.read()
    with _sent_lock:
        docs.append((cid, content))
    return {"ok": True, "result": {"message_id": 1}}


b.send_message = _send
b.send_document = _doc
b.delete_message = lambda *a, **kw: {"ok": True}
b.fade_qris = lambda *a, **kw: None
b.maybe_notify_loyalty_tier_up = lambda *a, **kw: None
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": 10000000}}}
PROD = {"id": "regular_1d", "name": "GSuite Regular 1 Hari",
        "price_per_account": 150, "stock": 100000,
        "raw_stock": 100000, "available": True, "pre_order": False}
b.get_products = lambda force=False: [dict(PROD)]
b._STOCK_CEILING_CACHE.update({"at": 0, "data": {}})
b._DOMAIN_CAP_CACHE.update({"at": 0, "data": {}})
with open(b.STOCK_CEILING_FILE, "w") as f:
    json.dump({}, f)
with open(b.DOMAIN_CAP_FILE, "w") as f:
    json.dump({}, f)


def write_orders(orders):
    with open(b.ORDERS_FILE, "w") as f:
        json.dump(orders, f)
    for _suffix in (".bak", ".bak.1", ".bak.2"):
        if os.path.exists(b.ORDERS_FILE + _suffix):
            os.remove(b.ORDERS_FILE + _suffix)


def write_balances(users):
    b._save_json(b.USER_BALANCES_FILE,
                 {"users": users, "debits": {},
                  "credited_txids": [], "credits": {}})


def order(oid, chat, qty=10, status="awaiting_karuhun", **kw):
    o = {"order_id": oid, "buyer_chat_id": chat,
         "buyer_username": "u" + oid, "product": "regular_1d",
         "product_name": "GSuite Regular 1 Hari", "quantity": qty,
         "modal_total": 150 * qty, "manual_total": 240 * qty,
         "pay_total": 240 * qty, "status": status,
         "domain": "otomatis", "tipe": "acak", "tipe_selected": "acak",
         "created_at": NOW - 1000, "auto_paid": True,
         "paid_source": "karuhun", "new_order_notified": True,
         "processing_message_id": 1, "req_password": "Pass1234",
         "nama": "Gsuite (Default)"}
    o.update(kw)
    return o


# ---- (e1) 6 order produk+jumlah sama, 6 thread fulfill bersamaan:
# akun tiap pembeli harus akun ordernya sendiri, create sekali/order
create_calls = []
_create_lock = threading.Lock()


def fake_create(product, qty, key, domain=None, password=None,
                email_style=None, preorder=False):
    with _create_lock:
        create_calls.append(key)
    time.sleep(0.05)
    return {"ok": True, "json": {"data": {
        "status": "success", "trx_id": "TRX-" + key,
        "accounts": ["%s-%d@x.com" % (key, i) for i in range(qty)],
        "accounts_created": qty, "bonus_accounts": 0,
        "charged": 150 * qty, "domain": "x.com",
        "password": password}}}


b.mm_create_order = fake_create
orders = [order("E1-%d" % i, 1000 + i) for i in range(6)]
write_orders(orders)
write_balances({})
threads = [threading.Thread(target=b.fulfill_paid_order,
                            args=(o["order_id"], "karuhun"))
           for o in orders]
for t in threads:
    t.start()
for t in threads:
    t.join(30)
final = {o["order_id"]: o for o in b.load_orders()}
check("E1 semua order paralel done",
      all(final[o["order_id"]]["status"] == "done" for o in orders),
      repr({k: v["status"] for k, v in final.items()}))
check("E1 create tepat sekali per order",
      sorted(create_calls) == sorted(o["order_id"] for o in orders),
      repr(create_calls))
check("E1 akun tidak tertukar antar pembeli",
      all(all(a.startswith(o["order_id"] + "-")
              for a in final[o["order_id"]]["accounts"])
          for o in orders),
      repr({k: v.get("accounts") for k, v in final.items()}))
check("E1 file akun terkirim ke pembeli yang benar",
      len(docs) == 6 and all(
          any(cid == o["buyer_chat_id"]
              and o["order_id"] + "-0@x.com" in content
              for cid, content in docs)
          for o in orders),
      repr(docs))

# ---- (e2) order yang sama di-fulfill 3 thread bersamaan: satu create
create_calls.clear()
docs.clear()
write_orders([order("E2-1", 2000)])
threads = [threading.Thread(target=b.fulfill_paid_order,
                            args=("E2-1", "karuhun"))
           for _ in range(3)]
for t in threads:
    t.start()
for t in threads:
    t.join(30)
check("E2 fulfill ganda order sama hanya satu create + satu kiriman",
      create_calls == ["E2-1"] and len(docs) == 1
      and b.find_order(b.load_orders(), "E2-1")["status"] == "done",
      repr((create_calls, len(docs))))

# ---- (e3) adopsi trx yang sama oleh dua order bersamaan: satu menang
write_orders([order("E3-A", 3001, status="failed_api"),
              order("E3-B", 3002, status="failed_api")])
results = []
threads = [threading.Thread(
    target=lambda oid=oid: results.append(
        b._adopt_mm_trx({"order_id": oid}, "TRX-SAMA")))
    for oid in ("E3-A", "E3-B")]
for t in threads:
    t.start()
for t in threads:
    t.join(30)
owners = [o["order_id"] for o in b.load_orders()
          if o.get("trx_id") == "TRX-SAMA"]
check("E3 adopsi trx sama hanya satu pemenang",
      sorted(results) == [False, True] and len(owners) == 1,
      repr((results, owners)))

# ---- (e4) kandidat adopsi ambigu (2 order MM sama) tidak diadopsi
mm_list = [{"trx_id": "TRX-1", "product": "regular_1d", "quantity": 10,
            "status": "success",
            "created_at": time.strftime("%Y-%m-%d %H:%M:%S",
                                        time.gmtime(NOW - 60))},
           {"trx_id": "TRX-2", "product": "regular_1d", "quantity": 10,
            "status": "success",
            "created_at": time.strftime("%Y-%m-%d %H:%M:%S",
                                        time.gmtime(NOW - 30))}]
b.mm_request = lambda *a, **kw: {"ok": True, "json": {"data": {
    "orders": mm_list}}}
probe = order("E4-1", 4000, status="failed_api",
              mm_last_create_at=NOW - 120)
check("E4 dua kandidat bebas = ambigu, tidak adopsi",
      b._find_unclaimed_mm_order(probe, [probe]) is None)
mm_list.pop()
found = b._find_unclaimed_mm_order(probe, [probe])
check("E4 satu kandidat bebas diadopsi",
      bool(found) and found["trx_id"] == "TRX-1", repr(found))

# ---- (f1) PO terklaim sapuan lalu crash: sesudah restart (flag
# fulfill_queued dibersihkan startup) order wajib diantrekan ulang,
# bukan nyangkut awaiting_admin selamanya
claimed = order("F1-PO", 5000, status="awaiting_admin",
                po_regular=True, is_po=True, fulfill_queued=False,
                paid_source="po_sweep")
write_orders([claimed])
queued = []
_orig_queue = b._queue_fulfill
b._queue_fulfill = lambda oid, src: queued.append((oid, src)) or True
b.paid_waiting_resume_once()
check("F1 PO terklaim crash diantrekan ulang sebagai po_sweep",
      queued == [("F1-PO", "po_sweep")], repr(queued))
# PO yang sedang antre/diproses tidak diantrekan dobel.
claimed["fulfill_queued"] = True
write_orders([claimed])
queued.clear()
b.paid_waiting_resume_once()
check("F1 PO yang sudah antre tidak dobel", queued == [], repr(queued))
b._queue_fulfill = _orig_queue

# ---- (f2) placing_order yatim (crash di tengah create, tanpa trx):
# reaper -> failed_api -> kredit dompet tepat sekali walau sapuan
# jalan dua kali
orphan = order("F2-1", 6000, status="placing_order",
               placing_since=NOW - 7200)
write_orders([orphan])
write_balances({str(6000): {"balance": 0}})
b.mm_request = lambda *a, **kw: {"ok": True, "json": {"data": {
    "orders": []}}}
touched = b.placing_order_reaper_once()
check("F2 reaper mengubah placing_order yatim jadi failed_api",
      touched == 1
      and b.find_order(b.load_orders(), "F2-1")["status"]
      == "failed_api",
      repr(touched))
b.credit_failed_order("F2-1")
bal1 = b.get_user_balance(6000)
b.credit_failed_order("F2-1")
check("F2 kredit refund tepat sekali sesudah crash",
      bal1 == 2400 and b.get_user_balance(6000) == 2400
      and b.find_order(b.load_orders(), "F2-1")["status"] == "refunded",
      repr((bal1, b.get_user_balance(6000))))

# ---- (f3) debit saldo crash di antara potong dan tandai order:
# debit ulang order yang sama tidak memotong dua kali; reverse
# debit juga tepat sekali
write_balances({str(7000): {"balance": 10000}})
check("F3 debit pertama berhasil",
      b._debit_balance_for_order(7000, "F3-1", 2400) is True
      and b.get_user_balance(7000) == 7600)
check("F3 debit ulang sesudah crash tidak dobel",
      b._debit_balance_for_order(7000, "F3-1", 2400) is True
      and b.get_user_balance(7000) == 7600)
b._reverse_debit_for_order("F3-1", 7000, 2400, "tes")
b._reverse_debit_for_order("F3-1", 7000, 2400, "tes")
check("F3 reverse debit tepat sekali",
      b.get_user_balance(7000) == 10000,
      repr(b.get_user_balance(7000)))

# ---- (f4) broadcast crash di tengah: job persisten lanjut dari
# penerima berikutnya, yang sudah terkirim tidak dikirimi lagi
b._save_json(b.USERS_FILE, {"111": {}, "222": {}, "333": {}})
b._save_broadcast_queue([{
    "id": "BC-TEST", "label": "tes", "kind": "text",
    "payload": {"text": "halo"}, "dedupe_key": "tes",
    "status": "sending", "created_at": NOW, "attempts": 0,
    "sent_to": ["111"]}])
sent.clear()
b._run_broadcast_job("BC-TEST")
check("F4 broadcast lanjut hanya ke penerima tersisa",
      sorted(cid for cid, _ in sent) == [222, 333]
      and b._load_broadcast_queue() == [],
      repr((sent, b._load_broadcast_queue())))

# ---- (f5) crash sesudah file akun terkirim tapi sebelum status
# selesai: sapuan kirim ulang tidak mengirim file akun dobel
docs.clear()
sent.clear()
done_pending = order(
    "F5-1", 8000, status="done", delivery_pending=True,
    delivery_header_sent=True, delivery_file_sent=True,
    upsell_7d_sent=True, accounts=["f5-0@x.com"],
    accounts_created=1, trx_id="TRX-F5")
write_orders([done_pending])
b.delivery_failed_resend_once()
check("F5 file akun tidak terkirim dobel sesudah crash",
      docs == []
      and b.find_order(b.load_orders(), "F5-1")["status"] == "done",
      repr(docs))

print("PASS %d, FAIL %d" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
