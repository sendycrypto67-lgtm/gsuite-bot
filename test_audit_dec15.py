"""Tes regresi audit mendalam 15 Des 2026: sisa 7 temuan.

Mock-only: tanpa Telegram asli, tanpa getUpdates, tanpa order
supplier, tanpa bot kedua. Semua file data yang dibaca jalur yang
dites di-pin ke /tmp.
Run: python3 test_audit_dec15.py
"""
import json
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b
import giveaway_weekly as gw

TMP = "/tmp/test_audit_dec15"
os.makedirs(TMP, exist_ok=True)
for _name in ("orders", "balances", "topups", "subscriptions",
              "broadcast_queue", "karuhun_orphans",
              "karuhun_reconcile", "users", "prefs",
              "restock_state", "votes", "morning_state",
              "giveaways", "referrals", "ceiling"):
    for _suffix in (".json", ".json.bak", ".json.bak.1", ".json.bak.2",
                    ".json.lock"):
        _p = os.path.join(TMP, _name + _suffix)
        if os.path.exists(_p):
            os.remove(_p)

b.ORDERS_FILE = os.path.join(TMP, "orders.json")
b.USER_BALANCES_FILE = os.path.join(TMP, "balances.json")
b.TOPUPS_FILE = os.path.join(TMP, "topups.json")
b.SUBSCRIPTIONS_FILE = os.path.join(TMP, "subscriptions.json")
b.BROADCAST_QUEUE_FILE = os.path.join(TMP, "broadcast_queue.json")
b.KARUHUN_ORPHANS_FILE = os.path.join(TMP, "karuhun_orphans.json")
b.KARUHUN_RECONCILE_FILE = os.path.join(TMP, "karuhun_reconcile.json")
b.USERS_FILE = os.path.join(TMP, "users.json")
b.PREFS_FILE = os.path.join(TMP, "prefs.json")
b.RESTOCK_BROADCAST_STATE_FILE = os.path.join(TMP, "restock_state.json")
b.VOTES_FILE = os.path.join(TMP, "votes.json")
b.MORNING_STATE_FILE = os.path.join(TMP, "morning_state.json")
b.REFERRALS_FILE = os.path.join(TMP, "referrals.json")
b.STOCK_CEILING_FILE = os.path.join(TMP, "ceiling.json")
gw.GIVEAWAYS_FILE = os.path.join(TMP, "giveaways.json")
b.ADMIN_CHAT_ID = 999

PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print("%s %s %s" % ("PASS" if cond else "FAIL", name,
                        "" if cond else extra))


sent = []
queue_calls = []


def _send(chat_id, text, reply_markup=None, parse_mode=None, **kw):
    sent.append((chat_id, text))
    return {"ok": True, "result": {"message_id": len(sent)}}


b.send_message = _send
b._queue_fulfill = lambda oid, src: queue_calls.append((oid, src)) or True
b.delete_message = lambda cid, mid: {"ok": True}
b.edit_message_caption = lambda *a, **k: {"ok": True}
b.fade_topup_qris = lambda topup: None

NOW = int(time.time())
BUYER = 111


def write(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)


def _drop_backups(path):
    for suffix in (".bak", ".bak.1", ".bak.2"):
        p = path + suffix
        if os.path.exists(p):
            os.remove(p)


def reset(orders=None, balances=None, topups=None):
    write(b.ORDERS_FILE, orders or [])
    write(b.USER_BALANCES_FILE, balances or
          {"users": {}, "debits": {}, "credited_txids": [], "credits": {}})
    write(b.TOPUPS_FILE, topups or [])
    # File kosong dianggap rusak oleh loader dan dipulihkan dari
    # cadangan; buang cadangan supaya reset benar-benar bersih.
    for path in (b.ORDERS_FILE, b.USER_BALANCES_FILE, b.TOPUPS_FILE,
                 b.KARUHUN_ORPHANS_FILE, b.KARUHUN_RECONCILE_FILE,
                 b.BROADCAST_QUEUE_FILE, b.SUBSCRIPTIONS_FILE):
        _drop_backups(path)
    sent.clear()
    queue_calls.clear()


