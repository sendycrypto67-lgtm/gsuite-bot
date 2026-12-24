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
# Audit mendalam 7 Des 2026, area 5: pin file data ke /tmp supaya
# tes tidak pernah menyentuh file data asli di folder repo.
b.REFERRALS_FILE = "/tmp/test_remaining_fixes_referrals.json"

PASS = []
FAIL = []


def check(name, cond, extra=""):
    if cond:
        PASS.append(name)
        print("PASS %s" % name)
    else:
        FAIL.append(name)
        print("FAIL %s %s" % (name, extra))


# ---------- T5: _is_temporary_failure ----------
check("T5 network temporary", b._is_temporary_failure({"api_error": "network timeout"}))
check("T5 http_524 temporary", b._is_temporary_failure({"api_error": "http_524"}))
check("T5 http_429 temporary", b._is_temporary_failure({"api_error": "http_429"}))
check("T5 http_500 temporary", b._is_temporary_failure({"api_error": "http_500"}))
check("T5 http_503 temporary", b._is_temporary_failure({"api_error": "http_503"}))
check("T5 connection temporary", b._is_temporary_failure({"api_error": "connection reset"}))
check("T5 catalog_unreadable retryable",
      b._is_temporary_failure({"api_error": "catalog_unreadable: katalog MM tidak bisa dibaca"}))
check("T5 out_of_stock NOT temporary", not b._is_temporary_failure({"api_error": "out_of_stock"}))
check("T5 insufficient_balance NOT retryable",
      not b._is_temporary_failure({"api_error": "insufficient_balance"}))
check("T5 invalid_api_key NOT retryable",
      not b._is_temporary_failure({"api_error": "invalid_api_key"}))
check("T5 empty error temporary", b._is_temporary_failure({"api_error": ""}))
# Analisa harian 12 Des 2026: error terminal yang sudah dikenal tidak
# boleh dicatat sebagai "kode error tidak dikenali" di log.
for _known in ("out_of_stock stok regular 1 hari di x.com tidak cukup (tersedia 0).",
               "product_unavailable produk sedang tidak tersedia",
               "saldo reseller kurang (Rp33.000, butuh Rp50.000)"):
    _before = set(b._UNKNOWN_FAILURE_CODES)
    check("T5 known terminal not unknown-logged: %s" % _known[:24],
          not b._is_temporary_failure({"api_error": _known})
          and b._UNKNOWN_FAILURE_CODES == _before)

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

# ---------- S13: countdown floor (audit mendalam 7 Des 2026, area 5) ----------
# Dulu tes ini hanya aritmetika Python murni (max(1, x // 60)) — tes
# palsu. Sekarang jalankan jalur poll ASLI (karuhun_poll_once) dengan
# order awaiting_karuhun: floor 870 detik -> 14 menit (bukan ceil 15),
# 5 detik -> 1 menit (bukan 0).
_s13_orders = os.path.join(tmpdir, "orders_s13.json")
b.ORDERS_FILE = _s13_orders
b._karuhun_check_any_paid = lambda order, timeout=10: ("unpaid", None, None)
b.edit_message_caption = lambda *a, **k: {"ok": True}
_now = int(time.time())
b._save_json(b.ORDERS_FILE, [
    {"order_id": "GSB-S13A", "status": "awaiting_karuhun",
     "buyer_chat_id": 1, "karuhun_expired_at": _now + 870,
     "karuhun_countdown_min": 15, "_v": 1},
    {"order_id": "GSB-S13B", "status": "awaiting_karuhun",
     "buyer_chat_id": 1, "karuhun_expired_at": _now + 5,
     "karuhun_countdown_min": 15, "_v": 1},
    {"order_id": "GSB-S13C", "status": "awaiting_karuhun",
     "buyer_chat_id": 1, "karuhun_expired_at": _now + 900,
     "karuhun_countdown_min": 15, "_v": 1},
])
b.karuhun_poll_once()
_after = {o["order_id"]: o for o in b.load_orders()}
check("S13 poll asli: sisa 870s -> countdown 14 (floor, bukan ceil 15)",
      _after["GSB-S13A"].get("karuhun_countdown_min") == 14,
      "got %r" % _after["GSB-S13A"].get("karuhun_countdown_min"))
check("S13 poll asli: sisa 5s -> countdown 1 (floor, bukan 0)",
      _after["GSB-S13B"].get("karuhun_countdown_min") == 1,
      "got %r" % _after["GSB-S13B"].get("karuhun_countdown_min"))
check("S13 poll asli: sisa 900s -> countdown 15",
      _after["GSB-S13C"].get("karuhun_countdown_min") == 15,
      "got %r" % _after["GSB-S13C"].get("karuhun_countdown_min"))

