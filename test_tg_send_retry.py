"""Tests for the stale Telegram "send" connection fix (2 Des 2026).
The bot uses two persistent HTTPS connections to api.telegram.org
("poll" for getUpdates, "send" for all sends). Telegram closes idle
connections server-side, so the first send after a long idle period
failed with "Remote end closed connection without response" and the
reply was lost (the bot looked dead while the process was alive).
Fix: (1) _tg_get_conn drops a connection idle >45s and makes a fresh
one; (2) _tg_post retries a send ONCE on a fresh connection when the
failure is a dead-connection error (request almost certainly never
reached the server, so no duplicate). Other send errors still fail
immediately. Mock-based, no RDP, no network, no Telegram.
Run: python3 test_tg_send_retry.py
"""
import http.client
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

# Audit mendalam kedua 7 Des 2026: pin file data ke /tmp supaya
# tes tidak pernah membaca/menulis data live (PRICE_TIER_FILE
# dibaca fungsi asli, REFERRALS_FILE ditulis kupon_aktif saat
# menemukan kupon kedaluwarsa).
_PIN_TIER = "/tmp/test_tg_send_retry_tier.json"
_PIN_REF = "/tmp/test_tg_send_retry_referrals.json"
for _pf in (_PIN_TIER, _PIN_REF):
    try:
        os.remove(_pf)
    except Exception:
        pass
b.PRICE_TIER_FILE = _PIN_TIER
b.REFERRALS_FILE = _PIN_REF

PASS = []
FAIL = []


def check(name, cond, extra=""):
    if cond:
        PASS.append(name)
        print("PASS %s" % name)
    else:
        FAIL.append(name)
        print("FAIL %s %s" % (name, extra))


class FakeResp:
    def __init__(self, payload):
        self._payload = payload

    def read(self):
        return json.dumps(self._payload).encode()


class FakeConn:
    """Programmed stand-in for http.client.HTTPSConnection.
    script: list of actions for request() — "ok" or an exception to raise.
    responses: list of payloads for getresponse()."""
    script = []
    responses = []
    created = []

    def __init__(self, *a, **k):
        self.sock = None
        self.requests = 0
        self.closed = False
        FakeConn.created.append(self)

    def request(self, method, url, body=None, headers=None):
        self.requests += 1
        act = FakeConn.script.pop(0) if FakeConn.script else "ok"
        if isinstance(act, BaseException):
            raise act

    def getresponse(self):
        payload = FakeConn.responses.pop(0) if FakeConn.responses else {"ok": True, "result": {}}
        return FakeResp(payload)

    def close(self):
        self.closed = True


_orig_conn = http.client.HTTPSConnection


def patch():
    FakeConn.script = []
    FakeConn.responses = []
    FakeConn.created = []
    http.client.HTTPSConnection = FakeConn
    b._tg_conn["poll"] = None
    b._tg_conn["send"] = None
    b._tg_conn_used["poll"] = 0.0
    b._tg_conn_used["send"] = 0.0


def unpatch():
    http.client.HTTPSConnection = _orig_conn
    b._tg_conn["poll"] = None
    b._tg_conn["send"] = None


def body():
    return json.dumps({"chat_id": 1, "text": "hi"}).encode()


# 1. Send retries once on RemoteDisconnected and returns success.
patch()
try:
    FakeConn.script = [http.client.RemoteDisconnected("Remote end closed connection without response"), "ok"]
    FakeConn.responses = [{"ok": True, "result": {"message_id": 7}}]
    r = b._tg_post("send", "sendMessage", body(), "application/json")
    check("send retry on RemoteDisconnected", r.get("ok") is True and r.get("result", {}).get("message_id") == 7)
    check("send retry used 2 connections", len(FakeConn.created) == 2, "created=%d" % len(FakeConn.created))
    check("send retry first conn closed", FakeConn.created[0].closed)
finally:
    unpatch()

# 2. Send does NOT retry on a generic (non-connection) error.
patch()
try:
    FakeConn.script = [ValueError("boom"), "ok"]
    r = b._tg_post("send", "sendMessage", body(), "application/json")
    check("send no retry on generic error", r.get("ok") is False)
    check("send generic error one attempt", len(FakeConn.created) == 1 and FakeConn.created[0].requests == 1)
finally:
    unpatch()

# 3. Send does NOT retry when the server answers with an API error.
patch()
try:
    FakeConn.script = ["ok"]
    FakeConn.responses = [{"ok": False, "error_code": 500, "description": "Server error"}]
    r = b._tg_post("send", "sendMessage", body(), "application/json")
    check("send no retry on API error", r.get("ok") is False and r.get("error_code") == 500)
    check("send API error one attempt", len(FakeConn.created) == 1 and FakeConn.created[0].requests == 1)
finally:
    unpatch()

# 4. Send retries once on ConnectionResetError and on socket timeout.
patch()
try:
    FakeConn.script = [ConnectionResetError("reset"), "ok"]
    FakeConn.responses = [{"ok": True, "result": {"message_id": 8}}]
    r = b._tg_post("send", "sendMessage", body(), "application/json")
    check("send retry on ConnectionResetError", r.get("ok") is True)
finally:
    unpatch()
patch()
try:
    import socket as _socket
    FakeConn.script = [_socket.timeout("timed out"), "ok"]
    FakeConn.responses = [{"ok": True, "result": {"message_id": 9}}]
    r = b._tg_post("send", "sendMessage", body(), "application/json")
    check("send retry on socket.timeout", r.get("ok") is True)
finally:
    unpatch()

# 5. Send gives up after the retry also fails (exactly 2 attempts).
patch()
try:
    FakeConn.script = [http.client.RemoteDisconnected("x"), http.client.RemoteDisconnected("x")]
    r = b._tg_post("send", "sendMessage", body(), "application/json")
    check("send gives up after retry", r.get("ok") is False)
    check("send exactly 2 attempts", len(FakeConn.created) == 2, "created=%d" % len(FakeConn.created))
finally:
    unpatch()

# 6. getUpdates (idempotent) still retries on a dead connection.
patch()
try:
    FakeConn.script = [http.client.RemoteDisconnected("x"), "ok"]
    FakeConn.responses = [{"ok": True, "result": []}]
    r = b._tg_post("poll", "getUpdates", body(), "application/json")
    check("getUpdates retry kept", r.get("ok") is True and r.get("result") == [])
finally:
    unpatch()

# 7. Idle send connection (>45s) is dropped and replaced with a fresh one.
patch()
try:
    c1 = b._tg_get_conn("send")
    b._tg_conn_used["send"] = time.monotonic() - 120.0
    c2 = b._tg_get_conn("send")
    check("idle send conn replaced", c2 is not c1 and c1.closed)
    check("fresh send conn stored", b._tg_conn["send"] is c2)
finally:
    unpatch()

# 8. Recently used send connection is reused (no needless reconnect).
patch()
try:
    c1 = b._tg_get_conn("send")
    c2 = b._tg_get_conn("send")
    check("fresh send conn reused", c2 is c1)
    check("reused conn not closed", not c1.closed)
finally:
    unpatch()

print("----")
print("PASS %d FAIL %d" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
