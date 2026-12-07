"""Tests for admin_log (Sendy 7 Des 2026 13:53 WIB): tombol Log Terakhir
di panel admin dulu baca bot.log (file redirect nohup lama) yang sudah
tidak ada sejak bot jalan via systemd, jadi selalu menjawab 'tidak
ditemukan'. Sekarang baca LOG_FILE (gsuite_bot.log), tempat log()
menulis.

Mock-based, no network, no Telegram, no bot live. File log dipin ke
fixture /tmp dan dipulihkan di akhir.
Run: python3 test_admin_log.py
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


ADMIN = 999001
TMP_LOG = "/tmp/test_admin_log.log"
_ORIG_LOG = b.LOG_FILE
b.LOG_FILE = TMP_LOG

_sent = []
_ORIG_SEND = b.send_message
b.send_message = lambda cid, text, **kw: _sent.append((cid, text))

# L1: log berisi 20 baris -> terkirim 15 baris terakhir saja.
with open(TMP_LOG, "w", encoding="utf-8") as f:
    for i in range(1, 21):
        f.write("baris %02d\n" % i)
_sent.clear()
b.admin_log(ADMIN)
check("L1 log 20 baris: terkirim 15 terakhir",
      len(_sent) == 1 and "baris 06" in _sent[0][1]
      and "baris 20" in _sent[0][1]
      and "baris 05" not in _sent[0][1],
      repr(_sent[0][1][:120] if _sent else _sent))
check("L1b judul menyebut gsuite_bot.log",
      len(_sent) == 1 and "gsuite_bot.log" in _sent[0][1],
      repr(_sent[0][1][:80] if _sent else _sent))

# L2: file log tidak ada -> pesan tidak ditemukan (nama file baru).
os.remove(TMP_LOG)
_sent.clear()
b.admin_log(ADMIN)
check("L2 file tidak ada: pesan tidak ditemukan",
      len(_sent) == 1 and "tidak ditemukan" in _sent[0][1]
      and "gsuite_bot.log" in _sent[0][1],
      repr(_sent))

# L3: log kosong -> "(log kosong)".
open(TMP_LOG, "w", encoding="utf-8").close()
_sent.clear()
b.admin_log(ADMIN)
check("L3 log kosong: '(log kosong)'",
      len(_sent) == 1 and "(log kosong)" in _sent[0][1],
      repr(_sent))

b.send_message = _ORIG_SEND
b.LOG_FILE = _ORIG_LOG
if os.path.exists(TMP_LOG):
    os.remove(TMP_LOG)

print("%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
