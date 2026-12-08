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
  fulfill through the existing machinery (atomic claim, idempotency).
  QRIS-per-order flow is unchanged (QRIS money is credited to the
  wallet as store credit if the order fails, not refunded in cash).
- Auto credit to wallet (ALL paid orders, Sendy 2 Des 2026 23:09 WIB:
  "tidak ada retry lagi"): full credit on terminal failure (balance
  orders: amount debited; QRIS orders: karuhun_amount as store
  credit), partial credit for failed accounts only (failed x sell
  price), delivered accounts still sent. Credit exactly once.
- Kalau status order belum jelas (502/timeout): poll dulu sampai
  status terminal, JANGAN kredit sebelum itu. Kalau akhirnya
  failed/partial, kredit langsung. Kalau success, kirim akun.
- Pending paid orders resume after restart via paid-waiting (60s)
  / sapuan order gagal (dulu auto-retry 15 menit, kini kredit dompet)
  / sapuan-saat-restock. Tidak ada lagi order MM baru untuk order
  yang sudah gagal.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b
# Audit mendalam 7 Des 2026, area 5: pin file data ke /tmp supaya
# tes tidak pernah menyentuh file data asli di folder repo.
b.PRICE_TIER_FILE = "/tmp/test_balance_tier.json"
b.REFERRALS_FILE = "/tmp/test_balance_referrals.json"

# Simpan fungsi asli bot: file ini men-stub banyak fungsi; tanpa
# dipulihkan, file tes yang diimpor sesudahnya kena stub ini.
_ORIGINALS = {n: getattr(b, n) for n in ['send_message', 'send_photo', '_queue_fulfill', 'USER_BALANCES_FILE', 'load_orders', 'save_one_order', 'load_topups', 'save_one_topup', 'save_topups', 'KARUHUN_API_KEY', 'KARUHUN_ENABLED', 'karuhun_create_transaction', 'karuhun_qr_image_local', 'ipaymu_download_qr', 'karuhun_check_payment', '_karuhun_check_any_paid', 'delete_message', 'edit_message_caption', '_find_unclaimed_mm_order', 'load_balance_snapshot', 'mm_get_account', 'get_products', 'load_users', 'bot_stats', 'is_paused', 'find_product', 'edit_nav', 'fade_order_admin_msgs', 'fade_qris', 'deliver_accounts', 'mm_create_order', '_poll_mm_order_once', 'ORDERS_FILE'] if hasattr(b, n)}

# Batas stok belajar: pakai file /tmp sejak awal. Audit mendalam
# 7 Des 2026: pin yang tadinya di tengah file (seksi J) membuat
# tes H1-H9 menulis ke stock_ceiling.json ASLI di folder repo —
# H9 mencatat ceiling 0 (perbaikan #8) lalu H10 membacanya dan
# salah mengubah order jadi PO.
TMP_CEIL = "/tmp/test_balance_ceiling.json"
_ORIG_CEIL_FILE = b.STOCK_CEILING_FILE
if os.path.exists(TMP_CEIL):
    os.remove(TMP_CEIL)
b.STOCK_CEILING_FILE = TMP_CEIL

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
    # Batas stok belajar ikut direset: H9 mencatat ceiling 0 (audit
    # mendalam 7 Des 2026, #8) yang kalau bocor ke tes berikut
    # membuat fulfill mengira stok habis dan mengubah order jadi PO.
    try:
        b._save_stock_ceiling({})
    except Exception:
        pass


def balance_order(oid, status="awaiting_payment_choice", paid_via_balance=False,
                  manual_total=2005, sell_each=190, qty=10, **extra):
    o = {"order_id": oid, "status": status, "product": "regular_1d",
         "product_name": "GSuite Regular 1 Hari", "quantity": qty,
         "modal_total": 1500, "sell_each": sell_each,
         "sell_total": sell_each * qty, "manual_total": manual_total,
         "pay_total": manual_total, "buyer_username": "tester",
         "buyer_chat_id": 111, "tipe": "acak", "req_password": None,
         "_v": 1}
    o.update(extra)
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
o2 = balance_order("ORD-R2", status="failed_api", paid_via_balance=False,
                   auto_paid=True)