# ---------- T3: delivery-parked orders must NOT be re-fulfilled ----------
b._save_json(b.ORDERS_FILE, [{"order_id": "GSB-DP1", "status": "awaiting_admin",
                              "buyer_chat_id": 1, "auto_paid": True,
                              "delivery_parked": True, "accounts": [{"email": "a@b.c"}]}])
while not b._FULFILL_QUEUE.empty():
    b._FULFILL_QUEUE.get_nowait()
check("T3 delivery-parked not queued", not b._queue_fulfill("GSB-DP1", "karuhun"))
check("T3 delivery-parked fulfill refused", not b.fulfill_paid_order("GSB-DP1", "karuhun"))

# ---------- S2: stock-out during confirm -> OTOMATIS JADI PRE-ORDER ----------
# (Pengaman Maintenance, Sendy 6 Des 2026 01:57 WIB — menggantikan
# aturan 2 Des 2026 23:09 yang mengkredit dompet). Order berbayar
# Regular yang stoknya habis saat diproses JANGAN dikredit; otomatis
# jadi Pre-Order (preorder_waiting + po_regular=True), uang pembeli
# tetap dipegang untuk antrean, pesan konversi terkirim 1x. Gagal
# NON-stok tetap dikredit seperti dulu (lihat S2B di bawah).
b.USER_BALANCES_FILE = os.path.join(tmpdir, "balances3.json")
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
      "created_at": int(time.time()), "accounts": [], "paid_source": "karuhun",
      "new_order_notified": True}
b._save_json(b.ORDERS_FILE, [_o])
b._fulfill_paid_order_inner("GSB-S2", "karuhun")
_o2 = b.find_order(b.load_orders(), "GSB-S2")
check("S2 stock-out -> otomatis jadi Pre-Order, TANPA kredit, no 'ditahan'",
      _o2.get("status") == "preorder_waiting"
      and _o2.get("po_regular") is True
      and b.get_user_balance(123) == 0
      and sum("otomatis jadi Pre-Order" in t for _, t in sent) == 1
      and not any("ditahan" in t for _, t in sent),
      "got %s bal=%s sent=%r" % (_o2.get("status"), b.get_user_balance(123), sent))
# ---------- S2C-S2F: analisa harian 25 Des 2026 ----------
# Katalog asli: stok 0 = available False, Regular 3/7 Hari bisa
# hilang dari katalog. Order Regular berbayar pada keadaan itu
# wajib jadi PO (bukan kredit dompet seperti kejadian 24 Des
# 13:22 WIB); produk non-PO tetap dikredit; sapuan PO tidak
# mengantrekan produk available False.
check("S2F api_error internal stok habis dikenali",
      b._is_mm_out_of_stock("", "stok GSuite Regular 1 Hari habis")
      and not b._is_mm_out_of_stock(
          "", "insufficient_balance stok habis"))
b.get_products = lambda force=False: [{"id": "regular_1d", "name": "Regular 1 Hari",
                                        "stock": 0, "raw_stock": 0, "available": False,
                                        "price_per_account": 150}]
_o = {"order_id": "GSB-S2C", "status": "awaiting_admin", "buyer_chat_id": 125,
      "buyer_username": "u", "product": "regular_1d", "product_name": "Regular 1 Hari",
      "quantity": 10, "modal_total": 1500, "manual_total": 2400, "sell_total": 2400,
      "created_at": int(time.time()), "accounts": [], "paid_source": "karuhun",
      "new_order_notified": True, "auto_paid": True}
b._save_json(b.ORDERS_FILE, [_o])
sent = []
b._fulfill_paid_order_inner("GSB-S2C", "karuhun")
_o2 = b.find_order(b.load_orders(), "GSB-S2C")
check("S2C available False stok 0 -> PO, tanpa kredit",
      _o2.get("status") == "preorder_waiting" and _o2.get("po_regular") is True
      and b.get_user_balance(125) == 0,
      "got %s bal=%s" % (_o2.get("status"), b.get_user_balance(125)))
b.get_products = lambda force=False: [{"id": "regular_1d", "name": "Regular 1 Hari",
                                        "stock": 100, "raw_stock": 100, "available": True,
                                        "price_per_account": 150}]
_o = {"order_id": "GSB-S2D", "status": "awaiting_admin", "buyer_chat_id": 126,
      "buyer_username": "u", "product": "regular_3d", "product_name": "Regular 3 Hari",
      "quantity": 10, "modal_total": 3500, "manual_total": 5600, "sell_total": 5600,
      "created_at": int(time.time()), "accounts": [], "paid_source": "karuhun",
      "new_order_notified": True, "auto_paid": True}
b._save_json(b.ORDERS_FILE, [_o])
b._fulfill_paid_order_inner("GSB-S2D", "karuhun")
_o2 = b.find_order(b.load_orders(), "GSB-S2D")
check("S2D produk hilang dari katalog -> PO, tanpa kredit",
      _o2.get("status") == "preorder_waiting" and _o2.get("po_regular") is True
      and b.get_user_balance(126) == 0,
      "got %s bal=%s" % (_o2.get("status"), b.get_user_balance(126)))
