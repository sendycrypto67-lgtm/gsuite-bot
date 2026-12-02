"""Tests for _save_json retry on WinError 5 (Sendy, 2 Des 2026).
Mock-based, no RDP, no network, no Telegram. Run: python3 test_save_retry.py

Incident: 08:50 WIB 2 Des 2026 states.json (update 214446557 lost) and
20:39 WIB 2 Des 2026 offset.json both failed with
"loop error [WinError 5] Access is denied" when os.replace hit a file
locked by a backup copy running at the same moment. Root cause: the
hourly/manual backup copies a JSON file while the bot replaces it, and
Windows refuses os.replace on a locked destination.

Fix: _save_json retries os.replace up to 5 times with short delays
(0.1/0.2/0.3/0.5s) when it fails with EACCES (errno 13) or WinError 5,
then re-raises if still locked. Format and content are unchanged, and
the bot never crashes on this error.

Tests:
- normal save round-trips, including non-ASCII (katakana, emoji).
- save succeeds when the first 2 replaces fail with WinError 5.
- save raises PermissionError after 5 failed attempts, file untouched.
- a non-lock error (ENOSPC) is NOT retried: replace called exactly once.
- save_offset (the 20:39 incident path) and save_states (08:50 path)
  both survive a locked destination.
- no .tmp.* leftovers in any case.
"""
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


_REAL_REPLACE = os.replace


class FlakyReplace:
    """Raise a WinError 5-like PermissionError for the first `fail_n`
    os.replace calls, then delegate to the real one."""

    def __init__(self, fail_n):
        self.fail_n = fail_n
        self.calls = 0

    def __call__(self, src, dst):
        self.calls += 1
        if self.calls <= self.fail_n:
            e = PermissionError(13, "Permission denied")
            e.winerror = 5
            raise e
        return _REAL_REPLACE(src, dst)


def tmp_leftovers(d):
    return [n for n in os.listdir(d) if ".tmp." in n]


# Speed the retry delays up in tests (real delays are 0.1-0.5s).
b._SAVE_RETRY_DELAYS = (0.001, 0.001, 0.001, 0.001)

# ================= 1. normal save =================
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, "a.json")
    b._save_json(p, {"nama": "ツ Sendy 🙏", "angka": 42})
    with open(p, encoding="utf-8") as f:
        got = json.load(f)
    check("normal save round-trips unicode", got == {"nama": "ツ Sendy 🙏", "angka": 42}, str(got))
    check("normal save leaves no tmp", tmp_leftovers(d) == [], str(tmp_leftovers(d)))

# ================= 2. locked twice, then succeeds =================
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, "offset.json")
    flaky = FlakyReplace(2)
    old = b.os.replace
    b.os.replace = flaky
    try:
        b._save_json(p, {"offset": 214446557})
    finally:
        b.os.replace = old
    with open(p, encoding="utf-8") as f:
        got = json.load(f)
    check("save succeeds after 2 WinError 5", got == {"offset": 214446557}, str(got))
    check("replace tried 3 times (2 fail + 1 ok)", flaky.calls == 3, "calls=%s" % flaky.calls)
    check("no tmp leftovers after retry", tmp_leftovers(d) == [], str(tmp_leftovers(d)))

# ================= 3. locked forever: raises, file untouched =================
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, "states.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"lama": True}, f)
    flaky = FlakyReplace(99)
    old = b.os.replace
    b.os.replace = flaky
    raised = None
    try:
        b._save_json(p, {"baru": True})
    except PermissionError as e:
        raised = e
    finally:
        b.os.replace = old
    with open(p, encoding="utf-8") as f:
        got = json.load(f)
    check("always-locked raises PermissionError", isinstance(raised, PermissionError), str(type(raised)))
    check("gives up after 5 attempts", flaky.calls == 5, "calls=%s" % flaky.calls)
    check("original file untouched on failure", got == {"lama": True}, str(got))
    check("no tmp leftovers after failure", tmp_leftovers(d) == [], str(tmp_leftovers(d)))

# ================= 4. non-lock error is NOT retried =================
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, "x.json")
    calls = [0]

    def _boom(src, dst):
        calls[0] += 1
        raise OSError(28, "No space left on device")

    old = b.os.replace
    b.os.replace = _boom
    raised = None
    try:
        b._save_json(p, {"a": 1})
    except OSError as e:
        raised = e
    finally:
        b.os.replace = old
    check("ENOSPC raises immediately", isinstance(raised, OSError) and raised.errno == 28, str(raised))
    check("ENOSPC not retried (1 call)", calls[0] == 1, "calls=%s" % calls[0])
    check("no tmp leftovers after ENOSPC", tmp_leftovers(d) == [], str(tmp_leftovers(d)))

# ================= 5. save_offset survives a lock (20:39 incident) =================
with tempfile.TemporaryDirectory() as d:
    old_file = b.OFFSET_FILE
    b.OFFSET_FILE = os.path.join(d, "offset.json")
    flaky = FlakyReplace(1)
    old = b.os.replace
    b.os.replace = flaky
    try:
        b.save_offset(214446558)
    finally:
        b.os.replace = old
        b.OFFSET_FILE = old_file
    with open(os.path.join(d, "offset.json"), encoding="utf-8") as f:
        got = json.load(f)
    check("save_offset survives WinError 5", got == {"offset": 214446558}, str(got))
    check("save_offset retried once", flaky.calls == 2, "calls=%s" % flaky.calls)

# ================= 6. save_states survives a lock (08:50 incident) =================
with tempfile.TemporaryDirectory() as d:
    old_file = b.STATES_FILE
    b.STATES_FILE = os.path.join(d, "states.json")
    flaky = FlakyReplace(3)
    old = b.os.replace
    b.os.replace = flaky
    try:
        b.save_states({"214446557": {"step": "menu"}})
    finally:
        b.os.replace = old
        b.STATES_FILE = old_file
    with open(os.path.join(d, "states.json"), encoding="utf-8") as f:
        got = json.load(f)
    check("save_states survives WinError 5", got == {"214446557": {"step": "menu"}}, str(got))
    check("save_states retried 3 times", flaky.calls == 4, "calls=%s" % flaky.calls)

# ================= summary =================
print("=" * 40)
print("PASS %d, FAIL %d" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILURES: %s" % ", ".join(FAIL))
    sys.exit(1)
print("ALL OK")