store_o["ORD-R2"] = dict(o2)
check("C3: QRIS order also gets wallet credit (store credit, not cash)",
      b._refund_balance_order(o2, 2005, "gagal total") is True
      and b.get_user_balance(CHAT) == 9010, repr(b.get_user_balance(CHAT)))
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
                   sell_each=200, qty=10, manual_total=2000,
                   auto_paid=True)
store_o["ORD-R7"] = dict(o7)
check("C9: partial refund also credits QRIS orders (store credit)",
      b._balance_partial_refund(o7, {"accounts_created": 8,
                                     "accounts": ["a"] * 8}) == 400
      and b.get_user_balance(CHAT) == bal_before + 1400,
      repr(b.get_user_balance(CHAT)))

# ================= D. pay with balance =================
reset_all()
# Gerbang stok + modal di pay_with_balance (Sendy 4 Des 2026): produk
# + saldo supplier stub cukup, jadi gerbang lolos dan D menguji alur
# bayar-saldo seperti biasa. Gerbangnya sendiri diuji di bagian J.
b.get_products = lambda force=False: [
    {"id": "regular_1d", "stock": 100, "raw_stock": 100, "available": True,
     "price_per_account": 150, "min_quantity": 10,
     "name": "GSuite Regular 1 Hari", "pre_order": False}]
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": 100000}}}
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
b._karuhun_check_any_paid = lambda order, timeout=10: ("paid", "TX-TOPUP-9", 10000)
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
b._karuhun_check_any_paid = lambda order, timeout=10: ("unpaid", None, None)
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
      b.paid_waiting_resume_once() is None
      and ("ORD-F1", "balance") in queue_calls, repr(queue_calls))
# failed_balance balance order is credited + closed, never resumed
# (Sendy 2 Des 2026 23:09: tidak ada retry lagi).
reset_all()
o = balance_order("ORD-F2", status="failed_balance", paid_via_balance=True)
store_o["ORD-F2"] = dict(o)
b._find_unclaimed_mm_order = lambda order, orders: None
b.load_balance_snapshot = lambda: 100000
b.mm_get_account = lambda: {"ok": True, "json": {"data": {"balance": 100000}}}
b.paid_waiting_resume_once()
check("F2: failed_balance balance order credited + closed, not resumed",
      store_o["ORD-F2"]["status"] == "refunded"
      and b.get_user_balance(CHAT) == 2005
      and ("ORD-F2", "balance") not in queue_calls,
      repr((store_o["ORD-F2"], queue_calls, b.get_user_balance(CHAT))))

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

# ================= H. no-retry policy (Sendy 2 Des 2026 23:09 WIB) =====
# Gagal terminal -> kredit dompet langsung, order ditutup, TIDAK ada
# lagi order MM baru (tidak ada auto-retry 15 menit, tidak ada
# retry-saat-restock). Polling trx yang masih processing sampai
# terminal tetap jalan (itu menunggu, bukan retry).
def _h_order(oid, **kw):
    o = balance_order(oid, **kw)
    store_o[oid] = o  # same object: later field tweaks are visible
    return o


b.fade_order_admin_msgs = lambda order: None
b.fade_qris = lambda chat_id, order=None: None
b.deliver_accounts = lambda order: True
# Section G stubbed find_product to None; restore the real one so
# fulfill can see the (stubbed) catalog.
b.find_product = lambda products, pid: next(
    (p for p in (products or []) if p.get("id") == pid), None)
_orig_sleep = time.sleep

