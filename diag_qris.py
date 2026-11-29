#!/usr/bin/env python3
"""Diagnosis QRIS dinamis bot GSuite.

Dipakai sekali dari konsol Altare saat QRIS dinamis gagal dan pembeli
jatuh ke QRIS statis. Mengetes rantai lengkap: create iPaymu, render QR
lokal (segno), dan download gambar QR dari iPaymu. Tiap langkah dicetak
hasilnya supaya penyebabnya kelihatan.

Membuat SATU pembayaran tes Rp2.048 (order GSB-DIAG-TEST) yang TIDAK
dibayar dan kedaluwarsa sendiri dalam 1 jam. Tidak ada uang bergerak.

Cara pakai (di /root/gsuite-bot):
    python3 diag_qris.py
"""
import secrets
import sys
import time

import gsuite_bot as b

ORDER = {
    # ID baru tiap jalan, supaya identitas pembeli yang diturunkan dari
    # order_id juga baru (identitas yang sama dipakai berulang ditolak
    # iPaymu 406 "Suspicious buyer").
    "order_id": "GSB-DIAG-%s" % secrets.token_hex(3).upper(),
    "pay_total": 2048,
    "sell_total": 2000,
    "product_name": "GSuite",
    "quantity": 10,
    "sell_each": 200,
    "buyer_username": "DiagTest",
}


def main():
    print("IPAYMU_ENABLED:", b.IPAYMU_ENABLED, "| production:", b.IPAYMU_PRODUCTION)
    try:
        import segno
        print("segno terpasang:", segno.__version__)
    except Exception as e:
        print("segno TIDAK terpasang:", e)

    r = b.ipaymu_create_qris(ORDER)
    print("1. CREATE ok:", r.get("ok"))
    if not r.get("ok"):
        print("   CREATE error:", r.get("error"))
        print("KESIMPULAN: pembuatan QRIS dinamis gagal di iPaymu.")
        return
    trx, url, qs, _purl, _exp = b.ipaymu_payment_fields(r.get("json") or {})
    print("   TransactionId:", trx)
    print("   QrImage url:", url)
    print("   QrString len:", len(qs or ""))

    local = b.ipaymu_qr_image_local(qs, ORDER["order_id"])
    print("2. QR lokal (segno):", local)
    dl = b.ipaymu_download_qr(url, ORDER["order_id"]) if url else None
    print("3. QR download:", dl)
    if local or dl:
        print("KESIMPULAN: create dan gambar QR jalan. Kalau pembeli tetap")
        print("dapat QRIS statis, masalahnya di pengiriman gambar ke Telegram.")
    else:
        print("KESIMPULAN: create jalan tapi gambar QR tidak bisa dibuat")
        print("maupun diunduh, jadi bot jatuh ke statis.")


if __name__ == "__main__":
    main()