b.get_products = lambda force=False: [{"id": "hotmail", "name": "Hotmail/Outlook",
                                        "stock": 0, "raw_stock": 0, "available": False,
                                        "price_per_account": 800}]
_o = {"order_id": "GSB-S2E", "status": "awaiting_admin", "buyer_chat_id": 127,
      "buyer_username": "u", "product": "hotmail", "product_name": "Hotmail/Outlook",
      "quantity": 10, "modal_total": 1500, "manual_total": 2400, "sell_total": 2400,
      "created_at": int(time.time()), "accounts": [], "paid_source": "karuhun",
      "new_order_notified": True, "auto_paid": True}
b._save_json(b.ORDERS_FILE, [_o])
b._fulfill_paid_order_inner("GSB-S2E", "karuhun")
_o2 = b.find_order(b.load_orders(), "GSB-S2E")
check("S2E non-PO stok habis tetap dikredit dompet",
      _o2.get("status") == "refunded" and b.get_user_balance(127) > 0,
      "got %s bal=%s" % (_o2.get("status"), b.get_user_balance(127)))
b.get_products = lambda force=False: [{"id": "regular_1d", "name": "Regular 1 Hari",
                                        "stock": 100, "raw_stock": 100, "available": False,
                                        "price_per_account": 150}]
_o = {"order_id": "GSB-S2F", "status": "preorder_waiting", "buyer_chat_id": 128,
      "buyer_username": "u", "product": "regular_1d", "product_name": "Regular 1 Hari",
      "quantity": 10, "modal_total": 1500, "manual_total": 2400, "sell_total": 2400,
      "created_at": int(time.time()), "accounts": [], "paid_source": "karuhun",
      "po_regular": True, "is_po": True, "domain": "otomatis", "tipe": "otomatis",
      "tipe_selected": "otomatis", "new_order_notified": True, "auto_paid": True}
b._save_json(b.ORDERS_FILE, [_o])
b.po_regular_resume_once()
_o2 = b.find_order(b.load_orders(), "GSB-S2F")
check("S2F sapuan PO lewati available False (tidak berputar)",
      _o2.get("status") == "preorder_waiting",
      "got %s" % _o2.get("status"))
# Stok kembali, order BARU (order lama sudah refunded): mm_create gagal
# 5xx -> status belum jelas -> tetap failed_api, TIDAK dikredit,
# pembeli dikabari bot sedang mengecek statusnya.
b.get_products = lambda force=False: [{"id": "regular_1d", "name": "Regular 1 Hari",
                                        "stock": 100, "raw_stock": 100, "available": True,
                                        "price_per_account": 150}]
b.mm_create_order = lambda *a, **k: {"ok": False, "json": {"error": {"code": "http_524", "message": ""}}}
_o2b = {"order_id": "GSB-S2B", "status": "awaiting_admin", "buyer_chat_id": 124,
        "buyer_username": "u2", "product": "regular_1d", "product_name": "Regular 1 Hari",
        "quantity": 10, "modal_total": 1500, "manual_total": 2005, "karuhun_amount": 2010,
        "sell_total": 2000, "created_at": int(time.time()), "accounts": [],
        "paid_source": "karuhun", "new_order_notified": True, "auto_paid": True}
b._save_json(b.ORDERS_FILE, [_o2b])
sent = []
b.send_message = lambda cid, text, reply_markup=None, parse_mode=None: sent.append((cid, text)) or {"ok": True}
b._fulfill_paid_order_inner("GSB-S2B", "karuhun")
_o3 = b.find_order(b.load_orders(), "GSB-S2B")
check("S2 stock back + mm_create 5xx -> failed_api, no credit, 'dicek'",
      _o3.get("status") == "failed_api"
      and b.get_user_balance(124) == 0
      and any("mengecek statusnya" in t for _, t in sent),
      "got %s bal=%s" % (_o3.get("status"), b.get_user_balance(124)))

# ---------- Cancel failed_api (race): no banned 'hubungi admin' wording ----------
# Jalur ini hanya tercapai saat status order berubah jadi failed_api di
# antara cek awal dan muat ulang fresh (balapan dengan sapuan). Pesan ke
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
b._karuhun_check_any_paid = lambda order, timeout=10: ("unpaid", None, None)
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
# Untung bersih harian (3 Des 2026, permintaan Sendy): pemasukan - modal.
_txt_u = b.build_daily_summary_text(3, 12630, "2 Des", 1000000, _prods, 9000)
check("F4 untung bersih tampil (12630-9000=3630)",
      "untung bersih Rp3.630" in _txt_u, "got %r" % _txt_u)
check("F4 tanpa modal -> teks lama tanpa untung bersih",
      "untung bersih" not in _txt, "got %r" % _txt)