# H1: QRIS failed_api tanpa trx, tidak ada order MM nyangkut ->
# kredit karuhun_amount, status refunded, TIDAK ada mm_create.
reset_all()
mm_calls = []
b.mm_create_order = lambda *a, **k: mm_calls.append(a) or {"ok": True, "json": {}}
b._find_unclaimed_mm_order = lambda order, orders: None
_h_order("ORD-H1", status="failed_api", paid_via_balance=False,
         karuhun_amount=2010, manual_total=2005, auto_paid=True)
check("H1: QRIS failed no-trx -> wallet credited 2010, refunded, no MM create",
      b.credit_failed_order("ORD-H1") is True
      and store_o["ORD-H1"]["status"] == "refunded"
      and b.get_user_balance(CHAT) == 2010
      and mm_calls == []
      and any("masuk ke dompet kamu" in t for _, t in sent),
      repr((store_o["ORD-H1"], b.get_user_balance(CHAT), mm_calls)))
# H2: QRIS partial via _balance_partial_refund -> kredit akun gagal.
# Audit mendalam 7 Des 2026, F2: refund parsial tier lama ikut
# menutup biaya topup 7% (topup_cost 105 / qty 10 = 10 per akun),
# jadi 2 akun gagal = 2x(190+10) = 400, bukan 2x190 = 380.
reset_all()
_h_order("ORD-H2", status="done", paid_via_balance=False,
         sell_each=190, qty=10, manual_total=2005, topup_cost=105,
         auto_paid=True)
check("H2: QRIS partial 8/10 -> credit 2x(190+10) store credit",
      b._balance_partial_refund(store_o["ORD-H2"],
                                {"accounts_created": 8, "accounts": ["a"] * 8}) == 400
      and b.get_user_balance(CHAT) == 400,
      repr(b.get_user_balance(CHAT)))
# H3: trx poll "failed" -> kredit; H4: poll "done" -> kirim, tanpa
# kredit; H5: poll "processing" -> False, tanpa kredit, tetap
# failed_api (sleep di-stub supaya tes tidak menunggu 15x20 detik).
reset_all()
b._find_unclaimed_mm_order = lambda order, orders: None
b._poll_mm_order_once = lambda tid: ("failed", {
    "status": "failed", "trx_id": tid,
    "error": {"code": "provision_incomplete", "message": "0/10"}})
_h_order("ORD-H3", status="failed_api", paid_via_balance=False,
         karuhun_amount=2010, manual_total=2005, trx_id="RS-H3",
         auto_paid=True)
check("H3: QRIS failed_api trx poll failed -> credited 2010",
      b.credit_failed_order("ORD-H3") is True
      and store_o["ORD-H3"]["status"] == "refunded"
      and b.get_user_balance(CHAT) == 2010, repr(store_o["ORD-H3"]))
reset_all()
b._poll_mm_order_once = lambda tid: ("done", {
    "status": "success", "trx_id": tid,
    "accounts": ["a%d@test.com:pw" % i for i in range(10)],
    "accounts_created": 10, "bonus_accounts": 0, "password": "pw",
    "domain": "gommeil.com", "expires_at": "2026-12-03",
    "charged": 1500, "refunded": 0})
_h_order("ORD-H4", status="failed_api", paid_via_balance=False,
         karuhun_amount=2010, manual_total=2005, trx_id="RS-H4",
         auto_paid=True)
check("H4: QRIS failed_api trx poll done -> delivered, no credit",
      b.credit_failed_order("ORD-H4") is True
      and store_o["ORD-H4"]["status"] == "done"
      and b.get_user_balance(CHAT) == 0
      and any("PESANAN API BERHASIL" in t for _, t in sent),
      repr((store_o["ORD-H4"], b.get_user_balance(CHAT))))
reset_all()
time.sleep = lambda s: None
try:
    b._poll_mm_order_once = lambda tid: ("processing", {"status": "processing"})
    _h_order("ORD-H5", status="failed_api", paid_via_balance=False,
             karuhun_amount=2010, manual_total=2005, trx_id="RS-H5")
    check("H5: trx still processing -> False, no credit, stays failed_api",
          b.credit_failed_order("ORD-H5") is False
          and store_o["ORD-H5"]["status"] == "failed_api"
          and b.get_user_balance(CHAT) == 0,
          repr((store_o["ORD-H5"], b.get_user_balance(CHAT))))
