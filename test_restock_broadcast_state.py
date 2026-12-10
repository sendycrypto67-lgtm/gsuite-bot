"""Tests for persisting the restock-broadcast debounce timers to disk
(perawatan 10 Des 2026 00:00 WIB). Mock-based, no network, no Telegram.
Run: python3 test_restock_broadcast_state.py

Spec:
- Timer debounce broadcast restock (umum + khusus 1 Hari) sebelumnya
  hanya di memori ([0]) dan reset tiap restart bot. Buktinya 9 Des
  2026: broadcast restock terkirim 4x (00:06, 07:49, 12:41, 17:12),
  dua di antaranya berjarak < 6 jam karena restart 07:50-08:02,
  12:49-13:26, dan 15:48 mengulang timer ke 0 — melanggar aturan
  Sendy 6 Des 2026 12:15 WIB (maks 1x per 6 jam).
- _save_restock_broadcast_state() menulis {"general": ts,
  "one_day": ts} ke restock_broadcast_state.json tiap kali salah satu
  broadcast terkirim.
- _init_restock_broadcast_timers() memulihkan kedua timer dari file
  saat bot nyala (simulasi restart): timer yang baru 1 jam lalu tetap
  menahan broadcast (< 6 jam), timer yang sudah > 6 jam mengizinkan.
- File hilang/rusak/bukan dict/nilai bukan angka = belum pernah kirim
  (0), tanpa crash — perilaku lama dipertahankan.
"""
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


TMP = "/tmp/test_restock_broadcast_state.json"
if os.path.exists(TMP):
    os.remove(TMP)
b.RESTOCK_BROADCAST_STATE_FILE = TMP

# 1. File belum ada: init -> kedua timer 0.
b._LAST_RESTOCK_BROADCAST_AT[0] = 123
b._LAST_RESTOCK_1D_BROADCAST_AT[0] = 456
b._init_restock_broadcast_timers()
check("init: file hilang -> kedua timer 0",
      b._LAST_RESTOCK_BROADCAST_AT[0] == 0
      and b._LAST_RESTOCK_1D_BROADCAST_AT[0] == 0,
      repr((b._LAST_RESTOCK_BROADCAST_AT[0],
            b._LAST_RESTOCK_1D_BROADCAST_AT[0])))

# 2. Save menulis kedua timestamp + kedua flag pending ke file
# (11 Des 2026: pending_general + pending_1d ditambahkan supaya kabar
# restock yang ketahan debounce tidak hilang).
now = int(time.time())
b._LAST_RESTOCK_BROADCAST_AT[0] = now - 3600
b._LAST_RESTOCK_1D_BROADCAST_AT[0] = now - 7200
b._PENDING_RESTOCK_BROADCAST[0] = False
b._PENDING_RESTOCK_1D[0] = False
b._save_restock_broadcast_state()
with open(TMP, encoding="utf-8") as f:
    saved = json.load(f)
check("save: file berisi general + one_day + pending",
      saved == {"general": now - 3600, "one_day": now - 7200,
                "pending_general": False, "pending_1d": False},
      repr(saved))
# 2b. Flag pending True ikut tersimpan dan pulih sesudah restart.
b._PENDING_RESTOCK_BROADCAST[0] = True
b._PENDING_RESTOCK_1D[0] = True
b._save_restock_broadcast_state()
with open(TMP, encoding="utf-8") as f:
    saved = json.load(f)
check("save: pending True tersimpan ke file",
      saved.get("pending_general") is True
      and saved.get("pending_1d") is True,
      repr(saved))
b._PENDING_RESTOCK_BROADCAST[0] = False
b._PENDING_RESTOCK_1D[0] = False
b._init_restock_broadcast_timers()
check("restart: pending True pulih dari file",
      b._PENDING_RESTOCK_BROADCAST[0] is True
      and b._PENDING_RESTOCK_1D[0] is True,
      repr((b._PENDING_RESTOCK_BROADCAST[0], b._PENDING_RESTOCK_1D[0])))
b._PENDING_RESTOCK_BROADCAST[0] = False
b._PENDING_RESTOCK_1D[0] = False
b._save_restock_broadcast_state()

# 3. Simulasi restart: timer di-nol-kan, init memulihkan dari file.
b._LAST_RESTOCK_BROADCAST_AT[0] = 0
b._LAST_RESTOCK_1D_BROADCAST_AT[0] = 0
b._init_restock_broadcast_timers()
check("restart: timer umum pulih dari file",
      b._LAST_RESTOCK_BROADCAST_AT[0] == now - 3600,
      repr(b._LAST_RESTOCK_BROADCAST_AT[0]))
check("restart: timer 1 Hari pulih dari file",
      b._LAST_RESTOCK_1D_BROADCAST_AT[0] == now - 7200,
      repr(b._LAST_RESTOCK_1D_BROADCAST_AT[0]))

# 4. Aturan 6 jam tetap berlaku sesudah restart.
check("restart: timer 1 jam lalu MENAHAN broadcast umum (< 6 jam)",
      now - b._LAST_RESTOCK_BROADCAST_AT[0] < b.RESTOCK_BROADCAST_DEBOUNCE)
b._LAST_RESTOCK_1D_BROADCAST_AT[0] = now - 21601
check("restart: timer > 6 jam lalu MENGIZINKAN broadcast 1 Hari",
      now - b._LAST_RESTOCK_1D_BROADCAST_AT[0]
      >= b.RESTOCK_1D_BROADCAST_DEBOUNCE)

# 5. File rusak (JSON tidak valid): init -> 0, tanpa crash.
with open(TMP, "w", encoding="utf-8") as f:
    f.write("{bukan json")
b._init_restock_broadcast_timers()
check("init: file JSON rusak -> kedua timer 0",
      b._LAST_RESTOCK_BROADCAST_AT[0] == 0
      and b._LAST_RESTOCK_1D_BROADCAST_AT[0] == 0)

# 6. File bukan dict: init -> 0, tanpa crash.
with open(TMP, "w", encoding="utf-8") as f:
    json.dump([1, 2, 3], f)
b._init_restock_broadcast_timers()
check("init: file bukan dict -> kedua timer 0",
      b._LAST_RESTOCK_BROADCAST_AT[0] == 0
      and b._LAST_RESTOCK_1D_BROADCAST_AT[0] == 0)

# 7. Nilai bukan angka: init -> 0 untuk kunci itu saja.
with open(TMP, "w", encoding="utf-8") as f:
    json.dump({"general": "kemarin", "one_day": now - 100}, f)
b._init_restock_broadcast_timers()
check("init: general bukan angka -> 0, one_day tetap pulih",
      b._LAST_RESTOCK_BROADCAST_AT[0] == 0
      and b._LAST_RESTOCK_1D_BROADCAST_AT[0] == now - 100,
      repr((b._LAST_RESTOCK_BROADCAST_AT[0],
            b._LAST_RESTOCK_1D_BROADCAST_AT[0])))

# 8. Kunci hilang sebagian: kunci yang ada pulih, yang hilang 0.
with open(TMP, "w", encoding="utf-8") as f:
    json.dump({"general": now - 500}, f)
b._init_restock_broadcast_timers()
check("init: hanya general di file -> general pulih, one_day 0",
      b._LAST_RESTOCK_BROADCAST_AT[0] == now - 500
      and b._LAST_RESTOCK_1D_BROADCAST_AT[0] == 0)

if os.path.exists(TMP):
    os.remove(TMP)
b._LAST_RESTOCK_BROADCAST_AT[0] = 0
b._LAST_RESTOCK_1D_BROADCAST_AT[0] = 0

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
