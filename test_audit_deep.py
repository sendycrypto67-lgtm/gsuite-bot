"""Tests for the deep audit (Sendy, 7 Des 2026): gaps found by the
audit-area-5 review that had ZERO coverage before this file.

- b1: referral coupon 30-day expiry (boundary: at TTL, 1s past).
- c2: coupon reserved by a long-waiting PO + coupon expires mid-PO.
- j1: orders.json corrupt -> restore from .bak.
- a2: coupon becomes "dipakai" when its order goes done.
- a3: coupon release for the new terminal statuses (expired_karuhun,
  expired_2328 — audit fix F4) + second failure expires the coupon.

Mock-based, no RDP, no network, no Telegram. Run: python3 test_audit_deep.py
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


GIVER = 555555
TMP_TIER = "/tmp/test_audit_deep_tier.json"
TMP_BAL = "/tmp/test_audit_deep_balances.json"
TMP_REF = "/tmp/test_audit_deep_referrals.json"
TMP_ORD = "/tmp/test_audit_deep_orders.json"
_ORIG_TIER = b.PRICE_TIER_FILE
_ORIG_BAL = b.USER_BALANCES_FILE
_ORIG_REF = b.REFERRALS_FILE
_ORIG_ORD = b.ORDERS_FILE
b.PRICE_TIER_FILE = TMP_TIER
b.USER_BALANCES_FILE = TMP_BAL
b.REFERRALS_FILE = TMP_REF
b.ORDERS_FILE = TMP_ORD

_ORIG_SEND = b.send_message
b.send_message = lambda *a, **k: {"ok": True}

NOW = int(time.time())


def reset_files():
    for p in (TMP_TIER, TMP_BAL, TMP_REF, TMP_ORD, TMP_ORD + ".bak"):
        if os.path.exists(p):
            os.remove(p)
    b._save_price_tier({"grandfathered": {}, "flipped": {}})


def mk_coupon(cid="CPN-TEST1", owner=GIVER, issued_ago=0, order_id=None):
    data = b._load_referrals()
    c = {"id": cid, "pemilik": owner, "status": "aktif",
         "diterbitkan": NOW - issued_ago,
         "kedaluwarsa": NOW - issued_ago + b.REFERRAL_COUPON_TTL,
         "order_id": order_id, "used_order_id": None, "failed_uses": 0,
         "referral_pengguna_baru": 333333}
    data.setdefault("coupons", []).append(c)
    b._save_referrals(data)
    return c


def set_orders(orders):
    b._save_json(TMP_ORD, orders)


def get_coupon(cid="CPN-TEST1"):
    for c in b._load_referrals().get("coupons") or []:
        if c.get("id") == cid:
            return c
    return None


# ================= b1. coupon 30-day expiry =================
reset_files()
mk_coupon(issued_ago=0)
check("b1 fresh coupon is active",
      b.kupon_aktif(GIVER) is not None
      and b.kupon_aktif(GIVER)["id"] == "CPN-TEST1")

reset_files()
mk_coupon(issued_ago=b.REFERRAL_COUPON_TTL - 60)
check("b1 coupon 1 minute before TTL is still active",
      b.kupon_aktif(GIVER) is not None)

reset_files()
mk_coupon(issued_ago=b.REFERRAL_COUPON_TTL + 1)
check("b1 coupon 1s past TTL is expired, not returned",
      b.kupon_aktif(GIVER) is None
      and get_coupon()["status"] == "kedaluwarsa")

reset_files()
mk_coupon(issued_ago=b.REFERRAL_COUPON_TTL + 1)
check("b1 expired coupon does not give referral price",
      b.referral_coupon_applies("regular_1d", 20, GIVER) is False)

reset_files()
mk_coupon(issued_ago=b.REFERRAL_COUPON_TTL + 86400)
check("b1 coupon expired a day ago is marked kedaluwarsa",
      b.kupon_aktif(GIVER) is None
      and get_coupon()["status"] == "kedaluwarsa")

# ================= c2. coupon reserved by a long-waiting PO =================
reset_files()
# PO menunggu lama (preorder_waiting, no trx): kupon tetap terikat,
# tidak bisa dipakai order lain.
mk_coupon(order_id="ORD-PO1")
set_orders([{"order_id": "ORD-PO1", "status": "preorder_waiting",
             "buyer_chat_id": GIVER, "product": "regular_1d",
             "quantity": 20, "_v": 1}])
check("c2 coupon reserved by waiting PO is not active for another order",
      b.kupon_aktif(GIVER) is None
      and get_coupon()["status"] == "aktif"
      and get_coupon()["order_id"] == "ORD-PO1")

# Kupon kedaluwarsa DI TENGAH PO menunggu: kupon_aktif menandainya
# kedaluwarsa (bukan tetap terikat sampai PO selesai).
reset_files()
mk_coupon(cid="CPN-TEST2", issued_ago=b.REFERRAL_COUPON_TTL + 10,
          order_id="ORD-PO2")
set_orders([{"order_id": "ORD-PO2", "status": "preorder_waiting",
             "buyer_chat_id": GIVER, "product": "regular_1d",
             "quantity": 20, "_v": 1}])
check("c2 coupon expiring mid-PO is marked kedaluwarsa, not held",
      b.kupon_aktif(GIVER) is None
      and get_coupon("CPN-TEST2")["status"] == "kedaluwarsa")

# PO dibatalkan (terminal) -> kupon dilepas, bisa dipakai lagi sekali.
reset_files()
mk_coupon(order_id="ORD-PO3")
set_orders([{"order_id": "ORD-PO3", "status": "cancelled",
             "buyer_chat_id": GIVER, "product": "regular_1d",
             "quantity": 20, "_v": 1}])
check("c2 coupon released when PO order is cancelled",
      b.kupon_aktif(GIVER) is not None
      and get_coupon()["order_id"] is None
      and get_coupon()["failed_uses"] == 1)

# ================= a2. coupon becomes dipakai when order done =================
reset_files()
mk_coupon(order_id="ORD-DONE1")
set_orders([{"order_id": "ORD-DONE1", "status": "done",
             "buyer_chat_id": GIVER, "product": "regular_1d",
             "quantity": 20, "_v": 1}])
check("a2 coupon of done order becomes dipakai, not active",
      b.kupon_aktif(GIVER) is None
      and get_coupon()["status"] == "dipakai"
      and get_coupon()["used_order_id"] == "ORD-DONE1")

# ================= a3. release for new terminal statuses (F4) =================
for _st in ("expired_karuhun", "expired_2328"):
    reset_files()
    mk_coupon(order_id="ORD-EXP1")
    set_orders([{"order_id": "ORD-EXP1", "status": _st,
                 "buyer_chat_id": GIVER, "product": "regular_1d",
                 "quantity": 20, "_v": 1}])
    check("a3 coupon released when user order %s" % _st,
          b.kupon_aktif(GIVER) is not None
          and get_coupon()["order_id"] is None
          and get_coupon()["failed_uses"] == 1)

# Pemakai kedua juga gagal -> kupon kedaluwarsa (tidak bisa dipakai lagi).
reset_files()
mk_coupon(order_id="ORD-EXP2")
data = b._load_referrals()
data["coupons"][0]["failed_uses"] = 1
b._save_referrals(data)
set_orders([{"order_id": "ORD-EXP2", "status": "expired_karuhun",
             "buyer_chat_id": GIVER, "product": "regular_1d",
             "quantity": 20, "_v": 1}])
check("a3 second failed use expires the coupon",
      b.kupon_aktif(GIVER) is None
      and get_coupon()["status"] == "kedaluwarsa")

# Order pemakai hilang dari orders.json -> kupon dilepas (bukan nyangkut).
reset_files()
mk_coupon(order_id="ORD-GONE")
set_orders([])
check("a3 coupon released when its order is gone from orders.json",
      b.kupon_aktif(GIVER) is not None
      and get_coupon()["order_id"] is None)

# ================= j1. orders.json corrupt -> restore from .bak =================
reset_files()
_good = [{"order_id": "ORD-BAK1", "status": "done", "buyer_chat_id": 111,
          "product": "regular_1d", "quantity": 10, "_v": 3},
         {"order_id": "ORD-BAK2", "status": "awaiting_karuhun",
          "buyer_chat_id": 222, "product": "regular_3d", "quantity": 20,
          "_v": 1}]
b._save_json(TMP_ORD + ".bak", _good)
with open(TMP_ORD, "w") as f:
    f.write("{ini bukan json yang valid,,,")
b.send_message = lambda *a, **k: {"ok": True}
_restored = b.load_orders()
check("j1 corrupt orders.json restores both orders from .bak",
      isinstance(_restored, list) and len(_restored) == 2
      and {o["order_id"] for o in _restored} == {"ORD-BAK1", "ORD-BAK2"},
      "got %r" % (_restored,))

# File utama kosong (0 byte) -> pulih dari .bak juga.
reset_files()
b._save_json(TMP_ORD + ".bak", _good)
open(TMP_ORD, "w").close()
_restored2 = b.load_orders()
check("j1 empty orders.json restores from .bak",
      isinstance(_restored2, list) and len(_restored2) == 2,
      "got %r" % (_restored2,))

# Tanpa .bak -> balik list kosong, tidak melempar.
reset_files()
with open(TMP_ORD, "w") as f:
    f.write("{{{rusak")
check("j1 corrupt orders.json without .bak returns []",
      b.load_orders() == [])

# ================= F8. refund memakai nominal token yang dibayar =================
reset_files()
_o_f8 = {"order_id": "ORD-F8", "status": "awaiting_karuhun",
         "buyer_chat_id": GIVER, "karuhun_token": "TOK-NEW",
         "karuhun_amount": 10525,
         "karuhun_old_tokens": [{"token": "TOK-OLD", "amount": 10427,
                                  "at": NOW - 100}],
         "karuhun_expired_at": NOW + 900, "_v": 1}
check("F8 token amount: aktif -> karuhun_amount, lama -> amount tersimpan",
      b._karuhun_token_amount(_o_f8, "TOK-NEW") == 10525
      and b._karuhun_token_amount(_o_f8, "TOK-OLD") == 10427
      and b._karuhun_token_amount(_o_f8, "TOK-???") is None)

_orig_check = b.karuhun_check_payment
b.karuhun_check_payment = lambda token, timeout=10: (
    {"ok": True, "json": {"paid": True, "transactionId": "TX-OLD-1"}}
    if token == "TOK-OLD"
    else {"ok": True, "json": {"paid": False}})
_st, _tx, _amt = b._karuhun_check_any_paid(_o_f8)
check("F8 check_any_paid: token lama terbayar -> paid + amount token lama",
      _st == "paid" and _tx == "TX-OLD-1" and _amt == 10427,
      "got %r %r %r" % (_st, _tx, _amt))
b.karuhun_check_payment = _orig_check

# Poll asli menyimpan karuhun_paid_amount saat token lama yang terbayar.
reset_files()
_orig_q = b._queue_fulfill
b._queue_fulfill = lambda *a, **k: True
b.karuhun_check_payment = lambda token, timeout=10: (
    {"ok": True, "json": {"paid": True, "transactionId": "TX-OLD-1"}}
    if token == "TOK-OLD"
    else {"ok": True, "json": {"paid": False}})
set_orders([dict(_o_f8)])
b.karuhun_poll_once()
_after_f8 = b.load_orders()[0]
check("F8 poll asli menyimpan karuhun_paid_amount token lama",
      _after_f8.get("karuhun_paid_amount") == 10427
      and _after_f8.get("karuhun_transaction_id") == "TX-OLD-1",
      "got %r" % (_after_f8,))
b.karuhun_check_payment = _orig_check
b._queue_fulfill = _orig_q

# Refund terminal memakai karuhun_paid_amount, bukan karuhun_amount.
reset_files()
b.send_message = lambda *a, **k: {"ok": True}
_o_ref = {"order_id": "ORD-F8R", "status": "failed_create",
          "buyer_chat_id": GIVER, "buyer_username": "tester",
          "product": "regular_1d", "quantity": 50, "auto_paid": True,
          "karuhun_amount": 10525, "karuhun_paid_amount": 10427,
          "manual_total": 10525, "_v": 1}
set_orders([dict(_o_ref)])
b._save_json(TMP_BAL, {"users": {str(GIVER): {"balance": 0}}})
_ok = b._refund_balance_order_terminal(dict(_o_ref), "supplier gagal")
_bal = b.get_user_balance(GIVER)
check("F8 refund terminal mengkredit nominal yang benar-benar dibayar",
      _ok and _bal == 10427, "got ok=%r bal=%r" % (_ok, _bal))
# Tanpa karuhun_paid_amount: fallback ke karuhun_amount (perilaku lama).
reset_files()
_o_ref2 = dict(_o_ref, order_id="ORD-F8R2")
del _o_ref2["karuhun_paid_amount"]
set_orders([dict(_o_ref2)])
b._save_json(TMP_BAL, {"users": {str(GIVER): {"balance": 0}}})
_ok2 = b._refund_balance_order_terminal(dict(_o_ref2), "supplier gagal")
check("F8 refund tanpa paid_amount fallback ke karuhun_amount",
      _ok2 and b.get_user_balance(GIVER) == 10525,
      "got ok=%r bal=%r" % (_ok2, b.get_user_balance(GIVER)))

# ================= h1. _topup_recover_from_tx (dulu NOL TES) =================
TMP_TOP = "/tmp/test_audit_deep_topups.json"
_ORIG_TOP = b.TOPUPS_FILE
b.TOPUPS_FILE = TMP_TOP


def set_topups(topups):
    b._save_json(TMP_TOP, topups)


reset_files()
if os.path.exists(TMP_TOP):
    os.remove(TMP_TOP)
set_topups([{"topup_id": "TOP-1", "status": "awaiting_karuhun",
             "buyer_chat_id": GIVER, "amount": 10000,
             "karuhun_amount": 10700, "created_at": NOW - 600,
             "karuhun_expired_at": NOW + 300, "_v": 1}])
b._save_json(TMP_BAL, {"users": {str(GIVER): {"balance": 0}}})
check("h1 orphan tx cocok nominal+waktu -> topup dikredit nominal",
      b._topup_recover_from_tx({"amount": 10700, "transactionId": "TX-TOP1",
                                "timestamp": NOW - 400}) is True
      and b.get_user_balance(GIVER) == 10000,
      "got bal=%r" % b.get_user_balance(GIVER))

# Tx yang sama lagi: sudah tertaut (done) -> True tanpa kredit ganda.
check("h1 tx yang sama tidak dikredit 2x",
      b._topup_recover_from_tx({"amount": 10700, "transactionId": "TX-TOP1",
                                "timestamp": NOW - 400}) is True
      and b.get_user_balance(GIVER) == 10000,
      "got bal=%r" % b.get_user_balance(GIVER))

# Nominal tidak cocok -> False, saldo tidak berubah.
reset_files()
if os.path.exists(TMP_TOP):
    os.remove(TMP_TOP)
set_topups([{"topup_id": "TOP-2", "status": "awaiting_karuhun",
             "buyer_chat_id": GIVER, "amount": 10000,
             "karuhun_amount": 10700, "created_at": NOW - 600,
             "karuhun_expired_at": NOW + 300, "_v": 1}])
b._save_json(TMP_BAL, {"users": {str(GIVER): {"balance": 0}}})
check("h1 nominal tidak cocok -> tidak dipulihkan",
      b._topup_recover_from_tx({"amount": 99999, "transactionId": "TX-X",
                                "timestamp": NOW - 400}) is False
      and b.get_user_balance(GIVER) == 0)

# Dua kandidat (nominal+waktu sama) -> ambigu, False.
reset_files()
if os.path.exists(TMP_TOP):
    os.remove(TMP_TOP)
set_topups([{"topup_id": "TOP-3A", "status": "awaiting_karuhun",
             "buyer_chat_id": GIVER, "amount": 10000,
             "karuhun_amount": 10700, "created_at": NOW - 600,
             "karuhun_expired_at": NOW + 300, "_v": 1},
            {"topup_id": "TOP-3B", "status": "awaiting_karuhun",
             "buyer_chat_id": GIVER, "amount": 10000,
             "karuhun_amount": 10700, "created_at": NOW - 600,
             "karuhun_expired_at": NOW + 300, "_v": 1}])
check("h1 dua kandidat -> ambigu, tidak dipulihkan",
      b._topup_recover_from_tx({"amount": 10700, "transactionId": "TX-Y",
                                "timestamp": NOW - 400}) is False)

# Tx tanpa amount/txid -> False.
check("h1 tx tanpa amount/txid -> False",
      b._topup_recover_from_tx({"amount": 0, "transactionId": ""}) is False)
b.TOPUPS_FILE = _ORIG_TOP
if os.path.exists(TMP_TOP):
    os.remove(TMP_TOP)

# Restore: kembalikan file + stub.
b.send_message = _ORIG_SEND
b.PRICE_TIER_FILE = _ORIG_TIER
b.USER_BALANCES_FILE = _ORIG_BAL
b.REFERRALS_FILE = _ORIG_REF
b.ORDERS_FILE = _ORIG_ORD
for p in (TMP_TIER, TMP_BAL, TMP_REF, TMP_ORD, TMP_ORD + ".bak"):
    if os.path.exists(p):
        os.remove(p)

# ================= R5. retry level request (transien saja) =================
import urllib.error as _urlerr
import urllib.request as _urlreq

_orig_urlopen = _urlreq.urlopen
_orig_karuhun_enabled = b.KARUHUN_ENABLED
_orig_karuhun_base = b.KARUHUN_BASE
_orig_karuhun_key = b.KARUHUN_API_KEY
b.KARUHUN_ENABLED = True
b.KARUHUN_BASE = "https://kqris.test"
b.KARUHUN_API_KEY = "TESTKEY"
_calls = [0]


class _FakeResp:
    def __init__(self, body):
        self._body = body

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _urlopen_fail_once_then_ok(req, timeout=None):
    _calls[0] += 1
    if _calls[0] == 1:
        raise _urlerr.URLError("koneksi putus sesaat")
    return _FakeResp(b'{"success": true, "data": {"token": "TOK1"}}')


_urlreq.urlopen = _urlopen_fail_once_then_ok
_orig_sleep = __import__("time").sleep
import time as _time_mod
_time_mod.sleep = lambda s: None
_res = b.karuhun_request("POST", "/v1/payment/check", {"token": "TOK1"})
check("R5 karuhun retry: blip jaringan 1x lalu sukses",
      _res.get("ok") and _calls[0] == 2, "got %r calls=%d" % (_res, _calls[0]))

# HTTP 400 (bukan transien) TIDAK diulang: tepat 1 panggilan.
_calls[0] = 0


def _urlopen_http400(req, timeout=None):
    _calls[0] += 1
    raise _urlerr.HTTPError(req.full_url, 400, "Bad Request", {}, None)


_urlreq.urlopen = _urlopen_http400
_res = b.karuhun_request("POST", "/v1/payment/check", {"token": "TOK1"})
check("R5 HTTP 400 tidak di-retry (1 panggilan)",
      not _res.get("ok") and _calls[0] == 1, "got %r calls=%d" % (_res, _calls[0]))

# HTTP 503 diulang sampai 3x lalu gagal (tidak sukses palsu).
_calls[0] = 0


def _urlopen_http503(req, timeout=None):
    _calls[0] += 1
    raise _urlerr.HTTPError(req.full_url, 503, "Service Unavailable", {}, None)


_urlreq.urlopen = _urlopen_http503
_res = b.karuhun_request("POST", "/v1/payment/check", {"token": "TOK1"})
check("R5 HTTP 503 di-retry 3x lalu gagal",
      not _res.get("ok") and _calls[0] == 3, "got %r calls=%d" % (_res, _calls[0]))

# Payload success=false (error bisnis) TIDAK diulang.
_calls[0] = 0


def _urlopen_business_fail(req, timeout=None):
    _calls[0] += 1
    return _FakeResp(b'{"success": false, "message": "token tidak ditemukan"}')


_urlreq.urlopen = _urlopen_business_fail
_res = b.karuhun_request("POST", "/v1/payment/check", {"token": "TOK1"})
check("R5 success=false tidak di-retry (1 panggilan)",
      not _res.get("ok") and _calls[0] == 1, "got %r calls=%d" % (_res, _calls[0]))

_urlreq.urlopen = _orig_urlopen
_time_mod.sleep = _orig_sleep
b.KARUHUN_ENABLED = _orig_karuhun_enabled
b.KARUHUN_BASE = _orig_karuhun_base
b.KARUHUN_API_KEY = _orig_karuhun_key

print("test_audit_deep: %d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