finally:
    time.sleep = _orig_sleep
# H6: order MM nyangkut (502 saat create) diadopsi + dipoll, bukan
# dikredit buta.
reset_all()
b._find_unclaimed_mm_order = lambda order, orders: {
    "trx_id": "RS-ADOPT", "quantity": 10}
b._poll_mm_order_once = lambda tid: ("failed", {
    "status": "failed", "trx_id": tid,
    "error": {"code": "provision_incomplete", "message": "0/10"}})
_h_order("ORD-H6", status="failed_api", paid_via_balance=False,
         karuhun_amount=2010, manual_total=2005, auto_paid=True)
check("H6: unclaimed MM order adopted + polled failed -> credited",
      b.credit_failed_order("ORD-H6") is True
      and store_o["ORD-H6"]["status"] == "refunded"
      and b.get_user_balance(CHAT) == 2010, repr(store_o["ORD-H6"]))
# H7: restock sweep mengkredit failed_stock, bukan membuat order MM.
reset_all()
mm_calls = []
b.mm_create_order = lambda *a, **k: mm_calls.append(a) or {"ok": True, "json": {}}
b._find_unclaimed_mm_order = lambda order, orders: None
_h_order("ORD-H7", status="failed_stock", paid_via_balance=False,
         karuhun_amount=2010, manual_total=2005, auto_paid=True)
b.credit_failed_orders_on_restock(["regular_1d"])
check("H7: restock sweep credits failed_stock, no MM create",
      store_o["ORD-H7"]["status"] == "refunded"
      and b.get_user_balance(CHAT) == 2010 and mm_calls == [],
      repr((store_o["ORD-H7"], mm_calls)))
# H8: fulfill stok 0 -> kredit dompet + tutup (bukan parkir).
reset_all()
b.mm_get_account = lambda: {"ok": True, "json": {"data": {"balance": 100000}}}
b.get_products = lambda force=False: [
    {"id": "regular_1d", "stock": 0, "raw_stock": 0, "available": False,
     "price_per_account": 150, "name": "Regular 1 Hari"}]
o = _h_order("ORD-H8", status="awaiting_admin", paid_via_balance=False,
             karuhun_amount=2010, manual_total=2005, auto_paid=True)
o["new_order_notified"] = True
o["paid_source"] = "karuhun"
b._fulfill_paid_order_inner("ORD-H8", "karuhun")
check("H8: fulfill stock 0 -> refunded + wallet credited 2010",
      store_o["ORD-H8"]["status"] == "refunded"
      and b.get_user_balance(CHAT) == 2010
      and any("masuk ke dompet kamu" in t for _, t in sent),
      repr((store_o["ORD-H8"], b.get_user_balance(CHAT))))
# H9: fulfill mm_create gagal out_of_stock (Pengaman Maintenance,
# Sendy 6 Des 2026 01:57 WIB) -> JANGAN kredit. Order yang sudah
# dibayar jadi PRE-ORDER (preorder_waiting + po_regular=True), uang
# dipegang untuk antrean, pesan konversi terkirim 1x.
reset_all()
b.mm_get_account = lambda: {"ok": True, "json": {"data": {"balance": 100000}}}
b.get_products = lambda force=False: [
    {"id": "regular_1d", "stock": 100, "raw_stock": 100, "available": True,
     "price_per_account": 150, "name": "Regular 1 Hari"}]
b.mm_create_order = lambda *a, **k: {
    "ok": False, "json": {"error": {"code": "out_of_stock",
                                    "message": "stok habis"}}}
o = _h_order("ORD-H9", status="awaiting_admin", paid_via_balance=False,
             karuhun_amount=2010, manual_total=2005)