# send_daily_summary ujung-ke-ujung (stub data + Telegram).
# "Sekarang" = 3 Des 08:00 WIB -> kemarin = 2 Des WIB
# (2 Des 00:00..24:00 WIB = 1 Des 17:00 UTC .. 2 Des 17:00 UTC).
_now_sum = calendar.timegm((2026, 12, 3, 1, 0, 0))  # 3 Des 08:00 WIB
b.ORDERS_FILE = os.path.join(tmpdir, "orders_sum.json")
_o_y = {"order_id": "GSB-Y1", "status": "done", "buyer_chat_id": 1,
        "created_at": calendar.timegm((2026, 12, 2, 3, 0, 0)),  # 2 Des 10:00 WIB
        "pay_total": 4210, "karuhun_amount": 4211, "modal_total": 3000}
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
check("F4 hanya order done kemarin dihitung (1 order, Rp4.211)",
      "1 order selesai" in _msg and "Rp4.211" in _msg, "got %r" % _msg)
check("F4 untung bersih di summary (4211-3000=1211)",
      "untung bersih Rp1.211" in _msg, "got %r" % _msg)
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
check("F4 0 order -> untung bersih Rp0",
      "untung bersih Rp0" in sent_s[0][1], "sent=%s" % [t for _, t in sent_s])

# ---------- REVIEW 2 Des 2026: 8 perbaikan (R1-R8) ----------
_tmpdir2 = tempfile.mkdtemp()
_now_r = calendar.timegm((2026, 12, 2, 5, 0, 0))  # 2 Des 2026 12:00 WIB

# R1: batal otomatis order yang ditinggal (2 jam).
b.ORDERS_FILE = os.path.join(_tmpdir2, "orders_r1.json")
_r1 = [
    {"order_id": "GSB-R1A", "status": "awaiting_payment_choice", "buyer_chat_id": 111,
     "created_at": _now_r - 3 * 3600},
    {"order_id": "GSB-R1B", "status": "awaiting_payment_choice", "buyer_chat_id": 222,
     "created_at": _now_r - 30 * 60},
    {"order_id": "GSB-R1C", "status": "awaiting_proof", "buyer_chat_id": 333,
     "created_at": _now_r - 5 * 3600},
    {"order_id": "GSB-R1D", "status": "awaiting_karuhun", "buyer_chat_id": 444,
     "created_at": _now_r - 3 * 3600, "karuhun_created_at": _now_r - 3 * 3600},
    {"order_id": "GSB-R1E", "status": "done", "buyer_chat_id": 555,
     "created_at": _now_r - 10 * 3600},
]
b._save_json(b.ORDERS_FILE, _r1)
sent_r1 = []
b.send_message = lambda cid, text, reply_markup=None, parse_mode=None: sent_r1.append((cid, text)) or {"ok": True}
check("R1 sapuan batalkan 2 order basi", b.stale_order_sweep_once(now=_now_r) == 2)
_after = {o["order_id"]: o for o in b.load_orders()}
check("R1 awaiting_payment_choice 3 jam -> cancelled",
      _after["GSB-R1A"]["status"] == "cancelled" and _after["GSB-R1A"].get("cancelled_at") == _now_r)
check("R1 awaiting_proof 5 jam -> cancelled",
      _after["GSB-R1C"]["status"] == "cancelled")
check("R1 order 30 menit tidak disentuh",
      _after["GSB-R1B"]["status"] == "awaiting_payment_choice")
check("R1 awaiting_karuhun tidak disentuh",
      _after["GSB-R1D"]["status"] == "awaiting_karuhun")
check("R1 done tidak disentuh", _after["GSB-R1E"]["status"] == "done")
check("R1 pembeli dikabari 2x",
      len(sent_r1) == 2 and all("dibatalkan otomatis" in t for _, t in sent_r1)
      and all("bisa order lagi" in t for _, t in sent_r1),
      "sent=%s" % sent_r1)
check("R1 sapuan kedua 0 (idempotent)", b.stale_order_sweep_once(now=_now_r) == 0)

# R2: pengingat QRIS Karuhun sekali (10 menit setelah dibuat).
b.ORDERS_FILE = os.path.join(_tmpdir2, "orders_r2.json")
_r2 = [
    {"order_id": "GSB-R2A", "status": "awaiting_karuhun", "buyer_chat_id": 111,
     "created_at": _now_r - 660, "karuhun_created_at": _now_r - 660},
    {"order_id": "GSB-R2B", "status": "awaiting_karuhun", "buyer_chat_id": 222,
     "created_at": _now_r - 300, "karuhun_created_at": _now_r - 300},
    {"order_id": "GSB-R2C", "status": "expired_karuhun", "buyer_chat_id": 333,
     "created_at": _now_r - 660, "karuhun_created_at": _now_r - 660},
    {"order_id": "GSB-R2D", "status": "awaiting_karuhun", "buyer_chat_id": 444,
     "created_at": _now_r - 660, "karuhun_created_at": _now_r - 660,
     "karuhun_reminded": True},
]
b._save_json(b.ORDERS_FILE, _r2)
sent_r2 = []
b.send_message = lambda cid, text, reply_markup=None, parse_mode=None: sent_r2.append((cid, text)) or {"ok": True}
check("R2 pengingat dikirim 1x", b.karuhun_reminder_once(now=_now_r) == 1)
_after2 = {o["order_id"]: o for o in b.load_orders()}
check("R2 order 11 menit ditandai reminded",
      _after2["GSB-R2A"].get("karuhun_reminded") is True)
