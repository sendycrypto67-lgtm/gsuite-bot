"""Tests for temporary wallet-reserve lock (Sendy, 18 Des 2026 06:25 WIB).

Mock-only: no network, no Telegram, no second bot, no getUpdates.
Run: python3 test_wallet_reserve_lock.py

Spec: supplier top-up closed temporarily. While flag file
wallet_reserve_lock.flag exists, new QRIS payments (PO and non-PO)
may only use supplier balance above wallet reserve (worst-case modal
equivalent of all positive wallet balances) + Rp1.500 giveaway buffer
+ PO committed modal. Wallet payment, PO sweep, giveaway and
subscriptions are unchanged (wallet buyers may use the reserve).
Deleting the flag releases the lock without restart.
"""
import copy
import inspect
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

# Pin ALL data files the code may read/write to /tmp fixtures
# (lesson 6 Dec 2026: unpinned data files leak real state into tests).
for _name in list(vars(b)):
    if _name.endswith("_FILE") and isinstance(getattr(b, _name), str):
        setattr(b, _name, "/tmp/test_wrl_" + _name.lower() + ".json")
        if os.path.exists(getattr(b, _name)):
            os.remove(getattr(b, _name))
b.WALLET_RESERVE_LOCK_FLAG = "/tmp/test_wrl_wallet_reserve_lock.flag"
if os.path.exists(b.WALLET_RESERVE_LOCK_FLAG):
    os.remove(b.WALLET_RESERVE_LOCK_FLAG)

PASS = []
FAIL = []


def check(name, cond, extra=""):
    if cond:
        PASS.append(name)
        print("PASS %s" % name)
    else:
        FAIL.append(name)
        print("FAIL %s %s" % (name, extra))


_ORIG_GET_PRODUCTS = b.get_products
sent = []
saved_copies = []
queue_calls = []


def _send(chat_id, text, reply_markup=None, parse_mode=None):
    sent.append((chat_id, text))
    return {"ok": True, "result": {"message_id": len(sent)}}


b.send_message = _send
b.save_orders = lambda orders: saved_copies.append(copy.deepcopy(orders))
b._queue_fulfill = lambda oid, src: queue_calls.append((oid, src)) or True
b.po_committed_modal = lambda **kw: 1500

CHAT = 111222333
LIMIT = "kamu melebihi batas pembelian, tolong kurangi jumlah orderan, ya"


def seed_wallet(entries):
    b._save_json(b.USER_BALANCES_FILE,
                 {"users": {str(k): {"balance": v, "updated_at": 1797540000}
                            for k, v in entries.items()},
                  "debits": {}, "credited_txids": [], "credits": {}})


def set_flag(on):
    if on:
        open(b.WALLET_RESERVE_LOCK_FLAG, "w").write("lock\n")
    elif os.path.exists(b.WALLET_RESERVE_LOCK_FLAG):
        os.remove(b.WALLET_RESERVE_LOCK_FLAG)


def set_mm(balance, ok=True):
    calls = []
    def _acc():
        calls.append(1)
        return {"ok": ok, "json": {"data": {"balance": balance}}}
    b.mm_get_account = _acc
    return calls


def make_order(oid, is_po=False, modal_total=1500):
    return {"order_id": oid, "buyer_chat_id": CHAT,
            "product": "regular_1d", "product_name": "GSuite Regular 1 Hari",
            "quantity": 10, "modal_total": modal_total,
            "status": "awaiting_payment_choice", "is_po": is_po,
            "tipe": "urut", "domain": "otomatis",
            "created_at": 1797540000, "manual_total": 2400,
            "pay_total": 2400}


# Wallet: two users 1350 each -> modal equivalent 945 + 945 = 1890.
seed_wallet({CHAT: 1350, 444555666: 1350, 777888999: 0})

# A. helper: flag off = 0, flag on = entries modal + 1500 buffer.
set_flag(False)
check("A1: flag off -> lock modal 0", b._wallet_reserve_lock_modal() == 0)
set_flag(True)
check("A2: flag on -> 1890 + 1500 buffer = 3390",
      b._wallet_reserve_lock_modal() == 3390,
      repr(b._wallet_reserve_lock_modal()))