def paid_order(oid, **kw):
    o = {"order_id": oid, "buyer_chat_id": BUYER,
         "buyer_username": "pembeli", "status": "failed_api",
         "product": "regular_1d", "quantity": 10,
         "manual_total": 2400, "auto_paid": True,
         "created_at": NOW - 3600}
    o.update(kw)
    return o


# ===== 1. Ledger refund atomik =====
# Intent tanpa ledger (crash sebelum kredit) diselesaikan sapuan.
reset(orders=[paid_order("O1", wallet_credit_intent={
    "amount": 2400, "reason": "gagal supplier", "at": NOW - 60})])
check("1a intent refund menggantung dikredit sapuan",
      b._reconcile_wallet_credits_once() == 1
      and b.get_user_balance(BUYER) == 2400)
check("1b sapuan kedua tidak mengkredit ulang",
      b._reconcile_wallet_credits_once() == 0
      and b.get_user_balance(BUYER) == 2400)

# Flag baru (dengan timestamp) tanpa ledger: kredit sekarang.
reset(orders=[paid_order("O2", balance_refunded=2400,
                         wallet_credited=2400,
                         balance_refund_at=NOW - 60)])
o2 = b.load_orders()[0]
check("1c flag refund baru tanpa ledger dikredit",
      b._refund_balance_order(o2, 2400, "gagal") is True
      and b.get_user_balance(BUYER) == 2400)
check("1d refund kedua ditolak ledger",
      b._refund_balance_order(b.load_orders()[0], 2400, "gagal") is False
      and b.get_user_balance(BUYER) == 2400)

# Flag lama tanpa timestamp: seed, tidak kredit ulang historis.
reset(orders=[paid_order("O3", balance_refunded=2400,
                         wallet_credited=2400)])
check("1e flag refund lama di-seed tanpa kredit ulang",
      b._refund_balance_order(b.load_orders()[0], 2400, "gagal") is False
      and b.get_user_balance(BUYER) == 0
      and b._credit_ledger_entry("refund:O3") is not None)

# Kredit masuk, flag belum (crash di antaranya): finalisasi saja.
reset(orders=[paid_order("O4")])
b._credit_balance_once("refund:O4", BUYER, 2400, "refund O4")
check("1f ledger ada flag belum: finalisasi tanpa kredit kedua",
      b._refund_balance_order(b.load_orders()[0], 2400, "gagal") is True
      and b.get_user_balance(BUYER) == 2400
      and b.load_orders()[0].get("balance_refunded") == 2400)

# ===== 2. Klaim resolver order gagal =====
reset(orders=[paid_order("O5", trx_id="TRX5")])
_settle_calls = []
_orig_settle = b._settle_mm_success
_orig_poll = b._poll_mm_order_once


def _slow_settle(order, data):
    _settle_calls.append(order["order_id"])
    time.sleep(0.4)
    return True


b._settle_mm_success = _slow_settle
b._poll_mm_order_once = lambda trx: ("done", {"accounts": ["a@x"]})
_results = []
_threads = [threading.Thread(
    target=lambda: _results.append(
        b._resolve_failed_paid_order(b.load_orders()[0])))
    for _ in range(2)]
for _t in _threads:
    _t.start()
for _t in _threads:
    _t.join()
b._settle_mm_success = _orig_settle
b._poll_mm_order_once = _orig_poll
check("2a dua resolver bersamaan: settle tepat sekali",
      _settle_calls == ["O5"] and sorted(_results) == [False, True],
      "settle=%r results=%r" % (_settle_calls, _results))

reset(orders=[paid_order("O6", trx_id="TRX6"),
              paid_order("O7")])
check("2b adopsi trx yang sudah diklaim order lain ditolak",
      b._adopt_mm_trx(b.load_orders()[1], "TRX6") is False)

# ===== 3. Antrean broadcast persisten =====
write(b.USERS_FILE, {"111": {}, "222": {}, "333": {}})
write(b.PREFS_FILE, {})
reset()
write(b.BROADCAST_QUEUE_FILE, [])
b.enqueue_broadcast("tes", lambda: None,
                    job=("text", {"text": "halo"}, "tes-dedupe"))
b._BROADCAST_QUEUE.join()
check("3a job broadcast persisten terkirim ke semua",
      sorted(c for c, _ in sent) == [111, 222, 333]
      and b._load_broadcast_queue() == [],
      "sent=%r queue=%r" % (sent, b._load_broadcast_queue()))
