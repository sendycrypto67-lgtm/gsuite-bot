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
# Pin cache katalog di disk ke /tmp supaya tes tidak pernah
# membaca/menulis data live.
_PIN_CACHE = "/tmp/test_products_circuit_breaker_cache.json"
_orig_cache_file = b.PRODUCTS_CACHE_FILE
b.PRODUCTS_CACHE_FILE = _PIN_CACHE


def _rm_pin_cache():
    try:
        os.remove(_PIN_CACHE)
    except Exception:
        pass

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
    #    juga tidak bakar waktu di jaringan. (Hapus dulu cache disk
    #    yang ditulis tes 5, supaya jalurnya benar-benar tanpa cache.)
    _rm_pin_cache()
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

    # 7. Cache disk: memori kosong (baru restart) + supplier down ->
    #    kembalikan katalog dari disk, memori ikut terisi.
    with open(_PIN_CACHE, "w", encoding="utf-8") as f:
        json.dump(_SEED, f)
    b._products_cache["data"] = None
    b._products_cache["at"] = 0
    b._products_cache["fail_until"] = 0
    _net.mode = "down"
    _net.calls = 0
    out8 = b.get_products(force=True)
    check("cache disk: kembalikan produk dari disk",
          out8 is not None and out8[0]["id"] == "prod_x", repr(out8))
    check("cache disk: jaringan dicoba 1x",
          _net.calls == 1, repr(_net.calls))
    check("cache disk: memori ikut terisi",
          b._products_cache["data"] is not None
          and b._products_cache["data"][0]["id"] == "prod_x")

    # 8. Panggilan berikut pakai memori (tanpa jaringan lagi).
    out9 = b.get_products(force=True)
    check("cache disk: panggilan ke-2 tetap kembalikan produk",
          out9 is not None and out9[0]["id"] == "prod_x", repr(out9))
    check("cache disk: panggilan ke-2 tanpa jaringan",
          _net.calls == 1, repr(_net.calls))

    # 9. Fetch sukses menulis cache disk: hapus file, mock up, panggil,
    #    file harus berisi produk baru.
    _rm_pin_cache()
    b._products_cache["data"] = None
    b._products_cache["at"] = 0
    b._products_cache["fail_until"] = 0
    _net.mode = "up"
    out10 = b.get_products(force=True)
    check("tulis disk: fetch sukses kembalikan produk baru",
          out10 is not None and out10[0]["id"] == "prod_y", repr(out10))
    _on_disk = []
    try:
        with open(_PIN_CACHE, encoding="utf-8") as f:
            _on_disk = json.load(f)
    except Exception as e:
        _on_disk = []
    check("tulis disk: file berisi produk baru",
          isinstance(_on_disk, list) and _on_disk
          and _on_disk[0]["id"] == "prod_y", repr(_on_disk))

    # 10. File disk korup + memori kosong + supplier down: None, tidak
    #     crash, dan tidak meracuni cache.
    with open(_PIN_CACHE, "w", encoding="utf-8") as f:
        f.write("{bukan json")
    b._products_cache["data"] = None
    b._products_cache["at"] = 0
    b._products_cache["fail_until"] = 0
    _net.mode = "down"
    _net.calls = 0
    out11 = b.get_products(force=True)
    check("disk korup + down: kembalikan None", out11 is None, repr(out11))
    check("disk korup + down: memori tetap kosong",
          b._products_cache["data"] is None)
finally:
    b._urlopen_with_retry = _orig_urlopen_retry
    b.load_balance_snapshot = _orig_balance
    b.po_committed_modal = _orig_po_modal
    b.PRODUCTS_CACHE_FILE = _orig_cache_file
    _rm_pin_cache()

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