o["new_order_notified"] = True
o["paid_source"] = "karuhun"
o["processing_message_id"] = 55
b._fulfill_paid_order_inner("ORD-H9", "karuhun")
check("H9: fulfill mm_create out_of_stock -> jadi Pre-Order, TANPA kredit",
      store_o["ORD-H9"]["status"] == "preorder_waiting"
      and store_o["ORD-H9"].get("po_regular") is True
      and b.get_user_balance(CHAT) == 0
      and sum("otomatis jadi Pre-Order" in t for _, t in sent) == 1,
      repr((store_o["ORD-H9"], b.get_user_balance(CHAT), sent)))
# H10: fulfill mm_create 5xx (status belum jelas) -> JANGAN kredit,
# tetap failed_api, pembeli dikabari status dicek.
reset_all()
b.mm_get_account = lambda: {"ok": True, "json": {"data": {"balance": 100000}}}
b.mm_create_order = lambda *a, **k: {
    "ok": False, "json": {"error": {"code": "http_502", "message": ""}}}
o = _h_order("ORD-H10", status="awaiting_admin", paid_via_balance=False,
             karuhun_amount=2010, manual_total=2005)
o["new_order_notified"] = True
o["paid_source"] = "karuhun"
o["processing_message_id"] = 56
b._fulfill_paid_order_inner("ORD-H10", "karuhun")
check("H10: fulfill mm_create 5xx -> failed_api, no credit, 'dicek'",
      store_o["ORD-H10"]["status"] == "failed_api"
      and b.get_user_balance(CHAT) == 0
      and any("mengecek statusnya" in t for _, t in sent),
      repr((store_o["ORD-H10"], b.get_user_balance(CHAT), sent)))
# H11: fulfill saldo reseller kurang -> kredit dompet + tutup.
reset_all()
b.mm_get_account = lambda: {"ok": True, "json": {"data": {"balance": 100}}}
o = _h_order("ORD-H11", status="awaiting_admin", paid_via_balance=False,
             karuhun_amount=2010, manual_total=2005, auto_paid=True)
o["new_order_notified"] = True
o["paid_source"] = "karuhun"
b._fulfill_paid_order_inner("ORD-H11", "karuhun")
check("H11: fulfill reseller balance < need -> credited + refunded",
      store_o["ORD-H11"]["status"] == "refunded"
      and b.get_user_balance(CHAT) == 2010, repr(store_o["ORD-H11"]))

# I: layar QRIS Karuhun TANPA tombol Batalkan (Sendy, 3 Des 2026
# 01:23 WIB: "Hapus tombol Batalkan saja"). QRIS sudah ada countdown
# 15 menit yang otomatis membatalkan kalau tidak dibayar, dan order
# yang belum dibayar tetap bisa dibatalkan lewat /batal / menu order.
# Yang tetap ada: teks "Ketik /batal" di caption QRIS + tombol
# "Salin Nominal" + perintah /batal itu sendiri.
reset_all()
b.ORDERS_FILE = "/tmp/test_balance_orders_qris.json"
b._save_json(b.ORDERS_FILE, [])
_q_order = {"order_id": "ORD-QRIS-NOBTN", "product_name": "GSuite Regular 1 Hari",
            "quantity": 10, "status": "awaiting_payment_choice",
            "buyer_chat_id": CHAT, "buyer_username": "tester"}
_q_ok = b.show_karuhun_qris(CHAT, _q_order, [_q_order])
check("I1: QRIS Karuhun terkirim, awaiting_karuhun, tanpa pesan Batalkan",
      _q_ok is True
      and _q_order["status"] == "awaiting_karuhun"
      and _q_order.get("qris_buttons_message_id") is None
      and not any("Tekan Batalkan" in t for _, t in sent),
      repr((_q_order.get("status"), _q_order.get("qris_buttons_message_id"), sent)))
check("I2: caption QRIS tetap ada teks /batal + Total Bayar terkirim",
      any("Ketik /batal" in t for _, t in sent)
      and any("Total Bayar" in t for _, t in sent),
      repr(sent))

