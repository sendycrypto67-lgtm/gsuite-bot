"""Tes LIVE iPaymu dari server Altare (tanpa uang bergerak): cek saldo, buat
pembayaran tes Rp2.000 (tidak dibayar, kedaluwarsa 1 jam), cek status transaksi.
HANYA mencetak status + nama field, TIDAK PERNAH mencetak VA/key/nilai QR.
Jalankan di /root/gsuite-bot: python3 test_ipaymu_live.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

print("IPAYMU_ENABLED:", b.IPAYMU_ENABLED, "| production:", b.IPAYMU_PRODUCTION)

# 1) Cek saldo (membuktikan kredensial + signature + whitelist IP)
res = b.ipaymu_check_balance()
print("\n[1] check_balance ok:", res.get("ok"), "| error:", res.get("error"))
if res.get("ok"):
    st, data = b._ipaymu_status(res.get("json"))
    print("    status:", st, "| data keys:", sorted(data.keys()))
    print("    balance field present:", "Balance" in data or "balance" in data)

# 2) Buat pembayaran tes Rp2.000
order = {"order_id": "GSB-20261129-7F3A9C", "buyer_username": "Budi Santoso",
         "buyer_email": "bagus@gmail.com", "buyer_phone": "08123123139",
         "product_name": "GSuite Regular 1 Hari", "quantity": 10,
         "sell_each": 200, "sell_total": 2000}
res = b.ipaymu_create_qris(order)
print("\n[2] create_qris ok:", res.get("ok"), "| error:", res.get("error"))
trx = None
if res.get("ok"):
    st, data = b._ipaymu_status(res.get("json"))
    print("    status:", st, "| data keys:", sorted(data.keys()))
    trx, qr_url, qr_str, pay_url, expired = b.ipaymu_payment_fields(res.get("json"))
    print("    trx present:", bool(trx), "| QrUrl present:", bool(qr_url),
          "| QrString present:", bool(qr_str), "| pay Url present:", bool(pay_url),
          "| expired:", expired)
    if qr_url:
        p = b.ipaymu_download_qr(qr_url, "GSB-20261129-7F3A9C")
        print("    QR download:", "OK (%s bytes)" % len(open(p, "rb").read()) if p else "FAILED")
        if p:
            os.remove(p)

# 3) Cek status transaksi tes (harus belum dibayar)
if trx:
    res = b.ipaymu_check_transaction(trx)
    print("\n[3] check_transaction ok:", res.get("ok"), "| error:", res.get("error"))
    if res.get("ok"):
        st, data = b._ipaymu_status(res.get("json"))
        print("    status:", st, "| data keys:", sorted(data.keys()))
        print("    data Status value:", data.get("Status", data.get("status")))
        print("    is_paid:", b.ipaymu_is_paid(data))
print("\nLIVE TEST SELESAI")
