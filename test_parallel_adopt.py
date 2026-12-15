"""Tes regresi perawatan 16 Des 2026: skenario (e) worker fulfill
paralel produk+jumlah sama dan (f) crash/restart di tengah proses.

Mock-only: tanpa Telegram asli, tanpa getUpdates, tanpa order
supplier, tanpa bot kedua. File data di-pin ke /tmp.
Run: python3 test_parallel_adopt.py
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

TMP = "/tmp/test_parallel_adopt"
os.makedirs(TMP, exist_ok=True)
b.ORDERS_FILE = os.path.join(TMP, "orders.json")
b.BROADCAST_QUEUE_FILE = os.path.join(TMP, "broadcast_queue.json")
b.ADMIN_CHAT_ID = 999

PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print("%s %s %s" % ("PASS" if cond else "FAIL", name,
                        "" if cond else extra))


def write_orders(orders):
    with open(b.ORDERS_FILE, "w") as f:
        json.dump(orders, f)


NOW = int(time.time())
MC = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(NOW - 30))


def mm_order(trx, product="regular_1d", qty=10):
    return {"trx_id": trx, "product": product, "quantity": qty,
            "status": "success", "created_at": MC}


MM_LIST = []
b.mm_request = lambda *a, **k: {
    "ok": True, "json": {"data": {"orders": list(MM_LIST)}}}

# E1: dua kandidat belum diklaim, produk+jumlah sama (worker paralel)
# -> ambigu, jangan adopsi salah satu (akun pembeli lain).
write_orders([{"order_id": "A", "status": "placing_order"}])
MM_LIST[:] = [mm_order("TRX-A"), mm_order("TRX-B")]
check("E1 ambigu dua kandidat tidak diadopsi",
      b._mm_recent_order("regular_1d", 10, NOW - 120) is None)

# E2: satu-satunya kandidat sudah diklaim order lain -> jangan ambil.
write_orders([{"order_id": "A", "status": "placing_order"},
              {"order_id": "B", "status": "done", "trx_id": "TRX-B"}])
MM_LIST[:] = [mm_order("TRX-B")]
check("E2 kandidat sudah diklaim tidak diadopsi",
      b._mm_recent_order("regular_1d", 10, NOW - 120) is None)

# E3: tepat satu kandidat belum diklaim -> adopsi itu.
MM_LIST[:] = [mm_order("TRX-B"), mm_order("TRX-A")]
got = b._mm_recent_order("regular_1d", 10, NOW - 120)
check("E3 satu kandidat bebas diadopsi",
      bool(got) and got.get("trx_id") == "TRX-A", repr(got))

# E4: cek ulang adopsi di bawah lock menolak trx milik order lain.
check("E4 _adopt_mm_trx menolak trx order lain",
      b._adopt_mm_trx({"order_id": "A"}, "TRX-B") is False)

# F1: crash di tengah fulfill, placing_order yatim tanpa trx dan
# thread tidak jalan -> reaper jadikan failed_api (sapuan kredit).
write_orders([{"order_id": "C", "status": "placing_order",
               "placing_since": NOW - 7200, "created_at": NOW - 7200}])
b.FULFILL_IN_PROGRESS.clear()
check("F1 reaper sentuh placing yatim",
      b.placing_order_reaper_once() == 1)
check("F1 placing yatim jadi failed_api",
      b.load_orders()[0].get("status") == "failed_api")

# F2: placing_order dengan trx masih processing di supplier ->
# tetap placing_order, waktu disegarkan, tidak dikredit.
write_orders([{"order_id": "D", "status": "placing_order",
               "trx_id": "TRX-D", "placing_since": NOW - 7200,
               "created_at": NOW - 7200}])
b._poll_mm_order_once = lambda trx: ("processing", {})
b.placing_order_reaper_once()
_o = b.load_orders()[0]
check("F2 trx processing tetap placing_order",
      _o.get("status") == "placing_order"
      and _o.get("placing_since", 0) > NOW - 60, repr(_o))

# F3: progres broadcast persisten per penerima, crash tidak
# mengirimi penerima yang sama dua kali (mark idempoten).
with open(b.BROADCAST_QUEUE_FILE, "w") as f:
    json.dump([{"id": "job1", "kind": "promo", "sent_to": []}], f)
b._broadcast_job_mark_sent("job1", 111)
b._broadcast_job_mark_sent("job1", 111)
_jobs = b._load_broadcast_queue()
check("F3 mark_sent persisten dan idempoten",
      _jobs[0].get("sent_to") == ["111"], repr(_jobs))

print("%d passed, %d failed" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
