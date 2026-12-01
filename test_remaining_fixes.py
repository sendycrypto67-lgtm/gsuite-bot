"""Logic tests for the remaining-fixes pass (audit 2 Des 2026, T1-T25 + S1-S23).
Mock-based, no RDP, no network, no Telegram. Run: python3 test_remaining_fixes.py
"""
import calendar
import json
import os
import sys
import tempfile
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


# ---------- T5: _is_retryable_failure ----------
check("T5 network retryable", b._is_retryable_failure({"api_error": "network timeout"}))
check("T5 http_524 retryable", b._is_retryable_failure({"api_error": "http_524"}))
check("T5 http_429 retryable", b._is_retryable_failure({"api_error": "http_429"}))
check("T5 http_500 retryable", b._is_retryable_failure({"api_error": "http_500"}))
check("T5 http_503 retryable", b._is_retryable_failure({"api_error": "http_503"}))
check("T5 connection retryable", b._is_retryable_failure({"api_error": "connection reset"}))
check("T5 catalog_unreadable retryable",
      b._is_retryable_failure({"api_error": "catalog_unreadable: katalog MM tidak bisa dibaca"}))
check("T5 out_of_stock NOT retryable", not b._is_retryable_failure({"api_error": "out_of_stock"}))
check("T5 insufficient_balance NOT retryable",
      not b._is_retryable_failure({"api_error": "insufficient_balance"}))
check("T5 invalid_api_key NOT retryable",
      not b._is_retryable_failure({"api_error": "invalid_api_key"}))
check("T5 empty error retryable", b._is_retryable_failure({"api_error": ""}))

# ---------- S18: get_products deep copy ----------
b._products_cache["data"] = [{"id": "regular_1d", "stock": 10, "raw_stock": 10,
                              "available": True, "price_per_account": 150,
                              "name": "Regular 1 Hari"}]
b._products_cache["at"] = time.time()
p1 = b.get_products()
p1[0]["stock"] = 999
p1[0]["raw_stock"] = 999
p2 = b.get_products()
check("S18 deep copy (cache not mutated)", p2[0]["stock"] == 10 and p2[0]["raw_stock"] == 10,
      "got stock=%s raw=%s" % (p2[0].get("stock"), p2[0].get("raw_stock")))

# ---------- S3: load_balance_snapshot staleness ----------
tmpdir = tempfile.mkdtemp()
b.BALANCE_FILE = os.path.join(tmpdir, "balance_snapshot.json")
b._save_json(b.BALANCE_FILE, {"balance": 50000, "at": time.time() - 700, "ts": int(time.time()) - 700})
check("S3 stale snapshot (>10m) -> None", b.load_balance_snapshot() is None)
b._save_json(b.BALANCE_FILE, {"balance": 50000, "at": time.time(), "ts": int(time.time())})
check("S3 fresh snapshot -> value", b.load_balance_snapshot() == 50000)

# ---------- S17: _server_expiry_epoch ----------
now = int(time.time())
check("S17 epoch seconds", b._server_expiry_epoch({"expires_at": now + 900}) == now + 900)
check("S17 epoch ms", b._server_expiry_epoch({"expires_at": (now + 900) * 1000}) == now + 900)
check("S17 ttl_seconds", abs(b._server_expiry_epoch({"ttl_seconds": 900}) - (now + 900)) <= 2)
check("S17 expired_at ISO",
      b._server_expiry_epoch({"expired_at": "2026-12-02T00:00:00Z"}) == 1796169600)
check("S17 no expiry -> None", b._server_expiry_epoch({}) is None)

# ---------- T10: _karuhun_order_tokens cap + age filter ----------
order = {"karuhun_token": "cur",
         "karuhun_old_tokens": [
             {"token": "old1", "amount": 2101, "at": now - 100},
             {"token": "old2", "amount": 2102, "at": now - 200},
             {"token": "old3", "amount": 2103, "at": now - 300},
             {"token": "old4", "amount": 2104, "at": now - 400},
             {"token": "old5", "amount": 2105, "at": now - 5000},  # expired (>1200s)
         ]}
