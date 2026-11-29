# Bot GSuite Reseller - @Bahangarapan_bot (REBUILD 28 Nov 2026)

Duplikat 100% bot supplier @mmproject_gsuite_bot, update real-time.
Python stdlib saja, polling getUpdates. Jangan aktifkan bot lama
Ngopibang (@Ngopibang_bot) yang sudah distop 27 Nov.

## File di folder ini
- `gsuite_bot.py` - bot (rebuild, 2.271 baris)
- `gsuite_bot.py.bak-20261128-pre-rebuild` - backup kode sebelum rebuild, JANGAN dihapus
- `banner.jpg` - foto /start ("BELI GSUITE PREMIUM", powered by @Sennn_67)
- `qris.jpg` - gambar QRIS statis
- `.env.example` - template kosong
- `orders.json`, `users.json`, `stock_snapshot.json`, `prefs.json`,
  `states.json`, `offset.json`, `paused.json` - dibuat otomatis saat bot jalan

## Harga jual (diputuskan Sendy 28 Nov 2026, FINAL)
- Regular 1 Hari Rp200, 3 Hari Rp400, 7 Hari Rp600 per akun (untung Rp50/akun)
- Hotmail Rp1.000/akun (untung Rp200, min 200 akun)
- YouTube B Rp2.100/akun tapi MAINTENANCE di supplier, tidak dijual
- Harga MODAL tidak pernah tampil ke pembeli.

## Jumlah order (ikut portal reseller MM)
- Regular: 10/20/50/100/200/500, default 10, min 10 akun
- Hotmail: 200/500, min 200 akun
- Ketik manual: ditolak kalau di bawah minimum (Regular <10, Hotmail <200)

## Fitur rebuild
- /start: foto banner + caption gaya MM (Tier Bronze, stok total Regular +
  rincian 1H/3H/7H, harga jual, statistik + hotmail terjual + Uptime)
- Tombol persis MM: Order, History, Info, Saldo Rp0, Settings, S&K,
  Refresh Stock. TANPA Perpanjang (portal reseller MM
  tidak punya perpanjangan).
- Gabung Reseller DIHAPUS 29 Nov 2026 atas kata Sendy (fitur itu cuma ada
  di bot MM, bot ini reseller dari MM).
- Broadcast: /broadcast <pesan> ke semua pengguna; otomatis kirim
  "STOK GSUITE READY" saat Regular/Hotmail restock; "BOT ON!!!" ke admin
  saat bot nyala.
- QRIS dinamis iPaymu (isi IPAYMU_VA + IPAYMU_API_KEY di .env): QRIS dibuat
  per order, dicek OTOMATIS polling tiap 30 detik, akun langsung dibuat
  setelah bayar. QRIS berlaku 1 jam; kalau kedaluwarsa, order ditandai
  expired dan pembeli diminta order baru. Kalau iPaymu gagal / belum
  dikonfigurasi, bot jatuh ke QRIS statis di bawah.
- QRIS statis dicek MANUAL oleh admin. Bot cek saldo reseller dulu
  sebelum proses order; kalau saldo kurang, konfirmasi ditolak dan
  pesanan tetap menunggu (bisa dikonfirmasi ulang setelah topup).
  Kalau order QRIS dinamis sudah dibayar tapi saldo kurang, order
  pindah ke menunggu konfirmasi admin (jangan refund dulu).
- Batal: foto QRIS dihapus (fade). Bukti bayar harus FOTO, teks ditolak.
- Order placing lebih dari 10 menit dianggap macet dan dilepas otomatis;
  admin bisa pakai /resetorder <ORDER_ID>.
- File .txt akun dihapus dari server setelah terkirim ke pembeli.
- "Lihat Email Saja" dikirim bersambung per halaman, tidak dipotong diam-diam.

## Setup
1. `cp .env.example .env`, isi BOT_TOKEN, MM_API_KEY, ADMIN_CHAT_ID, QRIS_STATIC_TEXT
   (plus IPAYMU_VA + IPAYMU_API_KEY kalau pakai QRIS dinamis)
2. Tes: `python3 -m py_compile gsuite_bot.py`
3. Tes produk live (tanpa key): `python3 gsuite_bot.py --test-products`
4. Tes config (tanpa cetak nilai): `python3 gsuite_bot.py --test-config`
5. Atur menu hamburger: `python3 gsuite_bot.py --set-commands`
   (/start, /info, /admin)

## Jalankan (nohup, tanpa systemd di container Altare)
```
cd /root/gsuite-bot
nohup python3 gsuite_bot.py > /root/gsuite-bot/bot.log 2>&1 &
echo $!
```
Cek log: `tail -f /root/gsuite-bot/bot.log`
Berhenti: `pkill -f gsuite_bot.py` lalu cek `ps aux | grep gsuite_bot`
Restart: matikan dulu dengan pkill, lalu jalankan lagi perintah nohup di atas.

## Catatan penting
- Saldo reseller harus di-topup dulu sebelum terima order
  (topup QRIS min Rp10.000, biaya 6% + admin Rp1.000).
- QRIS statis dicek MANUAL oleh admin. Admin tap Konfirmasi baru bot
  POST /orders ke MM Project (idempotency_key = order_id, timeout 300 detik).
- Pastikan tidak ada proses bot lama yang masih hidup dengan token yang
  sama (dobel polling bikin update berebut).
- Tes mock (61 assert, tanpa order sungguhan): /tmp/test_gsuite_rebuild.py

## Deploy (BELUM dilakukan)
- Bot BELUM dinyalakan di server. Kode ini hanya disiapkan di
  ~/workspace/gsuite-bot-rebuild/.
- Server lama sudah dihapus. Deploy ke server baru: salin folder ini,
  isi .env, jalankan nohup. Perlu cek SSH ke server baru dulu.

## Watchdog (auto-restart)
`watchdog.sh` menjaga bot tetap jalan: tiap 60 detik cek proses bot,
kalau mati, `git pull` lalu nyalakan lagi (log bot di-append supaya jejak
crash tidak hilang). Kalau bot crash 3x berturut-turut dalam waktu
singkat, watchdog berhenti restart 10 menit supaya tidak spam "BOT ON!!!"
ke admin. Pasang di konsol Altare:
```
chmod +x watchdog.sh
(nohup ./watchdog.sh > watchdog.log 2>&1 &)
```
Supaya watchdog ikut nyala kalau server restart, tambahkan perintah yang
sama di menu Startup konsol Altare.