# Resume sesudah crash: penerima tercatat tidak dikirimi lagi.
sent.clear()
write(b.BROADCAST_QUEUE_FILE, [{
    "id": "BC-RESUME", "label": "tes", "kind": "text",
    "payload": {"text": "lanjut"}, "dedupe_key": None,
    "status": "sending", "created_at": NOW, "attempts": 0,
    "sent_to": ["111", "222"]}])
check("3b pemulihan antrean melanjutkan sisa penerima saja",
      b._recover_broadcast_queue() == 1)
b._BROADCAST_QUEUE.join()
check("3c resume hanya mengirim ke yang belum dapat",
      [c for c, _ in sent] == [333], "sent=%r" % (sent,))
# Dedupe job aktif.
write(b.BROADCAST_QUEUE_FILE, [{
    "id": "BC-AKTIF", "label": "restock", "kind": "restock",
    "payload": {"text": "ready"}, "dedupe_key": "restock",
    "status": "queued", "created_at": NOW, "attempts": 0,
    "sent_to": []}])
b.enqueue_broadcast("restock", lambda: None,
                    job=("restock", {"text": "ready2"}, "restock"))
check("3d dedupe tidak membuat job kedua",
      len(b._load_broadcast_queue()) == 1)
write(b.BROADCAST_QUEUE_FILE, [])
# Job restock basi dibuang, tidak menipu pembeli.
sent.clear()
write(b.BROADCAST_QUEUE_FILE, [{
    "id": "BC-BASI", "label": "restock", "kind": "restock",
    "payload": {"text": "ready basi"}, "dedupe_key": None,
    "status": "queued", "created_at": NOW - 7200, "attempts": 0,
    "sent_to": []}])
b._run_broadcast_job("BC-BASI")
check("3e job restock basi >1 jam dibuang tanpa kirim",
      sent == [] and b._load_broadcast_queue() == [])

# ===== 4. Debit saldo + langganan tahan crash =====
reset(orders=[paid_order("O8", status="awaiting_payment_choice",
                         auto_paid=False)],
      balances={"users": {str(BUYER): {"balance": 0}},
                "debits": {"O8": {"chat_id": BUYER, "amount": 2400,
                                  "at": NOW - 600}},
                "credited_txids": [], "credits": {}})
check("4a debit menggantung: order ditandai bayar + antre",
      b._reconcile_balance_debits_once(now=NOW) == 1
      and b.load_orders()[0].get("paid_via_balance") is True
      and queue_calls == [("O8", "balance")])
reset(orders=[paid_order("O9", status="cancelled", auto_paid=False)],
      balances={"users": {str(BUYER): {"balance": 0}},
                "debits": {"O9": {"chat_id": BUYER, "amount": 2400,
                                  "at": NOW - 600}},
                "credited_txids": [], "credits": {}})
check("4b debit order batal dikembalikan tepat sekali",
      b._reconcile_balance_debits_once(now=NOW) == 1
      and b.get_user_balance(BUYER) == 2400
      and b._reconcile_balance_debits_once(now=NOW) == 0
      and b.get_user_balance(BUYER) == 2400)
# Marker debit nominal beda bukan bukti lunas.
reset(balances={"users": {str(BUYER): {"balance": 5000}},
                "debits": {"O10": {"chat_id": BUYER, "amount": 1000,
                                   "at": NOW}},
                "credited_txids": [], "credits": {}})
check("4c marker debit nominal beda ditolak",
      b._debit_balance_for_order(BUYER, "O10", 2400) is False
      and b.get_user_balance(BUYER) == 5000)

# Langganan: klaim siklus dengan order sudah berbayar tidak
# menembak order/debit kedua.
reset(orders=[paid_order("O11", status="preorder_waiting",
                         paid_via_balance=True, balance_paid=2400,
                         po_regular=True)])
write(b.SUBSCRIPTIONS_FILE, {"subscriptions": [{
    "id": "SUB-1", "pemilik": BUYER, "product": "regular_1d",
    "quantity": 10, "interval_days": 1, "next_due": NOW - 60,
    "status": "aktif", "terakhir": None, "last_order_id": None,
    "firing": {"cycle_due": NOW - 60, "started_at": NOW - 30,
               "order_id": "O11", "attempts": 1}}]})