toks = b._karuhun_order_tokens(order)
check("T10 tokens capped at 1+3", toks == ["cur", "old2", "old3", "old4"],
      "got %s" % toks)
check("T10 expired old token dropped", "old5" not in toks and "old1" not in toks)

# ---------- S8: _cmd exact matching ----------
check("S8 /start", b._cmd("/start") == "/start")
check("S8 /start with args", b._cmd("/start foo") == "/start")
check("S8 /startfoo NOT /start", b._cmd("/startfoo") != "/start")
check("S8 @botname stripped", b._cmd("/start@Bahangarapan_bot") == "/start")
check("S8 /resetorder exact", b._cmd("/resetorder GSB-1") == "/resetorder")
check("S8 empty", b._cmd("") == "")

# ---------- S7: admin gates ----------
b.ADMIN_CHAT_ID = 581445854
q_admin = {"from": {"id": 581445854}, "message": {"chat": {"id": 581445854}}}
q_other = {"from": {"id": 111}, "message": {"chat": {"id": 581445854}}}
q_group = {"from": {"id": 581445854}, "message": {"chat": {"id": -100123}}}
check("S7 admin callback ok", b._is_admin_callback(q_admin))
check("S7 non-admin callback denied", not b._is_admin_callback(q_other))
check("S7 admin in group chat denied", not b._is_admin_callback(q_group))
m_admin = {"from": {"id": 581445854}, "chat": {"id": 581445854}}
m_other = {"from": {"id": 111}, "chat": {"id": 581445854}}
check("S7 admin message ok", b._is_admin_message(m_admin))
check("S7 non-admin message denied", not b._is_admin_message(m_other))

# ---------- T22: ipaymu_create_qris validation ----------
# amount mismatch -> fail hard, no API call
b.IPAYMU_VA = "123"
b.IPAYMU_API_KEY = "x"
bad = {"order_id": "GSB-TEST-1", "pay_total": 4210, "sell_total": 4000,
       "topup_cost": 105, "pay_fee": 100, "quantity": 20, "sell_each": 200}
check("T22 amount mismatch fails", not b.ipaymu_create_qris(bad).get("ok"))
good = {"order_id": "GSB-TEST-2", "pay_total": 4205, "sell_total": 4000,
        "topup_cost": 105, "pay_fee": 100, "quantity": 20, "sell_each": 200,
        "buyer_username": "u"}
# stub ipaymu_request to avoid network
orig_req = b.ipaymu_request
calls = []
def fake_req(path, body, timeout=60):
    calls.append(body)
    return {"ok": True, "json": {"Status": 0, "Data": {"TransactionId": "TRX1",
                "QrString": "000201", "QrImage": "https://x/q.png"}}}
b.ipaymu_request = fake_req
res = b.ipaymu_create_qris(good)
check("T22 valid amount creates", res.get("ok") and good.get("ipaymu_trx_id") == "TRX1",
      "trx=%s" % good.get("ipaymu_trx_id"))
# second call reuses the stored trx (no new API call)
good["ipaymu_expired_at"] = int(time.time()) + 3600
good["ipaymu_create_json"] = res.get("json")
calls.clear()
res2 = b.ipaymu_create_qris(good)
check("T22 reuse live trx (no new create)", res2.get("ok") and len(calls) == 0,
      "calls=%s" % len(calls))
check("T22 amount<=0 fails",
      not b.ipaymu_create_qris({"order_id": "GSB-TEST-3", "pay_total": 0,
                                "sell_total": 0, "topup_cost": 0, "pay_fee": 0}).get("ok"))
b.ipaymu_request = orig_req

