"""Tes regresi perawatan tengah malam 22 Des 2026: skenario (e)
worker fulfill paralel sudut antre/kredit/debit bersamaan, dan
(f) crash/restart sudut sapuan pemulihan. Satu entri order korup
(bukan dict / field bukan angka) tidak boleh memacetkan sapuan
paid-waiting, reaper placing_order, gerbang bukti bayar, atau
pembersihan flag fulfill_queued saat startup, karena order
berbayar valid di belakangnya ikut nyangkut selamanya.

Mock-only: tanpa Telegram asli, tanpa getUpdates, tanpa order
supplier, tanpa bot kedua. Semua file data di-pin ke /tmp.
Run: python3 test_maintenance_dec22_midnight.py
"""
import json
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

TMP = "/tmp/test_maintenance_dec22_midnight"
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
b.ADMIN_CHAT_ID = 999
NOW = int(time.time())
PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print("%s %s %s" % ("PASS" if cond else "FAIL", name,
                        "" if cond else extra))


b.send_message = lambda cid, text, **kw: {"ok": True}


def write_orders(orders):
    with open(b.ORDERS_FILE, "w") as f:
        json.dump(orders, f)
    for _suffix in (".bak", ".bak.1", ".bak.2"):
        if os.path.exists(b.ORDERS_FILE + _suffix):
            os.remove(b.ORDERS_FILE + _suffix)


def write_balances(users):
    with open(b.USER_BALANCES_FILE, "w") as f:
        json.dump({"users": users, "debits": {}, "credits": {}}, f)
    for _suffix in (".bak", ".bak.1", ".bak.2"):
        if os.path.exists(b.USER_BALANCES_FILE + _suffix):
            os.remove(b.USER_BALANCES_FILE + _suffix)


def order(oid, status="awaiting_admin", **kw):
    o = {"order_id": oid, "buyer_chat_id": 2000,
         "buyer_username": "u" + oid, "product": "hotmail",
         "product_name": "Hotmail/Outlook", "quantity": 20,
         "modal_total": 16000, "status": status,
         "created_at": NOW - 10000, "auto_paid": True,
         "paid_source": "karuhun"}
    o.update(kw)
    return o


def run_parallel(fn, n=12):
    results = []
    barrier = threading.Barrier(n)

    def _run(i):
        barrier.wait()
        results.append(fn(i))

    threads = [threading.Thread(target=_run, args=(i,))
               for i in range(n)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)
    return results


# ---- (e1) antre fulfill order sama dari banyak sumber bersamaan:
# tepat satu yang masuk antrean worker ----
write_orders([order("E1")])
while not b._FULFILL_QUEUE.empty():
    b._FULFILL_QUEUE.get_nowait()
    b._FULFILL_QUEUE.task_done()
_sources = ["karuhun", "ipaymu", "2328", "balance", "admin"]
try:
    _res = run_parallel(
        lambda i: b._queue_fulfill("E1", _sources[i % len(_sources)]))
    check("E1 antre bersamaan: tepat satu diterima",
          _res.count(True) == 1, "res=%r" % (_res,))
    check("E1 antre bersamaan: tepat satu item di antrean worker",
          b._FULFILL_QUEUE.qsize() == 1,
          "qsize=%r" % (b._FULFILL_QUEUE.qsize(),))
except Exception as e:
    check("E1 antre bersamaan tidak crash", False, repr(e))
while not b._FULFILL_QUEUE.empty():
    b._FULFILL_QUEUE.get_nowait()
    b._FULFILL_QUEUE.task_done()

# ---- (e2) kredit refund kunci sama bersamaan: tepat sekali ----
write_balances({"2000": {"balance": 1000, "updated_at": NOW}})
try:
    _res = run_parallel(
        lambda i: b._credit_balance_once("refund:E2", 2000, 2400,
                                         "tes paralel")[0])
    check("E2 kredit bersamaan: tepat satu yang mengkredit",
          _res.count(True) == 1, "res=%r" % (_res,))
    check("E2 kredit bersamaan: saldo naik tepat sekali",
          b.get_user_balance(2000) == 3400,
          "saldo=%r" % (b.get_user_balance(2000),))
except Exception as e:
    check("E2 kredit bersamaan tidak crash", False, repr(e))

# ---- (e3) debit dua order beda pembeli sama bersamaan, saldo
# hanya cukup satu: tepat satu lolos, saldo tidak minus ----
write_balances({"2000": {"balance": 2400, "updated_at": NOW}})
try:
    _res = run_parallel(
        lambda i: b._debit_balance_for_order(
            2000, "E3-%d" % (i % 2), 2400), n=12)
    check("E3 debit bersamaan: saldo akhir tepat 0",
          b.get_user_balance(2000) == 0,
          "saldo=%r res=%r" % (b.get_user_balance(2000), _res))
    _bals = json.load(open(b.USER_BALANCES_FILE))
    check("E3 debit bersamaan: tepat satu marker debit tercatat",
          len(_bals.get("debits") or {}) == 1,
          "debits=%r" % (_bals.get("debits"),))
