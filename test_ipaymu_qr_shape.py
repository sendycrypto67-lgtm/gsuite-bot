"""Diagnostik bentuk QR iPaymu: buat satu pembayaran tes Rp2.000 (tidak
dibayar, kedaluwarsa 1 jam), lalu cetak BENTUK QrImage/QrString saja
(panjang + 30 karakter pertama + apakah URL/data-URI), TIDAK PERNAH
mencetak nilai lengkap. Dipakai untuk menentukan cara bot mengirim QR
yang bisa di-scan pembeli.
Jalankan di /root/gsuite-bot: python3 test_ipaymu_qr_shape.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b


def shape(label, v):
    if not v:
        print("    %s: KOSONG" % label)
        return
    s = str(v)
    print("    %s: len=%d | startswith http: %s | startswith data: %s | awal: %r"
          % (label, len(s), s.startswith("http"), s.startswith("data:"),
             s[:30]))


order = {"order_id": "GSB-20261129-9E4B1D", "buyer_username": "Budi Santoso",
         "buyer_email": "bagus@gmail.com", "buyer_phone": "08123123139",
         "product_name": "GSuite Regular 1 Hari", "quantity": 10,
         "sell_each": 200, "sell_total": 2000}
res = b.ipaymu_create_qris(order)
print("create_qris ok:", res.get("ok"), "| error:", res.get("error"))
if res.get("ok"):
    st, data = b._ipaymu_status(res.get("json"))
    print("status:", st)
    print("field QrImage ada:", "QrImage" in data, "| QrUrl ada:",
          "QrUrl" in data or "qrUrl" in data, "| QrString ada:",
          "QrString" in data)
    shape("QrImage", data.get("QrImage"))
    shape("QrString", data.get("QrString"))
    shape("QrUrl", data.get("QrUrl") or data.get("qrUrl"))
    print("TransactionId ada:", bool(data.get("TransactionId")))
print("SELESAI")
