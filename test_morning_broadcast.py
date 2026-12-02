"""Logic tests for the morning greeting broadcast (Sendy 3 Des 2026).
30 templates, rotation 1-30, daily 07.00 WIB, no double-send per day.
Mock-based, no RDP, no network, no Telegram. Run: python3 test_morning_broadcast.py
"""
import calendar
import json
import os
import sys
import tempfile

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


def wib_epoch(y, mo, d, h=7, mi=0):
    """Epoch untuk jam WIB y-mo-d h:mi (WIB = UTC+7)."""
    return calendar.timegm((y, mo, d, h - 7, mi, 0, 0, 0, 0))


# ---------- M1-M4: isi template ----------
check("M1 30 template", len(b.MORNING_TEMPLATES) == 30, "got %s" % len(b.MORNING_TEMPLATES))
check("M2 semua unik", len(set(b.MORNING_TEMPLATES)) == 30)
check("M3 semua ada kata bot kami",
      all("bot kami" in t.lower() for t in b.MORNING_TEMPLATES))
check("M4 tidak ada kata stok",
      all("stok" not in t.lower() for t in b.MORNING_TEMPLATES))

# ---------- M5: rotasi membungkus ----------
check("M5 index 0 = template 1",
      b.morning_template_for_index(0) == b.MORNING_TEMPLATES[0])
check("M5 index 29 = template 30",
      b.morning_template_for_index(29) == b.MORNING_TEMPLATES[29])
check("M5 index 30 bungkus ke template 1",
      b.morning_template_for_index(30) == b.MORNING_TEMPLATES[0])
check("M5 index 31 bungkus ke template 2",
      b.morning_template_for_index(31) == b.MORNING_TEMPLATES[1])

# ---------- M6-M8: kirim + state ----------
_tmp = tempfile.mkdtemp()
_state = os.path.join(_tmp, "morning_broadcast_state.json")
b.MORNING_STATE_FILE = _state
_sent = []


def _fake_broadcast(text):
    _sent.append(text)
    return (5, 0)


b.broadcast_message = _fake_broadcast

# Hari 1 (3 Des 2026): kirim template 1, state maju ke 2
res1 = b.send_morning_broadcast(now=wib_epoch(2026, 12, 3))
check("M6 hari 1 kirim template 1",
      res1 == (5, 0) and len(_sent) == 1 and _sent[0] == b.MORNING_TEMPLATES[0],
      "res=%r sent=%r" % (res1, _sent))
_st = json.load(open(_state))
check("M6 state maju ke index 2 + tanggal 3 Des",
      _st.get("next_index") == 1 and _st.get("last_sent_date") == "2026-12-03",
      "state=%r" % _st)
# Panggil lagi di hari yang sama: tidak kirim dobel
res1b = b.send_morning_broadcast(now=wib_epoch(2026, 12, 3, 7, 30))
check("M6 hari sama tidak kirim dobel", res1b is None and len(_sent) == 1)
# Hari 2 (4 Des 2026): kirim template 2
res2 = b.send_morning_broadcast(now=wib_epoch(2026, 12, 4))
check("M7 hari 2 kirim template 2",
      res2 == (5, 0) and len(_sent) == 2 and _sent[1] == b.MORNING_TEMPLATES[1])
# Lompat ke ujung rotasi: index 29 kirim template 30 lalu bungkus ke 1
json.dump({"next_index": 29, "last_sent_date": "2026-12-30"}, open(_state, "w"))
res3 = b.send_morning_broadcast(now=wib_epoch(2026, 12, 31))
check("M8 ujung rotasi kirim template 30",
      res3 == (5, 0) and _sent[-1] == b.MORNING_TEMPLATES[29])
_st = json.load(open(_state))
check("M8 state bungkus ke index 0 + tanggal 31 Des",
      _st.get("next_index") == 0 and _st.get("last_sent_date") == "2026-12-31",
      "state=%r" % _st)
res4 = b.send_morning_broadcast(now=wib_epoch(2027, 1, 1))
check("M8 hari berikut kirim template 1 lagi",
      res4 == (5, 0) and _sent[-1] == b.MORNING_TEMPLATES[0])

print("---")
print("PASS %d FAIL %d" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
