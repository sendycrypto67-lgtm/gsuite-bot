"""Tes regresi perawatan pagi 16 Des 2026: skenario (g) pembayaran
terlambat/QRIS kedua/provider selain Karuhun dan (h) pengiriman akun
sebagian gagal di tengah chunk, plus bug live yang ketemu pagi ini:
sapuan PO retest menghantam supplier tiap ~8 detik karena
po_retest_at ditulis SESUDAH _queue_fulfill dan kalah race versi
dengan worker fulfill (order janehax 10 akun, 224x fade_qris gagal),
dan fade_qris tidak idempoten per pesan.

Mock-only: tanpa Telegram asli, tanpa getUpdates, tanpa order
supplier, tanpa bot kedua. File data di-pin ke /tmp.
Run: python3 test_maintenance_dec16_morning.py
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

TMP = "/tmp/test_maintenance_dec16_morning"
os.makedirs(TMP, exist_ok=True)
b.ORDERS_FILE = os.path.join(TMP, "orders.json")
b.STOCK_CEILING_FILE = os.path.join(TMP, "stock_ceiling.json")
b.DOMAIN_CAP_FILE = os.path.join(TMP, "domain_caps.json")
b.ADMIN_CHAT_ID = 999
b._STOCK_CEILING_CACHE["at"] = 0
b._STOCK_CEILING_CACHE["data"] = {}

PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print("%s %s %s" % ("PASS" if cond else "FAIL", name,
                        "" if cond else extra))


def write_orders(orders):
    with open(b.ORDERS_FILE, "w") as f:
        json.dump(orders, f)


NOW = int(time.time())
SENT = []
b.send_message = lambda chat_id, text, **k: (
    SENT.append((chat_id, text)), {"ok": True, "result": {"message_id": 1}})[1]
QUEUED = []
b._queue_fulfill = lambda oid, src: (QUEUED.append((oid, src)), True)[1]

# ---- (g1) Karuhun: order dibatalkan tapi QRIS dibayar terlambat ----
write_orders([{"order_id": "G1", "status": "cancelled",
               "cancelled_at": NOW - 60, "buyer_chat_id": 111,
               "karuhun_token": "tok1", "karuhun_amount": 2403}])
b._karuhun_check_any_paid = lambda o, timeout=10: ("paid", "TXG1", 2403)
QUEUED.clear()
b._karuhun_check_cancelled_orders(NOW)
_o = b.load_orders()[0]
check("G1 bayar terlambat sesudah batal dipulihkan",
      _o.get("status") == "awaiting_admin" and _o.get("auto_paid")
      and _o.get("karuhun_paid_amount") == 2403
      and QUEUED == [("G1", "karuhun")], repr(_o))

# ---- (g2) QRIS kedua/regen: token lama masih dicek, yang basi tidak ----
_o2 = {"karuhun_token": "baru",
       "karuhun_old_tokens": [
           {"token": "lama-basi", "amount": 2401,
            "at": NOW - b.KARUHUN_QRIS_TTL - b.PAYMENT_GRACE_SECONDS - 60},
           {"token": "lama-segar", "amount": 2402, "at": NOW - 60}]}
check("G2 token regen lama segar ikut dicek, basi dibuang",
      b._karuhun_order_tokens(_o2) == ["baru", "lama-segar"],
      repr(b._karuhun_order_tokens(_o2)))
check("G2 nominal token lama terbaca untuk refund",
      b._karuhun_token_amount(_o2, "lama-segar") == 2402)

# ---- (g3) Provider selain Karuhun: iPaymu expired tapi terbayar ----
b.IPAYMU_ENABLED = True
write_orders([{"order_id": "G3", "status": "expired_ipaymu",
               "buyer_chat_id": 111, "ipaymu_trx_id": "TRXG3",
               "ipaymu_expired_at": NOW - 60, "created_at": NOW - 3600}])
b.ipaymu_check_transaction = lambda trx: {"ok": True, "json": {}}
b._ipaymu_status = lambda payload: (None, {})
b.gateway_payment_state = lambda data: ("paid", "TRXG3")
QUEUED.clear()
b.ipaymu_reconcile_once()
_o = b.load_orders()[0]
check("G3 iPaymu terbayar sesudah expired dipulihkan",
      _o.get("status") == "awaiting_admin" and _o.get("auto_paid")
      and _o.get("paid_source") == "ipaymu"
      and QUEUED == [("G3", "ipaymu")], repr(_o))

# ---- (h) Chunk sebagian gagal: retry hanya chunk yang gagal ----
_accounts = ["akun%02d@contoh.com:pw" % i for i in range(25)]
_order = {"order_id": "H1", "status": "delivery_failed",
          "buyer_chat_id": 111, "product": "regular_1d", "quantity": 25,
          "accounts": _accounts, "accounts_created": 25,
          "created_at": NOW, "domain": "otomatis", "tipe": "acak"}
write_orders([dict(_order)])
_chunk_calls = []
_fail_chunk2 = [True]


def _send_msg_h(chat_id, text, **k):
    if text.startswith("akun"):
        _chunk_calls.append(text.splitlines()[0])
        if _fail_chunk2[0] and text.startswith("akun10@"):
            return {"ok": False, "description": "glitch"}
    return {"ok": True, "result": {"message_id": 2}}


b.send_message = _send_msg_h
b.send_document = lambda *a, **k: {"ok": False, "description": "glitch"}
_real_sleep = time.sleep
time.sleep = lambda s: None
try:
    _ok1 = b.deliver_accounts(dict(_order))
    _fail_chunk2[0] = False
    _saved = b.load_orders()[0]
    _ok2 = b.deliver_accounts(_saved)
finally:
    time.sleep = _real_sleep
check("H1 percobaan pertama gagal sebagian -> False", _ok1 is False)
check("H1 retry hanya kirim chunk yang gagal, bukan ulang semua",
      _ok2 is True and _chunk_calls == ["akun00@contoh.com:pw",
                                        "akun10@contoh.com:pw",
                                        "akun20@contoh.com:pw",
                                        "akun10@contoh.com:pw"],
      repr(_chunk_calls))

# ---- fade_qris idempoten per pesan, QRIS regen tetap bisa di-fade ----
_deletes = []
b.delete_message = lambda cid, mid: (
    _deletes.append(mid), {"ok": False,
                           "description": "message to delete not found"})[1]
b.edit_message_caption = lambda *a, **k: {"ok": False}
b.edit_message = lambda *a, **k: {"ok": False}
_fo = {"order_id": "F1", "buyer_chat_id": 111, "qris_message_id": 40841,
       "total_message_id": None, "qris_buttons_message_id": None}
write_orders([dict(_fo)])
b.fade_qris(111, _fo)
b.fade_qris(111, _fo)
b.fade_qris(111, _fo)
check("F1 fade pesan yang sama hanya sekali",
      _deletes == [40841], repr(_deletes))
_fo["qris_message_id"] = 40999  # QRIS regen, pesan baru
b.fade_qris(111, _fo)
check("F1 fade QRIS regen (pesan baru) tetap jalan",
      _deletes == [40841, 40999], repr(_deletes))

# ---- Retest PO: po_retest_at tercatat saat klaim, sebelum queue ----
# Kondisi live pagi ini: katalog 13, batas urut 0 / acak 7, PO 10 akun
# tipe otomatis. Retest boleh jalan sekali, lalu jeda 5 menit berlaku
# walau worker langsung mengembalikan order ke antrean.
with open(b.STOCK_CEILING_FILE, "w") as f:
    json.dump({"regular_1d:urut": {"n": 0, "at": NOW - 60, "base": 13},
               "regular_1d:acak": {"n": 7, "at": NOW - 60, "base": 13}}, f)
b._STOCK_CEILING_CACHE["at"] = 0
b._STOCK_CEILING_CACHE["data"] = {}
with open(b.DOMAIN_CAP_FILE, "w") as f:
    json.dump({}, f)
_po = {"order_id": "R1", "status": "preorder_waiting", "po_regular": True,
       "is_po": True, "product": "regular_1d", "quantity": 10,
       "buyer_chat_id": 111, "domain": "otomatis", "tipe": "urut",
       "tipe_selected": "otomatis", "created_at": NOW - 3600,
       "modal_total": 1500, "auto_paid": True, "paid_source": "karuhun"}
write_orders([dict(_po)])
b.mm_get_account = lambda: {"ok": True, "json": {"data": {"balance": 100000}}}
b.get_products = lambda force=False: [
    {"id": "regular_1d", "name": "GSuite Regular 1 Hari", "stock": 13,
     "raw_stock": 13, "available": True, "price_per_account": 150}]
_at_queue = []


def _queue_capture(oid, src):
    _cur = b.find_order(b.load_orders(), oid) or {}
    _at_queue.append(_cur.get("po_retest_at"))
    return True


b._queue_fulfill = _queue_capture
b.po_regular_resume_once()
check("R1 retest diantrekan sekali",
      len(_at_queue) == 1, repr(_at_queue))
check("R1 po_retest_at sudah tercatat SEBELUM queue (anti race worker)",
      bool(_at_queue and _at_queue[0]
           and int(time.time()) - int(_at_queue[0]) < 60),
      repr(_at_queue))
# Worker gagal stok: order kembali antre. Sapuan berikut (5 detik)
# TIDAK boleh retest lagi sebelum jeda 5 menit.
_back = b.find_order(b.load_orders(), "R1")
_back["status"] = "preorder_waiting"
_back["fulfill_queued"] = False
b.save_one_order(_back)
b.po_regular_resume_once()
check("R1 sapuan berikut tidak menghantam supplier lagi",
      len(_at_queue) == 1, repr(_at_queue))

print("%d passed, %d failed" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