check("4d siklus langganan crash dilanjutkan tanpa order kedua",
      b.subscription_sweep_once(now=NOW) == 1
      and len(b.load_orders()) == 1)
_sub = b._load_subscriptions()["subscriptions"][0]
check("4e klaim siklus bersih + next_due maju dari klaim",
      "firing" not in _sub and _sub["next_due"] == NOW - 30 + 86400
      and _sub["last_order_id"] == "O11", "sub=%r" % (_sub,))

# ===== 5. Topup terlambat/kedua/batal =====
_topup = {"topup_id": "TP-1", "buyer_chat_id": BUYER,
          "buyer_username": "pembeli", "amount": 10000,
          "status": "expired_karuhun", "karuhun_amount": 10001,
          "created_at": NOW - 3600,
          "karuhun_expired_at": NOW - 2700}
reset(topups=[dict(_topup)])
check("5a topup kedaluwarsa terbayar terlambat dikredit",
      b._credit_topup(dict(_topup), "TX-TOPUP-1") is True
      and b.get_user_balance(BUYER) == 10000)
check("5b pembayaran kedua topup dikredit sekali per txid",
      b._credit_topup_extra(dict(_topup), "TX-TOPUP-2", 10001) is True
      and b._credit_topup_extra(dict(_topup), "TX-TOPUP-2", 10001) is False
      and b.get_user_balance(BUYER) == 20000)
# Kredit tanpa txid tidak dobel sesudah crash status.
_topup2 = dict(_topup, topup_id="TP-2", status="awaiting_karuhun")
reset(topups=[dict(_topup2)])
b._credit_topup(dict(_topup2), None)
_t = b.load_topups()[0]
_t["status"] = "awaiting_karuhun"  # simulasi crash sebelum save status
write(b.TOPUPS_FILE, [_t])
check("5c kredit topup tanpa txid tidak dobel",
      b._credit_topup(dict(_topup2), None) is False
      and b.get_user_balance(BUYER) == 10000)
# Batal topup.
_topup3 = dict(_topup, topup_id="TP-3", status="awaiting_karuhun")
reset(topups=[dict(_topup3)])
b._karuhun_check_any_paid = lambda rec: ("unpaid", None, 0)
check("5d batal topup belum bayar berhasil",
      b.cancel_pending_topup(BUYER) is True
      and b.load_topups()[0].get("status") == "cancelled")
reset(topups=[dict(_topup3)])
b._karuhun_check_any_paid = lambda rec: ("unknown", None, 0)
check("5e batal topup tidak bisa dicek ditolak fail-closed",
      b.cancel_pending_topup(BUYER) is True
      and b.load_topups()[0].get("status") == "awaiting_karuhun")

# ===== 6. Lock giveaway =====
write(gw.GIVEAWAYS_FILE, {"draws": []})
_lock_held = threading.Event()
_lock_release = threading.Event()


def _hold_lock():
    with gw._GiveawayLock() as lk:
        if lk.acquired:
            _lock_held.set()
            _lock_release.wait(5)


_holder = threading.Thread(target=_hold_lock)
_holder.start()
_lock_held.wait(5)
check("6a undian kedua saat lock dipegang dilewati",
      gw.run_giveaway(now=NOW).get("status") == "locked")
check("6b retry saat lock dipegang dilewati",
      gw.retry_pending(now=NOW) == [{"status": "locked"}])
_lock_release.set()
_holder.join()
# delivered_unannounced: retry hanya mengumumkan, tidak kirim DM lagi.
write(gw.GIVEAWAYS_FILE, {"draws": [{
    "draw_id": "GW-TEST", "date": "2026-12-15 20:00 WIB",
    "participants": 3, "winner_chat_id": BUYER, "trx_id": "TRX-GW",
    "status": "delivered_unannounced",
    "accounts": ["a@x:pw"], "delivered_at": NOW - 60}]})
