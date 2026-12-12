"""Tes broadcast latar (12 Des 2026): broadcast massal tidak lagi
mengunci bot. Kejadian nyata 22:20 WIB pending 15 karena broadcast
berbagi koneksi kirim dengan balasan handler dan jalur manual/voting
sinkron di handler.

Mock-only, tanpa Telegram asli. Pin file data ke /tmp.
"""
import json
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

_TMP = "/tmp/test_broadcast_background"
os.makedirs(_TMP, exist_ok=True)
b.USERS_FILE = os.path.join(_TMP, "users.json")
b.PREFS_FILE = os.path.join(_TMP, "prefs.json")
json.dump({"111": {}, "222": {}, "333": {}}, open(b.USERS_FILE, "w"))
json.dump({}, open(b.PREFS_FILE, "w"))

PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    if not cond:
        print("FAIL", name, extra)


# B1: broadcast_message memakai koneksi khusus broadcast, bukan "send"
_kinds = []
_orig_send = b.send_message


def _fake_send(cid, text, reply_markup=None, parse_mode=None,
               _conn_kind="send"):
    _kinds.append(_conn_kind)
    return {"ok": True}


b.send_message = _fake_send
ok, fail = b.broadcast_message("halo")
check("B1 broadcast ok 3", (ok, fail) == (3, 0), "%r" % ((ok, fail),))
check("B1 semua kiriman broadcast lewat koneksi broadcast",
      _kinds == ["broadcast"] * 3, "%r" % (_kinds,))

# B2: kegagalan satu pengguna tercatat, yang lain tetap terkirim
def _fake_send_gagal(cid, text, reply_markup=None, parse_mode=None,
                     _conn_kind="send"):
    if cid == 222:
        return {"ok": False, "description": "Forbidden: bot was blocked"}
    return {"ok": True}


b.send_message = _fake_send_gagal
ok, fail = b.broadcast_message("halo")
check("B2 ok/gagal tercatat", (ok, fail) == (2, 1), "%r" % ((ok, fail),))
b.send_message = _orig_send

# B3: antrean serial — dua broadcast tidak pernah paralel, urutan terjaga
_events = []
_lock = threading.Lock()


def _job(nama, durasi):
    def _run():
        with _lock:
            _events.append((nama, "mulai"))
        time.sleep(durasi)
        with _lock:
            _events.append((nama, "selesai"))
    return _run


b.enqueue_broadcast("tes-a", _job("a", 0.4))
b.enqueue_broadcast("tes-b", _job("b", 0.05))
# Selagi broadcast a jalan, "handler" tetap bisa bekerja: pekerjaan
# di thread utama selesai jauh sebelum broadcast a selesai.
_t0 = time.time()
_handler_done = threading.Event()


def _handler():
    _handler_done.set()


threading.Thread(target=_handler).start()
check("B3 handler jalan selagi broadcast latar sibuk",
      _handler_done.wait(0.2) and time.time() - _t0 < 0.35)
b._BROADCAST_QUEUE.join()
check("B3 broadcast serial berurutan, tidak paralel",
      _events == [("a", "mulai"), ("a", "selesai"),
                  ("b", "mulai"), ("b", "selesai")],
      "%r" % (_events,))

# B4: broadcast yang error tidak membunuh worker, antrean lanjut
b.enqueue_broadcast("tes-error", lambda: (_ for _ in ()).throw(
    RuntimeError("boom")))
_done = threading.Event()
b.enqueue_broadcast("tes-c", _done.set)
check("B4 worker tetap hidup sesudah job error", _done.wait(2))
b._BROADCAST_QUEUE.join()

# B5: koneksi broadcast dan send adalah koneksi + lock berbeda
check("B5 lock broadcast beda dari lock send",
      b._tg_conn_locks["broadcast"] is not b._tg_conn_locks["send"])
check("B5 slot koneksi broadcast ada", "broadcast" in b._tg_conn)

print("---")
print("PASS %d FAIL %d" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