# ================= J. pay with balance stock gate =================
# Sendy 4 Des 2026 01:32 WIB: pembeli TIDAK BOLEH bisa bayar kalau stok
# supplier tidak cukup — berlaku juga untuk bayar pakai saldo. Dulu
# pay_with_balance memotong dulu, baru fulfill yang cek stok (order 005
# damsmarlong: saldo terpotong, gagal, lalu dikredit balik). Sekarang
# gerbang stok dicek SEBELUM potong: tidak cukup = tidak bisa bayar,
# saldo utuh, order dibatalkan.
reset_all()
b.find_product = _ORIGINALS["find_product"]
b.get_products = lambda force=False: [
    {"id": "regular_1d", "stock": 27, "raw_stock": 27, "available": True,
     "price_per_account": 150, "min_quantity": 10,
     "name": "GSuite Regular 1 Hari", "pre_order": False},
    {"id": "gxp_gpy", "stock": None, "raw_stock": 0, "available": True,
     "price_per_account": 1000, "min_quantity": 20,
     "name": "GSuite X Payment GPY", "pre_order": True}]
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": 100000}}}
b._credit_balance(CHAT, 10000, "topup")
# J1: batas acak 9 < 10 dan urut 6 < 10 (kedua tipe habis) -> ditolak,
# saldo utuh, order batal, layar order tampil lagi (dengan tombol
# Pre-Order) dan TIDAK ada pesan panjang "sedang HABIS" lagi
# (Pengaman Maintenance, Sendy 6 Des 2026 01:57 WIB).
b.record_stock_ceiling("regular_1d", 9, "acak", catalog_stock=27)
b.record_stock_ceiling("regular_1d", 6, "urut", catalog_stock=27)
o = balance_order("ORD-J1", qty=10, manual_total=2005)
store_o["ORD-J1"] = dict(o)
check("J1: bayar-saldo ditolak saat kedua tipe habis, saldo utuh, layar PO tampil",
      b.pay_with_balance(CHAT, "ORD-J1") is False
      and b.get_user_balance(CHAT) == 10000
      and store_o["ORD-J1"]["status"] == "cancelled"
      and queue_calls == []
      and any("Tekan Pre-Order" in t for _, t in sent)
      and not any("sedang HABIS" in t for _, t in sent),
      repr((b.get_user_balance(CHAT), store_o["ORD-J1"], sent, queue_calls)))
# J2: batas urut 6, order urut 20 -> ditolak juga (kedua tipe habis).
sent.clear()
o = balance_order("ORD-J2", qty=20, manual_total=4210, tipe="urut")
store_o["ORD-J2"] = dict(o)
check("J2: bayar-saldo ditolak saat batas urut 6 < 20 (kedua tipe habis)",
      b.pay_with_balance(CHAT, "ORD-J2") is False
      and b.get_user_balance(CHAT) == 10000
      and store_o["ORD-J2"]["status"] == "cancelled"
      and any("Tekan Pre-Order" in t for _, t in sent)
      and not any("sedang HABIS" in t for _, t in sent),
      repr((b.get_user_balance(CHAT), store_o["ORD-J2"], sent)))
# J3: batas acak naik ke 15 -> 10 acak boleh bayar.
sent.clear()
b.record_stock_ceiling("regular_1d", 15, "acak", catalog_stock=27)
o = balance_order("ORD-J3", qty=10, manual_total=2005)
store_o["ORD-J3"] = dict(o)
check("J3: batas acak 15 >= 10 -> bayar-saldo jalan normal",
      b.pay_with_balance(CHAT, "ORD-J3") is True
      and b.get_user_balance(CHAT) == 7995
      and store_o["ORD-J3"]["status"] == "awaiting_admin"
      and queue_calls == [("ORD-J3", "balance")],
      repr((b.get_user_balance(CHAT), store_o["ORD-J3"], queue_calls)))
