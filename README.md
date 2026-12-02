# Bot GSuite — @Bahangarapan_bot

Bot Telegram untuk pembelian akun GSuite otomatis. Stok dan harga
update real-time, akun langsung dikirim setelah pembayaran berhasil.

## Harga
- Regular 1 Hari: Rp200 per akun
- Regular 3 Hari: Rp470 per akun
- Regular 7 Hari: Rp800 per akun
- Hotmail/Outlook: Rp1.050 per akun

Jumlah pembelian Regular: 10 / 20 / 50 / 100 / 200 / 300 / 500 akun.
Jumlah pembelian Hotmail: 200 / 500 akun.

## Cara bayar
- QRIS otomatis: kode QRIS berlaku 15 menit, akun dibuat otomatis
  setelah pembayaran terkonfirmasi.
- Dompet Saldo: top up Rp10.000 / Rp20.000 / Rp50.000 / Rp100.000.
  Order bisa dibayar pakai saldo, dan kalau order gagal, uangnya
  langsung kembali ke dompet saldo.

## Fitur
- /start: katalog, stok, harga, dan statistik
- Order, History, Info, S&K, Saldo Saya, Refresh Stok
- Promo pengguna baru
- Pemberitahuan otomatis saat stok habis dan saat stok tersedia lagi

Catatan: YouTube B sedang maintenance dan untuk sementara tidak dijual.

## File di folder ini
- `gsuite_bot.py` — bot
- `banner.jpg` — foto /start ("BELI GSUITE PREMIUM")
- `qris.jpg` — gambar QRIS
- `.env.example` — template kosong
- `test_*.py` — tes otomatis
- `watchdog.sh` — penjaga bot (cek tiap 60 detik, restart otomatis kalau mati)
- `orders.json`, `users.json`, `stock_snapshot.json`, `prefs.json`,
  `states.json`, `offset.json`, `paused.json` — dibuat otomatis saat bot jalan

## Setup
1. Salin `.env.example` menjadi `.env`, lalu isi semua nilainya.
2. Tes: `python3 -m py_compile gsuite_bot.py`
3. Tes produk live (tanpa key): `python3 gsuite_bot.py --test-products`
4. Tes config (tanpa cetak nilai): `python3 gsuite_bot.py --test-config`
5. Atur menu hamburger: `python3 gsuite_bot.py --set-commands`
   (/start, /info, /admin)

## Jalankan
```
nohup python3 gsuite_bot.py > bot.log 2>&1 &
echo $!
```
Cek log: `tail -f bot.log`
Berhenti: `pkill -f gsuite_bot.py` lalu cek `ps aux | grep gsuite_bot`
Restart: matikan dulu dengan pkill, lalu jalankan lagi perintah nohup di atas.