check("R2 order 5 menit belum diingatkan",
      not _after2["GSB-R2B"].get("karuhun_reminded"))
check("R2 isi pengingat menyebut 5 menit",
      len(sent_r2) == 1 and sent_r2[0][0] == 111 and "5 menit" in sent_r2[0][1],
      "sent=%s" % sent_r2)
check("R2 pengingat kedua 0 (sekali saja)", b.karuhun_reminder_once(now=_now_r) == 0)

# R3: Beli Lagi (parameter ulangi order).
_r3 = {"order_id": "GSB-R3A", "status": "done", "buyer_chat_id": 111,
       "product": "regular_3d", "quantity": 50, "tipe": "acak"}
check("R3 reorder regular 3d 50 acak",
      b._reorder_params(111, _r3) == {"product": "regular_3d", "quantity": 50,
                                      "dur": "3", "tipe": "acak"})
check("R3 reorder hotmail 200",
      b._reorder_params(111, {"buyer_chat_id": 111, "product": "hotmail",
                              "quantity": 200}) == {"product": "hotmail", "quantity": 200,
                                                    "dur": None, "tipe": "urut"})
check("R3 bukan pemilik -> None",
      b._reorder_params(999, _r3) is None)
check("R3 YouTube B tidak bisa diulang",
      b._reorder_params(111, {"buyer_chat_id": 111, "product": "youtube_b_35d",
                              "quantity": 20}) is None)
check("R3 jumlah di bawah minimum -> None",
      b._reorder_params(111, {"buyer_chat_id": 111, "product": "regular_1d",
                              "quantity": 5}) is None)

# R4: ganti provider Karuhun dari /admin (tanpa .env / restart).
b.KARUHUN_PROVIDER_FILE = os.path.join(_tmpdir2, "karuhun_provider.json")
check("R4 default = nilai .env kalau file belum ada",
      b.get_karuhun_provider() == b.KARUHUN_PROVIDER)
check("R4 set ke DANA berhasil", b.set_karuhun_provider("custom:dana-1") is True)
check("R4 get sesudah set = DANA",
      b.get_karuhun_provider() == "custom:dana-1")
check("R4 set selector tidak dikenal ditolak",
      b.set_karuhun_provider("gopay:aneh") is False)
check("R4 get tetap DANA sesudah set gagal",
      b.get_karuhun_provider() == "custom:dana-1")
check("R4 set balik ke ShopeePay", b.set_karuhun_provider("shopee:shopee-1") is True)
check("R4 get sesudah balik = ShopeePay",
      b.get_karuhun_provider() == "shopee:shopee-1")

# R5: janji garansi dihapus dari layar Hotmail.
b.get_products = lambda force=False: [
    {"id": "hotmail", "stock": 275, "raw_stock": 275, "available": True,
     "price_per_account": 800, "name": "Hotmail/Outlook"}]
check("R5 ringkasan Hotmail tanpa kata garansi",
      "Garansi" not in b.hotmail_summary_text(111, 200)
      and "garansi" not in b.hotmail_summary_text(111, 200),
      "got %r" % b.hotmail_summary_text(111, 200))
cap_r5 = []
b.edit_nav = lambda cid, message, text, reply_markup=None, parse_mode=None, **kw: cap_r5.append(text)
b.show_hotmail_intro(111)
check("R5 intro Hotmail tanpa kata garansi",
      cap_r5 and "Garansi" not in cap_r5[0] and "garansi" not in cap_r5[0],
      "got %r" % (cap_r5[0] if cap_r5 else ""))

# R6: pesan HABIS panjang DIHAPUS (Sendy 6 Des 2026) — _other_available_text
# sudah tidak ada. Penggantinya: produk habis -> Pre-Order, bukan
# saran produk lain. Fungsi lama dihapus, popup maintenance + tombol
# PO yang dipakai.
# (Fixture _r6 dipertahankan karena dipakai R7 di bawah sebagai data
# order, bukan untuk fungsi yang sudah dihapus.)
_r6 = [{"id": "regular_1d", "stock": 917, "raw_stock": 917, "available": True,
        "price_per_account": 150, "name": "Regular 1 Hari"},
       {"id": "regular_3d", "stock": 0, "raw_stock": 0, "available": True,
        "price_per_account": 350, "name": "Regular 3 Hari"},
       {"id": "regular_7d", "stock": 0, "raw_stock": 0, "available": True,
        "price_per_account": 550, "name": "Regular 7 Hari"},
       {"id": "hotmail", "stock": 275, "raw_stock": 275, "available": True,
        "price_per_account": 800, "name": "Hotmail"}]
