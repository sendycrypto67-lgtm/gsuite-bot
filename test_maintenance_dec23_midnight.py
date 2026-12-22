"""Tes regresi perawatan tengah malam 23 Des 2026: skenario (g)
pembayaran terlambat/QRIS kedua sudut rekonsiliasi Karuhun data
korup (transaksi bukan dict, order/topup bukan dict, yatim persisten
nominal/first_seen korup tidak boleh memacetkan yatim lain) dan (h)
pengiriman sebagian sudut sapuan kirim ulang data korup (entri order
bukan dict dan order tanpa field wajib tidak boleh memacetkan kirim
ulang order lain; entri akun bukan string tidak boleh terkirim
sebagai baris sampah).

Mock-only: tanpa Telegram asli, tanpa getUpdates, tanpa order
supplier, tanpa bot kedua. Semua file data di-pin ke /tmp.
Run: python3 test_maintenance_dec23_midnight.py
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

TMP = "/tmp/test_maintenance_dec23_midnight"
os.makedirs(TMP, exist_ok=True)
for _name in list(vars(b)):
    if _name.endswith("_FILE") and isinstance(getattr(b, _name), str):
        setattr(b, _name, os.path.join(TMP, _name.lower() + ".json"))
        for _suffix in ("", ".bak", ".bak.1", ".bak.2"):
            if os.path.exists(getattr(b, _name) + _suffix):
                os.remove(getattr(b, _name) + _suffix)
b.ADMIN_CHAT_ID = 999
b.KARUHUN_ENABLED = True
NOW = int(time.time())
PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print("%s %s %s" % ("PASS" if cond else "FAIL", name,
                        "" if cond else extra))


sent = []
b.send_message = lambda cid, text, **kw: sent.append((cid, text)) or {
    "ok": True, "result": {"message_id": len(sent)}}
doc_blob = []


def _fake_send_document(cid, fpath, **kw):
    try:
        with open(fpath, encoding="utf-8") as f:
            doc_blob.append(f.read())
    except Exception:
        pass
    return {"ok": True, "result": {}}


b.send_document = _fake_send_document
b._queue_fulfill = lambda oid, src: True
b._send_upsell_7d_after_delivery = lambda order: None
_real_sleep = time.sleep
time.sleep = lambda s: None


def write(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)


def read(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ---- (g1) tx/order/topup bukan dict tidak memacetkan rekonsiliasi ----
write(b.ORDERS_FILE, ["korup-bukan-dict",
                      {"order_id": "G-LAIN", "status": "done",
                       "karuhun_transaction_id": "TX-KNOWN"}])
write(b.TOPUPS_FILE, [42, {"topup_id": "TP-1", "status": "done"}])
write(b.USER_BALANCES_FILE, {"users": {}, "credits": {}, "debits": {}})
write(b.KARUHUN_RECONCILE_FILE, {"version": 1, "txids": []})
write(b.KARUHUN_ORPHANS_FILE, {})
b.karuhun_request = lambda method, path, **kw: {
    "ok": True, "json": {"data": {"transactions": [
        "tx-korup-bukan-dict",
        {"status": "success", "transactionId": "TX-YATIM-1",
         "amount": 9999, "timestamp": NOW - 3600, "issuer": "DANA"},
    ]}}}
sent.clear()
try:
    b.karuhun_reconcile_once()
    _err = ""
except Exception as e:
    _err = repr(e)
_orphans = read(b.KARUHUN_ORPHANS_FILE) if os.path.exists(
    b.KARUHUN_ORPHANS_FILE) else {}
check("G1 yatim tetap tercatat walau tx/order/topup korup di depan",
      not _err and "TX-YATIM-1" in _orphans, _err or str(_orphans))
check("G1 admin tetap dialert soal yatim",
      any(cid == 999 and "TX-YATIM-1" in txt for cid, txt in sent),
      str(sent))

# ---- (g2) yatim persisten korup tidak memacetkan yatim lain ----
write(b.ORDERS_FILE, [{"order_id": "G-KNOWN", "status": "done",
                       "karuhun_transaction_id": "TX-KNOWN"}])
write(b.TOPUPS_FILE, [])
write(b.KARUHUN_RECONCILE_FILE, {"version": 1, "txids": []})
write(b.KARUHUN_ORPHANS_FILE, {
    "TX-BAD-AMT": {"amount": "abc", "ts": NOW - 7200, "issuer": "DANA",
                   "first_seen": NOW - 7200, "alerted_at": NOW - 7000,
                   "escalated_at": None, "resolved": False},
    "TX-BAD-SEEN": {"amount": 7777, "ts": NOW - 7200, "issuer": "DANA",
                    "first_seen": "bukan-angka",
                    "alerted_at": NOW - 7000,
                    "escalated_at": None, "resolved": False},
    "TX-YATIM-2": {"amount": 8888, "ts": NOW - 7200, "issuer": "DANA",
                   "first_seen": NOW - 7200, "alerted_at": None,
                   "escalated_at": None, "resolved": False},
})
b.karuhun_request = lambda method, path, **kw: {
    "ok": True, "json": {"data": {"transactions": [
        {"status": "success", "transactionId": "TX-KNOWN",
         "amount": 2403, "timestamp": NOW - 3600, "issuer": "DANA"},
    ]}}}
sent.clear()
try:
    b.karuhun_reconcile_once()
    _err = ""
except Exception as e:
    _err = repr(e)
_orphans = read(b.KARUHUN_ORPHANS_FILE)
check("G2 yatim valid tetap dialert walau yatim korup di depannya",
      not _err and any(cid == 999 and "TX-YATIM-2" in txt
                       for cid, txt in sent),
      _err or str(sent))
check("G2 yatim korup tidak dihapus diam-diam dari ledger",
      "TX-BAD-AMT" in _orphans and "TX-BAD-SEEN" in _orphans,
      str(sorted(_orphans)))

# ---- (h1) entri order bukan dict tidak memacetkan kirim ulang ----
def delivery_order(oid, **kw):
    o = {"order_id": oid, "buyer_chat_id": 111, "product": "regular_1d",
         "quantity": 10, "status": "delivery_failed",
         "created_at": NOW - 600,
         "accounts": ["a%d@x.com" % i for i in range(10)],
         "password": "pw", "delivery_header_sent": True,
         "delivery_file_sent": True, "delivery_retry_count": 0}
    o.update(kw)
    return o


write(b.ORDERS_FILE, ["korup-bukan-dict", delivery_order("H-VALID-1")])
sent.clear()
try:
    b.delivery_failed_resend_once()
    _err = ""
except Exception as e:
    _err = repr(e)
_orders = {o["order_id"]: o for o in b.load_orders()
           if isinstance(o, dict)}
check("H1 kirim ulang valid jalan walau entri korup di depan",
      not _err and _orders.get("H-VALID-1", {}).get("status") == "done",
      _err or str(_orders))

# ---- (h2) order tanpa field wajib tidak memacetkan order lain ----
_broken = delivery_order("H-RUSAK")
del _broken["buyer_chat_id"]
del _broken["product"]
del _broken["quantity"]
write(b.ORDERS_FILE, [_broken, delivery_order("H-VALID-2")])
sent.clear()
try:
    b.delivery_failed_resend_once()
    _err = ""
except Exception as e:
    _err = repr(e)
_orders = {o["order_id"]: o for o in b.load_orders()
           if isinstance(o, dict)}
check("H2 order rusak dilewati, order valid tetap terkirim",
      not _err and _orders.get("H-VALID-2", {}).get("status") == "done",
      _err or str(_orders))
check("H2 order rusak tidak ditandai done",
      _orders.get("H-RUSAK", {}).get("status") != "done",
      str(_orders.get("H-RUSAK")))

# ---- (h3) entri akun bukan string tidak terkirim sebagai sampah ----
_o = delivery_order("H-CAMPUR", delivery_file_sent=False,
                    accounts=["ok1@x.com", None, 123, {"email": "x"},
                              "", "ok2@x.com"])
write(b.ORDERS_FILE, [_o])
sent.clear()
try:
    _ok = b.deliver_accounts(dict(_o))
    _err = ""
except Exception as e:
    _ok, _err = False, repr(e)
_blob = "\n".join(doc_blob + [txt for cid, txt in sent if cid == 111])
check("H3 akun valid tetap terkirim, entri korup tidak jadi baris sampah",
      not _err and _ok and "ok1@x.com" in _blob
      and "None" not in _blob and "123" not in _blob,
      _err or _blob)

print("PASS %d, FAIL %d" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
