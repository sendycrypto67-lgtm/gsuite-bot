"""Tes regresi 21 Des 2026: pembayaran Karuhun kedua Rp2.402
yatim karena nominal tabrakan dengan order kemarin (kode unik
cuma 1-99, jendela kandidat 24 jam). Kandidat terdekat waktu
menang hanya kalau jelas; sama-sama dekat tetap ambigu.

Mock-only: tanpa Telegram asli, tanpa getUpdates, tanpa bot kedua.
Run: python3 test_karuhun_nearest_candidate.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print("%s %s %s" % ("PASS" if cond else "FAIL", name,
                        "" if cond else extra))


TS = 1797784520  # 21 Des 2026 01:15:20 WIB
NEW = {"order_id": "NEW", "created_at": TS - 61}
OLD = {"order_id": "OLD", "created_at": TS - 85857}

picked = b._karuhun_pick_candidate(
    [("order_second", OLD), ("order_second", NEW)], TS)
check("kasus nyata: order semenit menang atas order kemarin",
      picked == ("order_second", NEW), repr(picked))

picked = b._karuhun_pick_candidate([("order_second", OLD)], TS)
check("satu kandidat tetap langsung dipilih",
      picked == ("order_second", OLD), repr(picked))

A = {"order_id": "A", "created_at": TS - 120}
B = {"order_id": "B", "created_at": TS - 600}
check("dua kandidat sama-sama dekat tetap ambigu",
      b._karuhun_pick_candidate(
          [("order_second", A), ("order_second", B)], TS) is None)

C = {"order_id": "C", "created_at": TS - 7200}
D = {"order_id": "D", "created_at": TS - 90000}
check("terdekat pun sudah lewat 30 menit tetap ambigu",
      b._karuhun_pick_candidate(
          [("order_second", C), ("order_second", D)], TS) is None)

E = {"topup_id": "E", "created_at": TS - 300}
check("topup terdekat jelas menang atas order kemarin",
      b._karuhun_pick_candidate(
          [("order_second", OLD), ("topup_second", E)], TS)
      == ("topup_second", E))

check("tanpa kandidat tidak memilih apa pun",
      b._karuhun_pick_candidate([], TS) is None)
check("tanpa timestamp tidak memilih dari banyak kandidat",
      b._karuhun_pick_candidate(
          [("order_second", NEW), ("order_second", OLD)], 0) is None)

# Kandidat dari jalur nyata _karuhun_tx_candidates, nominal sama.
orders = [
    {"order_id": "OLD", "status": "done", "karuhun_amount": 2402,
     "karuhun_transaction_id": "tx-old", "created_at": TS - 85857,
     "karuhun_expired_at": TS - 85857 + 900},
    {"order_id": "NEW", "status": "done", "karuhun_amount": 2402,
     "karuhun_transaction_id": "tx-new", "created_at": TS - 61,
     "karuhun_expired_at": TS - 61 + 900},
]
cands = b._karuhun_tx_candidates(2402, TS, "tx-orphan",
                                 orders=orders, topups=[])
check("dua kandidat order_second dari nominal tabrakan",
      len(cands) == 2, repr(cands))
picked = b._karuhun_pick_candidate(cands, TS)
check("jalur nyata memilih order baru",
      picked and picked[1]["order_id"] == "NEW", repr(picked))

print("\nPASS %d FAIL %d" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