check("R6 _other_available_text sudah dihapus",
      not hasattr(b, "_other_available_text"))
check("R6 _stock_out_message sudah dihapus",
      not hasattr(b, "_stock_out_message"))
check("R6 baris Habis di menu menawarkan Pre-Order",
      b.PO_MENU_SUFFIX == " (bisa Pre-Order)")
check("R6 catatan PO tidak menyarankan produk/durasi lain",
      "1 Hari" not in b.PO_SUMMARY_NOTE
      and "3 Hari" not in b.PO_SUMMARY_NOTE
      and "7 Hari" not in b.PO_SUMMARY_NOTE
      and "Hotmail" not in b.PO_SUMMARY_NOTE)

# R7: laporan mingguan & bulanan.
# Senin 7 Des 2026 08:00 WIB = 7 Des 01:00 UTC. Minggu lalu 30 Nov-6 Des.
_now_mon = calendar.timegm((2026, 12, 7, 1, 0, 0))
_ws, _we = b._last_week_bounds(_now_mon)
check("R7 batas minggu lalu benar",
      _ws == calendar.timegm((2026, 11, 29, 17, 0, 0))
      and _we == calendar.timegm((2026, 12, 6, 17, 0, 0)),
      "got %s..%s" % (_ws, _we))
check("R7 label minggu '30 Nov-6 Des'",
      b._week_label(_ws, _we) == "30 Nov-6 Des", "got %r" % b._week_label(_ws, _we))
# Kam 3 Des 2026 08:00 WIB = 3 Des 01:00 UTC. Bulan lalu = November 2026.
_now_dec3 = calendar.timegm((2026, 12, 3, 1, 0, 0))
_ms, _me = b._last_month_bounds(_now_dec3)
check("R7 batas bulan lalu benar",
      _ms == calendar.timegm((2026, 10, 31, 17, 0, 0))
      and _me == calendar.timegm((2026, 11, 30, 17, 0, 0)),
      "got %s..%s" % (_ms, _me))
check("R7 label bulan 'November 2026'",
      b._month_label(_ms) == "November 2026", "got %r" % b._month_label(_ms))
# Statistik periode: hanya done dalam rentang, untung = pemasukan - modal.
_r7_orders = [
    {"order_id": "GSB-W1", "status": "done", "buyer_chat_id": 1,
     "created_at": calendar.timegm((2026, 12, 2, 3, 0, 0)),  # 2 Des 10:00 WIB
     "pay_total": 4210, "modal_total": 3000},
    {"order_id": "GSB-W2", "status": "done", "buyer_chat_id": 2,
     "created_at": calendar.timegm((2026, 12, 7, 3, 0, 0)),  # 7 Des 10:00 WIB (di luar minggu lalu)
     "pay_total": 2105, "modal_total": 1500},
    {"order_id": "GSB-W3", "status": "cancelled", "buyer_chat_id": 3,
     "created_at": calendar.timegm((2026, 12, 2, 3, 0, 0)),
     "pay_total": 4210, "modal_total": 3000},
]
check("R7 statistik periode (1 done, Rp4.210, modal Rp3.000)",
      b._period_done_stats(_r7_orders, _ws, _we) == (1, 4210, 3000),
      "got %s" % (b._period_done_stats(_r7_orders, _ws, _we),))
_txt7 = b.build_period_summary_text(1, 4210, 3000, "minggu lalu (30 Nov-6 Des)", 76000, _r6)
check("R7 teks berisi jumlah + pemasukan + untung",
      "1 order selesai" in _txt7 and "Rp4.210" in _txt7 and "Rp1.210" in _txt7,
      "got %r" % _txt7)
# Ujung-ke-ujung mingguan + bulanan (stub Telegram + data).
b.ORDERS_FILE = os.path.join(_tmpdir2, "orders_r7.json")
_r7m = [
    {"order_id": "GSB-M1", "status": "done", "buyer_chat_id": 1,
     "created_at": calendar.timegm((2026, 11, 15, 3, 0, 0)),  # 15 Nov 10:00 WIB
     "pay_total": 2105, "modal_total": 1500},
    {"order_id": "GSB-M2", "status": "done", "buyer_chat_id": 2,
     "created_at": calendar.timegm((2026, 12, 2, 3, 0, 0)),  # 2 Des, di luar Nov
     "pay_total": 4210, "modal_total": 3000},
]
b._save_json(b.ORDERS_FILE, _r7_orders)
sent_r7 = []
b.send_message = lambda cid, text, reply_markup=None, parse_mode=None: sent_r7.append((cid, text)) or {"ok": True}
b.refresh_balance_snapshot = lambda: 76000
b.get_products = lambda force=False: _r6
b.send_weekly_summary(now=_now_mon)
check("R7 mingguan terkirim (1 order, Rp4.210, untung Rp1.210)",
      len(sent_r7) == 1 and "1 order selesai" in sent_r7[0][1]
      and "Rp4.210" in sent_r7[0][1] and "Rp1.210" in sent_r7[0][1]
      and "minggu lalu (30 Nov-6 Des)" in sent_r7[0][1], "sent=%s" % sent_r7)