# ---------- T25: pay2328 cache only on success ----------
b._CRYPTO_DIRECTIONS_CACHE["data"] = [{"currency": "USDT", "network_code": "BSC"}]
b._CRYPTO_DIRECTIONS_CACHE["at"] = time.time() - 700  # stale, forces fetch
orig_2328 = b._2328_request
b._2328_request = lambda m, p, body=None, timeout=30: {"ok": False, "error": "down"}
d = b.pay2328_directions()
check("T25 failed fetch returns old cache", d == [{"currency": "USDT", "network_code": "BSC"}],
      "got %s" % d)
check("T25 failed fetch does not touch at",
      b._CRYPTO_DIRECTIONS_CACHE["at"] < time.time() - 600)
b._CRYPTO_DIRECTIONS_CACHE["data"] = None
d2 = b.pay2328_directions()
check("T25 no cache + failed fetch -> []", d2 == [])
b._2328_request = lambda m, p, body=None, timeout=30: {"ok": True,
    "json": {"result": [{"currency": "USDT", "network_code": "BSC"}]}}
d3 = b.pay2328_directions()
check("T25 success updates cache", d3 == [{"currency": "USDT", "network_code": "BSC"}])
b._2328_request = orig_2328

# ---------- S14: _save_json atomic + _rotate_backup ----------
p = os.path.join(tmpdir, "orders.json")
b._save_json(p, [{"order_id": "A"}])
check("S14 _save_json writes", json.load(open(p)) == [{"order_id": "A"}])
b._rotate_backup(p)
check("S14 rotate creates .bak", os.path.exists(p + ".bak"))
b._save_json(p, [{"order_id": "B"}])
b._rotate_backup(p)
check("S14 rotate creates .bak.1", os.path.exists(p + ".bak.1"))
check("S14 .bak.1 holds previous", json.load(open(p + ".bak.1")) == [{"order_id": "A"}])

# ---------- S20: load_env quote stripping ----------
envp = os.path.join(tmpdir, "test.env")
with open(envp, "w") as f:
    f.write('A="hello"\nB=\'world\'\nC="a\'b"\nD=plain\nE=""\n')
b.ENV_FILE = envp
cfg = b.load_env()
check("S20 double quotes stripped once", cfg.get("A") == "hello", "got %r" % cfg.get("A"))
check("S20 single quotes stripped once", cfg.get("B") == "world", "got %r" % cfg.get("B"))
check("S20 inner quote kept", cfg.get("C") == "a'b", "got %r" % cfg.get("C"))
check("S20 plain kept", cfg.get("D") == "plain")
check("S20 empty quotes -> empty", cfg.get("E") == "")

# ---------- S23: wib_from_iso naive warning ----------
check("S23 naive iso -> WIB", b.wib_from_iso("2026-12-01 16:59:15") == "01 Dec 2026, 23:59 WIB",
      "got %r" % b.wib_from_iso("2026-12-01 16:59:15"))
check("S23 Z iso -> WIB", b.wib_from_iso("2026-12-01T16:59:15Z") == "01 Dec 2026, 23:59 WIB")
check("S23 empty -> -", b.wib_from_iso("") == "-")

# ---------- T8: _queue_fulfill dedup ----------
b.ORDERS_FILE = os.path.join(tmpdir, "orders2.json")
b._save_json(b.ORDERS_FILE, [{"order_id": "GSB-Q1", "status": "awaiting_karuhun",
                              "buyer_chat_id": 1}])
# drain any stale queue items
while not b._FULFILL_QUEUE.empty():
    b._FULFILL_QUEUE.get_nowait()
check("T8 queue first ok", b._queue_fulfill("GSB-Q1", "karuhun"))
check("T8 queue duplicate rejected", not b._queue_fulfill("GSB-Q1", "karuhun"))
check("T8 queue has 1 item", b._FULFILL_QUEUE.qsize() == 1)
# non-waiting status not queued
b._save_json(b.ORDERS_FILE, [{"order_id": "GSB-Q2", "status": "done", "buyer_chat_id": 1}])
check("T8 done order not queued", not b._queue_fulfill("GSB-Q2", "karuhun"))