# J4: pre-order (GXP) tidak kena gerbang stok.
sent.clear()
queue_calls.clear()
b._credit_balance(CHAT, 30000, "topup")  # saldo 7995 + 30000 = 37995
o = balance_order("ORD-J4", qty=20, manual_total=30500, product="gxp_gpy",
                  product_name="GSuite X Payment GPY")
store_o["ORD-J4"] = dict(o)
check("J4: GXP pre-order lolos gerbang stok",
      b.pay_with_balance(CHAT, "ORD-J4") is True
      and store_o["ORD-J4"]["status"] == "awaiting_admin",
      repr(store_o["ORD-J4"]))
# J5: saldo reseller kurang dari modal -> ditolak, saldo utuh, order
# tetap di pilihan bayar (bukan dibatalkan) supaya bisa coba lagi.
sent.clear()
queue_calls.clear()
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": 100}}}
o = balance_order("ORD-J5", qty=10, manual_total=2005)
store_o["ORD-J5"] = dict(o)
check("J5: modal reseller kurang -> bayar-saldo ditolak, order tetap",
      b.pay_with_balance(CHAT, "ORD-J5") is False
      and b.get_user_balance(CHAT) == 7495
      and store_o["ORD-J5"]["status"] == "awaiting_payment_choice"
      and queue_calls == []
      and any("melebihi batas pembelian" in t for _, t in sent),
      repr((b.get_user_balance(CHAT), store_o["ORD-J5"], sent)))
# J6: saldo reseller tidak bisa dicek -> ditolak, saldo utuh.
sent.clear()
b.mm_get_account = lambda: {"ok": False, "json": {}}
o = balance_order("ORD-J6", qty=10, manual_total=2005)
store_o["ORD-J6"] = dict(o)
check("J6: saldo supplier tidak bisa dicek -> bayar-saldo ditolak",
      b.pay_with_balance(CHAT, "ORD-J6") is False
      and b.get_user_balance(CHAT) == 7495
      and store_o["ORD-J6"]["status"] == "awaiting_payment_choice"
      and any("tidak bisa dicek" in t for _, t in sent),
      repr((b.get_user_balance(CHAT), store_o["ORD-J6"], sent)))
# J7: katalog tidak termuat -> ditolak, saldo utuh.
sent.clear()
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": 100000}}}
b.get_products = lambda force=False: []
o = balance_order("ORD-J7", qty=10, manual_total=2005)
store_o["ORD-J7"] = dict(o)
check("J7: katalog tidak termuat -> bayar-saldo ditolak",
      b.pay_with_balance(CHAT, "ORD-J7") is False
      and b.get_user_balance(CHAT) == 7495
      and store_o["ORD-J7"]["status"] == "awaiting_payment_choice"
      and any("Katalog sedang tidak bisa dimuat" in t for _, t in sent),
      repr((b.get_user_balance(CHAT), store_o["ORD-J7"], sent)))
# J8: semua gerbang lolos -> bayar jalan.
sent.clear()
queue_calls.clear()
b.get_products = lambda force=False: [
    {"id": "regular_1d", "stock": 27, "raw_stock": 27, "available": True,
     "price_per_account": 150, "min_quantity": 10,
     "name": "GSuite Regular 1 Hari", "pre_order": False},
    {"id": "gxp_gpy", "stock": None, "raw_stock": 0, "available": True,
     "price_per_account": 1000, "min_quantity": 20,
     "name": "GSuite X Payment GPY", "pre_order": True}]
o = balance_order("ORD-J8", qty=10, manual_total=2005)
store_o["ORD-J8"] = dict(o)
check("J8: semua gerbang lolos -> bayar-saldo jalan",
      b.pay_with_balance(CHAT, "ORD-J8") is True
      and b.get_user_balance(CHAT) == 5490
      and store_o["ORD-J8"]["status"] == "awaiting_admin",
      repr((b.get_user_balance(CHAT), store_o["ORD-J8"])))