sent_r7.clear()
b._save_json(b.ORDERS_FILE, _r7m)
b.send_monthly_summary(now=_now_dec3)
check("R7 bulanan terkirim (1 order Nov, Rp2.105, untung Rp605)",
      len(sent_r7) == 1 and "1 order selesai" in sent_r7[0][1]
      and "Rp2.105" in sent_r7[0][1] and "Rp605" in sent_r7[0][1]
      and "bulan lalu (November 2026)" in sent_r7[0][1], "sent=%s" % sent_r7)
# Penanda anti-duplikat: Senin 07:30 kirim sekali, ulangi -> tidak kirim.
b.PERIOD_REPORT_FILE = os.path.join(_tmpdir2, "period_sent.json")
sent_r7.clear()
_now_mon0730 = calendar.timegm((2026, 12, 7, 0, 30, 0))  # Senin 07:30 WIB
check("R7 Senin 07:30 -> kirim mingguan",
      b.periodic_report_check(now=_now_mon0730) == ["weekly"], "sent=%s" % sent_r7)
check("R7 cek ulang hari yang sama -> tidak kirim lagi",
      b.periodic_report_check(now=_now_mon0730) == [])
_now_tue = calendar.timegm((2026, 12, 1, 1, 0, 0))  # Sel 1 Des 08:00 WIB
sent_r7.clear()
check("R7 tanggal 1 -> kirim bulanan saja",
      b.periodic_report_check(now=_now_tue) == ["monthly"], "sent=%s" % sent_r7)
b.PERIOD_REPORT_FILE = os.path.join(_tmpdir2, "period_sent2.json")
check("R7 sebelum 07:00 -> tidak kirim",
      b.periodic_report_check(now=calendar.timegm((2026, 12, 7, 23, 0, 0))) == [])  # Senin 06:00 WIB

# R8: panduan singkat saat akun dikirim.
check("R8 teks panduan berisi cara pakai + Gmail",
      "Cara pakai" in b.DELIVERY_GUIDE_TEXT
      and "Gmail tidak bisa kirim/terima email" in b.DELIVERY_GUIDE_TEXT)
b.ORDERS_FILE = os.path.join(_tmpdir2, "orders_r8.json")
_o8 = {"order_id": "GSB-D1", "buyer_chat_id": 111, "product": "regular_1d",
       "quantity": 2, "accounts": ["a1@x.com:pass1", "a2@x.com:pass2"],
       "accounts_created": 2, "domain": "gommeil.com", "nama": "Test",
       "password": "pw123", "tipe": "urut", "created_at": _now_r,
       "expires_at": None}
b._save_json(b.ORDERS_FILE, [_o8])
sent_r8 = []
b.send_message = lambda cid, text, reply_markup=None, parse_mode=None: sent_r8.append((cid, text, reply_markup)) or {"ok": True}
b.send_document = lambda cid, path, caption=None: {"ok": True}
check("R8 kirim akun berhasil", b.deliver_accounts(dict(_o8)) is True)
# 4 Des 2026: pesan tawaran 7 Hari dikirim sesudah panduan (Sendy
# 07:51 WIB); panduan + tombol Beli Lagi kini pesan kedua terakhir.
_guide = sent_r8[-2] if len(sent_r8) >= 2 else ("", "", None)
_last = sent_r8[-1] if sent_r8 else ("", "", None)
check("R8 panduan cara pakai tetap terkirim sebelum tawaran 7 Hari",
      "Cara pakai" in _guide[1], "got %r" % (_guide[1][:120] if _guide[1] else ""))
check("R8 panduan punya tombol Beli Lagi",
      "reorder:GSB-D1" in json.dumps(_guide[2] or {}),
      "got %r" % (_guide[2],))
check("R8 pesan akhir adalah tawaran 7 Hari (sekali)",
      _last[1] == b.UPSELL_7D_AFTER_DELIVERY_TEXT,
      "got %r" % (_last[1][:120] if _last[1] else ""))