_announced = []
gw._deliver_and_announce = lambda rec: _announced.append(rec["draw_id"]) or (5, 0)
_dm = []
gw.deliver_prize = lambda *a: _dm.append(a) or True
_res = gw.retry_pending(now=NOW)
check("6c retry delivered_unannounced hanya mengumumkan",
      _announced == ["GW-TEST"] and _dm == []
      and _res[0].get("status") == "done")

# ===== 7. Rekonsiliasi Karuhun =====
b.KARUHUN_ENABLED = True


def _tx(tid, amt, ts):
    return {"transactionId": tid, "amount": amt, "timestamp": ts,
            "status": "success", "issuer": "ShopeePay"}


def _reconcile_with(txs):
    b.karuhun_request = lambda method, path, **kw: {
        "ok": True, "json": {"data": {"transactions": txs}}}
    b.karuhun_reconcile_once()


# Yatim tanpa kandidat: ledger persisten + alert sekali.
reset()
write(b.KARUHUN_ORPHANS_FILE, {}); _drop_backups(b.KARUHUN_ORPHANS_FILE)
write(b.KARUHUN_RECONCILE_FILE, {"version": 1, "txids": []})
_reconcile_with([_tx("TX-YATIM", 25000, NOW - 600)])
_orphans = json.load(open(b.KARUHUN_ORPHANS_FILE))
_alerts1 = len([1 for c, _ in sent if c == 999])
_reconcile_with([_tx("TX-YATIM", 25000, NOW - 600)])
_alerts2 = len([1 for c, _ in sent if c == 999])
check("7a yatim tercatat persisten + alert tepat sekali",
      "TX-YATIM" in _orphans and _alerts1 == 1 and _alerts2 == 1,
      "orphans=%r alerts=%s/%s" % (_orphans, _alerts1, _alerts2))

# Kandidat ambigu order+topup tidak diserap salah satu; sesudah
# kandidat topup hilang, yatim yang sama dipulihkan ke order.
_order = paid_order("O12", status="expired_karuhun", auto_paid=False,
                    karuhun_amount=10001, created_at=NOW - 3600,
                    karuhun_expired_at=NOW - 2700)
_topup4 = dict(_topup, topup_id="TP-4", status="expired_karuhun")
reset(orders=[dict(_order)], topups=[dict(_topup4)])
write(b.KARUHUN_ORPHANS_FILE, {}); _drop_backups(b.KARUHUN_ORPHANS_FILE)
write(b.KARUHUN_RECONCILE_FILE, {"version": 1, "txids": []})
_reconcile_with([_tx("TX-AMBIGU", 10001, NOW - 600)])
check("7b kandidat ambigu order+topup tidak dipulihkan otomatis",
      b.load_orders()[0].get("status") == "expired_karuhun"
      and b.get_user_balance(BUYER) == 0
      and "TX-AMBIGU" in json.load(open(b.KARUHUN_ORPHANS_FILE)))
write(b.TOPUPS_FILE, []); _drop_backups(b.TOPUPS_FILE)
_reconcile_with([_tx("TX-AMBIGU", 10001, NOW - 600)])
_o12 = b.load_orders()[0]
check("7c yatim ambigu dipulihkan sesudah kandidat mengerucut",
      _o12.get("status") == "awaiting_admin"
      and _o12.get("karuhun_paid_amount") == 10001
      and queue_calls == [("O12", "karuhun")],
      "order=%r queue=%r" % (_o12, queue_calls))

# Pembayaran kedua order done dikredit ke dompet sekali.
_order2 = paid_order("O13", status="done", karuhun_amount=2401,
                     karuhun_transaction_id="TX-ASLI",
                     created_at=NOW - 3600,
                     karuhun_expired_at=NOW - 2700)
reset(orders=[dict(_order2)])
write(b.KARUHUN_ORPHANS_FILE, {}); _drop_backups(b.KARUHUN_ORPHANS_FILE)
write(b.KARUHUN_RECONCILE_FILE, {"version": 1, "txids": []})
_reconcile_with([_tx("TX-KEDUA", 2401, NOW - 600)])
_reconcile_with([_tx("TX-KEDUA", 2401, NOW - 600)])
check("7d pembayaran kedua order done dikredit tepat sekali",
      b.get_user_balance(BUYER) == 2401,
      "saldo=%s" % b.get_user_balance(BUYER))

print("---")
print("PASS %d FAIL %d" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
