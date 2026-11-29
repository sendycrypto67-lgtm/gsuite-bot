#!/usr/bin/env python3
"""Diagnosis pembayaran crypto 2328 bot GSuite.

Dipakai sekali dari konsol Altare setelah Project ID + Payment API
Key 2328 masuk ke .env (dan proyek disetujui 2328). Mengetes rantai
lengkap: directions (apakah 4 jaringan Sendy aktif + minimal deposit),
exchange rates (apakah IDR ada + kursnya), balance, dan pembuatan satu
invoice H2H tes.

Membuat SATU invoice tes $1.00 USDT (order GSB-DIAG-xxx) yang TIDAK
dibayar dan kedaluwarsa sendiri dalam 1 jam. Tidak ada uang bergerak.

Cara pakai (di /root/gsuite-bot):
    python3 diag_2328.py
"""
import hmac
import hashlib
import json
import base64
import secrets

import gsuite_bot as b

ORDER_ID = "GSB-DIAG-%s" % secrets.token_hex(3).upper()


def main():
    print("2328_ENABLED:", b.PAY2328_ENABLED)
    if not b.PAY2328_ENABLED:
        print("KESIMPULAN: kunci 2328 belum ada di .env.")
        print("Isi 2328_PROJECT_ID dan 2328_API_KEY, lalu jalan lagi.")
        return

    # 0. Self-test signing: hitung manual, bandingkan dengan fungsi bot.
    body = {"order_id": ORDER_ID, "amount": "1.00"}
    raw = json.dumps(body, separators=(",", ":"), ensure_ascii=False).encode()
    expect = hmac.new(b.PAY2328_API_KEY.encode(),
                      base64.b64encode(raw), hashlib.sha256).hexdigest()
    got = b._2328_sign(body)
    print("0. Signing self-test:", "OK" if got == expect else "GAGAL")

    # 1. Directions: semua pasangan USDT/USDC/USDT0.
    dirs = b.pay2328_directions(force=True)
    print("1. Directions: %d pasangan" % len(dirs))
    wanted = {}
    for d in dirs:
        cur = str(d.get("currency") or "").upper()
        if cur not in ("USDT", "USDT0", "USDC"):
            continue
        print("   %s %s | deposit=%s | min=%s max=%s | fee=%s%%" % (
            cur, d.get("network_code") or d.get("network"),
            d.get("deposit_status"), d.get("min_deposit"),
            d.get("max_deposit"), d.get("deposit_fee_percent")))
    for key, cur, hint, label in b.CRYPTO_CHOICES:
        d, _ = b._pay2328_resolve_choice(key, dirs)
        if d:
            wanted[key] = d
            print("   [x] %s -> %s %s (min %s)" % (
                label, d.get("currency"), d.get("network_code"),
                d.get("min_deposit")))
        else:
            print("   [ ] %s -> TIDAK AKTIF / tidak ketemu" % label)

    # 2. Exchange rates: apakah IDR ada, berapa kursnya.
    rates = b.pay2328_rates(force=True)
    print("2. Exchange rates: tipe %s" % type(rates).__name__)
    if isinstance(rates, dict):
        keys = sorted(rates.keys())[:20]
        print("   kunci:", keys, ("..." if len(rates) > 20 else ""))
        print("   IDR ada:", "IDR" in rates or "idr" in rates)
    print("   Kurs Rp/USD (dipakai bot):", b.pay2328_idr_per_usd())

    # 3. Balance merchant.
    res = b._2328_request("GET", "/balance")
    bal = b._2328_result(res)
    print("3. Balance ok:", res.get("ok"))
    if isinstance(bal, list):
        for row in bal:
            print("   %s: %s (USD %s)" % (
                row.get("currency_code"), row.get("balance"),
                row.get("balance_usd")))
    elif not res.get("ok"):
        print("   error:", res.get("error"))

    # 4. Buat satu invoice tes $1 USDT di BSC (kalau arahnya aktif).
    if "usdt_bsc" not in wanted:
        print("4. Invoice tes DILEWATI: USDT BSC tidak aktif.")
        print("KESIMPULAN: cek directions di atas, pakai jaringan yang aktif.")
        return
    order = {"order_id": ORDER_ID, "product_name": "GSuite",
             "manual_total": 16500, "sell_total": 16500}
    created = b.pay2328_create_payment(order, "usdt_bsc")
    print("4. CREATE invoice tes ok:", created.get("ok"))
    if not created.get("ok"):
        print("   CREATE error:", created.get("error"))
        print("KESIMPULAN: pembuatan invoice crypto gagal di 2328.")
        return
    p = created["payment"]
    print("   uuid:", p.get("uuid"))
    print("   payer_amount:", p.get("payer_amount"), p.get("payer_currency"))
    print("   network:", p.get("network"))
    print("   address:", p.get("address"))
    print("   expires_at:", p.get("expires_at"))
    print("   status:", p.get("payment_status"))
    print("KESIMPULAN: invoice crypto jalan. Invoice tes ini tidak dibayar")
    print("dan kedaluwarsa sendiri dalam 1 jam.")


if __name__ == "__main__":
    main()
