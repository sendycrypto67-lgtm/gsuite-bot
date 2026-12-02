"""Tests for buyer balance (deposit) feature (Sendy, 2 Des 2026 22:53 WIB).
Mock-based, no RDP, no network, no Telegram, no real money.
Run: python3 test_balance.py

Spec (approved 2 Des 2026 22:53 WIB, idea from MM admin Shorca's example
script — adapted, NOT copied: example prices were wrong, async + httpx +
sqlite, this bot is sync + urllib + JSON on Python 3.8):
- Each buyer has a balance (starts 0), visible in menu/profile/saldo screen.
- Top up via Karuhun dynamic QRIS (same machinery as orders: unique code,
  15-min TTL, poll, reconcile). Credited amount = chosen nominal, NOT the
  paid total (unique code 1-99 goes to ShopeePay, not to balance).
  Credit exactly once per Karuhun transactionId.
- Pay with balance: debit FIRST (atomic, idempotent per order), then
  fulfill through the existing machinery (atomic claim, idempotency,
  retry). QRIS-per-order flow is unchanged.
- Auto refund to balance (balance-paid orders ONLY): full refund on
  terminal failure, partial refund for failed accounts only (failed x
  sell price), delivered accounts still sent. Refund exactly once.
- Pending balance orders resume after restart via the existing
  paid-waiting (60s) / auto-retry (15 min) / restock-retry loops.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

PASS = []
FAIL = []


def check(name, cond, extra=""):
    if cond:
        PASS.append(name)
        print("PASS %s" % name)
    else:
        FAIL.append(name)
        print("FAIL %s %s" % (name, extra))


# ---------- shared stubs ----------
sent = []          # (chat_id, text)
queue_calls = []   # (order_id, source)


def _send(chat_id, text, reply_markup=None, parse_mode=None):
    sent.append((chat_id, text))
    return {"ok": True, "result": {"message_id": len(sent)}}


def _send_photo(chat_id, path, caption=None, reply_markup=None, parse_mode=None):
    sent.append((chat_id, caption or ""))
    return {"ok": True, "result": {"message_id": len(sent)}}


b.send_message = _send
b.send_photo = _send_photo
b._queue_fulfill = lambda oid, src: queue_calls.append((oid, src)) or True

# Balances live in a temp file so tests never touch real data.
TMP_BAL = "/tmp/test_balance_balances.json"
if os.path.exists(TMP_BAL):
    os.remove(TMP_BAL)
b.USER_BALANCES_FILE = TMP_BAL

# Orders store (in-memory) for refund / pay tests.
store_o = {}


def _load_o():
    return [dict(o) for o in store_o.values()]


def _save_o(order):
    store_o[order["order_id"]] = dict(order)


b.load_orders = _load_o
b.save_one_order = _save_o

# Top-ups store (in-memory).
store_t = {}


def _load_t():
    return [dict(t) for t in store_t.values()]


def _save_t(topup):
    store_t[topup["topup_id"]] = dict(topup)


def _save_ts(topups):
    store_t.clear()
    for t in topups:
        store_t[t["topup_id"]] = dict(t)


b.load_topups = _load_t
b.save_one_topup = _save_t
b.save_topups = _save_ts


def reset_all():
    store_o.clear()
    store_t.clear()
    sent.clear()
    queue_calls.clear()
    if os.path.exists(TMP_BAL):
        os.remove(TMP_BAL)


def balance_order(oid, status="awaiting_payment_choice", paid_via_balance=False,
                  manual_total=2005, sell_each=190, qty=10):
    o = {"order_id": oid, "status": status, "product": "regular_1d",
         "product_name": "GSuite Regular 1 Hari", "quantity": qty,
         "modal_total": 1500, "sell_each": sell_each,
         "sell_total": sell_each * qty, "manual_total": manual_total,
         "pay_total": manual_total, "buyer_username": "tester",
         "buyer_chat_id": 111, "tipe": "acak", "req_password": None,
         "_v": 1}
    if paid_via_balance:
        o["paid_via_balance"] = True
        o["payment_method"] = "balance"
        o["balance_paid"] = manual_total
        o["paid_source"] = "balance"
        o["auto_paid"] = True
    return o


CHAT = 111

# ================= A. balance primitives =================
reset_all()
check("A1: fresh balance is 0", b.get_user_balance(CHAT) == 0)
b._credit_balance(CHAT, 10000, "tes")
check("A2: credit 10000 -> balance 10000",
      b.get_user_balance(CHAT) == 10000, repr(b.get_user_balance(CHAT)))
check("A3: debit 2005 once -> balance 7995",
      b._debit_balance_for_order(CHAT, "ORD-1", 2005) is True
      and b.get_user_balance(CHAT) == 7995, repr(b.get_user_balance(CHAT)))
check("A4: debit same order_id again is no-op (no double debit)",
      b._debit_balance_for_order(CHAT, "ORD-1", 2005) is True
      and b.get_user_balance(CHAT) == 7995, repr(b.get_user_balance(CHAT)))
check("A5: debit different order deducts again",
      b._debit_balance_for_order(CHAT, "ORD-2", 2005) is True
      and b.get_user_balance(CHAT) == 5990, repr(b.get_user_balance(CHAT)))
check("A6: debit more than balance refused, balance unchanged",
      b._debit_balance_for_order(CHAT, "ORD-3", 99999) is False
      and b.get_user_balance(CHAT) == 5990, repr(b.get_user_balance(CHAT)))

# ================= B. top-up credit once =================
reset_all()
b._credit_balance(CHAT, 0, "noop")  # creates file structure harmlessly
top1 = {"topup_id": "TP-1", "buyer_chat_id": CHAT, "buyer_username": "tester",
        "amount": 10000, "status": "awaiting_karuhun",
        "karuhun_amount": 10050, "karuhun_token": "TOK-1",
        "created_at": int(time.time()), "karuhun_expired_at": int(time.time()) + 900}
store_t["TP-1"] = dict(top1)
check("B1: credit topup 10000 (nominal, not 10050) once",
      b._credit_topup(top1, "TX-TOPUP-1") is True
      and b.get_user_balance(CHAT) == 10000
      and store_t["TP-1"]["status"] == "done", repr(b.get_user_balance(CHAT)))
check("B2: same txid again does not credit twice",
      b._credit_topup(top1, "TX-TOPUP-1") is False
      and b.get_user_balance(CHAT) == 10000, repr(b.get_user_balance(CHAT)))
top2 = {"topup_id": "TP-2", "buyer_chat_id": CHAT, "buyer_username": "tester",
        "amount": 20000, "status": "awaiting_karuhun",
        "karuhun_amount": 20033, "karuhun_token": "TOK-2",
        "created_at": int(time.time()), "karuhun_expired_at": int(time.time()) + 900}
store_t["TP-2"] = dict(top2)
check("B3: second topup with different txid credits again",
      b._credit_topup(top2, "TX-TOPUP-2") is True
      and b.get_user_balance(CHAT) == 30000, repr(b.get_user_balance(CHAT)))

# ================= C. refund once =================
reset_all()
b._credit_balance(CHAT, 5000, "awal")
o = balance_order("ORD-R1", status="failed_api", paid_via_balance=True)
o["api_error"] = "out_of_stock"
store_o["ORD-R1"] = dict(o)
check("C1: full refund balance order once",
      b._refund_balance_order(o, 2005, "gagal total") is True
      and b.get_user_balance(CHAT) == 7005
      and store_o["ORD-R1"].get("balance_refunded") == 2005,
      repr((b.get_user_balance(CHAT), store_o["ORD-R1"])))
check("C2: second refund call is no-op",
      b._refund_balance_order(o, 2005, "gagal total") is False
      and b.get_user_balance(CHAT) == 7005, repr(b.get_user_balance(CHAT)))
o2 = balance_order("ORD-R2", status="failed_api", paid_via_balance=False)
store_o["ORD-R2"] = dict(o2)
check("C3: QRIS order never gets balance refund",
      b._refund_balance_order(o2, 2005, "gagal total") is False
      and b.get_user_balance(CHAT) == 7005, repr(b.get_user_balance(CHAT)))
o3 = balance_order("ORD-R3", status="failed_api", paid_via_balance=True)
store_o["ORD-R3"] = dict(o3)
check("C4: terminal refund sets status refunded + notifies buyer",
      b._refund_balance_order_terminal(o3, "out_of_stock") is True
      and store_o["ORD-R3"]["status"] == "refunded"
      and any("kembali ke saldo" in t for _, t in sent),
      repr(store_o["ORD-R3"]))
# Partial refunds.
o4 = balance_order("ORD-R4", status="done", paid_via_balance=True,
                   sell_each=200, qty=10, manual_total=2000)
store_o["ORD-R4"] = dict(o4)
b._credit_balance(CHAT, 0, "noop")
bal_before = b.get_user_balance(CHAT)
check("C5: partial 8/10 created -> refund 2x200 only",
      b._balance_partial_refund(o4, {"accounts_created": 8,
                                     "accounts": ["a"] * 8}) == 400
      and b.get_user_balance(CHAT) == bal_before + 400,
      repr(b.get_user_balance(CHAT)))
check("C6: partial refund second call is 0 (flag already set)",
      b._balance_partial_refund(o4, {"accounts_created": 8,
                                     "accounts": ["a"] * 8}) == 0
      and b.get_user_balance(CHAT) == bal_before + 400)
o5 = balance_order("ORD-R5", status="done", paid_via_balance=True,
                   sell_each=200, qty=10, manual_total=2000)
store_o["ORD-R5"] = dict(o5)
check("C7: bonus (12 created for 10 ordered) -> no refund",
      b._balance_partial_refund(o5, {"accounts_created": 12,
                                     "accounts": ["a"] * 12}) == 0
      and b.get_user_balance(CHAT) == bal_before + 400)
o6 = balance_order("ORD-R6", status="done", paid_via_balance=True,
                   sell_each=200, qty=10, manual_total=2000)
store_o["ORD-R6"] = dict(o6)
check("C8: accounts_failed=3 -> refund 3x200 even with 7 accounts",
      b._balance_partial_refund(o6, {"accounts_created": 7,
                                     "accounts": ["a"] * 7,
                                     "accounts_failed": 3}) == 600
      and b.get_user_balance(CHAT) == bal_before + 1000,
      repr(b.get_user_balance(CHAT)))
o7 = balance_order("ORD-R7", status="done", paid_via_balance=False,
                   sell_each=200, qty=10, manual_total=2000)
store_o["ORD-R7"] = dict(o7)
check("C9: partial refund never touches QRIS orders",
      b._balance_partial_refund(o7, {"accounts_created": 8,
                                     "accounts": ["a"] * 8}) == 0
      and b.get_user_balance(CHAT) == bal_before + 1000)

# ================= D. pay with balance =================
reset_all()
b._credit_balance(CHAT, 10000, "topup")
o = balance_order("ORD-P1")
store_o["ORD-P1"] = dict(o)
check("D1: pay with balance debits + marks paid + queues fulfill",
      b.pay_with_balance(CHAT, "ORD-P1") is True
      and b.get_user_balance(CHAT) == 7995
      and store_o["ORD-P1"]["status"] == "awaiting_admin"
      and store_o["ORD-P1"].get("paid_via_balance") is True
      and store_o["ORD-P1"].get("auto_paid") is True
      and queue_calls == [("ORD-P1", "balance")],
      repr((b.get_user_balance(CHAT), store_o["ORD-P1"], queue_calls)))
check("D2: pay same order again refused, no second debit",
      b.pay_with_balance(CHAT, "ORD-P1") is False
      and b.get_user_balance(CHAT) == 7995, repr(b.get_user_balance(CHAT)))
o2 = balance_order("ORD-P2", manual_total=2005)
store_o["ORD-P2"] = dict(o2)
b._credit_balance(222, 100, "other user")
check("D3: insufficient balance refused, order untouched",
      b.pay_with_balance(222, "ORD-P2") is False
      and store_o["ORD-P2"]["status"] == "awaiting_payment_choice"
      and b.get_user_balance(222) == 100,
      repr((store_o["ORD-P2"], b.get_user_balance(222))))
check("D4: pay with balance for someone else's order refused",
      b.pay_with_balance(222, "ORD-P1") is False
      and b.get_user_balance(CHAT) == 7995)

# ================= E. top-up QRIS (no real payment) =================
reset_all()
# Karuhun key is not loaded in the test process (KARUHUN_ENABLED is
# bool(KARUHUN_API_KEY)); all Karuhun calls below are stubbed, so
# force-enable it here instead of using the real key.
b.KARUHUN_API_KEY = "test-key"
b.KARUHUN_ENABLED = True
FAKE_TX = {"ok": True, "json": {"success": True, "data": {
    "token": "TOK-TOP-1", "qris_string": "QRIS-FAKE-STRING",
    "qris_url": "https://example.invalid/qr.png",
    "payment_link": "https://example.invalid/pay",
    "amount": 10050}}}
b.karuhun_create_transaction = lambda order: FAKE_TX
b.karuhun_qr_image_local = lambda qr_str, oid: "/tmp/fake_qr.png"
b.ipaymu_download_qr = lambda url, oid: None
check("E1: create_topup 10000 generates QRIS, awaiting_karuhun",
      b.create_topup(CHAT, "tester", 10000) is True
      and len(store_t) == 1
      and list(store_t.values())[0]["status"] == "awaiting_karuhun"
      and list(store_t.values())[0]["amount"] == 10000
      and list(store_t.values())[0]["karuhun_amount"] == 10050,
      repr(list(store_t.values())))
check("E2: second topup while one pending is refused",
      b.create_topup(CHAT, "tester", 20000) is False
      and len(store_t) == 1)
check("E3: invalid amount refused",
      b.create_topup(CHAT, "tester", 15000) is False
      and len(store_t) == 1)
# Poll: paid -> credit once.
b.karuhun_check_payment = lambda token, timeout=10: {
    "ok": True, "json": {"success": True, "status": "paid",
                         "transaction": {"transactionId": "TX-TOPUP-9"}}}
b._karuhun_check_any_paid = lambda order, timeout=10: ("paid", "TX-TOPUP-9")
b.topup_poll_once()
check("E4: poll paid topup credits nominal 10000 once",
      b.get_user_balance(CHAT) == 10000
      and list(store_t.values())[0]["status"] == "done",
      repr((b.get_user_balance(CHAT), list(store_t.values()))))
b.topup_poll_once()
check("E5: poll again does not credit twice",
      b.get_user_balance(CHAT) == 10000, repr(b.get_user_balance(CHAT)))
# Poll: unpaid + expired -> expired, no credit.
reset_all()
top_e = {"topup_id": "TP-E", "buyer_chat_id": CHAT, "buyer_username": "tester",
         "amount": 20000, "status": "awaiting_karuhun",
         "karuhun_amount": 20010, "karuhun_token": "TOK-E",
         "created_at": int(time.time()) - 2000,
         "karuhun_expired_at": int(time.time()) - 2000,
         "karuhun_caption_base": "Top Up", "karuhun_countdown_min": 15,
         "qris_message_id": 99, "total_message_id": 100}
store_t["TP-E"] = dict(top_e)
b._karuhun_check_any_paid = lambda order, timeout=10: ("unpaid", None)
b.delete_message = lambda chat_id, mid: {"ok": True}
b.edit_message_caption = lambda chat_id, mid, cap, reply_markup=None, parse_mode=None: {"ok": True}
b.topup_poll_once()
check("E6: unpaid + expired topup marked expired, no credit",
      store_t["TP-E"]["status"] == "expired_karuhun"
      and b.get_user_balance(CHAT) == 0,
      repr(store_t["TP-E"]))

# ================= F. resume after restart =================
reset_all()
b._credit_balance(CHAT, 10000, "topup")
o = balance_order("ORD-F1", status="awaiting_admin", paid_via_balance=True)
store_o["ORD-F1"] = dict(o)
check("F1: paid-waiting retry picks up balance order after restart",
      b.paid_waiting_retry_once() is None
      and ("ORD-F1", "balance") in queue_calls, repr(queue_calls))
# failed_balance balance order resumes when reseller balance is enough.
reset_all()
o = balance_order("ORD-F2", status="failed_balance", paid_via_balance=True)
store_o["ORD-F2"] = dict(o)
b.load_balance_snapshot = lambda: 100000
b.mm_get_account = lambda: {"ok": True, "json": {"data": {"balance": 100000}}}
b.paid_waiting_retry_once()
check("F2: failed_balance balance order resumes with paid_source=balance",
      store_o["ORD-F2"]["status"] == "awaiting_admin"
      and store_o["ORD-F2"].get("paid_source") == "balance"
      and ("ORD-F2", "balance") in queue_calls,
      repr((store_o["ORD-F2"], queue_calls)))

# ================= G. menu / profile show balance =================
reset_all()
b._credit_balance(CHAT, 25000, "topup")
b.get_products = lambda force=False: []
b.load_users = lambda: {str(CHAT): {"first_name": "Tester", "username": "tester"}}
b.bot_stats = lambda: (0, 0, 0, 0)
b.is_paused = lambda pid: False
b.find_product = lambda products, pid: None
b.edit_nav = lambda chat_id, message, text, reply_markup=None, parse_mode=None, fallback_send=True: sent.append((chat_id, text)) or {"ok": True}
b.show_saldo(CHAT)
check("G1: saldo screen shows balance + top-up buttons",
      any("25.000" in t for _, t in sent), repr(sent))
sent.clear()
b.show_profil(CHAT, "tester")
check("G2: profile shows balance",
      any("25.000" in t for _, t in sent), repr(sent))

print()
print("PASS %s, FAIL %s" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED: %s" % FAIL)
    sys.exit(1)
