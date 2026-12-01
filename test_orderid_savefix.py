"""Logic tests for the order-ID + save-race root fix (Sendy, 2 Des 2026).
Mock-based, no RDP, no network, no Telegram. Run: python3 test_orderid_savefix.py

Covers:
  1. new_order_id: format GSB-TANGGAL-JAM-HEX_ACAK-KODE_UNIK_HARIAN,
     uniqueness, daily sequence increments, resets by recount.
  2. save_orders _v bump: a stale full-list save can no longer overwrite
     a fresher status (reproduces the 56B234 incident: pre-send save,
     post-send save to awaiting_karuhun, then a stale save from another
     thread must NOT revert it).
  3. gateway_payment_state: Karuhun check payload nests transactionId
     inside "transaction" (and inside "data"."transaction") — the txid
     must be found (56B234's karuhun_transaction_id was None).
  4. _ipaymu_buyer_identity: new format must use the HEX segment, not
     the daily sequence (001 repeats daily, not unique).
"""
import copy
import json
import os
import re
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


tmpdir = tempfile.mkdtemp()
b.ORDERS_FILE = os.path.join(tmpdir, "orders.json")
b.DAILY_CREATE_COUNT_FILE = os.path.join(tmpdir, "daily_create_count.json")

# ---------- 1. new_order_id ----------
pat = re.compile(r"^GSB-\d{8}-\d{6}-[0-9A-F]{4}_[0-9A-F]{4}-\d{3}$")
ids = [b.new_order_id() for _ in range(50)]
check("ID format GSB-TANGGAL-JAM-HEX_HEX-NNN",
      all(pat.match(x) for x in ids), "contoh: %s" % ids[0])
check("ID unik (50x)", len(set(ids)) == 50)
seqs = [int(x.rsplit("-", 1)[-1]) for x in ids]
check("ID kode unik naik berurutan", seqs == list(range(1, 51)),
      "got %s..%s" % (seqs[0], seqs[-1]))
check("ID ada jam (HHMMSS)", ids[0].split("-")[2] == b.wib_str("%H%M%S")
      or len(ids[0].split("-")[2]) == 6)
check("ID ada simbol _", "_" in ids[0].split("-")[3])

# ---------- 2. save race 56B234 ----------
b._save_json(b.ORDERS_FILE, [])
orders = []
oid = b.new_order_id()
order = {"order_id": oid, "status": "awaiting_payment_choice",
         "created_at": int(time.time()), "buyer_chat_id": 123,
         "product_id": "regular_1d", "quantity": 10}
orders.append(order)
b.save_orders(orders)
check("save pertama: _v=1", b.load_orders()[0].get("_v") == 1)

# Thread B memuat daftar (salinan basi, status masih awaiting_payment_choice)
stale = copy.deepcopy(b.load_orders())

# Thread A (show_karuhun_qris): simpan pra-kirim (token) lalu pasca-kirim (status)
orders[0]["karuhun_token"] = "tok123"
orders[0]["karuhun_amount"] = 2107
b.save_orders(orders)
check("pra-kirim: _v naik", b.load_orders()[0].get("_v") == 2)
orders[0]["status"] = "awaiting_karuhun"
orders[0]["karuhun_countdown_min"] = 15
b.save_orders(orders)
check("pasca-kirim: status awaiting_karuhun",
      b.load_orders()[0].get("status") == "awaiting_karuhun")

# Thread B menyimpan salinan basinya SETELAH Thread A selesai -> harus ditolak
b.save_orders(stale)
disk = b.load_orders()
check("RACE 56B234: simpanan basi tidak menimpa status baru",
      disk[0].get("status") == "awaiting_karuhun",
      "got status=%s" % disk[0].get("status"))
check("RACE 56B234: token bertahan",
      disk[0].get("karuhun_token") == "tok123")

# Thread B menyimpan DI ANTARA pra-kirim dan pasca-kirim -> juga harus ditolak
b._save_json(b.ORDERS_FILE, [])
orders2 = []
o2 = {"order_id": b.new_order_id(), "status": "awaiting_payment_choice",
      "created_at": int(time.time()), "buyer_chat_id": 456}
orders2.append(o2)
b.save_orders(orders2)
stale2 = copy.deepcopy(b.load_orders())
orders2[0]["karuhun_token"] = "tokABC"
b.save_orders(orders2)  # pra-kirim
b.save_orders(stale2)   # basi masuk di tengah
orders2[0]["status"] = "awaiting_karuhun"
b.save_orders(orders2)  # pasca-kirim
disk2 = b.load_orders()
check("RACE tengah: status baru tetap menang",
      disk2[0].get("status") == "awaiting_karuhun",
      "got status=%s" % disk2[0].get("status"))
check("RACE tengah: token bertahan",
      disk2[0].get("karuhun_token") == "tokABC")

# Dua order: Thread B ubah order lain, Thread A ubah order pertama — keduanya bertahan
b._save_json(b.ORDERS_FILE, [])
oa = {"order_id": b.new_order_id(), "status": "awaiting_payment_choice",
      "created_at": int(time.time())}
ob = {"order_id": b.new_order_id(), "status": "awaiting_payment_choice",
      "created_at": int(time.time())}
both = [oa, ob]
b.save_orders(both)
stale_b = copy.deepcopy(b.load_orders())
both[0]["status"] = "awaiting_karuhun"
b.save_orders(both)
stale_b[1]["status"] = "cancelled"
b.save_orders(stale_b)
disk3 = {o["order_id"]: o for o in b.load_orders()}
check("RACE dua order: perubahan A bertahan",
      disk3[oa["order_id"]].get("status") == "awaiting_karuhun")
check("RACE dua order: perubahan B bertahan",
      disk3[ob["order_id"]].get("status") == "cancelled")

# ---------- 3. gateway_payment_state: txid bersarang ----------
payload = {
    "success": True, "paid": True, "status": "success", "provider": "shopee",
    "data": {"token": "1835d2276803be47f95c7a9c1cfa6eef", "amount": 2107,
             "transaction": {"transactionId": "121675659829026350",
                             "amount": 2107, "status": "success",
                             "time": "2026-12-01 19:32:14", "issuer": "DANA"}},
    "transaction": {"transactionId": "121675659829026350", "amount": 2107,
                    "status": "success"},
}
state, txid = b.gateway_payment_state(payload)
check("txid bersarang ditemukan",
      state == "paid" and txid == "121675659829026350",
      "got state=%s txid=%s" % (state, txid))
state2, txid2 = b.gateway_payment_state(
    {"success": True, "data": {"transaction": {"transactionId": "TX9",
                                               "status": "success"}}})
check("txid hanya di data.transaction",
      state2 == "paid" and txid2 == "TX9", "got %s %s" % (state2, txid2))
state3, txid3 = b.gateway_payment_state(
    {"paid": False, "status": "pending"})
check("flat payload tetap jalan",
      state3 == "unpaid" and txid3 is None, "got %s %s" % (state3, txid3))

# ---------- 4. _ipaymu_buyer_identity ----------
email_new, _ = b._ipaymu_buyer_identity("GSB-20261202-024500-9F3A_7C1E-001")
check("iPaymu identity pakai HEX (bukan 001)",
      email_new == "buyer-9f3a7c1e@gmail.com", "got %s" % email_new)
email_old, _ = b._ipaymu_buyer_identity("GSB-20261201-D5E885")
check("iPaymu identity format lama tetap jalan",
      email_old == "buyer-d5e885@gmail.com", "got %s" % email_old)

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