# B. QRIS gate blocks when modal > free (live 5000 - PO 1500 - lock 3390
#    = 110 free < modal 1500), non-PO and PO alike.
for label, is_po in (("non-PO", False), ("PO", True)):
    sent.clear(); saved_copies.clear()
    set_mm(5000)
    b.get_products = lambda force=False: None
    order = make_order("ORD-B-" + label, is_po=is_po)
    orders = [order]
    result = b.show_dynamic_qris(CHAT, order, orders)
    check("B-%s: QRIS diblokir, pesan batas persis, status tetap pilihan bayar"
          % label,
          result is False
          and any(t == LIMIT for _, t in sent)
          and order["status"] == "awaiting_payment_choice",
          repr((result, sent, order)))
    check("B-%s: penanda memori ada, tidak ikut tersimpan" % label,
          order.get("_reserve_lock_blocked") is True
          and saved_copies
          and "_reserve_lock_blocked" not in saved_copies[-1][0],
          repr(saved_copies))

# C. QRIS gate allows when modal <= free (live 10000 - 1500 - 3390
#    = 5110 free >= 1500): passes gate, hits mocked catalog (None),
#    no limit message, no marker. PO and non-PO.
for label, is_po in (("non-PO", False), ("PO", True)):
    sent.clear(); saved_copies.clear()
    set_mm(10000)
    b.get_products = lambda force=False: None
    order = make_order("ORD-C-" + label, is_po=is_po)
    result = b.show_dynamic_qris(CHAT, order, [order])
    check("C-%s: QRIS lolos gerbang cadangan" % label,
          result is False  # catalog mock None stops later, gate passed
          and not any(t == LIMIT for _, t in sent)
          and any("Katalog" in t for _, t in sent)
          and "_reserve_lock_blocked" not in order,
          repr((result, sent, order)))

# D. Fail-closed when live balance cannot be read.
sent.clear(); saved_copies.clear()
set_mm(0, ok=False)
order = make_order("ORD-D")
result = b.show_dynamic_qris(CHAT, order, [order])
check("D1: saldo live tidak bisa dicek -> fail-closed + penanda",
      result is False
      and any("tidak bisa dicek" in t for _, t in sent)
      and order.get("_reserve_lock_blocked") is True
      and order["status"] == "awaiting_payment_choice",
      repr((result, sent, order)))

# E. Flag off: gate does not even read live balance.
set_flag(False)
sent.clear()
calls = set_mm(0)
b.get_products = lambda force=False: None
order = make_order("ORD-E")
b.show_dynamic_qris(CHAT, order, [order])
check("E1: flag off -> gerbang cadangan tidak jalan",
      calls == [] and "_reserve_lock_blocked" not in order,
      repr((calls, sent)))
set_flag(True)

# F. Display stock reduced by lock: snapshot 10000 - PO 1500 - lock 3390
#    = 5110 -> 5110//150 = 34 (flag on); 8500//150 = 56 (flag off).
b.get_products = _ORIG_GET_PRODUCTS
_payload = json.dumps({"data": {"products": [
    {"id": "regular_1d", "stock": 1000, "available": True,
     "price_per_account": 150, "name": "GSuite Regular 1 Hari",
     "pre_order": False}]}}).encode()
b._urlopen_with_retry = lambda req, timeout: (_payload, None)
b.load_balance_snapshot = lambda: 10000
b._products_cache["data"] = None
b._products_cache["at"] = 0
b._products_cache["fail_until"] = 0
set_flag(True)
_prods = b.get_products(force=True)
check("F1: stok tampil dikurangi cadangan dompet (34)",
      _prods and _prods[0]["stock"] == 34, repr(_prods))
set_flag(False)
b._products_cache["data"] = None
b._products_cache["at"] = 0
_prods = b.get_products(force=True)
check("F2: flag off stok tampil tanpa kunci (56)",
      _prods and _prods[0]["stock"] == 56, repr(_prods))
set_flag(True)

# G. Wallet payment may use the reserve: supplier balance exactly the
#    modal (1500), far below lock 3390 + PO 1500, QRIS would block,
#    but pay_with_balance still succeeds.
seed_wallet({CHAT: 10000, 444555666: 1350})
# Recompute lock with new wallet: 10000 -> ceil(10000*800/1143)=7000,
# +945 +1500 buffer = 9445. Supplier balance 1500 << lock.
check("G0: kunci aktif besar", b._wallet_reserve_lock_modal() == 9445,
      repr(b._wallet_reserve_lock_modal()))
