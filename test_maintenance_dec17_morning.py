"""Tes regresi perawatan pagi 17 Des 2026: skenario (e) worker
fulfill paralel order produk+jumlah sama, dan (f) crash/restart di
tengah fulfill/pengiriman akun.

Mock-only: tanpa Telegram asli, tanpa getUpdates, tanpa order
supplier, tanpa bot kedua. File data di-pin ke /tmp.
Run: python3 test_maintenance_dec17_morning.py
"""
import json
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

TMP = "/tmp/test_maintenance_dec17_morning"
os.makedirs(TMP, exist_ok=True)
for _name, _file in (
        ("ORDERS_FILE", "orders.json"), ("USERS_FILE", "users.json"),
        ("STATES_FILE", "states.json"),
        ("USER_BALANCES_FILE", "balances.json"),
        ("PRICE_TIER_FILE", "price_tier.json")):
    setattr(b, _name, os.path.join(TMP, _file))
b.ADMIN_CHAT_ID = 999
NOW = int(time.time())
PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print("%s %s %s" % ("PASS" if cond else "FAIL", name,
                        "" if cond else extra))


def write_orders(orders):
    with open(b.ORDERS_FILE, "w") as f:
        json.dump(orders, f)


def mk_order(oid, chat, status="awaiting_karuhun"):
    return {"order_id": oid, "buyer_chat_id": chat,
            "buyer_username": "u%s" % chat, "product": "regular_1d",
            "product_name": "GSuite Regular 1 Hari", "quantity": 10,
            "status": status, "created_at": NOW, "auto_paid": True,
            "paid_source": "karuhun", "domain": "otomatis",
            "tipe": "acak", "nama": "Gsuite", "req_password": "x"}


sent = []
b.send_message = lambda cid, text, **kw: sent.append((cid, text)) or {"ok": True}

# ---- (e1) dua thread fulfill order SAMA: inner jalan sekali ----
write_orders([mk_order("E1", 111)])
calls = []
gate = threading.Event()


def slow_inner(oid, source):
    calls.append(oid)
    gate.wait(5)
    return True


b._fulfill_paid_order_inner = slow_inner
t1 = threading.Thread(target=b.fulfill_paid_order, args=("E1", "karuhun"))
t1.start()
time.sleep(0.3)
r2 = b.fulfill_paid_order("E1", "karuhun")
gate.set()
t1.join(5)
check("E1 order sama paralel: inner sekali, penantang ditolak",
      calls == ["E1"] and r2 is False, "calls=%r r2=%r" % (calls, r2))
check("E1 klaim in-progress bersih sesudah selesai",
      "E1" not in b.FULFILL_IN_PROGRESS)

# ---- (e2) dua order beda produk+jumlah sama paralel: tidak tertukar ----
write_orders([mk_order("E2A", 222), mk_order("E2B", 333)])
barrier = threading.Barrier(2)
seen = {}


def par_inner(oid, source):
    o = b.find_order(b.load_orders(), oid)
    barrier.wait(5)  # buktikan benar-benar jalan bersamaan
    seen[oid] = o["buyer_chat_id"]
    return True


b._fulfill_paid_order_inner = par_inner
ts = [threading.Thread(target=b.fulfill_paid_order, args=(oid, "karuhun"))
      for oid in ("E2A", "E2B")]
[t.start() for t in ts]
[t.join(5) for t in ts]
check("E2 order sama paralel tidak tertukar pembeli",
      seen == {"E2A": 222, "E2B": 333}, "seen=%r" % seen)

# ---- (f1) worker fulfill melempar exception: order tidak nyangkut
# placing_order sampai reaper 1 jam, langsung failed_api supaya
# sapuan kredit mengadopsi trx / mengkredit dompet ----
write_orders([mk_order("F1", 444)])


def boom_inner(oid, source):
    raise RuntimeError("crash simulasi di tengah fulfill")


b._fulfill_paid_order_inner = boom_inner
try:
    b.fulfill_paid_order("F1", "karuhun")
    raised = False
except RuntimeError:
    raised = True
o = b.find_order(b.load_orders(), "F1")
check("F1 exception worker: klaim bersih + order failed_api (bukan "
      "placing_order nyangkut 1 jam)",
      "F1" not in b.FULFILL_IN_PROGRESS
      and o.get("status") == "failed_api",
      "status=%r raised=%r" % (o.get("status"), raised))

# ---- (f2) crash sesudah file akun terkirim tapi sebelum penanda
# selesai: retry tidak mengirim file akun dobel ----
order = mk_order("F2", 555, status="done")
order.update({"accounts": ["a%d@x.com" % i for i in range(10)],
              "accounts_created": 10, "delivery_pending": True,
              "delivery_header_sent": True, "trx_id": "TRX-F2"})
write_orders([order])
docs = []
b.send_document = lambda cid, path, caption=None: docs.append(cid) or {"ok": True}
b._send_upsell_7d_after_delivery = lambda o: None
guide = {"fail": True}


def flaky_send(cid, text, **kw):
    if guide["fail"] and "Akun di atas aktif" in text:
        raise RuntimeError("crash simulasi sesudah file terkirim")
    sent.append((cid, text))
    return {"ok": True}


b.send_message = flaky_send
try:
    b.deliver_accounts(dict(order))
except RuntimeError:
    pass
guide["fail"] = False
fresh = b.find_order(b.load_orders(), "F2")
b.deliver_accounts(fresh)
check("F2 file akun tidak terkirim dobel sesudah crash+retry",
      docs == [555], "docs=%r" % docs)

# ---- (f3) reaper: placing_order yatim tua -> failed_api; segar dan
# yang sedang jalan tidak disentuh ----
old = mk_order("F3OLD", 666, status="placing_order")
old["placing_since"] = NOW - 7200
fresh_o = mk_order("F3NEW", 777, status="placing_order")
fresh_o["placing_since"] = NOW
running = mk_order("F3RUN", 888, status="placing_order")
running["placing_since"] = NOW - 7200
write_orders([old, fresh_o, running])
b.FULFILL_IN_PROGRESS.add("F3RUN")
try:
    b.placing_order_reaper_once()
finally:
    b.FULFILL_IN_PROGRESS.discard("F3RUN")
st = {o["order_id"]: o["status"] for o in b.load_orders()}
check("F3 reaper hanya memulihkan placing_order yatim tua",
      st == {"F3OLD": "failed_api", "F3NEW": "placing_order",
             "F3RUN": "placing_order"}, "st=%r" % st)

print("PASS %d, FAIL %d" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
