"""Tests for getUpdates alert threshold (Sendy 7 Des 2026 13:48 WIB):
peringatan ke admin baru bunyi kalau getUpdates gagal 3x berurutan.
Sebelumnya 409 langsung bunyi di gagal ke-1 dan error lain di ke-6,
jadi bentrok sesaat (mis. cek getUpdates dari luar) memunculkan pesan
seram padahal bot pulih sendiri dalam hitungan detik.

Mock-based, no network, no Telegram, no bot live. Hanya fungsi
keputusan murni yang diuji (loop utama tidak dijalankan).
Run: python3 test_getupdates_alert.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

PASS = []
FAIL = []


def check(name, ok, extra=""):
    if ok:
        PASS.append(name)
        print("PASS %s" % name)
    else:
        FAIL.append(name)
        print("FAIL %s %s" % (name, extra))


# A1: 409 gagal ke-1 -> diam (ini yang memunculkan pesan 13:45).
check("A1 409 gagal ke-1: tidak alert",
      b._getupdates_should_alert(1) is False)
# A2: 409 gagal ke-2 -> masih diam.
check("A2 409 gagal ke-2: tidak alert",
      b._getupdates_should_alert(2) is False)
# A3: 409 gagal ke-3 -> alert (di loop nyata, 409 ke-3 ditangani
# blok K-C dulu: jeda polling + pesan JEDA, jadi tidak dobel).
check("A3 409 gagal ke-3: alert",
      b._getupdates_should_alert(3) is True)
# A4: error lain gagal ke-2 -> diam.
check("A4 error lain gagal ke-2: tidak alert",
      b._getupdates_should_alert(2) is False)
# A5: error lain gagal ke-3 -> alert (dulu baru bunyi di ke-6).
check("A5 error lain gagal ke-3: alert",
      b._getupdates_should_alert(3) is True)
# A6: gagal ke-6 dan seterusnya -> tetap alert.
check("A6 gagal ke-6: alert",
      b._getupdates_should_alert(6) is True)
check("A7 gagal ke-12: alert",
      b._getupdates_should_alert(12) is True)
# A8: batasnya memang 3 (konstanta yang dipakai loop utama).
check("A8 konstanta batas alert = 3",
      b._GETUPDATES_ALERT_MIN_STREAK == 3,
      repr(b._GETUPDATES_ALERT_MIN_STREAK))

print("%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