b.po_committed_modal = lambda **kw: 0
store = {}
_wallet_order = make_order("ORD-G")
store["ORD-G"] = _wallet_order
b.load_orders = lambda: list(store.values())
b.save_one_order = lambda o: store.__setitem__(o["order_id"], o)
b.get_products = lambda force=False: [
    {"id": "regular_1d", "stock": 1000, "raw_stock": 1000,
     "available": True, "price_per_account": 150,
     "name": "GSuite Regular 1 Hari", "pre_order": False}]
set_mm(1500)
sent.clear(); queue_calls.clear()
_result = b.pay_with_balance(CHAT, "ORD-G")
check("G1: bayar pakai dompet tetap jalan memakai cadangan",
      _result is True
      and store["ORD-G"]["status"] == "awaiting_admin"
      and queue_calls == [("ORD-G", "balance")]
      and b.get_user_balance(CHAT) == 10000 - 2400,
      repr((_result, store, queue_calls, sent)))
check("G2: jalur dompet tidak membaca kunci cadangan",
      "_wallet_reserve_lock_modal" not in inspect.getsource(b.pay_with_balance))

# H. Caller marker behavior: both callers pop marker and return silently
#    (source-level, handler itself needs full Telegram callback mocks).
_src = inspect.getsource(b.handle_callback) if hasattr(b, "handle_callback") else ""
check("H1: kedua pemanggil membuang penanda cadangan",
      _src.count('order.pop("_reserve_lock_blocked", None)') == 2,
      repr(_src.count("_reserve_lock_blocked")))

# I. Wallet top-up stopped while lock active (Sendy 18 Des 2026 06:27):
#    no record, no QRIS, existing message. Flag off: old behavior
#    (record created, show_topup_qris called).
_topups_store = []
b.load_topups = lambda: list(_topups_store)
b.save_topups = lambda t: _topups_store.__setitem__(slice(None), t)
_qris_calls = []
b.show_topup_qris = lambda cid, t: _qris_calls.append(t["topup_id"]) or True
set_flag(True)
sent.clear()
_result = b.create_topup(CHAT, "buyer", 10000)
check("I1: flag on top-up dompet ditolak, pesan lama, tanpa record/QRIS",
      _result is False
      and any(t == "Top up sedang tidak bisa dipakai. Coba lagi nanti."
              for _, t in sent)
      and _topups_store == [] and _qris_calls == [],
      repr((_result, sent, _topups_store, _qris_calls)))
set_flag(False)
b.KARUHUN_ENABLED = True
sent.clear()
_result = b.create_topup(CHAT, "buyer", 10000)
check("I2: flag off top-up jalan seperti biasa",
      _result is True and len(_topups_store) == 1
      and len(_qris_calls) == 1,
      repr((_result, sent, _topups_store, _qris_calls)))
set_flag(True)

# J. Pelepasan sebagian (Sendy 19 Des 2026 19:28 WIB): isi flag angka
#    mengurangi kunci, lantai buffer giveaway, isi rusak = kunci penuh.
seed_wallet({CHAT: 1350, 444555666: 1350})
open(b.WALLET_RESERVE_LOCK_FLAG, "w").write("1000\n")
check("J1: lepas 1000 -> kunci 3390-1000=2390",
      b._wallet_reserve_lock_modal() == 2390,
      repr(b._wallet_reserve_lock_modal()))
open(b.WALLET_RESERVE_LOCK_FLAG, "w").write("999999\n")
check("J2: lepas raksasa -> lantai buffer giveaway 1500",
      b._wallet_reserve_lock_modal() == 1500,
      repr(b._wallet_reserve_lock_modal()))
open(b.WALLET_RESERVE_LOCK_FLAG, "w").write("lock\n")
check("J3: isi bukan angka -> kunci penuh 3390",
      b._wallet_reserve_lock_modal() == 3390,
      repr(b._wallet_reserve_lock_modal()))
open(b.WALLET_RESERVE_LOCK_FLAG, "w").write("-500\n")
check("J4: angka negatif diabaikan -> kunci penuh 3390",
      b._wallet_reserve_lock_modal() == 3390,
      repr(b._wallet_reserve_lock_modal()))

print("test_wallet_reserve_lock: %d passed, %d failed"
      % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