# ---------- S13: countdown floor ----------
check("S13 floor 870s -> 14", max(1, 870 // 60) == 14)
check("S13 floor 900s -> 15", max(1, 900 // 60) == 15)
check("S13 floor 5s -> 1", max(1, 5 // 60) == 1)

# ---------- T3: delivery-parked orders must NOT be re-fulfilled ----------
b._save_json(b.ORDERS_FILE, [{"order_id": "GSB-DP1", "status": "awaiting_admin",
                              "buyer_chat_id": 1, "auto_paid": True,
                              "delivery_parked": True, "accounts": [{"email": "a@b.c"}]}])
while not b._FULFILL_QUEUE.empty():
    b._FULFILL_QUEUE.get_nowait()
check("T3 delivery-parked not queued", not b._queue_fulfill("GSB-DP1", "karuhun"))
check("T3 delivery-parked fulfill refused", not b.fulfill_paid_order("GSB-DP1", "karuhun"))

# ---------- S2: stock-out parks order (not terminal failed_stock) ----------
sent = []
b.send_message = lambda cid, text, reply_markup=None, parse_mode=None: sent.append((cid, text)) or {"ok": True}
b.mm_get_account = lambda: {"ok": True, "json": {"data": {"balance": 100000}}}
b.get_products = lambda force=False: [{"id": "regular_1d", "name": "Regular 1 Hari",
                                        "stock": 0, "raw_stock": 0, "available": True,
                                        "price_per_account": 150}]
b.ORDERS_FILE = os.path.join(tmpdir, "orders3.json")
_o = {"order_id": "GSB-S2", "status": "placing_order", "buyer_chat_id": 123,
      "buyer_username": "u", "product": "regular_1d", "product_name": "Regular 1 Hari",
      "quantity": 10, "modal_total": 1500, "manual_total": 2105, "sell_total": 2000,
      "created_at": int(time.time()), "accounts": [], "paid_source": "karuhun"}
b._save_json(b.ORDERS_FILE, [_o])
b._fulfill_paid_order_inner("GSB-S2", "karuhun")
_o2 = b.find_order(b.load_orders(), "GSB-S2")
check("S2 stock-out -> awaiting_admin (not failed_stock)",
      _o2.get("status") == "awaiting_admin", "got %s" % _o2.get("status"))
check("S2 stock-out sets auto_paid + stock_waiting",
      _o2.get("auto_paid") and _o2.get("stock_waiting"))
check("S2 buyer told to wait (not cancelled)",
      any("tetap diproses" in t for _, t in sent), "sent=%s" % [t[:60] for _, t in sent])
check("S2 buyer message has no banned word 'ditahan'",
      not any("ditahan" in t for _, t in sent), "sent=%s" % [t[:60] for _, t in sent])
# stock returns -> fulfill proceeds past the gate (no longer parked)
b.get_products = lambda force=False: [{"id": "regular_1d", "name": "Regular 1 Hari",
                                        "stock": 100, "raw_stock": 100, "available": True,
                                        "price_per_account": 150}]
b.mm_create_order = lambda *a, **k: {"ok": False, "json": {"error": {"code": "http_524", "message": ""}}}
b._fulfill_paid_order_inner("GSB-S2", "karuhun")
_o3 = b.find_order(b.load_orders(), "GSB-S2")
check("S2 stock back -> no longer stock_waiting, proceeds to failed_api",
      _o3.get("status") == "failed_api" and not _o3.get("stock_waiting"),
      "got %s waiting=%s" % (_o3.get("status"), _o3.get("stock_waiting")))

# ---------- Cancel failed_api (race): no banned 'hubungi admin' wording ----------
# Jalur ini hanya tercapai saat status order berubah jadi failed_api di
# antara cek awal dan muat ulang fresh (balapan dengan retry). Pesan ke
# pembeli TIDAK boleh berisi 'hubungi admin' (tidak ada kanal kontak di
# bot); permintaan batal diteruskan ke admin supaya bisa ditindaklanjuti.
sent_cx = []
b.send_message = lambda cid, text, reply_markup=None, parse_mode=None: sent_cx.append((cid, text)) or {"ok": True}
_o4 = {"order_id": "GSB-CXL", "status": "awaiting_karuhun", "buyer_chat_id": 456,
       "buyer_username": "u2", "product": "regular_1d", "product_name": "Regular 1 Hari",
       "quantity": 10, "modal_total": 1500, "created_at": int(time.time())}
b.ORDERS_FILE = os.path.join(tmpdir, "orders4.json")
b._save_json(b.ORDERS_FILE, [_o4])
_calls = {"n": 0}
_orig_load = b.load_orders
def _load_race():
    _calls["n"] += 1
    _orders = _orig_load()
    if _calls["n"] >= 2:
        for _o in _orders:
            if _o.get("order_id") == "GSB-CXL":
                _o["status"] = "failed_api"
    return _orders
b.load_orders = _load_race
b._karuhun_check_any_paid = lambda order, timeout=10: ("unpaid", None)
b.cancel_pending_order(456)
b.load_orders = _orig_load
check("Cancel failed_api: buyer message has no 'hubungi admin'",
      not any("hubungi admin" in t for _, t in sent_cx), "sent=%s" % [t[:60] for _, t in sent_cx])
check("Cancel failed_api: admin notified of cancel request",
      any(cid == 581445854 for cid, t in sent_cx), "sent=%s" % [(c, t[:40]) for c, t in sent_cx])
check("Cancel failed_api: order not cancelled",
      b.find_order(_orig_load(), "GSB-CXL").get("status") != "cancelled",
      "got %s" % b.find_order(_orig_load(), "GSB-CXL").get("status"))

# ---------- FITUR 2: pengaman users.json (2 Des 2026) ----------
# Insiden nyata: load_users() mengembalikan {} lalu track_user()
# menyimpan 1 pengguna dan 66 pengguna hilang. save_users() sekarang
# MENOLAK simpanan yang jumlah penggunanya LEBIH SEDIKIT dari disk
# (termasuk dict kosong), log + kabari admin (throttle 1 jam), dan
# memutar cadangan .bak sebelum menimpa.
b.ADMIN_CHAT_ID = 581445854
b.USERS_FILE = os.path.join(tmpdir, "users_guard.json")
b._USERS_SAVE_REFUSED_AT[0] = 0
sent_u = []
b.send_message = lambda cid, text, reply_markup=None, parse_mode=None: sent_u.append((cid, text)) or {"ok": True}
_base_users = {"111": {"username": "a", "first_name": "A", "first_seen": 1, "last_seen": 2, "count": 5},
               "222": {"username": "b", "first_name": "B", "first_seen": 1, "last_seen": 2, "count": 3},
               "333": {"username": "c", "first_name": "C", "first_seen": 1, "last_seen": 2, "count": 1}}
b._save_json(b.USERS_FILE, dict(_base_users))
check("F2 save kosong ditolak kalau disk berisi data",
      b.save_users({}) is False)
check("F2 file tidak berubah setelah save kosong ditolak",
      b.load_users() == _base_users)
check("F2 admin dikabari saat save ditolak",
      any(cid == 581445854 and "DITOLAK" in t for cid, t in sent_u),
      "sent=%s" % [t[:40] for _, t in sent_u])
_n_admin_after_first = len(sent_u)
check("F2 save 1 pengguna ditolak (lebih sedikit dari disk)",
      b.save_users({"111": _base_users["111"]}) is False)
check("F2 file tetap utuh setelah save 1 pengguna ditolak",
      b.load_users() == _base_users)
check("F2 admin tidak di-spam (throttle 1 jam)",
      len(sent_u) == _n_admin_after_first, "sent=%s" % len(sent_u))
_grown = dict(_base_users)
_grown["444"] = {"username": "d", "first_name": "D", "first_seen": 1, "last_seen": 2, "count": 1}
check("F2 save normal (bertambah) jalan", b.save_users(_grown) is True)
check("F2 file ter-update setelah save normal", b.load_users() == _grown)
check("F2 .bak dibuat berisi data lama sebelum ditimpa",
      os.path.exists(b.USERS_FILE + ".bak")
      and json.load(open(b.USERS_FILE + ".bak")) == _base_users,
      "bak=%s" % (os.path.exists(b.USERS_FILE + ".bak")))
# File belum ada (bot pertama nyala): save 1 pengguna harus jalan.
b.USERS_FILE = os.path.join(tmpdir, "users_fresh.json")
if os.path.exists(b.USERS_FILE):
    os.remove(b.USERS_FILE)
check("F2 save pertama kali (file belum ada) jalan",
      b.save_users({"999": {"username": "z", "first_name": "Z",
                            "first_seen": 1, "last_seen": 2, "count": 1}}) is True)
check("F2 file baru berisi 1 pengguna",
      len(b.load_users()) == 1)
# track_user tetap bekerja normal kalau datanya tidak kosong.
b.USERS_FILE = os.path.join(tmpdir, "users_guard.json")
b._save_json(b.USERS_FILE, dict(_base_users))
sent_u.clear()
check("F2 track_user pengguna baru ok", b.track_user(444, "d", "D") is True)
_u = b.load_users()
check("F2 track_user menambah pengguna (3 -> 4)",
      len(_u) == 4 and "444" in _u, "got %s" % len(_u))
check("F2 track_user lama tetap ada", "111" in _u and "222" in _u and "333" in _u)
check("F2 track_user hitung bertambah",
      _u["444"].get("count") == 1 and _u["111"].get("count") == 5)

# ---------- FITUR 3: peringatan saldo rendah (2 Des 2026) ----------
# Saldo live < Rp30.000 -> kabari admin SEKALI; reset kalau saldo
# kembali naik di atas ambang. Penanda persisten di file.
b.LOW_BALANCE_FILE = os.path.join(tmpdir, "low_balance_warned.json")
if os.path.exists(b.LOW_BALANCE_FILE):
    os.remove(b.LOW_BALANCE_FILE)
sent_lb = []
b.send_message = lambda cid, text, reply_markup=None, parse_mode=None: sent_lb.append((cid, text)) or {"ok": True}
b._check_low_balance(20000)
check("F3 saldo rendah -> admin diperingatkan sekali",
      len(sent_lb) == 1 and "Rp20.000" in sent_lb[0][1] and "topup" in sent_lb[0][1],
      "sent=%s" % [t[:50] for _, t in sent_lb])
check("F3 penanda sudah-diperingatkan tersimpan", b._low_balance_flag() is True)
b._check_low_balance(15000)
check("F3 saldo tetap rendah -> tidak diulang (no spam)",
      len(sent_lb) == 1, "sent=%s" % len(sent_lb))
b._check_low_balance(50000)
check("F3 saldo pulih di atas ambang -> penanda di-reset",
      b._low_balance_flag() is False)
check("F3 saldo pulih -> tidak ada pesan baru", len(sent_lb) == 1)
b._check_low_balance(25000)
check("F3 saldo turun lagi -> diperingatkan lagi",
      len(sent_lb) == 2 and "Rp25.000" in sent_lb[1][1])
b._check_low_balance(None)
check("F3 saldo None -> tidak crash, tidak ada pesan", len(sent_lb) == 2)
# Jalur refresh_balance_snapshot (pembacaan live): saldo rendah memicu.
b.BALANCE_FILE = os.path.join(tmpdir, "balance_f3.json")
b.LOW_BALANCE_FILE = os.path.join(tmpdir, "low_balance_warned2.json")
if os.path.exists(b.LOW_BALANCE_FILE):
    os.remove(b.LOW_BALANCE_FILE)
sent_lb.clear()
b.mm_get_account = lambda: {"ok": True, "json": {"data": {"balance": 12000}}}
b.refresh_balance_snapshot()
check("F3 refresh live saldo rendah -> admin diperingatkan",
      len(sent_lb) == 1 and "Rp12.000" in sent_lb[0][1],
      "sent=%s" % [t[:50] for _, t in sent_lb])
b.mm_get_account = lambda: {"ok": True, "json": {"data": {"balance": 80000}}}
b.refresh_balance_snapshot()
check("F3 refresh live saldo pulih -> penanda di-reset",
      b._low_balance_flag() is False)

# ---------- FITUR 4: ringkasan jualan harian (2 Des 2026) ----------
# WIB murni (UTC+7). 2 Des 2026 06:00 WIB = 1 Des 23:00 UTC.
_now_0600 = calendar.timegm((2026, 12, 1, 23, 0, 0))
check("F4 06:00 WIB -> 3600 detik ke 07:00",
      b._seconds_until_next_0700_wib(_now_0600) == 3600,
      "got %s" % b._seconds_until_next_0700_wib(_now_0600))
_now_0800 = calendar.timegm((2026, 12, 2, 1, 0, 0))  # 2 Des 08:00 WIB
check("F4 08:00 WIB -> 23 jam ke besok 07:00",
      b._seconds_until_next_0700_wib(_now_0800) == 23 * 3600,
      "got %s" % b._seconds_until_next_0700_wib(_now_0800))
_now_0700 = calendar.timegm((2026, 12, 2, 0, 0, 0))  # 2 Des 07:00 WIB tepat
check("F4 tepat 07:00 WIB -> besok (86400 detik)",
      b._seconds_until_next_0700_wib(_now_0700) == 86400,
      "got %s" % b._seconds_until_next_0700_wib(_now_0700))
_now_065930 = calendar.timegm((2026, 12, 1, 23, 59, 30))  # 06:59:30 WIB
check("F4 06:59:30 WIB -> 30 detik",
      b._seconds_until_next_0700_wib(_now_065930) == 30,
      "got %s" % b._seconds_until_next_0700_wib(_now_065930))
# Batas hari WIB: 2 Des 12:00 WIB -> [2 Des 00:00, 3 Des 00:00) WIB.
_midday = calendar.timegm((2026, 12, 2, 5, 0, 0))  # 2 Des 12:00 WIB
_s, _e = b._wib_day_bounds(_midday)
check("F4 batas hari WIB benar",
      _s == calendar.timegm((2026, 12, 1, 17, 0, 0))
      and _e == calendar.timegm((2026, 12, 2, 17, 0, 0)),
      "got %s..%s" % (_s, _e))
check("F4 label kemarin '2 Des'",
      b._yesterday_label(calendar.timegm((2026, 12, 1, 17, 0, 0))) == "2 Des",
      "got %r" % b._yesterday_label(calendar.timegm((2026, 12, 1, 17, 0, 0))))
# Builder teks (tanpa Telegram).
_prods = [{"id": "regular_1d", "stock": 917, "raw_stock": 917, "available": True,
           "price_per_account": 150},
          {"id": "regular_3d", "stock": 0, "raw_stock": 0, "available": True,
           "price_per_account": 350},
          {"id": "regular_7d", "stock": 0, "raw_stock": 0, "available": True,
           "price_per_account": 550},
          {"id": "hotmail", "stock": 275, "raw_stock": 275, "available": True,
           "price_per_account": 800}]
_txt = b.build_daily_summary_text(3, 12630, "2 Des", 1000000, _prods)
check("F4 teks berisi jumlah + pemasukan",
      "3 order selesai" in _txt and "Rp12.630" in _txt, "got %r" % _txt)
check("F4 teks berisi saldo + stok efektif",
      "Rp1.000.000" in _txt and "1 Hari 917" in _txt and "3 Hari 0" in _txt
      and "7 Hari 0" in _txt and "Hotmail 275" in _txt, "got %r" % _txt)
check("F4 teks berisi label tanggal", "(2 Des)" in _txt, "got %r" % _txt)
_txt0 = b.build_daily_summary_text(0, 0, "2 Des", 1000000, _prods)
check("F4 0 order tetap ada ringkasan", "0 order selesai" in _txt0)
_txt_nb = b.build_daily_summary_text(1, 4210, "2 Des", None, _prods)
check("F4 saldo tidak diketahui ditampilkan",
      "tidak diketahui" in _txt_nb, "got %r" % _txt_nb)
_txt_np = b.build_daily_summary_text(1, 4210, "2 Des", 1000000, None)
check("F4 katalog kosong -> stok tampil '-'",
      "1 Hari -" in _txt_np, "got %r" % _txt_np)
# Stok efektif: saldo kecil membatasi stok tampil (sama seperti pembeli).
_txt_cap = b.build_daily_summary_text(1, 4210, "2 Des", 76000, _prods)
check("F4 stok dibatasi saldo (76000//150=506)",
      "1 Hari 506" in _txt_cap and "Hotmail 95" in _txt_cap, "got %r" % _txt_cap)
# send_daily_summary ujung-ke-ujung (stub data + Telegram).
# "Sekarang" = 3 Des 08:00 WIB -> kemarin = 2 Des WIB
# (2 Des 00:00..24:00 WIB = 1 Des 17:00 UTC .. 2 Des 17:00 UTC).
_now_sum = calendar.timegm((2026, 12, 3, 1, 0, 0))  # 3 Des 08:00 WIB
b.ORDERS_FILE = os.path.join(tmpdir, "orders_sum.json")
_o_y = {"order_id": "GSB-Y1", "status": "done", "buyer_chat_id": 1,
        "created_at": calendar.timegm((2026, 12, 2, 3, 0, 0)),  # 2 Des 10:00 WIB
        "pay_total": 4210, "karuhun_amount": 4211}
_o_today = {"order_id": "GSB-T1", "status": "done", "buyer_chat_id": 2,
            "created_at": calendar.timegm((2026, 12, 3, 0, 0, 0)),  # 3 Des 07:00 WIB
            "pay_total": 2105, "karuhun_amount": 2106}
_o_cx = {"order_id": "GSB-C1", "status": "cancelled", "buyer_chat_id": 3,
         "created_at": calendar.timegm((2026, 12, 2, 3, 0, 0)),
         "pay_total": 4210, "karuhun_amount": 4210}
b._save_json(b.ORDERS_FILE, [_o_y, _o_today, _o_cx])
sent_s = []
b.send_message = lambda cid, text, reply_markup=None, parse_mode=None: sent_s.append((cid, text)) or {"ok": True}
b.refresh_balance_snapshot = lambda: 1000000
b.get_products = lambda force=False: _prods
b.send_daily_summary(now=_now_sum)
check("F4 summary terkirim ke admin",
      len(sent_s) == 1 and sent_s[0][0] == 581445854, "sent=%s" % sent_s)
_msg = sent_s[0][1] if sent_s else ""
check("F4 hanya order done kemarin dihitung (1 order, Rp4.210)",
      "1 order selesai" in _msg and "Rp4.210" in _msg, "got %r" % _msg)
check("F4 label kemarin benar", "(2 Des)" in _msg, "got %r" % _msg)
check("F4 stok + saldo di summary",
      "Rp1.000.000" in _msg and "1 Hari 917" in _msg, "got %r" % _msg)
# 0 order kemarin tetap kirim ringkasan.
b._save_json(b.ORDERS_FILE, [_o_today, _o_cx])
sent_s.clear()
b.send_daily_summary(now=_now_sum)
check("F4 0 order kemarin tetap kirim",
      len(sent_s) == 1 and "0 order selesai" in sent_s[0][1],
      "sent=%s" % [t[:60] for _, t in sent_s])

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
