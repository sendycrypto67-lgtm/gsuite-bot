"""Tests for the /products circuit breaker (9 Des 2026).

Latar: supplier MM down (522 lalu timeout). Tiap get_products(force=True)
di handler memanggil _urlopen_with_retry 3x @ timeout 30 detik, jadi satu
pesan bisa menggantung ~93 detik. Handler Telegram single-thread, jadi
semua balasan bot ikut macet (pending menumpuk, Sendy tidak dapat balasan
/start) padahal service + heartbeat + polling tetap jalan.

Perilaku yang dites (mock-based, tanpa jaringan, tanpa Telegram):
- Setelah fetch gagal, get_products langsung kembalikan cache basi TANPA
  coba jaringan lagi selama jendela _PRODUCTS_FAIL_WINDOW (120 detik),
  baik force=True maupun force=False.
- Setelah jendela habis, panggilan berikut boleh coba jaringan lagi.
- Fetch sukses memperbarui cache dan mereset breaker ke 0.
- Tanpa cache sama sekali + supplier down: kembalikan None langsung,
  panggilan berikut juga tidak bakar waktu di jaringan.

Run: python3 test_products_circuit_breaker.py
"""
import copy
import json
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


_SEED = [{"id": "prod_x", "stock": 7, "price_per_account": 100,
          "modal_price": 50}]
_FRESH = [{"id": "prod_y", "stock": 5, "price_per_account": 100}]


def _seed_cache():
    b._products_cache["data"] = copy.deepcopy(_SEED)
    b._products_cache["at"] = time.time()
    b._products_cache["fail_until"] = 0


class _Net(object):
    """Mock _urlopen_with_retry: hitung panggilan, jawab gagal/sukses."""

    def __init__(self):
        self.calls = 0
        self.mode = "down"

    def __call__(self, req, timeout, attempts=3):
        self.calls += 1
        if self.mode == "down":
            return None, Exception("supplier timeout (mock)")
        payload = json.dumps({"data": {"products": _FRESH}}).encode()
        return payload, None


_net = _Net()
_orig_urlopen_retry = b._urlopen_with_retry
b._urlopen_with_retry = _net
_orig_balance = b.load_balance_snapshot
_orig_po_modal = b.po_committed_modal
b.load_balance_snapshot = lambda: None
b.po_committed_modal = lambda: 0

try:
    # 1. Supplier down, cache ada: panggilan pertama coba jaringan 1x,
    #    gagal, kembalikan cache basi, breaker disetel.
    _seed_cache()
    _net.calls = 0
    _net.mode = "down"
    out = b.get_products(force=True)
    check("down: force=True kembalikan cache basi",
          out is not None and out[0]["id"] == "prod_x", repr(out))
    check("down: jaringan dicoba tepat 1x", _net.calls == 1, repr(_net.calls))
    check("down: breaker disetel ke masa depan",
          b._products_cache["fail_until"] > time.time())

    # 2. Panggilan kedua selagi breaker aktif: TANPA jaringan lagi.
    out2 = b.get_products(force=True)
    check("down: panggilan ke-2 tetap kembalikan cache",
          out2 is not None and out2[0]["id"] == "prod_x", repr(out2))
    check("down: panggilan ke-2 tidak coba jaringan",
          _net.calls == 1, repr(_net.calls))

    # 3. force=False dengan cache sudah tua (>60 detik) juga tidak boleh
    #    coba jaringan selagi breaker aktif.
    b._products_cache["at"] = time.time() - 120
    out3 = b.get_products(force=False)
    check("down: force=False + cache tua tetap pakai cache",
          out3 is not None and out3[0]["id"] == "prod_x", repr(out3))
    check("down: force=False tidak coba jaringan",
          _net.calls == 1, repr(_net.calls))

    # 4. Setelah jendela habis, panggilan berikut boleh coba jaringan lagi.
    b._products_cache["fail_until"] = time.time() - 1
    out4 = b.get_products(force=True)
    check("jendela habis: coba jaringan lagi",
          _net.calls == 2, repr(_net.calls))
    check("jendela habis: gagal lagi -> tetap kembalikan cache",
          out4 is not None and out4[0]["id"] == "prod_x", repr(out4))
    check("jendela habis: breaker disetel ulang",
          b._products_cache["fail_until"] > time.time())

    # 5. Supplier pulih: fetch sukses -> cache baru + breaker direset 0.
    b._products_cache["fail_until"] = time.time() - 1
    _net.mode = "up"
    out5 = b.get_products(force=True)
    check("pulih: kembalikan produk baru",
          out5 is not None and out5[0]["id"] == "prod_y", repr(out5))
    check("pulih: breaker direset ke 0",
          b._products_cache.get("fail_until", -1) == 0,
          repr(b._products_cache.get("fail_until")))
    check("pulih: cache diperbarui",
          b._products_cache["data"][0]["id"] == "prod_y")

    # 6. Tanpa cache + supplier down: None langsung, panggilan berikut
    #    juga tidak bakar waktu di jaringan.
    b._products_cache["data"] = None
    b._products_cache["at"] = 0
    b._products_cache["fail_until"] = 0
    _net.mode = "down"
    _net.calls = 0
    out6 = b.get_products(force=True)
    check("tanpa cache + down: kembalikan None", out6 is None, repr(out6))
    check("tanpa cache + down: jaringan dicoba 1x",
          _net.calls == 1, repr(_net.calls))
    out7 = b.get_products(force=True)
    check("tanpa cache + down: panggilan ke-2 tetap None",
          out7 is None, repr(out7))
    check("tanpa cache + down: panggilan ke-2 tanpa jaringan",
          _net.calls == 1, repr(_net.calls))
finally:
    b._urlopen_with_retry = _orig_urlopen_retry
    b.load_balance_snapshot = _orig_balance
    b.po_committed_modal = _orig_po_modal

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