except Exception as e:
    check("E3 debit bersamaan tidak crash", False, repr(e))

# ---- (f1) sapuan paid-waiting: entri korup di depan tidak
# memacetkan order berbayar valid di belakangnya ----
_queued = []
_real_queue = b._queue_fulfill
b._queue_fulfill = lambda oid, src: _queued.append((oid, src)) or True
try:
    write_orders(["korup-bukan-dict", 12345, None,
                  {"status": "awaiting_admin", "auto_paid": True},
                  order("F1"),
                  order("F1B", status="failed_balance")])
    b.paid_waiting_resume_once()
    check("F1 paid-waiting melewati entri korup, order valid antre",
          ("F1", "karuhun") in _queued, "queued=%r" % (_queued,))
except Exception as e:
    check("F1 paid-waiting tidak crash karena entri korup",
          False, repr(e))
finally:
    b._queue_fulfill = _real_queue

# ---- (f2) reaper placing_order: entri korup + placing_since
# bukan angka tidak memacetkan order yatim valid ----
try:
    _bad_since = order("F2BAD", status="placing_order",
                       placing_since="abc", created_at="abc")
    write_orders(["korup", None, _bad_since,
                  order("F2", status="placing_order",
                        placing_since=NOW - 7200)])
    b.placing_order_reaper_once()
    _by_id = {o.get("order_id"): o for o in b.load_orders()
              if isinstance(o, dict)}
    check("F2 reaper melewati entri korup, order yatim jadi failed_api",
          (_by_id.get("F2") or {}).get("status") == "failed_api",
          "orders=%r" % (_by_id,))
except Exception as e:
    check("F2 reaper tidak crash karena entri korup", False, repr(e))

# ---- (f3) gerbang bukti bayar: nominal korup tidak crash dan
# tidak dianggap bukti bayar; auto_paid tetap bukti ----
try:
    check("F3 balance_paid korup bukan bukti bayar",
          b._is_wallet_paid_order(
              {"balance_paid": "abc",
               "karuhun_paid_amount": "abc"}) is False)
    check("F3 auto_paid tetap bukti bayar walau nominal korup",
          b._is_wallet_paid_order(
              {"balance_paid": "abc", "auto_paid": True}) is True)
    check("F3 entri bukan dict bukan bukti bayar",
          b._is_wallet_paid_order("korup") is False)
except Exception as e:
    check("F3 gerbang bukti bayar tidak crash", False, repr(e))

# ---- (f4) startup sesudah crash: flag fulfill_queued nyangkut
# dibersihkan walau ada entri korup, supaya order bisa antre lagi ----
try:
    write_orders(["korup", None,
                  order("F4", fulfill_queued=True),
                  order("F4B", fulfill_queued=False)])
    _clear = getattr(b, "_clear_stale_fulfill_queued", None)
    check("F4 pembersih flag antre startup tersedia",
          callable(_clear))
    if callable(_clear):
        _clear()
        _by_id = {o.get("order_id"): o for o in b.load_orders()
                  if isinstance(o, dict)}
        check("F4 flag fulfill_queued nyangkut dibersihkan",
              (_by_id.get("F4") or {}).get("fulfill_queued") is False,
              "orders=%r" % (_by_id,))
except Exception as e:
    check("F4 pembersihan flag antre tidak crash", False, repr(e))

# ---- (f5) adopsi order MM sesudah crash: entri korup di daftar
# order bot / respons MM tidak memblokir adopsi kandidat tunggal,
# karena resolver kredit menunggu selamanya kalau pencarian gagal ----
try:
    _anchor = NOW - 300
    _mm_created = time.strftime("%Y-%m-%d %H:%M:%S",
                                time.gmtime(_anchor + 60))
    b.mm_request = lambda *a, **kw: {"json": {"data": {"orders": [
        "korup", None,
        {"trx_id": "TRX-LAIN", "product": "hotmail", "quantity": "abc",
         "created_at": _mm_created, "status": "success"},
        {"trx_id": "TRX-F5", "product": "hotmail", "quantity": 20,
         "created_at": _mm_created, "status": "success"},
    ]}}}
    _found = b._find_unclaimed_mm_order(
        order("F5", created_at=_anchor, mm_last_create_at="abc"),
        ["korup", None, order("F5")])
    check("F5 adopsi MM melewati entri korup, kandidat tunggal ketemu",
          (_found or {}).get("trx_id") == "TRX-F5",
          "found=%r" % (_found,))
except Exception as e:
    check("F5 adopsi MM tidak crash karena entri korup", False, repr(e))

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