# ================= K. bonus top up (Sendy, 9 Des 2026) =================
# Ambang: >=200rb +5%, >=500rb +7%, di bawah itu 0. Bonus dikredit
# atomik bersama pokok di _credit_topup, tercatat bonus_credited.
reset_all()
check("K1: bonus 0 di bawah ambang, 5% di 200rb, 7% di 500rb",
      b.topup_bonus(100000) == 0 and b.topup_bonus(199999) == 0
      and b.topup_bonus(200000) == 10000 and b.topup_bonus(500000) == 35000
      and b.topup_bonus(1000000) == 70000,
      repr([b.topup_bonus(a) for a in (100000, 199999, 200000, 500000)]))


def _topup_k(tid, amount):
    t = {"topup_id": tid, "buyer_chat_id": CHAT, "buyer_username": "tester",
         "amount": amount, "status": "awaiting_karuhun",
         "karuhun_amount": amount + 50, "karuhun_token": "TOK-" + tid,
         "created_at": int(time.time()), "karuhun_expired_at": int(time.time()) + 900}
    store_t[tid] = dict(t)
    return t


def _buyer_topup_dm():
    dms = [t for c, t in sent if c == CHAT and "Top up berhasil" in t]
    return dms[-1] if dms else ""


reset_all()
sent.clear()
check("K2: topup 200rb -> saldo 210rb, bonus_credited 10000",
      b._credit_topup(_topup_k("TP-K2", 200000), "TX-K2") is True
      and b.get_user_balance(CHAT) == 210000
      and store_t["TP-K2"].get("bonus_credited") == 10000
      and store_t["TP-K2"]["status"] == "done",
      repr((b.get_user_balance(CHAT), store_t.get("TP-K2"))))
check("K3: DM sukses sebut bonus Rp10.000",
      "bonus Rp10.000" in _buyer_topup_dm(), repr(_buyer_topup_dm()))
check("K4: txid sama lagi -> tidak kredit 2x (pokok+bonus tepat 1x)",
      b._credit_topup(store_t["TP-K2"], "TX-K2") is False
      and b.get_user_balance(CHAT) == 210000,
      repr(b.get_user_balance(CHAT)))
check("K5: topup 500rb -> +535rb, bonus 35000",
      b._credit_topup(_topup_k("TP-K5", 500000), "TX-K5") is True
      and b.get_user_balance(CHAT) == 745000
      and store_t["TP-K5"].get("bonus_credited") == 35000,
      repr(b.get_user_balance(CHAT)))
check("K6: topup 100rb di bawah ambang -> +100rb, bonus 0",
      b._credit_topup(_topup_k("TP-K6", 100000), "TX-K6") is True
      and b.get_user_balance(CHAT) == 845000
      and store_t["TP-K6"].get("bonus_credited") == 0
      and "bonus" not in _buyer_topup_dm(),
      repr((b.get_user_balance(CHAT), _buyer_topup_dm())))
check("K7: topup gagal (nominal 0) -> False, saldo tidak berubah, tanpa bonus",
      b._credit_topup(_topup_k("TP-K7", 0), "TX-K7") is False
      and b.get_user_balance(CHAT) == 845000,
      repr(b.get_user_balance(CHAT)))
check("K8: topup 200rb beda txid -> kredit lagi (+210rb)",
      b._credit_topup(_topup_k("TP-K8", 200000), "TX-K8") is True
      and b.get_user_balance(CHAT) == 1055000,
      repr(b.get_user_balance(CHAT)))

if os.path.exists(TMP_CEIL):
    os.remove(TMP_CEIL)
b.STOCK_CEILING_FILE = _ORIG_CEIL_FILE

print()
print("PASS %s, FAIL %s" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED: %s" % FAIL)
    sys.exit(1)

# Pulihkan fungsi asli bot untuk file tes berikutnya.
for _n, _v in _ORIGINALS.items():
    setattr(b, _n, _v)
