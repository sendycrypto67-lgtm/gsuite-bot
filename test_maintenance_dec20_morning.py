"""Tes regresi perawatan pagi 20 Des 2026: skenario (g) pembayaran
terlambat/QRIS kedua sudut baru (satu order batal korup tidak boleh
memacetkan pemulihan pembayaran terlambat order lain, pembayaran
kedua dikredit tepat sekali, pembayaran sesudah refund masuk dompet
bukan fulfill ulang, kandidat order+topup ambigu tidak ditebak) dan
(h) pengiriman sebagian sudut baru (progres chunk korup dan hitungan
retry korup tidak boleh memacetkan pengiriman order lain, chunk
terakhir gagal hanya chunk itu yang diulang).

Mock-only: tanpa Telegram asli, tanpa getUpdates, tanpa order
supplier, tanpa bot kedua. Semua file data di-pin ke /tmp.
Run: python3 test_maintenance_dec20_morning.py
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

TMP = "/tmp/test_maintenance_dec20_morning"
os.makedirs(TMP, exist_ok=True)
for _name in list(vars(b)):
    if _name.endswith("_FILE") and isinstance(getattr(b, _name), str):
        setattr(b, _name, os.path.join(TMP, _name.lower() + ".json"))
        for _suffix in ("", ".bak"):
            if os.path.exists(getattr(b, _name) + _suffix):
                os.remove(getattr(b, _name) + _suffix)
b.ADMIN_CHAT_ID = 999
NOW = int(time.time())
PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print("%s %s %s" % ("PASS" if cond else "FAIL", name,
                        "" if cond else extra))


sent = []
b.send_message = lambda cid, text, **kw: sent.append((cid, text)) or {
    "ok": True, "result": {"message_id": len(sent)}}
b.send_document = lambda *a, **kw: {"ok": False, "description": "glitch"}
queued = []
b._queue_fulfill = lambda oid, src: (queued.append((oid, src)), True)[1]
_real_sleep = time.sleep
time.sleep = lambda s: None


def write_orders(orders):
    with open(b.ORDERS_FILE, "w") as f:
        json.dump(orders, f)


def base_order(oid, **kw):
    o = {"order_id": oid, "buyer_chat_id": 111, "product": "regular_1d",
         "quantity": 10, "status": "cancelled", "created_at": NOW - 600,
         "karuhun_token": "tok-" + oid, "karuhun_amount": 2403,
         "karuhun_expired_at": NOW + 300}
    o.update(kw)
    return o


# ---- (g1) order batal korup di depan tidak memacetkan yang lain ----
write_orders([
    base_order("G-KORUP", cancelled_at="bukan-angka"),
    base_order("G-TERLAMBAT", cancelled_at=NOW - 60),
])
b._karuhun_check_any_paid = lambda o, timeout=10: (
    ("paid", "TX-TERLAMBAT", 2403)
    if o.get("order_id") == "G-TERLAMBAT" else ("unpaid", None, None))
queued.clear()
try:
    b._karuhun_check_cancelled_orders(NOW)
    _err = ""
except Exception as e:
    _err = repr(e)
_orders = {o["order_id"]: o for o in b.load_orders()}
check("G1 pembayaran terlambat tetap dipulihkan walau order korup di depan",
      not _err
      and _orders["G-TERLAMBAT"].get("status") == "awaiting_admin"
      and _orders["G-TERLAMBAT"].get("auto_paid")
      and queued == [("G-TERLAMBAT", "karuhun")],
      _err + repr(_orders.get("G-TERLAMBAT")) + repr(queued))

# ---- (g2) pembayaran kedua dikredit tepat sekali per txid ----
b._save_json(b.USER_BALANCES_FILE,
             {"users": {}, "debits": {}, "credited_txids": [],
              "credits": {}})
write_orders([base_order("G-DONE", status="done",
                         karuhun_transaction_id="TX-PERTAMA")])
_o = b.load_orders()[0]
_first = b._credit_order_second_payment(_o, 2403, "TX-KEDUA")
_second = b._credit_order_second_payment(_o, 2403, "TX-KEDUA")
_bal = b._load_json(b.USER_BALANCES_FILE, {})
check("G2 pembayaran kedua dikredit tepat sekali",
      _first is True and _second is False
      and _bal["users"]["111"]["balance"] == 2403,
      repr((_first, _second, _bal)))

# ---- (g3) pembayaran sesudah refund masuk dompet, bukan fulfill ----
write_orders([base_order("G-REFUND", status="refunded")])
queued.clear()
_ok = b._karuhun_apply_candidate(
    "order_recover", b.load_orders()[0], 2403, "TX-SESUDAH-REFUND")
_bal = b._load_json(b.USER_BALANCES_FILE, {})
check("G3 bayar sesudah refund dikredit dompet tanpa fulfill ulang",
      _ok is True and queued == []
      and _bal["users"]["111"]["balance"] == 4806
      and b.load_orders()[0].get("status") == "refunded",
      repr((_ok, queued, _bal)))

# ---- (g4) kandidat order+topup nominal sama: ambigu, tidak ditebak ----
_orders = [base_order("G-AMBIGU", status="expired_karuhun",
                      karuhun_amount=5001)]
_topups = [{"topup_id": "T-AMBIGU", "status": "expired_karuhun",
            "karuhun_amount": 5001, "created_at": NOW - 600,
            "karuhun_expired_at": NOW + 300}]
_cands = b._karuhun_tx_candidates(5001, NOW, "TX-AMBIGU",
                                  orders=_orders, topups=_topups)
check("G4 kandidat order+topup ambigu terdeteksi dua-duanya",
      sorted(k for k, _r in _cands) == ["order_recover", "topup_recover"],
      repr(_cands))


# ---- (h1) progres chunk korup (bukan list) tidak crash ----
def delivery_order(oid, **kw):
    o = {"order_id": oid, "status": "delivery_failed",
         "buyer_chat_id": 111, "product": "regular_1d", "quantity": 10,
         "accounts": ["a%02d@contoh.com:pw" % i for i in range(10)],
         "accounts_created": 10, "created_at": NOW,
         "domain": "otomatis", "tipe": "acak",
         "delivery_header_sent": True}
    o.update(kw)
    return o


write_orders([delivery_order("H-KORUP", delivery_chunks_sent=3)])
try:
    _ok = b.deliver_accounts(b.load_orders()[0])
    _err = ""
except Exception as e:
    _ok, _err = False, repr(e)
check("H1 delivery_chunks_sent korup tidak crash, akun tetap terkirim",
      _ok is True and not _err, _err)

# ---- (h2) hitungan retry korup di depan tidak memacetkan resend lain ----
write_orders([
    delivery_order("H-RETRY-KORUP", delivery_retry_count="banyak"),
    delivery_order("H-RETRY-OK"),
])
try:
    b.delivery_failed_resend_once()
    _err = ""
except Exception as e:
    _err = repr(e)
_orders = {o["order_id"]: o for o in b.load_orders()}
check("H2 resend order lain tetap jalan walau retry_count korup di depan",
      not _err and _orders["H-RETRY-OK"].get("status") == "done",
      _err + repr(_orders))

# ---- (h3) chunk terakhir gagal: retry hanya chunk terakhir ----
_accounts = ["akun%02d@contoh.com:pw" % i for i in range(25)]
_order = delivery_order("H-CHUNK", quantity=25, accounts=_accounts,
                        accounts_created=25)
write_orders([dict(_order)])
_chunk_calls = []
_fail_last = [True]


def _send_msg_h(chat_id, text, **k):
    if text.startswith("akun"):
        _chunk_calls.append(text.splitlines()[0])
        if _fail_last[0] and text.startswith("akun20@"):
            return {"ok": False, "description": "glitch"}
    return {"ok": True, "result": {"message_id": 2}}


b.send_message = _send_msg_h
_ok1 = b.deliver_accounts(dict(_order))
_fail_last[0] = False
_chunk_calls.clear()
_ok2 = b.deliver_accounts(b.load_orders()[0])
check("H3 chunk terakhir gagal, retry hanya chunk terakhir",
      _ok1 is False and _ok2 is True
      and _chunk_calls == ["akun20@contoh.com:pw"],
      repr((_ok1, _ok2, _chunk_calls)))

time.sleep = _real_sleep
print("\n%d/%d lolos" % (len(PASS), len(PASS) + len(FAIL)))
if FAIL:
    print("GAGAL:", FAIL)
    sys.exit(1)