# ---------- R9: heartbeat tahan lompatan jam sistem (monotonic) ----------
# 2 Des 2026: jam RDP +7 jam lalu dibetulkan mundur; penjaga heartbeat
# berbasis time.time() menekan tulisan berjam-jam (now - _last_hb < 0)
# sehingga heartbeat tampak basi padahal bot hidup. Interval sekarang
# diukur monotonic (kebal lompatan jam dinding).
_tmpdir9 = tempfile.mkdtemp()
b.HEARTBEAT_FILE = os.path.join(_tmpdir9, "heartbeat.json")
b._last_hb[0] = 0.0
b.write_heartbeat()
_hb1 = json.load(open(b.HEARTBEAT_FILE))
check("R9 heartbeat pertama tertulis",
      _hb1.get("pid") == os.getpid() and abs(_hb1["ts"] - int(time.time())) <= 5,
      "got %r" % (_hb1,))
b.write_heartbeat()
_hb1b = json.load(open(b.HEARTBEAT_FILE))
check("R9 heartbeat kedua segera ditahan (interval < 10 dtk)",
      _hb1b["ts"] == _hb1["ts"])
b._last_hb[0] = time.monotonic() - 11
_orig_time = time.time
try:
    time.time = lambda: _orig_time() - 7 * 3600
    b.write_heartbeat()
finally:
    time.time = _orig_time
_hb2 = json.load(open(b.HEARTBEAT_FILE))
check("R9 heartbeat tetap jalan setelah jam lompat mundur 7 jam",
      _hb2["ts"] != _hb1["ts"] and _hb2["ts"] <= int(_orig_time()) - 7 * 3600 + 5,
      "got ts=%r (hb1 ts=%r)" % (_hb2.get("ts"), _hb1.get("ts")))

# ---------- ANALISA HARIAN 4 Des 2026: batas stok belajar tahan fluktuasi katalog ----------
# Insiden 00:22-01:28 WIB: MM bilang "tersedia 9" (katalog 27), 4 order
# berbayar gagal berurutan. Penyebab laten: _ceiling_fresh menghapus
# batas kalau katalog naik 1 angka saja (27 -> 28), padahal itu
# fluktuasi biasa, bukan restock. Batas baru basi kalau katalog naik
# LEBIH dari max(n, 10) di atas base.
_TMP_CEIL2 = "/tmp/test_remaining_ceiling.json"
if os.path.exists(_TMP_CEIL2):
    os.remove(_TMP_CEIL2)
_ORIG_CEIL2 = b.STOCK_CEILING_FILE
b.STOCK_CEILING_FILE = _TMP_CEIL2
b._STOCK_CEILING_CACHE["at"] = 0


def _ceil_prod(raw):
    return {"id": "regular_1d", "raw_stock": raw, "stock": raw,
            "price_per_account": 150, "min_quantity": 10}


# D1: batas 9 (base 27) bertahan saat katalog tetap 27.
b.record_stock_ceiling("regular_1d", 9, "acak", catalog_stock=27)
check("D1 ceiling 9 bertahan saat katalog tetap 27",
      b.effective_stock(_ceil_prod(27), None, "acak") == 9)
# D2: batas bertahan saat katalog naik 1 angka (27 -> 28, fluktuasi).
check("D2 ceiling 9 bertahan saat katalog naik 1 (27->28)",
      b.effective_stock(_ceil_prod(28), None, "acak") == 9)
# D3: batas bertahan saat katalog naik 10 angka (27 -> 37).
check("D3 ceiling 9 bertahan saat katalog naik 10 (27->37)",
      b.effective_stock(_ceil_prod(37), None, "acak") == 9)
# D4 (ATURAN BARU Sendy 5 Des 2026 05:18 WIB): batas TIDAK lagi basi
# saat katalog naik (27 -> 38) — katalog itu noise, bukan bukti restock.
check("D4 ceiling 9 bertahan saat katalog naik 11 (27->38)",
      b.effective_stock(_ceil_prod(38), None, "acak") == 9)
# D5: restock besar sekalipun (27 -> 5596) tidak membebaskan batas;
# hanya kedaluwarsa 12 jam atau order sukses yang menghapusnya.
b.record_stock_ceiling("regular_1d", 9, "acak", catalog_stock=27)
check("D5 ceiling 9 bertahan saat katalog naik besar (27->5596)",
      b.effective_stock(_ceil_prod(5596), None, "acak") == 9)
# D6: gerbang efektif: qty 10 tertahan saat batas 9 bertahan (katalog 28).
b.record_stock_ceiling("regular_1d", 9, "acak", catalog_stock=27)
check("D6 gerbang menahan qty 10 saat batas 9 bertahan (katalog 28)",
      b.effective_stock(_ceil_prod(28), None, "acak") < 10)
# D7: entri tanpa base tetap berlaku walau katalog naik.
b._save_stock_ceiling({"regular_1d:acak": {"n": 9, "at": int(time.time())}})
check("D7 ceiling tanpa base tetap berlaku saat katalog naik",
      b.effective_stock(_ceil_prod(9999), None, "acak") == 9)
b.STOCK_CEILING_FILE = _ORIG_CEIL2
b._STOCK_CEILING_CACHE["at"] = 0

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
