#!/usr/bin/env python3
"""Bot pembelian GSuite @Bahangarapan_bot.

Bot Telegram untuk pembelian akun GSuite otomatis: Python stdlib saja
(urllib, json), polling getUpdates, tanpa library telegram.

REBUILD 28 Nov 2026: bot pembelian GSuite @Bahangarapan_bot, update real-time.
TAMPILAN (UI baru 29 Nov 2026, API_EXPLORATION_20261129.md):
  - /start: foto banner (banner.jpg, "BELI GSUITE PREMIUM") + caption
    ringkas (Sendy 5 Des 2026): "Halo {nama} ✦" + Saldo Saya + seksi
    Stok (label "Regular 1 HARI" dst, Hotmail paling bawah, angka
    polos) + Harga. Info user
    (Username, ID, Total Transaksi, tanggal) + Statistik (order, user,
    akun dibuat + hotmail terjual, Uptime) pindah ke /info.
  - Menu utama (inline, urutan persis supplier): Order / History,
    Info / S&K, Saldo Saya, Settings, Refresh Stok. Tombol Saldo
    KEMBALI 2 Des 2026 atas kata Sendy (fitur saldo pembeli /
    deposit: top up QRIS, bayar pakai saldo, refund otomatis ke saldo).
    No renewal feature: the MM reseller portal has no renewal at all
    (decided by Sendy 28 Nov 2026), so that button is not built.
  - Hamburger (menu garis tiga): /start, /info, /admin.
    /admin hanya untuk admin (Sendy); selain admin dijawab "Akses Ditolak".
  - Order: pilih produk (GSuite / Hotmail) -> ringkasan pesanan dengan
    tombol jumlah (10/20/50/100/200/300/500, default 50, min 10 akun) atau
    ketik jumlah manual, durasi (1 / 3 / 7 hari; 35 hari hanya kalau
    workspace YouTube B), tipe (Urut / Random), Domain Otomatis,
    Password acak otomatis, total live (jumlah x harga jual) -> Bayar
    -> pilihan QRIS Otomatis / Manual -> akun dibuat dan dikirim
    sebagai file .txt + tombol "Lihat Email Saja". Hotmail punya layar
    intro sendiri (stok, min 200, harga, garansi) ala supplier.
    YouTube dan YouTube B sedang maintenance di supplier, tidak dijual.
  - Gabung Reseller DIHAPUS 29 Nov 2026 atas kata Sendy: fitur itu cuma
    ada di bot MM, bot ini reseller dari MM jadi tidak menawarkan
    pendaftaran reseller. Tombol menu, /reseller, carousel, dan
    pendaftarannya dihapus semua.
  - Broadcast: /broadcast kirim pesan ke semua pengguna; otomatis kirim
    "STOK GSUITE READY" saat Regular/Hotmail restock. Notifikasi
    "BOT ON!!!" saat bot nyala DIHAPUS 29 Nov 2026 atas kata Sendy
    (spam tiap restart/perbaikan); bot diam saat nyala.
  - Settings: pilih Workspace (Regular / YouTube B), Domain, Password.
  - S&K: carousel 5 halaman (Ringkasan, Bonus & Kuota, Garansi & Akun
    YouTube, Info Produk, Tips & Disclaimer). Bronze label for all users,
    no member ranking system.
  - History: 10 transaksi terakhir (ID, tanggal, total, status).
  - Refresh Stock: edit caption /start dengan stok live terbaru.

SELL PRICES DECIDED BY SENDY 6 DEC 2026, RAISED 9 DEC 2026 (profit
AT LEAST Rp50.000 per Rp100.000 modal; total cost = modal x 1.082;
accounts per Rp100.000 modal = 100000 // modal, rounded down):
  - Regular 1 Hari Rp240/account (modal 150, cost 162, profit 78).
  - Regular 3 Hari Rp560/account (modal 350, cost 379, profit 181).
  - Regular 7 Hari Rp880/account (modal 550, cost 595, profit 285).
  - Hotmail Rp1.270/account (modal 800, cost 866, profit 404, min 200).
  - YouTube B 35 Hari: sell Rp2.100/account (modal 2.000) but the
    supplier has it under maintenance, so it is NOT sold until it is
    available again.
  - GSuite X Payment GPY (Pre-Order, Sendy 3 Dec 2026; list raised
    9 Dec 2026): FLAT list Rp2.400/account every day (modal 1.500,
    profit 590, min 20). The Friday-Sunday promo Rp1.350 was REMOVED
    9 Dec 2026 (Sendy: hapus semua jalur di bawah Rp50.000 untung
    per Rp100.000 modal). Pre-order: balance is charged up front, the
    supplier admin sends the accounts once they are ready.
  - OLD PRICES (grandfathered tier: 1 Hari Rp200, 3 Hari Rp470,
    7 Hari Rp800, Hotmail Rp1.050, GXP list Rp1.500, PLUS 7% topup
    fee) were REMOVED 9 Dec 2026 (Sendy: hapus semua jalur di bawah
    Rp50.000). All new orders use the prices above; old orders keep
    their frozen price_tier="old" + price (never repriced).
  Harga MODAL supplier TIDAK PERNAH tampil ke pembeli, hanya admin yang
  melihatnya di pesan konfirmasi. Teks internal tidak ada di pesan pembeli.

ALUR BELAKANG (tetap seperti sebelumnya):
  1. Pembeli /start -> katalog LIVE dari GET /products (publik, tanpa key).
  2. Pembeli pilih produk dan jumlah -> bot cek stok live lagi -> Ringkasan
     -> QRIS statis -> pembeli transfer, kirim screenshot bukti bayar.
  3. Bot teruskan bukti ke admin -> admin tap Konfirmasi / Tolak.
  4. Kalau admin konfirmasi, bot POST /orders ke MM Project dengan
     idempotency_key unik (= order_id), timeout 300 detik, lalu kirim
     daftar akun ke pembeli + simpan trx_id.

PEMBAYARAN: QRIS dinamis iPaymu dicek OTOMATIS (polling tiap 30 detik);
kalau iPaymu tidak dikonfigurasi atau pembuatan QRIS gagal, bot jatuh
ke QRIS statis dan verifikasi bukti tetap MANUAL oleh admin. Pembeli
TIDAK dimintai data pribadi (nomor HP / email); iPaymu memakai data
pembeli generik, bukan kontak merchant (kontak merchant ditolak 406).

PREFERENSI PEMBELI (disimpan per chat di prefs.json, dipakai saat order):
  - Workspace: Regular (1 Hari) atau YouTube B (35 Hari).
  - Domain: Otomatis atau pilih dari GET /domains.
  - Password: Acak (supplier) atau ketik sendiri (min 8 karakter, tanpa spasi).
  - Tipe: Urut (email_style berurut) / Acak (email_style acak).

KONFIGURASI: isi file .env di folder yang sama (lihat .env.example).
JANGAN hardcode token/key di file ini. Bot tidak akan jalan tanpa BOT_TOKEN.
Jalankan (setelah .env diisi):
  nohup python3 /root/gsuite-bot/gsuite_bot.py > /root/gsuite-bot/bot.log 2>&1 &
Tes tanpa token:
  python3 -m py_compile gsuite_bot.py
  python3 gsuite_bot.py --test-products   # GET /products publik, tanpa key
  python3 gsuite_bot.py --test-config     # cek env ada/tidak, tanpa cetak nilai
  python3 gsuite_bot.py --set-commands    # atur menu hamburger /start /info /admin
"""
import base64
import calendar
import hashlib
import hmac
import html
import http.client
import json
import os
import queue
import re
import secrets
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import urllib.parse

# Template notifikasi stok 365 hari (Sendy 4 Des 2026): satu template
# per hari, 365 habis + 365 ready, dibuat dari stock_templates_365.md
# oleh gen_stock_templates.py. Kalau file-nya hilang/rusak, bot tetap
# jalan dengan teks lama (fallback di format_*_broadcast), jadi import
# ini sengaja tidak boleh mematikan bot.
try:
    from stock_templates import STOCK_EMPTY_TEMPLATES, STOCK_READY_TEMPLATES
except Exception:
    STOCK_EMPTY_TEMPLATES = []
    STOCK_READY_TEMPLATES = []
try:
    from stock_ready_365 import (STOCK_READY_1D_TEMPLATES,
                                 STOCK_READY_137_TEMPLATES)
except Exception:
    STOCK_READY_1D_TEMPLATES = []
    STOCK_READY_137_TEMPLATES = []

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ENV_FILE = os.path.join(BASE_DIR, ".env")
ORDERS_FILE = os.path.join(BASE_DIR, "orders.json")
DAILY_COUNT_FILE = os.path.join(BASE_DIR, "daily_order_count.json")
DAILY_CREATE_COUNT_FILE = os.path.join(BASE_DIR, "daily_create_count.json")
KARUHUN_RECONCILE_FILE = os.path.join(BASE_DIR, "karuhun_reconcile_alerted.json")
# Ledger pembayaran Karuhun yatim (audit mendalam 15 Des 2026):
# pembayaran sukses yang belum ketemu pemiliknya dicatat persisten di
# sini dan dicocokkan ulang tiap siklus reconcile, bukan hanya
# di-alert sekali lalu dilupakan (kasus Rp25.000 15 Des 02:24 WIB).
KARUHUN_ORPHANS_FILE = os.path.join(BASE_DIR, "karuhun_orphans.json")
# 180 detik (15 Des 2026, dulu 600): API /transactions hanya
# mengembalikan 20 transaksi terakhir tanpa pagination, siklus yang
# lebih rapat mengurangi risiko tx yatim terdorong keluar daftar
# sebelum sempat diperiksa. Ledger yatim persisten menutup sisanya.
KARUHUN_RECONCILE_INTERVAL = 180
# Antrean broadcast persisten (audit mendalam 15 Des 2026): job
# broadcast massal disimpan ke file ini SEBELUM dikirim, lengkap
# dengan daftar penerima yang sudah terkirim, supaya restart/crash
# di tengah broadcast melanjutkan ke sisa penerima, bukan hilang
# atau mengulang dari awal.
BROADCAST_QUEUE_FILE = os.path.join(BASE_DIR, "broadcast_queue.json")
USERS_FILE = os.path.join(BASE_DIR, "users.json")
STOCK_FILE = os.path.join(BASE_DIR, "stock_snapshot.json")
BALANCE_FILE = os.path.join(BASE_DIR, "balance_snapshot.json")
# Cache katalog di disk (9 Des 2026): get_products menyimpan hasil fetch
# sukses ke sini, supaya setelah restart bot menu tetap tampil berisi
# katalog terakhir walaupun supplier sedang down (sebelum ini cache
# hanya di memori, jadi /start sesudah restart + MM down menampilkan
# blok Stok dan Harga yang kosong).
PRODUCTS_CACHE_FILE = os.path.join(BASE_DIR, "products_cache.json")

# ---------- SALDO PEMBELI (deposit, Sendy 2 Des 2026 22:53 WIB) ----------
# balances.json: saldo tiap pembeli + jejak debit per order (anti-potong
# ganda) + txid top up yang sudah dikredit (anti-kredit ganda).
# topups.json: riwayat top up QRIS Karuhun. Keduanya ikut disalin
# backup per jam (backup_hourly.sh). Ide dari script contoh admin MM
# Shorca (contoh_reseller_auto_refund_0_1ety.py): potong saldo dulu,
# refund otomatis ke saldo, refund cuma sekali, lanjutkan order yang
# tertunda saat bot restart, idempotency anti-dobel. Script itu TIDAK
# ditempel mentah-mentah (harga contohnya salah, async + httpx +
# sqlite, sedangkan bot ini sync + urllib + JSON di Python 3.8).
USER_BALANCES_FILE = os.path.join(BASE_DIR, "balances.json")
TOPUPS_FILE = os.path.join(BASE_DIR, "topups.json")
# Nominal top up (v1, tanpa custom): saldo yang dikredit = nominal ini,
# BUKAN total bayar (kode unik Karuhun 1-99 rupiah masuk ShopeePay,
# bukan bagian saldo).
TOPUP_AMOUNTS = (10000, 20000, 50000, 100000)
# Peringatan saldo rendah (Sendy 2 Des 2026): ambang Rp30.000.
# Penanda "sudah diperingatkan" disimpan persisten supaya restart bot
# tidak mengulang pesan yang sama untuk penurunan saldo yang sama.
LOW_BALANCE_WARN = 30000
LOW_BALANCE_FILE = os.path.join(BASE_DIR, "low_balance_warned.json")
# Batal otomatis order yang ditinggal (review 2 Des 2026): order di
# layar pilih bayar / menunggu bukti bayar yang tidak ada aktivitas
# selama 2 jam dibatalkan sendiri supaya pembeli bisa order lagi
# (sebelumnya order menggantung 11-34 jam dan pembeli tidak bisa
# bikin order baru, dikira bot rusak).
STALE_ORDER_TIMEOUT = 7200  # 2 jam (detik)
STALE_ORDER_SWEEP_INTERVAL = 600  # sapuan tiap 10 menit
STALE_ORDER_STATUSES = ("awaiting_payment_choice", "awaiting_proof")
# Pengingat QRIS Karuhun sekali (review 2 Des 2026): QRIS hanya hidup
# 15 menit, jadi pengingat dikirim 10 menit setelah QRIS dibuat
# (tinggal ~5 menit), BUKAN 45 menit — pada 45 menit QRIS sudah lama
# kedaluwarsa dan order tidak lagi awaiting_karuhun, pengingat tidak
# akan pernah sampai. Penanda karuhun_reminded di order mencegah spam.
KARUHUN_REMIND_AFTER = 600  # 10 menit (detik) setelah karuhun_created_at
# Provider Karuhun bisa diganti dari /admin tanpa ubah .env / restart
# (review 2 Des 2026): pilihan disimpan di file ini; .env tetap jadi
# default kalau file tidak ada / isinya tidak valid.
KARUHUN_PROVIDER_FILE = os.path.join(BASE_DIR, "karuhun_provider.json")
KARUHUN_PROVIDER_CHOICES = ("shopee:panamun", "shopee:shopee-1",
                            "custom:dana-1")
KARUHUN_PROVIDER_NAMES = {"shopee:panamun": "ShopeePay Panamun",
                          "shopee:shopee-1": "ShopeePay Bahan Garapan",
                          "custom:dana-1": "DANA"}
# Penanda laporan mingguan/bulanan yang sudah dikirim (review 2 Des 2026).
PERIOD_REPORT_FILE = os.path.join(BASE_DIR, "period_report_sent.json")
PAUSED_FILE = os.path.join(BASE_DIR, "paused.json")
PRICE_CHECK_STATE_FILE = os.path.join(BASE_DIR, "price_check_state.json")
# Batas stok belajar dari supplier (Sendy 4 Des 2026): kalau MM menolak
# buat order dengan "tersedia N", angka N itu stok asli yang bisa dibuat
# (katalog /products bisa menampilkan angka lebih besar, terbukti 27 vs 9
# pada 4 Des 00:24-00:31 WIB). Disimpan per produk (+per tipe), TANPA
# kedaluwarsa waktu (Sendy 4 Des 2026 01:32 WIB: pembeli TIDAK BOLEH bisa
# bayar kalau stok tidak cukup — batas 30 menit sempat membuat pembeli
# haranasX bayar lalu gagal lagi jam 01:29). Batas hanya hilang kalau (a)
# ada order produk+tipe itu yang berhasil dibuat, atau (b) stok katalog
# produk itu NAIK di atas angka katalog saat batas dipelajari ("base") —
# naiknya katalog adalah bukti supplier restock. Kalau katalog tidak naik,
# batas tetap berlaku selamanya sampai salah satu dari dua itu terjadi.
STOCK_CEILING_FILE = os.path.join(BASE_DIR, "stock_ceiling.json")
# Batas stok belajar PER DOMAIN (Sendy, 7 Des 2026 12:24 WIB): stok
# supplier terpecah per domain — total katalog 645 bisa terlihat
# melimpah padahal satu domain cuma punya 5 (order -009, haranasX,
# 1 Hari x50 di galrut.com: "tersedia 5", sementara kaelhub22 order
# yang sama lolos karena domainnya otomatis -> geieml.my.id).
# Angka "tersedia N" dari error yang menyebut satu domain dicatat
# di sini (bukan sebagai batas tipe — aturan 6 Des 2026 18:28 WIB
# tetap: domain lain bisa jadi masih ready).
DOMAIN_CAP_FILE = os.path.join(BASE_DIR, "domain_caps.json")
FLAGS_FILE = os.path.join(BASE_DIR, "flags.json")
STOCK_SYNC_INTERVAL = 180  # detik, cek stok supplier tiap 3 menit
PREFS_FILE = os.path.join(BASE_DIR, "prefs.json")
# Tier terakhir yang sudah diketahui per pembeli (Tier Pengguna Setia,
# Sendy 12 Des 2026): {chat_id: indeks tier}. Diinisialisasi diam-diam
# saat startup untuk pembeli lama supaya pesan selamat naik tier hanya
# terkirim saat benar-benar melewati ambang sesudah fitur ini live.
LOYALTY_TIERS_FILE = os.path.join(BASE_DIR, "loyalty_tiers.json")
STATES_FILE = os.path.join(BASE_DIR, "states.json")
OFFSET_FILE = os.path.join(BASE_DIR, "offset.json")
HEARTBEAT_FILE = os.path.join(BASE_DIR, "heartbeat.json")
LOG_FILE = os.path.join(BASE_DIR, "gsuite_bot.log")

MM_BASE = "https://apimmprojectgsuite.my.id/api/v1"
PRODUCTS_URL = MM_BASE + "/products"

# ---------- SELL PRICES (DECIDED BY SENDY 6 DEC 2026, RAISED 9 DEC
# 2026: profit AT LEAST Rp50.000 per Rp100.000 modal) ----------
# Formula: a Rp100.000 deposit incurs all fees (MM topup via Karuhun,
# sekitar Rp1.000 — topup Rp100.000 bayar Rp101.001, Sendy 10 Des 2026)
# so it costs Rp101.001; profit per Rp100.000 modal = (100000 // modal)
# accounts x sell price - Rp101.001 (accounts rounded down). The 7%
# topup fee that used to be charged to the buyer on top of the sell
# price is ALREADY INSIDE the prices below. The live modal price is
# read from GET /products but NEVER shown to buyers.
# ONE flat price per product (Sendy 9 Dec 2026: hapus semua jalur di
# bawah Rp50.000). The grandfathered OLD tier (29 Nov 2026 prices +
# 7% fee) was REMOVED the same day; old orders keep their frozen
# price_tier="old" + price and are never repriced.
SELL_PRICE_PER_ACCOUNT = {
    "regular_1d": 240,      # jual 240/akun (modal 150, biaya 152, untung 88)
    "regular_3d": 560,      # jual 560/akun (modal 350, biaya 354, untung 206)
    "regular_7d": 880,      # jual 880/akun (modal 550, biaya 556, untung 324)
    "youtube_b_35d": 2100,  # jual 2100/akun (modal 2000), maintenance: tidak dijual
    "hotmail": 1270,        # jual 1270/akun (modal 800, biaya 808, untung 462)
    "gsuitemmp_12jam_10hari": 320,  # GSuite Gacha (modal 200, untung 118)
    "gxp_gpy": 2400,        # jual 2400/akun FLAT (modal 1500 sejak 15 Des 2026, biaya 1515, untung 885)
}
# Modal per account (Rp) from the MM catalog — used ONLY to compute the
# wallet reserve (worst-case modal equivalent). Order billing uses the
# live modal from GET /products, not these constants.
MODAL_PER_ACCOUNT = {
    "regular_1d": 150, "regular_3d": 350, "regular_7d": 550,
    "youtube_b_35d": 2000, "hotmail": 800, "gxp_gpy": 1500,
    "gsuitemmp_12jam_10hari": 200,
}
# GSuite X Payment GPY — FLAT list price every day (Sendy 9 Dec 2026:
# promo Rp1.350 Jumat-Minggu DIHAPUS, list naik Rp1.580 -> Rp2.400).
# SELL_PRICE_PER_ACCOUNT above stores the same flat price; the price
# actually charged always goes through gxp_sell_price()
# (sell_price_for_user).
GXP_LIST_PRICE = 2400


def tier_sell_price(product_id, tier=None):
    """LIST sell price per account of this product (one flat price for
    all users since 9 Dec 2026; the grandfathered tier was removed
    9 Dec 2026 atas kata Sendy. The tier argument is kept for callers
    and ignored). GXP: the flat list price. None if the product has
    no sell price."""
    return SELL_PRICE_PER_ACCOUNT.get(product_id)


def _hemat_vs_1d(sell_n, n, sell_1):
    """Save percent of an n-day duration vs n x the 1 Hari price, rounded:
    3 Hari 22%; 7 Hari 48% (harga 9 Des 2026: 880 vs 7x240=1680)."""
    base = n * (sell_1 or 0)
    if not base:
        return 0
    return round((base - (sell_n or 0)) * 100 / base)


def gxp_sell_price(epoch=None, chat_id=None, tier=None):
    """GXP sell price per account: FLAT list Rp2.400 every day since
    9 Dec 2026 (promo Rp1.350 Jumat-Minggu dihapus atas kata Sendy).
    The arguments are kept for callers and ignored."""
    return GXP_LIST_PRICE


def gxp_price_line(epoch=None, chat_id=None, tier=None):
    """GXP price line for the welcome menu: plain flat list price.
    The arguments are kept for callers and ignored."""
    return ("◇ GSuite Special (Support Payment): <b>%s</b> "
            "(Pre-Order)" % rp(GXP_LIST_PRICE))
# Jumlah akun yang ditawarkan saat Order (ikut bot MM GSuite):
# GSuite: 10/20/50/100/200/300/500 (default 50, min 10). Hotmail: 200/500 (min 200).
# Jumlah ketik manual ditolak kalau di bawah minimum (lihat handle_input_state).
# Min GSuite 10 ikut API MM (min_quantity 10, kelipatan 10) — Sendy,
# 1 Des 2026: aktifkan 10 pcs supaya tes lebih murah dan semua pembeli
# bisa beli minimal 10 pcs.
GSUITE_QUANTITIES = [10, 20, 50, 100, 200, 300, 500]
HOTMAIL_QUANTITIES = [200, 500]
DEFAULT_GSUITE_QTY = 50
DEFAULT_HOTMAIL_QTY = 200
MIN_GSUITE_QTY = 10
MIN_HOTMAIL_QTY = 200
# Audit mendalam 7 Des 2026, S12: batas atas jumlah per order (tombol
# terbesar yang ditawarkan adalah 500). Tanpa batas, jumlah ketik
# manual / callback buatan bisa minta puluhan ribu akun sekaligus.
MAX_ORDER_QTY = 500
# GSuite X Payment GPY (Pre-Order, Sendy 3 Des 2026): min 20 ikut API MM.
GXP_QUANTITIES = [20, 50, 100, 200, 500]
DEFAULT_GXP_QTY = 20
MIN_GXP_QTY = 20
# GSuite Gacha (Sendy, 22 Des 2026): supplier gsuitemmp_12jam_10hari,
# umur undian 0,5-10 hari, domain/password acak, tanpa garansi umur.
GACHA_PRODUCT_ID = "gsuitemmp_12jam_10hari"
GACHA_QUANTITIES = [20, 50, 100, 200]
DEFAULT_GACHA_QTY = 20
MIN_GACHA_QTY = 20

# ---------- JUMLAH 10 PCS, HARGA LIST NORMAL (promo dihapus 9 Des 2026) ----------
# Jumlah 10 pcs (harga list NORMAL untuk SEMUA pengguna, SEMUA durasi
# Regular 1/3/7 Hari). Promo 10 pcs DIHAPUS 9 Des 2026 atas kata Sendy
# (hapus semua jalur di bawah Rp50.000 untung per Rp100.000 modal):
# harga promo Rp230/Rp190, label "🔥 10 PROMO", gerbang pengguna baru,
# dan pengecualian @modularbase tanpa batas semuanya dihapus.
# DIBUKA 10 Des 2026 23:15 WIB atas kata Sendy ("buka 10 pcs buat
# semua durasi", semua orang butuh 10 pcs): larangan lama 4 Des 2026
# (10 pcs HANYA 1 Hari, 3/7 Hari minimal 20) DICABUT TOTAL. Qty 10
# kini bisa dipesan di 1/3/7 Hari dengan harga list normal
# (240/560/880 per akun), termasuk Pre-Order dan langganan.
# Hotmail tidak terpengaruh (min 200, alur terpisah). YouTube B juga
# tidak terpengaruh (produk dijeda permanen).
QTY10 = 10


# ---------- 2 FITUR (Sendy, 7 Des 2026 06:41 WIB) ----------
# 1. Pengingat kadaluarsa: satu pengingat per order done, 24 jam
#    sebelum akun habis, tombol order ulang satu ketuk.
# 2. Langganan otomatis: order rutin dari saldo dompet tiap interval
#    durasi (1/3/7 hari), harga order ulang = harga list.
#    (Voucher umum + poin loyalitas dari batch yang sama DIHAPUS
#    9 Des 2026 atas kata Sendy — target untung bersih minimal
#    Rp50.000 per Rp100.000 modal.)
# File data baru: subscriptions.json (load toleran + .bak).
SUBSCRIPTIONS_FILE = os.path.join(BASE_DIR, "subscriptions.json")
# ---------- VOTING (Sendy, 7 Des 2026: broadcast vote A/B/C) ----------
# votes.json: {"polls": [{poll_id, question, options, votes,
# status, created_at, closed_at, sent_ok, sent_fail}]}
# votes: {str(chat_id): idx pilihan}. Satu orang satu suara, ketuk
# pilihan lain = pindah suara. Satu voting aktif dalam satu waktu.
VOTES_FILE = os.path.join(BASE_DIR, "votes.json")
VOTE_MIN_OPTIONS = 2
# ---------- TESTIMONI PEMBELI (Sendy, 7 Des 2026) ----------
# testimonials.json: {"items": [{id, user_id, username, text, status,
# created_at, published_at}]} — status: pending / published / rejected.
# Pembeli kirim dari menu utama -> admin setujui/tolak -> yang disetujui
# tampil di layar ⭐ Testimoni (5 terbaru) + dipost ke channel kalau ada.
TESTIMONIALS_FILE = os.path.join(BASE_DIR, "testimonials.json")
TESTI_MAX_LEN = 300
TESTI_SHOW_COUNT = 5
# ---------- KABARI SAYA (Sendy, 7 Des 2026: tiru MM) ----------
# stock_watchlist.json: {product_id: [chat_id, ...]} — pembeli yang
# minta dikabari begitu stok produk itu ready. Gratis, satu kali
# kabar, lalu namanya dihapus. Hanya Regular 1/3/7 Hari.
STOCK_WATCHLIST_FILE = os.path.join(BASE_DIR, "stock_watchlist.json")
WATCHLIST_PRODUCT_NAMES = {
    "regular_1d": "Regular 1 Hari",
    "regular_3d": "Regular 3 Hari",
    "regular_7d": "Regular 7 Hari",
}
VOTE_MAX_OPTIONS = 5
VOTE_OPTION_LABELS = ("A", "B", "C", "D", "E")
# Pengingat kadaluarsa: sapuan tiap 1 jam, ingatkan 24 jam sebelum habis.
EXPIRY_REMINDER_INTERVAL = 3600
EXPIRY_REMINDER_BEFORE = 86400  # 24 jam sebelum habis
# Langganan: hanya Regular 1/3/7 Hari (Hotmail tidak punya durasi,
# jadi tidak ada interval alaminya; GXP pre-order manual, tidak ikut).
# Interval = durasi produk itu sendiri.
SUBSCRIPTION_PRODUCTS = ("regular_1d", "regular_3d", "regular_7d")
SUBSCRIPTION_DUR_DAYS = {"regular_1d": 1, "regular_3d": 3, "regular_7d": 7}
SUBSCRIPTION_SWEEP_INTERVAL = 600  # sapuan tiap 10 menit


def fmt_n(n):
    """Format angka gaya Indonesia: 2754 -> 2.754."""
    try:
        return "{:,}".format(int(n)).replace(",", ".")
    except Exception:
        return str(n)


# SEMUA jam yang tampil ke pembeli/admin/log HARUS WIB (UTC+7).
# Server Altare jalan di CET (UTC+1) dan server Muse di UTC, jadi
# time.localtime() / time.strftime() tanpa zona menampilkan jam server
# yang salah 6-7 jam (keputusan Sendy 29 Nov 2026: semua jam di bot WIB).
WIB_OFFSET = 7 * 3600  # WIB = UTC+7, tetap (tanpa DST)


def wib_str(fmt, epoch=None):
    """Format epoch (atau sekarang) sebagai jam WIB."""
    if epoch is None:
        epoch = time.time()
    return time.strftime(fmt, time.gmtime(epoch + WIB_OFFSET))


HARI_ID = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
BULAN_ID = ["Januari", "Februari", "Maret", "April", "Mei", "Juni",
            "Juli", "Agustus", "September", "Oktober", "November",
            "Desember"]


def wib_long_str(epoch=None):
    """'Minggu, 29 November 2026 \u2013 20:49:06' (WIB, nama Indonesia)."""
    t = time.gmtime((time.time() if epoch is None else epoch) + WIB_OFFSET)
    return "%s, %d %s %d \u2013 %02d:%02d:%02d" % (
        HARI_ID[t.tm_wday], t.tm_mday, BULAN_ID[t.tm_mon - 1],
        t.tm_year, t.tm_hour, t.tm_min, t.tm_sec)


def wib_date_time_str(epoch):
    """'Minggu, 29 November 2026 \u2022 18:24 WIB' (riwayat pesanan)."""
    t = time.gmtime(epoch + WIB_OFFSET)
    return "%s, %d %s %d \u2022 %02d:%02d WIB" % (
        HARI_ID[t.tm_wday], t.tm_mday, BULAN_ID[t.tm_mon - 1],
        t.tm_year, t.tm_hour, t.tm_min)


def wib_from_iso(iso_str):
    """Ubah tanggal ISO supplier (UTC) jadi 'DD Mon YYYY, HH:MM WIB'."""
    if not iso_str:
        return "-"
    try:
        from datetime import datetime, timezone
        s = str(iso_str).strip()
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            # Timestamp naive diasumsikan UTC (audit 2 Des 2026, S23):
            # kalau supplier ternyata mengirim waktu lokal, tampilan
            # bergeser 7 jam. Log peringatan sekali per nilai supaya
            # ketahuan tanpa spam log tiap order.
            if s not in _NAIVE_TS_WARNED:
                _NAIVE_TS_WARNED.add(s)
                log("wib_from_iso: timestamp naive %s diasumsikan UTC" % s)
            dt = dt.replace(tzinfo=timezone.utc)
        return time.strftime("%d %b %Y, %H:%M WIB",
                             time.gmtime(dt.timestamp() + WIB_OFFSET))
    except Exception:
        return str(iso_str)


# Nilai timestamp naive yang sudah diperingatkan (S23, anti-spam).
_NAIVE_TS_WARNED = set()


# Rotasi log berbasis ukuran (audit 2 Des 2026, S23): log() dipanggil
# dari banyak thread dan tanpa rotasi akan tumbuh tanpa batas di disk
# RDP. Kalau file melewati batas, pangkas ke 200 KB terakhir.
LOG_MAX_BYTES = 1024 * 1024
LOG_KEEP_BYTES = 200 * 1024
# Audit mendalam kedua 7 Des 2026, R-2: kunci khusus log — log()
# dipanggil dari banyak thread dan rotasi membuka "wb" (memotong
# file); tanpa lock, thread lain bisa menulis tepat saat file
# dipotong dan baris log hilang / file korup.
_LOG_LOCK = threading.Lock()


def _rotate_log_if_needed():
    try:
        if os.path.getsize(LOG_FILE) <= LOG_MAX_BYTES:
            return
        with open(LOG_FILE, "rb") as f:
            f.seek(-LOG_KEEP_BYTES, os.SEEK_END)
            tail = f.read()
        with open(LOG_FILE, "wb") as f:
            f.write(tail)
    except Exception:
        pass


def log(msg):
    line = wib_str("%Y-%m-%d %H:%M:%S") + " " + str(msg)
    # print() ke stdout di Windows memakai encoding konsol (charmap)
    # yang gagal untuk karakter Unicode (emoji, katakana, dsb) dan
    # melempar UnicodeEncodeError; kegagalan mencatat TIDAK BOLEH
    # menggagalkan pemrosesan pesan (insiden 2 Des 2026: bot diam
    # total karena tiap update gagal di log()). Jadi print dibungkus
    # try/except, dan file log dibuka eksplisit UTF-8.
    try:
        print(line, flush=True)
    except Exception:
        pass
    try:
        with _LOG_LOCK:
            with open(LOG_FILE, "a", encoding="utf-8") as f:
                f.write(line + "\n")
            _rotate_log_if_needed()
    except Exception:
        pass


def load_env():
    cfg = {}
    try:
        with open(ENV_FILE, encoding="utf-8") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                v = v.strip()
                # Kupas HANYA satu pasang kutip pembungkus yang cocok
                # (audit 2 Des 2026, S20): sebelumnya .strip('"').strip("'")
                # mengupas SEMUA karakter kutip di kedua ujung, jadi nilai
                # seperti '"abc"' atau "a'b" rusak diam-diam.
                if len(v) >= 2 and v[0] == v[-1] and v[0] in ("\"", "'"):
                    v = v[1:-1]
                cfg[k.strip()] = v
    except FileNotFoundError:
        pass
    # Env OS menimpa file .env.
    for k in ("BOT_TOKEN", "MM_API_KEY", "ADMIN_CHAT_ID", "QRIS_STATIC_TEXT",
              "IPAYMU_VA", "IPAYMU_API_KEY", "IPAYMU_PRODUCTION",
              "IPAYMU_ENABLED",
              "KARUHUN_API_KEY", "KARUHUN_PROVIDER", "MANUAL_QRIS_ENABLED",
              "2328_PROJECT_ID", "2328_API_KEY", "2328_IDR_PER_USD"):
        if os.environ.get(k):
            cfg[k] = os.environ[k]
    return cfg


CFG = load_env()
BOT_TOKEN = CFG.get("BOT_TOKEN", "")
MM_API_KEY = CFG.get("MM_API_KEY", "")
try:
    ADMIN_CHAT_ID = int(CFG.get("ADMIN_CHAT_ID") or 0)
except ValueError:
    ADMIN_CHAT_ID = 0
QRIS_STATIC_TEXT = CFG.get("QRIS_STATIC_TEXT", "")
# iPaymu QRIS dinamis: VA + API key dari dashboard iPaymu, masuk .env
# (vault tidak bisa dipakai, iPaymu menandatangani tiap request dengan
# HMAC turunan). Tanpa keduanya, bot tetap jalan pakai QRIS statis.
IPAYMU_VA = CFG.get("IPAYMU_VA", "")
IPAYMU_API_KEY = CFG.get("IPAYMU_API_KEY", "")
IPAYMU_PRODUCTION = (CFG.get("IPAYMU_PRODUCTION", "true").lower() == "true")
# Saklar manual (Sendy, 30 Nov 2026): IPAYMU_ENABLED=false di .env
# mematikan QRIS dinamis walau VA + API key ada; bot jadi QRIS statis
# saja (dipakai saat limit akun iPaymu belum terverifikasi mentok).
# Default true kalau tidak diisi.
IPAYMU_ENABLED = (CFG.get("IPAYMU_ENABLED", "true").lower()
                  not in ("false", "0", "no", "off")
                  and bool(IPAYMU_VA and IPAYMU_API_KEY))
# Saklar repo flags.json (Sendy, 30 Nov 2026): {"ipaymu_enabled": false}
# mematikan QRIS dinamis tanpa ubah .env di server; cukup push file ini
# + restart bot (restart.sh git pull). File tidak ada / rusak / tidak
# berisi kunci itu = dinamis ikut .env. Hanya bisa mematikan, tidak
# bisa menyalakan kalau .env/kunci tidak mengizinkan.
try:
    with open(FLAGS_FILE, encoding="utf-8") as _ff:
        _flags = json.load(_ff) or {}
    if _flags.get("ipaymu_enabled") is False:
        IPAYMU_ENABLED = False
except Exception as e:
    # flags.json rusak: JANGAN diam (audit 2 Des 2026, S20). Log keras
    # supaya Sendy tahu saklar iPaymu tidak terbaca; dinamis ikut .env.
    print("PERINGATAN: flags.json tidak bisa dibaca (%s); saklar iPaymu diabaikan, dinamis ikut .env" % e)
IPAYMU_BASE = ("https://my.ipaymu.com/api/v2" if IPAYMU_PRODUCTION
               else "https://sandbox.ipaymu.com/api/v2")
IPAYMU_STORE_URL = "https://sendycrypto67-lgtm.github.io/sendy-store/"

# Karuhun QRIS dinamis (pengganti iPaymu, 1 Des 2026): gateway QRIS
# via API https://kqris.web.id, provider DANA (custom:dana-1) lewat
# Android Notification Forwarder di HP Sendy. Uang pembeli langsung
# masuk DANA Bisnis, Karuhun hanya membuat QRIS dinamis + mencocokkan
# pembayaran. Fee Rp100 per QRIS diambil dari saldo Karuhun (bukan
# dari pembeli), Rp0 kalau langganan aktif. TIDAK ada fee persen
# like iPaymu's 2.3%, so the Otomatis price = target (new-tier sell
# price without fee / old-tier + 7% modal), the same as Manual,
# plus a small unique code from Karuhun.
# API key dari bot @karuhunqris_bot, masuk .env (mode 600), sama
# seperti kunci iPaymu. Tanpa key, pilihan Otomatis tetap dijeda.
KARUHUN_API_KEY = CFG.get("KARUHUN_API_KEY", "")
KARUHUN_PROVIDER = CFG.get("KARUHUN_PROVIDER", "custom:dana-1") or "custom:dana-1"
KARUHUN_ENABLED = bool(KARUHUN_API_KEY)
KARUHUN_BASE = "https://kqris.web.id"
# QRIS Karuhun berlaku 15 menit (900 detik) per transaksi.
KARUHUN_QRIS_TTL = 900
# Saklar QRIS Manual (Sendy, 1 Des 2026): setelah Karuhun terbukti
# jalan, Manual dimatikan total (MANUAL_QRIS_ENABLED=false di .env)
# supaya semua pembayaran otomatis. Default true (Manual tetap ada
# sebagai cadangan selama masa uji Karuhun).
MANUAL_QRIS_ENABLED = (CFG.get("MANUAL_QRIS_ENABLED", "true").lower()
                       not in ("false", "0", "no", "off"))


def is_dynamic_enabled():
    """True kalau ada QRIS dinamis yang nyala (iPaymu atau Karuhun)."""
    return bool(IPAYMU_ENABLED or KARUHUN_ENABLED)

# 2328.io pembayaran crypto (USDT/USDC): Project UUID + Payment API
# Key dari dashboard 2328 (Project Details). Tanpa keduanya, pilihan
# Crypto tidak tampil di bot. Kunci TIDAK PERNAH masuk repo, hanya
# .env (mode 600), sama seperti kunci iPaymu. Webhook 2328 tidak bisa
# sampai ke bot (bot polling seperti iPaymu), jadi callback diisi URL
# toko saja; status dicek lewat polling /payment/info.
PAY2328_PROJECT_ID = CFG.get("2328_PROJECT_ID", "")
PAY2328_API_KEY = CFG.get("2328_API_KEY", "")
PAY2328_ENABLED = bool(PAY2328_PROJECT_ID and PAY2328_API_KEY)
PAY2328_BASE = "https://api.2328.io/api/v1"
PAY2328_CALLBACK_URL = IPAYMU_STORE_URL
# Kurs fallback kalau matriks rates 2328 tidak memuat IDR (dipakai
# saat mengubah total Rp jadi USD untuk invoice). Bisa diubah lewat
# .env (2328_IDR_PER_USD).
try:
    PAY2328_IDR_PER_USD = float(CFG.get("2328_IDR_PER_USD", "16500") or 16500)
except ValueError:
    PAY2328_IDR_PER_USD = 16500.0

# Circuit breaker katalog (9 Des 2026): setelah fetch /products gagal
# (supplier down), jangan coba jaringan lagi selama jendela ini. Tanpa
# ini, tiap get_products(force=True) di handler bisa menggantung sampai
# ~93 detik (retry 3x @ timeout 30 detik) dan karena handler Telegram
# single-thread, semua balasan bot ikut macet. Selama jendela aktif,
# get_products langsung kembalikan cache basi.
_PRODUCTS_FAIL_WINDOW = 120

# Jendela cache katalog non-force (9 Des 2026, Sendy: "Gas coba start
# instant"): 180 detik (3 menit, mengikuti interval sync stok). Cache
# 60 detik gagal karena sync cuma tiap 3 menit, jadi sebagian besar
# ketukan /start/menu tetap kena fetch live ~7 detik ke MM yang masih
# lambat. Gerbang bayar/fulfill tetap force=True (cek live).
_PRODUCTS_CACHE_TTL = 180

_products_cache = {"at": 0, "data": None, "fail_until": 0}
_domains_cache = {"at": 0, "data": None}

# Waktu bot mulai, dipakai untuk Uptime di /start (format "1h 0m").
BOT_START_TIME = time.time()

# Lock untuk semua baca/tulis file JSON, supaya thread sinkronisasi stok
# tidak menimpa tulisan dari thread polling (lihat _load_json/_save_json).
# Handler update Telegram sendiri berjalan single-thread.
DATA_LOCK = threading.RLock()

# Broadcast yang menunggu konfirmasi admin (chat_id -> teks).
# (audit 2 Des 2026, S8): draf disimpan PER ADMIN di file, bukan satu
# slot global di memori. Kalau bot restart sebelum dikonfirmasi, draf
# tetap ada di file dan admin bisa konfirmasi/batalkan; draf yang
# lebih tua dari 24 jam dianggap basi dan diabaikan saat load.
BROADCAST_PENDING_FILE = os.path.join(BASE_DIR, "broadcast_pending.json")
_BROADCAST_PENDING = {}


def _load_broadcast_pending():
    data = _load_json(BROADCAST_PENDING_FILE, {}) or {}
    now = int(time.time())
    out = {}
    for k, v in data.items():
        try:
            _cid = int(k)
        except Exception:
            continue
        if isinstance(v, dict) and v.get("pesan") and now - int(v.get("at") or 0) < 86400:
            out[_cid] = v["pesan"]
    return out


def _save_broadcast_pending():
    data = {str(k): {"pesan": v, "at": int(time.time())}
            for k, v in _BROADCAST_PENDING.items()}
    _save_json(BROADCAST_PENDING_FILE, data)


def _set_broadcast_pending(chat_id, pesan):
    _BROADCAST_PENDING[chat_id] = pesan
    _save_broadcast_pending()


def _pop_broadcast_pending(chat_id):
    pesan = _BROADCAST_PENDING.pop(chat_id, None)
    _save_broadcast_pending()
    return pesan
# Reset order yang menunggu konfirmasi admin (order_id -> {admin, at}).
# (audit 2 Des 2026, T1): /resetorder tidak langsung membatalkan.
_RESET_PENDING = {}
# Ketukan pay:auto yang sedang diproses per order (S11): ketukan kedua
# yang datang sebelum transaksi pertama selesai diabaikan.
_PAY_AUTO_IN_PROGRESS = set()
_PAY_AUTO_LOCK = threading.Lock()
# Terakhir admin_diag dijalankan (S9): rate limit 1x per 5 menit.
_LAST_DIAG_AT = [0]
# Konfirmasi admin_diag yang menunggu (S9): admin_chat_id -> True.
_DIAG_PENDING = set()

# Klaim fulfill atomik (audit 2 Des 2026, K1/K3): set order_id yang
# sedang dipenuhi thread fulfill. Mencegah dua thread memproses order
# yang sama bersamaan (modal dobel / akun terkirim dua kali). Diisi di
# fulfill_paid_order (di bawah DATA_LOCK) dan dibersihkan di finally.
# find_pending_order juga membacanya supaya tidak mengubah placing_order
# yang thread fulfill-nya masih di dalam mm_create_order.
FULFILL_IN_PROGRESS = set()
_FULFILL_LOCK = threading.Lock()

# Grace period setelah QRIS kedaluwarsa (audit 2 Des 2026, K10):
# pembayaran yang mendarat di detik-detik terakhir masih diterima dan
# dipenuhi, bukan dibuang sebagai kedaluwarsa.
PAYMENT_GRACE_SECONDS = 300

# Nilai status gateway yang berarti sudah dibayar / belum dibayar
# (audit 2 Des 2026, T18). Dipakai gateway_payment_state() untuk
# Karuhun dan iPaymu sekaligus, supaya varian "paid"/"completed" dsb
# tidak terlewat di salah satu gateway.
_PAID_VALUES = ("paid", "berhasil", "success", "successful", "completed",
                "settled", "1")
_UNPAID_VALUES = ("pending", "unpaid", "expired", "failed", "cancelled",
                  "cancel", "0")

# Throttle alert admin untuk nilai status gateway yang tidak dikenal
# (kunci: (sumber, nilai), nilai: epoch terakhir alert). Supaya satu
# nilai aneh tidak spam admin tiap siklus poll 30 detik.
_UNKNOWN_PAID_ALERT_AT = {}


def _normalize_epoch_ts(ts):
    """Normalisasi timestamp gateway ke epoch detik. Karuhun kadang
    mengembalikan milidetik; tanpa normalisasi, filter umur (grace
    5 menit) dan tampilan WIB salah total (audit 2 Des 2026, T16)."""
    try:
        ts = int(ts)
    except Exception:
        return 0
    if ts > 100000000000:  # milidetik
        ts //= 1000
    elif ts > 10000000000:  # juga milidetik (ambang longgar)
        ts //= 1000
    return ts


def gateway_payment_state(payload):
    """Satu helper cek bayar untuk Karuhun dan iPaymu (audit 2 Des 2026,
    T18). Balik (state, transaction_id): state "paid" kalau payload
    jelas-jelas sudah dibayar, "unpaid" kalau jelas-jelas belum, dan
    "unknown" kalau tidak bisa ditentukan (payload kosong / status tidak
    dikenal / tidak ada field status). "unknown" WAJIB diperlakukan
    sebagai "belum bisa dipastikan" (fail closed), bukan "belum bayar":
    pemanggil tidak boleh mengedaluarsakan atau membatalkan order kalau
    state-nya unknown. Nilai status yang tidak dikenal di-log dan
    di-alert ke admin (throttle 1 jam per nilai) supaya varian baru
    dari gateway cepat ketahuan, bukan diam-diam dianggap belum bayar."""
    if not isinstance(payload, dict):
        return "unknown", None
    # Bentuk balasan Karuhun (POST /v1/payment/check) menaruh
    # transactionId di dalam objek "transaction", bukan langsung di
    # tingkat atas — dan kadang di dalam "data" juga. Sebelumnya helper
    # ini hanya membaca kunci langsung, jadi txid selalu None walau
    # pembayaran terdeteksi (order 56B234, 2 Des 2026:
    # karuhun_transaction_id kosong, reconcile jadi tidak bisa
    # mengaitkan tx ke order). Cari di semua tingkat: atas, "data",
    # "transaction", dan "data"."transaction".
    _dicts = [payload]
    _inner = payload.get("data")
    if isinstance(_inner, dict):
        _dicts.append(_inner)
    for _d in list(_dicts):
        _tx = _d.get("transaction")
        if isinstance(_tx, dict):
            _dicts.append(_tx)
    txid = None
    for _d in _dicts:
        txid = (_d.get("transactionId") or _d.get("transaction_id")
                or _d.get("trxId") or _d.get("trx_id"))
        if txid:
            break
    paid_flag = None
    for _d in _dicts:
        if _d.get("paid") is not None:
            paid_flag = _d.get("paid")
            break
    for key in ("status", "Status", "payment_status", "PaymentStatus",
                "TrxStatus", "trxStatus", "StatusDesc", "statusDesc"):
        v = None
        for _d in _dicts:
            if _d.get(key) is not None:
                v = _d.get(key)
                break
        if v is None:
            continue
        s = str(v).strip().lower()
        if s in _PAID_VALUES:
            return "paid", txid
        if s in _UNPAID_VALUES:
            return "unpaid", None
        # Status tidak dikenal dan tidak kosong: jangan diam-diam anggap
        # belum bayar. Log + alert admin (throttle 1 jam).
        log("gateway status tidak dikenal: %s=%r (payload %s)" % (key, v, payload))
        _akey = ("gateway", s)
        _now = int(time.time())
        if _now - int(_UNKNOWN_PAID_ALERT_AT.get(_akey) or 0) >= 3600:
            _UNKNOWN_PAID_ALERT_AT[_akey] = _now
            if ADMIN_CHAT_ID:
                try:
                    send_message(ADMIN_CHAT_ID,
                                 "⚠️ Status pembayaran gateway tidak dikenal: %s=%s. "
                                 "Bot menganggapnya BELUM PASTI (bukan belum bayar). "
                                 "Cek manual kalau ada order yang nyangkut." % (key, v))
                except Exception:
                    pass
        return "unknown", None
    if paid_flag is True:
        return "paid", txid
    if paid_flag is False:
        return "unpaid", None
    return "unknown", None


def _karuhun_order_tokens(order):
    """Semua token Karuhun milik satu order: token aktif + token-token
    lama dari regen (audit 2 Des 2026, K6/S3). Pembeli bisa membayar
    QRIS lama dari screenshot, jadi cek bayar dan cek batal HARUS
    memeriksa semuanya, bukan cuma token aktif.
    Dibatasi (audit 2 Des 2026, T10): token lama hanya yang QR-nya
    belum kedaluwarsa di server (15 menit + grace 5 menit) dan paling
    banyak 3 terakhir. Tanpa batas, order yang sering regen menumpuk
    token dan tiap siklus poll menelepon Karuhun berkali-kali (30 detik
    x N token) — inilah sumber lambatnya poll sekuensial. Token lama
    tanpa stempel waktu (data lama) tetap ikut, tapi tetap dibatasi 3."""
    tokens = []
    if order.get("karuhun_token"):
        tokens.append(order["karuhun_token"])
    now = int(time.time())
    old = []
    for _old in (order.get("karuhun_old_tokens") or []):
        _tok, _at = None, 0
        if isinstance(_old, dict) and _old.get("token"):
            _tok, _at = _old.get("token"), int(_old.get("at") or 0)
        elif isinstance(_old, str) and _old:
            _tok, _at = _old, 0
        if not _tok:
            continue
        # Token lama yang QR-nya sudah lewat TTL+grace di server tidak
        # mungkin terbayar lagi; jangan dicek (hemat panggilan).
        if _at and now - _at > KARUHUN_QRIS_TTL + PAYMENT_GRACE_SECONDS:
            continue
        old.append(_tok)
    tokens.extend(old[-3:])
    return tokens


def _karuhun_token_amount(order, token):
    """Nominal QRIS satu token Karuhun: token aktif -> karuhun_amount,
    token lama -> amount yang tersimpan di karuhun_old_tokens, kalau
    tidak ketemu -> None. (Audit mendalam 7 Des 2026, F8.)"""
    if not token:
        return None
    if token == order.get("karuhun_token"):
        amt = order.get("karuhun_amount")
        return int(amt) if amt else None
    for _old in (order.get("karuhun_old_tokens") or []):
        if isinstance(_old, dict) and _old.get("token") == token:
            amt = _old.get("amount")
            return int(amt) if amt else None
    return None


def _karuhun_check_any_paid(order, timeout=10):
    """Cek bayar Karuhun untuk SEMUA token satu order (aktif + lama).
    Balik (state, transaction_id, paid_amount): "paid" kalau satu
    token pun terbayar (transaction_id-nya ikut disimpan pemanggil ke
    order, beserta paid_amount = nominal token yang benar-benar
    dibayar — audit mendalam 7 Des 2026, F8: refund harus memakai
    nominal token yang dibayar, bukan karuhun_amount token aktif yang
    bisa beda sampai Rp98 karena kode unik regen), "unpaid" kalau
    SEMUA token berhasil dicek dan tidak ada yang terbayar, dan
    "unknown" kalau ada token yang gagal dicek dan tidak ada yang
    terbayar (gateway error/timeout). Dipakai poll loop, cancel, dan
    reconcile supaya ketiganya berperilaku sama (audit 2 Des 2026, K6).
    Timeout per-cek pendek (10 detik, audit 2 Des 2026, T10): satu cek
    yang menggantung tidak boleh menahan seluruh siklus poll 30 detik."""
    tokens = _karuhun_order_tokens(order)
    if not tokens:
        return "unknown", None, None
    any_checked = False
    any_failed = False
    for token in tokens:
        res = karuhun_check_payment(token, timeout=timeout)
        if not res.get("ok"):
            any_failed = True
            log("karuhun cek %s gagal: %s" % (order.get("order_id"), res.get("error")))
            continue
        any_checked = True
        state, txid = gateway_payment_state(res.get("json") or {})
        if state == "paid":
            return "paid", txid, _karuhun_token_amount(order, token)
        if state == "unknown":
            any_failed = True
    if any_failed and not any_checked:
        return "unknown", None, None
    if any_failed:
        # Sebagian token tidak bisa dicek: pembayaran di token itu bisa
        # saja sudah masuk. Jangan klaim "unpaid".
        return "unknown", None, None
    return "unpaid", None, None


def format_uptime():
    """Uptime sejak bot mulai, gaya supplier: '1h 0m'."""
    total = int(time.time() - BOT_START_TIME)
    hours, rem = divmod(total, 3600)
    minutes = rem // 60
    return "%dh %dm" % (hours, minutes)


def rp(n):
    try:
        return "Rp" + format(int(n), ",").replace(",", ".")
    except Exception:
        return "Rp" + str(n)


# ---------------- Telegram (stdlib, pola vps_bot.py) ----------------

def _bot_url(method):
    return "https://api.telegram.org/bot" + BOT_TOKEN + "/" + method


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused")


# Koneksi HTTPS persisten ke api.telegram.org (keep-alive), 30 Nov 2026.
# Sebelumnya tiap tg_call buka koneksi baru (DNS + TCP + TLS) dan tiap
# panggilan dari server Muse makan ~1,1 detik, jadi /start ~8 detik dan
# tiap ketuk tombol ~5 detik. Dengan koneksi persisten, panggilan ke-2
# dan seterusnya cuma ~0,2-0,4 detik (diukur langsung dari server Muse).
# Dua koneksi terpisah: "poll" khusus getUpdates (long poll sampai 30
# detik, cuma dipakai thread utama) dan "send" untuk semua kiriman,
# dijaga lock karena thread poll iPaymu/2328 juga bisa mengirim.
# Kalau koneksi putus, sambung ulang dan coba sekali lagi.
_TG_HOST = "api.telegram.org"
_TG_CONN_LOCK = threading.Lock()
# Koneksi kirim khusus broadcast (12 Des 2026): broadcast massal dulu
# berbagi koneksi "send" + lock yang sama dengan balasan ke pembeli,
# jadi selama broadcast 5-8 menit balasan handler ikut antre di
# belakangnya (pending 15, bot terlihat tidak merespon). Sekarang
# broadcast punya koneksi + lock sendiri; balasan/order tetap jalan.
_TG_BROADCAST_LOCK = threading.Lock()
_tg_conn = {"poll": None, "send": None, "broadcast": None}
_tg_conn_locks = {"send": _TG_CONN_LOCK, "broadcast": _TG_BROADCAST_LOCK}


# Galat yang artinya koneksi mati SEBELUM request sempat diproses server
# (koneksi persisten yang sudah ditutup server di sisi lain, reset,
# timeout koneksi, gagal SSL). Request hampir pasti belum sampai, jadi
# retry sekali di koneksi baru AMAN dan tidak menduplikasi pesan.
# Galat lain (mis. HTTP 500 / API error) tetap tidak di-retry untuk kirim.
_CONN_DEAD_ERRORS = (http.client.RemoteDisconnected, http.client.BadStatusLine,
                     ConnectionResetError, BrokenPipeError,
                     ConnectionAbortedError, TimeoutError, socket.timeout,
                     ssl.SSLError)
# Koneksi kirim yang menganggur lebih lama dari ini dibuang dan dibuat baru
# (server Telegram menutup koneksi idle; kirim pertama di koneksi basi
# pasti gagal "Remote end closed connection without response").
_TG_CONN_MAX_IDLE = 45  # detik
_tg_conn_used = {"poll": 0.0, "send": 0.0, "broadcast": 0.0}


def _tg_get_conn(kind):
    conn = _tg_conn.get(kind)
    if conn is not None and (time.monotonic() - _tg_conn_used.get(kind, 0.0)) > _TG_CONN_MAX_IDLE:
        # Koneksi sudah lama menganggur — server kemungkinan sudah
        # menutupnya; buang dan buat baru supaya kirim tidak gagal.
        _tg_drop_conn(kind)
        conn = None
    if conn is None:
        timeout = 45 if kind == "poll" else 65
        conn = http.client.HTTPSConnection(_TG_HOST, timeout=timeout)
        _tg_conn[kind] = conn
    _tg_conn_used[kind] = time.monotonic()
    return conn


def _tg_drop_conn(kind):
    conn = _tg_conn.get(kind)
    if conn is not None:
        try:
            conn.close()
        except Exception:
            pass
        _tg_conn[kind] = None


def _tg_post(kind, method, body_bytes, content_type, timeout=30):
    """POST satu panggilan Telegram lewat koneksi persisten. Balik dict
    hasil apa adanya (termasuk {ok: False, error_code, description}
    untuk galat HTTP).
    Perbaikan (audit 2 Des 2026, S12): (1) timeout DIHORMATI — socket
    koneksi diset ke timeout yang diminta sebelum getresponse, jadi
    getUpdates panjang dan kirim singkat tidak saling menunggu; (2)
    retry otomatis untuk panggilan idempotent (getUpdates dan
    edit/delete). Kirim (sendMessage/sendPhoto/sendDocument) di-retry
    SEKALI hanya kalau galatnya koneksi mati (lihat _CONN_DEAD_ERRORS):
    request hampir pasti belum diproses server, jadi retry di koneksi
    baru aman dan tidak menduplikasi pesan. Galat lain (mis. HTTP 500 /
    API error) tetap tidak di-retry untuk kirim. Kegagalan kirim
    dikembalikan ke pemanggil supaya ditangani eksplisit.
    Perbaikan (2 Des 2026, koneksi kirim basi): koneksi "send" yang
    menganggur >45 detik dibuang di _tg_get_conn dan dibuat baru, karena
    server Telegram menutup koneksi idle — kirim pertama di koneksi basi
    selalu gagal "Remote end closed connection without response" dan
    balasan ke pembeli hilang (bot terlihat mati padahal proses hidup)."""
    _idempotent = method in ("getUpdates", "editMessageText",
                             "editMessageCaption", "editMessageReplyMarkup",
                             "deleteMessage", "answerCallbackQuery")
    for attempt in (0, 1):
        try:
            conn = _tg_get_conn(kind)
            conn.request("POST", "/bot" + BOT_TOKEN + "/" + method,
                         body=body_bytes,
                         headers={"Content-Type": content_type})
            try:
                if conn.sock is not None:
                    conn.sock.settimeout(timeout)
            except Exception:
                pass
            resp = conn.getresponse()
            _body = resp.read().decode()
            try:
                _parsed = json.loads(_body)
            except Exception:
                _parsed = {"ok": False, "description": _body[:200]}
            # Audit mendalam 7 Des 2026, S5: Telegram 429 (rate
            # limit) sebelumnya langsung dikembalikan sebagai gagal
            # tanpa backoff — pesan hilang dan broadcast berhenti di
            # tengah jalan.
            # Audit mendalam kedua 7 Des 2026, S-C: JANGAN tidur di
            # sini — tg_call memegang _TG_CONN_LOCK saat memanggil
            # ini, tidur s.d. 60 detik memacetkan SEMUA kiriman.
            # Kembalikan 429 + retry_after; tg_call yang tidur +
            # coba lagi DI LUAR lock (send) / loop utama yang tidur
            # (getUpdates).
            if getattr(resp, "status", 200) == 429 and attempt == 0:
                _wait = 5
                try:
                    _wait = int((_parsed.get("parameters") or {}).get("retry_after") or 5)
                except Exception:
                    pass
                _wait = max(1, min(60, _wait))
                log("tg %s 429, retry_after %ss" % (method, _wait))
                return {"ok": False, "error_code": 429,
                        "description": _parsed.get("description") or "Too Many Requests",
                        "retry_after": _wait}
            return _parsed
        except Exception as e:
            _tg_drop_conn(kind)
            # Idempotent: selalu retry sekali. Kirim: retry sekali HANYA
            # kalau koneksi mati — request hampir pasti belum diproses
            # server, jadi tidak menduplikasi pesan.
            _dead = isinstance(e, _CONN_DEAD_ERRORS)
            if attempt == 1 or (not _idempotent and not _dead):
                log("tg %s error %s" % (method, e))
                return {"ok": False, "description": str(e)}
            log("tg %s koneksi mati (%s), coba lagi di koneksi baru" % (method, e))


def tg_call(method, params=None, timeout=30, conn_kind="send"):
    body = json.dumps(params or {}).encode()
    if method == "getUpdates":
        return _tg_post("poll", method, body, "application/json",
                        timeout=timeout)
    _lock = _tg_conn_locks.get(conn_kind) or _TG_CONN_LOCK
    with _lock:
        _res = _tg_post(conn_kind, method, body, "application/json",
                        timeout=timeout)
    # Audit mendalam kedua 7 Des 2026, S-C: 429 ditangani DI LUAR
    # lock — tidur retry_after lalu coba sekali lagi (koneksi send
    # tidak dipegang selama tidur, kiriman lain tetap jalan).
    if isinstance(_res, dict) and _res.get("error_code") == 429:
        _wait = 5
        try:
            _wait = int(_res.get("retry_after") or 5)
        except Exception:
            pass
        _wait = max(1, min(60, _wait))
        log("tg %s 429, tunggu %ss di luar lock lalu coba lagi" % (method, _wait))
        time.sleep(_wait)
        with _lock:
            return _tg_post(conn_kind, method, body, "application/json",
                            timeout=timeout)
    return _res


def send_message(chat_id, text, reply_markup=None, parse_mode=None,
                 _conn_kind="send"):
    # Mode bahasa EN: terjemahkan teks+ tombol untuk penerima EN;
    # pengguna ID no-op persis (lihat _outgoing).
    text, reply_markup = _outgoing(chat_id, text, reply_markup)
    params = {"chat_id": chat_id, "text": text, "disable_web_page_preview": True}
    if reply_markup:
        params["reply_markup"] = reply_markup
    if parse_mode:
        params["parse_mode"] = parse_mode
    return tg_call("sendMessage", params, conn_kind=_conn_kind)


def _send_multipart(method, chat_id, field, filename, data_bytes, ctype, caption=None, reply_markup=None, parse_mode=None, message_effect_id=None):
    """Kirim file lewat multipart/form-data (stdlib saja, tanpa requests).
    message_effect_id (Bot API 7.4+): efek layar penuh (misal confetti)
    — hanya berlaku untuk pesan BARU, bukan edit."""
    caption, reply_markup = _outgoing(chat_id, caption, reply_markup)
    import mimetypes
    import uuid
    boundary = uuid.uuid4().hex
    parts = []
    parts.append(("--" + boundary).encode())
    parts.append(("Content-Disposition: form-data; name=\"chat_id\"").encode())
    parts.append(b"")
    parts.append(str(chat_id).encode())
    parts.append(("--" + boundary).encode())
    parts.append(("Content-Disposition: form-data; name=\"%s\"; filename=\"%s\"" % (field, filename)).encode())
    parts.append(("Content-Type: %s" % (ctype or mimetypes.guess_type(filename)[0] or "application/octet-stream")).encode())
    parts.append(b"")
    parts.append(data_bytes)
    if caption:
        parts.append(("--" + boundary).encode())
        parts.append(("Content-Disposition: form-data; name=\"caption\"").encode())
        parts.append(b"")
        parts.append(caption.encode())
    if parse_mode:
        parts.append(("--" + boundary).encode())
        parts.append(("Content-Disposition: form-data; name=\"parse_mode\"").encode())
        parts.append(b"")
        parts.append(parse_mode.encode())
    if reply_markup:
        parts.append(("--" + boundary).encode())
        parts.append(("Content-Disposition: form-data; name=\"reply_markup\"").encode())
        parts.append(b"")
        parts.append(json.dumps(reply_markup).encode())
    if message_effect_id:
        parts.append(("--" + boundary).encode())
        parts.append(("Content-Disposition: form-data; name=\"message_effect_id\"").encode())
        parts.append(b"")
        parts.append(str(message_effect_id).encode())
    parts.append(("--" + boundary + "--").encode())
    parts.append(b"")
    body = b"\r\n".join(parts)
    with _TG_CONN_LOCK:
        return _tg_post("send", method, body,
                        "multipart/form-data; boundary=" + boundary, timeout=60)


def send_photo(chat_id, path, caption=None, reply_markup=None, parse_mode=None, message_effect_id=None):
    # (audit 2 Des 2026, S21): baca file dibungkus try/except
    # FileNotFoundError — file QR yang hilang (misal terhapus /tmp)
    # tidak boleh melempar ke pemanggil, balik {"ok": False} supaya
    # pemanggil jatuh ke jalur fallback (link bayar / teks).
    try:
        with open(path, "rb") as f:
            data = f.read()
    except FileNotFoundError:
        log("send_photo: file tidak ada %s" % path)
        return {"ok": False, "description": "file tidak ada: %s" % path}
    except Exception as e:
        log("send_photo baca %s gagal: %s" % (path, e))
        return {"ok": False, "description": str(e)}
    return _send_multipart("sendPhoto", chat_id, "photo",
                           os.path.basename(path), data, "image/jpeg", caption,
                           reply_markup=reply_markup, parse_mode=parse_mode,
                           message_effect_id=message_effect_id)


# Cache file_id foto yang sama dan dikirim berulang (banner /start dan
# QRIS statis), 30 Nov 2026. Sebelumnya banner.jpg (96KB) di-upload
# ulang di tiap /start lewat koneksi lambat server Muse. Dengan file_id,
# kiriman ke-2 dan seterusnya cuma satu panggilan JSON kecil.
_PHOTO_FILE_ID_CACHE = os.path.join(BASE_DIR, "photo_file_ids.json")


def _load_photo_file_ids():
    # Pakai _load_json (lock + aman) supaya dua thread tidak saling
    # timpa cache (audit, temuan S5).
    return _load_json(_PHOTO_FILE_ID_CACHE, {})


def _save_photo_file_ids(cache):
    # Pakai _save_json (lock + tulis atomik) (audit, temuan S5).
    try:
        _save_json(_PHOTO_FILE_ID_CACHE, cache)
    except Exception as e:
        log("simpan photo file_id gagal: %s" % e)


def _photo_file_id_from_result(res):
    try:
        photos = res.get("result", {}).get("photo") or []
        if photos:
            return photos[-1].get("file_id")
    except Exception:
        pass
    return None


def send_photo_cached(chat_id, path, caption=None, reply_markup=None, parse_mode=None, message_effect_id=None):
    """Kirim foto yang sama berulang kali: pakai file_id tersimpan kalau
    ada (tanpa upload ulang); kalau belum ada, upload lalu simpan
    file_id-nya. Kalau kirim pakai file_id gagal, upload ulang.
    message_effect_id (Bot API 7.4+): efek layar penuh (misal confetti)
    — hanya berlaku untuk pesan BARU; kalau efek tidak valid, coba lagi
    tanpa efek supaya foto tetap terkirim."""
    caption, reply_markup = _outgoing(chat_id, caption, reply_markup)
    cache = _load_photo_file_ids()
    key = os.path.basename(path)
    fid = cache.get(key)
    if fid:
        params = {"chat_id": chat_id, "photo": fid}
        if caption:
            params["caption"] = caption
        if reply_markup:
            params["reply_markup"] = reply_markup
        if parse_mode:
            params["parse_mode"] = parse_mode
        if message_effect_id:
            params["message_effect_id"] = message_effect_id
        res = tg_call("sendPhoto", params)
        if res.get("ok"):
            return res
        if message_effect_id and "message effect" in str(res.get("description") or "").lower():
            # Efek tidak valid -> coba lagi tanpa efek.
            params.pop("message_effect_id", None)
            res = tg_call("sendPhoto", params)
            if res.get("ok"):
                return res
        log("sendPhoto file_id gagal, upload ulang: %s" % res.get("description"))
    res = send_photo(chat_id, path, caption=caption, reply_markup=reply_markup,
                     parse_mode=parse_mode, message_effect_id=message_effect_id)
    if not res.get("ok") and message_effect_id:
        # Efek tidak valid saat upload -> coba lagi tanpa efek.
        log("sendPhoto efek %s gagal, coba tanpa efek" % message_effect_id)
        res = send_photo(chat_id, path, caption=caption, reply_markup=reply_markup,
                         parse_mode=parse_mode)
    if res.get("ok"):
        fid2 = _photo_file_id_from_result(res)
        if fid2:
            cache[key] = fid2
            _save_photo_file_ids(cache)
    return res


def send_document(chat_id, path, caption=None):
    # (audit 2 Des 2026, S21): sama seperti send_photo — file hilang
    # balik {"ok": False}, bukan exception.
    try:
        with open(path, "rb") as f:
            data = f.read()
    except FileNotFoundError:
        log("send_document: file tidak ada %s" % path)
        return {"ok": False, "description": "file tidak ada: %s" % path}
    except Exception as e:
        log("send_document baca %s gagal: %s" % (path, e))
        return {"ok": False, "description": str(e)}
    return _send_multipart("sendDocument", chat_id, "document",
                           os.path.basename(path), data, "text/plain", caption)


def send_qris_photo(chat_id, caption, parse_mode=None):
    """Kirim gambar QRIS statis (qris.jpg/png di folder bot) + caption.
    Balik hasil tg_call apa adanya, supaya pemanggil bisa ambil
    message_id foto QRIS-nya (untuk dihapus saat batal). Kalau file
    tidak ada, balik {"ok": False} supaya pemanggil fallback ke teks."""
    for name in ("qris.jpg", "qris.jpeg", "qris.png"):
        path = os.path.join(BASE_DIR, name)
        if os.path.isfile(path):
            return send_photo_cached(chat_id, path, caption=caption,
                                     parse_mode=parse_mode)
    return {"ok": False, "description": "file qris tidak ada"}


def inline_keyboard(rows):
    # rows: list of list of (text, callback_data) atau (text, url, "url").
    # Elemen ke-3 opsional: "primary" (biru), "success" (hijau),
    # "danger" (merah) — warna tombol Bot API 9.4+, ala supplier MM.
    # Bentuk 4 elemen (text, url, "url", style) memberi warna pada
    # tombol URL juga: "style" adalah field independen di Bot API
    # (boleh dipakai bersama "url").
    # "copy" — tombol salin (Bot API 7.0+): ketuk tombol langsung
    # menyalin teks ke papan klip, tanpa callback ke bot. Satu-satunya
    # cara salin satu ketuk di HP Android, karena blok kode <pre> di
    # Android TIDAK punya ikon salin dan tidak bisa diklik salin
    # (Sendy 1 Des 2026, screenshot: tidak ada menu salin di kanan
    # atas blok kode di Android, beda dengan Telegram Web).
    # Tanpa style, tombol tampil transparan (default aplikasi).
    kb = []
    for row in rows:
        line = []
        for item in row:
            if len(item) == 4 and item[2] == "url" and item[3] in ("primary", "success", "danger"):
                line.append({"text": item[0], "url": item[1],
                             "style": item[3]})
            elif len(item) == 3 and item[2] == "url":
                line.append({"text": item[0], "url": item[1]})
            elif len(item) == 3 and item[2] == "copy":
                line.append({"text": item[0],
                             "copy_text": {"text": str(item[1])}})
            elif len(item) == 3 and item[2] in ("primary", "success", "danger"):
                line.append({"text": item[0], "callback_data": item[1],
                             "style": item[2]})
            else:
                line.append({"text": item[0], "callback_data": item[1]})
        kb.append(line)
    return {"inline_keyboard": kb}


def _regular_out_of_stock(products):
    """True kalau ada Regular 1/3/7 Hari yang bisa di-pre-order tapi
    stoknya habis (perapihan beranda, Sendy 7 Des 2026 22:00 WIB):
    produk tersedia, tidak dijeda, dan stok efektif di bawah minimum
    order. Produk maintenance/dijeda tidak dihitung, karena Pre-Order
    tidak bisa dibuat untuknya. products=None -> False (tanpa data
    katalog, tombol Pre-Order tidak ditampilkan)."""
    if not products:
        return False
    for pid in ("regular_1d", "regular_3d", "regular_7d"):
        p = find_product(products, pid)
        if not p or not p.get("available"):
            continue
        if is_paused(pid):
            continue
        if (p.get("stock") or 0) < MIN_GSUITE_QTY:
            return True
    return False


def main_menu_keyboard(chat_id=None, products=None):
    # Beranda dirapikan (Sendy 7 Des 2026 22:00 WIB): dari 10+ tombol
    # jadi 5 — Order, Saldo Saya, Langganan, Info,
    # Akun Saya. Tombol GSuite X Payment DIHAPUS dari beranda (GXP
    # sudah ada di dalam layar Order). History, Testimoni, Settings,
    # dan Refresh Stok pindah ke menu "Akun Saya" (tukar posisi
    # Testimoni/Langganan, Sendy 8 Des 2026 11:53 WIB). S&K pindah ke
    # dalam Info. Pre-Order HANYA tampil kalau ada Regular yang
    # stoknya habis (products harus dipasok pemanggil yang sudah
    # punya katalog, mis. show_menu; tanpa products, tombol itu
    # tidak tampil). Warna tombol (Bot API 9.4+): aksi utama hijau
    # (success), sisanya biru (primary), persis pola supplier.
    # Label ikut bahasa pengguna (mode EN, Sendy 11 Des 2026);
    # callback data lama tidak berubah.
    # Beranda disederhanakan (Sendy 17 Des 2026, preview disetujui):
    # Pre-Order + Langganan pindah ke menu Order paling bawah,
    # Akun Saya + Bahasa/Language pindah ke Setting Akun paling
    # bawah. Beranda tinggal Order, Saldo Saya, Info, Setting
    # Akun, Giveaway.
    # Beranda dirapikan lagi (Sendy 17 Des 2026 sore, preview
    # disetujui): tombol Order jadi ⚡ Beli (EN: ⚡ Buy; emoji
    # keranjang 🛒 tenggelam di tombol hijau, diganti ⚡ yang
    # kontras), Info berdampingan di kanan Saldo Saya. Setting
    # Akun dan Giveaway tetap satu baris penuh masing-masing.
    rows = [
        [(t(chat_id, "menu_order"), "order", "success")],
        [(t(chat_id, "menu_balance"), "saldo", "primary"),
         (t(chat_id, "menu_info"), "info", "primary")],
        [(t(chat_id, "menu_settings"), "settings", "primary")],
    ]
    # Tombol Giveaway (Sendy 9 Des 2026 19:37 WIB): layar info
    # giveaway harian, paling bawah, biru.
    rows.append([(t(chat_id, "menu_giveaway"), "giveaway", "primary")])
    # Tombol TopNod DIHAPUS (Sendy 11 Des 2026 04:07 WIB: jasa TopNod
    # ditutup total, bot @topnodreff_bot dimatikan). Jangan pasang lagi
    # kecuali Sendy yang mengangkat.
    return inline_keyboard(rows)


def edit_message(chat_id, message_id, text, reply_markup=None, parse_mode=None):
    """Edit pesan yang sudah dikirim (untuk layar toggle ringkasan dan S&K).
    Mengembalikan hasil tg_call; kalau gagal (misal teks sama), abaikan."""
    text, reply_markup = _outgoing(chat_id, text, reply_markup)
    body = {"chat_id": chat_id, "message_id": message_id, "text": text}
    if reply_markup:
        body["reply_markup"] = reply_markup
    if parse_mode:
        body["parse_mode"] = parse_mode
    return tg_call("editMessageText", body)


def delete_message(chat_id, message_id):
    """Hapus satu pesan bot. Balik hasil tg_call, gagal tidak dilempar."""
    if not message_id:
        return {"ok": False, "description": "tanpa message_id"}
    return tg_call("deleteMessage",
                   {"chat_id": chat_id, "message_id": message_id})


def edit_message_caption(chat_id, message_id, caption, reply_markup=None, parse_mode=None):
    """Edit caption foto (dipakai untuk memudarkan QRIS kalau hapus gagal)."""
    caption, reply_markup = _outgoing(chat_id, caption, reply_markup)
    body = {"chat_id": chat_id, "message_id": message_id, "caption": caption}
    if reply_markup:
        body["reply_markup"] = reply_markup
    if parse_mode:
        body["parse_mode"] = parse_mode
    return tg_call("editMessageCaption", body)


def edit_nav(chat_id, message, text, reply_markup=None, parse_mode=None,
             fallback_send=True):
    """Edit pesan yang tombolnya ditekan, ala MM: satu pesan, tidak
    menumpuk. Pesan foto -> edit caption; pesan teks -> edit teks.
    'message is not modified' dianggap sukses (tidak ada yang berubah).
    Kalau edit gagal (pesan terhapus / caption >1024), kirim pesan baru
    supaya layar tetap tampil, kecuali fallback_send=False."""
    if not message or not message.get("message_id"):
        if not fallback_send:
            return {"ok": False, "description": "tanpa message"}
        return send_message(chat_id, text, reply_markup=reply_markup,
                            parse_mode=parse_mode)
    mid = message["message_id"]
    if message.get("photo"):
        res = edit_message_caption(chat_id, mid, text, reply_markup,
                                   parse_mode=parse_mode)
    else:
        res = edit_message(chat_id, mid, text, reply_markup,
                           parse_mode=parse_mode)
    if res.get("ok"):
        return res
    if "message is not modified" in (res.get("description") or ""):
        return {"ok": True, "description": "not modified"}
    log("edit_nav gagal (%s), kirim pesan baru" % res.get("description"))
    if not fallback_send:
        return res
    return send_message(chat_id, text, reply_markup=reply_markup,
                        parse_mode=parse_mode)


def fade_qris(chat_id, order, button_message_id=None):
    """Pudarkan QRIS pesanan yang dibatalkan: hapus foto QRIS-nya, dan
    hapus pesan tombol Bayar/Batalkan-nya. Kalau hapus foto gagal
    (misal pesan sudah terlalu lama), fallback edit caption foto jadi
    teks batal supaya QRIS tidak kelihatan masih bisa dipakai.
    Dipakai di semua jalur batal, jangan cuma ubah status di orders.json.
    Nominal Total Bayar dikirim sebagai pesan teks terpisah (supaya
    <pre>-nya bisa diklik untuk salin di HP Android; di caption foto
    tidak bisa diklik, 1 Des 2026), jadi hapus juga pesan itu."""
    if not order:
        return
    qris_id = order.get("qris_message_id")
    # Idempoten per pesan (perawatan 16 Des 2026): order PO yang
    # dicoba sapuan berulang memanggil fade_qris tiap percobaan, foto
    # yang sudah terhapus gagal dihapus lagi ("message to delete not
    # found") dan log/API Telegram dihantam ratusan kali. Pesan yang
    # sama cukup di-fade sekali; QRIS regen punya message_id baru,
    # jadi fade berikutnya tetap jalan.
    if (order.get("qris_faded") and qris_id
            and order.get("qris_faded_message_id") == qris_id):
        return
    # Tandai QR sudah di-fade supaya countdown tidak lagi mengedit
    # caption pesan ini (audit 2 Des 2026, S13), dan simpan flagnya.
    order["qris_faded"] = True
    if qris_id:
        order["qris_faded_message_id"] = qris_id
    try:
        save_one_order(order)
    except Exception:
        pass
    if qris_id:
        res = delete_message(chat_id, qris_id)
        if not res.get("ok"):
            # Fallback (audit 2 Des 2026, S4): edit caption jadi penanda
            # batal DAN hapus keyboard (reply_markup kosong), supaya
            # tombol Bayar/Batalkan tidak tetap bisa diklik di QR basi.
            edit_message_caption(
                chat_id, qris_id,
                "❌ Pesanan %s dibatalkan.\nQRIS di atas sudah TIDAK BERLAKU, jangan transfer."
                % order.get("order_id"),
                reply_markup={"inline_keyboard": []})
            log("fade_qris: hapus foto %s gagal, caption diedit (%s)"
                % (qris_id, res.get("description")))
    total_id = order.get("total_message_id")
    if total_id and total_id != qris_id:
        # Fallback seperti tombol (audit 2 Des 2026, K13): kalau hapus
        # gagal, edit teksnya jadi penanda batal supaya nominal yang
        # bisa dibayar tidak tetap terlihat.
        res = delete_message(chat_id, total_id)
        if not res.get("ok"):
            edit_message(chat_id, total_id,
                         "❌ Pesanan %s dibatalkan." % order.get("order_id"),
                         reply_markup={"inline_keyboard": []})
    btn_id = order.get("qris_buttons_message_id") or button_message_id
    if btn_id and btn_id != qris_id:
        res = delete_message(chat_id, btn_id)
        if not res.get("ok"):
            edit_message(chat_id, btn_id,
                         "❌ Pesanan %s dibatalkan." % order.get("order_id"),
                         reply_markup={"inline_keyboard": []})


def cancel_pending_order(chat_id, button_message_id=None):
    """Batalkan pesanan aktif pembeli: status jadi cancelled, QRIS
    dipudarkan lewat fade_qris, lalu kembalikan order-nya (atau None
    kalau tidak ada pesanan aktif). Satu fungsi untuk /batal dan tombol
    Batalkan, supaya keduanya berperilaku sama. Sebelum membatalkan
    order yang sedang menunggu pembayaran (QRIS otomatis/crypto),
    cek sekali lagi apakah pembeli sudah membayar: kalau sudah terbayar,
    TOLAK pembatalan (uang sudah masuk, akun sedang dibuat) dan beri
    tahu pembeli — jangan sampai uang masuk tapi akun tidak dibuat
    (audit 1 Des 2026, temuan T2). Aturan Sendy 2 Des 2026: begitu uang
    sudah masuk (DANA/ShopeePay), pembeli TIDAK BISA batalkan order
    lagi — order placing_order (lagi diproses ke supplier) dan
    awaiting_admin yang sudah dibayar (auto_paid) selalu ditolak
    batalnya. Kalau ditolak, status order TIDAK diubah dan pemanggil
    harus mengecek status == 'cancelled' dulu.
    FAIL CLOSED (audit 2 Des 2026, K6): kalau cek bayar gateway gagal
    (error/timeout), pembatalan DITOLAK — jangan anggap "tidak bisa
    dicek" = "belum bayar". Cek SEMUA token Karuhun (aktif + lama dari
    regen), bukan cuma token aktif. Sebelum menyimpan, muat fresh di
    bawah lock dan cek ulang status (anti-TOCTOU): kalau status sudah
    berubah (misal poll thread baru saja memenuhi order), batalkan
    penolakan."""
    orders = load_orders()
    order = find_pending_order(orders, chat_id)
    if not order:
        return None
    st = order.get("status")
    if st in ("awaiting_karuhun", "awaiting_ipaymu", "awaiting_2328"):
        _state = "unknown"
        try:
            if st == "awaiting_karuhun":
                _state, _txid, _ = _karuhun_check_any_paid(order)
            elif st == "awaiting_ipaymu" and order.get("ipaymu_trx_id"):
                res = ipaymu_check_transaction(order["ipaymu_trx_id"])
                if not res.get("ok"):
                    _state = "unknown"
                else:
                    _, data = _ipaymu_status(res.get("json"))
                    _state, _txid = gateway_payment_state(data)
            elif st == "awaiting_2328":
                info = pay2328_get_payment(order["order_id"])
                if not info:
                    _state = "unknown"
                elif info.get("payment_status") in ("paid", "overpaid"):
                    _state = "paid"
                else:
                    _state = "unpaid"
        except Exception as e:
            log("cek bayar sebelum batal %s gagal: %s" % (order.get("order_id"), e))
            _state = "unknown"
        if _state == "paid":
            send_message(chat_id,
                         "Pembayaran pesanan %s sudah masuk, akun sedang dibuat. "
                         "Pesanan tidak bisa dibatalkan lagi." % order["order_id"])
            return order
        if _state == "unknown":
            send_message(chat_id,
                         "Pembayaran pesanan %s tidak bisa dicek sekarang, "
                         "coba batalkan lagi sebentar lagi." % order["order_id"])
            if ADMIN_CHAT_ID:
                send_message(ADMIN_CHAT_ID,
                             "⚠️ Pembeli %s mencoba batalkan order %s tapi cek bayar gateway gagal "
                             "(tidak bisa dipastikan). Pembatalan ditolak sementara." % (
                                 chat_id, order["order_id"]))
            return order
    # Aturan Sendy 2 Des 2026: begitu uang sudah masuk, pembeli TIDAK
    # BISA batalkan order lagi. placing_order = sudah dibayar dan lagi
    # diproses ke supplier; awaiting_admin + auto_paid = sudah dibayar
    # (Karuhun/iPaymu) tapi menunggu saldo reseller cukup. Keduanya
    # ditolak batalnya. Order Manual yang belum dikonfirmasi admin
    # (awaiting_admin tanpa auto_paid) dan yang belum dibayar tetap
    # bisa dibatalkan seperti biasa.
    if st == "placing_order" or (st == "awaiting_admin" and order.get("auto_paid")):
        send_message(chat_id,
                     "Pembayaran pesanan %s sudah masuk, akun sedang dibuat. "
                     "Pesanan tidak bisa dibatalkan lagi." % order["order_id"])
        return order
    # Anti-TOCTOU: muat fresh di bawah lock, cek ulang status TEPAT
    # sebelum menyimpan. Kalau status sudah berubah jadi placing_order /
    # done / failed_api (poll thread memenuhi order di antara cek bayar
    # dan simpan), JANGAN batalkan.
    # Audit mendalam 7 Des 2026, S8: pesan Telegram JANGAN dikirim
    # sambil memegang DATA_LOCK (pengiriman lambat = semua thread lain
    # yang butuh lock ikut tertahan). Di dalam lock hanya diputuskan
    # hasilnya; pesannya dikirim setelah lock dilepas.
    _outcome = None  # None = batalkan; "paid" / "proof" / "failed" / "gone"
    with DATA_LOCK:
        fresh_orders = load_orders()
        fresh = find_order(fresh_orders, order["order_id"])
        if not fresh:
            return None
        fst = fresh.get("status")
        if fst in ("placing_order", "done", "delivery_failed"):
            _outcome = "paid"
        elif fst == "awaiting_admin" and fresh.get("auto_paid"):
            _outcome = "paid"
        # (audit 2 Des 2026, T20): bukti bayar sudah diterima (manual)
        # berarti admin mungkin sedang memeriksa/konfirmasi. Tolak
        # cancel supaya tidak balapan dengan konfirmasi admin, dan
        # kabari admin kalau pembeli mencoba membatalkan.
        elif fst == "awaiting_admin" and fresh.get("proof_received_at"):
            _outcome = "proof"
        elif fst == "failed_api":
            # (Sendy 2 Des 2026 23:09: tidak ada retry lagi) — order
            # gagal langsung dikredit ke dompet; batal tidak perlu
            # menunggu sapuan kredit.
            _outcome = "failed"
        elif fst not in ("awaiting_proof", "awaiting_ipaymu", "awaiting_karuhun",
                         "awaiting_2328", "awaiting_admin", "awaiting_payment_choice"):
            # Sudah terminal (cancelled/expired/failed_stock/rejected):
            # tidak ada yang dibatalkan.
            _outcome = "gone"
        else:
            fresh["status"] = "cancelled"
            fresh["cancelled_at"] = int(time.time())
            save_one_order(fresh)
            order = fresh
    if _outcome == "paid":
        send_message(chat_id,
                     "Pembayaran pesanan %s sudah masuk, akun sedang dibuat. "
                     "Pesanan tidak bisa dibatalkan lagi." % order["order_id"])
        return order
    if _outcome == "proof":
        send_message(chat_id,
                     "Bukti bayar pesanan %s sudah diterima admin, pesanan tidak bisa dibatalkan lagi. "
                     "Tunggu konfirmasi admin." % order["order_id"])
        if ADMIN_CHAT_ID:
            send_message(ADMIN_CHAT_ID,
                         "⚠️ Pembeli mencoba membatalkan order %s SETELAH bukti bayar dikirim. "
                         "Cancel ditolak; order tetap menunggu konfirmasi." % order["order_id"])
        return order
    if _outcome == "failed":
        send_message(chat_id,
                     "Pesanan %s gagal diproses supplier. Uangnya akan masuk ke dompet kamu, "
                     "bisa dipakai order lagi. Permintaan batal kamu sudah diteruskan ke admin." % order["order_id"])
        if ADMIN_CHAT_ID:
            send_message(ADMIN_CHAT_ID,
                         "⚠️ Pembeli meminta batal order %s (status failed_api, uang dikredit ke dompet, tidak ada retry). "
                         "Kalau mau batalkan, pakai /resetorder %s." % (order["order_id"], order["order_id"]))
        return order
    if _outcome == "gone":
        return order
    fade_qris(chat_id, order, button_message_id=button_message_id)
    return order


# ---------------- MM Project API ----------------

def mm_request(method, path, body=None, timeout=30, need_key=True):
    """Panggil API MM. Balik {"ok", "status", "json"} atau
    {"ok": False, "error": {...}} (status kadang ada di situ juga).
    Perbaikan (audit 2 Des 2026, T23): kode status dibedakan, bukan
    disamaratakan jadi "gagal". GET yang aman di-retry untuk 429/5xx
    dengan backoff dan menghormati Retry-After; 401 (MM_API_KEY salah)
    bukan loop retry yang menghadap pembeli — admin dikabari sekali
    (throttle 1 jam) dan pemanggil mendapat error yang jelas."""
    if need_key and not MM_API_KEY:
        _alert_mm_key_missing()
        return {"ok": False, "error": {"code": "no_api_key",
                                        "message": "MM_API_KEY belum diisi di .env"}}
    url = MM_BASE + path
    data = json.dumps(body).encode() if body is not None else None
    safe_get = (method == "GET")
    max_attempts = 3 if safe_get else 1
    for attempt in range(max_attempts):
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Content-Type", "application/json")
        req.add_header("User-Agent", "gsuite-bot/1.0")
        if need_key:
            req.add_header("X-API-Key", MM_API_KEY)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return {"ok": True, "status": resp.status,
                        "json": json.loads(resp.read().decode())}
        except urllib.error.HTTPError as e:
            try:
                payload = json.loads(e.read().decode())
            except Exception:
                payload = {"success": False, "error": {"code": "http_%s" % e.code,
                                                        "message": ""}}
            if e.code == 401:
                _alert_mm_key_invalid()
                return {"ok": False, "status": 401, "json": payload}
            if safe_get and e.code in (429, 500, 502, 503, 504) and attempt < max_attempts - 1:
                retry_after = e.headers.get("Retry-After") if e.headers else None
                try:
                    wait = float(retry_after)
                except Exception:
                    wait = None
                if wait is None:
                    wait = min(2 ** attempt, 8)
                wait = max(0.5, min(wait, 30))
                log("mm_request %s %s -> %s, retry dalam %ss (percobaan %s/%s)"
                    % (method, path, e.code, wait, attempt + 1, max_attempts))
                time.sleep(wait)
                continue
            return {"ok": False, "status": e.code, "json": payload}
        except Exception as e:
            if safe_get and attempt < max_attempts - 1:
                wait = min(2 ** attempt, 8)
                log("mm_request %s %s error jaringan %s, retry dalam %ss"
                    % (method, path, e, wait))
                time.sleep(wait)
                continue
            return {"ok": False, "error": {"code": "network", "message": str(e)}}


def _alert_mm_key_missing():
    """Alert admin kalau MM_API_KEY kosong, throttle 1x/jam (S10)."""
    if time.time() - _MM_KEY_ALERT_AT[0] <= 3600:
        return
    _MM_KEY_ALERT_AT[0] = time.time()
    msg = "⚠️ MM_API_KEY kosong di .env. Bot tidak bisa order ke supplier. Isi key lalu restart bot."
    log(msg)
    if ADMIN_CHAT_ID:
        send_message(ADMIN_CHAT_ID, msg)


def _alert_mm_key_invalid():
    """Alert admin kalau MM menolak key (401), throttle 1x/jam (T23)."""
    if time.time() - _MM_KEY_ALERT_AT[0] <= 3600:
        return
    _MM_KEY_ALERT_AT[0] = time.time()
    msg = "⚠️ MM_API_KEY ditolak supplier (401). Bot tidak bisa order. Periksa/ganti key di .env lalu restart bot."
    log(msg)
    if ADMIN_CHAT_ID:
        send_message(ADMIN_CHAT_ID, msg)


def get_products(force=False):
    """GET /products publik, tanpa key. Cache 180 detik (3 menit).
    Cache dijaga lock dan selalu dikembalikan sebagai DEEP COPY (audit
    2 Des 2026, S18): pemanggil (mis. fulfill) boleh mengubah dict
    produknya tanpa meracuni cache. Kalau fetch gagal, kembalikan cache
    basi beserta usianya (T21), bukan None, supaya pembeli tidak langsung
    diblokir karena glitch jaringan sesaat."""
    import copy as _copy
    now = time.time()
    with DATA_LOCK:
        _cached = _products_cache["data"]
        _cached_at = _products_cache["at"]
        _fail_until = _products_cache.get("fail_until", 0)
    if not force and _cached and now - _cached_at < _PRODUCTS_CACHE_TTL:
        return _copy.deepcopy(_cached)
    # Circuit breaker: supplier baru saja gagal — jangan bakar waktu di
    # jaringan, langsung pakai cache basi supaya handler tetap jawab.
    # Tanpa cache, kembalikan None langsung (sama seperti fetch gagal).
    if now < _fail_until:
        return _copy.deepcopy(_cached) if _cached else None
    try:
        req = urllib.request.Request(PRODUCTS_URL, headers={"User-Agent": "gsuite-bot/1.0"})
        # R-1: pakai _urlopen_with_retry — blip jaringan tidak langsung
        # menggagalkan pemuatan katalog.
        _raw, _err = _urlopen_with_retry(req, 30)
        if _raw is None:
            raise ValueError("katalog tidak bisa dibaca: %s" % _err)
        payload = json.loads(_raw.decode())
        # Semua parsing di dalam try + validasi bentuk (T21): API yang
        # mengembalikan string/list/corrupt tidak boleh melempar di sini.
        if not isinstance(payload, dict):
            raise ValueError("payload produk bukan dict: %r" % type(payload).__name__)
        data = payload.get("data")
        if not isinstance(data, dict):
            raise ValueError("data produk bukan dict: %r" % type(data).__name__)
        products = data.get("products") or []
        if not isinstance(products, list):
            raise ValueError("products bukan list: %r" % type(products).__name__)
        # Audit mendalam 7 Des 2026, S2: validasi per elemen — satu
        # produk korup (bukan dict, tanpa id, stok/harga bukan angka)
        # tidak boleh meracuni katalog atau melempar di effective_stock
        # / layar menu. Elemen jelek dilewati, angka korup jadi 0
        # (fail-closed: produk tampil habis, bukan crash).
        _clean = []
        for _p in products:
            if not isinstance(_p, dict) or not _p.get("id"):
                log("get_products: elemen produk dilewati (bukan dict / tanpa id): %r"
                    % type(_p).__name__)
                continue
            for _k in ("stock", "price_per_account"):
                _v = _p.get(_k)
                if _v is not None:
                    _p[_k] = _safe_int(_v, 0)
            _clean.append(_p)
        products = _clean
    except Exception as e:
        log("get_products error %s" % e)
        with DATA_LOCK:
            _products_cache["fail_until"] = time.time() + _PRODUCTS_FAIL_WINDOW
            _stale = _products_cache["data"]
            _stale_at = _products_cache["at"]
        if _stale:
            log("get_products: pakai cache basi (umur %ss)" % int(now - _stale_at))
            return _copy.deepcopy(_stale)
        # Memori kosong (mis. baru restart) + supplier down: coba cache
        # katalog di disk dari fetch sukses terakhir, supaya menu tetap
        # tampil berisi. File korup / tidak ada -> None seperti semula.
        _disk = _load_json(PRODUCTS_CACHE_FILE, [])
        if isinstance(_disk, list) and _disk:
            log("get_products: pakai cache katalog disk (%d produk)" % len(_disk))
            with DATA_LOCK:
                _products_cache["data"] = _disk
                _products_cache["at"] = now
            return _copy.deepcopy(_disk)
        return None
    # Simpan stok ASLI supplier dulu (raw_stock) sebelum dibatasi saldo.
    # Restock/broadcast pakai raw_stock supaya topup/order (saldo naik turun)
    # tidak memicu broadcast "STOK GSUITE READY" berkali-kali (Sendy 1 Des 2026).
    for p in products:
        p["raw_stock"] = p.get("stock") or 0
    # Stok yang ditampilkan dibatasi saldo reseller (Sendy 1 Des 2026):
    # pembeli tidak boleh lihat stok besar padahal saldo kecil.
    # Saldo diambil dari snapshot (di-refresh tiap 3 menit oleh sync stok);
    # kalau belum ada snapshot, tampilkan stok MM apa adanya.
    # Sejak 6 Des 2026 (PO Regular): saldo dikurangi dulu cadangan modal
    # PO yang menunggu, supaya stok yang sudah dipesan PO tidak tampil
    # bisa dibeli order biasa.
    balance = load_balance_snapshot()
    if balance is not None:
        # Kunci cadangan dompet sementara (18 Des 2026): stok tampil
        # juga dikurangi cadangan dompet supaya pembeli QRIS tidak
        # melihat stok yang modalnya sudah dikunci untuk dompet.
        balance = max(0, int(balance) - po_committed_modal()
                      - _wallet_reserve_lock_modal())
        for p in products:
            p["stock"] = effective_stock(p, balance)
    # Peringatan harga jual vs modal live (audit 2 Des 2026, S22):
    # kalau harga jual <= modal, tiap akun yang terjual RUGI. Kabari admin
    # (throttle 1 jam per produk) supaya harga segera diperbaiki.
    for p in products:
        # Check the (single, flat) sell price; if it is <= modal, every
        # account sold LOSES money. One price for all users since
        # 9 Dec 2026 (grandfathered tier removed).
        _sell = SELL_PRICE_PER_ACCOUNT.get(p.get("id"))
        _modal = p.get("modal_price")
        if _sell is not None and _modal is not None and _sell <= _modal:
            _pid = p.get("id")
            if now - _SELL_BELOW_MODAL_ALERT.get(_pid, 0) > 3600:
                _SELL_BELOW_MODAL_ALERT[_pid] = now
                _msg = ("⚠️ HARGA JUAL <= MODAL: %s jual %s, modal live %s. "
                        "Tiap akun terjual RUGI. Perbaiki harga di kode bot."
                        % (_pid, rp(_sell), rp(_modal)))
                log(_msg)
                if ADMIN_CHAT_ID:
                    send_message(ADMIN_CHAT_ID, _msg)
    # Tulis data DULU baru timestamp, supaya pembaca tidak pernah
    # mendapat timestamp baru dengan data lama (audit, temuan S6).
    # Fetch sukses juga mereset circuit breaker.
    with DATA_LOCK:
        _products_cache["data"] = products
        _products_cache["at"] = now
        _products_cache["fail_until"] = 0
    # Simpan juga ke disk (best-effort): menu tetap berisi setelah
    # restart walaupun supplier sedang down. Hanya katalog tak kosong.
    if products:
        try:
            _save_json(PRODUCTS_CACHE_FILE, products)
        except Exception:
            pass
    return _copy.deepcopy(products)


def get_domains(force=False):
    """GET /domains publik, tanpa key. Cache 10 menit.
    Sama seperti get_products: cache ber-lock + deep copy (S18), fetch
    gagal kembalikan cache basi (T21), parsing di dalam try + validasi
    bentuk."""
    import copy as _copy
    now = time.time()
    with DATA_LOCK:
        _cached = _domains_cache["data"]
        _cached_at = _domains_cache["at"]
    if not force and _cached is not None and now - _cached_at < 600:
        return _copy.deepcopy(_cached)
    try:
        res = mm_request("GET", "/domains", timeout=30, need_key=False)
        if not res.get("ok"):
            raise ValueError("mm_request gagal: %s" % (res.get("json") or res.get("error")))
        payload = res.get("json") or {}
        if not isinstance(payload, dict):
            raise ValueError("payload domain bukan dict: %r" % type(payload).__name__)
        data = payload.get("data")
        if not isinstance(data, dict):
            raise ValueError("data domain bukan dict: %r" % type(data).__name__)
        result = {"domains": data.get("domains") or [],
                  "by_product": data.get("by_product") or {}}
    except Exception as e:
        log("get_domains error %s" % e)
        if _cached is not None:
            log("get_domains: pakai cache basi (umur %ss)" % int(now - _cached_at))
            return _copy.deepcopy(_cached)
        return {"domains": [], "by_product": {}}
    # Tulis data DULU baru timestamp (audit, temuan S6).
    with DATA_LOCK:
        _domains_cache["data"] = result
        _domains_cache["at"] = now
    return _copy.deepcopy(result)


def find_product(products, product_id):
    for p in products or []:
        if p.get("id") == product_id:
            return p
    return None


def format_catalog(products, chat_id=None):
    """Catalog for buyers: only the SELL price and live stock.
    The supplier modal price is NEVER shown here. Prices are flat
    for all users (tier dihapus 9 Des 2026); GXP shows the LIST price."""
    if not products:
        return "Katalog sedang tidak bisa dimuat. Coba lagi sebentar lagi."
    lines = ["📦 Katalog & Harga",
             "",
             "BELI GSUITE PREMIUM - @Bahangarapan_bot",
             ""]
    for p in products:
        pid = p.get("id")
        name = p.get("name", pid)
        jual = tier_sell_price(pid)
        stock = p.get("stock")
        avail = p.get("available")
        dur = p.get("duration_days")
        dur_txt = (" - %s hari" % dur) if dur else ""
        status = "TERSEDIA stok %s" % stock if avail else "HABIS stok %s" % stock
        lines.append("%s%s" % (name, dur_txt))
        lines.append("  Harga %s/akun | Min %s akun | %s" % (
            rp(jual) if jual else "-", p.get("min_quantity"), status))
    lines += ["",
              "Cara order: /start, tekan Order, pilih jumlah dan durasi,",
              "bayar QRIS, kirim foto bukti bayar, admin konfirmasi,",
              "bot otomatis buatkan akun dan kirim ke kamu.",
              "Pembayaran QRIS dicek manual oleh admin."]
    return "\n".join(lines)


def mm_create_order(product, quantity, idempotency_key,
                    domain=None, password=None, email_style="berurut",
                    preorder=False):
    """POST /orders, sinkron, timeout 310 detik per percobaan. Total
    waktu dibatasi ~600 detik supaya satu order yang MM-nya lambat
    tidak menahan antrean sampai 33 menit (audit 1 Des 2026,
    temuan S7); sapuan berikut yang melanjutkan kalau perlu. Kuncinya sama
    (order_id) sehingga aman diulang.
    HTTP 202 (audit 2 Des 2026, K9): JANGAN re-POST buta. Kalau respons
    202 membawa trx_id, poll GET /orders/{trx_id} sampai selesai
    (done/failed) alih-alih membuat order kedua. Kalau 202 tanpa
    trx_id, tunggu lalu cek daftar order MM terbaru sebelum re-POST:
    re-POST hanya kalau dipastikan belum ada order yang terbuat,
    supaya modal tidak terpotong dua kali.
    preorder=True (GXP GPY, 3 Des 2026): akun dikirim admin manual,
    bisa berjam-jam. JANGAN poll 5 menit di sini — balik sukses
    dengan status processing supaya pemanggil langsung menandai
    preorder_waiting; sapuan berkala yang mem-poll."""
    body = {"product": product, "quantity": quantity,
            "email_style": email_style, "idempotency_key": idempotency_key}
    if domain:
        body["domain"] = domain
    if password:
        body["password"] = password
    deadline = time.time() + 600
    for attempt in range(6):
        if time.time() > deadline:
            return {"ok": False, "error": {"code": "still_processing",
                                            "message": "Order masih diproses, batas 600 detik tercapai, coba lagi siklus berikut"}}
        _posted_at = int(time.time())
        res = mm_request("POST", "/orders", body=body, timeout=310)
        if res.get("status") == 202:
            _data202 = (res.get("json") or {}).get("data") or {}
            _tid = _data202.get("trx_id")
            if _tid:
                if preorder:
                    # Pre-order: trx sudah terbuat, akun dikirim admin
                    # manual. Balik sukses dengan status processing;
                    # JANGAN poll 5 menit di sini.
                    log("order 202 pre-order, trx %s sudah terbuat, serahkan ke sapuan (percobaan %s)" % (_tid, attempt + 1))
                    return {"ok": True, "json": {"data": {"status": "processing",
                                                          "pre_order": "waiting",
                                                          "trx_id": _tid,
                                                          "product": product}}}
                # Trx sudah ada di server: poll statusnya, jangan buat baru.
                log("order 202, trx %s sudah terbuat, poll status (percobaan %s)" % (_tid, attempt + 1))
                for _ in range(15):
                    # Audit mendalam 7 Des 2026, S6: deadline keras DI
                    # DALAM loop poll — sebelumnya deadline hanya dicek
                    # di awal percobaan, jadi satu loop poll (15x20
                    # detik) bisa melewati batas 600 detik sampai 300
                    # detik dan menahan antrean fulfill.
                    if time.time() > deadline:
                        return {"ok": False, "error": {"code": "still_processing",
                                                        "message": "Order masih diproses, batas 600 detik tercapai, coba lagi siklus berikut",
                                                        "trx_id": _tid}}
                    _st, _d = _poll_mm_order_once(_tid)
                    if _st == "done":
                        return {"ok": True, "json": {"data": _d}}
                    if _st == "failed":
                        return {"ok": True, "json": {"data": _d}}
                    # processing / unknown: tunggu, jangan buang trx.
                    time.sleep(20)
                return {"ok": False, "error": {"code": "still_processing",
                                                "message": "Order %s masih diproses setelah poll, cek GET /orders/{trx_id}" % _tid,
                                                "trx_id": _tid}}
            # 202 tanpa trx_id: tunggu, lalu pastikan belum ada order
            # yang terbuat sebelum re-POST.
            log("order 202 tanpa trx_id, tunggu 20 detik lalu cek order terbaru (percobaan %s)" % (attempt + 1))
            time.sleep(20)
            _found = _mm_recent_order(product, quantity, _posted_at - 60)
            if _found:
                _tid2 = _found.get("trx_id")
                if preorder:
                    log("order 202 pre-order ternyata sudah terbuat (%s), serahkan ke sapuan" % _tid2)
                    return {"ok": True, "json": {"data": {"status": "processing",
                                                          "pre_order": "waiting",
                                                          "trx_id": _tid2,
                                                          "product": product}}}
                log("order 202 ternyata sudah terbuat (%s), poll status" % _tid2)
                for _ in range(15):
                    # Audit mendalam 7 Des 2026, S6: deadline keras DI
                    # DALAM loop poll (lihat loop di atas).
                    if time.time() > deadline:
                        return {"ok": False, "error": {"code": "still_processing",
                                                        "message": "Order masih diproses, batas 600 detik tercapai, coba lagi siklus berikut",
                                                        "trx_id": _tid2}}
                    _st, _d = _poll_mm_order_once(_tid2)
                    if _st == "done":
                        return {"ok": True, "json": {"data": _d}}
                    if _st == "failed":
                        return {"ok": True, "json": {"data": _d}}
                    time.sleep(20)
                return {"ok": False, "error": {"code": "still_processing",
                                                "message": "Order %s masih diproses setelah poll, cek GET /orders/{trx_id}" % _tid2,
                                                "trx_id": _tid2}}
            log("order 202 tanpa trx dan tidak ada order baru, re-POST (percobaan %s)" % (attempt + 1))
            continue
        if res.get("ok"):
            return res
        # Audit mendalam kedua 7 Des 2026, S-A: POST timeout / network
        # error / 5xx — order MUNGKIN sudah terbuat di MM tapi
        # responsnya hilang. JANGAN langsung return gagal (pemanggil
        # bisa mengkredit padahal order sudah jalan). Cek order
        # terbaru dulu; kalau ketemu, poll trx itu seperti jalur 202.
        # 4xx (penolakan jelas: validasi, saldo, kunci) TIDAK dicek —
        # MM pasti menolak, dan order lain di jendela itu bukan
        # order kita.
        _st = res.get("status")
        if _st is not None and int(_st) < 500:
            return res
        _found = _mm_recent_order(product, quantity, _posted_at - 60)
        if _found and _found.get("trx_id"):
            _tid3 = _found.get("trx_id")
            if preorder:
                log("order POST %s ternyata sudah terbuat (%s), serahkan ke sapuan"
                    % (res.get("error"), _tid3))
                return {"ok": True, "json": {"data": {"status": "processing",
                                                      "pre_order": "waiting",
                                                      "trx_id": _tid3,
                                                      "product": product}}}
            log("order POST %s ternyata sudah terbuat (%s), poll status"
                % (res.get("error"), _tid3))
            for _ in range(15):
                if time.time() > deadline:
                    return {"ok": False, "error": {"code": "still_processing",
                                                    "message": "Order masih diproses, batas 600 detik tercapai, coba lagi siklus berikut",
                                                    "trx_id": _tid3}}
                _st3, _d3 = _poll_mm_order_once(_tid3)
                if _st3 == "done":
                    return {"ok": True, "json": {"data": _d3}}
                if _st3 == "failed":
                    return {"ok": True, "json": {"data": _d3}}
                time.sleep(20)
            return {"ok": False, "error": {"code": "still_processing",
                                            "message": "Order %s masih diproses setelah poll, cek GET /orders/{trx_id}" % _tid3,
                                            "trx_id": _tid3}}
        return res
    return {"ok": False, "error": {"code": "still_processing",
                                    "message": "Order masih diproses setelah 6x cek, cek GET /orders/{trx_id}"}}


def mm_get_order(trx_id):
    return mm_request("GET", "/orders/" + urllib.parse.quote(trx_id), timeout=30)


def mm_get_account():
    return mm_request("GET", "/account", timeout=30)


# ---------------- iPaymu QRIS dinamis ----------------
# Implementasi mengikuti library resmi ipaymu/ipaymu-php-api:
# signature = HMAC-SHA256("POST:<va>:<sha256(body_json)>:<api_key>", key=api_key),
# header va / signature / timestamp (YmdHis), POST JSON ke /api/v2.
# Nilai None TIDAK dikirim (dokumen iPaymu: nilai null bisa merusak
# signature). Balasan iPaymu kadang pakai kunci "Status"/"Data" kapital,
# kadang "status"/"data" kecil; keduanya ditangani.

def _ipaymu_clean(body):
    return {k: v for k, v in body.items() if v is not None}


def _ipaymu_signature(body_json):
    request_body = hashlib.sha256(body_json.encode()).hexdigest().lower()
    string_to_sign = "POST:%s:%s:%s" % (IPAYMU_VA, request_body, IPAYMU_API_KEY)
    return hmac.new(IPAYMU_API_KEY.encode(), string_to_sign.encode(),
                    hashlib.sha256).hexdigest()


def _ipaymu_status(resp):
    """Balik (status, data) dari balasan iPaymu apa pun kapitalisasinya."""
    if not isinstance(resp, dict):
        return None, {}
    st = resp.get("Status", resp.get("status"))
    data = resp.get("Data", resp.get("data")) or {}
    return st, data if isinstance(data, dict) else {}


def ipaymu_request(path, body, timeout=60):
    """POST ke iPaymu v2. Balik {"ok": bool, "json": dict} atau
    {"ok": False, "error": str}. Tidak pernah melempar."""
    if not IPAYMU_ENABLED:
        return {"ok": False, "error": "iPaymu belum dikonfigurasi di .env"}
    body = _ipaymu_clean(body)
    # Samakan dengan PHP json_encode(JSON_UNESCAPED_SLASHES): tanpa spasi,
    # slash tidak di-escape, unicode di-escape (ensure_ascii default True).
    body_json = json.dumps(body, separators=(",", ":"))
    req = urllib.request.Request(
        IPAYMU_BASE + path, data=body_json.encode(), method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("va", IPAYMU_VA)
    req.add_header("signature", _ipaymu_signature(body_json))
    # Timestamp HARUS WIB (UTC+7), bukan waktu lokal server: server Altare
    # di CET (UTC+1, selisih 6 jam) dan server Muse di UTC (selisih 7 jam).
    # Library resmi PHP memakai waktu lokal server merchant (WIB); timestamp
    # yang meleset jam-an diduga penyebab iPaymu membalas HTTP 500.
    req.add_header("timestamp", time.strftime(
        "%Y%m%d%H%M%S", time.gmtime(time.time() + 7 * 3600)))
    raw, err = _urlopen_with_retry(req, timeout)
    if err is not None:
        if isinstance(err, urllib.error.HTTPError):
            try:
                payload = json.loads(err.read().decode() or "{}")
            except Exception:
                payload = {}
            st, _ = _ipaymu_status(payload)
            return {"ok": False, "error": "HTTP %s status %s: %s" % (
                err.code, st, payload.get("Message", payload.get("message", "")))}
        return {"ok": False, "error": "ipaymu request gagal: %s" % err}
    try:
        payload = json.loads(raw.decode() or "{}")
    except Exception as e:
        return {"ok": False, "error": "ipaymu request gagal: %s" % e}
    st, _ = _ipaymu_status(payload)
    if st in (200, "200"):
        return {"ok": True, "json": payload}
    return {"ok": False, "error": "ipaymu status %s: %s" % (
        st, payload.get("Message", payload.get("message", "")))}


def ipaymu_check_balance():
    return ipaymu_request("/balance", {"account": IPAYMU_VA})


def ipaymu_check_transaction(trx_id):
    return ipaymu_request("/transaction", {"transactionId": trx_id})


def _ipaymu_buyer_identity(order_id):
    """Email/telp pembeli unik per order untuk iPaymu.
    Pembeli TIDAK dimintai data pribadi (keputusan Sendy 29 Nov 01:39),
    jadi bot mengisi field wajib email/telp dengan data generik.
    Dulu satu identitas tetap (bagus@gmail.com / 08123123139, contoh
    resmi dokumen iPaymu) dipakai semua order; 29 Nov 12:33 iPaymu
    menolaknya 406 "Suspicious buyer" setelah dipakai berulang kali.
    Sekarang tiap order dapat email/telp unik yang diturunkan dari
    order_id, supaya tidak terdeteksi sebagai identitas sama yang
    dipakai berulang. Nama tetap username Telegram pembeli."""
    parts = (order_id or "GSB-XXXXXX").split("-")
    # Format baru GSB-TANGGAL-JAM-HEX_ACAK-KODE (2 Des 2026): ambil
    # segmen HEX (yang mengandung _), bukan segmen terakhir (kode
    # unik harian 001 dst berulang tiap hari, tidak unik). Format lama
    # tidak punya segmen _, jadi pakai segmen terakhir seperti dulu.
    hexpart = next((p for p in parts if "_" in p), None) or parts[-1]
    suffix = "".join(c for c in hexpart if c.isalnum()).lower() or "xxxxxx"
    email = "buyer-%s@gmail.com" % suffix
    digits = int(hashlib.sha256((order_id or "").encode()).hexdigest()[:8], 16) % 100000000
    phone = "0813%08d" % digits
    return email, phone


def ipaymu_create_qris(order):
    """Buat pembayaran QRIS dinamis untuk satu order. Balik hasil
    ipaymu_request apa adanya. QRIS berlaku 1 jam.
    (audit 2 Des 2026, T22): (1) VALIDASI amount SEBELUM memanggil
    API — amount harus > 0 dan sama dengan total beku order
    (sell_total + topup_cost + pay_fee). Kalau tidak cocok, gagal
    keras (jangan tampilkan QR dengan nominal salah ke pembeli).
    (2) Jangan pernah create dua kali untuk satu order_id tanpa
    mengecek transaksi yang ada: kalau order sudah punya trx_id live
    (belum kedaluwarsa) beserta respons create-nya, PAKAI ULANG
    transaksi itu (balik respons tersimpan) supaya retry setelah QR
    gagal terkirim tidak membuat transaksi iPaymu kedua."""
    amount = order.get("pay_total") or order.get("sell_total") or 0
    sell_total = order.get("sell_total") or 0
    topup_cost = order.get("topup_cost") or 0
    pay_fee = order.get("pay_fee") or 0
    expected = sell_total + topup_cost + pay_fee
    if not isinstance(amount, (int, float)) or int(amount) <= 0:
        log("ipaymu create %s: amount tidak valid (%r)" % (order.get("order_id"), amount))
        return {"ok": False, "error": "amount tidak valid: %r" % amount}
    if int(amount) != int(expected):
        log("ipaymu create %s: amount %s != total order %s (sell %s + topup %s + fee %s)"
            % (order.get("order_id"), amount, expected, sell_total, topup_cost, pay_fee))
        return {"ok": False, "error": "amount %s tidak cocok dengan total order %s" % (amount, expected)}
    # Reuse transaksi live yang sudah dibuat (T22).
    _trx = order.get("ipaymu_trx_id")
    _stored = order.get("ipaymu_create_json")
    _exp = order.get("ipaymu_expired_at") or 0
    if _trx and _stored and _exp and int(time.time()) < int(_exp) - 60:
        log("ipaymu create %s: pakai ulang transaksi %s (masih live)" % (order.get("order_id"), _trx))
        return {"ok": True, "json": _stored}
    # Nama pembeli dari username Telegram; buang karakter yang bisa
    # merusak signature (backtick / kutip) sesuai peringatan dokumen.
    buyer = (order.get("buyer_username") or "Pembeli").replace("`", "").replace("'", "").replace('"', "")
    buyer_email, buyer_phone = _ipaymu_buyer_identity(order.get("order_id"))
    body = {
        "account": IPAYMU_VA,
        "name": buyer or "Pembeli",
        # Email/telp pembeli: iPaymu wajib minta keduanya, tapi pembeli
        # TIDAK dimintai data pribadi (keputusan Sendy 29 Nov 01:39).
        # Dipakai data generik unik per order (lihat
        # _ipaymu_buyer_identity); identitas tetap yang sama untuk semua
        # order ditolak iPaymu 406 "Suspicious buyer" (29 Nov 12:33).
        # Bot yang memberi tahu pembeli lewat Telegram kalau sudah bayar.
        "email": buyer_email,
        "phone": buyer_phone,
        "amount": int(amount),
        "paymentMethod": "qris",
        "paymentChannel": "qris",
        "product": [order.get("product_name") or "GSuite"],
        "qty": [order.get("quantity") or 1],
        "price": [order.get("sell_each") or 0],
        "referenceId": order.get("order_id"),
        "comments": order.get("order_id"),
        # notifyUrl WAJIB menurut dokumen resmi iPaymu (tabel parameter:
        # Mandatory Y) dan dikirim library resmi di directPayment().
        # Domain ini sudah di-whitelist di dashboard iPaymu (Domain tambahan).
        # Bot tidak memakai callback (polling status), jadi URL ini hanya
        # memenuhi syarat wajib; notifikasi POST iPaymu ke halaman statis
        # ini diabaikan.
        "notifyUrl": "https://sendycrypto67-lgtm.github.io/sendy-store/",
        "expired": 1,
        "expiredType": "hours",
    }
    res = ipaymu_request("/payment/direct", body)
    if res.get("ok"):
        # Simpan trx_id + respons create SEBELUM retry apa pun (T22):
        # pemanggil menyimpan order ini; retry setelah QR gagal terkirim
        # memakai ulang transaksi yang sama (lihat reuse di atas).
        _trx2, _, _, _, _ = ipaymu_payment_fields(res.get("json"))
        if _trx2:
            order["ipaymu_trx_id"] = _trx2
            order["ipaymu_create_json"] = res.get("json")
    return res


def ipaymu_payment_fields(resp_json):
    """Ambil (transaction_id, qr_url, qr_string, payment_url, expired)
    dari balasan create payment, apa pun nama kuncinya."""
    _, data = _ipaymu_status(resp_json)
    trx = (data.get("TransactionId") or data.get("transactionId")
           or data.get("SessionID") or data.get("sessionId"))
    # iPaymu TIDAK mengembalikan QrUrl; gambar QR ada di QrImage, berupa
    # URL https://my.ipaymu.com/qris-bas... (diverifikasi tes live
    # 29 Nov 01:22, len 62). Dipakai sebagai URL QR yang diunduh.
    qr_url = (data.get("QrUrl") or data.get("qrUrl") or data.get("qr_url")
              or data.get("QrImage") or data.get("qrImage")
              or data.get("qr_image"))
    qr_str = data.get("QrString") or data.get("qrString") or data.get("qr_string")
    pay_url = data.get("Url") or data.get("url") or data.get("paymentUrl")
    expired = data.get("Expired") or data.get("expired")
    return trx, qr_url, qr_str, pay_url, expired


def ipaymu_is_paid(data):
    """True kalau status transaksi iPaymu berarti sudah dibayar.
    Nilai status persisnya diverifikasi lewat tes live; daftar ini
    menampung varian yang dipakai iPaymu (kata dan angka). Delegasi ke
    gateway_payment_state() (audit 2 Des 2026, T18) supaya Karuhun dan
    iPaymu menerima varian sukses yang sama dan nilai yang tidak
    dikenal tidak diam-diam dianggap belum bayar."""
    state, _txid = gateway_payment_state(data)
    return state == "paid"


def ipaymu_download_qr(qr_url, order_id):
    """Unduh gambar QR dari iPaymu ke /tmp. Balik path lokal atau None.
    Tolak isi yang bukan gambar (misal halaman error HTML) supaya
    pemanggil jatuh ke QrString, bukan mengirim file rusak ke pembeli.
    (audit 2 Des 2026, S21): ukuran download dibatasi 2 MB (server
    jahat/rusak tidak boleh mengisi disk), dan nama file temp acak
    (tempfile.NamedTemporaryFile) supaya dua order bersamaan tidak
    saling menimpa file yang sama."""
    try:
        req = urllib.request.Request(qr_url, method="GET")
        req.add_header("User-Agent", "gsuite-bot/1.0")
        # R-1: retry untuk blip jaringan (dulu urlopen mentah sekali).
        # Content-Type tetap dibaca dari respons (tidak tersedia di
        # _urlopen_with_retry), jadi loop retry ditulis di sini.
        raw = None
        ctype = ""
        for _attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    ctype = (r.headers.get("Content-Type") or "").split(";")[0].strip().lower()
                    # Baca maksimal 2 MB + 1 byte: kalau lebih, tolak (bukan QR).
                    raw = r.read(QR_DOWNLOAD_MAX_BYTES + 1)
                break
            except Exception:
                if _attempt == 2:
                    raise
                time.sleep(1 << _attempt)
        if len(raw) > QR_DOWNLOAD_MAX_BYTES:
            log("ipaymu download QR %s terlalu besar (>2 MB), ditolak" % order_id)
            return None
        if len(raw) < 100:
            return None
        if ctype and not ctype.startswith("image/"):
            log("ipaymu download QR %s bukan gambar (Content-Type %s)" % (order_id, ctype))
            return None
        ext = None
        if raw[:8] == b"\x89PNG\r\n\x1a\n":
            ext = "png"
        elif raw[:2] == b"\xff\xd8":
            ext = "jpg"
        elif raw[:6] in (b"GIF87a", b"GIF89a"):
            ext = "gif"
        elif raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
            ext = "webp"
        if not ext:
            log("ipaymu download QR %s bukan PNG/JPEG/GIF/WEBP" % order_id)
            return None
        # Nama file temp acak (S21): dua download bersamaan tidak
        # bentrok, dan tidak bisa ditebak/ditimpa pihak lain.
        with tempfile.NamedTemporaryFile(prefix="ipaymu_qr_", suffix="." + ext,
                                        delete=False) as _tf:
            _tf.write(raw)
            path = _tf.name
        return path
    except Exception as e:
        log("ipaymu download QR %s gagal: %s" % (order_id, e))
        return None


# Batas ukuran download gambar QR (S21): 2 MB.
QR_DOWNLOAD_MAX_BYTES = 2 * 1024 * 1024


# Tarif QRIS dinamis iPaymu (halaman harga resmi + dashboard, dicek
# 29 Nov 2026): 0,5% untuk transaksi sampai Rp100.000, 0,7% di
# atasnya, cair H+2. Akun ini pencairan H+0 (instan), tambah 1,8%:
# jadi 2,3% sampai Rp100.000 dan 2,5% di atasnya. Terbukti dari
# dashboard: order Rp2.011 dipotong Rp47 (2,3%), terima Rp1.964.
# Fee dibebankan ke pembeli seperti bot MM: pembeli bayar harga + fee,
# supaya yang diterima merchant tetap sama dengan harga jual.
IPAYMU_FEE_THRESHOLD = 100000
IPAYMU_FEE_LOW = 0.023
IPAYMU_FEE_HIGH = 0.025


def ipaymu_fee_rate(gross):
    """Tarif fee iPaymu dari nominal transaksi (yang dibayar pembeli)."""
    return IPAYMU_FEE_LOW if gross <= IPAYMU_FEE_THRESHOLD else IPAYMU_FEE_HIGH


def ipaymu_gross_up(net):
    """Dari harga jual (yang harus diterima merchant), hitung (gross,
    fee) yang harus dibayar pembeli: gross terkecil sehingga setelah
    iPaymu memotong fee dari gross, merchant tetap menerima >= net.
    Berlaku untuk SEMUA nominal: tarif dipilih dari gross-nya, bukan
    dari net, karena iPaymu mengenakan tarif dari nominal transaksi
    (order Rp100.000 yang digross-up sudah kena tarif 2,5%, bukan
    2,3%). iPaymu membulatkan fee ke atas, jadi
    gross = ceil(net / (1 - tarif))."""
    gross = (net * 1000 + 976) // 977  # tarif 2,3%
    if gross <= IPAYMU_FEE_THRESHOLD:
        return gross, gross - net
    gross = (net * 1000 + 974) // 975  # tarif 2,5%
    return gross, gross - net


def ipaymu_qr_image_local(qr_str, order_id):
    """Buat gambar QR dari QrString iPaymu langsung di server (pakai
    pustaka segno). Gambar QR jadi tidak tergantung unduhan dari server
    iPaymu yang ternyata tidak bisa diambil (tes 29 Nov 01:45: tidak
    ada gambar, hanya teks QrString). Balik path lokal atau None kalau
    segno belum terpasang (pasang: pip3 install --break-system-packages
    segno). Isi gambarnya sama persis dengan gambar iPaymu, karena
    keduanya hanya me-render QrString yang sama (terverifikasi
    round-trip encode-decode 29 Nov 01:49)."""
    if not qr_str:
        return None
    try:
        import segno
    except ImportError:
        log("segno belum terpasang, gambar QR dari unduhan iPaymu")
        return None
    try:
        path = os.path.join(tempfile.gettempdir(),
                            "ipaymu_qr_local_%s.png" % order_id)
        segno.make(qr_str, error="m").save(path, scale=8, border=2)
        return path
    except Exception as e:
        log("ipaymu buat QR lokal %s gagal: %s" % (order_id, e))
        return None


def ipaymu_poll_once():
    """Satu putaran polling order awaiting_ipaymu: bayar -> penuhi,
    kedaluwarsa -> tandai expired + kabari pembeli. Dipisah dari loop
    supaya bisa dites tanpa thread. URUTAN (audit 2 Des 2026, K10):
    cek bayar DULU, baru kedaluwarsa; grace 5 menit untuk pembayaran
    yang sedang dalam perjalanan; kalau cek gagal (unknown), jangan
    kedaluwarsakan. Muat fresh per iterasi (K12)."""
    orders = load_orders()
    now = int(time.time())
    _poll_unknown_seen = False
    for o in list(orders):
        if o.get("status") != "awaiting_ipaymu":
            continue
        fresh = find_order(load_orders(), o["order_id"])
        if not fresh or fresh.get("status") != "awaiting_ipaymu":
            continue
        o = fresh
        exp = o.get("ipaymu_expired_at") or (o.get("created_at") or 0) + 3600
        trx = o.get("ipaymu_trx_id")
        if not trx:
            continue
        res = ipaymu_check_transaction(trx)
        if not res.get("ok"):
            log("ipaymu poll %s gagal: %s" % (o["order_id"], res.get("error")))
            _poll_unknown_seen = True
            continue
        _, data = _ipaymu_status(res.get("json"))
        state, _txid = gateway_payment_state(data)
        if state == "paid":
            log("ipaymu poll %s terbayar, penuhi order" % o["order_id"])
            _queue_fulfill(o["order_id"], "ipaymu")
            # Muat ulang daftar segar (lihat karuhun_poll_once, temuan K3).
            orders = load_orders()
            continue
        if state == "unknown":
            log("ipaymu poll %s: status tidak bisa dipastikan, tunda kedaluwarsa" % o["order_id"])
            _poll_unknown_seen = True
            continue
        if now >= exp + PAYMENT_GRACE_SECONDS:
            o["status"] = "expired_ipaymu"
            save_one_order(o)
            fade_qris(o["buyer_chat_id"], o)
            send_message(o["buyer_chat_id"],
                         "QRIS pesanan %s sudah kedaluwarsa (1 jam). "
                         "Buat pesanan baru lewat /start." % o["order_id"],
                         reply_markup=main_menu_keyboard(o["buyer_chat_id"]))
            continue
        # Dalam grace period: jangan kedaluwarsakan dulu, cek lagi
        # siklus berikut.
    # T19: catat kesehatan siklus ini (outage -> alert sekali, pulih ->
    # reconcile segera).
    if _poll_unknown_seen:
        _note_poll_failure("ipaymu", "cek transaksi tidak bisa dibaca")
    else:
        _note_poll_success("ipaymu")


def ipaymu_poll_loop():
    """Thread polling: cek tiap 30 detik order awaiting_ipaymu. Jalan
    hanya kalau iPaymu dikonfigurasi."""
    if not IPAYMU_ENABLED:
        return
    while True:
        try:
            time.sleep(30)
            # S-F: penjaga in-progress — satu putaran poll yang lebih
            # lama dari interval jangan tumpang tindih dengan putaran
            # berikutnya.
            if _sweep_try_acquire("ipaymu_poll"):
                try:
                    ipaymu_poll_once()
                finally:
                    _sweep_release("ipaymu_poll")
        except Exception as e:
            log("ipaymu poll error %s" % e)


IPAYMU_RECONCILE_INTERVAL = 600  # 10 menit


def ipaymu_reconcile_once():
    """Rekonsiliasi iPaymu (audit 2 Des 2026, T9): cerminan Karuhun.
    iPaymu TIDAK punya endpoint list-transaksi, jadi reconcile tidak
    bisa menemukan pembayaran yatim dari sisi gateway. Yang bisa
    dilakukan: verifikasi ulang semua order awaiting_ipaymu + yang
    baru expired/cancelled (dalam 1 jam + grace terakhir) lewat
    check_transaction; kalau ternyata SUDAH dibayar tapi poll
    melewatkannya (misal outage), pulihkan ke awaiting_admin +
    auto_paid lalu penuhi. Ini menutup celah order berbayar yang
    terlanjur expired karena poll down."""
    if not IPAYMU_ENABLED:
        return
    now = int(time.time())
    try:
        orders = load_orders()
    except Exception:
        return
    for o in list(orders):
        st = o.get("status")
        if st not in ("awaiting_ipaymu", "expired_ipaymu", "cancelled"):
            continue
        trx = o.get("ipaymu_trx_id")
        if not trx:
            continue
        exp = o.get("ipaymu_expired_at") or (o.get("created_at") or 0) + 3600
        if now - exp > 3600 + PAYMENT_GRACE_SECONDS:
            continue
        try:
            res = ipaymu_check_transaction(trx)
        except Exception as e:
            log("ipaymu reconcile %s gagal: %s" % (o["order_id"], e))
            continue
        if not res.get("ok"):
            continue
        _, data = _ipaymu_status(res.get("json"))
        state, _txid = gateway_payment_state(data)
        if state != "paid":
            continue
        # Terbayar tapi statusnya bukan awaiting_ipaymu lagi (expired/
        # cancelled) — pulihkan supaya dipenuhi.
        if st == "awaiting_ipaymu":
            continue  # poll normal yang urus
        o["status"] = "awaiting_admin"
        o["auto_paid"] = True
        o["paid_source"] = "ipaymu"
        save_one_order(o)
        log("ipaymu reconcile: order %s terbayar tapi %s, dipulihkan" % (o["order_id"], st))
        if ADMIN_CHAT_ID:
            send_message(ADMIN_CHAT_ID,
                         "♻️ Pembayaran iPaymu order %s ditemukan saat reconcile "
                         "(status tadinya %s). Order dipulihkan, akun akan dibuat." % (
                             o["order_id"], st))
        _queue_fulfill(o["order_id"], "ipaymu")


def ipaymu_reconcile_loop():
    """Thread reconcile iPaymu tiap 10 menit (T9). Jalan hanya kalau
    iPaymu aktif."""
    if not IPAYMU_ENABLED:
        return
    while True:
        try:
            time.sleep(IPAYMU_RECONCILE_INTERVAL)
            ipaymu_reconcile_once()
        except Exception as e:
            log("ipaymu reconcile error %s" % e)


# ---------------- Karuhun QRIS (pengganti iPaymu, 1 Des 2026) ----------------
# API: https://kqris.web.id. Auth: API key di header x-api-key.
# Endpoint: POST /v1/transaction (buat QRIS dinamis), POST
# /v1/payment/check (cek bayar). QRIS berlaku 15 menit, nominal yang
# dibayar pembeli = requested + kode unik harian (kecil, masuk ke
# DANA merchant, bukan fee). Verifikasi DANA lewat Notification
# Forwarder di HP Sendy (harus tetap jalan). Cloudflare kqris.web.id
# menolak User-Agent default Python-urllib (error 1010), jadi semua
# request memakai UA browser.

# Gagal edit caption countdown berturut-turut per order (S13).
_COUNTDOWN_EDIT_FAILURES = {}
# Kegagalan poll berurutan per provider (audit 2 Des 2026, T19):
# kalau gateway down, poll terus mencoba tapi admin harus tahu — dan
# begitu pulih, reconcile langsung dijalankan supaya pembayaran yang
# masuk selama outage tidak ketinggalan.
_POLL_FAILURES = {"karuhun": 0, "ipaymu": 0, "2328": 0}
_POLL_OUTAGE_ALERTED = {"karuhun": False, "ipaymu": False, "2328": False}
_POLL_FAILURE_ALERT_AFTER = 3


def _note_poll_failure(provider, detail=""):
    """Catat satu siklus poll yang gagal membaca gateway. Setelah 3
    kegagalan berurutan, alert admin SEKALI (jangan spam tiap siklus)
    dan tetap polling."""
    if provider not in _POLL_FAILURES:
        return
    _POLL_FAILURES[provider] += 1
    if (_POLL_FAILURES[provider] >= _POLL_FAILURE_ALERT_AFTER
            and not _POLL_OUTAGE_ALERTED.get(provider)):
        _POLL_OUTAGE_ALERTED[provider] = True
        msg = ("⚠️ Gateway %s tidak bisa dibaca %sx berturut-turut%s. "
               "Polling tetap jalan; pembayaran mungkin terlambat terdeteksi. "
               "Begitu pulih, reconcile otomatis dijalankan."
               % (provider, _POLL_FAILURES[provider],
                  (" (%s)" % detail) if detail else ""))
        log(msg)
        if ADMIN_CHAT_ID:
            send_message(ADMIN_CHAT_ID, msg)


def _note_poll_success(provider):
    """Satu siklus poll yang berhasil membaca gateway. Kalau sebelumnya
    sempat outage (>=3 gagal), jalankan reconcile segera supaya
    pembayaran selama outage tertangkap, lalu kabari admin pulih."""
    if provider not in _POLL_FAILURES:
        return
    was_outage = _POLL_FAILURES[provider] >= _POLL_FAILURE_ALERT_AFTER
    _POLL_FAILURES[provider] = 0
    if was_outage:
        _POLL_OUTAGE_ALERTED[provider] = False
        log("gateway %s pulih setelah outage, jalankan reconcile" % provider)
        try:
            if provider == "karuhun":
                karuhun_reconcile_once()
            elif provider == "ipaymu":
                ipaymu_reconcile_once()
            elif provider == "2328":
                pay2328_reconcile_once()
        except Exception as e:
            log("reconcile setelah pulih %s gagal: %s" % (provider, e))
        if ADMIN_CHAT_ID:
            send_message(ADMIN_CHAT_ID,
                         "✅ Gateway %s pulih. Reconcile dijalankan untuk menangkap pembayaran selama gangguan." % provider)


def _urlopen_with_retry(req, timeout, attempts=3):
    """urlopen dengan retry untuk kegagalan TRANSIEN saja (timeout,
    putus koneksi, HTTP 429/5xx) — audit mendalam 7 Des 2026, R5:
    satu blip jaringan tidak boleh langsung menggagalkan cek bayar /
    create QRIS. Balik (body_bytes_or_None, error_or_None). Error
    bisnis (HTTP 4xx lain, payload success=false) TIDAK diulang —
    pemanggil yang memvalidasi payload tetap memutuskan. Aman untuk
    POST: Karuhun create memakai Idempotency-Key, iPaymu/2328
    memakai signature dari body yang sama."""
    last_err = None
    for i in range(attempts):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read(), None
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and i < attempts - 1:
                last_err = e
                log("retry %s %s (HTTP %s, percobaan %d/%d)"
                    % (req.get_method(), req.full_url, e.code, i + 1, attempts))
                time.sleep(1 << i)
                continue
            return None, e
        except Exception as e:
            if i < attempts - 1:
                last_err = e
                log("retry %s %s (%s, percobaan %d/%d)"
                    % (req.get_method(), req.full_url, e, i + 1, attempts))
                time.sleep(1 << i)
                continue
            return None, e
    return None, last_err


def karuhun_request(method, path, body=None, timeout=30, extra_headers=None):
    """Panggil API Karuhun. Balik {"ok": bool, "json": dict} atau
    {"ok": False, "error": str}. Tidak pernah melempar."""
    if not KARUHUN_ENABLED:
        return {"ok": False, "error": "Karuhun belum dikonfigurasi di .env"}
    url = KARUHUN_BASE + path
    data = None
    if body is not None:
        data = json.dumps(body, separators=(",", ":")).encode("utf-8")
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    req.add_header("x-api-key", KARUHUN_API_KEY)
    if extra_headers:
        for k, v in extra_headers.items():
            req.add_header(k, v)
    req.add_header(
        "User-Agent",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")
    raw, err = _urlopen_with_retry(req, timeout)
    if err is not None:
        if isinstance(err, urllib.error.HTTPError):
            try:
                payload = json.loads(err.read().decode() or "{}")
            except Exception:
                payload = {}
            return {"ok": False, "error": "karuhun HTTP %s: %s" % (err.code, payload)}
        return {"ok": False, "error": "karuhun request gagal: %s" % err}
    try:
        payload = json.loads(raw.decode() or "{}")
    except Exception as e:
        return {"ok": False, "error": "karuhun request gagal: %s" % e}
    # Validasi sukses payload seperti ipaymu_request (audit 2 Des
    # 2026, T17): HTTP 200 dengan {"success": false} atau kunci
    # "error" BUKAN sukses. Sebelumnya payload error diperlakukan
    # sebagai transaksi dibuat/dibayar oleh pemanggil.
    if isinstance(payload, dict):
        if payload.get("success") is False:
            return {"ok": False, "error": "karuhun: %s" % (
                payload.get("message") or payload.get("error")
                or "success=false")}
        if payload.get("error"):
            return {"ok": False, "error": "karuhun: %s" % payload.get("error")}
    return {"ok": True, "json": payload}


def get_karuhun_provider():
    """Provider Karuhun yang efektif (review 2 Des 2026): override dari
    /admin (file karuhun_provider.json) didahulukan; kalau file tidak
    ada / isinya bukan salah satu pilihan yang dikenal, pakai nilai
    .env (KARUHUN_PROVIDER). Dipakai transaksi baru tanpa restart."""
    try:
        stored = _load_json(KARUHUN_PROVIDER_FILE, {})
        sel = (stored or {}).get("provider") if isinstance(stored, dict) else None
        if sel in KARUHUN_PROVIDER_CHOICES:
            return sel
    except Exception:
        pass
    return KARUHUN_PROVIDER


def set_karuhun_provider(selector):
    """Simpan pilihan provider Karuhun dari /admin. Balik True kalau
    tersimpan, False kalau selector tidak dikenal (tidak diubah)."""
    if selector not in KARUHUN_PROVIDER_CHOICES:
        return False
    try:
        _save_json(KARUHUN_PROVIDER_FILE, {"provider": selector,
                                           "at": int(time.time())})
        return True
    except Exception as e:
        log("simpan provider Karuhun gagal: %s" % e)
        return False


def karuhun_create_transaction(order):
    """Buat QRIS dinamis Karuhun untuk satu order. Nominal yang diminta
    = manual_total (target = harga + 7% modal); Karuhun menambahkan
    kode unik kecil, jadi yang dibayar pembeli = target + kode unik.
    Balik hasil karuhun_request apa adanya. QRIS berlaku 15 menit.
    Kirim Idempotency-Key supaya kalau respons create hilang karena
    timeout, pengulangan tidak membuat transaksi Karuhun kedua
    (audit, temuan S4). Key berbeda tiap regen supaya regen benar-benar
    membuat QRIS baru."""
    _provider = order.get("karuhun_provider")
    if _provider not in KARUHUN_PROVIDER_CHOICES:
        _provider = get_karuhun_provider()
    # Pin provider ke order: QRIS yang sudah dibuat tetap milik
    # merchant itu walau provider aktif global diganti sesudahnya
    # (QRIS 1 Bahan Garapan dijeda, QRIS 2 Panamun aktif, 17 Des 2026).
    order["karuhun_provider"] = _provider
    body = {
        "amount": order.get("manual_total") or order.get("sell_total") or 0,
        "provider": _provider,
        "description": "Order %s" % order.get("order_id"),
    }
    regen_n = int(order.get("karuhun_regen_count") or 0)
    if regen_n > 0:
        idem = "%s-regen-%s" % (order.get("order_id"), regen_n)
    else:
        idem = order.get("order_id")
    return karuhun_request("POST", "/v1/transaction", body,
                           extra_headers={"Idempotency-Key": idem})


def karuhun_check_payment(token, timeout=10):
    """Cek status satu transaksi Karuhun (sekali cek, tanpa tunggu).
    Balik {"ok": bool, "json": dict}. Timeout default 10 detik (audit
    2 Des 2026, T10): cek poll yang menggantung 30 detik menahan
    seluruh siklus dan menunda deteksi bayar order lain."""
    return karuhun_request("POST", "/v1/payment/check",
                           {"token": token, "wait": False}, timeout=timeout)


def karuhun_qr_image_local(qr_str, order_id):
    """Buat gambar QR dari qris_string Karuhun langsung di server
    (pakai pustaka segno), sama polanya dengan ipaymu_qr_image_local.
    Balik path lokal atau None kalau segno belum terpasang."""
    if not qr_str:
        return None
    try:
        import segno
    except ImportError:
        log("segno belum terpasang, gambar QR Karuhun tidak bisa dibuat")
        return None
    try:
        path = os.path.join(tempfile.gettempdir(),
                            "karuhun_qr_%s.png" % order_id)
        segno.make(qr_str, error="m").save(path, scale=8, border=2)
        return path
    except Exception as e:
        log("karuhun buat QR lokal %s gagal: %s" % (order_id, e))
        return None


def karuhun_caption_base(order):
    """Caption dasar QRIS Karuhun (tanpa countdown). Diambil dari order
    kalau sudah disimpan, kalau tidak direkonstruksi dari data order
    (untuk order yang dibuat sebelum fitur countdown ada)."""
    base = order.get("karuhun_caption_base")
    if base:
        return base
    return ("💳 Pembayaran QRIS (otomatis)\n"
            "\n"
            "Pesanan: %s\n"
            "Produk: %s - %s akun\n"
            "\n"
            "Scan kode QRIS di bawah ini. QRIS berlaku 15 menit.\n"
            "Bot mengecek pembayaran otomatis, akun langsung dibuat setelah bayar, tanpa kirim bukti.\n"
            "Bayar dengan nominal yang TEPAT seperti di bawah (termasuk kode uniknya).\n"
            "\n"
            "Ketik /batal untuk membatalkan pesanan ini." % (
                html.escape(order.get("order_id") or ""),
                html.escape(order.get("product_name") or ""),
                order.get("quantity") or 0))


def karuhun_poll_once():
    """Satu putaran polling order awaiting_karuhun: bayar -> penuhi,
    kedaluwarsa -> tandai expired + tawarkan QRIS baru. Dipisah dari
    loop supaya bisa dites tanpa thread.
    URUTAN (audit 2 Des 2026, K10): cek bayar DULU, baru kedaluwarsa.
    Pembeli yang bayar di detik terakhir tidak boleh dianggap
    kedaluwarsa. Setelah kedaluwarsa masih ada grace 5 menit untuk
    pembayaran yang sedang dalam perjalanan. Kalau cek bayar gagal
    dibaca (unknown), jangan kedaluwarsakan — tunggu siklus berikut.
    Audit mendalam 7 Des 2026, S7/S1: orders.json dimuat SEKALI per
    siklus untuk cek bayar + countdown (baca saja); muat fresh HANYA
    sebelum mutasi (simpan txid / kedaluwarsa / countdown) supaya
    tidak menimpa status baru dari thread lain (K12). Satu order
    korup tidak boleh memacetkan siklus (try/except per order)."""
    orders = load_orders()
    now = int(time.time())
    _poll_unknown_seen = False
    for o in list(orders):
        try:
            if not isinstance(o, dict):
                continue
            if o.get("status") != "awaiting_karuhun":
                continue
            try:
                exp = int(o.get("karuhun_expired_at")
                          or (int(o.get("created_at") or 0) + KARUHUN_QRIS_TTL))
            except (TypeError, ValueError):
                exp = now
            # 1. Cek bayar DULU (semua token, aktif + lama). Kalau terbayar,
            # simpan transactionId-nya lalu penuhi — walau QRIS sudah lewat
            # masa berlaku (masih dalam grace) atau tepat kedaluwarsa.
            state, txid, _paid_amt = _karuhun_check_any_paid(o)
            if state == "unknown":
                # Cek gateway gagal dibaca di siklus ini (T19): catat supaya
                # outage terdeteksi dan reconcile dijalankan saat pulih.
                _poll_unknown_seen = True
            if state == "paid":
                # K12: muat fresh sebelum mutasi; lewati kalau status berubah.
                fresh = find_order(load_orders(), o["order_id"])
                if not fresh or fresh.get("status") != "awaiting_karuhun":
                    continue
                o = fresh
                if txid:
                    o["karuhun_transaction_id"] = txid
                # Audit mendalam 7 Des 2026, F8: simpan nominal token
                # yang benar-benar dibayar (bisa token lama dari regen,
                # beda kode unik sampai Rp98) — refund pakai angka ini.
                if _paid_amt:
                    o["karuhun_paid_amount"] = int(_paid_amt)
                # Insiden 8 Des 2026: tandai auto_paid di sini juga.
                # Jalur bayar Karuhun normal ini satu-satunya penanda
                # bayar sebelum antre — tanpa ini gerbang
                # _is_wallet_paid_order melewatkan sapuan preorder +
                # kredit order gagal untuk semua order bayar Karuhun.
                if txid or _paid_amt:
                    o["auto_paid"] = True
                    o["paid_source"] = "karuhun"
                if txid or _paid_amt:
                    save_one_order(o)
                log("karuhun poll %s terbayar, penuhi order" % o["order_id"])
                _queue_fulfill(o["order_id"], "karuhun")
                # Muat ulang daftar segar: fulfill di atas menyimpan daftar
                # baru ke disk; snapshot lama di loop ini tidak boleh dipakai
                # lagi untuk menyimpan, supaya status order yang baru dipenuhi
                # tidak kembali ke awaiting_karuhun (audit, temuan K3).
                orders = load_orders()
                continue
            # 2. Kedaluwarsa hanya kalau cek POSITIF bilang belum bayar DAN
            # sudah lewat masa berlaku + grace. Kalau cek gagal (unknown),
            # jangan kedaluwarsakan — pembayaran bisa saja sudah masuk tapi
            # tidak terbaca.
            if state == "unknown":
                log("karuhun poll %s: cek bayar tidak bisa dibaca, tunda kedaluwarsa" % o["order_id"])
                continue
            if now >= exp + PAYMENT_GRACE_SECONDS:
                # K12: muat fresh sebelum mutasi; lewati kalau status berubah.
                fresh = find_order(load_orders(), o["order_id"])
                if not fresh or fresh.get("status") != "awaiting_karuhun":
                    continue
                o = fresh
                o["status"] = "expired_karuhun"
                save_one_order(o)
                fade_qris(o["buyer_chat_id"], o)
                kb = inline_keyboard([
                    [("🔄 Buat QRIS Baru", "karuhun:regen:%s" % o["order_id"], "success")],
                    [("❌ Batalkan", "batalkan", "danger")],
                ])
                send_message(o["buyer_chat_id"],
                             "QRIS pesanan %s sudah kedaluwarsa (15 menit). "
                             "Tekan tombol di bawah untuk buat QRIS baru, atau batalkan." % o["order_id"],
                             reply_markup=kb)
                continue
            if now >= exp:
                # Dalam grace period: QRIS lewat waktu tapi pembayaran masih
                # bisa mendarat. Jangan kedaluwarsakan dulu, cek lagi siklus
                # berikut.
                continue
            # Countdown (Sendy, 1 Des 2026): update caption foto QRIS tiap
            # menit supaya pembeli tahu sisa waktu. Hanya edit kalau angka
            # menit berubah, supaya hemat panggilan API. QRIS yang
            # kedaluwarsa sudah otomatis dipudarkan/dihapus di cabang atas
            # (fade_qris), jadi tidak ada QRIS basi yang tertinggal.
            # (audit 2 Des 2026, S13): pakai floor (remain // 60), bukan
            # ceil — ceil menampilkan "15 menit" saat sisa 14:30 dan
            # "1 menit" saat sisa 5 detik. Menit awal 15 ditampilkan di
            # caption saat QRIS dibuat. Lewati edit kalau pesan QR sudah
            # di-fade/dihapus, dan berhenti mencoba setelah edit gagal
            # 2x berturut-turut (pesan mungkin sudah dihapus pembeli).
            if o.get("qris_faded") or o.get("karuhun_countdown_dead"):
                continue
            remain = exp - now
            mins = max(1, remain // 60)
            if mins != o.get("karuhun_countdown_min"):
                # K12: muat fresh sebelum mutasi; lewati kalau status berubah.
                fresh = find_order(load_orders(), o["order_id"])
                if not fresh or fresh.get("status") != "awaiting_karuhun":
                    continue
                o = fresh
                o["karuhun_countdown_min"] = mins
                save_one_order(o)
                base = karuhun_caption_base(o)
                qid = o.get("qris_message_id")
                if base and qid:
                    new_cap = base + "\n\n⏳ Sisa waktu: %s menit" % mins
                    _kb = None
                    _res = edit_message_caption(o["buyer_chat_id"], qid, new_cap,
                                                reply_markup=_kb, parse_mode="HTML")
                    if not _res.get("ok"):
                        _fails = int(_COUNTDOWN_EDIT_FAILURES.get(o["order_id"], 0)) + 1
                        _COUNTDOWN_EDIT_FAILURES[o["order_id"]] = _fails
                        if _fails >= 2:
                            o["karuhun_countdown_dead"] = True
                            save_one_order(o)
                            log("countdown %s: edit caption gagal 2x, berhenti update countdown"
                                % o["order_id"])
                    else:
                        _COUNTDOWN_EDIT_FAILURES.pop(o["order_id"], None)
        except Exception as e:
            # Audit mendalam 7 Des 2026, S1: satu order korup (field
            # bukan angka, dict rusak) tidak boleh memacetkan siklus
            # poll — catat dan lanjut ke order berikutnya.
            log("karuhun poll order %s error %s"
                % ((o.get("order_id") if isinstance(o, dict) else "?"), e))
            continue
    # T19: catat kesehatan siklus ini. Kalau ada cek yang tidak bisa
    # dibaca, hitung sebagai kegagalan; kalau semua terbaca, reset dan
    # (kalau sebelumnya outage) jalankan reconcile segera.
    if _poll_unknown_seen:
        _note_poll_failure("karuhun", "cek bayar tidak bisa dibaca")
    else:
        _note_poll_success("karuhun")
    # Pengingat QRIS sekali (review 2 Des 2026): poll jalan tiap 30
    # detik, jadi pengingat 10 menit terkirim tepat waktu.
    try:
        karuhun_reminder_once(now)
    except Exception as e:
        log("karuhun reminder error %s" % e)
    # K13: cek order yang BARU dibatalkan — pembeli bisa saja membayar
    # QRIS-nya setelah menekan Batalkan (token Karuhun masih hidup
    # sampai TTL). Kalau ada pembayaran terlambat, pulihkan ordernya.
    _karuhun_check_cancelled_orders(now)


def _karuhun_check_cancelled_orders(now):
    """Cek pembayaran terlambat untuk order yang baru dibatalkan
    (audit 2 Des 2026, K13). Token Karuhun tetap hidup sampai TTL-nya
    habis walau order sudah cancelled; pembeli yang membayar setelah
    batal harus tetap dapat akun (atau admin dikabari), bukan kehilangan
    uang diam-diam. Hanya periksa yang dibatalkan dalam 15 menit +
    grace terakhir."""
    try:
        orders = load_orders()
    except Exception:
        return
    for o in list(orders):
        # Perawatan pagi 20 Des 2026, skenario (g): satu order batal
        # korup (cancelled_at bukan angka) tidak boleh memacetkan
        # pemulihan pembayaran terlambat order lain di siklus ini.
        if not isinstance(o, dict) or o.get("status") != "cancelled":
            continue
        try:
            cancelled_at = int(o.get("cancelled_at") or 0)
        except (TypeError, ValueError):
            continue
        if not cancelled_at:
            continue
        if now - cancelled_at > KARUHUN_QRIS_TTL + PAYMENT_GRACE_SECONDS:
            continue
        if not _karuhun_order_tokens(o):
            continue
        try:
            state, txid, _paid_amt = _karuhun_check_any_paid(o)
        except Exception as e:
            log("karuhun cek batal %s error %s" % (o.get("order_id"), e))
            continue
        if state != "paid":
            continue
        # Pembayaran terlambat ditemukan: pulihkan order supaya
        # dipenuhi otomatis.
        if txid:
            o["karuhun_transaction_id"] = txid
        # Audit mendalam 7 Des 2026, F8: simpan nominal token yang
        # benar-benar dibayar — refund pakai angka ini.
        if _paid_amt:
            o["karuhun_paid_amount"] = int(_paid_amt)
        o["status"] = "awaiting_admin"
        o["auto_paid"] = True
        o["paid_source"] = "karuhun"
        save_one_order(o)
        log("karuhun: order %s dibatalkan tapi dibayar terlambat, dipulihkan" % o["order_id"])
        if ADMIN_CHAT_ID:
            send_message(ADMIN_CHAT_ID,
                         "⚠️ Order %s dibatalkan pembeli TAPI pembayaran %s masuk terlambat. "
                         "Order dipulihkan otomatis, akun akan dibuat." % (
                             o["order_id"], rp(o.get("karuhun_amount") or 0)))
        _queue_fulfill(o["order_id"], "karuhun")


def karuhun_reminder_once(now=None):
    """Satu pengingat sopan per order (review 2 Des 2026): order
    awaiting_karuhun yang QRIS-nya dibuat >= 10 menit lalu tapi belum
    dibayar diingatkan sekali bahwa QRIS tinggal ~5 menit, lalu
    ditandai karuhun_reminded supaya tidak diulang. QRIS hidup 15
    menit, jadi pengingat 10 menit adalah saat yang tepat. Balik
    jumlah pengingat yang dikirim."""
    now = int(time.time()) if now is None else int(now)
    try:
        orders = load_orders()
    except Exception:
        return 0
    reminded = 0
    for o in list(orders):
        if o.get("status") != "awaiting_karuhun":
            continue
        if o.get("karuhun_reminded"):
            continue
        try:
            created = int(o.get("karuhun_created_at") or o.get("created_at") or 0)
        except Exception:
            continue
        if not created or now - created < KARUHUN_REMIND_AFTER:
            continue
        fresh = find_order(load_orders(), o["order_id"])
        if not fresh or fresh.get("status") != "awaiting_karuhun" \
                or fresh.get("karuhun_reminded"):
            continue
        fresh["karuhun_reminded"] = True
        save_one_order(fresh)
        reminded += 1
        log("karuhun reminder: order %s diingatkan sekali (QRIS tinggal ~5 menit)"
            % fresh["order_id"])
        try:
            send_message(fresh.get("buyer_chat_id"),
                         "⏰ Pengingat: QRIS pesanan %s tinggal sekitar 5 menit lagi. "
                         "Segera bayar sesuai nominal yang tampil, atau ketik /batal "
                         "kalau tidak jadi." % fresh["order_id"])
        except Exception as e:
            log("karuhun reminder: kabari pembeli %s gagal: %s"
                % (fresh["order_id"], e))
    return reminded


def karuhun_poll_loop():
    """Thread polling: cek tiap 30 detik order awaiting_karuhun. Jalan
    hanya kalau Karuhun dikonfigurasi."""
    if not KARUHUN_ENABLED:
        return
    while True:
        try:
            time.sleep(30)
            # S-F: penjaga in-progress (lihat ipaymu_poll_loop).
            if _sweep_try_acquire("karuhun_poll"):
                try:
                    karuhun_poll_once()
                    # Poll top up saldo juga (tiap 30 detik, bersama poll order):
                    # bayar -> kredit saldo, kedaluwarsa -> tandai expired.
                    topup_poll_once()
                finally:
                    _sweep_release("karuhun_poll")
        except Exception as e:
            log("karuhun poll error %s" % e)


def karuhun_reconcile_once():
    """Rekonsiliasi Karuhun vs orders.json (pengaman insiden D5E885,
    1 Des 2026). Cocokkan transaksi Karuhun yang sukses dengan order
    bot berdasarkan transactionId — BUKAN nominal saja (audit 2 Des
    2026, K11): nominal bertabrakan by design (kode unik per nominal,
    reset harian), dan order "done" tidak boleh menyerap pembayaran
    kedua. Kalau ada pembayaran sukses yang TIDAK tertaut ke order
    mana pun, cari order pemiliknya berdasarkan nominal + jendela
    waktu, lalu PULIHKAN otomatis (awaiting_admin + auto_paid, lalu
    fulfill) alih-alih hanya alert. Hanya yang benar-benar tidak
    punya pemilik yang di-alert ke admin. Hanya periksa transaksi
    yang sudah berumur >5 menit, supaya polling normal (30 detik)
    punya waktu memproses dulu."""
    if not KARUHUN_ENABLED:
        return
    res = karuhun_request("GET", "/transactions")
    if not res.get("ok"):
        log("karuhun reconcile gagal ambil transaksi: %s" % res.get("error"))
        return
    payload = res.get("json") or {}
    data = payload.get("data") or {}
    txs = data.get("transactions") or []
    if not txs:
        # Audit mendalam 7 Des 2026 (temuan area 4): reconcile selalu
        # log "0 tx diperiksa" tanpa jejak apakah API mengembalikan 0
        # transaksi atau semuanya sudah tertaut — keduanya tampak sama.
        # Log eksplisit di sini supaya kosongnya API terlihat.
        log("karuhun reconcile: API mengembalikan 0 transaksi")
        return
    _n_total = len(txs)
    orders = load_orders()
    # Transaksi yang sudah tertaut ke order (lewat transactionId yang
    # disimpan saat polling mendeteksi bayar) bukan yatim.
    known_txids = set()
    for o in orders:
        if o.get("karuhun_transaction_id"):
            known_txids.add(o["karuhun_transaction_id"])
        for _extra in (o.get("extra_payment_txids") or []):
            known_txids.add(_extra)
    # Transaksi top up saldo yang sudah dikredit juga bukan yatim.
    for t in load_topups():
        if t.get("karuhun_transaction_id"):
            known_txids.add(t["karuhun_transaction_id"])
        for _extra in (t.get("extra_payment_txids") or []):
            known_txids.add(_extra)
    # Ledger kredit pembayaran kedua juga bukti tx sudah ditangani.
    try:
        for _key in (_load_balances().get("credits") or {}):
            if _key.startswith("karuhun_tx:"):
                known_txids.add(_key.split(":", 1)[1])
            elif _key.startswith("topup_tx:"):
                known_txids.add(_key.split(":", 1)[1])
    except Exception:
        pass
    # Muat daftar transaksi yang sudah ditangani. Format baru dict
    # {"version": 1, "txids": [...]}; format lama (list) tetap dibaca.
    # Kalau file utama hilang tapi .bak ada, pulihkan dari .bak supaya
    # penghapusan file tidak sengaja memicu seeding ulang yang mengubur
    # orphan (audit 2 Des 2026, T16).
    handled = set()
    _reconcile_missing = not os.path.exists(KARUHUN_RECONCILE_FILE)
    _restore_changed = False  # True kalau handled dipulihkan dari .bak
    _stored = None
    if not _reconcile_missing:
        # _load_json butuh default bertipe sama dengan isi file, jadi
        # baca langsung di sini (format baru dict, format lama list).
        try:
            with DATA_LOCK:
                with open(KARUHUN_RECONCILE_FILE, encoding="utf-8") as _f:
                    _stored = json.load(_f)
        except Exception:
            _stored = None
    if isinstance(_stored, dict):
        handled = set(_stored.get("txids") or [])
    elif isinstance(_stored, list):
        handled = set(_stored)
    elif _reconcile_missing:
        # Pulihkan dari .bak (baca langsung; _load_json butuh default
        # bertipe sama dengan isi file).
        try:
            with DATA_LOCK:
                with open(KARUHUN_RECONCILE_FILE + ".bak", encoding="utf-8") as _f:
                    _bak = json.load(_f)
            if isinstance(_bak, dict):
                handled = set(_bak.get("txids") or [])
                _reconcile_missing = False
                log("karuhun reconcile: file utama hilang, pulih dari .bak (%s tx)" % len(handled))
                _restore_changed = True
            elif isinstance(_bak, list):
                handled = set(_bak)
                _reconcile_missing = False
                log("karuhun reconcile: file utama hilang, pulih dari .bak (%s tx)" % len(handled))
                _restore_changed = True
        except Exception:
            pass
    if _stored is None and os.path.exists(KARUHUN_RECONCILE_FILE):
        # File ada tapi rusak/kosong: JANGAN seed diam-diam (T16).
        # Log keras; pencocokan nominal+waktu di bawah memastikan
        # transaksi yang memang milik order tidak ikut di-alert.
        log("PERINGATAN karuhun reconcile: file %s rusak/kosong, tidak di-seed; "
            "transaksi yatim akan di-alert" % KARUHUN_RECONCILE_FILE)
    now = int(time.time())
    # Jalankan pertama kali (file belum ada dan tidak ada .bak): tandai
    # semua transaksi hari ini sebagai sudah dilihat TANPA mengabari,
    # supaya tidak banjir peringatan untuk pembayaran lama yang sudah
    # ditangani (misal D5E885 yang sudah dibuat manual, 432B74 yang
    # sudah di-refund, dan transaksi tes Rp1.001). Mulai dari sini,
    # hanya pembayaran BARU yang yatim yang diperingati.
    if _reconcile_missing:
        seeded = []
        for tx in txs:
            if (tx.get("status") or "") != "success":
                continue
            tid = tx.get("transactionId") or ""
            if tid:
                seeded.append(tid)
        try:
            _save_json(KARUHUN_RECONCILE_FILE, {"version": 1, "txids": seeded})
            _save_json(KARUHUN_RECONCILE_FILE + ".bak", {"version": 1, "txids": seeded})
        except Exception as e:
            log("karuhun reconcile gagal simpan baseline: %s" % e)
        log("karuhun reconcile baseline: %s transaksi lama ditandai sudah dilihat" % len(seeded))
        return
    # Audit mendalam 15 Des 2026, rekonsiliasi Karuhun: kandidat
    # pemilik order+topup digabung (nominal semua token + jendela
    # 24 jam, lihat _karuhun_tx_candidates), pembayaran terlambat dan
    # pembayaran kedua dipulihkan/dikredit, dan yatim yang belum
    # ketemu pemiliknya dicatat PERSISTEN di karuhun_orphans.json
    # lalu dicocokkan ulang tiap siklus (termasuk sesudah tx keluar
    # dari 20 transaksi terakhir API), bukan di-alert sekali lalu
    # dilupakan. Tx handled lama yang belum tertaut dan berumur
    # <72 jam ikut diperiksa ulang sekali dengan aturan baru.
    orphans = _load_json_with_backup(KARUHUN_ORPHANS_FILE, {})
    if not isinstance(orphans, dict):
        orphans = {}
    _orphans_changed = False
    changed = _restore_changed
    _n_tx = 0
    _n_recovered = 0
    _n_alerted = 0

    def _process_tx(tid, amt, ts, issuer):
        """Satu transaksi yatim: pulihkan/kredit kalau kandidat
        tepat satu, kalau tidak catat yatim persisten + alert sekali
        (eskalasi sekali sesudah 24 jam belum tuntas)."""
        nonlocal _orphans_changed, _n_recovered, _n_alerted, changed
        cands = _karuhun_tx_candidates(amt, ts, tid)
        _picked = _karuhun_pick_candidate(cands, ts)
        if _picked:
            kind, record = _picked
            if _karuhun_apply_candidate(kind, record, amt, tid):
                handled.add(tid)
                changed = True
                _n_recovered += 1
                if tid in orphans and not orphans[tid].get("resolved"):
                    orphans[tid]["resolved"] = True
                    orphans[tid]["resolved_at"] = now
                    orphans[tid]["resolution"] = kind
                    _orphans_changed = True
                return
        # Belum bisa dipulihkan: catat yatim persisten.
        entry = orphans.get(tid)
        if not isinstance(entry, dict):
            entry = {"amount": amt, "ts": ts, "issuer": issuer,
                     "first_seen": now, "alerted_at": None,
                     "escalated_at": None, "resolved": False}
            orphans[tid] = entry
            _orphans_changed = True
        entry["amount"] = amt
        entry["ts"] = ts or entry.get("ts")
        entry["candidates"] = [
            "%s:%s" % (kind, rec.get("order_id") or rec.get("topup_id"))
            for kind, rec in cands]
        _orphans_changed = True
        handled.add(tid)
        changed = True
        _need_alert = not entry.get("alerted_at")
        _need_escalate = (entry.get("alerted_at")
                          and not entry.get("escalated_at")
                          and now - int(entry.get("first_seen") or now)
                          >= 86400)
        if not (_need_alert or _need_escalate) or not ADMIN_CHAT_ID:
            return
        if ts:
            tstr = time.strftime("%Y-%m-%d %H:%M:%S WIB",
                                 time.gmtime(ts + 7 * 3600))
        else:
            tstr = "-"
        _owner_txt = ""
        if len(cands) > 1:
            _owner_txt = ("\nKandidat ambigu (nominal + waktu sama): %s"
                          % ", ".join(entry["candidates"]))
        _sent = send_message(
            ADMIN_CHAT_ID,
            "⚠️ Pembayaran Karuhun tanpa order!%s\n\n"
            "Nominal: %s\nWaktu: %s\nVia: %s\n"
            "ID transaksi: %s%s\n\n"
            "Tidak ada order/topup bot yang cocok dengan pembayaran "
            "ini. Bot mencatatnya sebagai yatim persisten dan "
            "mencocokkan ulang tiap 10 menit; kalau pembeli melapor, "
            "pakai ID transaksi ini sebagai bukti. Cek mutasi "
            "ShopeePay/DANA untuk nama pengirimnya."
            % (" (masih belum tuntas 24 jam)" if _need_escalate else "",
               rp(amt), tstr, issuer or "-", tid, _owner_txt))
        if _sent.get("ok"):
            if _need_alert:
                entry["alerted_at"] = now
            if _need_escalate:
                entry["escalated_at"] = now
            _orphans_changed = True
            _n_alerted += 1
            log("karuhun reconcile: pembayaran yatim %s (%s)"
                % (rp(amt), tid))
        else:
            log("karuhun reconcile: gagal kirim alert yatim %s, "
                "coba lagi siklus berikut" % tid)

    _seen_tids = set()
    for tx in txs:
        if (tx.get("status") or "") != "success":
            continue
        tid = tx.get("transactionId") or ""
        if not tid or tid in known_txids:
            continue
        try:
            amt = int(tx.get("amount") or 0)
        except Exception:
            continue
        ts = _normalize_epoch_ts(tx.get("timestamp") or 0)
        if not ts or now - ts < 300:
            continue
        _is_orphan = tid in orphans and not orphans[tid].get("resolved")
        if tid in handled and not _is_orphan:
            # Handled lama: periksa ulang hanya yang berumur <72 jam
            # dan belum pernah masuk ledger yatim (aturan baru bisa
            # memulihkannya sekarang); yang lebih tua dianggap
            # selesai ditangani manual.
            if now - ts > 72 * 3600:
                continue
        _seen_tids.add(tid)
        _n_tx += 1
        _process_tx(tid, amt, ts, tx.get("issuer") or "")
    # Yatim persisten yang sudah keluar dari daftar API tetap
    # dicocokkan ulang dari catatan ledgernya.
    for tid, entry in list(orphans.items()):
        if tid in _seen_tids or tid in known_txids:
            continue
        if not isinstance(entry, dict) or entry.get("resolved"):
            continue
        _n_tx += 1
        _process_tx(tid, int(entry.get("amount") or 0),
                    int(entry.get("ts") or 0), entry.get("issuer") or "")
    if _orphans_changed:
        try:
            _rotate_backup(KARUHUN_ORPHANS_FILE)
            _save_json(KARUHUN_ORPHANS_FILE, orphans)
        except Exception as e:
            log("karuhun reconcile gagal simpan ledger yatim: %s" % e)
    if changed:
        try:
            _save_json(KARUHUN_RECONCILE_FILE, {"version": 1, "txids": sorted(handled)})
            _save_json(KARUHUN_RECONCILE_FILE + ".bak", {"version": 1, "txids": sorted(handled)})
        except Exception as e:
            log("karuhun reconcile gagal simpan daftar: %s" % e)
    log("karuhun reconcile: %s tx dari API, %s diperiksa, %s dipulihkan, %s di-alert"
        % (_n_total, _n_tx, _n_recovered, _n_alerted))


def karuhun_reconcile_loop():
    """Thread rekonsiliasi: bandingkan transaksi Karuhun dengan order
    bot tiap 10 menit. Jalan hanya kalau Karuhun dikonfigurasi."""
    if not KARUHUN_ENABLED:
        return
    while True:
        try:
            time.sleep(KARUHUN_RECONCILE_INTERVAL)
            karuhun_reconcile_once()
        except Exception as e:
            log("karuhun reconcile error %s" % e)


# ---------------- 2328.io (pembayaran crypto USDT/USDC) ----------------
# API: https://api.2328.io/api/v1. Signing: compact JSON (tanpa spasi,
# ensure_ascii=False) -> base64 -> HMAC-SHA256 hex dengan API key.
# Header: project (UUID), sign, Content-Type, User-Agent. GET tanpa
# body menandatangani string kosong. Balasan dibungkus
# {"success": ..., "result": ...}. Sumber: panduan integrasi 2328
# (pctechmag) + library AsyncPayments pay2328io (api.py/models.py,
# dibaca 29 Nov 2026). Polling seperti iPaymu: bot tidak punya
# endpoint webhook publik.

_CRYPTO_DIRECTIONS_CACHE = {"at": 0, "data": None}
_CRYPTO_RATES_CACHE = {"at": 0, "data": None}

# Pilihan coin/jaringan yang Sendy minta (29 Nov 2026): hanya USDT dan
# USDC. (key, currency, network_hint, label). Kode jaringan pasti
# dicocokkan live dengan GET /v1/directions, jadi kalau 2328 memakai
# kode lain (misal Arbitrum bukan "ARB"), pilihan tetap ketemu selama
# hint-nya cocok; USDT0 diterima sebagai USDT.
CRYPTO_CHOICES = [
    ("usdt_bsc", "USDT", "BSC-BEP20", "USDT · BNB"),
    ("usdt_pol", "USDT", "POL-MATIC", "USDT · Polygon"),
    ("usdt_arb", "USDT", "ARB", "USDT · Arbitrum"),
    ("usdc_base", "USDC", "BASE", "USDC · Base"),
]


def _2328_sign(body):
    """Tanda tangani body (dict) atau string kosong (GET)."""
    if body:
        raw = json.dumps(body, separators=(",", ":"),
                         ensure_ascii=False).encode("utf-8")
    else:
        raw = b""
    b64 = base64.b64encode(raw).decode()
    return hmac.new(PAY2328_API_KEY.encode(), b64.encode(),
                    hashlib.sha256).hexdigest()


def _2328_request(method, path, body=None, timeout=30):
    """Panggil API 2328. Balik {"ok": bool, "json": dict} atau
    {"ok": False, "error": str}. Tidak pernah melempar."""
    if not PAY2328_ENABLED:
        return {"ok": False, "error": "2328 belum dikonfigurasi di .env"}
    url = PAY2328_BASE + path
    data = None
    if body is not None:
        data = json.dumps(body, separators=(",", ":"),
                          ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    req.add_header("project", PAY2328_PROJECT_ID)
    req.add_header("sign", _2328_sign(body))
    req.add_header(
        "User-Agent",
        "gsuite-bot/1.0 (+https://sendycrypto67-lgtm.github.io/sendy-store/)")
    raw, err = _urlopen_with_retry(req, timeout)
    if err is not None:
        if isinstance(err, urllib.error.HTTPError):
            try:
                payload = json.loads(err.read().decode() or "{}")
            except Exception:
                payload = {}
            return {"ok": False, "error": "2328 HTTP %s: %s" % (err.code, payload)}
        return {"ok": False, "error": "2328 request gagal: %s" % err}
    try:
        payload = json.loads(raw.decode() or "{}")
    except Exception as e:
        return {"ok": False, "error": "2328 request gagal: %s" % e}
    # Sama seperti karuhun_request (T17): HTTP 200 dengan
    # {"success": false} bukan sukses.
    if isinstance(payload, dict) and payload.get("success") is False:
        return {"ok": False, "error": "2328: %s" % (
            payload.get("message") or payload.get("error")
            or "success=false")}
    return {"ok": True, "json": payload}


def _2328_result(res):
    """Ambil isi 'result' dari balasan 2328 (atau dict itu sendiri
    kalau tidak dibungkus)."""
    if not res.get("ok"):
        return None
    payload = res.get("json") or {}
    if isinstance(payload, dict) and "result" in payload:
        return payload.get("result")
    return payload


def pay2328_directions(force=False):
    """GET /v1/directions (cache 10 menit): semua pasangan coin +
    jaringan beserta status deposit, min/max, dan fee deposit %.
    (audit 2 Des 2026, T25): cache HANYA diperbarui saat respons sukses
    dan tidak kosong. Kalau fetch gagal, kembalikan cache lama (tanpa
    menyentuh "at") supaya pilihan jaringan tidak mendadak hilang;
    kalau belum ada cache sama sekali, kembalikan fallback kosong."""
    now = time.time()
    if (not force and _CRYPTO_DIRECTIONS_CACHE["data"] is not None
            and now - _CRYPTO_DIRECTIONS_CACHE["at"] < 600):
        return _CRYPTO_DIRECTIONS_CACHE["data"]
    result = _2328_result(_2328_request("GET", "/v1/directions"))
    data = result if isinstance(result, list) else []
    if data:
        _CRYPTO_DIRECTIONS_CACHE.update({"at": now, "data": data})
        return data
    if _CRYPTO_DIRECTIONS_CACHE["data"] is not None:
        log("pay2328_directions gagal, pakai cache lama")
        return _CRYPTO_DIRECTIONS_CACHE["data"]
    return []


def pay2328_rates(force=False):
    """GET /v1/exchange-rates (cache 10 menit): matriks kurs semua
    mata uang yang didukung (fiat + crypto).
    (audit 2 Des 2026, T25): sama seperti directions — hanya update
    cache saat sukses dan tidak kosong; gagal kembalikan cache lama."""
    now = time.time()
    if (not force and _CRYPTO_RATES_CACHE["data"] is not None
            and now - _CRYPTO_RATES_CACHE["at"] < 600):
        return _CRYPTO_RATES_CACHE["data"]
    result = _2328_result(_2328_request("GET", "/v1/exchange-rates"))
    data = result if isinstance(result, dict) else {}
    if data:
        _CRYPTO_RATES_CACHE.update({"at": now, "data": data})
        return data
    if _CRYPTO_RATES_CACHE["data"] is not None:
        log("pay2328_rates gagal, pakai cache lama")
        return _CRYPTO_RATES_CACHE["data"]
    return {}


def _rate_to_idr_per_usd(value):
    """Tafsir satu angka kurs jadi Rp per 1 USD: kalau angkanya kecil
    (< 1) berarti itu nilai 1 Rp dalam USD, jadi dibalik; kalau
    besar berarti sudah Rp/USD."""
    v = float(value)
    if v <= 0:
        return None
    return (1.0 / v) if v < 1 else v


def pay2328_idr_per_usd():
    """Kurs Rp per 1 USD dari matriks rates 2328; fallback .env
    (2328_IDR_PER_USD, default 16500) kalau IDR tidak ada di matriks."""
    rates = pay2328_rates()
    try:
        if isinstance(rates, dict):
            idr = rates.get("IDR") or rates.get("idr")
            if isinstance(idr, dict):
                for k in ("USD", "usd"):
                    if k in idr:
                        r = _rate_to_idr_per_usd(idr[k])
                        if r:
                            return r
            elif isinstance(idr, (int, float, str)):
                r = _rate_to_idr_per_usd(idr)
                if r:
                    return r
            usd = rates.get("USD") or rates.get("usd")
            if isinstance(usd, dict):
                for k in ("IDR", "idr"):
                    if k in usd:
                        r = _rate_to_idr_per_usd(usd[k])
                        if r:
                            return r
        elif isinstance(rates, list):
            for item in rates:
                if not isinstance(item, dict):
                    continue
                frm = str(item.get("from") or item.get("from_currency") or "").upper()
                to = str(item.get("to") or item.get("to_currency") or "").upper()
                price = item.get("price") or item.get("rate")
                if not price:
                    continue
                if frm == "IDR" and to == "USD":
                    r = _rate_to_idr_per_usd(price)
                    if r:
                        return r
                if frm == "USD" and to == "IDR":
                    r = _rate_to_idr_per_usd(price)
                    if r:
                        return r
    except Exception:
        pass
    return PAY2328_IDR_PER_USD


def _fmt_crypto(amount, currency):
    """Format jumlah crypto tanpa nol berlebih: 0.13 USDT."""
    try:
        s = ("%.8f" % float(amount)).rstrip("0").rstrip(".")
    except (TypeError, ValueError):
        s = str(amount)
    return "%s %s" % (s, currency)


def _pay2328_resolve_choice(key, directions=None):
    """Cocokkan pilihan (key) dengan direction live: currency sama
    (USDT0 diterima untuk USDT), deposit_status aktif, network_code
    mengandung hint. Balik (direction, label) atau (None, label)."""
    for k, cur, hint, label in CRYPTO_CHOICES:
        if k != key:
            continue
        wanted = (cur, "USDT0") if cur == "USDT" else (cur,)
        for d in (directions if directions is not None
                  else pay2328_directions()):
            if not isinstance(d, dict):
                continue
            if str(d.get("currency") or "").upper() not in wanted:
                continue
            code = str(d.get("network_code") or d.get("network") or "")
            if hint.upper() not in code.upper():
                continue
            status = str(d.get("deposit_status") or "").lower()
            if status not in ("active", ""):
                continue
            return d, label
        return None, label
    return None, ""


def pay2328_usd_amount(order):
    """Total crypto (USD) for the order: manual_total (target = new-tier
    sell price without fee / old-tier + 7% modal, without iPaymu fee)
    divided by the Rp/USD rate, rounded to 2 decimals
    desimal. Crypto menggantikan fee iPaymu dengan fee 2328 yang
    dibebankan ke pembeli lewat fee_split=100."""
    manual_total = order.get("manual_total") or order.get("sell_total") or 0
    rate = pay2328_idr_per_usd()
    if not rate or rate <= 0:
        rate = PAY2328_IDR_PER_USD
    return round(float(manual_total) / float(rate), 2)


def pay2328_create_payment(order, choice_key):
    """Buat invoice H2H 2328 untuk order. Balik
    {"ok": True, "payment": {...}, "label": str, "amount_usd": float}
    atau {"ok": False, "error": str}. order_id GSB dipakai sebagai
    idempotency key 2328 (kirim ulang order_id yang sama mengembalikan
    invoice yang sudah ada)."""
    if not PAY2328_ENABLED:
        return {"ok": False, "error": "2328 belum dikonfigurasi di .env"}
    direction, label = _pay2328_resolve_choice(choice_key)
    if not direction:
        return {"ok": False,
                "error": "jaringan %s sedang tidak tersedia di 2328" % choice_key}
    amount_usd = pay2328_usd_amount(order)
    try:
        min_dep = float(direction.get("min_deposit") or 0)
    except (TypeError, ValueError):
        min_dep = 0
    if min_dep and amount_usd < min_dep:
        return {"ok": False, "error": "minimal crypto %s (sekitar %s)" % (
            _fmt_crypto(min_dep, direction.get("currency") or "USDT"),
            rp(int(min_dep * pay2328_idr_per_usd())))}
    body = {
        "amount": "%.2f" % amount_usd,
        "currency": "USD",
        "order_id": order["order_id"],
        "url_callback": PAY2328_CALLBACK_URL,
        "to_currency": str(direction.get("currency") or "USDT"),
        "network": str(direction.get("network_code") or direction.get("network")),
        "fee_split": 100,
        "description": "GSuite %s - %s" % (order.get("product_name") or "GSuite",
                                            order["order_id"]),
        "ttl_seconds": 3600,
    }
    res = _2328_request("POST", "/payment", body)
    payment = _2328_result(res)
    if not res.get("ok") or not isinstance(payment, dict) or not payment.get("uuid"):
        return {"ok": False,
                "error": (res.get("error") or "2328 gagal membuat invoice")}
    # (audit 2 Des 2026, T14): bandingkan invoice yang DIKEMBALIKAN
    # dengan yang diminta. 2328 bisa mengembalikan jaringan/coin yang
    # berbeda dari request (misal fallback). Kalau berbeda, tampilkan
    # jaringan/label invoice yang DIKEMBALIKAN — pembeli HARUS kirim
    # di jaringan itu, bukan yang dia pilih. Label dihitung ulang dari
    # network+currency invoice; kalau tidak ada yang cocok di daftar,
    # pakai "COIN (network)" mentah supaya tidak menyesatkan.
    _ret_net = str(payment.get("network") or "")
    _ret_cur = str(payment.get("payer_currency") or payment.get("to_currency") or "")
    _req_net = str(direction.get("network_code") or direction.get("network") or "")
    _req_cur = str(direction.get("currency") or "")
    _actual_label = label
    if (_ret_net and _req_net and _ret_net.upper() != _req_net.upper()) \
            or (_ret_cur and _req_cur and _ret_cur.upper() != _req_cur.upper()):
        log("2328 create %s: invoice mengembalikan %s/%s, diminta %s/%s — pakai yang dikembalikan"
            % (order["order_id"], _ret_cur, _ret_net, _req_cur, _req_net))
        _actual_label = None
        for _k, _cur, _hint, _lab in CRYPTO_CHOICES:
            if _ret_cur and _cur.upper() != _ret_cur.upper():
                continue
            if _ret_net and _hint.upper() not in _ret_net.upper():
                continue
            _actual_label = _lab
            break
        if not _actual_label:
            _actual_label = "%s (%s)" % (_ret_cur or "?", _ret_net or "?")
    # Kedaluwarsa invoice dari server (T14/S17): utamakan expires_at /
    # expired_at / created_at + ttl_seconds dari invoice; fallback
    # now + 3600.
    _exp = _server_expiry_epoch(payment)
    if not _exp:
        _created = payment.get("created_at")
        _ttl = payment.get("ttl_seconds")
        if _created and _ttl:
            try:
                _exp = int(_normalize_epoch_ts(_created)) + int(_ttl)
            except Exception:
                _exp = None
    if not _exp:
        _exp = int(time.time()) + 3600
    return {"ok": True, "payment": payment, "label": _actual_label,
            "amount_usd": amount_usd, "expired_at": int(_exp)}


def pay2328_get_payment(order_id):
    """POST /v1/payment/info by order_id. Balik dict payment info
    (atau None kalau gagal)."""
    res = _2328_request("POST", "/payment/info", {"order_id": order_id})
    info = _2328_result(res)
    return info if isinstance(info, dict) else None


def pay2328_poll_once():
    """Satu putaran polling order awaiting_2328: bayar -> penuhi,
    kedaluwarsa/batal -> tandai + kabari pembeli, AML lock -> kabari
    admin (jangan penuhi). Dipisah dari loop supaya bisa dites.
    URUTAN (audit 2 Des 2026, K10): cek bayar DULU, baru kedaluwarsa;
    grace 5 menit; kalau info tidak bisa dibaca (unknown), jangan
    kedaluwarsakan. Muat fresh per iterasi (K12)."""
    orders = load_orders()
    now = int(time.time())
    _poll_unknown_seen = False
    for o in list(orders):
        if o.get("status") != "awaiting_2328":
            continue
        fresh = find_order(load_orders(), o["order_id"])
        if not fresh or fresh.get("status") != "awaiting_2328":
            continue
        o = fresh
        exp = o.get("pay2328_expired_at") or (o.get("created_at") or 0) + 3600
        info = pay2328_get_payment(o["order_id"])
        if not info:
            log("2328 poll %s gagal" % o["order_id"])
            _poll_unknown_seen = True
            continue
        st = info.get("payment_status")
        if st in ("paid", "overpaid"):
            log("2328 poll %s terbayar (%s), penuhi order" % (o["order_id"], st))
            _queue_fulfill(o["order_id"], "2328")
            # Muat ulang daftar segar (lihat karuhun_poll_once, temuan K3).
            orders = load_orders()
            continue
        if st == "cancel":
            o["status"] = "expired_2328"
            save_one_order(o)
            fade_qris(o["buyer_chat_id"], o)
            send_message(o["buyer_chat_id"],
                         "Pembayaran crypto pesanan %s dibatalkan/kedaluwarsa. "
                         "Buat pesanan baru lewat /start." % o["order_id"],
                         reply_markup=main_menu_keyboard(o["buyer_chat_id"]))
            continue
        if st == "aml_lock":
            if not o.get("pay2328_aml_notified"):
                o["pay2328_aml_notified"] = True
                save_one_order(o)
                if ADMIN_CHAT_ID:
                    send_message(ADMIN_CHAT_ID,
                                 "⚠️ Order %s kena AML lock di 2328, "
                                 "jangan dipenuhi otomatis." % o["order_id"])
            continue
        # Belum bayar: kedaluwarsa hanya kalau sudah lewat masa berlaku
        # + grace (pembayaran yang mendarat di detik terakhir tetap
        # diterima).
        if now >= exp + PAYMENT_GRACE_SECONDS:
            o["status"] = "expired_2328"
            save_one_order(o)
            fade_qris(o["buyer_chat_id"], o)
            send_message(o["buyer_chat_id"],
                         "Pembayaran crypto pesanan %s sudah kedaluwarsa (1 jam). "
                         "Buat pesanan baru lewat /start." % o["order_id"],
                         reply_markup=main_menu_keyboard(o["buyer_chat_id"]))
            continue
        # Dalam grace period: jangan kedaluwarsakan dulu.
    # T19: catat kesehatan siklus ini (outage -> alert sekali, pulih ->
    # reconcile segera).
    if _poll_unknown_seen:
        _note_poll_failure("2328", "info pembayaran tidak bisa dibaca")
    else:
        _note_poll_success("2328")


def pay2328_poll_loop():
    """Thread polling: cek tiap 30 detik order awaiting_2328. Jalan
    hanya kalau 2328 dikonfigurasi."""
    if not PAY2328_ENABLED:
        return
    while True:
        try:
            time.sleep(30)
            # S-F: penjaga in-progress (lihat ipaymu_poll_loop).
            if _sweep_try_acquire("pay2328_poll"):
                try:
                    pay2328_poll_once()
                finally:
                    _sweep_release("pay2328_poll")
        except Exception as e:
            log("2328 poll error %s" % e)


PAY2328_RECONCILE_INTERVAL = 600  # 10 menit


def pay2328_reconcile_once():
    """Rekonsiliasi 2328 (audit 2 Des 2026, T15): cerminan Karuhun/
    iPaymu. 2328 tidak punya endpoint list-pembayaran, jadi reconcile
    memverifikasi ulang semua order awaiting_2328 + yang baru
    expired/cancelled (dalam 1 jam + grace terakhir) lewat
    /payment/info by order_id; kalau ternyata SUDAH dibayar tapi poll
    melewatkannya (misal outage), pulihkan ke awaiting_admin +
    auto_paid lalu penuhi. AML lock tidak dipulihkan (admin yang urus)."""
    if not PAY2328_ENABLED:
        return
    now = int(time.time())
    try:
        orders = load_orders()
    except Exception:
        return
    for o in list(orders):
        st = o.get("status")
        if st not in ("awaiting_2328", "expired_2328", "cancelled"):
            continue
        if not o.get("pay2328_uuid"):
            continue
        exp = o.get("pay2328_expired_at") or (o.get("created_at") or 0) + 3600
        if now - exp > 3600 + PAYMENT_GRACE_SECONDS:
            continue
        try:
            info = pay2328_get_payment(o["order_id"])
        except Exception as e:
            log("2328 reconcile %s gagal: %s" % (o["order_id"], e))
            continue
        if not info:
            continue
        pst = info.get("payment_status")
        if pst == "aml_lock":
            continue
        if pst not in ("paid", "overpaid"):
            continue
        if st == "awaiting_2328":
            continue  # poll normal yang urus
        o["status"] = "awaiting_admin"
        o["auto_paid"] = True
        o["paid_source"] = "2328"
        save_one_order(o)
        log("2328 reconcile: order %s terbayar tapi %s, dipulihkan" % (o["order_id"], st))
        if ADMIN_CHAT_ID:
            send_message(ADMIN_CHAT_ID,
                         "♻️ Pembayaran crypto order %s ditemukan saat reconcile "
                         "(status tadinya %s). Order dipulihkan, akun akan dibuat." % (
                             o["order_id"], st))
        _queue_fulfill(o["order_id"], "2328")


def pay2328_reconcile_loop():
    """Thread reconcile 2328 tiap 10 menit (T15). Jalan hanya kalau
    2328 aktif."""
    if not PAY2328_ENABLED:
        return
    while True:
        try:
            time.sleep(PAY2328_RECONCILE_INTERVAL)
            pay2328_reconcile_once()
        except Exception as e:
            log("2328 reconcile error %s" % e)


# ---------------- Penyimpanan lokal ----------------

def _load_json(path, default):
    with DATA_LOCK:
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, type(default)) else default
        except Exception:
            return default


def _load_json_with_backup(path, default):
    """Muat JSON, pulih dari .bak kalau file utama rusak/salah tipe.
    Audit mendalam 7 Des 2026, K2: _load_json mengembalikan default
    kosong begitu file rusak — lalu penyimpanan berikutnya menimpa
    file hanya dengan data baru dan semua data lama hilang permanen
    (itu yang hampir terjadi pada balances.json). .bak hanya dipakai
    kalau file utama ADA dan tidak kosong tapi gagal dibaca (bukan
    kalau file memang belum ada — itu awal yang sah). Balik data
    .bak kalau valid, kalau tidak balik default seperti biasa."""
    data = _load_json(path, default)
    # S-J (lanjutan): `data is not default` saja TIDAK cukup — file
    # 2 byte ({}/[]) menghasilkan dict/list KOSONG yang baru (bukan
    # objek default) sehingga langsung dikembalikan tanpa mencoba
    # .bak, padahal tidak ada penyimpanan sah yang menulis bare {}
    # / [] untuk file-file ini: file kosong yang ada artinya
    # terpotong dan .bak harus dicoba. Jadi data kosong (== default)
    # ikut jatuh ke jalur pulih di bawah.
    if data is not default and data != default:
        return data
    # File utama gagal dibaca. Kalau file memang belum ada, itu awal
    # yang sah — balik default tanpa menyentuh .bak. Kalau file ADA
    # tapi rusak/kosong/salah tipe, coba pulihkan dari .bak.
    # Audit mendalam kedua 7 Des 2026, K-A: baris di bawah dulu
    # _load_json(path + ".bak", None) — _load_json mengembalikan
    # default kalau tipe tidak cocok, dan type(None) adalah NoneType
    # yang tidak pernah cocok dengan dict/list, jadi bak SELALU None
    # dan jalur pulih ini adalah kode mati. Sekarang pakai default
    # yang sama supaya .bak yang valid benar-benar dibaca.
    # S-J: dulu file 2 byte ({}/[]) dianggap "belum ada" dan .bak
    # tidak dicoba — padahal tidak ada satupun penyimpanan sah yang
    # menulis bare {} / [] untuk file-file ini, jadi file 2 byte yang
    # ada artinya terpotong dan .bak harus dicoba.
    if not os.path.exists(path):
        return data
    try:
        bak = _load_json(path + ".bak", default)
    except Exception:
        bak = None
    if bak is not None and bak is not default and isinstance(bak, type(default)):
        log("PERINGATAN %s rusak, pulih dari cadangan"
            % (path,))
        return bak
    return data


_SAVE_RETRY_ATTEMPTS = 5
_SAVE_RETRY_DELAYS = (0.1, 0.2, 0.3, 0.5)


def _save_json(path, data):
    """Tulis JSON atomik (tmp + os.replace) di bawah DATA_LOCK.
    Perbaikan (audit 2 Des 2026, S14): fsync file tmp SEBELUM
    os.replace (tanpa fsync, crash/power-loss bisa merobek file), fsync
    direktori bila didukung, dan nama tmp UNIK per proses (nama bersama
    path + ".tmp" bisa bentrok kalau dua proses bot jalan bersamaan).
    Perbaikan (2 Des 2026): buka file eksplisit encoding UTF-8.
    Tanpa ini, di Windows open() memakai charmap dan json.dump dengan
    ensure_ascii=False melempar UnicodeEncodeError begitu ada karakter
    non-ASCII (nama pengguna dsb), sehingga tiap update gagal diproses
    dan bot diam total.
    Perbaikan (2 Des 2026, WinError 5): kalau os.replace gagal karena
    file tujuan terkunci (salinan backup menyalin file saat bot
    menyimpan), coba ulang sampai _SAVE_RETRY_ATTEMPTS kali dengan
    jeda pendek. Di Windows, file yang sedang dibuka proses lain
    membuat os.replace melempar PermissionError [WinError 5] (errno 13,
    EACCES); insiden 08:50 (states.json, update 214446557 hilang) dan
    20:39 (offset.json) 2 Des 2026 sama-sama dari tabrakan ini.
    Kunci backup hanya dipegang sepersekian detik, jadi retry hampir
    selalu berhasil. Kalau semua retry gagal, error dilempar seperti
    sebelumnya dan bot tidak crash (pemanggil mencatatnya)."""
    with DATA_LOCK:
        for attempt in range(1, _SAVE_RETRY_ATTEMPTS + 1):
            tmp = "%s.tmp.%s.%s" % (path, os.getpid(), secrets.token_hex(4))
            try:
                with open(tmp, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
                    f.flush()
                    try:
                        os.fsync(f.fileno())
                    except Exception:
                        pass
                os.replace(tmp, path)
            except OSError as e:
                # Hanya ulangi kalau benar-benar file terkunci
                # (WinError 5 / EACCES). Galat lain (disk penuh dsb)
                # langsung dilempar, retry tidak ada gunanya.
                _locked = (getattr(e, "errno", None) == 13
                           or getattr(e, "winerror", None) == 5)
                try:
                    os.remove(tmp)
                except Exception:
                    pass
                if _locked and attempt < _SAVE_RETRY_ATTEMPTS:
                    time.sleep(_SAVE_RETRY_DELAYS[
                        min(attempt - 1, len(_SAVE_RETRY_DELAYS) - 1)])
                    continue
                # R-6: galat lain (disk penuh, path hilang, dsb) dulu
                # dilempar tanpa jejak — log dulu supaya penyebab
                # kegagalan simpan tidak hilang diam-diam.
                log("_save_json: %s GAGAL simpan (%s), tidak di-retry"
                    % (path, e))
                raise
            try:
                _dfd = os.open(os.path.dirname(path) or ".", os.O_RDONLY)
                try:
                    os.fsync(_dfd)
                finally:
                    os.close(_dfd)
            except Exception:
                pass
            if attempt > 1:
                log("_save_json: %s tersimpan setelah retry ke-%d "
                    "(file terkunci sesaat)" % (path, attempt))
            return


def _rotate_backup(path, keep=2):
    """Simpan backup berputar (audit 2 Des 2026, S14): .bak.1 (paling
    baru), .bak.2, dst. Satu file .bak yang ditimpa tiap save berarti
    merge rusak langsung meracuni satu-satunya cadangan."""
    try:
        for i in range(keep, 0, -1):
            _src = "%s.bak.%s" % (path, i)
            _dst = "%s.bak.%s" % (path, i + 1)
            if os.path.exists(_src):
                if i + 1 > keep:
                    os.remove(_src)
                else:
                    os.replace(_src, _dst)
        if os.path.exists(path + ".bak"):
            os.replace(path + ".bak", path + ".bak.1")
        with open(path, "rb") as _src, open(path + ".bak", "wb") as _dst:
            _dst.write(_src.read())
    except Exception:
        pass


def load_orders():
    orders = _load_json(ORDERS_FILE, [])
    if orders:
        return orders
    # Kalau file utama kosong/rusak, coba pulihkan dari cadangan.
    # Jangan lanjut diam-diam (audit 2 Des 2026, S15): log ukuran/mtime
    # dan kabari admin, supaya data basi tidak dipakai tanpa sadar.
    try:
        _sz = os.path.getsize(ORDERS_FILE) if os.path.exists(ORDERS_FILE) else -1
        _mt = os.path.getmtime(ORDERS_FILE) if os.path.exists(ORDERS_FILE) else 0
    except Exception:
        _sz, _mt = -1, 0
    log("PERINGATAN load_orders: %s kosong/rusak (ukuran %s, mtime %s), coba pulih dari cadangan" % (
        ORDERS_FILE, _sz, wib_str("%Y-%m-%d %H:%M:%S", _mt) if _mt else "-"))
    try:
        bak = _load_json(ORDERS_FILE + ".bak", [])
        if bak:
            log("orders.json kosong/rusak, pulih dari cadangan (%s order)" % len(bak))
            # Audit mendalam kedua 7 Des 2026, S-D: JANGAN kirim pesan
            # di sini — load_orders dipanggil dari dalam DATA_LOCK
            # (mis. _queue_fulfill), kirim sambil pegang lock memacetkan
            # semua thread lain. Kirim lewat thread daemon + throttle
            # 1 jam (pola _save_balances: alert setelah lock selesai).
            if ADMIN_CHAT_ID and time.time() - _ORDERS_RECOVERY_ALERT_AT[0] > 3600:
                _ORDERS_RECOVERY_ALERT_AT[0] = time.time()
                _msg = ("⚠️ orders.json kosong/rusak (ukuran %s), bot pulih dari cadangan (%s order). "
                        "Cek data order terbaru, mungkin ada yang hilang." % (_sz, len(bak)))
                threading.Thread(target=_send_orders_recovery_alert,
                                 args=(_msg,), daemon=True).start()
            return bak
    except Exception:
        pass
    return orders


_ORDERS_RECOVERY_ALERT_AT = [0.0]


def _send_orders_recovery_alert(msg):
    """Kirim alert pemulihan orders.json (dijalankan di thread sendiri
    supaya tidak memegang DATA_LOCK saat kirim)."""
    try:
        send_message(ADMIN_CHAT_ID, msg)
    except Exception:
        pass


def _safe_int(v, default=0):
    """int() yang tidak pernah melempar (audit mendalam 7 Des 2026,
    S3/S1): field korup ("abc", None, list) kembali ke default
    alih-alih mematikan pemanggil. Dipakai untuk _v dan aritmetika
    per order di jalur simpan/poll."""
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def save_orders(orders):
    """Simpan orders.json dengan GABUNG (merge) supaya tidak ada order
    yang hilang. Sebelumnya save_orders menimpa file mentah-mentah:
    kalau thread A memuat daftar, lalu thread B menambah order baru dan
    menyimpan, lalu thread A menyimpan salinan lamanya, order baru dari
    thread B ikut terhapus. Itu yang menghilangkan order D5E885
    (1 Des 2026): pembeli sudah bayar Rp2.112 tapi ordernya tidak ada
    lagi di file, jadi polling tidak pernah mendeteksi pembayarannya.
    Order tidak pernah dihapus dari daftar (hanya status yang berubah),
    jadi aman untuk mempertahankan order yang ada di disk tapi tidak
    ada di `orders`, sambil tetap memakai versi terbaru dari `orders`
    untuk order yang sama.
    VERSI (audit 2 Des 2026, K8): tiap order punya `_v` monotonik
    (dinaikkan save_one_order). Saat merge, salinan disk yang versinya
    LEBIH BARU tidak boleh ditimpa salinan masuk yang lebih lama —
    itu yang bikin status baru (done/cancelled) kembali jadi
    awaiting_karuhun gara-gara snapshot basi. Kalau versi masuk < versi
    disk, pertahankan disk."""
    with DATA_LOCK:
        try:
            current = _load_json(ORDERS_FILE, [])
        except Exception:
            current = []
        by_id = {}
        for o in current:
            if isinstance(o, dict) and o.get("order_id"):
                by_id[o["order_id"]] = o
        for o in orders:
            if isinstance(o, dict) and o.get("order_id"):
                _disk = by_id.get(o["order_id"])
                if _disk is not None and _safe_int(o.get("_v")) < _safe_int(_disk.get("_v")):
                    # Salinan masuk lebih lama dari disk: jangan timpa.
                    continue
                # AKAR (2 Des 2026, insiden 56B234): naikkan _v kalau isi
                # order berubah dari disk. Sebelumnya hanya
                # save_one_order yang menaikkan _v; save_orders penuh
                # (mis. show_karuhun_qris) tidak pernah menaikkan _v,
                # jadi simpanan basi dengan _v sama bisa menimpa status
                # baru (awaiting_karuhun kembali jadi
                # awaiting_payment_choice) dan pembayaran tidak
                # terdeteksi. Sekarang SEMUA jalur simpan terlindungi.
                if _disk is None:
                    o["_v"] = _safe_int(o.get("_v")) + 1
                else:
                    _o_cmp = {k: v for k, v in o.items() if k != "_v"}
                    _d_cmp = {k: v for k, v in _disk.items() if k != "_v"}
                    if _o_cmp != _d_cmp:
                        o["_v"] = max(_safe_int(o.get("_v")), _safe_int(_disk.get("_v"))) + 1
                by_id[o["order_id"]] = o
        merged = []
        seen = set()
        for o in current:
            if isinstance(o, dict) and o.get("order_id") and o["order_id"] in by_id:
                merged.append(by_id[o["order_id"]])
                seen.add(o["order_id"])
        for o in orders:
            if isinstance(o, dict) and o.get("order_id") and o["order_id"] not in seen:
                merged.append(o)
                seen.add(o["order_id"])
        # Rotasi SEBELUM menimpa (audit 14 Des 2026): .bak harus
        # versi sebelumnya, bukan hasil merge terbaru.
        _rotate_backup(ORDERS_FILE)
        _save_json(ORDERS_FILE, merged)


def save_one_order(order):
    """Simpan SATU order saja (berdasarkan order_id) tanpa menyentuh
    status order lain. Dipakai poll loop saat memperbarui satu order
    (misal countdown/expiry), supaya snapshot lama yang dipegang loop
    tidak menimpa status order lain yang sudah berubah (misal order yang
    baru saja dipenuhi jadi done lalu kembali ke awaiting_karuhun —
    audit 1 Des 2026, temuan K3). Versi `_v` dinaikkan dari versi disk
    supaya save_orders() berikutnya tidak menimpa tulisan ini dengan
    salinan lama (audit 2 Des 2026, K8)."""
    if not isinstance(order, dict) or not order.get("order_id"):
        return
    with DATA_LOCK:
        orders = load_orders()
        for i, o in enumerate(orders):
            # Perawatan 21 Des 2026 pagi: entri korup bukan dict /
            # _v bukan angka tidak boleh memacetkan simpan order valid.
            if isinstance(o, dict) and o.get("order_id") == order["order_id"]:
                # Salinan basi tidak boleh menimpa tulisan lebih baru
                # (audit 14 Des 2026, worker paralel).
                if _safe_int(order.get("_v")) < _safe_int(o.get("_v")):
                    return
                order["_v"] = _safe_int(o.get("_v")) + 1
                orders[i] = order
                break
        else:
            order["_v"] = _safe_int(order.get("_v")) + 1
            orders.append(order)
        save_orders(orders)


def load_users():
    return _load_json(USERS_FILE, {})


# Rekam admin alert "penyimpanan users.json ditolak" (pengaman 2 Des 2026):
# terakhir dikirim, throttle 1 jam supaya load rusak yang berulang
# tidak membanjiri admin tiap ada pesan masuk.
_USERS_SAVE_REFUSED_AT = [0]


def save_users(users):
    """Simpan users.json. Kembalikan True kalau tersimpan, False kalau ditolak.
    PENGAMAN (2 Des 2026, insiden users.json): JANGAN pernah menimpa
    daftar pengguna yang ada dengan daftar yang LEBIH SEDIKIT — itu
    hanya bisa terjadi kalau load gagal / snapshot basi. Kasus nyata:
    load_users() mengembalikan {} lalu track_user() menyimpan 1 pengguna
    dan 66 pengguna hilang. Termasuk kasus ekstrem dict kosong {}.
    Kalau ditolak, log + kabari admin (throttle 1 jam) supaya ketahuan,
    dan kembalikan False. track_user() yang ditolak akan memuat ulang
    data disk yang benar pada pesan berikutnya (self-healing).
    Sebelum menimpa, putar cadangan .bak supaya data lama bisa pulih.
    track_user() tetap bekerja normal kalau datanya tidak berkurang."""
    if not isinstance(users, dict):
        log("save_users: ditolak, data bukan dict (%s)" % type(users).__name__)
        return False
    _refused = False
    _n_new = len(users)
    _n_disk = -1
    with DATA_LOCK:
        try:
            _current = _load_json(USERS_FILE, {})
        except Exception:
            _current = {}
        if isinstance(_current, dict):
            _n_disk = len(_current)
        if isinstance(_current, dict) and _n_new < _n_disk:
            _refused = True
        else:
            # Cadangan dulu (sebelum menimpa): .bak = data lama yang
            # masih bagus, .bak.1/.bak.2 = cadangan sebelumnya.
            _rotate_backup(USERS_FILE)
            _save_json(USERS_FILE, users)
    if _refused:
        log("save_users: DITOLAK menyimpan %s pengguna (disk punya %s). "
            "Kemungkinan load basi/rusak; daftar pengguna dipertahankan."
            % (_n_new, _n_disk))
        if ADMIN_CHAT_ID and time.time() - _USERS_SAVE_REFUSED_AT[0] > 3600:
            _USERS_SAVE_REFUSED_AT[0] = time.time()
            send_message(ADMIN_CHAT_ID,
                         "⚠️ Penyimpanan users.json DITOLAK demi keamanan data: "
                         "bot mencoba menyimpan %s pengguna padahal di disk ada %s. "
                         "Daftar pengguna TIDAK berubah. Cek bot/log." % (_n_new, _n_disk))
        return False
    return True


def track_user(chat_id, username="", first_name=""):
    """Catat pengguna bot (khusus admin yang bisa melihat datanya).
    Dipanggil di setiap pesan dan tombol yang masuk. Kalau pengguna baru
    dan bukan admin, kabari admin sekali. Kembalikan True kalau baru.
    Load-modify-save dibungkus DATA_LOCK (audit 2 Des 2026, S16):
    dua pesan bersamaan tidak boleh saling membuang increment/flag."""
    with DATA_LOCK:
        users = load_users()
        key = str(chat_id)
        now = int(time.time())
        rec = users.get(key)
        is_new = rec is None
        if is_new:
            rec = {"username": username or "", "first_name": first_name or "",
                   "first_seen": now, "last_seen": now, "count": 0}
            users[key] = rec
        rec["username"] = username or rec.get("username") or ""
        rec["first_name"] = first_name or rec.get("first_name") or ""
        rec["last_seen"] = now
        rec["count"] = (rec.get("count") or 0) + 1
        save_users(users)
    if is_new and chat_id != ADMIN_CHAT_ID and ADMIN_CHAT_ID:
        label = ("@" + username) if username else (first_name or "-")
        send_message(ADMIN_CHAT_ID,
                     "👤 Pengguna baru bot\n"
                     "%s\n"
                     "ID: %s" % (label, chat_id))
    return is_new


def show_users(admin_chat_id):
    """Daftar pengguna bot, khusus admin. Urut dari yang terakhir aktif."""
    users = load_users()
    if not users:
        send_message(admin_chat_id, "👥 Pengguna Bot (0)\n\nBelum ada pengguna.")
        return
    items = sorted(users.items(),
                   key=lambda kv: kv[1].get("last_seen") or 0, reverse=True)[:20]
    lines = ["👥 Pengguna Bot (%s)" % len(users), ""]
    for i, (cid, u) in enumerate(items, 1):
        total, akun = buyer_stats(int(cid))
        label = ("@" + u.get("username")) if u.get("username") else (u.get("first_name") or "-")
        first = wib_str("%d %b %Y %H:%M", u.get("first_seen") or 0)
        last = wib_str("%d %b %Y %H:%M", u.get("last_seen") or 0)
        lines.append("%s. %s — ID: %s" % (i, label, cid))
        lines.append("   Order: %s | Belanja: %s" % (akun, rp(total)))
        lines.append("   Pertama: %s | Terakhir: %s" % (first, last))
    send_message(admin_chat_id, "\n".join(lines), reply_markup=inline_keyboard([
        [("← Kembali ke Panel Admin", "admin_panel")],
    ]))


# ---------------- SALDO PEMBELI (deposit, Sendy 2 Des 2026) ----------------
# Ide dari script contoh admin MM Shorca: potong saldo dulu sebelum
# order ke supplier, refund otomatis ke saldo kalau gagal, refund cuma
# sekali per order, order yang tertunda dilanjutkan saat bot restart,
# idempotency anti-dobel. Semua perubahan saldo di sini atomik di bawah
# DATA_LOCK (load-modify-save satu bagian, tidak ada baca-tulis di luar
# lock), supaya dua ketukan / dua thread tidak memotong atau mengkredit
# 2x. File balances.json: {"users": {cid: {"balance": int,
# "updated_at": int}}, "debits": {order_id: {...}},
# "credited_txids": [txid top up yang sudah dikredit]}.
# File topups.json: list riwayat top up (lihat load_topups).
# Saldo pembeli TIDAK ADA HUBUNGANNYA dengan saldo reseller MM
# (balance_snapshot.json) — jangan dicampur.


def _load_balances():
    """Muat balances.json. Format baru dict; kalau file rusak/kosong,
    kembalikan struktur kosong (saldo 0 untuk semua). Audit mendalam
    7 Des 2026, K2: file rusak dipulihkan dulu dari .bak (jangan
    langsung dianggap kosong — itu yang menghapus saldo semua pembeli
    lain saat penyimpanan berikutnya)."""
    d = _load_json_with_backup(USER_BALANCES_FILE, {})
    if not isinstance(d, dict):
        return {"users": {}, "debits": {}, "credited_txids": [],
                "credits": {}}
    if not isinstance(d.get("users"), dict):
        d["users"] = {}
    if not isinstance(d.get("debits"), dict):
        d["debits"] = {}
    if not isinstance(d.get("credited_txids"), list):
        d["credited_txids"] = []
    # Ledger kredit (audit mendalam 15 Des 2026): tiap kredit dompet
    # yang harus tepat-sekali dicatat di sini dalam penyimpanan yang
    # SAMA dengan kenaikan saldo, jadi crash di titik mana pun tidak
    # bisa mengkredit dua kali atau menghilangkan kredit.
    if not isinstance(d.get("credits"), dict):
        d["credits"] = {}
    return d


_BALANCES_SAVE_REFUSED_AT = [0.0]


def _save_balances(bals):
    """Simpan balances.json. Balik True kalau tersimpan, False kalau
    ditolak. PENGAMAN (audit mendalam 7 Des 2026, K2, pola save_users):
    JANGAN pernah menimpa daftar saldo yang ada dengan daftar yang
    LEBIH SEDIKIT — itu hanya bisa terjadi kalau load gagal/rusak.
    Kalau ditolak, log + kabari admin (throttle 1 jam); pemanggil
    WAJIB memeriksa balikannya (kredit yang ditolak = tidak terjadi,
    bukan diam-diam hilang). Sebelum menimpa, putar cadangan .bak —
    tapi hanya kalau file saat ini valid, supaya .bak yang baik tidak
    tertimpa salinan file yang rusak."""
    if not isinstance(bals, dict) or not isinstance(bals.get("users"), dict):
        log("_save_balances: ditolak, data bukan dict users")
        return False
    _n_new = len(bals.get("users") or {})
    _refused = False
    _n_disk = -1
    _disk_ok = False
    with DATA_LOCK:
        try:
            _current = _load_json(USER_BALANCES_FILE, {})
        except Exception:
            _current = {}
        if isinstance(_current, dict) and isinstance(_current.get("users"), dict):
            _n_disk = len(_current["users"])
            _disk_ok = True
        if _n_disk >= 0 and _n_new < _n_disk:
            _refused = True
        else:
            if _disk_ok:
                _rotate_backup(USER_BALANCES_FILE)
            _save_json(USER_BALANCES_FILE, bals)
    if _refused:
        log("_save_balances: DITOLAK menyimpan %s pengguna (disk punya %s). "
            "Kemungkinan load basi/rusak; saldo dipertahankan."
            % (_n_new, _n_disk))
        if ADMIN_CHAT_ID and time.time() - _BALANCES_SAVE_REFUSED_AT[0] > 3600:
            _BALANCES_SAVE_REFUSED_AT[0] = time.time()
            send_message(ADMIN_CHAT_ID,
                         "⚠️ Penyimpanan balances.json DITOLAK demi keamanan data: "
                         "bot mencoba menyimpan %s pengguna padahal di disk ada %s. "
                         "Saldo TIDAK berubah. Cek bot/log." % (_n_new, _n_disk))
        return False
    return True


def get_user_balance(chat_id):
    """Saldo pembeli (Rp). 0 kalau belum pernah top up. Hanya baca."""
    try:
        users = _load_balances().get("users") or {}
        rec = users.get(str(chat_id)) or {}
        return int(rec.get("balance") or 0)
    except Exception:
        return 0


def _credit_balance(chat_id, amount, reason=""):
    """Tambah saldo pembeli (top up berhasil / refund). Balik saldo
    baru. Dipanggil hanya dari jalur yang sudah memastikan nominalnya
    (top up: txid belum pernah dikredit; refund: flag belum diset).
    Bukan untuk kredit umum tanpa penjaga idempotensi."""
    amount = int(amount or 0)
    if amount <= 0:
        return get_user_balance(chat_id)
    with DATA_LOCK:
        bals = _load_balances()
        users = bals.setdefault("users", {})
        rec = users.get(str(chat_id)) or {"balance": 0}
        rec["balance"] = int(rec.get("balance") or 0) + amount
        rec["updated_at"] = int(time.time())
        users[str(chat_id)] = rec
        if not _save_balances(bals):
            # Audit mendalam 7 Des 2026, K2: penyimpanan ditolak
            # (guard anti-menyusut) = kredit TIDAK terjadi. Lempar
            # supaya pemanggil tahu (jalur refund menangkapnya dan
            # bisa mencoba lagi, bukan diam-diam menganggap beres).
            raise RuntimeError("penyimpanan balances.json ditolak")
        new_bal = rec["balance"]
    log("saldo +%s ke %s (%s), saldo baru %s" % (rp(amount), chat_id, reason, rp(new_bal)))
    return new_bal


def _credit_ledger_entry(key):
    """Entri ledger kredit untuk kunci ini, atau None. Hanya baca."""
    try:
        return (_load_balances().get("credits") or {}).get(key)
    except Exception:
        return None


def _credit_balance_once(key, chat_id, amount, reason=""):
    """Kredit saldo TEPAT SEKALI per kunci ledger (audit mendalam
    15 Des 2026, ledger refund atomik). Kenaikan saldo dan catatan
    ledger ditulis dalam SATU _save_balances yang sama (pola debits
    di _debit_balance_for_order), jadi tidak ada jendela crash yang
    bisa mengkredit dua kali atau menandai selesai tanpa kredit.
    Balik (True, saldo_baru) kalau kredit dilakukan sekarang,
    (False, saldo_sekarang) kalau kunci sudah pernah dikredit.
    Lempar RuntimeError kalau penyimpanan ditolak (kredit TIDAK
    terjadi, pemanggil boleh mencoba lagi)."""
    amount = int(amount or 0)
    if amount <= 0 or not key:
        return False, get_user_balance(chat_id)
    with DATA_LOCK:
        bals = _load_balances()
        credits = bals.setdefault("credits", {})
        if key in credits:
            return False, get_user_balance(chat_id)
        users = bals.setdefault("users", {})
        rec = users.get(str(chat_id)) or {"balance": 0}
        rec["balance"] = int(rec.get("balance") or 0) + amount
        rec["updated_at"] = int(time.time())
        users[str(chat_id)] = rec
        credits[key] = {"chat_id": int(chat_id), "amount": amount,
                        "at": int(time.time()), "reason": str(reason)[:200]}
        if not _save_balances(bals):
            raise RuntimeError("penyimpanan balances.json ditolak")
        new_bal = rec["balance"]
    log("saldo +%s ke %s (%s), saldo baru %s" % (rp(amount), chat_id, reason, rp(new_bal)))
    return True, new_bal


def _debit_balance_for_order(chat_id, order_id, amount):
    """Potong saldo untuk SATU order. Balik True kalau berhasil.
    Idempoten per order_id: jejak debit disimpan di balances.json,
    jadi ketukan ganda / crash di antara potong dan tandai order
    tidak memotong 2x — pemotongan kedua untuk order_id yang sama
    langsung dianggap berhasil tanpa memotong lagi. Balik False kalau
    saldo kurang (tidak ada yang dipotong)."""
    amount = int(amount or 0)
    if amount <= 0:
        return False
    with DATA_LOCK:
        bals = _load_balances()
        debits = bals.setdefault("debits", {})
        if order_id in debits:
            _prev = debits.get(order_id) or {}
            if (int(_prev.get("amount") or 0) != amount
                    or int(_prev.get("chat_id") or 0) != int(chat_id)):
                # Marker debit lama nominal/pembeli beda bukan bukti
                # order ini lunas (audit mendalam 15 Des 2026).
                log("debit %s ditolak: marker lama %s untuk %s, "
                    "permintaan %s untuk %s"
                    % (order_id, _prev.get("amount"),
                       _prev.get("chat_id"), amount, chat_id))
                return False
            return True
        users = bals.setdefault("users", {})
        rec = users.get(str(chat_id)) or {"balance": 0}
        bal = int(rec.get("balance") or 0)
        if bal < amount:
            return False
        rec["balance"] = bal - amount
        rec["updated_at"] = int(time.time())
        users[str(chat_id)] = rec
        debits[order_id] = {"chat_id": int(chat_id), "amount": amount,
                            "at": int(time.time())}
        if not _save_balances(bals):
            # Audit mendalam 7 Des 2026, K2: penyimpanan ditolak =
            # debit TIDAK terjadi. Balik False supaya pemanggil tidak
            # menganggap saldo sudah terpotong.
            return False
    log("saldo -%s dari %s untuk order %s" % (rp(amount), chat_id, order_id))
    return True


def _reverse_debit_for_order(order_id, chat_id, amount, reason=""):
    """Kembalikan debit saldo satu order ATOMIK (audit mendalam
    15 Des 2026): kenaikan saldo, entri ledger debit_refund, dan
    penghapusan marker debit dalam SATU penyimpanan balances.json.
    Dulu kredit balik dan pop marker adalah dua save terpisah; crash
    di antaranya meninggalkan marker sehingga ketukan Bayar Saldo
    berikutnya dianggap lunas tanpa memotong (order gratis).
    Balik (True, saldo_baru) kalau dikembalikan sekarang,
    (False, saldo) kalau sudah pernah dikembalikan."""
    amount = int(amount or 0)
    if amount <= 0:
        return False, get_user_balance(chat_id)
    _key = "debit_refund:%s" % order_id
    with DATA_LOCK:
        bals = _load_balances()
        credits = bals.setdefault("credits", {})
        if _key in credits:
            # Sudah dikembalikan; pastikan marker debit ikut bersih.
            if order_id in (bals.get("debits") or {}):
                bals["debits"].pop(order_id, None)
                _save_balances(bals)
            return False, get_user_balance(chat_id)
        users = bals.setdefault("users", {})
        rec = users.get(str(chat_id)) or {"balance": 0}
        rec["balance"] = int(rec.get("balance") or 0) + amount
        rec["updated_at"] = int(time.time())
        users[str(chat_id)] = rec
        credits[_key] = {"chat_id": int(chat_id), "amount": amount,
                         "at": int(time.time()),
                         "reason": str(reason)[:200]}
        bals.setdefault("debits", {}).pop(order_id, None)
        if not _save_balances(bals):
            raise RuntimeError("penyimpanan balances.json ditolak")
        new_bal = rec["balance"]
    log("saldo +%s ke %s (%s), saldo baru %s"
        % (rp(amount), chat_id, reason, rp(new_bal)))
    return True, new_bal


def load_topups():
    return _load_json_with_backup(TOPUPS_FILE, [])


def save_topups(topups):
    # Audit mendalam 7 Des 2026, K2: putar cadangan dulu (hanya kalau
    # file saat ini valid) supaya topup yang sudah ada bisa pulih.
    # Audit mendalam kedua 7 Des 2026, K-B: guard dulu
    # _load_json(TOPUPS_FILE, None) — NoneType tidak pernah cocok
    # dengan list, jadi rotasi TIDAK PERNAH jalan. Sekarang [].
    # Seluruh simpan dibungkus DATA_LOCK supaya rotasi tidak balapan
    # dengan thread lain.
    with DATA_LOCK:
        try:
            if isinstance(_load_json(TOPUPS_FILE, []), list):
                _rotate_backup(TOPUPS_FILE)
        except Exception:
            pass
        _save_json(TOPUPS_FILE, topups)


def save_one_topup(topup):
    """Simpan SATU top up (berdasarkan topup_id), gabung dengan yang
    ada di disk seperti save_one_order (supaya snapshot basi tidak
    menghapus top up lain)."""
    if not isinstance(topup, dict) or not topup.get("topup_id"):
        return
    with DATA_LOCK:
        topups = load_topups()
        for i, t in enumerate(topups):
            if t.get("topup_id") == topup["topup_id"]:
                topups[i] = topup
                break
        else:
            topups.append(topup)
        save_topups(topups)


def find_topup(topups, topup_id):
    for t in topups or []:
        if t.get("topup_id") == topup_id:
            return t
    return None


def new_topup_id():
    """ID top up: TP-TANGGAL-JAM-HEX_ACAK (unik, aman untuk kunci
    idempotency Karuhun dan nama file)."""
    _hex = secrets.token_hex(4).upper()
    return "TP-%s-%s-%s" % (wib_str("%Y%m%d"), wib_str("%H%M%S"), _hex)


def find_pending_topup(topups, chat_id):
    """Top up pembeli yang masih menunggu bayar (QRIS live). Top up
    yang QRIS-nya sudah lewat masa berlaku + grace bukan pending lagi
    (poll akan menandainya kedaluwarsa)."""
    now = int(time.time())
    for t in topups or []:
        if t.get("buyer_chat_id") != chat_id:
            continue
        if t.get("status") != "awaiting_karuhun":
            continue
        exp = int(t.get("karuhun_expired_at")
                  or (t.get("created_at") or 0) + KARUHUN_QRIS_TTL)
        if now >= exp + PAYMENT_GRACE_SECONDS:
            continue
        return t
    return None


def _is_wallet_paid_order(order):
    """True kalau order ini SUDAH DIBAYAR pembeli, dibuktikan secara
    positif: bayar pakai saldo (paid_via_balance / balance_paid > 0)
    atau auto_paid (QRIS Karuhun/iPaymu/2328 terdeteksi, konfirmasi
    admin untuk QRIS Manual, atau PO yang sudah dibayar). Audit
    mendalam 7 Des 2026, F6: versi lama mengembalikan True kalau
    manual_total > 0 — padahal manual_total sudah > 0 sejak order
    dibuat, bahkan sebelum bayar. Dipakai gerbang kredit dompet —
    order belum bayar tidak pernah boleh dikredit."""
    # Perawatan 22 Des 2026, skenario (f): entri korup bukan dict /
    # nominal bukan angka tidak boleh crash gerbang ini — satu entri
    # rusak memacetkan sapuan kredit semua order valid di belakangnya.
    # Nominal korup bukan bukti bayar.
    if not isinstance(order, dict) or not order:
        return False
    if order.get("paid_via_balance"):
        return True
    if _safe_int(order.get("balance_paid")) > 0:
        return True
    if order.get("auto_paid"):
        return True
    # Insiden 8 Des 2026: order GXP bayar Karuhun tidak pernah dapat
    # auto_paid (karuhun_poll_once hanya menyimpan txid + nominal),
    # jadi gerbang ketat F6 di atas diam-diam melewatkan sapuan
    # preorder 40+ menit padahal MM sudah success. karuhun_paid_amount
    # hanya ditulis saat API Karuhun positif bilang terbayar (F8),
    # jadi ini bukti bayar yang sama kuatnya dengan auto_paid.
    if _safe_int(order.get("karuhun_paid_amount")) > 0:
        return True
    return False


# Klaim refund per order (audit mendalam 15 Des 2026): dua pemanggil
# bersamaan (fulfill parsial + sapuan kredit) tidak boleh sama-sama
# menganggap dirinya yang mengkredit lalu mengirim pesan dobel.
# Uang sendiri sudah tepat-sekali lewat ledger; klaim ini menjaga
# pesan/status penutupnya. Di memori saja: crash melepas klaim dan
# jalur ledger di bawah yang melanjutkan.
_REFUND_IN_PROGRESS = set()
_REFUND_IN_PROGRESS_LOCK = threading.Lock()


def _refund_balance_order(order, amount, reason):
    _oid = (order or {}).get("order_id")
    if not _oid:
        return False
    with _REFUND_IN_PROGRESS_LOCK:
        if _oid in _REFUND_IN_PROGRESS:
            return False
        _REFUND_IN_PROGRESS.add(_oid)
    try:
        return _refund_balance_order_inner(order, amount, reason)
    finally:
        with _REFUND_IN_PROGRESS_LOCK:
            _REFUND_IN_PROGRESS.discard(_oid)


def _refund_balance_order_inner(order, amount, reason):
    """Kredit ke dompet/saldo pembeli, CUMA SEKALI per order.
    Balik True kalau kredit dilakukan sekarang ATAU kredit sudah
    masuk tapi flag order belum sempat ditandai (crash di antaranya:
    pemanggil tetap harus menutup order + kabari pembeli).
    Berlaku untuk SEMUA order berbayar, saldo maupun QRIS (Sendy
    2 Des 2026 23:09: tidak ada retry lagi, order gagal langsung
    dikredit ke dompet; untuk QRIS ini kredit toko, BUKAN refund
    tunai ShopeePay).

    Audit mendalam 15 Des 2026, ledger refund atomik: dulu flag
    balance_refunded disimpan ke orders.json DULU baru kredit ke
    balances.json — crash di antara keduanya membuat flag menempel
    selamanya, kredit tidak pernah masuk, dan sapuan berikutnya
    langsung balik False (uang pembeli hilang diam-diam). Sekarang
    kredit dicatat di ledger balances.json dalam penyimpanan yang
    sama dengan kenaikan saldo (_credit_balance_once, kunci
    refund:<order_id>), flag order hanya cermin sesudahnya:
    - flag ada + ledger ada  = selesai, balik False.
    - flag ada, ledger tidak ada = crash lama, kredit sekarang.
    - flag tidak ada, ledger ada = kredit sudah masuk, tandai flag.
    - keduanya tidak ada = kredit, lalu tandai flag."""
    if not order or not _is_wallet_paid_order(order):
        return False
    amount = int(amount or 0)
    if amount <= 0:
        return False
    _oid = order.get("order_id")
    _key = "refund:%s" % _oid
    fresh = find_order(load_orders(), _oid)
    if not fresh:
        return False
    _flagged = bool(fresh.get("balance_refunded")
                    or fresh.get("wallet_credited"))
    if _flagged:
        # Nominal yang sudah ditandai sebelum crash adalah nominal
        # yang dijanjikan ke pembeli; pakai itu, bukan hitungan ulang.
        amount = int(fresh.get("balance_refunded")
                     or fresh.get("wallet_credited") or amount)
    _entry = _credit_ledger_entry(_key)
    if _flagged and _entry:
        return False
    if _flagged and not fresh.get("balance_refund_at"):
        # Flag dari sebelum ledger ada (sebelum 15 Des 2026): kredit
        # lamanya tidak bisa dibuktikan dari data, dan mengkredit
        # ulang jauh lebih berbahaya daripada membiarkannya. Seed
        # entri ledger TANPA memindahkan uang supaya panggilan
        # berikutnya berhenti di sini.
        with DATA_LOCK:
            _bals = _load_balances()
            _bals.setdefault("credits", {})[_key] = {
                "chat_id": int(order.get("buyer_chat_id") or 0),
                "amount": amount, "at": int(time.time()),
                "reason": "seed flag refund lama", "seeded": True}
            _save_balances(_bals)
        log("refund %s: flag lama di-seed ke ledger tanpa kredit ulang"
            % _oid)
        return False
    if _entry:
        # Kredit sudah masuk (crash sebelum flag tersimpan): pakai
        # nominal ledger, tandai flag, pemanggil lanjut menutup order.
        amount = int(_entry.get("amount") or amount)
    else:
        # Intent persisten SEBELUM kredit: crash sebelum kredit
        # meninggalkan intent yang diselesaikan sapuan rekonsiliasi
        # ledger, termasuk refund parsial order done dan batal PO
        # yang tidak punya sapuan status sendiri.
        with DATA_LOCK:
            _fresh_i = find_order(load_orders(), _oid)
            if _fresh_i and not _fresh_i.get("wallet_credit_intent"):
                _fresh_i["wallet_credit_intent"] = {
                    "amount": amount, "reason": str(reason)[:200],
                    "at": int(time.time())}
                save_one_order(_fresh_i)
        try:
            _credited, _bal = _credit_balance_once(
                _key, order["buyer_chat_id"], amount,
                "refund %s: %s" % (_oid, reason))
        except Exception as e:
            log("REFUND GAGAL kredit %s order %s ke %s: %s"
                % (rp(amount), _oid, order.get("buyer_chat_id"), e))
            if ADMIN_CHAT_ID:
                send_message(ADMIN_CHAT_ID,
                             "⚠️ Refund saldo order %s (%s) gagal masuk "
                             "ke saldo pembeli %s. Sapuan akan mencoba "
                             "lagi otomatis." % (
                                 _oid, rp(amount),
                                 order.get("buyer_chat_id")))
            return False
        if not _credited:
            # Balapan dengan pemanggil lain yang baru saja mengkredit:
            # nominal ledger yang berlaku.
            _entry = _credit_ledger_entry(_key) or {}
            amount = int(_entry.get("amount") or amount)
    with DATA_LOCK:
        _fresh2 = find_order(load_orders(), _oid)
        if _fresh2:
            _fresh2["balance_refunded"] = amount
            _fresh2["wallet_credited"] = amount
            _fresh2["balance_refund_reason"] = reason
            _fresh2["balance_refund_at"] = int(time.time())
            _fresh2.pop("wallet_credit_intent", None)
            save_one_order(_fresh2)
    # Cerminkan ke dict pemanggil juga (dipakai sesudahnya).
    order["balance_refunded"] = amount
    order["wallet_credited"] = amount
    order["balance_refund_reason"] = reason
    log("refund saldo %s order %s (%s)" % (rp(amount), _oid, reason))
    return True


def _refund_balance_order_terminal(order, reason):
    """Kredit PENUH order berbayar yang gagal total ke dompet pembeli
    (Sendy 2 Des 2026 23:09: tidak ada retry lagi — begitu gagal
    terminal, uang langsung masuk dompet). Set status 'refunded',
    kabari pembeli + admin. Balik True kalau kredit dilakukan.
    Jumlah: yang dipotong saldo (balance_paid) kalau bayar pakai
    saldo, kalau tidak yang dibayar QRIS — audit mendalam 7 Des
    2026, F8: utamakan karuhun_paid_amount (nominal token yang
    benar-benar dibayar, bisa token lama regen), baru
    karuhun_amount, baru manual_total. Untuk QRIS ini kredit toko,
    BUKAN refund tunai ShopeePay."""
    if order.get("paid_via_balance"):
        amount = int(order.get("balance_paid") or order.get("manual_total") or 0)
    else:
        amount = int(order.get("karuhun_paid_amount")
                     or order.get("karuhun_amount") or order.get("manual_total") or 0)
    if not _refund_balance_order(order, amount, reason):
        return False
    fresh = find_order(load_orders(), order.get("order_id"))
    if fresh:
        fresh["status"] = "refunded"
        fresh["api_error"] = str(reason)[:200]
        save_one_order(fresh)
    bal = get_user_balance(order["buyer_chat_id"])
    _buyer = order.get("buyer_username")
    _hello = ("@" + _buyer) if _buyer else "kamu"
    # Pesan pembeli memakai teks permohonan maaf pertama yang sudah
    # disetujui (pembuka + penutup sama); kalimat tengahnya diganti:
    # uang sudah masuk dompet (bukan "akan dikirim begitu stok kembali").
    # Pre-order dibatalkan admin supplier (GXP GPY, 3 Des 2026): pesannya
    # beda — bukan "stok supplier lagi habis", karena PO batal bukan
    # soal stok. Teks biasa (yang sudah disetujui) tidak berubah.
    _po_cancel = "pre-order dibatalkan" in str(reason)
    # Pre-Order Regular (Sendy, 6 Des 2026): teks gagal terminal PO
    # Regular — JANGAN pakai teks GXP di bawah (itu menyebut
    # "GSuite X Payment"). PO Regular yang gagal terminal (bukan
    # karena stok — stok kembali menunggu, bukan dikredit) dikredit
    # penuh seperti order biasa, dengan teksnya sendiri.
    _po_regular = bool(order.get("po_regular"))
    _po_label = order.get("product_name") or "Regular"
    if order.get("paid_via_balance"):
        if _po_regular:
            _buyer_text = ("Hai %s, maaf banget ya, pre-order %s kamu "
                           "gagal dibuat supplier. %s sudah kembali ke saldo kamu. "
                           "Saldo sekarang: %s. Bisa dipakai order lagi: order seperti biasa, lalu pilih 💰 Bayar pakai Saldo di layar bayar. "
                           "Terima kasih sudah sabar menunggu 🙏" % (
                               _hello, _po_label, rp(amount), rp(bal)))
        elif _po_cancel:
            _buyer_text = ("Hai %s, maaf banget ya, pre-order GSuite Special (Support Payment) kamu "
                           "dibatalkan admin supplier. %s sudah kembali ke saldo kamu. "
                           "Saldo sekarang: %s. Bisa dipakai order lagi: order seperti biasa, lalu pilih 💰 Bayar pakai Saldo di layar bayar. "
                           "Terima kasih sudah sabar menunggu 🙏" % (
                               _hello, rp(amount), rp(bal)))
        else:
            _buyer_text = ("Hai %s, maaf banget ya order kamu sempat tertunda karena stok "
                           "supplier lagi habis. %s sudah kembali ke saldo kamu. "
                           "Saldo sekarang: %s. Bisa dipakai order lagi: order seperti biasa, lalu pilih 💰 Bayar pakai Saldo di layar bayar. "
                           "Terima kasih sudah sabar menunggu 🙏" % (
                               _hello, rp(amount), rp(bal)))
        _via = "bayar pakai saldo"
    else:
        if _po_regular:
            _buyer_text = ("Hai %s, maaf banget ya, pre-order %s kamu "
                           "gagal dibuat supplier. %s sudah masuk ke dompet kamu sebagai "
                           "kredit toko. Saldo dompet sekarang: %s. Bisa dipakai order lagi: order seperti biasa, lalu pilih 💰 Bayar pakai Saldo di layar bayar. "
                           "Terima kasih sudah sabar menunggu 🙏" % (
                               _hello, _po_label, rp(amount), rp(bal)))
        elif _po_cancel:
            _buyer_text = ("Hai %s, maaf banget ya, pre-order GSuite Special (Support Payment) kamu "
                           "dibatalkan admin supplier. %s sudah masuk ke dompet kamu sebagai "
                           "kredit toko. Saldo dompet sekarang: %s. Bisa dipakai order lagi: order seperti biasa, lalu pilih 💰 Bayar pakai Saldo di layar bayar. "
                           "Terima kasih sudah sabar menunggu 🙏" % (
                               _hello, rp(amount), rp(bal)))
        else:
            _buyer_text = ("Hai %s, maaf banget ya order kamu sempat tertunda karena stok "
                           "supplier lagi habis. %s sudah masuk ke dompet kamu sebagai "
                           "kredit toko. Saldo dompet sekarang: %s. Bisa dipakai order lagi: order seperti biasa, lalu pilih 💰 Bayar pakai Saldo di layar bayar. "
                           "Terima kasih sudah sabar menunggu 🙏" % (
                               _hello, rp(amount), rp(bal)))
        _via = "bayar QRIS"
    # Tombol Order Lagi (Sendy 4 Des 2026): pembeli yang ordernya gagal
    # bisa langsung order ulang produk + jumlah yang sama, tanpa cari
    # tombol "Bayar pakai Saldo" sendiri.
    send_message(order["buyer_chat_id"], _buyer_text,
                 reply_markup=inline_keyboard(
                     [[("🛒 Order Lagi", "reorder:%s" % order.get("order_id"),
                       "success")]]))
    if ADMIN_CHAT_ID:
        _label = ("@" + _buyer) if _buyer else str(order.get("buyer_chat_id") or "-")
        send_message(ADMIN_CHAT_ID,
                     "↩️ Order %s (%s) gagal total, %s otomatis masuk ke dompet "
                     "pembeli %s sebagai kredit toko (bukan refund ShopeePay)." % (
                         order.get("order_id"), _via, rp(amount), _label))
    # Anomali ke admin (Sendy 5 Des 2026): pembeli yang sama gagal 2x.
    _maybe_alert_repeat_failure(order)
    return True


# Anomali ke admin (Sendy 5 Des 2026): pembeli yang sama gagal 2x
# dalam 24 jam (order berbayar yang berakhir refunded / failed).
# Dipanggil tiap kali order berbayar dikredit ke dompet (gagal
# terminal); throttle 1x per pembeli per hari supaya tidak spam.
_REPEAT_FAIL_ALERT_FILE = os.path.join(BASE_DIR, "repeat_fail_alerts.json")
REPEAT_FAIL_ALERT_COOLDOWN = 86400


def _maybe_alert_repeat_failure(order):
    """Kabari admin kalau pembeli order ini sudah gagal 2x dalam 24 jam.
    Gagal dihitung dari order berbayar berstatus refunded / failed_api /
    failed_stock / failed_balance. Kegagalan di sini tidak boleh
    menggagalkan kredit dompet yang sudah jalan."""
    if not ADMIN_CHAT_ID:
        return
    try:
        buyer = order.get("buyer_chat_id")
        if not buyer:
            return
        now = time.time()
        orders = load_orders()
        fails = [o for o in orders
                 if o.get("buyer_chat_id") == buyer
                 and o.get("status") in ("refunded", "failed_api",
                                         "failed_stock", "failed_balance")
                 and (o.get("created_at") or 0) >= now - 86400]
        if len(fails) < 2:
            return
        seen = _load_json(_REPEAT_FAIL_ALERT_FILE, {})
        if not isinstance(seen, dict):
            seen = {}
        last = seen.get(str(buyer)) or 0
        if now - last < REPEAT_FAIL_ALERT_COOLDOWN:
            return
        seen[str(buyer)] = int(now)
        _save_json(_REPEAT_FAIL_ALERT_FILE, seen)
        _who = ("@" + order.get("buyer_username")) if order.get("buyer_username") else str(buyer)
        send_message(ADMIN_CHAT_ID,
                     "⚠️ Pembeli %s sudah gagal 2x dalam 24 jam "
                     "(terakhir order %s). Cek stok supplier / batas belajar." % (
                         _who, order.get("order_id")))
    except Exception as e:
        log("repeat fail alert gagal: %s" % e)


def _balance_partial_refund(order, mm_data):
    """Hitung akun gagal dari hasil MM dan kredit ke dompet (SEMUA order
    berbayar, saldo maupun QRIS — Sendy 2 Des 2026 23:09). Akun yang
    jadi tetap dikirim seperti biasa. Balik jumlah kredit (0 kalau
    tidak ada akun gagal). Gagal = accounts_failed dari MM kalau ada,
    kalau tidak = jumlah dipesan - akun dibuat (bonus tidak dihitung
    gagal: akun dibuat >= jumlah dipesan = 0)."""
    if not _is_wallet_paid_order(order):
        return 0
    qty = int(order.get("quantity") or 0)
    created = int(mm_data.get("accounts_created")
                  or len(mm_data.get("accounts") or []))
    failed = int(mm_data.get("accounts_failed") or 0)
    if not failed:
        failed = max(0, qty - created)
    if failed <= 0:
        return 0
    sell_each = int(order.get("sell_each") or 0)
    # Audit mendalam kedua 7 Des 2026, S3: refund per akun harus dari
    # yang benar-benar dibayar (manual_total/qty — sudah termasuk
    # topup 7% (hanya order tier lama, dihapus 9 Des 2026) DAN sudah
    # dikurangi diskon poin), bukan
    # sell_each + topup_each yang mengabaikan diskon poin. Selisih
    # pembulatan ke bawah < Rp1/akun, seperti sebelumnya. Fallback
    # sell_each + topup_each hanya untuk order lama tanpa
    # manual_total (order asli selalu punya manual_total).
    _manual = int(order.get("manual_total") or 0)
    if _manual > 0:
        _paid_each = _manual // max(1, int(order.get("quantity") or 0))
    else:
        _paid_each = (int(order.get("sell_each") or 0)
                      + (int(order.get("topup_cost") or 0)
                         // max(1, int(order.get("quantity") or 0))))
    amount = failed * _paid_each
    if amount <= 0:
        return 0
    if not _refund_balance_order(order, amount, "%s akun gagal dibuat" % failed):
        return 0
    # Cerminkan flag refund ke dict order yang dipegang pemanggil
    # (disk sudah ditandai _refund_balance_order; dict ini dipakai
    # pemanggil sesudahnya, jadi harus ikut tahu).
    order["balance_refunded"] = amount
    order["wallet_credited"] = amount
    order["balance_refund_reason"] = "%s akun gagal dibuat" % failed
    bal = get_user_balance(order["buyer_chat_id"])
    if order.get("paid_via_balance"):
        send_message(order["buyer_chat_id"],
                     "⚠️ Order %s: %s akun gagal dibuat supplier, %s sudah kembali "
                     "ke saldo kamu. Saldo sekarang: %s. Akun yang jadi tetap terkirim." % (
                         order.get("order_id"), failed, rp(amount), rp(bal)))
    else:
        send_message(order["buyer_chat_id"],
                     "⚠️ Order %s: %s akun gagal dibuat supplier, %s sudah masuk "
                     "ke dompet kamu sebagai kredit toko. Saldo dompet sekarang: %s. "
                     "Akun yang jadi tetap terkirim." % (
                         order.get("order_id"), failed, rp(amount), rp(bal)))
    if ADMIN_CHAT_ID:
        _buyer = order.get("buyer_username")
        _label = ("@" + _buyer) if _buyer else str(order.get("buyer_chat_id") or "-")
        send_message(ADMIN_CHAT_ID,
                     "↩️ Order %s: %s akun gagal dibuat supplier, "
                     "%s otomatis masuk ke dompet pembeli %s sebagai kredit toko." % (
                         order.get("order_id"), failed, rp(amount), _label))
    log("refund parsial saldo %s order %s (%s akun gagal)"
        % (rp(amount), order.get("order_id"), failed))
    return amount


def _settle_mm_success(order, data):
    """Kirim akun dari hasil MM yang sudah sukses (dipakai sapuan order
    gagal: trx yang tadinya masih processing ternyata jadi). Set field
    order, status done, kredit parsial kalau ada akun gagal, kabari
    admin, kirim akun. Balik True kalau selesai ditangani (termasuk
    delivery_failed — akun sudah ada di supplier, admin kirim manual,
    jangan dikredit)."""
    order["trx_id"] = data.get("trx_id") or order.get("trx_id")
    order["accounts"] = data.get("accounts") or []
    order["accounts_created"] = data.get("accounts_created")
    order["bonus_accounts"] = data.get("bonus_accounts")
    order["password"] = data.get("password")
    order["domain_final"] = data.get("domain")
    order["expires_at"] = data.get("expires_at")
    order["charged"] = data.get("charged")
    order["refunded"] = data.get("refunded")
    _set_order_done(order)
    order["api_error"] = ""
    save_one_order(order)
    # Order berhasil dibuat: katalog terbukti benar, hapus batas
    # stok belajar produk ini (Sendy 4 Des 2026).
    clear_stock_ceiling(order.get("product"), order.get("tipe"))
    _balance_partial_refund(order, data)
    created = order.get("accounts_created") or len(order.get("accounts") or [])
    bonus = order.get("bonus_accounts") or 0
    jumlah = "%s dipesan -> %s akun (bonus %s)" % (order["quantity"], created, bonus) if bonus else "%s akun" % created
    _ok = send_message(ADMIN_CHAT_ID,
                       "✅ PESANAN API BERHASIL\n"
                       "─────────────────\n"
                       "ID Transaksi\n%s\n\nProduk\n%s\n\nJumlah\n%s\n\nAkun dibuat\n%s berhasil\n\nDomain\n%s\n\nPassword\n%s\n\nGaya email\n%s\n─────────────────\nDibayar %s" % (
                           order["trx_id"], order.get("product_name"), jumlah, created,
                           order.get("domain_final") or "-",
                           order.get("password") or "-",
                           "Berurut" if order.get("tipe") == "urut" else "Acak",
                           rp(order.get("charged") or 0)))
    order["success_message_id"] = ((_ok.get("result") or {}).get("message_id")
                                   if _ok.get("ok") else None)
    save_one_order(order)
    if order.get("po_regular"):
        # PO Regular: pesan pembuka "Pre-order kamu sudah jadi!"
        # SEBELUM daftar akun standar.
        _send_po_done_opener(order)
    if not deliver_accounts(order):
        order["status"] = "delivery_failed"
        save_one_order(order)
        log("sapuan %s: akun MM jadi tapi gagal terkirim, delivery_failed" % order["order_id"])
        return True
    fade_order_admin_msgs(order)
    save_one_order(order)
    maybe_notify_loyalty_tier_up(order)
    log("sapuan %s: BERHASIL, %s akun terkirim" % (order["order_id"], created))
    return True


# Klaim atomik resolver order gagal (audit mendalam 15 Des 2026):
# _resolve_preorder_waiting sudah punya klaim sejak 7 Des, tapi
# resolver ini belum — sapuan kredit (loop 60 detik), sapuan restock,
# dan paid_waiting_resume (failed_balance) bisa menyelesaikan order
# yang sama bersamaan: poll dobel, akun terkirim dobel lewat
# _settle_mm_success, adopsi trx yang sama. Klaim di memori (satu
# proses, dijaga single-instance lock) seperti FULFILL_IN_PROGRESS;
# crash melepas klaim dan sapuan berikut melanjutkan dari status
# persisten + ledger kredit.
_FAILED_RESOLVING = set()
_FAILED_RESOLVING_LOCK = threading.Lock()


def _resolve_failed_paid_order(order):
    """Klaim atomik + selesaikan order gagal (lihat
    _resolve_failed_paid_order_inner). Balik False kalau resolver
    lain sedang memproses order ini."""
    _oid = order.get("order_id") if isinstance(order, dict) else None
    if not _oid:
        return False
    with _FAILED_RESOLVING_LOCK:
        if _oid in _FAILED_RESOLVING:
            log("sapuan %s dilewati: resolver lain sedang memproses" % _oid)
            return False
        _FAILED_RESOLVING.add(_oid)
    try:
        return _resolve_failed_paid_order_inner(order)
    finally:
        with _FAILED_RESOLVING_LOCK:
            _FAILED_RESOLVING.discard(_oid)


def _resolve_failed_paid_order_inner(order):
    """Selesaikan order berbayar yang gagal TANPA membuat order MM baru
    (Sendy 2 Des 2026 23:09: tidak ada retry lagi — kalau order gagal,
    uangnya langsung masuk dompet pembeli). Balik True kalau order
    ditutup (dikredit ke dompet, atau akun MM-nya ternyata jadi dan
    terkirim), False kalau status belum jelas dan harus ditunggu
    sapuan berikut (trx masih processing / tidak bisa dibaca).
    - Ada trx_id: poll sampai terminal. Sukses -> kirim akun.
      Gagal -> kredit dompet + tutup. Masih processing -> False.
    - Tidak ada trx: cari order MM yang belum diklaim (kasus 502 di
      create); kalau ada, adopsi lalu poll seperti di atas; kalau
      tidak ada, order MM memang tidak pernah terbuat -> kredit
      dompet langsung + tutup.
    - Kredit tepat sekali (flag balance_refunded / wallet_credited)."""
    if not order or not _is_wallet_paid_order(order):
        return False
    fresh = find_order(load_orders(), order.get("order_id"))
    if not fresh:
        return False
    if fresh.get("status") not in ("failed_api", "failed_stock", "failed_balance"):
        return False
    if fresh.get("balance_refunded") or fresh.get("wallet_credited"):
        # Audit mendalam 15 Des 2026: flag saja tidak membuktikan
        # kredit masuk (crash lama: flag tersimpan, kredit belum).
        # Ledger balances.json yang jadi bukti; tanpa entri ledger,
        # kredit sekarang lewat jalur terminal.
        if (_credit_ledger_entry("refund:%s" % fresh.get("order_id"))
                or not fresh.get("balance_refund_at")):
            if fresh.get("status") != "refunded":
                fresh["status"] = "refunded"
                save_one_order(fresh)
            return True
        return bool(_refund_balance_order_terminal(
            fresh, fresh.get("balance_refund_reason")
            or fresh.get("api_error") or "gagal supplier"))
    trx = fresh.get("trx_id")
    if not trx:
        try:
            existing = _find_unclaimed_mm_order(fresh, load_orders())
        except Exception as e:
            log("sapuan %s: cari order MM gagal (%s), tunggu berikut" % (fresh["order_id"], e))
            return False
        if existing:
            trx = existing.get("trx_id")
            if not _adopt_mm_trx(fresh, trx):
                return False
            log("sapuan %s: adopsi order MM %s" % (fresh["order_id"], trx))
    if trx:
        # Audit mendalam kedua 7 Des 2026, S-E: deadline keras per
        # item sapuan (±60 detik) — dulu loop 15x20 detik tanpa
        # deadline, satu order yang trx-nya lama memblokir antrean
        # sapuan kredit untuk order lain. Lewat deadline -> False,
        # sapuan berikut yang melanjutkan (trx tetap tersimpan).
        _deadline = time.time() + 60
        for _ in range(15):
            if time.time() > _deadline:
                log("sapuan %s: batas 60 detik poll tercapai, tunggu berikut"
                    % fresh["order_id"])
                return False
            st, d = _poll_mm_order_once(trx)
            if st == "done":
                return _settle_mm_success(fresh, d)
            if st == "failed":
                if (d.get("accounts") or []):
                    return _settle_mm_success(fresh, d)
                # Pengaman Maintenance (Sendy, 6 Des 2026 01:57 WIB):
                # order berbayar Regular yang trx-nya gagal karena
                # stok — otomatis jadi Pre-Order, bukan dikredit.
                _derr = d.get("error") or {}
                if (not fresh.get("po_regular")
                        and fresh.get("product") in PO_REGULAR_PRODUCTS
                        and _is_mm_out_of_stock(_derr.get("code"),
                                                _derr.get("message"))):
                    return bool(_convert_paid_to_po(fresh))
                if fresh.get("po_regular") and _is_temporary_failure(
                        {"api_error": "%s %s" % (_derr.get("code") or "",
                                                 _derr.get("message") or "")}):
                    # PO gagal sementara (provision_incomplete dsb):
                    # kembali antre, bukan dikredit terminal
                    # (perawatan 15 Des 2026).
                    fresh["trx_id"] = None
                    if _mm_terminal_failure_safe_to_retry(d):
                        _rotate_mm_idempotency_key(
                            fresh, _derr.get("code") or "gagal terminal")
                    save_one_order(fresh)
                    _po_back_to_waiting(fresh, "%s %s" % (
                        _derr.get("code") or "", _derr.get("message") or ""))
                    return True
                return bool(_refund_balance_order_terminal(
                    fresh, fresh.get("api_error") or "gagal supplier"))
            time.sleep(20)
        log("sapuan %s: MM %s masih processing, tunggu berikut" % (fresh["order_id"], trx))
        return False
    # Pengaman Maintenance (Sendy, 6 Des 2026 01:57 WIB): order
    # berbayar Regular yang gagal karena stok (tidak pernah ada trx
    # MM) — otomatis jadi Pre-Order, bukan dikredit.
    if (not fresh.get("po_regular")
            and fresh.get("product") in PO_REGULAR_PRODUCTS
            and _is_mm_out_of_stock("", fresh.get("api_error") or "")):
        return bool(_convert_paid_to_po(fresh))
    if fresh.get("po_regular") and _is_temporary_failure(fresh):
        # PO gagal sementara tanpa trx: kembali antre, bukan dikredit
        # terminal (perawatan 15 Des 2026). provision_incomplete adalah
        # penolakan terminal yang jelas, jadi kunci berikutnya dirotasi;
        # timeout/5xx tidak dirotasi karena order supplier bisa saja
        # sebenarnya terbuat.
        if "provision_incomplete" in str(fresh.get("api_error") or ""):
            _rotate_mm_idempotency_key(fresh, "provision_incomplete")
            save_one_order(fresh)
        _po_back_to_waiting(fresh, fresh.get("api_error") or "")
        return True
    if _refund_balance_order_terminal(
            fresh, fresh.get("api_error") or "gagal supplier"):
        return True
    log("sapuan %s: kredit dompet gagal (nominal tidak ketemu), cek manual" % fresh["order_id"])
    if ADMIN_CHAT_ID:
        send_message(ADMIN_CHAT_ID,
                     "⚠️ Order %s gagal tapi tidak bisa dikredit ke dompet pembeli "
                     "(nominal tidak ketemu). Cek manual." % fresh["order_id"])
    return False


# Ketukan ganda tombol "Bayar pakai Saldo": satu order hanya boleh
# diproses sekali (pola yang sama dengan _PAY_AUTO_IN_PROGRESS).
_PAY_BALANCE_IN_PROGRESS = set()
_PAY_BALANCE_LOCK = threading.Lock()


def pay_with_balance(chat_id, order_id):
    """Bayar order pakai saldo pembeli. Urutan: cek order masih di
    pilihan bayar -> POTONG SALDO DULU (atomik, idempoten per order)
    -> tandai order sudah dibayar pakai saldo (awaiting_admin +
    auto_paid, seperti QRIS yang sudah masuk) -> antre ke fulfill
    worker (mesin fulfill yang sama: klaim atomik, cek saldo/stok,
    idempotency; kalau gagal, uang dikredit ke dompet, tanpa retry). Kalau saldo kurang: tawarkan top up atau
    QRIS. Alur QRIS per order tidak berubah. Balik True kalau saldo
    terpotong dan order diantrekan."""
    with _PAY_BALANCE_LOCK:
        if order_id in _PAY_BALANCE_IN_PROGRESS:
            return False
        _PAY_BALANCE_IN_PROGRESS.add(order_id)
    try:
        orders = load_orders()
        order = find_order(orders, order_id)
        if not order or order.get("buyer_chat_id") != chat_id:
            return False
        if order.get("status") != "awaiting_payment_choice":
            send_message(chat_id, "Pesanan ini sudah tidak bisa dipilih cara bayarnya.")
            return False
        # Gerbang stok + saldo reseller SEBELUM potong saldo pembeli
        # (Sendy 4 Des 2026 01:32 WIB + review 4 Des 2026: bot harus
        # lancar dan full otomatis). Jalur QRIS sudah punya gerbang
        # per tipe di show_dynamic_qris, tapi bayar-saldo dulu memotong
        # dulu, baru fulfill yang cek stok/modal — order 005 damsmarlong
        # membuktikan pembeli sempat kehilangan uang lalu dikredit balik.
        # Sekarang: stok tidak cukup = tidak bisa bayar sama sekali,
        # saldo tidak terpotong, order dibatalkan. Modal tidak cukup /
        # tidak bisa dicek = jangan potong juga, order tetap di pilihan
        # bayar supaya pembeli bisa coba lagi nanti atau pakai QRIS.
        _products = get_products(force=True)
        _product = find_product(_products, order.get("product")) if _products else None
        _qty = int(order.get("quantity") or 0)
        if _product is None:
            send_message(chat_id, "Katalog sedang tidak bisa dimuat. Coba lagi sebentar lagi.")
            return False
        # Gerbang stok SEBELUM potong saldo pembeli (Sendy 4 Des 2026
        # 01:32 WIB + review 4 Des 2026). Pesan HABIS panjang DIHAPUS
        # 6 Des 2026 (Tipe Otomatis + PO Regular). Pengaman
        # Maintenance (Sendy, 6 Des 2026 01:57 WIB):
        # - Pre-Order (is_po): gerbang stok dilewati.
        # - Satu tipe habis: pindah otomatis ke satunya + SATU baris
        #   pendek (sekali per order), lanjut bayar.
        # - Kedua tipe / produk habis (Regular): popup alert ala MM
        #   + order dibatalkan + layar order tampil ulang (Habis +
        #   tombol Pre-Order). Saldo TIDAK terpotong. Hotmail (tanpa
        #   PO): pesan pendek, order dibatalkan.
        _is_po_pay = bool(order.get("is_po"))
        if not _is_po_pay and not _product.get("available"):
            send_message(chat_id, "⚠️ %s sedang maintenance, tidak bisa dibeli." % (
                _product.get("name") or order.get("product_name")))
            order["status"] = "cancelled"
            save_one_order(order)
            if order.get("product") in PO_REGULAR_PRODUCTS:
                _show_order_screen_for_order(chat_id, order)
            return False
        # Audit mendalam kedua 7 Des 2026, #8: baca saldo live SEKALI
        # di sini dan teruskan ke _resolve_tipe — dulu balance=None
        # (fail-open: saldo tidak membatasi tipe sama sekali). Saldo
        # bebas yang sama dipakai lagi di gerbang modal di bawah,
        # tanpa panggil MM dua kali. Gagal baca -> None: _resolve_tipe
        # tetap fail-open seperti dulu, gerbang modal di bawah yang
        # fail-closed ("tidak bisa dicek").
        _mm_free = None
        if not _is_po_pay:
            _acc0 = mm_get_account()
            if _acc0.get("ok"):
                _mm_free = max(0, int(((_acc0.get("json") or {}).get("data") or {}).get("balance") or 0)
                               - po_committed_modal(
                                   exclude_order_id=order_id,
                                   before_created_at=order.get("created_at")))
        if not _is_po_pay and not _product.get("pre_order"):
            _resolved, _switched = _resolve_tipe(
                _product, _qty, order.get("tipe") or "urut", _mm_free,
                strict=True)
            if _resolved is None and _mm_free is not None:
                # Audit mendalam kedua 7 Des 2026, #8: bedakan stok
                # habis vs saldo kurang — kalau tanpa batas saldo
                # tipenya cukup, yang kurang hanya MODAL: JANGAN
                # batalkan order (gerbang modal di bawah menolak
                # dengan pesan + order tetap di pilihan bayar supaya
                # pembeli bisa coba lagi / pakai QRIS).
                _resolved, _switched = _resolve_tipe(
                    _product, _qty, order.get("tipe") or "urut", None,
                    strict=True)
                _balance_short = _resolved is not None
            else:
                _balance_short = False
            # 7 Des 2026: domain yang dikunci pembeli sudah terbukti
            # kering untuk jumlah ini -> jalankan jalur maintenance
            # yang sama (popup + layar order Habis + Pre-Order).
            if _resolved is not None and _domain_cap_blocks(
                    order.get("product"), order.get("domain"),
                    _qty):
                if _domain_auto_available(_product, order.get("domain"),
                                          _qty, _mm_free):
                    order["status"] = "awaiting_payment_choice"
                    save_one_order(order)
                    _send_domain_auto_direction(
                        chat_id, order_id, order.get("domain"), _qty)
                    return False
                _resolved = None
                _balance_short = False
            if _resolved is not None:
                if _switched:
                    order["tipe"] = _resolved
                    save_one_order(order)
                    _send_tipe_switch_line(chat_id, order, _switched)
            elif _balance_short:
                # Modal kurang: lanjut ke gerbang modal di bawah
                # (menolak + order tetap, tidak dibatalkan).
                pass
            elif order.get("product") in PO_REGULAR_PRODUCTS:
                _answer_maintenance_popup(
                    _product.get("name") or order.get("product_name"))
                order["status"] = "cancelled"
                save_one_order(order)
                _show_order_screen_for_order(chat_id, order)
                return False
            else:
                send_message(chat_id, "⚠️ %s sedang HABIS. Coba lagi nanti." % (
                    _product.get("name") or order.get("product_name")))
                order["status"] = "cancelled"
                save_one_order(order)
                return False
        _modal = (_product.get("price_per_account") or 0) * _qty
        # Gerbang saldo reseller: PO dilewati (bayar dulu, dipenuhi
        # belakangan saat saldo cukup); order biasa pakai saldo bebas
        # = saldo live - cadangan modal PO yang dibayar lebih dulu
        # dari order ini (supaya PO tidak kehabisan modal).
        if _is_po_pay:
            pass  # PO: lanjut tanpa cek saldo reseller
        elif _mm_free is not None:
            if _mm_free < _modal:
                send_message(chat_id, "kamu melebihi batas pembelian, tolong kurangi jumlah orderan, ya")
                return False
        else:
            _acc = mm_get_account()
            if not _acc.get("ok"):
                send_message(chat_id, "Saldo supplier sedang tidak bisa dicek. Coba lagi sebentar lagi, jangan transfer dulu.")
                return False
            _mm_bal = (((_acc.get("json") or {}).get("data") or {}).get("balance") or 0)
            if _mm_bal - po_committed_modal(before_created_at=order.get("created_at")) < _modal:
                send_message(chat_id, "kamu melebihi batas pembelian, tolong kurangi jumlah orderan, ya")
                return False
        # Audit mendalam 7 Des 2026, S10: gerbang lolos — jawab
        # callback polos SEKARANG (sebelum potong saldo + antre
        # fulfill yang lambat). Popup maintenance di atas tetap bisa
        # menang kalau gerbang gagal. No-op kalau bukan dari callback.
        _answer_callback_plain_once()
        # Balance charge = the net target (new-tier sell price without
        # fee / old-tier + 7% modal, promo already inside manual_total).
        # Same as pay_total when Karuhun is used (no gross-up fee);
        # balance is never charged any gateway fee.
        charge = int(order.get("manual_total") or order.get("pay_total") or 0)
        if charge <= 0:
            send_message(chat_id, "Total pesanan ini tidak bisa dihitung. Coba lagi atau pakai QRIS.")
            return False
        if not _debit_balance_for_order(chat_id, order_id, charge):
            bal = get_user_balance(chat_id)
            send_message(chat_id,
                         "Saldo kamu tidak cukup (saldo %s, butuh %s). Top up dulu, "
                         "atau bayar pakai QRIS seperti biasa." % (rp(bal), rp(charge)),
                         reply_markup=inline_keyboard([
                             [("💰 Top Up Saldo", "saldo", "success")],
                             [("✦ Bayar pakai QRIS 2", "pay:auto:%s" % order_id, "primary")],
                             [("❌ Batalkan", "batalkan", "danger")],
                         ]))
            return False
        fresh = find_order(load_orders(), order_id)
        if not fresh or fresh.get("status") != "awaiting_payment_choice":
            # Order berubah di antara potong dan tandai (jarang sekali):
            # saldo sudah terpotong tapi order tidak jadi bayar-saldo.
            # Kembalikan potongan supaya pembeli tidak kehilangan uang
            # (jejak debit tetap tercatat, jadi pemotongan ulang aman).
            _reverse_debit_for_order(order_id, chat_id, charge,
                                     "batal bayar-saldo %s" % order_id)
            send_message(chat_id, "Pesanan ini sudah tidak bisa dibayar pakai saldo. Saldo sudah dikembalikan.")
            return False
        fresh["paid_via_balance"] = True
        fresh["payment_method"] = "balance"
        fresh["balance_paid"] = charge
        fresh["status"] = "awaiting_admin"
        fresh["auto_paid"] = True
        fresh["paid_source"] = "balance"
        save_one_order(fresh)
        # Pre-Order Regular (Sendy, 6 Des 2026): bayar pakai saldo
        # untuk PO langsung masuk antrean (pesan antrean PO), BUKAN
        # pesan "Saldo terpotong..." + fulfill biasa — stoknya belum
        # ada, sapuan PO yang penuhi begitu stok kembali.
        if fresh.get("is_po") and fresh.get("product") in PO_REGULAR_PRODUCTS:
            _set_po_regular_waiting(fresh)
            return True
        send_message(chat_id,
                     "Saldo %s terpotong untuk pesanan %s. Bot sedang buatkan akun "
                     "ke supplier, tunggu 1-4 menit, jangan buat pesanan baru." % (
                         rp(charge), order_id))
        _queue_fulfill(order_id, "balance")
        return True
    finally:
        with _PAY_BALANCE_LOCK:
            _PAY_BALANCE_IN_PROGRESS.discard(order_id)


def _reconcile_wallet_credits_once():
    """Selesaikan intent kredit dompet yang menggantung karena crash
    (audit mendalam 15 Des 2026). Memindai SEMUA status order, bukan
    hanya failed_*: refund parsial order done dan batal Pre-Order
    tidak punya sapuan status sendiri. Intent tanpa entri ledger =
    kredit sekarang; intent/flag baru dengan entri ledger = finalisasi
    flag. Flag lama tanpa intent/timestamp tidak disentuh (kredit
    historis, lihat seed di _refund_balance_order_inner).
    Balik jumlah intent yang diselesaikan."""
    fixed = 0
    try:
        orders = load_orders()
    except Exception:
        return 0
    for order in list(orders):
        intent = order.get("wallet_credit_intent")
        if not isinstance(intent, dict):
            continue
        _oid = order.get("order_id")
        try:
            amount = int(intent.get("amount") or 0)
            reason = intent.get("reason") or "kredit dompet"
            if amount <= 0 or not _oid:
                continue
            if _refund_balance_order(order, amount, reason):
                fixed += 1
                log("rekonsiliasi ledger: intent kredit %s %s selesai"
                    % (_oid, rp(amount)))
                fresh = find_order(load_orders(), _oid)
                if (fresh and fresh.get("status") == "preorder_waiting"
                        and "dibatalkan pembeli" in str(reason)):
                    fresh["status"] = "refunded"
                    save_one_order(fresh)
                send_message(order["buyer_chat_id"],
                             "%s sudah masuk ke dompet kamu untuk "
                             "pesanan %s. Saldo dompet sekarang: %s."
                             % (rp(amount), _oid,
                                rp(get_user_balance(
                                    order["buyer_chat_id"]))))
                if ADMIN_CHAT_ID:
                    send_message(ADMIN_CHAT_ID,
                                 "♻️ Kredit dompet order %s (%s) yang "
                                 "menggantung sudah diselesaikan."
                                 % (_oid, rp(amount)))
        except Exception as e:
            log("rekonsiliasi ledger %s error %s" % (_oid, e))
    return fixed


def _reconcile_balance_debits_once(now=None):
    """Pulihkan debit saldo yang menggantung karena crash (audit
    mendalam 15 Des 2026, debit tahan crash). _debit_balance_for_order
    mencatat debit + memotong saldo atomik di balances.json, tapi
    penandaan order berbayar adalah penyimpanan terpisah sesudahnya:
    crash di antaranya meninggalkan pembeli terpotong saldo dengan
    order masih awaiting_payment_choice, lalu sapuan order basi
    membatalkannya dan uang hilang. Sapuan ini (loop kredit tiap
    60 detik) memeriksa jejak debit:
    - order masih awaiting_payment_choice dan belum ditandai bayar:
      tandai bayar-saldo + antre fulfill (rute PO anti-nyalip di
      _queue_fulfill tetap berlaku).
    - order cancelled/expired: kembalikan potongan tepat sekali
      (ledger debit_refund:<order_id>) dan hapus jejak debit.
    - order hilang dari data: kembalikan ke pembeli di jejak debit.
    Debit yang baru (<2 menit) atau sedang diproses pay_with_balance
    dilewati supaya tidak balapan dengan jalur normal.
    Balik jumlah debit yang dipulihkan/dikembalikan."""
    now = int(time.time()) if now is None else int(now)
    try:
        bals = _load_balances()
    except Exception:
        return 0
    debits = bals.get("debits") or {}
    if not debits:
        return 0
    orders = load_orders()
    fixed = 0
    for order_id, debit in list(debits.items()):
        try:
            if not isinstance(debit, dict):
                continue
            if now - int(debit.get("at") or 0) < 120:
                continue
            with _PAY_BALANCE_LOCK:
                if order_id in _PAY_BALANCE_IN_PROGRESS:
                    continue
            order = find_order(orders, order_id)
            amount = int(debit.get("amount") or 0)
            chat_id = debit.get("chat_id")
            if amount <= 0 or not chat_id:
                continue
            if order is None or order.get("status") in (
                    "cancelled", "expired_karuhun"):
                if order is not None and (
                        order.get("balance_refunded")
                        or order.get("wallet_credited")):
                    continue
                _credited, _bal = _reverse_debit_for_order(
                    order_id, chat_id, amount,
                    "debit menggantung %s" % order_id)
                if _credited:
                    fixed += 1
                    log("debit menggantung %s dikembalikan %s ke %s"
                        % (order_id, rp(amount), chat_id))
                    send_message(chat_id,
                                 "Saldo %s yang sempat terpotong untuk "
                                 "pesanan %s sudah dikembalikan. Saldo "
                                 "sekarang: %s."
                                 % (rp(amount), order_id, rp(_bal)))
                    if ADMIN_CHAT_ID:
                        send_message(ADMIN_CHAT_ID,
                                     "♻️ Debit saldo menggantung order %s "
                                     "(%s) dikembalikan ke pembeli %s."
                                     % (order_id, rp(amount), chat_id))
                continue
            if (order.get("status") == "awaiting_payment_choice"
                    and not order.get("paid_via_balance")):
                fresh = find_order(load_orders(), order_id)
                if not fresh or fresh.get("status") != "awaiting_payment_choice":
                    continue
                fresh["paid_via_balance"] = True
                fresh["payment_method"] = "balance"
                fresh["balance_paid"] = amount
                fresh["status"] = "awaiting_admin"
                fresh["auto_paid"] = True
                fresh["paid_source"] = "balance"
                save_one_order(fresh)
                fixed += 1
                log("debit menggantung %s: order ditandai bayar-saldo, "
                    "antre fulfill" % order_id)
                if fresh.get("is_po") and fresh.get("product") in PO_REGULAR_PRODUCTS:
                    _set_po_regular_waiting(fresh)
                else:
                    send_message(chat_id,
                                 "Saldo %s terpotong untuk pesanan %s. "
                                 "Bot sedang buatkan akun ke supplier, "
                                 "tunggu 1-4 menit, jangan buat pesanan "
                                 "baru." % (rp(amount), order_id))
                    _queue_fulfill(order_id, "balance")
                if ADMIN_CHAT_ID:
                    send_message(ADMIN_CHAT_ID,
                                 "♻️ Debit saldo order %s (%s) ditemukan "
                                 "menggantung, order dipulihkan dan "
                                 "diproses otomatis."
                                 % (order_id, rp(amount)))
        except Exception as e:
            log("rekonsiliasi debit %s error %s" % (order_id, e))
    return fixed


def create_topup(chat_id, username, amount):
    """Buat top up saldo: satu top up menunggu bayar per pembeli.
    Nominal harus salah satu TOPUP_AMOUNTS (v1, tanpa custom). QRIS
    dibuat lewat mesin Karuhun yang sama dengan order (kode unik, TTL
    15 menit); saldo yang dikredit nanti = nominal ini, BUKAN total
    bayar. Balik True kalau QRIS terkirim."""
    try:
        amount = int(amount)
    except Exception:
        return False
    if amount not in TOPUP_AMOUNTS:
        send_message(chat_id, "Nominal top up yang tersedia: %s." % (
            ", ".join(rp(a) for a in TOPUP_AMOUNTS)))
        return False
    # Kunci cadangan dompet sementara (Sendy, 18 Des 2026 06:27 WIB):
    # top-up dompet baru juga distop selama kunci aktif, karena top-up
    # baru menambah kewajiban dompet yang modal suppliernya tidak bisa
    # diisi ulang selama top-up supplier ditutup. Top-up yang sudah
    # awaiting_karuhun sebelum kunci aktif tetap boleh dibayar dan
    # dikredit seperti biasa (poll/credit tidak diblokir di sini).
    if _wallet_reserve_lock_modal() > 0:
        send_message(chat_id, "Top up sedang tidak bisa dipakai. Coba lagi nanti.")
        return False
    if not KARUHUN_ENABLED:
        send_message(chat_id, "Top up sedang tidak bisa dipakai. Coba lagi nanti.")
        return False
    topups = load_topups()
    if find_pending_topup(topups, chat_id):
        send_message(chat_id,
                     "Kamu masih punya top up yang belum dibayar. Bayar dulu QRIS-nya, "
                     "atau tunggu kedaluwarsa (15 menit).")
        return False
    topup = {"topup_id": new_topup_id(), "buyer_chat_id": chat_id,
             "buyer_username": username, "amount": amount,
             "status": "awaiting_payment_choice",
             "created_at": int(time.time())}
    topups.append(topup)
    save_topups(topups)
    return show_topup_qris(chat_id, topup)


def show_topup_qris(chat_id, topup):
    """QRIS top up via Karuhun (mesin yang sama dengan order: transaksi
    Karuhun + gambar QR lokal + nominal Total Bayar + tombol salin +
    TTL 15 menit). Saldo yang dikredit nanti = topup['amount']
    (nominal), bukan karuhun_amount (nominal + kode unik). Balik True
    kalau QR terkirim (status jadi awaiting_karuhun), False kalau gagal.
    Reuse transaksi live yang sudah dibuat tapi QR-nya gagal terkirim
    (pola T11 seperti show_karuhun_qris): jangan buat transaksi kedua
    untuk top up yang sama."""
    topup_id = topup["topup_id"]
    amount = int(topup.get("amount") or 0)
    now = int(time.time())
    token = qr_str = qr_url = pay_url = pay_amount = None
    server_exp = None
    _tok = topup.get("karuhun_token")
    _created_at = int(topup.get("karuhun_created_at") or 0)
    if _tok and topup.get("karuhun_qris_string") and _created_at \
            and now - _created_at < KARUHUN_QRIS_TTL:
        token = _tok
        qr_str = topup.get("karuhun_qris_string")
        qr_url = topup.get("karuhun_qris_url")
        pay_url = topup.get("karuhun_payment_link")
        pay_amount = topup.get("karuhun_amount")
        server_exp = topup.get("karuhun_expires_at_server")
        log("topup %s: pakai ulang transaksi live %s (QR gagal terkirim sebelumnya)"
            % (topup_id, token))
    else:
        _topup_provider = topup.get("karuhun_provider")
        if _topup_provider not in KARUHUN_PROVIDER_CHOICES:
            _topup_provider = get_karuhun_provider()
        created = karuhun_create_transaction(
            {"manual_total": amount, "order_id": topup_id,
             "karuhun_provider": _topup_provider})
        if not created.get("ok"):
            log("topup %s: karuhun create gagal: %s" % (topup_id, created.get("error")))
            topup["status"] = "awaiting_payment_choice"
            topup["karuhun_token"] = None
            save_one_topup(topup)
            send_message(chat_id, "⚠️ QRIS top up sedang tidak bisa dibuat. Coba lagi sebentar lagi.")
            return False
        data = (created.get("json") or {}).get("data") or {}
        token = data.get("token") or data.get("id")
        qr_str = data.get("qris_string")
        qr_url = data.get("qris_url")
        pay_url = data.get("payment_link")
        _amt = data.get("amount")
        if not isinstance(_amt, (int, float)) or int(_amt) <= 0:
            log("topup %s: respons Karuhun tidak membawa amount valid (%r)" % (topup_id, _amt))
            topup["status"] = "awaiting_payment_choice"
            topup["karuhun_token"] = None
            save_one_topup(topup)
            send_message(chat_id, "⚠️ QRIS top up sedang tidak bisa dibuat. Coba lagi sebentar lagi.")
            return False
        pay_amount = int(_amt)
        server_exp = _server_expiry_epoch(data)
        if not token or not (qr_str or qr_url or pay_url):
            log("topup %s: respons Karuhun tidak lengkap (token=%s, qr=%s, url=%s, link=%s)"
                % (topup_id, bool(token), bool(qr_str), bool(qr_url), bool(pay_url)))
            topup["status"] = "awaiting_payment_choice"
            topup["karuhun_token"] = None
            save_one_topup(topup)
            send_message(chat_id, "⚠️ QRIS top up sedang tidak bisa dibuat. Coba lagi sebentar lagi.")
            return False
        topup["karuhun_provider"] = _topup_provider
        topup["karuhun_token"] = token
        topup["karuhun_amount"] = int(pay_amount)
        topup["karuhun_qris_string"] = qr_str
        topup["karuhun_qris_url"] = qr_url
        topup["karuhun_payment_link"] = pay_url
        topup["karuhun_created_at"] = now
        if server_exp:
            topup["karuhun_expires_at_server"] = server_exp
        save_one_topup(topup)
    exp = server_exp or (now + KARUHUN_QRIS_TTL)
    caption = ("💳 Top Up Saldo\n"
               "\n"
               "Top up: %s\n"
               "Saldo yang masuk: %s\n"
               "\n"
               "Scan kode QRIS di bawah ini. QRIS berlaku 15 menit.\n"
               "Saldo masuk otomatis begitu bayar, tanpa kirim bukti.\n"
               "Bayar dengan nominal yang TEPAT seperti di bawah (termasuk kode uniknya).\n"
               "\n"
               "Ketik /batal untuk membatalkan top up ini." % (
                   topup_id, rp(amount)))
    topup["karuhun_caption_base"] = caption
    topup["karuhun_countdown_min"] = 15
    caption = caption + "\n\n⏳ Sisa waktu: 15 menit"
    amount_text = ("💰 Total Bayar (Rp):\n"
                   "<pre>%s</pre>" % pay_amount)
    text = caption + "\n\n" + amount_text
    kb = inline_keyboard([
        [("❌ Batalkan", "batalkan", "danger")],
    ])
    amt_kb = inline_keyboard([
        [("📋 Salin Nominal", str(pay_amount), "copy")],
    ])
    qr_path = karuhun_qr_image_local(qr_str, topup_id)
    if not qr_path and qr_url:
        qr_path = ipaymu_download_qr(qr_url, topup_id)
    sent_qr = False
    via_photo = False
    if qr_path:
        qris_res = send_photo(chat_id, qr_path, caption=caption, parse_mode="HTML")
        try:
            os.remove(qr_path)
        except OSError:
            pass
        if qris_res.get("ok"):
            sent_qr = True
            via_photo = True
            amt_res = send_message(chat_id, amount_text, reply_markup=amt_kb,
                                   parse_mode="HTML")
            topup["total_message_id"] = ((amt_res.get("result") or {}).get("message_id")
                                         if amt_res.get("ok") else None)
    if not sent_qr and pay_url:
        qris_res = send_message(
            chat_id, text + "\n\nBuka link bayar: %s" % pay_url,
            reply_markup=kb, parse_mode="HTML")
        if qris_res.get("ok"):
            sent_qr = True
    if sent_qr:
        topup["status"] = "awaiting_karuhun"
        topup["karuhun_token"] = token
        topup["karuhun_amount"] = int(pay_amount)
        topup["karuhun_expired_at"] = int(exp)
        topup["qris_message_id"] = (qris_res.get("result") or {}).get("message_id")
        if via_photo:
            btn_res = send_message(chat_id, "Tekan Batalkan kalau tidak jadi top up.",
                                   reply_markup=kb)
            topup["qris_buttons_message_id"] = (btn_res.get("result") or {}).get("message_id")
        else:
            topup["qris_buttons_message_id"] = topup["qris_message_id"]
        save_one_topup(topup)
        return True
    topup["status"] = "awaiting_payment_choice"
    save_one_topup(topup)
    log("topup %s: QR tidak bisa dikirim (token %s dipertahankan untuk retry)"
        % (topup_id, token))
    send_message(chat_id, "⚠️ QRIS top up dibuat tapi gambarnya tidak bisa dikirim. Coba lagi.")
    return False


def fade_topup_qris(topup):
    """Pudarkan QRIS top up (kedaluwarsa/dibatalkan): hapus foto QRIS
    dan pesan nominalnya, supaya tidak bisa di-scan lagi."""
    if not topup:
        return
    topup["qris_faded"] = True
    try:
        save_one_topup(topup)
    except Exception:
        pass
    chat_id = topup.get("buyer_chat_id")
    qris_id = topup.get("qris_message_id")
    if qris_id:
        res = delete_message(chat_id, qris_id)
        if not res.get("ok"):
            edit_message_caption(
                chat_id, qris_id,
                "❌ Top up %s kedaluwarsa.\nQRIS di atas sudah TIDAK BERLAKU, jangan transfer."
                % topup.get("topup_id"),
                reply_markup={"inline_keyboard": []})
    total_id = topup.get("total_message_id")
    if total_id and total_id != qris_id:
        delete_message(chat_id, total_id)


def _credit_topup(topup, txid):
    """Kredit saldo dari top up yang terbayar. CUMA SEKALI per topup
    DAN per transactionId Karuhun: marker ledger topup:<topup_id> +
    topup_tx:<txid> + credited_txids ditulis dalam save balances.json
    yang sama dengan kenaikan saldo (audit mendalam 15 Des 2026;
    marker topup_id menutup kredit dobel saat txid kosong dan crash
    di antara save saldo dan save status topup). Status expired/
    cancelled yang terbayar terlambat tetap dikredit di sini.
    Saldo yang dikredit = nominal top up (BUKAN total bayar).
    Balik True kalau dikredit sekarang."""
    _amount = 0
    _credited = False
    _late = False
    with DATA_LOCK:
        topups = load_topups()
        fresh = find_topup(topups, topup.get("topup_id"))
        if not fresh or fresh.get("status") == "done":
            return False
        bals = _load_balances()
        credited = set(bals.get("credited_txids") or [])
        credits = bals.setdefault("credits", {})
        _topup_key = "topup:%s" % fresh.get("topup_id")
        if _topup_key in credits or (txid and txid in credited):
            # Sudah dikredit sebelumnya (misal reconcile duluan, atau
            # crash sesudah save saldo): tandai done saja.
            fresh["status"] = "done"
            if txid:
                fresh["karuhun_transaction_id"] = txid
            save_one_topup(fresh)
            return False
        _amount = int(fresh.get("amount") or 0)
        if _amount <= 0:
            return False
        _late = fresh.get("status") in ("expired_karuhun", "cancelled")
        users = bals.setdefault("users", {})
        rec = users.get(str(fresh["buyer_chat_id"])) or {"balance": 0}
        rec["balance"] = int(rec.get("balance") or 0) + _amount
        rec["updated_at"] = int(time.time())
        users[str(fresh["buyer_chat_id"])] = rec
        if txid:
            credited.add(txid)
            bals["credited_txids"] = sorted(credited)
            credits["topup_tx:%s" % txid] = {
                "chat_id": int(fresh["buyer_chat_id"]),
                "amount": _amount, "at": int(time.time()),
                "reason": "topup %s" % fresh.get("topup_id")}
        credits[_topup_key] = {
            "chat_id": int(fresh["buyer_chat_id"]), "amount": _amount,
            "at": int(time.time()),
            "reason": "topup %s" % fresh.get("topup_id")}
        if not _save_balances(bals):
            # Audit mendalam 7 Des 2026, K2: penyimpanan ditolak =
            # kredit TIDAK terjadi. Jangan tandai topup done supaya
            # poll/reconcile bisa mencoba lagi nanti.
            return False
        fresh["status"] = "done"
        fresh["karuhun_transaction_id"] = txid
        if _late:
            fresh["credited_late"] = True
        save_one_topup(fresh)
        _credited = True
    if not _credited:
        return False
    bal = get_user_balance(fresh["buyer_chat_id"])
    send_message(fresh["buyer_chat_id"],
                 "✅ Top up berhasil! Saldo bertambah %s. Saldo kamu sekarang: %s." % (
                     rp(_amount), rp(bal)))
    if ADMIN_CHAT_ID:
        _label = ("@" + fresh.get("buyer_username")) if fresh.get("buyer_username") \
            else str(fresh.get("buyer_chat_id") or "-")
        send_message(ADMIN_CHAT_ID,
                     "💰 Top Up Saldo%s\nPembeli: %s\nNominal: %s\nSaldo baru: %s" % (
                         " (terlambat)" if _late else "",
                         _label, rp(_amount), rp(bal)))
    log("topup %s dikredit %s ke %s (tx %s%s)" % (
        fresh["topup_id"], rp(_amount), fresh["buyer_chat_id"], txid,
        ", terlambat" if _late else ""))
    return True


def _credit_topup_extra(topup, txid, paid_amount):
    """Kredit pembayaran KEDUA ke QRIS topup yang sama (audit
    mendalam 15 Des 2026): topup sudah done, pembeli membayar lagi
    nominal yang sama. Uangnya nyata masuk, jadi saldo ditambah
    nominal topup tepat sekali per txid (ledger topup_tx:<txid>),
    bukan dibiarkan jadi yatim. Balik True kalau dikredit."""
    if not txid:
        return False
    fresh = find_topup(load_topups(), topup.get("topup_id"))
    if not fresh:
        return False
    _amount = int(fresh.get("amount") or 0)
    if _amount <= 0:
        return False
    try:
        _credited, _bal = _credit_balance_once(
            "topup_tx:%s" % txid, fresh["buyer_chat_id"], _amount,
            "topup kedua %s" % fresh.get("topup_id"))
    except Exception as e:
        log("topup kedua %s gagal kredit: %s" % (fresh.get("topup_id"), e))
        return False
    if not _credited:
        return False
    with DATA_LOCK:
        _fresh = find_topup(load_topups(), fresh.get("topup_id"))
        if _fresh:
            _extra = _fresh.setdefault("extra_payment_txids", [])
            if txid not in _extra:
                _extra.append(txid)
            save_one_topup(_fresh)
    send_message(fresh["buyer_chat_id"],
                 "✅ Pembayaran top up kedua %s diterima. Saldo bertambah "
                 "%s. Saldo kamu sekarang: %s."
                 % (fresh.get("topup_id"), rp(_amount), rp(_bal)))
    if ADMIN_CHAT_ID:
        send_message(ADMIN_CHAT_ID,
                     "♻️ Pembayaran kedua topup %s (%s) dikredit ke saldo "
                     "pembeli %s." % (fresh.get("topup_id"),
                                       rp(paid_amount or _amount),
                                       fresh.get("buyer_chat_id")))
    log("topup kedua %s dikredit %s (tx %s)"
        % (fresh.get("topup_id"), rp(_amount), txid))
    return True


def cancel_pending_topup(chat_id, topup_id=None):
    """Batalkan topup yang menunggu bayar (audit mendalam 15 Des
    2026: dulu tombol Batalkan//batal hanya menyentuh order, topup
    tidak bisa dibatalkan). Cek bayar fail-closed seperti order:
    sudah bayar = kredit saldo, tidak bisa dicek = tolak batal.
    Kirim pesan hasilnya sendiri. Balik True kalau ada topup yang
    ditangani."""
    topups = load_topups()
    topup = None
    for t in topups:
        if t.get("buyer_chat_id") != chat_id:
            continue
        if t.get("status") != "awaiting_karuhun":
            continue
        if topup_id and t.get("topup_id") != topup_id:
            continue
        topup = t
        break
    if not topup:
        return False
    state, txid, _amt = _karuhun_check_any_paid(topup)
    if state == "paid":
        _credit_topup(topup, txid)
        send_message(chat_id,
                     "Pembayaran top up %s sudah masuk, saldo sudah "
                     "bertambah. Top up tidak bisa dibatalkan lagi."
                     % topup.get("topup_id"))
        return True
    if state == "unknown":
        send_message(chat_id,
                     "Pembayaran top up %s tidak bisa dicek sekarang, "
                     "coba batalkan lagi sebentar lagi."
                     % topup.get("topup_id"))
        return True
    with DATA_LOCK:
        fresh = find_topup(load_topups(), topup.get("topup_id"))
        if not fresh or fresh.get("status") != "awaiting_karuhun":
            return True
        fresh["status"] = "cancelled"
        fresh["cancelled_at"] = int(time.time())
        save_one_topup(fresh)
        topup = fresh
    fade_topup_qris(topup)
    send_message(chat_id,
                 "Top up %s dibatalkan. QRIS-nya sudah dihapus, jangan "
                 "transfer lagi." % topup.get("topup_id"))
    return True


def topup_poll_once():
    """Satu putaran polling top up awaiting_karuhun (dipanggil dari
    karuhun_poll_loop tiap 30 detik, bersama karuhun_poll_once):
    bayar -> kredit saldo, kedaluwarsa -> tandai expired + tawarkan
    top up lagi. Urutan sama dengan poll order: cek bayar DULU, baru
    kedaluwarsa; cek yang tidak bisa dibaca (unknown) menunda
    kedaluwarsa. Countdown diedit tiap menit seperti QRIS order."""
    if not KARUHUN_ENABLED:
        return
    topups = load_topups()
    now = int(time.time())
    for t in list(topups):
        if t.get("status") != "awaiting_karuhun":
            continue
        fresh = find_topup(load_topups(), t["topup_id"])
        if not fresh or fresh.get("status") != "awaiting_karuhun":
            continue
        t = fresh
        exp = int(t.get("karuhun_expired_at")
                  or (t.get("created_at") or 0) + KARUHUN_QRIS_TTL)
        state, txid, _ = _karuhun_check_any_paid(t)
        if state == "paid":
            _credit_topup(t, txid)
            continue
        if state == "unknown":
            log("topup poll %s: cek bayar tidak bisa dibaca, tunda kedaluwarsa"
                % t["topup_id"])
            continue
        if now >= exp + PAYMENT_GRACE_SECONDS:
            t["status"] = "expired_karuhun"
            save_one_topup(t)
            fade_topup_qris(t)
            send_message(t["buyer_chat_id"],
                         "QRIS top up %s sudah kedaluwarsa (15 menit). Saldo tidak "
                         "bertambah. Silakan top up lagi." % t["topup_id"],
                         reply_markup=inline_keyboard([
                             [("💰 Top Up Saldo", "saldo", "success")],
                         ]))
            continue
        if now >= exp:
            continue
        if t.get("qris_faded"):
            continue
        remain = exp - now
        mins = max(1, remain // 60)
        if mins != t.get("karuhun_countdown_min"):
            t["karuhun_countdown_min"] = mins
            save_one_topup(t)
            base = t.get("karuhun_caption_base")
            qid = t.get("qris_message_id")
            if base and qid:
                edit_message_caption(t["buyer_chat_id"], qid,
                                     base + "\n\n⏳ Sisa waktu: %s menit" % mins,
                                     parse_mode="HTML")


# Jendela pembayaran terlambat yang masih dipulihkan otomatis
# (audit mendalam 15 Des 2026): QRIS kedaluwarsa 15 menit + grace
# 5 menit adalah jendela poll; pembayaran yang mendarat sesudah itu
# (screenshot QR lama, notifikasi terlambat) tetap uang pembeli dan
# dipulihkan reconcile sampai 24 jam sesudah kedaluwarsa, selama
# kandidat pemiliknya tepat satu. Sesudah itu yatim persisten +
# alert admin, bukan hilang.
KARUHUN_LATE_PAYMENT_WINDOW = 86400


def _karuhun_tx_candidates(amt, ts, tid, orders=None, topups=None):
    """Semua kandidat pemilik satu transaksi Karuhun yatim, order dan
    topup DIGABUNG (audit mendalam 15 Des 2026: dulu order dicek
    dulu dan topup belakangan, pembayaran bisa diserap kandidat
    yang salah). Balik list (jenis, record) dengan jenis:
    order_recover / order_second / topup_recover / topup_second.
    Pencocokan nominal semua token + jendela dibuat-60dtk ..
    kedaluwarsa+24jam. Tanpa timestamp, tidak ada kandidat
    (nominal saja tidak cukup bukti)."""
    if not amt or not ts:
        return []
    orders = load_orders() if orders is None else orders
    topups = load_topups() if topups is None else topups
    cands = []
    for o in orders:
        try:
            _amounts = set()
            if o.get("karuhun_amount"):
                _amounts.add(int(o["karuhun_amount"]))
            for _old in (o.get("karuhun_old_tokens") or []):
                if isinstance(_old, dict) and _old.get("amount"):
                    _amounts.add(int(_old["amount"]))
            if amt not in _amounts:
                continue
            _created = int(o.get("created_at") or 0)
            _exp = int(o.get("karuhun_expired_at")
                       or (_created + KARUHUN_QRIS_TTL))
            if not (_created - 60 <= ts
                    <= _exp + KARUHUN_LATE_PAYMENT_WINDOW):
                continue
            if o.get("karuhun_transaction_id") == tid:
                continue  # transaksi ini sendiri, sudah tertaut
            if o.get("karuhun_transaction_id"):
                # Order sudah punya pembayaran sendiri: transaksi ini
                # hanya bisa pembayaran kedua untuk order itu.
                if o.get("status") in ("done", "refunded",
                                       "preorder_waiting",
                                       "placing_order", "awaiting_admin",
                                       "delivery_failed"):
                    cands.append(("order_second", o))
                continue
            if o.get("status") in ("awaiting_karuhun", "awaiting_admin",
                                   "cancelled", "expired_karuhun",
                                   "failed_api", "placing_order",
                                   "awaiting_payment_choice",
                                   "awaiting_proof", "done"):
                cands.append(("order_recover", o))
        except Exception:
            continue
    for t in topups:
        try:
            if int(t.get("karuhun_amount") or 0) != amt:
                continue
            _created = int(t.get("created_at") or 0)
            _exp = int(t.get("karuhun_expired_at")
                       or (_created + KARUHUN_QRIS_TTL))
            if not (_created - 60 <= ts
                    <= _exp + KARUHUN_LATE_PAYMENT_WINDOW):
                continue
            if t.get("karuhun_transaction_id") == tid:
                continue
            if t.get("status") == "done":
                cands.append(("topup_second", t))
            elif t.get("status") in ("awaiting_karuhun",
                                     "expired_karuhun", "cancelled",
                                     "awaiting_payment_choice"):
                cands.append(("topup_recover", t))
        except Exception:
            continue
    return cands


def _karuhun_pick_candidate(cands, ts):
    """Pilih pemilik transaksi yatim. Satu kandidat: langsung.
    Lebih dari satu (nominal tabrakan, kode unik cuma 1-99):
    kandidat terdekat waktu menang HANYA kalau jelas, pembayaran
    masuk <=30 menit sesudah kandidat dibuat dan kandidat kedua
    minimal 1 jam lebih jauh (kasus 21 Des 2026: order baru beda
    semenit vs order kemarin nominal sama beda sehari, dulu yatim
    selamanya). Dua kandidat sama-sama dekat tetap ambigu, yatim."""
    if len(cands) == 1:
        return cands[0]
    if len(cands) < 2 or not ts:
        return None
    aged = []
    for kind, rec in cands:
        try:
            age = ts - int(rec.get("created_at") or 0)
        except Exception:
            return None
        aged.append((age, kind, rec))
    aged.sort(key=lambda x: x[0])
    nearest_age, kind, rec = aged[0]
    if not (-60 <= nearest_age <= 1800):
        return None
    if aged[1][0] - nearest_age < 3600:
        return None
    return (kind, rec)

def _karuhun_apply_candidate(kind, record, amt, tid):
    """Terapkan satu kandidat tunggal transaksi yatim. Balik True
    kalau transaksi selesai ditangani (dipulihkan/dikredit)."""
    if kind == "order_recover":
        fresh = find_order(load_orders(), record.get("order_id"))
        if not fresh:
            return False
        if fresh.get("status") == "done":
            # Order selesai tanpa txid tersimpan: tautkan saja.
            fresh["karuhun_transaction_id"] = tid
            fresh["karuhun_paid_amount"] = amt
            save_one_order(fresh)
            log("karuhun reconcile: tx %s milik order done %s, ditautkan"
                % (tid, fresh["order_id"]))
            return True
        if fresh.get("status") in ("failed_api", "failed_stock",
                                   "failed_balance", "refunded"):
            # Order sudah ditutup/dikredit: pembayaran ini masuk
            # dompet pembeli, jangan penuhi ulang.
            return _credit_order_second_payment(fresh, amt, tid)
        fresh["karuhun_transaction_id"] = tid
        fresh["karuhun_paid_amount"] = amt
        fresh["status"] = "awaiting_admin"
        fresh["auto_paid"] = True
        fresh["paid_source"] = "karuhun"
        save_one_order(fresh)
        log("karuhun reconcile: pembayaran yatim %s (%s) dipulihkan "
            "ke order %s" % (rp(amt), tid, fresh["order_id"]))
        if ADMIN_CHAT_ID:
            send_message(ADMIN_CHAT_ID,
                         "♻️ Pembayaran Karuhun yatim %s ditemukan dan "
                         "dipulihkan ke order %s (ID transaksi: %s). "
                         "Bot akan buatkan akun otomatis."
                         % (rp(amt), fresh["order_id"], tid))
        _queue_fulfill(fresh["order_id"], "karuhun")
        return True
    if kind == "order_second":
        return _credit_order_second_payment(record, amt, tid)
    if kind == "topup_recover":
        if _credit_topup(record, tid):
            log("karuhun reconcile: pembayaran top up %s %s dipulihkan "
                "(tx %s)" % (record.get("topup_id"), rp(amt), tid))
            return True
        # Kredit gagal (mis. save ditolak): jangan anggap selesai,
        # yatim persisten akan mencoba lagi siklus berikut.
        return False
    if kind == "topup_second":
        return _credit_topup_extra(record, tid, amt)
    return False


def _credit_order_second_payment(order, amt, tid):
    """Kredit pembayaran kedua/terlambat untuk order yang sudah
    selesai/ditutup ke dompet pembeli, tepat sekali per txid
    (ledger karuhun_tx:<txid>). Balik True kalau dikredit."""
    fresh = find_order(load_orders(), order.get("order_id"))
    if not fresh:
        return False
    try:
        _credited, _bal = _credit_balance_once(
            "karuhun_tx:%s" % tid, fresh["buyer_chat_id"], amt,
            "pembayaran kedua order %s" % fresh.get("order_id"))
    except Exception as e:
        log("pembayaran kedua order %s gagal kredit: %s"
            % (fresh.get("order_id"), e))
        return False
    if not _credited:
        return False
    with DATA_LOCK:
        _fresh = find_order(load_orders(), fresh.get("order_id"))
        if _fresh:
            _extra = _fresh.get("extra_payment_txids")
            if not isinstance(_extra, list):
                _extra = []
                _fresh["extra_payment_txids"] = _extra
            if tid not in _extra:
                _extra.append(tid)
            save_one_order(_fresh)
    send_message(fresh["buyer_chat_id"],
                 "✅ Pembayaran %s untuk pesanan %s diterima dan sudah "
                 "masuk ke dompet kamu. Saldo dompet sekarang: %s."
                 % (rp(amt), fresh.get("order_id"), rp(_bal)))
    if ADMIN_CHAT_ID:
        send_message(ADMIN_CHAT_ID,
                     "♻️ Pembayaran kedua order %s (%s) dikredit ke "
                     "dompet pembeli %s."
                     % (fresh.get("order_id"), rp(amt),
                        fresh.get("buyer_chat_id")))
    log("pembayaran kedua order %s dikredit %s (tx %s)"
        % (fresh.get("order_id"), rp(amt), tid))
    return True


def _topup_recover_from_tx(tx):
    """Cocokkan satu transaksi Karuhun yatim dengan topup (jalur
    lama, dipertahankan): hanya pulihkan kalau kandidat gabungan
    order+topup tepat satu dan itu topup. Balik True kalau
    dikredit/ditautkan."""
    try:
        amt = int(tx.get("amount") or 0)
        tid = tx.get("transactionId") or ""
        ts = _normalize_epoch_ts(tx.get("timestamp") or 0)
    except Exception:
        return False
    if not amt or not tid:
        return False
    for t in load_topups():
        if t.get("karuhun_transaction_id") == tid:
            return True  # sudah tertaut
    cands = _karuhun_tx_candidates(amt, ts, tid)
    _picked = _karuhun_pick_candidate(cands, ts)
    if not _picked or not _picked[0].startswith("topup"):
        return False
    return _karuhun_apply_candidate(_picked[0], _picked[1], amt, tid)


# ---------------- Sinkronisasi stok + jeda jualan ----------------

def load_stock_snapshot():
    return _load_json(STOCK_FILE, {})


def save_stock_snapshot(snap):
    _save_json(STOCK_FILE, snap)


def load_balance_snapshot():
    """Saldo reseller terakhir yang berhasil dibaca (Rp). None kalau belum ada.
    Kalau snapshot lebih tua dari 10 menit, anggap TIDAK DIKETAHUI
    (audit 2 Des 2026, S3): saldo basi bisa membatasi stok salah atau
    membiarkan order masuk padahal saldo sudah habis. Pemanggil yang
    mendapat None memakai stok MM apa adanya / cek live."""
    snap = _load_json(BALANCE_FILE, {})
    if not isinstance(snap, dict):
        return None
    bal = snap.get("balance")
    if isinstance(bal, bool) or not isinstance(bal, (int, float)):
        return None
    # "at" (baru) atau "ts" (format lama) = epoch pembacaan.
    # Perawatan 22 Des 2026 pagi (skenario c): at korup ("abc")
    # dulu melempar TypeError ke gerbang saldo; anggap tidak
    # diketahui saja.
    at = _safe_int(snap.get("at") or snap.get("ts"), 0)
    if not at or time.time() - at > BALANCE_STALE_SECONDS:
        return None
    return bal


def save_balance_snapshot(balance):
    # "at" = epoch pembacaan (dipakai load_balance_snapshot untuk cek basi,
    # S3); "ts" dipertahankan untuk kompatibilitas pembaca lama.
    _save_json(BALANCE_FILE, {"balance": balance, "at": time.time(),
                              "ts": int(time.time())})


def _low_balance_flag():
    """Penanda sudah diperingatkan saldo rendah (persisten di file,
    supaya restart bot tidak mengulang pesan untuk penurunan yang sama).
    True kalau sudah diperingatkan untuk penurunan saldo saat ini."""
    try:
        d = _load_json(LOW_BALANCE_FILE, {})
        return bool(d.get("warned"))
    except Exception:
        return False


def _set_low_balance_flag(warned):
    try:
        _save_json(LOW_BALANCE_FILE, {"warned": bool(warned), "at": int(time.time())})
    except Exception:
        pass


def _check_low_balance(balance):
    """Peringatan proaktif saldo supplier rendah (Sendy 2 Des 2026).
    Dipanggil hanya dari pembacaan saldo LIVE yang sukses (bukan dari
    snapshot basi). Kalau saldo turun di bawah LOW_BALANCE_WARN, kabari
    admin SEKALI; kalau saldo kembali naik di atas ambang, reset penanda
    supaya penurunan berikutnya diperingatkan lagi. Tidak mengubah
    logika stok/saldo yang sudah ada."""
    if balance is None:
        return
    try:
        bal = float(balance)
    except Exception:
        return
    if bal < LOW_BALANCE_WARN:
        if not _low_balance_flag():
            _set_low_balance_flag(True)
            msg = ("⚠️ Saldo supplier tinggal %s (di bawah %s). "
                   "Segera topup supaya pembeli tidak keblokir." % (
                       rp(bal), rp(LOW_BALANCE_WARN)))
            log(msg)
            if ADMIN_CHAT_ID:
                send_message(ADMIN_CHAT_ID, msg)
    else:
        # Saldo sudah di atas ambang: reset penanda supaya penurunan
        # berikutnya diperingatkan lagi.
        if _low_balance_flag():
            _set_low_balance_flag(False)


def refresh_balance_snapshot():
    """Baca saldo reseller live dari API, simpan ke snapshot.
    Kalau gagal, snapshot lama dipertahankan (jangan timpa dengan data rusak).
    Dipanggil tiap putaran sync stok (3 menit). Kalau sync sudah basi
    (tidak ada pembacaan sukses > 10 menit), kabari admin 1x per jam
    (audit 2 Des 2026, S3) — saldo basi berarti stok tampil & gerbang
    order berjalan tanpa data saldo yang bisa dipercaya."""
    acc = mm_get_account()
    if acc.get("ok"):
        balance = ((acc.get("json") or {}).get("data") or {}).get("balance")
        if isinstance(balance, (int, float)):
            save_balance_snapshot(balance)
            _check_low_balance(balance)
            return balance
    snap = _load_json(BALANCE_FILE, {}) or {}
    _at = snap.get("at") or snap.get("ts") or 0
    if time.time() - _at > BALANCE_STALE_SECONDS:
        if time.time() - _BALANCE_STALE_ALERT_AT[0] > 3600:
            _BALANCE_STALE_ALERT_AT[0] = time.time()
            _msg = ("⚠️ Sync saldo MM basi > 10 menit (terakhir %s). "
                    "Stok tampil memakai stok MM apa adanya; gerbang order "
                    "mungkin tidak akurat sampai sync pulih."
                    % wib_str("%H:%M", _at))
            log(_msg)
            if ADMIN_CHAT_ID:
                send_message(ADMIN_CHAT_ID, _msg)
    return load_balance_snapshot()


def effective_stock(product, balance=None, tipe=None, strict=False,
                    ignore_ceiling=False):
    """Stok yang benar-benar bisa dibeli pembeli (Sendy 1 Des 2026):
    yang lebih kecil antara stok MM dan saldo dibagi modal per akun.
    Kalau saldo belum diketahui (None), pakai stok MM apa adanya
    (fallback aman, jangan tampilkan angka ngawur). Pakai raw_stock
    (stok MM asli) kalau ada, karena kunci "stock" bisa sudah dibatasi
    snapshot saldo oleh get_products. Sejak 4 Des 2026: dibatasi juga
    oleh batas stok belajar (get_stock_ceiling) — katalog MM bisa
    menampilkan angka lebih besar dari yang benar-benar bisa dibuat.
    Sejak 4 Des 2026 (per-tipe): batas belajar dicatat per tipe
    (Berurut/Acak) karena stok MM juga per tipe (Urut 0 di semua
    domain sementara Random masih ada). Kalau tipe diberikan, pakai
    batas tipe itu; kalau tidak (tampilan menu), pakai batas paling
    besar di antara tipe-tipe produk itu — TAPI hanya kalau SEMUA
    tipe punya batas; kalau satu tipe tidak punya batas, tipe itu
    tidak terbatas dan menu tidak ikut terkunci (Sendy 5 Des 2026).
    Batas belajar KEDALUWARSA 12 jam tanpa bukti gagal baru, dan
    naiknya katalog TIDAK lagi menghapus batas (katalog itu noise).
    strict=True (gerbang bayar, Sendy 6 Des 2026 22:08 WIB): katalog
    MM menampilkan TOTAL campuran Urut+Random; satu tipe yang belum
    punya batas belajar TIDAK BOLEH dianggap punya seluruh total itu
    — tanpa bukti, paling banyak setengah total (total terbagi dua
    tipe). Kalau stok memang penuh di satu tipe, pembeli tetap bisa
    lewat Pre-Order dan sapuan yang membuktikan (sapuan TIDAK strict,
    supaya antrean tetap bisa dipenuhi). Produk satu pool (Hotmail,
    YouTube B, GXP) tidak kena cap ini."""
    mm_stock = product.get("raw_stock")
    if mm_stock is None:
        mm_stock = product.get("stock") or 0
    # Audit mendalam 7 Des 2026, S2: angka korup (string bukan angka
    # dsb.) dari katalog / snapshot jangan melempar di sini — paksa
    # jadi int, gagal -> 0 (fail-closed).
    # Perawatan 21 Des 2026 (skenario i): angka negatif korup dari
    # katalog/saldo tidak boleh menghasilkan stok efektif negatif.
    mm_stock = max(0, _safe_int(mm_stock, 0))
    balance = None if balance is None else max(0, _safe_int(balance, 0))
    if product.get("pre_order"):
        # Pre-order (GXP GPY, 3 Des 2026): stok MM null = tidak
        # dibatasi jumlah, hanya saldo yang membatasi. Kalau saldo
        # belum diketahui, pakai stok MM apa adanya (0).
        if balance is None:
            return mm_stock
        price_each = _safe_int(product.get("price_per_account"), 0)
        if not price_each:
            return mm_stock
        return int(balance // price_each)
    # Batas belajar KEDALUWARSA 12 JAM (Sendy 5 Des 2026 05:18 WIB):
    # tanpa bukti gagal baru, batas dianggap basi dan dihapus.
    # Naiknya katalog TIDAK lagi menghapus batas (katalog itu noise:
    # naik 1 angka sempat menghapus batas lalu 3 pembeli berurutan
    # bayar untuk stok yang tidak ada). Batas hanya hilang karena
    # kedaluwarsa waktu atau order berhasil untuk tipe itu.
    # ignore_ceiling=True (percobaan ulang sapuan PO, Sendy 7 Des
    # 2026): abaikan batas belajar DAN kunci campuran — create ke
    # supplier yang memutuskan apakah stok benar-benar kembali.
    # Hanya dipakai jalur re-test; gerbang bayar dan sapuan biasa
    # tetap memakai batas.
    if not ignore_ceiling:
        ceiling = get_stock_ceiling(product.get("id"), tipe, catalog_stock=mm_stock)
        if ceiling is not None:
            mm_stock = min(mm_stock, ceiling)
        elif (strict and tipe in ("urut", "acak")
              and product.get("id") in PO_REGULAR_PRODUCTS):
            # Kunci campuran (Sendy 6 Des 2026 22:08 WIB): total katalog
            # terbagi dua tipe; tanpa batas belajar, satu tipe paling
            # banyak setengah total. Contoh nyata 6 Des 21:58 WIB: katalog
            # 1 Hari = 11, Urut batas 0, Random tanpa batas -> gerbang
            # menganggap Random punya 11, padahal MM bilang Random cuma
            # punya 6 ("tersedia 6"), order 10 akun gagal lalu jadi PO.
            mm_stock = mm_stock // 2
    if balance is None:
        return mm_stock
    price_each = _safe_int(product.get("price_per_account"), 0)
    if not price_each:
        return mm_stock
    return min(mm_stock, int(balance // price_each))


def load_paused():
    return _load_json(PAUSED_FILE, {})


def save_paused(paused):
    _save_json(PAUSED_FILE, paused)


def is_paused(product_id):
    return bool(load_paused().get(product_id))


PRICE_CHECK_PRODUCTS = ("regular_1d", "regular_3d", "regular_7d",
                        "hotmail", "gxp_gpy", GACHA_PRODUCT_ID)


def check_supplier_prices(products=None, now=None):
    """Cek harga modal supplier vs modal bot (Sendy 16 Des 2026).
    Jalan dari sync stok, alert admin saja, TIDAK memakai antrean
    broadcast pembeli dan tidak mengubah jadwal broadcast pagi.
    Harga jual tidak diubah sendiri. Kalau harga sesudah diskon
    tier tertinggi tidak menutup modal+biaya topup, produk dijeda
    sementara supaya tidak ada order rugi. Balik daftar perubahan."""
    now = int(time.time()) if now is None else int(now)
    if products is None:
        products = get_products(force=True)
    if not products:
        return []
    state = _load_json(PRICE_CHECK_STATE_FILE, {})
    if not isinstance(state, dict):
        state = {}
    changes = []
    for pid in PRICE_CHECK_PRODUCTS:
        prod = find_product(products, pid)
        if not prod:
            continue
        live = _safe_int(prod.get("price_per_account"), 0)
        known = MODAL_PER_ACCOUNT.get(pid) or 0
        if not live or not known:
            continue
        if live == known:
            if state.pop(pid, None) is not None:
                _save_json(PRICE_CHECK_STATE_FILE, state)
            continue
        if state.get(pid) == live:
            continue
        sell = SELL_PRICE_PER_ACCOUNT.get(pid) or 0
        worst_sell = sell * 90 // 100
        cost = live * 101 // 100
        profit = sell - cost
        proposed = int(-(-live * sell // known // 10) * 10) if known else sell
        paused_now = False
        if worst_sell <= cost and not is_paused(pid):
            paused = load_paused()
            paused[pid] = True
            save_paused(paused)
            paused_now = True
        state[pid] = live
        _save_json(PRICE_CHECK_STATE_FILE, state)
        changes.append({"product": pid, "old_modal": known,
                        "new_modal": live, "sell": sell,
                        "profit": profit, "proposed_sell": proposed,
                        "paused": paused_now})
        msg = ("⚠️ HARGA MODAL SUPPLIER BERUBAH: %s modal %s -> %s. "
               "Harga jual sekarang %s, sisa untung sekitar %s/akun "
               "sebelum diskon tier. Usulan harga jual baru %s. %s"
               % (prod.get("name") or pid, rp(known), rp(live),
                  rp(sell), rp(profit), rp(proposed),
                  "Produk dijeda sementara karena harga sesudah "
                  "diskon tier tertinggi bisa rugi."
                  if paused_now else
                  "Harga jual belum diubah, menunggu keputusan admin."))
        log(msg)
        if ADMIN_CHAT_ID:
            send_message(ADMIN_CHAT_ID, msg)
    return changes


# Batas stok belajar dari supplier (Sendy 4 Des 2026, lihat
# STOCK_CEILING_FILE): katalog /products MM bisa menampilkan stok lebih
# besar dari yang benar-benar bisa dibuat (27 vs 9 pada 4 Des 2026),
# jadi angka "tersedia N" dari error MM dipakai sebagai batas atas
# stok yang bisa dibeli. ATURAN BARU (Sendy 5 Des 2026 05:18 WIB):
# batas KEDALUWARSA setelah 12 jam tanpa bukti gagal baru; naiknya
# katalog TIDAK lagi menghapus batas (katalog itu noise); batas hanya
# hilang karena kedaluwarsa waktu atau order berhasil dibuat untuk
# tipe itu. Pembeli tidak boleh bisa bayar untuk stok yang tidak ada.
# "base" (stok katalog saat batas dipelajari) masih disimpan untuk
# diagnosa, tapi tidak lagi dipakai menentukan basi tidaknya entri.
STOCK_CEILING_TTL = 12 * 3600  # 12 jam (Sendy 5 Des 2026)
_STOCK_CEILING_CACHE = {"at": 0, "data": {}}
# Audit mendalam 7 Des 2026, R4: cache ceiling dibaca/ditulis dari
# banyak thread (poll, sapuan PO, handler) tanpa lock — race bisa
# membuat satu thread membaca dict setengah ditulis. Lock khusus.
_STOCK_CEILING_LOCK = threading.RLock()


def _parse_available_count(msg):
    """Ambil angka 'tersedia N' dari pesan error MM ('... (tersedia 9).').
    Balik int atau None kalau tidak ada angkanya."""
    import re as _re
    m = _re.search(r"tersedia\s+(\d+)", str(msg or ""))
    return int(m.group(1)) if m else None


def _mm_shortage_domain(msg):
    """Domain tempat MM bilang stok kurang, atau None kalau errornya
    menyeluruh (bukan per-domain). Contoh: 'Stok Regular 1 Hari di
    kutleas.com tidak cukup (tersedia 6)' -> 'kutleas.com'. Angka
    'tersedia N' pada error seperti itu hanya stok DOMAIN itu, bukan
    stok seluruh tipe — jadi tidak boleh dicatat sebagai batas tipe
    (kejadian 6 Des 2026 17:25 WIB: acak 1d dicatat 6 dari kutleas.com
    padahal xitmg.com/galrut.com ready, sapuan PO 20 akun tertahan
    lebih dari 1 jam sampai batas dihapus manual 18:24 WIB)."""
    import re as _re
    # Audit mendalam 7 Des 2026, #9: pola lama menuntut frasa persis
    # "di <domain> tidak cukup". Varian MM lain ("di <domain> stok
    # kurang", "di <domain> hanya tersedia 6", "di <domain> tidak
    # mencukupi") lolos dan angkanya salah dicatat sebagai batas
    # seluruh tipe. Longgarkan: domain diikuti dalam 50 karakter
    # oleh salah satu penanda kekurangan.
    # Audit mendalam kedua 7 Des 2026, #11: pola lama [^()\n] tidak
    # bisa melewati kurung, jadi pesan "di <domain> (tersedia N)"
    # gagal dikenali dan domainnya tidak tercatat. Longgarkan celah
    # jadi [^\n] (kurung diizinkan, tetap satu baris).
    m = _re.search(r"di\s+([a-z0-9][a-z0-9.\-]*\.[a-z]{2,})\b[^\n]{0,50}?"
                   r"(tidak cukup|tidak mencukupi|kurang|habis|tersedia)",
                   str(msg or ""), _re.IGNORECASE)
    return m.group(1).lower() if m else None


def load_stock_ceiling():
    """Baca batas stok belajar dari file (cache 30 detik di memori)."""
    now = time.time()
    with _STOCK_CEILING_LOCK:
        if now - _STOCK_CEILING_CACHE["at"] < 30:
            return dict(_STOCK_CEILING_CACHE["data"])
    data = _load_json(STOCK_CEILING_FILE, {})
    if not isinstance(data, dict):
        data = {}
    with _STOCK_CEILING_LOCK:
        _STOCK_CEILING_CACHE["at"] = time.time()
        _STOCK_CEILING_CACHE["data"] = data
    return dict(data)


def _save_stock_ceiling(data):
    _save_json(STOCK_CEILING_FILE, data)
    with _STOCK_CEILING_LOCK:
        _STOCK_CEILING_CACHE["at"] = time.time()
        _STOCK_CEILING_CACHE["data"] = dict(data)


def _ceiling_key(product_id, tipe=None):
    """Kunci batas stok belajar: 'pid:tipe' kalau tipenya Berurut/Acak,
    'pid' polos untuk entri lama (sebelum per-tipe, 4 Des 2026) atau
    kalau tipe tidak diketahui."""
    if tipe in ("urut", "acak"):
        return "%s:%s" % (product_id, tipe)
    return product_id


def _learned_cap_value(entry, ttl):
    """Nilai batas belajar (ceiling/domain cap) yang masih berlaku,
    atau None. Entri korup tidak boleh menahan menu/antrean dan
    tidak boleh melempar ke pemanggil (perawatan 17 Des 2026,
    skenario i): n bukan angka / negatif, at hilang, at bertanggal
    masa depan jauh (jam korup/skew — tanpa ini entri tidak pernah
    kedaluwarsa), atau umur lewat TTL semuanya dianggap tidak ada
    batas. Toleransi skew jam 5 menit."""
    if not isinstance(entry, dict):
        return None
    n = entry.get("n")
    at = entry.get("at")
    if isinstance(n, bool) or isinstance(at, bool):
        return None
    try:
        n = int(n)
        at = int(at)
    except (TypeError, ValueError):
        return None
    if n < 0:
        return None
    age = int(time.time()) - at
    if age < -300 or age > ttl:
        return None
    return n


def _ceiling_fresh(entry, catalog_stock=None):
    """Apakah satu entri batas stok masih berlaku. ATURAN BARU (Sendy
    5 Des 2026 05:18 WIB): entri KEDALUWARSA 12 jam setelah dipelajari
    kalau tidak ada bukti gagal baru (record_stock_ceiling menulis
    ulang "at" tiap ada kegagalan baru). Naiknya katalog TIDAK lagi
    membuat entri basi — katalog itu noise, bukan bukti restock.
    catalog_stock diterima tapi sengaja diabaikan (kompatibilitas
    pemanggil lama). Entri tanpa "at" dianggap basi (tidak bisa
    dibuktikan umurnya)."""
    return _learned_cap_value(entry, STOCK_CEILING_TTL) is not None


def get_stock_ceiling(product_id, tipe=None, catalog_stock=None):
    """Batas stok belajar yang masih berlaku untuk satu produk, atau None.
    Kalau tipe diberikan: batas tipe itu, jatuh ke entri lama polos
    kalau belum ada batas per-tipe. Kalau tipe tidak diberikan
    (tampilan menu): batas paling BESAR di antara tipe-tipe — TAPI
    hanya kalau SEMUA tipe punya batas. Kalau satu tipe tidak punya
    batas (belum pernah gagal), tipe itu tidak terbatas dan menu
    TIDAK ikut terkunci oleh tipe yang lain (Sendy 5 Des 2026):
    satu kegagalan Urut tidak boleh membuat seluruh produk Habis
    padahal Acak masih bisa dipesan. Entri lama polos dihitung
    sebagai batas untuk kedua tipe (fallback).
    catalog_stock diterima tapi diabaikan (lihat _ceiling_fresh)."""
    if not product_id:
        return None
    data = load_stock_ceiling()
    dirty = False

    def _fresh(key):
        nonlocal dirty
        entry = data.get(key)
        if entry is None:
            return None
        _val = _learned_cap_value(entry, STOCK_CEILING_TTL)
        if _val is not None:
            return _val
        del data[key]
        dirty = True
        return None

    def _fresh_tipe(t):
        # Batas tipe itu, jatuh ke entri lama polos kalau belum ada.
        n = _fresh(_ceiling_key(product_id, t))
        if n is not None:
            return n
        return _fresh(product_id)

    if tipe in ("urut", "acak"):
        n = _fresh_tipe(tipe)
        if dirty:
            _save_stock_ceiling(data)
        return n
    values = []
    for t in ("urut", "acak"):
        n = _fresh_tipe(t)
        if n is None:
            # Satu tipe tanpa batas = tipe itu tidak terbatas: menu
            # tidak boleh terkunci oleh tipe yang lain.
            if dirty:
                _save_stock_ceiling(data)
            return None
        values.append(n)
    if dirty:
        _save_stock_ceiling(data)
    return int(max(values)) if values else None


def _valid_cap_n(n):
    """Nilai 'tersedia N' yang layak dicatat sebagai batas, atau None.
    Perawatan 21 Des 2026 (skenario i): n korup ("abc"/list/negatif/
    bool) dulu jatuh ke 0 lewat _safe_int sehingga MENCIPTAKAN cap 0
    yang memblokir produk/domain padahal tidak ada bukti stok habis.
    Angka korup harus berarti tidak mencatat batas sama sekali."""
    if isinstance(n, bool):
        return None
    try:
        n = int(n)
    except (TypeError, ValueError):
        return None
    return n if n >= 0 else None


def record_stock_ceiling(product_id, n, tipe=None, catalog_stock=None):
    """Simpan angka 'tersedia N' dari MM sebagai batas stok produk
    (per tipe kalau tipenya diketahui). "at" = waktu dipelajari
    (batas kedaluwarsa 12 jam, Sendy 5 Des 2026). catalog_stock
    disimpan sebagai 'base' untuk diagnosa saja — naiknya katalog
    TIDAK lagi menghapus batas."""
    if not product_id or _valid_cap_n(n) is None:
        return
    with _STOCK_CEILING_LOCK:
        return _record_stock_ceiling_locked(product_id, n, tipe, catalog_stock)


def _record_stock_ceiling_locked(product_id, n, tipe=None, catalog_stock=None):
    data = load_stock_ceiling()
    entry = {"n": _valid_cap_n(n), "at": int(time.time())}
    if catalog_stock is not None:
        try:
            entry["base"] = int(catalog_stock)
        except (TypeError, ValueError):
            pass
    data[_ceiling_key(product_id, tipe)] = entry
    _save_stock_ceiling(data)
    log("batas stok %s = %s (dari MM)" % (_ceiling_key(product_id, tipe), n))


def clear_stock_ceiling(product_id, tipe=None):
    """Hapus batas stok belajar (order produk itu berhasil dibuat).
    Kalau tipenya diketahui, hapus batas tipe itu DAN entri lama
    polosnya; batas tipe yang lain dibiarkan (order Berurut yang
    berhasil tidak membuktikan stok Acak sudah balik)."""
    if not product_id:
        return
    data = load_stock_ceiling()
    changed = False
    for key in ({_ceiling_key(product_id, tipe), product_id} if tipe in ("urut", "acak") else {product_id}):
        if key in data:
            del data[key]
            changed = True
    if changed:
        _save_stock_ceiling(data)


# ---------------- Batas stok belajar per domain ----------------
# Cerminan batas tipe (stock_ceiling.json), tapi kuncinya
# produk:tipe:domain. Dipelajari dari error MM yang menyebut satu
# domain ("di galrut.com tidak cukup (tersedia 5)"): angka itu hanya
# stok domain itu, jadi gerbang bayar menahan order yang MENGUNCI
# domain itu saja; pembeli domain otomatis tidak kena. Kedaluwarsa
# 12 jam seperti batas tipe; order berhasil di domain itu menghapusnya.
DOMAIN_CAP_TTL = 12 * 3600
_DOMAIN_CAP_CACHE = {"at": 0, "data": {}}
_DOMAIN_CAP_LOCK = threading.RLock()


def _domain_cap_key(product_id, domain):
    """Kunci batas domain: per PRODUK + DOMAIN (tanpa tipe).
    Sendy 7 Des 2026 13:03 WIB (order -012): angka 'tersedia N' dari
    MM adalah stok DOMAIN itu, bukan per tipe — buktinya galrut.com
    gagal acak (order -009, 12:29) dan urut (order -012, 13:01)
    dengan angka SAMA 5. Dulu kuncinya per tipe, jadi cap acak tidak
    menahan order urut di domain yang sama dan pembeli kedua tetap
    bayar lalu gagal. Sekarang satu cap menahan SEMUA tipe di domain
    itu sampai kedaluwarsa / order berhasil di domain itu."""
    return "%s:%s" % (product_id, (domain or "").lower())


def load_domain_caps():
    now = time.time()
    with _DOMAIN_CAP_LOCK:
        if now - _DOMAIN_CAP_CACHE["at"] < 30:
            return dict(_DOMAIN_CAP_CACHE["data"])
    data = _load_json(DOMAIN_CAP_FILE, {})
    if not isinstance(data, dict):
        data = {}
    with _DOMAIN_CAP_LOCK:
        _DOMAIN_CAP_CACHE["at"] = time.time()
        _DOMAIN_CAP_CACHE["data"] = data
    return dict(data)


def _save_domain_caps(data):
    _save_json(DOMAIN_CAP_FILE, data)
    with _DOMAIN_CAP_LOCK:
        _DOMAIN_CAP_CACHE["at"] = time.time()
        _DOMAIN_CAP_CACHE["data"] = dict(data)


def record_domain_cap(product_id, domain, n):
    """Simpan angka 'tersedia N' dari MM sebagai batas domain itu."""
    if not product_id or not domain or _valid_cap_n(n) is None:
        return
    with _DOMAIN_CAP_LOCK:
        data = load_domain_caps()
        data[_domain_cap_key(product_id, domain)] = {
            "n": _valid_cap_n(n), "at": int(time.time())}
        _save_domain_caps(data)
    log("batas domain %s = %s (dari MM)" % (
        _domain_cap_key(product_id, domain), n))


def get_domain_cap(product_id, domain):
    """Batas domain yang masih berlaku, atau None kalau tidak ada/basi.
    Entri korup/masa depan/negatif dianggap tidak ada batas
    (perawatan 17 Des 2026, skenario i)."""
    if not product_id or not domain:
        return None
    entry = load_domain_caps().get(_domain_cap_key(product_id, domain))
    return _learned_cap_value(entry, DOMAIN_CAP_TTL)


def clear_domain_cap(product_id, domain):
    """Hapus batas domain (order berhasil di domain itu, tipe apa pun)."""
    if not product_id or not domain:
        return
    data = load_domain_caps()
    key = _domain_cap_key(product_id, domain)
    if key in data:
        del data[key]
        _save_domain_caps(data)


def _domain_cap_blocks(product_id, domain, qty):
    """True kalau domain yang dikunci pembeli sudah terbukti tidak
    cukup untuk jumlah ini (batas belajar per domain masih segar).
    Domain otomatis / produk non-Regular / tanpa batas -> False.
    Cap berlaku untuk SEMUA tipe di domain itu (bukan per tipe)."""
    if not domain or domain in ("", "otomatis"):
        return False
    if product_id not in PO_REGULAR_PRODUCTS:
        return False
    cap = get_domain_cap(product_id, domain)
    if cap is None:
        return False
    try:
        return int(qty or 0) > int(cap)
    except (TypeError, ValueError):
        return False


def _domain_auto_available(product, domain, qty, balance=None):
    """True kalau domain spesifik pembeli terbukti habis untuk qty
    ini, tapi stok umum (domain otomatis) cukup. Aturan Sendy
    15 Des 2026: arahkan pembeli ke domain otomatis yang stoknya
    cukup, jangan tampilkan Habis / paksa Pre-Order."""
    if not product:
        return False
    if not _domain_cap_blocks(product.get("id"), domain, qty):
        return False
    qty = _safe_int(qty, 0)
    return qty > 0 and effective_stock(product, balance) >= qty


def _domain_auto_text(domain, qty):
    return ("Domain %s yang dipilih sedang habis untuk %s akun ini. "
            "Stok domain otomatis lagi ready dan cukup. Pindah ke "
            "Otomatis saja biar akun langsung dikirim?" % (domain, qty))


def _send_domain_auto_direction(chat_id, order_id, domain, qty):
    send_message(
        chat_id, _domain_auto_text(domain, qty),
        reply_markup=inline_keyboard([
            [("🔄 Ya, ganti ke Otomatis",
              "domain_auto:%s" % order_id, "success")],
            [("⏳ Tetap tunggu %s" % domain,
              "domain_keep:%s" % order_id, "primary")],
        ]))


def _send_po_domain_warning(chat_id, order_id, domain, qty):
    """Peringatan otomatis PO domain kering saat stok otomatis
    restock/melimpah (Sendy 16 Des 2026 malam)."""
    send_message(
        chat_id,
        # Masalah langsung di depan, langsung bertanya, singkat
        # (Sendy 17 Des 2026, preview disetujui).
        "⚠️ Domain %s masih kosong 😢\n\n"
        "🚀 Pindah ke Otomatis? Stok lagi melimpah, %s akun "
        "langsung dibuat sekarang ✨" % (domain, qty),
        reply_markup=inline_keyboard([
            [("🔄 Ganti ke Otomatis",
              "po_domain:auto:%s" % order_id, "success")],
            [("⏳ Tetap tunggu %s" % domain,
              "po_domain:keep:%s" % order_id, "primary")],
        ]))


def _maybe_warn_po_domain_restock(order, product, free_balance):
    """Kirim peringatan pindah Otomatis tepat saat stok otomatis
    kembali cukup (restock) sementara domain PO kering.

    Transisi cukup -> tidak cukup -> cukup memicu peringatan baru,
    jadi pembeli tidak menunggu siklus 24 jam. Selama stok otomatis
    terus cukup, pengingat berikutnya maks 1x/24 jam. Pembeli yang
    memilih tetap tunggu tidak diperingatkan lagi."""
    if not isinstance(order, dict) or order.get("domain_offer_declined"):
        return False
    # Perawatan 22 Des 2026 pagi (skenario d): quantity /
    # domain_offer_at korup dulu melempar ValueError dari sapuan
    # PO, PO otomatis di belakang PO domain kering ikut macet.
    qty = _safe_int(order.get("quantity"), 0)
    if qty <= 0:
        return False
    available = _domain_auto_available(
        product, order.get("domain"), qty, free_balance)
    fresh = find_order(load_orders(), order.get("order_id"))
    if not fresh or fresh.get("status") != "preorder_waiting":
        return False
    if not available:
        if fresh.get("domain_offer_auto_ready"):
            fresh["domain_offer_auto_ready"] = False
            save_one_order(fresh)
        return False
    now = int(time.time())
    offer_at = _safe_int(fresh.get("domain_offer_at"), 0)
    restock_transition = not fresh.get("domain_offer_auto_ready")
    if not restock_transition and now - offer_at < 86400:
        return False
    if restock_transition and offer_at and now - offer_at < 3600:
        # Baru saja diperingatkan manual/otomatis; tandai transisi
        # sudah terlihat supaya tidak dobel.
        fresh["domain_offer_auto_ready"] = True
        save_one_order(fresh)
        return False
    if not fresh.get("buyer_chat_id"):
        return False
    fresh["domain_offer_auto_ready"] = True
    fresh["domain_offer_at"] = now
    fresh["domain_offer_sent"] = True
    save_one_order(fresh)
    _send_po_domain_warning(fresh.get("buyer_chat_id"),
                            fresh.get("order_id"),
                            fresh.get("domain"), qty)
    log("peringatan PO domain kering terkirim order %s (domain %s, "
        "stok otomatis ready)" % (fresh["order_id"],
                                  fresh.get("domain")))
    return True


def _is_mm_out_of_stock(code, msg):
    """True kalau error MM berarti stok tidak cukup (Pengaman
    Maintenance, Sendy 6 Des 2026 01:57 WIB). Pengenalan
    case-insensitive: kode/pesan mengandung 'out_of_stock' (huruf
    apa pun — contoh varian huruf kecil dari MM: 'out_of_stock stok
    regular 1 hari tidak cukup (tersedia 9)'), ATAU 'product_unavailable'
    (9 Des 2026: VPS baru MM menolak create dengan
    'product_unavailable — produk regular 1 hari sedang tidak
    tersedia.' padahal katalog masih menampilkan stok 3949; produk
    tidak bisa dibuat saat itu, jadi diperlakukan sejajar stok habis:
    order berbayar jadi Pre-Order, bukan dikredit), ATAU pola
    'tersedia N' di pesan saat tidak ada kode non-stok yang dikenal.
    'tersedia N' pada insufficient_balance berarti saldo hanya cukup
    untuk N akun (bukan stok), jadi error itu TIDAK dihitung stok
    habis — dan api_error menyimpan kode di dalam stringnya, jadi
    kode non-stok dicek di seluruh gabungan kode+pesan, bukan hanya
    di kolom kode. Dipakai semua jalur yang memutuskan stok-habis vs
    gagal lain: konversi otomatis ke PO hanya untuk error ini, gagal
    lain tetap dikredit (aturan tanpa-retry)."""
    import re as _re
    s = "%s %s" % (code or "", msg or "")
    low = s.lower()
    if "out_of_stock" in low:
        return True
    if "product_unavailable" in low:
        return True
    if "domain tidak tersedia" in low:
        # Domain pilihan pembeli kering (20 Des 2026, glymel.my.id):
        # sejajar stok habis di domain itu, order kembali antre PO
        # dan pembeli ditawari pindah Otomatis, bukan retry diam
        # tanpa kabar sebagai error sementara.
        return True
    if ("insufficient_balance" in low or "invalid_api_key" in low
            or "no_api_key" in low or "still_processing" in low
            or _re.search(r"\bhttp_\d+", low)):
        return False
    return _re.search(r"tersedia\s*\d+", s, _re.IGNORECASE) is not None


def note_mm_out_of_stock(product_id, code, msg, tipe=None, catalog_stock=None):
    """Catat batas stok dari error MM (dipakai fulfill saat create gagal).
    Error yang menyebut SATU domain ('di kutleas.com tidak cukup')
    TIDAK dicatat: angka 'tersedia N'-nya hanya stok domain itu,
    bukan seluruh tipe. Mencatatnya sebagai batas tipe memblokir
    seluruh tipe padahal domain lain masih ready (6 Des 2026 17:25
    WIB: acak 1d = 6 dari kutleas.com, PO 20 akun tertahan >1 jam
    padahal xitmg.com/galrut.com ready; beres setelah batas dihapus
    manual 18:24 WIB dan kedua PO langsung done sebagai acak)."""
    if not _is_mm_out_of_stock(code, msg):
        return
    if "domain tidak tersedia" in ("%s %s" % (code or "", msg or "")).lower():
        # Kekurangan hanya di domain pilihan pembeli dan pesannya
        # tidak menyebut nama domain, jangan catat batas tipe 0
        # yang mengunci seluruh tipe.
        log("batas stok TIDAK dicatat: domain pilihan tidak tersedia "
            "(bukan seluruh tipe)")
        return
    # 9 Des 2026: product_unavailable TANPA angka 'tersedia N'
    # bukan bukti stok — katalog MM saat itu justru menampilkan
    # stok 3949, produknya hanya tidak bisa dibuat (VPS baru MM).
    # Jangan catat batas/ceiling palsu (0) yang mengunci tipe 12 jam
    # padahal MM mungkin pulih sebentar lagi; konversi ke PO saja
    # sudah melindungi pembeli tanpa mengunci gerbang. Kalau pesan
    # product_unavailable membawa angka 'tersedia N', angka itu bukti
    # nyata dan tetap dicatat seperti biasa di bawah.
    if ("product_unavailable" in ("%s %s" % (code or "", msg or "")).lower()
            and _parse_available_count(msg) is None):
        log("batas stok TIDAK dicatat: product_unavailable tanpa angka "
            "'tersedia N' (bukan bukti stok)")
        return
    dom = _mm_shortage_domain(msg)
    if dom:
        # 7 Des 2026 12:24 WIB (order -009): kekurangan di SATU domain
        # tetap dicatat — sebagai batas DOMAIN itu saja, bukan batas
        # tipe. Gerbang bayar menahan order yang mengunci domain itu;
        # pembeli domain otomatis dan domain lain tidak kena.
        # 7 Des 2026 13:03 WIB (order -012): cap berlaku untuk SEMUA
        # tipe di domain itu, karena 'tersedia N' adalah stok domain.
        log("batas stok TIDAK dicatat: kekurangan hanya di domain %s "
            "(bukan seluruh tipe)" % dom)
        _dom_n = _parse_available_count(msg)
        record_domain_cap(product_id, dom,
                          _dom_n if _dom_n is not None else 0)
        return
    n = _parse_available_count(msg)
    # Audit mendalam 7 Des 2026, #8: out_of_stock TANPA angka
    # ("tersedia N" tidak ada) sebelumnya tidak mempelajari apa-apa,
    # jadi gerbang terus menganggap stok ada dan pembeli berikutnya
    # bayar lalu gagal lagi. Catat batas 0 (tipe terkunci sampai
    # kedaluwarsa 12 jam / order berhasil) supaya gerbang menahan
    # pembeli berikut dan mengarahkan ke Pre-Order.
    record_stock_ceiling(product_id, n if n is not None else 0, tipe,
                         catalog_stock)


# True sampai putaran pertama stock sync selesai setelah bot nyala.
# Dipakai supaya restart/perbaikan bot tidak broadcast ke pembeli.
# Debounce broadcast restock (S1): maks 1x per 6 jam (Sendy 6 Des 2026
# 12:15 WIB: "Maksimal per 6 jam saja").
RESTOCK_BROADCAST_DEBOUNCE = 21600
_LAST_RESTOCK_BROADCAST_AT = [0]
# 11 Des 2026: restock yang ketahan debounce JANGAN hilang. Sebelumnya
# broadcast umum HANYA menyala pada putaran sync yang melihat transisi
# eff 0 -> >0 — kalau transisi itu jatuh di dalam jendela debounce 6 jam,
# pesannya dibuang dan tidak pernah dikirim ulang: stok yang sudah ready
# terus tidak menghasilkan transisi baru lagi. Bukti 10 Des 2026 23:08 WIB:
# restock terjadi tapi di-debounce (baru 5 jam 24 mnt sejak broadcast
# 17:43 WIB), sesudahnya stok ready terus tapi tidak ada broadcast lagi
# sampai pagi — pengguna tidak dapat kabar STOK READY. Karena itu ada
# flag pending: True berarti "stok sempat tidak ready sejak broadcast
# terakhir". Begitu stok ready lagi DAN debounce sudah lewat, broadcast
# tetap terkirim walau transisinya sudah lewat. Disimpan ke file supaya
# tahan restart, sama seperti timer debounce.
_PENDING_RESTOCK_BROADCAST = [False]
# Broadcast khusus Regular 1 Hari saat stok melimpah (Sendy 9 Des 2026
# 07:28 WIB: "kebanyakan pada beli 1 hari"). Ambang melimpah 20 = patokan
# "di bawah 20 berarti zonk" milik Sendy. Debounce sendiri 6 jam, timer
# terpisah dari broadcast umum supaya yang satu tidak menelan yang lain.
RESTOCK_1D_ABUNDANT_MIN = 300
RESTOCK_1D_BROADCAST_DEBOUNCE = 21600
# Patokan melimpah broadcast umum (Sendy 17 Des 2026): hanya kirim
# kalau stok efektif 1/3/7 Hari minimal 300/100/100, sama seperti
# broadcast manual. Stok ready tipis (15/14/14) tidak di-broadcast.
RESTOCK_GENERAL_MIN_EFF_STOCK = {
    "regular_1d": 300,
    "regular_3d": 100,
    "regular_7d": 100,
}
_LAST_RESTOCK_1D_BROADCAST_AT = [0]
# Pending khusus 1 Hari, logika sama seperti pending umum: True berarti
# stok 1 Hari sempat 0 sejak broadcast khusus terakhir. Bukti 10 Des 2026
# 17:04 WIB: transisi 1 Hari di-debounce lalu hilang begitu saja.
_PENDING_RESTOCK_1D = [False]
# State debounce broadcast restock disimpan ke file (perawatan
# 10 Des 2026 00:00 WIB): timer sebelumnya hanya di memori ([0]) dan
# reset ke 0 tiap restart bot — 9 Des 2026 broadcast restock terkirim
# 4x (00:06, 07:49, 12:41, 17:12), dua di antaranya berjarak < 6 jam
# karena restart 07:50-08:02, 12:49-13:26, dan 15:48 mengulang timer.
# Aturan Sendy 6 Des 2026 12:15 WIB (maks 1x per 6 jam) harus tetap
# berlaku walau bot restart: muat dari file saat nyala, simpan tiap
# kali broadcast terkirim. File rusak/hilang = belum pernah kirim (0).
RESTOCK_BROADCAST_STATE_FILE = os.path.join(
    BASE_DIR, "restock_broadcast_state.json")


def _load_restock_broadcast_state():
    st = _load_json(RESTOCK_BROADCAST_STATE_FILE, {})
    return st if isinstance(st, dict) else {}


def _save_restock_broadcast_state():
    _save_json(RESTOCK_BROADCAST_STATE_FILE, {
        "general": _LAST_RESTOCK_BROADCAST_AT[0],
        "one_day": _LAST_RESTOCK_1D_BROADCAST_AT[0],
        "pending_general": bool(_PENDING_RESTOCK_BROADCAST[0]),
        "pending_1d": bool(_PENDING_RESTOCK_1D[0]),
    })


def _init_restock_broadcast_timers():
    st = _load_restock_broadcast_state()
    for _key, _timer in (("general", _LAST_RESTOCK_BROADCAST_AT),
                         ("one_day", _LAST_RESTOCK_1D_BROADCAST_AT)):
        try:
            _timer[0] = int(st.get(_key) or 0)
        except (TypeError, ValueError):
            _timer[0] = 0
    # File state lama (sebelum 11 Des 2026) tidak punya flag pending:
    # default False supaya tidak ada broadcast dadakan dari state lama.
    _PENDING_RESTOCK_BROADCAST[0] = bool(st.get("pending_general"))
    _PENDING_RESTOCK_1D[0] = bool(st.get("pending_1d"))


_init_restock_broadcast_timers()

# Pantauan broadcast SATU KALI "Pre-Order selesai semua" (Sendy memilih
# versi 1 dan menyetujui pemasangan 13 Des 2026 16:07 WIB). Saat
# dipasang masih ada 8 preorder_waiting dan stok Regular tipis.
# Broadcast terkirim otomatis pada putaran sync stok begitu DUA syarat
# terpenuhi bersamaan: (1) tidak ada lagi order preorder_waiting sama
# sekali (Regular maupun GSuite Special), dan (2) stok Regular
# benar-benar ready menurut kriteria broadcast restock umum
# (_all_buyable di _sync_stock_once_inner: Regular 1/3/7 Hari semuanya
# bisa dibeli secara efektif; Hotmail bukan syarat). Ini kejadian
# sekali saja, BUKAN fitur berulang: sesudah terkirim, state "sent"
# di file ini mematikan pantauan permanen, termasuk sesudah restart.
# File state belum ada = pantauan terpasang/belum terkirim (keadaan
# saat kode ini pertama kali deploy); state ditulis SEBELUM broadcast
# diantrekan supaya restart di tengah pengiriman tidak mengulang.
PREORDER_DONE_BROADCAST_STATE_FILE = os.path.join(
    BASE_DIR, "preorder_done_broadcast_state.json")
# Syarat sisa stok efektif (disetujui Sendy 14 Des 2026): broadcast
# hanya terkirim kalau sesudah antrean Pre-Order kosong sisa stok
# masih cukup tebal, supaya broadcast tidak langsung menghabiskan
# stok dan membentuk antrean baru. Di bawah ambang ini broadcast
# ditahan, pantauan tetap jalan.
PREORDER_DONE_MIN_EFF_STOCK = {
    "regular_1d": 300,
    "regular_3d": 100,
    "regular_7d": 100,
}
# Teks persis yang disetujui Sendy 13 Des 2026 16:07 WIB (versi 1).
PREORDER_DONE_BROADCAST_TEXT = (
    "🎉 Pre-Order sudah selesai semua, stok Regular kembali ready ✨\n\n"
    "Terima kasih sudah sabar menunggu. Sekarang sudah bisa order "
    "langsung seperti biasa, mumpung stok lagi segar 🚀🍀")
PREORDER_DONE_BROADCAST_TEXT_EN = (
    "🎉 All Pre-Orders are done, Regular stock is back ✨\n\n"
    "Thank you for waiting patiently. You can order directly again "
    "as usual, while the stock is still fresh 🚀🍀")


def _preorder_done_broadcast_armed():
    """True selama broadcast satu kali ini belum terkirim. File state
    belum ada/kosong berarti terpasang; hanya state sent/armed=False
    yang mematikannya."""
    st = _load_json(PREORDER_DONE_BROADCAST_STATE_FILE, {})
    if not isinstance(st, dict):
        return True
    if st.get("sent"):
        return False
    if "armed" in st:
        return bool(st.get("armed"))
    return True


def broadcast_preorder_done():
    """Kirim broadcast satu kali Pre-Order selesai ke semua pengguna
    lewat broadcast_message (antrean latar + koneksi broadcast +
    varian Inggris per pengguna + log ok/gagal, sama seperti broadcast
    massal lain)."""
    return broadcast_message(PREORDER_DONE_BROADCAST_TEXT,
                             en_text=PREORDER_DONE_BROADCAST_TEXT_EN)


def _maybe_fire_preorder_done_broadcast(all_buyable, eff_stocks=None):
    """Periksa syarat broadcast satu kali pada putaran sync ini.
    Kembalikan True hanya kalau broadcast khusus ini diantrekan.
    Anti-dobel dengan broadcast restock umum: broadcast ini sudah
    mengabari stok ready, jadi timer debounce umum ditandai terkirim
    sekarang dan flag pending umum + khusus 1 Hari dibersihkan —
    persis seperti _fire_general_broadcast — sehingga putaran yang
    sama maupun putaran berikut tidak mengirim kabar ready kedua."""
    if not all_buyable:
        return False
    # Sisa stok efektif harus mencapai ambang minimum; stok ready
    # tapi tipis menahan broadcast, pantauan tetap terpasang.
    eff_stocks = eff_stocks or {}
    if any((eff_stocks.get(pid) or 0) < minimum
           for pid, minimum in PREORDER_DONE_MIN_EFF_STOCK.items()):
        return False
    if not _preorder_done_broadcast_armed():
        return False
    try:
        orders = load_orders()
    except Exception as e:
        log("broadcast preorder-selesai: baca order gagal %s" % e)
        return False
    if any(isinstance(o, dict) and o.get("status") == "preorder_waiting"
           for o in (orders or [])):
        return False
    # Antrekan job PERSISTEN dulu (audit mendalam 15 Des 2026): dulu
    # state sent disimpan sebelum enqueue in-memory, restart di
    # antaranya menghilangkan broadcast satu kali ini permanen.
    # Sekarang job tercatat di broadcast_queue.json sebelum state
    # ditandai; dedupe mencegah job kedua kalau state gagal simpan.
    enqueue_broadcast(
        "preorder-done", broadcast_preorder_done,
        job=("preorder-done",
             {"text": PREORDER_DONE_BROADCAST_TEXT,
              "en_text": PREORDER_DONE_BROADCAST_TEXT_EN},
             "preorder-done"))
    try:
        _save_json(PREORDER_DONE_BROADCAST_STATE_FILE, {
            "armed": False,
            "sent": True,
            "sent_at": int(time.time()),
        })
    except Exception as e:
        log("broadcast preorder-selesai: simpan state gagal %s "
            "(job persisten sudah antre, dedupe menjaga)" % e)
    _LAST_RESTOCK_BROADCAST_AT[0] = time.time()
    _PENDING_RESTOCK_BROADCAST[0] = False
    _PENDING_RESTOCK_1D[0] = False
    _save_restock_broadcast_state()
    log("broadcast preorder-selesai terkirim (satu kali, pantauan mati)")
    return True


# Teks broadcast khusus 1 Hari, disetujui Sendy persis 9 Des 2026 07:28 WIB.
RESTOCK_1D_ABUNDANT_TEXT = (
    "⚡🎉 GSuite 1 Hari RESTOCK MELIMPAH! 🎉⚡\n\n"
    "✨ Stok 1 Hari sudah kembali banyak!\n"
    "🔥 Yang paling laris, biasanya cepat habis!\n"
    "⏰ Siapa cepat, dia dapat!\n\n"
    "✅ Akun jadi otomatis dalam hitungan menit\n"
    "✅ Bayar QRIS\n\n"
    "👉 Ketik /start dan order sekarang 🚀🎊")
def restock_1d_abundant_text(now=None):
    """Teks broadcast khusus 1 Hari: rotasi 365 template (Sendy
    21 Des 2026), fallback teks lama kalau modul template hilang."""
    if STOCK_READY_1D_TEMPLATES:
        # _stock_template_day_index didefinisikan di bawah; dipanggil
        # saat runtime, bukan saat import.
        return STOCK_READY_1D_TEMPLATES[
            _stock_template_day_index(now)
            % len(STOCK_READY_1D_TEMPLATES)]
    return RESTOCK_1D_ABUNDANT_TEXT


# Debounce broadcast stok habis ke pembeli (Sendy 2 Des 2026):
# maks 1x per jam, timer terpisah dari timer broadcast restock.
STOCK_EMPTY_BROADCAST_DEBOUNCE = 3600
_LAST_STOCK_EMPTY_BROADCAST_AT = [0]
_FIRST_SYNC = True
# Retry saat restock hanya jalan kalau bot benar-benar jalan: main()
# menyalakan flag ini sebelum stock_sync_loop. Tes unit tidak
# menyalakannya, supaya menjalankan tes tidak pernah memicu retry
# sungguhan ke supplier.
_RESTOCK_CREDIT_ENABLED = [False]

# Nama produk untuk pesan habis ke pembeli (teks preview yang disetujui
# Sendy 2 Des 2026: Regular 1 Hari tampil sebagai "GSuite Regular").
STOCK_EMPTY_DISPLAY_NAMES = {
    "regular_1d": "GSuite Regular",
    "regular_3d": "GSuite Regular 3 Hari",
    "regular_7d": "GSuite Regular 7 Hari",
    "hotmail": "Hotmail/Outlook",
}
_TRACKED_STOCK_PRODUCTS = ("regular_1d", "regular_3d", "regular_7d", "hotmail")
# Produk yang menjadi syarat broadcast ready (Sendy 6 Des 2026 12:10 WIB:
# "Hotmail biarin kosong dulu modalnya gede untuk Hotmail") — Hotmail
# TIDAK lagi menghalangi notifikasi STOK READY; syaratnya hanya Regular
# 1/3/7 Hari semuanya bisa dibeli. _TRACKED_STOCK_PRODUCTS tetap dipakai
# untuk pemicu restock dan sapuan order gagal (Hotmail restock tetap
# menyapu order Hotmail yang gagal).
_BROADCAST_READY_PRODUCTS = ("regular_1d", "regular_3d", "regular_7d")


# Audit mendalam kedua 7 Des 2026, S-F: penjaga in-progress generik
# untuk sapuan. Dulu hanya PO sweep, restock-credit, dan pre-order
# yang punya — sapuan lain (poll Karuhun/iPaymu/2328/topup, kredit
# gagal, langganan, pengingat, sync stok) bisa tumpang tindih kalau
# satu putaran lebih lama dari intervalnya. Balik True kalau sapuan
# boleh jalan (kunci dipegang), False kalau putaran sebelumnya masih
# jalan (log-skip). Pemanggil WAJIB _sweep_release di finally.
_SWEEP_LOCKS = {}


def _sweep_try_acquire(name):
    _lk = _SWEEP_LOCKS.setdefault(name, threading.Lock())
    if not _lk.acquire(blocking=False):
        log("sapuan %s dilewati: putaran sebelumnya masih jalan" % name)
        return False
    return True


def _sweep_release(name):
    try:
        _SWEEP_LOCKS[name].release()
    except Exception:
        pass


def sync_stock_once():
    """Satu putaran sinkronisasi stok dari supplier.
    Bandingkan dengan snapshot terakhir, kabari admin kalau ada perubahan
    (restock, habis, bisa dibeli lagi, maintenance). Putaran pertama
    setelah bot nyala TIDAK broadcast ke pembeli: perubahan stok yang
    ketahuan saat itu dilaporkan ke admin saja, supaya restart/perbaikan
    bot tidak memicu broadcast "STOK GSUITE READY" ke semua pembeli
    (keputusan Sendy 29 Nov 2026). Restock beneran saat bot sedang jalan
    tetap di-broadcast seperti biasa.
    ATURAN BROADCAST BARU (Sendy 5 Des 2026 06:30 WIB, diubah 6 Des 2026
    12:10 WIB): TIDAK ADA lagi broadcast habis per produk; broadcast
    ready HANYA kalau Regular 1/3/7 Hari SEMUANYA sudah bisa dibeli lagi
    — kalau cuma satu-satu restock, DIAM saja. Hotmail TIDAK lagi jadi
    syarat (Sendy 6 Des 2026: modal Hotmail besar, biarin kosong dulu).
    Tawaran GXP di pesan stok habis tetap ada di kode (tidak dihapus),
    tapi pesan habis tidak lagi dikirim.
    Perbandingan pakai stok ASLI supplier (raw_stock), BUKAN stok yang
    sudah dibatasi saldo, supaya topup/order tidak memicu broadcast
    berkali-kali (Sendy 1 Des 2026).
    Perbaikan _FIRST_SYNC (Sendy 5 Des 2026): flag dibersihkan di
    finally supaya putaran pertama yang pulang lebih awal (katalog
    gagal dibaca / belum ada snapshot) tidak menelan broadcast
    putaran-putaran berikut selamanya."""
    global _FIRST_SYNC
    if not _sweep_try_acquire("sync_stock"):
        return
    _first = _FIRST_SYNC
    try:
        _sync_stock_once_inner(_first)
    finally:
        _FIRST_SYNC = False
        _sweep_release("sync_stock")


def _sync_stock_once_inner(_first):
    """Isi sync_stock_once (dipisah supaya _FIRST_SYNC bisa dibersihkan
    di finally walau putaran ini pulang lebih awal)."""
    # Refresh saldo DULU supaya stok yang ditampilkan sudah pakai saldo terbaru
    # (topup Sendy langsung tercermin, maks 3 menit).
    refresh_balance_snapshot()
    products = get_products(force=True)
    if not products:
        return
    # Peringatan saldo wajib (Sendy 4 Des 2026 01:48 WIB): saldo
    # reseller di bawah cadangan dompet -> kabari admin (throttle 1 jam).
    _check_wallet_reserve_warn()
    # Snapshot menyimpan DUA angka (audit 2 Des 2026, T24): "stock" =
    # stok ASLI supplier (raw, untuk pesan perubahan ke admin) dan
    # "eff_stock" = stok EFEKTIF yang bisa dibeli (dibatasi saldo).
    # Restock/broadcast didasarkan pada transisi stok EFEKTIF 0 -> >0:
    # supplier restock tapi saldo habis berarti pembeli tetap tidak bisa
    # beli — broadcast "STOK READY" saat itu menipu. Sebaliknya, topup
    # saldo saat stok supplier sudah ada juga adalah restock efektif.
    snap = {}
    for p in products:
        _pid = p.get("id")
        if not _pid:
            continue
        _eff = p.get("stock") or 0
        # Stok efektif yang bisa dibeli (review 4 Des 2026): di bawah
        # minimum order = tidak bisa dibeli = 0, supaya broadcast
        # ready dan sapuan restock bereaksi pada "bisa dibeli",
        # bukan pada angka mentah (efektif 9 padahal min 10 sempat
        # membuat 1 Hari tidak pernah di-broadcast habis maupun ready).
        _min = p.get("min_quantity") or {"hotmail": MIN_HOTMAIL_QTY,
                                         "gxp_gpy": MIN_GXP_QTY}.get(
                                             _pid, MIN_GSUITE_QTY)
        snap[_pid] = {"stock": p.get("raw_stock", p.get("stock")) or 0,
                      "eff_stock": _eff if _eff >= _min else 0,
                      "available": bool(p.get("available")),
                      "name": p.get("name") or _pid}
    prev = load_stock_snapshot()
    save_stock_snapshot(snap)
    # Anomali stok ke admin (Sendy 5 Des 2026): produk tampil Habis
    # padahal stok supplier besar — bukan broadcast ke pembeli, jadi
    # tidak kena aturan _FIRST_SYNC.
    _check_stock_anomaly(products)
    check_supplier_prices(products)
    if not prev:
        return
    changes = []
    restocked = False
    restocked_pids = []  # produk tracked yang baru restock (efektif 0 -> >0)
    for pid, cur in snap.items():
        old = prev.get(pid)
        if not old:
            continue
        name = cur["name"]
        # Pesan perubahan admin tetap pakai stok mentah (supplier).
        if (old.get("stock") or 0) == 0 and (cur.get("stock") or 0) > 0:
            changes.append("🎉 %s restock: %s akun tersedia." % (name, fmt_n(cur["stock"])))
        elif (old.get("stock") or 0) > 0 and (cur.get("stock") or 0) == 0:
            changes.append("⚠️ %s habis (stok 0)." % name)
        # Tapi flag restock (pemicu broadcast) pakai stok EFEKTIF (T24).
        if (old.get("eff_stock") or 0) == 0 and (cur.get("eff_stock") or 0) > 0:
            if pid in _TRACKED_STOCK_PRODUCTS:
                restocked = True
                if pid not in restocked_pids:
                    restocked_pids.append(pid)
        if not old.get("available") and cur.get("available"):
            changes.append("✅ %s bisa dibeli lagi." % name)
        elif old.get("available") and not cur.get("available"):
            changes.append("⛔ %s tidak tersedia (maintenance dari supplier)." % name)
    if changes and ADMIN_CHAT_ID:
        send_message(ADMIN_CHAT_ID, "📦 Perubahan Stok Supplier\n\n" + "\n".join(changes))
    # Kabari saya kalau ready (Sendy, 7 Des 2026): pembeli yang minta
    # dikabari produk tertentu langsung dikabari begitu produk itu
    # restock — tanpa menunggu ketiga Regular ready dan tanpa debounce
    # broadcast (ini kabar yang mereka minta sendiri, bukan broadcast).
    # Sengaja tidak kena aturan _FIRST_SYNC: yang daftar tunggu memang
    # menunggu kabar ini, dan stoknya memang sudah ready.
    _po_waiting_pids = _po_broadcast_blocking_pids()
    for _pid in restocked_pids:
        # Antrean Pre-Order didahulukan (14 Des 2026): jangan undang
        # pembeli baru selama antrean lama belum terpenuhi.
        if _pid in PO_REGULAR_PRODUCTS and _pid not in _po_waiting_pids:
            watchlist_notify_ready(
                _pid, (snap.get(_pid) or {}).get("name") or _pid)
    # Broadcast ready HANYA kalau Regular 1/3/7 Hari semuanya sudah bisa
    # dibeli lagi (Sendy 5 Des 2026 06:30 WIB, Hotmail dikeluarkan
    # 6 Des 2026 12:10 WIB): restock satu-satu = diam saja. Syarat: ada
    # transisi restock di putaran ini (restocked) DAN sesudah putaran ini
    # ketiga Regular eff_stock-nya > 0. Hotmail kosong tidak menghalangi.
    # 11 Des 2026: ditambah jalur pending — kalau transisi restock jatuh
    # di dalam jendela debounce, kabarnya tidak hilang melainkan dikirim
    # begitu debounce lewat dan stok masih ready (lihat _PENDING_...).
    _stock_melimpah = all(
        ((snap.get(pid) or {}).get("eff_stock") or 0)
        >= RESTOCK_GENERAL_MIN_EFF_STOCK.get(pid, 1)
        for pid in _BROADCAST_READY_PRODUCTS)
    _all_buyable = _stock_melimpah
    # Stok ready tapi antrean Pre-Order masih menunggu: itu bukan
    # ready untuk pembeli baru, broadcast ready ditahan (pending
    # yang sudah tercatat dari masa stok tipis tetap terkirim
    # setelah antrean kosong).
    if _po_waiting_pids & set(_BROADCAST_READY_PRODUCTS):
        _all_buyable = False
    # Broadcast satu kali Pre-Order selesai (13 Des 2026): diperiksa
    # pada putaran sync yang sama, tanpa polling supplier baru. Kalau
    # terkirim, broadcast restock umum + khusus 1 Hari putaran ini
    # dilewati (timer/pending-nya sudah ditandai di dalam fungsi itu)
    # supaya tidak ada dua kabar ready beruntun.
    _preorder_done_fired = _maybe_fire_preorder_done_broadcast(
        _all_buyable,
        {pid: ((snap.get(pid) or {}).get("eff_stock") or 0)
         for pid in PREORDER_DONE_MIN_EFF_STOCK})

    def _fire_general_broadcast():
        all_names = [
            STOCK_EMPTY_DISPLAY_NAMES.get(pid) or snap[pid]["name"]
            for pid in _BROADCAST_READY_PRODUCTS if pid in snap]
        # Job persisten diantrekan SEBELUM timer/pending ditandai
        # (15 Des 2026): restart sesudah ini melanjutkan job, bukan
        # menghilangkan kabar ready dan menekannya 6 jam.
        _text, _en_text = _stock_ready_broadcast_texts(products, all_names)
        enqueue_broadcast(
            "restock", lambda: broadcast_stock_ready(products, all_names),
            job=("restock", {"text": _text, "en_text": _en_text},
                 "restock"))
        _now = time.time()
        _LAST_RESTOCK_BROADCAST_AT[0] = _now
        _PENDING_RESTOCK_BROADCAST[0] = False
        # Broadcast umum sudah mengabari 1 Hari ready, jadi kabar khusus
        # 1 Hari yang tertunda tidak perlu dikirim dobel sesudah ini.
        _PENDING_RESTOCK_1D[0] = False
        _save_restock_broadcast_state()
        return True

    # Broadcast khusus yang baru terkirim dihitung sebagai kabar ready
    # putaran ini: broadcast umum/1 Hari tidak ikut jalan.
    _general_fired = _preorder_done_fired
    # Stok sempat tidak melimpah sejak broadcast terakhir: tandai
    # pending supaya kabar restock tidak hilang walau transisinya
    # nanti ketahan debounce atau terlewat karena restart. Antrean
    # PO semata TIDAK menandai pending baru (analisa 20 Des 2026):
    # stok terus melimpah tapi PO singkat 05:07-05:36 WIB menandai
    # pending lagi sesudah broadcast 04:07, sehingga broadcast
    # restock akan berulang tiap 6 jam tanpa restock baru selama
    # sesekali ada PO. Pending lama dari masa stok tipis tidak
    # dibersihkan di sini, tetap terkirim sesudah antrean bersih.
    if not _stock_melimpah and not _PENDING_RESTOCK_BROADCAST[0]:
        _PENDING_RESTOCK_BROADCAST[0] = True
        _save_restock_broadcast_state()
    # Transisi restock yang terlihat di first sync sesudah restart: jangan
    # broadcast langsung (aturan 29 Nov 2026), tapi tandai pending supaya
    # putaran berikut tetap mengabari — kalau tidak, restock yang terjadi
    # tepat saat bot restart hilang begitu saja seperti kasus debounce.
    if (restocked and _all_buyable and _first
            and not _preorder_done_fired
            and not _PENDING_RESTOCK_BROADCAST[0]):
        _PENDING_RESTOCK_BROADCAST[0] = True
        _save_restock_broadcast_state()
    if restocked and _all_buyable and not _first and not _general_fired:
        # Debounce broadcast restock (audit 2 Des 2026, S1): maks 1x per
        # 6 jam (Sendy 6 Des 2026 12:15 WIB). Stok MM berfluktuasi
        # (0 -> restock -> 0) dan tanpa debounce pembeli dibanjiri
        # broadcast. Broadcast otomatis tidak menunggu preview Sendy
        # (restock sering terjadi saat dia tidur); debounce + kirim
        # bertahap (0,05 detik/pesan di broadcast_message) adalah
        # pengaman yang disetujui remediasi.
        _now = time.time()
        if _now - _LAST_RESTOCK_BROADCAST_AT[0] >= RESTOCK_BROADCAST_DEBOUNCE:
            _general_fired = _fire_general_broadcast()
        else:
            log("restock broadcast di-debounce (terakhir %ss lalu)"
                % int(_now - _LAST_RESTOCK_BROADCAST_AT[0]))
            # Restock yang ketahan debounce dicatat sebagai pending,
            # bukan dibuang (10 Des 2026 23:08 WIB: restock di-debounce
            # lalu hilang, pengguna tidak dapat kabar sampai pagi).
            if not _PENDING_RESTOCK_BROADCAST[0]:
                _PENDING_RESTOCK_BROADCAST[0] = True
                _save_restock_broadcast_state()
    # Kabar restock yang tertunda: stok sudah ready lagi dan debounce
    # sudah lewat, tapi putaran ini tidak melihat transisi baru — dulu
    # kondisi ini diam selamanya. Tetap maks 1x per 6 jam dan tidak di
    # first sync, supaya restart tidak memicu broadcast dadakan.
    if (not _general_fired and _all_buyable
            and _PENDING_RESTOCK_BROADCAST[0] and not _first
            and time.time() - _LAST_RESTOCK_BROADCAST_AT[0]
            >= RESTOCK_BROADCAST_DEBOUNCE):
        _general_fired = _fire_general_broadcast()
        log("restock broadcast tertunda terkirim")
    # Broadcast khusus Regular 1 Hari saat stok melimpah (Sendy 9 Des 2026
    # 07:28 WIB: kebanyakan pembeli beli 1 Hari). Hanya pada transisi
    # stok efektif 0 -> >= 20 dalam putaran ini, hanya kalau broadcast
    # umum TIDAK ikut jalan di putaran yang sama (supaya tidak dobel),
    # debounce sendiri 6 jam, dan tidak di first sync.
    _old_1d = (prev.get("regular_1d") or {}).get("eff_stock") or 0
    _new_1d = (snap.get("regular_1d") or {}).get("eff_stock") or 0
    # 1 Hari sempat 0 sejak broadcast khusus terakhir: tandai pending.
    if _new_1d == 0 and not _PENDING_RESTOCK_1D[0]:
        _PENDING_RESTOCK_1D[0] = True
        _save_restock_broadcast_state()
    # Transisi melimpah yang terlihat di first sync: sama seperti umum,
    # jangan kirim langsung, tapi tandai pending untuk putaran berikut.
    if (_old_1d == 0 and _new_1d >= RESTOCK_1D_ABUNDANT_MIN and _first
            and not _preorder_done_fired
            and not _PENDING_RESTOCK_1D[0]):
        _PENDING_RESTOCK_1D[0] = True
        _save_restock_broadcast_state()
    if (_old_1d == 0 and _new_1d >= RESTOCK_1D_ABUNDANT_MIN
            and "regular_1d" not in _po_waiting_pids
            and not _first and not _general_fired):
        _now = time.time()
        if _now - _LAST_RESTOCK_1D_BROADCAST_AT[0] >= RESTOCK_1D_BROADCAST_DEBOUNCE:
            enqueue_broadcast(
                "restock-1d", broadcast_restock_1d,
                job=("restock-1d",
                     {"text": restock_1d_abundant_text(),
                      "en_text": RESTOCK_1D_ABUNDANT_TEXT_EN},
                     "restock-1d"))
            _LAST_RESTOCK_1D_BROADCAST_AT[0] = _now
            _PENDING_RESTOCK_1D[0] = False
            _save_restock_broadcast_state()
        else:
            log("broadcast khusus 1 Hari di-debounce (terakhir %ss lalu)"
                % int(_now - _LAST_RESTOCK_1D_BROADCAST_AT[0]))
            # Sama seperti broadcast umum: yang ketahan debounce dicatat
            # pending, bukan dibuang (10 Des 2026 17:04 WIB).
            if not _PENDING_RESTOCK_1D[0]:
                _PENDING_RESTOCK_1D[0] = True
                _save_restock_broadcast_state()
    elif (_new_1d >= RESTOCK_1D_ABUNDANT_MIN
            and "regular_1d" not in _po_waiting_pids
            and _PENDING_RESTOCK_1D[0] and not _first and not _general_fired
            and time.time() - _LAST_RESTOCK_1D_BROADCAST_AT[0]
            >= RESTOCK_1D_BROADCAST_DEBOUNCE):
        # Kabar khusus 1 Hari yang tertunda: stok 1 Hari masih melimpah
        # dan debounce sudah lewat, tapi putaran ini tidak melihat
        # transisi baru.
        enqueue_broadcast(
            "restock-1d", broadcast_restock_1d,
            job=("restock-1d",
                 {"text": restock_1d_abundant_text(),
                  "en_text": RESTOCK_1D_ABUNDANT_TEXT_EN},
                 "restock-1d"))
        _LAST_RESTOCK_1D_BROADCAST_AT[0] = time.time()
        _PENDING_RESTOCK_1D[0] = False
        _save_restock_broadcast_state()
        log("broadcast khusus 1 Hari tertunda terkirim")
    if restocked_pids:
        # Sapuan order gagal saat restock (Sendy 2 Des 2026 23:09:
        # tidak ada retry lagi): order gagal berbayar langsung
        # dikredit ke dompet begitu terdeteksi. Sekali per episode
        # restock (transisi 0 -> >0 ini saja); putaran sync berikut
        # tidak memicu lagi karena snapshot sudah menyimpan stok baru.
        # Dijalankan di thread sendiri supaya sync stok tidak tertahan
        # panggilan MM (satu sapuan bisa polling sampai ~5 menit).
        # Sengaja TIDAK dicek _FIRST_SYNC: sapuan adalah penyelesaian
        # order berbayar, bukan broadcast — kalau bot restart tepat
        # saat stok balik, order yang menunggu tetap harus diselesaikan.
        _dispatch_restock_credit(restocked_pids)


# Anomali stok ke admin (Sendy 5 Des 2026): produk tampil Habis
# padahal stok supplier besar — biasanya batas belajar yang mengunci.
# Throttle 1 jam per produk supaya sync tiap 3 menit tidak spam admin.
_STOCK_ANOMALY_ALERT_AT = {}
STOCK_ANOMALY_ALERT_COOLDOWN = 3600


def _check_stock_anomaly(products):
    """Kabari admin kalau satu produk tracked tampil Habis padahal stok
    supplier (raw) di atas minimum order dan saldo cukup untuk minimum
    order — berarti batas belajar yang mengunci, bukan stok beneran
    habis. Habis karena saldo kecil atau katalog kecil BUKAN anomali.
    DIMATIKAN (Sendy, 6 Des 2026 03:30 WIB): notifikasinya mengganggu
    dan tidak jelas, dan Pengaman Maintenance ala bot MM (blokir bayar
    + popup + Pre-Order, live sejak 02:41 WIB) sudah menjaga pembeli
    dari stok yang tidak ada — anomali ini tidak menambah apa-apa."""
    return
    if not ADMIN_CHAT_ID:
        return
    try:
        balance = load_balance_snapshot()
    except Exception:
        balance = None
    for pid in _TRACKED_STOCK_PRODUCTS:
        p = find_product(products, pid)
        if not p or not p.get("available"):
            continue
        raw = p.get("raw_stock") or 0
        min_qty = {"hotmail": MIN_HOTMAIL_QTY}.get(pid, MIN_GSUITE_QTY)
        if raw < min_qty:
            continue
        if balance is not None:
            modal = p.get("price_per_account") or 0
            if modal and balance // modal < min_qty:
                continue  # habis karena saldo, bukan anomali
        try:
            eff = effective_stock(p, balance)
        except Exception:
            continue
        if eff >= min_qty:
            continue
        now = time.time()
        if now - _STOCK_ANOMALY_ALERT_AT.get(pid, 0) < STOCK_ANOMALY_ALERT_COOLDOWN:
            continue
        _STOCK_ANOMALY_ALERT_AT[pid] = now
        ceiling = get_stock_ceiling(pid)
        send_message(ADMIN_CHAT_ID,
                     "⚠️ ANOMALI STOK: %s tampil Habis padahal stok supplier %s akun "
                     "(batas belajar %s). Cek stock_ceiling.json — batas kedaluwarsa 12 jam." % (
                         p.get("name") or pid, fmt_n(raw),
                         ("maks %s" % fmt_n(ceiling)) if ceiling is not None else "tidak ada"))


# Audit mendalam 7 Des 2026, S9: sapuan kredit saat restock hanya
# boleh jalan satu thread dalam satu waktu — dua sapuan bersamaan
# (restock + loop kredit) bisa memproses PO yang sama dan mengkredit
# dobel / memenuhi dobel.
_RESTOCK_CREDIT_IN_PROGRESS = [False]
_RESTOCK_CREDIT_LOCK = threading.Lock()


def _restock_credit_runner(pids):
    try:
        credit_failed_orders_on_restock(pids)
    finally:
        with _RESTOCK_CREDIT_LOCK:
            _RESTOCK_CREDIT_IN_PROGRESS[0] = False


def _dispatch_restock_credit(restocked_pids):
    """Antrekan sapuan order gagal saat restock ke thread sendiri
    (daemon). Dulu retry; kini sapuan kredit (Sendy 2 Des 2026 23:09:
    tidak ada retry lagi). Hanya jalan kalau bot benar-benar jalan
    (_RESTOCK_CREDIT_ENABLED dinyalakan main()); tes unit yang tidak
    menyalakannya tidak akan memicu sapuan sungguhan ke supplier."""
    if not _RESTOCK_CREDIT_ENABLED[0]:
        return
    with _RESTOCK_CREDIT_LOCK:
        if _RESTOCK_CREDIT_IN_PROGRESS[0]:
            log("dispatch restock credit dilewati: sapuan sebelumnya masih jalan")
            return
        _RESTOCK_CREDIT_IN_PROGRESS[0] = True
    try:
        threading.Thread(target=_restock_credit_runner,
                         args=(list(restocked_pids),), daemon=True,
                         name="restock-credit").start()
    except Exception as e:
        with _RESTOCK_CREDIT_LOCK:
            _RESTOCK_CREDIT_IN_PROGRESS[0] = False
        log("dispatch restock credit gagal: %s" % e)


def _stock_template_day_index(now=None):
    """Nomor template stok hari ini (0-based): hari ke-n dalam setahun
    (WIB), 1 Jan = 0, membungkus 365 -> 1 (31 Des di tahun kabisat,
    hari ke-366, pakai template 1 lagi)."""
    now = int(time.time()) if now is None else int(now)
    doy = time.gmtime(now + WIB_OFFSET).tm_yday
    return (doy - 1) % 365


def _join_stock_names(names):
    """Gabung nama produk untuk pesan stok: kalau ketiga varian Regular
    ada semua, disebut spesifik 'GSuite Regular 1, 3, dan 7 Hari'
    (Sendy 17 Des 2026 sore, preview disetujui; sebelumnya diringkas
    jadi 'GSuite Regular' saja dan pembeli tidak tahu varian mana
    yang ready); dua nama pakai 'dan', tiga atau lebih pakai koma +
    'dan'. Kosong -> ''."""
    names = [n for n in (names or []) if n]
    if not names:
        return ""
    regular_all = {"GSuite Regular", "GSuite Regular 3 Hari",
                   "GSuite Regular 7 Hari"}
    if regular_all <= set(names):
        names = ["GSuite Regular 1, 3, dan 7 Hari"] + [
            n for n in names if n not in regular_all]
    if len(names) == 1:
        return names[0]
    if len(names) == 2:
        return "%s dan %s" % (names[0], names[1])
    return "%s, dan %s" % (", ".join(names[:-1]), names[-1])


# Penutup meriah broadcast ready (Sendy 9 Des 2026 07:28 WIB: "lebih
# meriah dengan emoji") — dirotasi per hari seperti template, tanpa harga
# dan tanpa angka stok.
STOCK_READY_FESTIVE_CLOSERS = [
    "🎉🎊 Buruan, siapa cepat dia dapat! 🎊🎉",
    "✨🎉 Gas sekarang, jangan sampai kehabisan! 🎉✨",
    "🎊🔥 Stok sudah ready, langsung gas! 🔥🎊",
    "🥳✨ Yeay, stok balik! Siapa cepat dia dapat! ✨🥳",
    "🎉🚀 Langsung order, jangan ditunda! 🚀🎉",
]


def format_stock_ready_broadcast(products, ready_names=None, now=None):
    """Teks broadcast 'STOK GSUITE READY' (Sendy 4 Des 2026): template
    hari ini dari 365 template ready, {produk} diisi nama produk yang
    baru restock. Tanpa angka stok dan tanpa harga (kata Sendy, tidak
    perlu terfokus pada jumlah dan nilai stok). Penutup meriah dirotasi
    (Sendy 9 Des 2026 07:28 WIB). Kalau nama produk tidak dikasih atau
    template tidak ada, pakai format lama (gabungan Regular 1 Hari +
    Hotmail dengan harga jual). No renewal promise: the MM reseller
    portal has no renewal feature."""
    joined = _join_stock_names(ready_names)
    if (joined and STOCK_READY_137_TEMPLATES
            and "1, 3, dan 7" in joined):
        return STOCK_READY_137_TEMPLATES[
            _stock_template_day_index(now)
            % len(STOCK_READY_137_TEMPLATES)]
    if joined and STOCK_READY_TEMPLATES:
        tpl = STOCK_READY_TEMPLATES[
            _stock_template_day_index(now) % len(STOCK_READY_TEMPLATES)]
        closer = STOCK_READY_FESTIVE_CLOSERS[
            _stock_template_day_index(now)
            % len(STOCK_READY_FESTIVE_CLOSERS)]
        return tpl.replace("{produk}", joined) + "\n\n" + closer
    reg1 = find_product(products, "regular_1d")
    hot = find_product(products, "hotmail")
    domains = get_domains()
    dom_list = (domains.get("by_product") or {}).get("regular_1d") or domains.get("domains") or []
    reg1_stock = (reg1 or {}).get("stock") or 0
    hot_stock = (hot or {}).get("stock") or 0
    lines = ["🔥 STOK GSUITE READY! 🔥",
             "",
             "📦 Regular 1 Hari — %s+ akun" % fmt_n(reg1_stock),
             "💵 %s/akun" % rp(tier_sell_price("regular_1d")),
             ""]
    if dom_list:
        lines.append("🌐 Domain Regular tersedia:")
        lines.append("• " + ", ".join(dom_list[:6]))
        lines.append("• 1H — %s+ stok (gabungan)" % fmt_n(reg1_stock))
        lines.append("")
    lines += ["📧 Hotmail/Outlook — %s+ akun" % fmt_n(hot_stock),
              "💵 mulai %s/akun (min. 200)" % rp(tier_sell_price("hotmail")),
              "",
              "✅ Akun jadi otomatis dalam hitungan menit",
              "✅ Bayar QRIS",
              "",
              "👉 Ketik /start dan order sekarang 🚀"]
    return "\n".join(lines)


# Varian Inggris broadcast (mode EN, Sendy 11 Des 2026): template ID
# ada 365/30, tidak diterjemahkan satu-satu; penerima EN menerima
# versi Inggris setara bergaya sama, dirotasi per hari.
STOCK_READY_TEMPLATES_EN = [
    "🔥 GSUITE STOCK IS BACK! 🔥\n\n✨ {produk} is available again!\n✅ Accounts are created automatically within minutes\n✅ Pay with QRIS\n\n👉 Type /start and order now 🚀",
    "🎉 Great news! {produk} stock is ready again 🎉\n\n⚡ Fast automatic process, accounts delivered right here.\n👉 Type /start to order before it runs out!",
    "✨ {produk} is back in stock! ✨\n\n🔥 Usually sells out fast, don't miss it.\n👉 Type /start and grab yours now 🚀",
]
STOCK_EMPTY_TEMPLATES_EN = [
    "❌ OUT OF STOCK\n\n{produk} stock is currently out, orders are not available yet.\n\nThe bot will let you know once stock is ready. Thank you! 🙏",
]
MORNING_TEMPLATES_EN = [
    "🌅 Good morning! ☀️\n\nOur bot is ready to serve you today. GSuite Regular, GSuite Special, and Hotmail accounts are available, processed automatically within minutes ⚡\n\n👉 Type /start to order. Have a great day! 😊",
    "☀️ Good morning! ✨\n\nStart your day with fresh GSuite accounts from our bot, fast and automatic 🚀\n\n👉 Type /start to see today's stock.",
    "🌞 Morning! 🎉\n\nNeed GSuite accounts today? Our bot is open and ready, order anytime and accounts are delivered automatically ⚡\n\n👉 Type /start to order.",
]
RESTOCK_1D_ABUNDANT_TEXT_EN = (
    "⚡🎉 GSuite 1 Day RESTOCKED IN ABUNDANCE! 🎉⚡\n\n"
    "✨ 1 Day stock is back in large quantity!\n"
    "🔥 Our best seller, usually sells out fast!\n"
    "⏰ First come, first served!\n\n"
    "✅ Accounts are created automatically within minutes\n"
    "✅ Pay with QRIS\n\n"
    "👉 Type /start and order now 🚀🎊")


def _en_stock_names(names):
    """Nama produk untuk broadcast EN: pakai gabungan ID lalu
    terjemahkan frasanya (Regular 1 Hari -> Regular 1 Day, dan -> and)."""
    joined = _join_stock_names(names)
    return translate_text_en(joined.replace(" dan ", " and "))


# Antrean broadcast massal (12 Des 2026): SEMUA broadcast massal
# (restock umum, khusus 1 Hari, pagi, manual admin, voting) jalan
# serial di SATU thread latar lewat antrean ini. Handler/polling
# tidak pernah menunggu broadcast selesai, dan dua broadcast tidak
# pernah jalan paralel membanjiri API Telegram. Broadcast berikutnya
# yang datang selagi satu jalan akan antre, bukan dibuang.
_BROADCAST_QUEUE = queue.Queue()
_BROADCAST_WORKER_STARTED = [False]
_BROADCAST_WORKER_LOCK = threading.Lock()


def _load_broadcast_queue():
    jobs = _load_json_with_backup(BROADCAST_QUEUE_FILE, [])
    return jobs if isinstance(jobs, list) else []


def _save_broadcast_queue(jobs):
    _save_json(BROADCAST_QUEUE_FILE, jobs)


def _broadcast_job_update(job_id, **fields):
    """Perbarui satu job antrean broadcast persisten di bawah lock."""
    with DATA_LOCK:
        jobs = _load_broadcast_queue()
        for job in jobs:
            if job.get("id") == job_id:
                job.update(fields)
                _save_broadcast_queue(jobs)
                return job
    return None


def _broadcast_job_remove(job_id):
    with DATA_LOCK:
        jobs = [j for j in _load_broadcast_queue()
                if j.get("id") != job_id]
        _save_broadcast_queue(jobs)


def _broadcast_job_mark_sent(job_id, chat_id):
    """Catat satu penerima selesai untuk job ini (persisten, tiap
    penerima): crash sesudah ini tidak mengirimi dia lagi."""
    with DATA_LOCK:
        jobs = _load_broadcast_queue()
        for job in jobs:
            if job.get("id") == job_id:
                sent = job.setdefault("sent_to", [])
                if str(chat_id) not in sent:
                    sent.append(str(chat_id))
                    _save_broadcast_queue(jobs)
                return


def _run_broadcast_job(job_id):
    """Jalankan satu job broadcast persisten. Job dihapus dari file
    hanya sesudah selesai; error menaikkan attempts dan job dicoba
    lagi (maks 3x) dengan progres penerima yang sudah tersimpan."""
    jobs = _load_broadcast_queue()
    job = next((j for j in jobs if j.get("id") == job_id), None)
    if not job:
        return
    label = job.get("label") or job.get("kind") or "broadcast"
    kind = job.get("kind")
    payload = job.get("payload") or {}
    # Kabar stok ready yang antre terlalu lama (restart panjang)
    # bisa menipu pembeli: buang job restock berumur >1 jam, dan
    # kalau antrean Pre-Order berbayar sudah terbentuk lagi, tahan
    # kabarnya sebagai pending seperti aturan biasa.
    if kind in ("restock", "restock-1d"):
        if time.time() - int(job.get("created_at") or 0) > 3600:
            log("broadcast %s dibuang: antre lebih dari 1 jam, "
                "kabar stok sudah basi" % label)
            _broadcast_job_remove(job_id)
            return
        _ahead = _po_broadcast_blocking_pids()
        if (kind == "restock" and _ahead & set(_BROADCAST_READY_PRODUCTS)) or \
                (kind == "restock-1d" and "regular_1d" in _ahead):
            if kind == "restock":
                _PENDING_RESTOCK_BROADCAST[0] = True
            else:
                _PENDING_RESTOCK_1D[0] = True
            _save_restock_broadcast_state()
            log("broadcast %s ditahan: antrean Pre-Order terbentuk "
                "lagi, kembali pending" % label)
            _broadcast_job_remove(job_id)
            return
    _broadcast_job_update(job_id, status="sending",
                          started_at=int(time.time()))
    try:
        if kind in ("restock", "restock-1d", "preorder-done", "text"):
            broadcast_message(payload.get("text") or "",
                              reply_markup=payload.get("reply_markup"),
                              en_text=payload.get("en_text"),
                              _job_id=job_id)
        elif kind == "manual":
            ok, fail = broadcast_message(payload.get("text") or "",
                                         _job_id=job_id)
            if payload.get("admin_chat_id"):
                send_message(payload["admin_chat_id"],
                             "📣 Broadcast terkirim ke %s pengguna, "
                             "gagal %s." % (ok, fail))
        elif kind == "voting":
            data = _load_votes()
            poll = _vote_find_poll(payload.get("poll_id"), data)
            if poll is None:
                log("broadcast voting: poll %s tidak ketemu, job dibuang"
                    % payload.get("poll_id"))
            else:
                ok, fail = broadcast_message(
                    vote_message_text(poll),
                    reply_markup=vote_keyboard(poll), _job_id=job_id)
                with DATA_LOCK:
                    data = _load_votes()
                    saved = _vote_find_poll(payload.get("poll_id"), data)
                    if saved is not None:
                        saved["sent_ok"] = ok
                        saved["sent_fail"] = fail
                        _save_votes(data)
                if payload.get("admin_chat_id"):
                    send_message(payload["admin_chat_id"],
                                 "🗳 Voting terkirim ke %s pengguna, "
                                 "gagal %s.\nLihat hasil di /admin → "
                                 "📊 Hasil Voting." % (ok, fail))
                log("voting %s terkirim: ok %s, gagal %s"
                    % (payload.get("poll_id"), ok, fail))
        elif kind == "pagi":
            send_morning_broadcast(_job_id=job_id)
        else:
            log("broadcast job %s kind tidak dikenal %r, dibuang"
                % (job_id, kind))
    except Exception as e:
        attempts = int(job.get("attempts") or 0) + 1
        log("broadcast %s error %s (percobaan %s)" % (label, e, attempts))
        if attempts >= 3:
            _broadcast_job_remove(job_id)
            if ADMIN_CHAT_ID:
                send_message(ADMIN_CHAT_ID,
                             "⚠️ Broadcast %s gagal 3x dan dibuang dari "
                             "antrean. Cek log bot." % label)
        else:
            _broadcast_job_update(job_id, status="queued",
                                  attempts=attempts)
            _timer = threading.Timer(
                60, lambda: _BROADCAST_QUEUE.put(("__job__", job_id)))
            _timer.daemon = True
            _timer.start()
        return
    _broadcast_job_remove(job_id)


def _broadcast_worker():
    while True:
        label, fn = _BROADCAST_QUEUE.get()
        try:
            if label == "__job__":
                _run_broadcast_job(fn)
            else:
                fn()
        except Exception as e:
            log("broadcast %s error %s" % (label, e))
        finally:
            _BROADCAST_QUEUE.task_done()


def _start_broadcast_worker():
    with _BROADCAST_WORKER_LOCK:
        if not _BROADCAST_WORKER_STARTED[0]:
            threading.Thread(target=_broadcast_worker, daemon=True,
                             name="broadcast-worker").start()
            _BROADCAST_WORKER_STARTED[0] = True


def enqueue_broadcast(label, fn=None, job=None):
    """Antrekan satu broadcast massal ke thread latar serial.
    Kembalikan True.

    Audit mendalam 15 Des 2026, antrean broadcast persisten: pemanggil
    yang memberi job=(kind, payload, dedupe_key) mendapat antrean
    PERSISTEN — job ditulis ke broadcast_queue.json sebelum fungsi
    ini kembali, progres per penerima dicatat, dan restart/crash
    melanjutkannya dari penerima berikutnya (lihat
    _recover_broadcast_queue). Dedupe_key yang sama dengan job aktif
    tidak membuat job kedua. fn dipertahankan sebagai jalur lama
    (tes yang men-stub enqueue_broadcast menjalankan fn sinkron);
    di produksi job yang dijalankan, bukan fn."""
    if job is not None:
        kind, payload, dedupe_key = job
        with DATA_LOCK:
            jobs = _load_broadcast_queue()
            if dedupe_key:
                for existing in jobs:
                    if existing.get("dedupe_key") == dedupe_key:
                        log("broadcast %s sudah antre (job %s), "
                            "tidak dobel" % (label, existing.get("id")))
                        _start_broadcast_worker()
                        return True
            job_id = "BC-%s-%s" % (int(time.time()),
                                   secrets.token_hex(3))
            jobs.append({"id": job_id, "label": label, "kind": kind,
                         "payload": payload, "dedupe_key": dedupe_key,
                         "status": "queued",
                         "created_at": int(time.time()),
                         "attempts": 0, "sent_to": []})
            _save_broadcast_queue(jobs)
        _start_broadcast_worker()
        _BROADCAST_QUEUE.put(("__job__", job_id))
        return True
    _start_broadcast_worker()
    _BROADCAST_QUEUE.put((label, fn))
    return True


def _recover_broadcast_queue():
    """Pulihkan job broadcast persisten sesudah restart: semua job
    queued/sending di file diantrekan lagi ke worker, penerima yang
    sudah tercatat terkirim dilewati broadcast_message. Dipanggil
    main() saat bot nyala."""
    try:
        jobs = _load_broadcast_queue()
    except Exception as e:
        log("pulihkan antrean broadcast gagal: %s" % e)
        return 0
    if not jobs:
        return 0
    _start_broadcast_worker()
    for job in jobs:
        _BROADCAST_QUEUE.put(("__job__", job.get("id")))
    log("antrean broadcast dipulihkan: %s job" % len(jobs))
    return len(jobs)


def broadcast_message(text, reply_markup=None, en_text=None, _job_id=None):
    """Kirim pesan ke semua pengguna di users.json. Jeda antar pesan
    supaya tidak kena rate limit; gagal ke satu user tidak menghentikan
    yang lain. Kembalikan (sukses, gagal). reply_markup opsional:
    dipakai broadcast stok habis untuk tombol GXP. en_text: versi
    Inggris untuk penerima berbahasa EN (mode bahasa, 11 Des 2026);
    tanpa en_text, penerima EN menerima teks yang sama diterjemahkan
    per frasa di jalur kirim. _job_id: job antrean persisten —
    penerima yang sudah tercatat terkirim dilewati (dihitung sukses)
    dan tiap kiriman sukses dicatat persisten sebelum lanjut."""
    users = load_users()
    _already = set()
    if _job_id:
        for _job in _load_broadcast_queue():
            if _job.get("id") == _job_id:
                _already = set(_job.get("sent_to") or [])
                break
    ok = fail = 0
    for cid in list(users.keys()):
        if str(cid) in _already:
            ok += 1
            continue
        try:
            _text = en_text if (en_text and user_lang(int(cid)) == "en") else text
            res = send_message(int(cid), _text, reply_markup=reply_markup,
                               _conn_kind="broadcast")
        except Exception as e:
            log("broadcast ke %s error %s" % (cid, e))
            res = {"ok": False}
        if res.get("ok"):
            ok += 1
            if _job_id:
                _broadcast_job_mark_sent(_job_id, cid)
        else:
            fail += 1
            log("broadcast ke %s gagal: %s" % (cid, res.get("description")))
            # Audit mendalam 7 Des 2026, S5: kalau Telegram minta
            # jeda (429 + retry_after), hormati sebelum lanjut ke
            # pengguna berikutnya, supaya broadcast tidak berhenti
            # di tengah jalan karena rate limit.
            if res.get("error_code") == 429:
                try:
                    _wait = int((res.get("parameters") or {}).get("retry_after") or 5)
                except Exception:
                    _wait = 5
                time.sleep(max(1, min(60, _wait)))
                continue
        time.sleep(0.05)
    log("broadcast selesai: ok %s, gagal %s" % (ok, fail))
    return ok, fail


def broadcast_stock_ready(products, ready_names=None):
    """Broadcast stok ready ke semua pengguna (dipanggil saat restock).

    Channel TIDAK ikut dipost lagi (Sendy 8 Des 2026 19:12 WIB:
    channel hanya untuk pengumuman pemenang giveaway)."""
    text, en_text = _stock_ready_broadcast_texts(products, ready_names)
    return broadcast_message(text, en_text=en_text)


def _stock_ready_broadcast_texts(products, ready_names=None):
    """Teks broadcast stok ready (ID + EN) ditangkap saat enqueue,
    supaya job antrean persisten cukup menyimpan teksnya."""
    text = format_stock_ready_broadcast(products, ready_names)
    _joined_en = _en_stock_names(ready_names)
    _tpl_en = STOCK_READY_TEMPLATES_EN[
        _stock_template_day_index() % len(STOCK_READY_TEMPLATES_EN)]
    en_text = _tpl_en.replace("{produk}", _joined_en or "GSuite Regular")
    return text, en_text


def broadcast_restock_1d():
    """Broadcast khusus Regular 1 Hari saat stok melimpah (Sendy 9 Des 2026
    07:28 WIB). Teks disetujui persis; channel tidak ikut dipost."""
    return broadcast_message(restock_1d_abundant_text(),
                             en_text=RESTOCK_1D_ABUNDANT_TEXT_EN)


# Upsell GXP saat stok Regular habis (Sendy 4 Des 2026): baris + tombol
# ditambahkan sesudah teks template habis (template 365 tidak diedit),
# TANPA harga. Teks di bawah adalah teks yang disetujui Sendy.
STOCK_EMPTY_GXP_LINE = (
    "Kalau tidak mau menunggu restock, GSuite Special (Support Payment) "
    "masih bisa dipesan, akun dikirim begitu siap.")
STOCK_EMPTY_GXP_BUTTON = "◈ Lihat GSuite Special"


def _stock_empty_has_regular(empty_names):
    """True kalau salah satu produk yang habis adalah varian Regular
    (bukan Hotmail saja) — syarat baris + tombol GXP di broadcast habis."""
    regular_names = {v for k, v in STOCK_EMPTY_DISPLAY_NAMES.items()
                     if k.startswith("regular_")}
    return bool(regular_names & set(empty_names or []))


def format_stock_empty_broadcast(empty_names, now=None):
    """Teks broadcast 'STOK HABIS' saat stok habis (Sendy 4 Des 2026):
    template hari ini dari 365 template habis, {produk} diisi nama
    produk yang habis (digabung seperti biasa). Kalau template tidak
    ada, pakai teks persis preview yang disetujui 4 Des 2026. Kalau
    lebih dari satu produk habis bersamaan, namanya digabung dalam
    satu pesan (bukan pesan terpisah per produk). Kalau yang habis
    termasuk Regular, baris tawaran GXP ditambahkan sesudah teks
    template (tanpa harga)."""
    joined = _join_stock_names(empty_names)
    if not joined:
        return ""
    if STOCK_EMPTY_TEMPLATES:
        tpl = STOCK_EMPTY_TEMPLATES[
            _stock_template_day_index(now) % len(STOCK_EMPTY_TEMPLATES)]
        text = tpl.replace("{produk}", joined)
    else:
        text = ("❌ STOK HABIS\n\n"
                "Stok %s lagi habis, order belum bisa dulu ya.\n\n"
                "Bot akan kabari begitu stok ready. Terima kasih! 🙏" % joined)
    if _stock_empty_has_regular(empty_names):
        text += "\n\n" + STOCK_EMPTY_GXP_LINE
    return text


def broadcast_stock_empty(empty_names):
    """Broadcast stok habis ke semua pengguna (dipanggil saat stok habis).
    Kalau yang habis termasuk Regular, pesan membawa tombol GXP.
    DIPERTAHANKAN (Sendy 5 Des 2026 06:30 WIB: tawaran GXP di pesan
    stok habis dibiarkan apa adanya) tapi TIDAK LAGI dipanggil dari
    sync_stock_once — aturan broadcast baru: tidak ada lagi broadcast
    habis per produk, ready hanya kalau semua produk bisa dibeli lagi."""
    text = format_stock_empty_broadcast(empty_names)
    if not text:
        return (0, 0)
    kb = None
    if _stock_empty_has_regular(empty_names):
        kb = inline_keyboard([
            [(STOCK_EMPTY_GXP_BUTTON, "order_gxp", "success")],
        ])
    _en = STOCK_EMPTY_TEMPLATES_EN[0].replace(
        "{produk}", _en_stock_names(empty_names))
    if _stock_empty_has_regular(empty_names):
        _en += ("\n\nIf you don't want to wait for restock, GSuite "
                "Special (Support Payment) can still be ordered, "
                "accounts are delivered once ready.")
    return broadcast_message(text, reply_markup=kb, en_text=_en)


def stock_sync_loop():
    """Thread latar: sinkronisasi stok tiap STOCK_SYNC_INTERVAL detik."""
    while True:
        try:
            sync_stock_once()
        except Exception as e:
            log("stock sync error %s" % e)
        time.sleep(STOCK_SYNC_INTERVAL)


# ---------------- Ringkasan jualan harian (Sendy 2 Des 2026) ----------------
# Tiap pagi jam 07.00 WIB, bot kirim SATU pesan singkat ke admin berisi
# ringkasan kemarin: order selesai, pemasukan, saldo + stok saat ini.
# Hanya ke admin, bukan ke pembeli. Tetap kirim walau 0 order supaya
# admin tahu bot hidup. Dijalankan thread latar sendiri (bukan cron
# sistem): tidur sampai 07.00 WIB berikutnya, kirim, ulangi tiap hari.
DAILY_SUMMARY_HOUR_WIB = 7


def _wib_day_bounds(epoch=None):
    """Batas epoch [awal, akhir) untuk tanggal WIB yang memuat `epoch`
    (default sekarang). Dipakai ringkasan harian supaya 'kemarin'
    dihitung menurut kalender WIB, bukan UTC/jam server."""
    now = time.time() if epoch is None else epoch
    t = time.gmtime(now + WIB_OFFSET)
    start = calendar.timegm((t.tm_year, t.tm_mon, t.tm_mday,
                             0, 0, 0, 0, 0, 0)) - WIB_OFFSET
    return start, start + 86400


def _seconds_until_next_0700_wib(now=None):
    """Detik sampai jam 07.00 WIB berikutnya. Kalau sekarang sudah
    lewat 07.00 WIB, targetnya besok 07.00 (bukan langsung kirim)."""
    now = time.time() if now is None else now
    t = time.gmtime(now + WIB_OFFSET)
    target = calendar.timegm((t.tm_year, t.tm_mon, t.tm_mday,
                              DAILY_SUMMARY_HOUR_WIB, 0, 0, 0, 0, 0)) - WIB_OFFSET
    if target <= now:
        target += 86400
    return target - now


def _yesterday_label(start_yesterday_wib):
    """Label tanggal kemarin gaya '2 Des' (nama bulan Indonesia pendek)."""
    t = time.gmtime(start_yesterday_wib + WIB_OFFSET)
    return "%d %s" % (t.tm_mday, BULAN_ID[t.tm_mon - 1][:3])


def build_daily_summary_text(done_count, revenue, yesterday_label, balance, products, modal=None):
    """Bangun teks ringkasan harian untuk admin. Dipisah dari pengiriman
    supaya bisa dites tanpa Telegram. `done_count` = jumlah order done
    kemarin, `revenue` = total pemasukan kemarin (Rp), `balance` = saldo
    MM saat ini (None kalau tidak diketahui), `products` = daftar produk
    live (atau None kalau katalog tidak bisa dibaca). Stok memakai angka
    EFEKTIF yang sama dengan yang tampil ke pembeli. `modal` = total
    modal order done kemarin (Rp); kalau diisi, teks ikut menampilkan
    untung bersih = pemasukan - modal."""
    if balance is None:
        bal_txt = "tidak diketahui"
    else:
        bal_txt = rp(balance)
    stock_parts = []
    for pid, label in (("regular_1d", "1 Hari"), ("regular_3d", "3 Hari"),
                       ("regular_7d", "7 Hari"), ("hotmail", "Hotmail")):
        p = find_product(products, pid) if products else None
        if p is None:
            stock_parts.append("%s -" % label)
        else:
            stock_parts.append("%s %s" % (label, fmt_n(effective_stock(p, balance))))
    if modal is None:
        return ("📊 Ringkasan kemarin (%s): %s order selesai, pemasukan %s. "
                "Saldo supplier %s. Stok: %s." % (
                    yesterday_label, fmt_n(done_count), rp(revenue),
                    bal_txt, ", ".join(stock_parts)))
    return ("📊 Ringkasan kemarin (%s): %s order selesai, pemasukan %s, "
            "untung bersih %s. Saldo supplier %s. Stok: %s." % (
                yesterday_label, fmt_n(done_count), rp(revenue),
                rp(revenue - modal), bal_txt, ", ".join(stock_parts)))


# Penjaga ringkasan harian sudah-terkirim (audit mendalam 7 Des 2026,
# R6): tanggal WIB terakhir ringkasan dikirim, supaya tidak dobel.
_LAST_DAILY_SUMMARY_DAY = [None]


def send_daily_summary(now=None):
    """Kirim ringkasan harian ke admin (07.00 WIB). Hitung order done
    kemarin (WIB) dari orders.json, saldo + stok live. `now` epoch
    untuk tes; default sekarang.
    Audit mendalam 7 Des 2026, R6: penjaga sudah-terkirim-hari-ini —
    kalau loop harian / cron memanggil dua kali untuk hari yang sama
    (mis. restart di antara tidur dan kirim), ringkasan tidak boleh
    terkirim dua kali."""
    try:
        orders = load_orders()
    except Exception:
        orders = []
    start_today, _ = _wib_day_bounds(now)
    start_y, end_y = start_today - 86400, start_today
    label = _yesterday_label(start_y)
    _day_key = time.strftime("%Y-%m-%d", time.gmtime(start_today + WIB_OFFSET))
    # Penjaga hanya untuk panggilan produksi (now=None, dari loop
    # harian): tes memanggil dengan now eksplisit dan harus tetap
    # bisa kirim berulang untuk hari yang sama.
    if now is None:
        if _LAST_DAILY_SUMMARY_DAY[0] == _day_key:
            log("ringkasan harian %s sudah terkirim, lewati" % _day_key)
            return
        _LAST_DAILY_SUMMARY_DAY[0] = _day_key
    done_y = []
    for o in orders:
        if not isinstance(o, dict) or o.get("status") != "done":
            continue
        try:
            cat = int(o.get("created_at") or 0)
        except Exception:
            continue
        if start_y <= cat < end_y:
            done_y.append(o)
    revenue = 0
    for o in done_y:
        try:
            revenue += _order_revenue(o)
        except Exception:
            pass
    modal = 0
    for o in done_y:
        try:
            modal += _order_modal_cost(o)
        except Exception:
            pass
    try:
        balance = refresh_balance_snapshot()
    except Exception:
        balance = load_balance_snapshot()
    try:
        products = get_products(force=True)
    except Exception:
        products = None
    text = build_daily_summary_text(len(done_y), revenue, label, balance, products, modal)
    log("ringkasan harian: %s" % text)
    if ADMIN_CHAT_ID:
        send_message(ADMIN_CHAT_ID, text)


def daily_summary_loop():
    """Thread latar: kirim ringkasan harian ke admin tiap 07.00 WIB.
    Tidur sampai 07.00 WIB berikutnya (bertahap 60 detik supaya tidak
    oversleep kalau jam sistem berubah), kirim, ulangi tiap hari."""
    while True:
        try:
            wait = _seconds_until_next_0700_wib()
            while wait > 0:
                step = min(wait, 60)
                time.sleep(step)
                wait -= step
            send_daily_summary()
        except Exception as e:
            log("daily summary error %s" % e)
            time.sleep(60)


# ---------------- Broadcast ucapan selamat pagi ----------------
# Sendy 3 Des 2026: broadcast otomatis tiap hari 07.00 WIB, ucapan
# selamat pagi ke semua pembeli. 365 template sejak 4 Des 2026 (30
# lama + 335 baru, semua ada kata "bot kami", disetujui Sendy),
# rotasi 1-365 lalu balik ke 1. Nomor urutan + tanggal terakhir
# kirim disimpan di morning_broadcast_state.json supaya restart bot
# tidak mengirim dobel di hari yang sama dan urutan tidak balik ke 1.
# Template TIDAK menyebut stok dan tidak memaksa beli.
MORNING_TEMPLATES = [
    "😴 Akhirnya bisa bangun agak siang. Selamat pagi, nikmati harimu. Bot kami tetap standby kalau kamu butuh apa-apa. ☕",
    "☀️ Pagi. Semoga harimu lancar, kerjaan beres semua, tidak ada drama. Bot kami di sini kalau kamu butuh akun GSuite hari ini. 😊",
    "😄 Pagi! Kerjaan hari ini diberesin, besok bisa santai. Kalau akun GSuite kamu mau habis, bot kami siap sebelum libur. 🙌",
    "🌤️ Pagi yang tenang. Semoga harimu damai dan sempat kumpul sama yang tersayang. Bot kami di sini menemani harimu. 🤗",
    "🌅 Selamat pagi. Awal yang baru, fokus ke satu hal yang paling penting dulu. Kalau butuh akun GSuite buat mulai kerja, bot kami siap. 💪",
    "☕ Pagi. Ngopi dulu, baru mulai. Semoga harimu enak. Kalau butuh akun GSuite hari ini, bot kami prosesnya cepat. ✨",
    "😅 Pagi! Sudah setengah jalan, semangat sedikit lagi. Bot kami di sini, tinggal mampir kalau butuh akun GSuite. 🔥",
    "💛 Pagi. Kalau harimu terasa panjang, tarik napas dulu sebentar, semua pasti beres. Akun GSuite di bot kami langsung aktif begitu bayar, tidak pakai nunggu.",
    "🎉 Pagi! Kerjaan kelar, waktunya tarik napas. Akun GSuite di bot kami langsung aktif begitu bayar, jadi tidak pakai nunggu. 😊",
    "🌿 Selamat pagi. Hari ini tidak usah buru-buru, nikmati saja pelan-pelan. Kalau sempat butuh akun GSuite, bot kami tetap buka. 😊",
    "🕊️ Pagi. Semoga harimu tenang dan tidak banyak gangguan. Istirahat yang cukup ya, bot kami tetap di sini kalau kamu butuh apa-apa. 🌙",
    "🎯 Selamat pagi. Awal yang baru lagi, susun rencana kecil hari ini dan selesaikan satu-satu. Buat yang butuh akun GSuite, bot kami prosesnya cepat. 🙌",
    "🌼 Pagi! Suasana sudah mulai terasa santai. Semoga harimu tetap lancar. Kalau butuh akun GSuite, bot kami siap seperti biasa. 🍀",
    "😂 Pagi! Jangan buka grup kerja sebelum sarapan, itu tips hidup. Makan dulu yang benar, bot kami sudah standby dari pagi. 🍳",
    "📝 Pagi. Buat yang masih ngejar kerjaan, kerjakan satu-satu. Tidak usah panik, semua ada waktunya. Kalau akun GSuite habis di tengah jalan, bot kami siap. 🌿",
    "😎 Pagi! Suasana liburan sudah terasa. Kerjaan diberesin dulu, habis itu santai. Bot kami di sini kalau kamu butuh akun GSuite buat liburan. ✨",
    "🌸 Selamat pagi. Waktunya istirahat dan kumpul sama orang tersayang. Kalau butuh akun GSuite buat liburan, bot kami di sini. 💛",
    "🤍 Pagi. Semoga harimu penuh hal baik dan sempat berkumpul sama keluarga. Kalau ada yang bisa bot kami bantu, tinggal mampir saja. 🏡",
    "☀️ Pagi! Suasana liburan sudah terasa, kerjaan tetap jalan pelan-pelan. Buat pengguna baru, ada harga lebih hemat sampai 5% di bot kami. 😊",
    "😋 Pagi! Sudah sarapan belum? Jangan kerja dengan perut kosong. Bot kami sudah standby, kalau butuh akun GSuite tinggal mampir. 🍞",
    "🌟 Selamat pagi. Semoga harimu hangat dan penuh hal baik. Kalau butuh apa-apa, bot kami di sini, tinggal mampir saja. 🤗",
    "🕯️ Pagi. Semoga harimu tenang dan hangat, sempat berkumpul sama orang-orang tersayang. Bot kami ikut senang menemani harimu. 💛",
    "🎄 Pagi! Hari ini waktunya berkumpul dan berbagi cerita sama orang tersayang. Semoga harimu penuh kehangatan. Bot kami di sini kalau kamu butuh apa-apa. ❤️",
    "😴 Pagi! Masih suasana santai, nikmati saja. Jangan buru-buru, hari ini buat istirahat. Bot kami tetap buka kalau kamu butuh akun GSuite. 🛋️",
    "🌅 Pagi. Semoga harimu tenang. Sambil istirahat, boleh juga mikir pelan-pelan apa yang mau dicapai ke depan. Bot kami tetap di sini menemani. 🌱",
    "📋 Selamat pagi. Tinggal beberapa hari lagi, beresin yang penting-penting saja. Kalau akun GSuite kamu habis, bot kami siap seperti biasa. 💪",
    "☕ Pagi. Sambil ngopi, boleh mikir pelan-pelan apa yang mau dibawa ke depan. Bot kami tetap di sini kalau kamu butuh apa-apa. 🌿",
    "🌤️ Pagi! Dua hari lagi berganti suasana baru. Semoga harimu lancar. Oh iya, saldo di bot kami bisa dipakai bayar, praktis. ✨",
    "🙏 Selamat pagi. Terima kasih untuk semua hari yang sudah lewat. Semoga malam ini hangat dan besok penuh harapan. Bot kami di sini menemani harimu. 🌟",
    "🌈 Pagi! Lembaran baru sudah dibuka. Semoga harimu penuh peluang baik. Kalau mau mulai tahun ini dengan akun GSuite baru, bot kami siap. ☀️",
]
# 365 template sapaan pagi (Sendy 4 Des 2026): 30 template di atas
# dipertahankan sebagai fallback; kalau morning_templates.py ada dan
# berisi 365 template, pakai itu supaya setahun tidak berulang.
# Rotasi (next_index di morning_broadcast_state.json) tetap lanjut:
# besok tetap kirim template nomor 2 seperti biasa, hanya daftarnya
# yang lebih panjang. Import sengaja tidak boleh mematikan bot.
try:
    from morning_templates import MORNING_TEMPLATES as _MORNING_365
    if isinstance(_MORNING_365, list) and len(_MORNING_365) == 365:
        MORNING_TEMPLATES = _MORNING_365
except Exception:
    pass
MORNING_STATE_FILE = os.path.join(BASE_DIR, "morning_broadcast_state.json")


def _load_morning_state():
    """Baca state rotasi broadcast pagi (next_index + last_sent_date).
    Rusak/hilang = mulai dari template 1."""
    st = _load_json(MORNING_STATE_FILE, {})
    if not isinstance(st, dict):
        return {}
    return st


def _save_morning_state(state):
    _save_json(MORNING_STATE_FILE, state)


def morning_template_for_index(idx):
    """Template nomor idx (0-based) dari rotasi 30; membungkus."""
    return MORNING_TEMPLATES[int(idx) % len(MORNING_TEMPLATES)]


# Gate stok broadcast pagi (Sendy 9 Des 2026): broadcast ucapan pagi
# hanya terkirim kalau minimal satu Regular (1/3/7 Hari) stok
# EFEKTIF-nya >= 20. Stok di bawah 20 = zonk ("gak bisa order,
# kecuali pengguna baru saja" — pengguna baru bisa order 10 pcs) —
# jadi broadcast ke semua pembeli dilewati hari itu: rotasi template
# tidak maju dan last_sent_date tidak ditandai, besok dicek lagi.
# Stok yang dipakai = stok efektif dari get_products() (sama dengan
# yang tampil di menu): sudah dibatasi saldo reseller (dikurangi
# cadangan PO) dan batas belajar (stock_ceiling), jadi tipe yang kena
# ceiling / saldo habis / dijeda / maintenance dihitung tidak ada stok.
# Kunci campuran per-tipe (strict, gerbang bayar) TIDAK dipakai di sini
# — gate ini mengikuti definisi ready broadcast sync_stock; order
# per-tipe tetap dijaga gerbang bayarnya sendiri.
MORNING_MIN_STOCK = 20
_MORNING_STOCK_STALE_SECS = 600  # cache katalog lebih tua dari ini = basi


def _morning_stock_ready():
    """Cek gate stok broadcast pagi. Kembalikan (ready, alasan).
    Pakai get_products(force=True) — jalur katalog yang sama dengan
    layar menu dan sync stok, bukan jalur API baru. Katalog yang tidak
    bisa dibaca (None) atau cache-nya basi (fetch gagal, timestamp
    cache tidak berubah dan umurnya > 10 menit) = cek gagal -> False
    (lebih aman diam daripada kirim saat stok tidak jelas)."""
    try:
        with DATA_LOCK:
            _at_before = _products_cache["at"]
        products = get_products(force=True)
        with DATA_LOCK:
            _at_after = _products_cache["at"]
    except Exception as e:
        log("broadcast pagi dilewati: cek stok gagal (%s)" % e)
        return False, "cek stok gagal: %s" % e
    if not products:
        log("broadcast pagi dilewati: cek stok gagal (katalog tidak bisa dibaca)")
        return False, "katalog tidak bisa dibaca"
    # Fetch gagal + cache basi: get_products mengembalikan cache lama
    # tanpa menandai; timestamp cache tidak berubah -> data basi.
    if (_at_before and _at_after == _at_before
            and time.time() - _at_before > _MORNING_STOCK_STALE_SECS):
        log("broadcast pagi dilewati: cek stok gagal (katalog basi %ss)"
            % int(time.time() - _at_before))
        return False, "katalog basi"
    stocks = {}
    for pid in _BROADCAST_READY_PRODUCTS:
        p = find_product(products, pid)
        if not p or not p.get("available") or is_paused(pid):
            stocks[pid] = 0
            continue
        stocks[pid] = _safe_int(p.get("stock"), 0)
    if max(stocks.values()) >= MORNING_MIN_STOCK:
        return True, ""
    log("broadcast pagi dilewati: stok Regular habis (%s)"
        % ", ".join("%s=%s" % kv for kv in sorted(stocks.items())))
    return False, "stok Regular di bawah %s: %s" % (MORNING_MIN_STOCK, stocks)


def send_morning_broadcast(now=None, _job_id=None):
    """Kirim ucapan pagi hari ini (07.00 WIB) ke semua pembeli.
    Pilih template dari nomor urutan tersimpan, lalu majukan nomor
    (bungkus 30 -> 1). Pengaman tanggal: kalau hari ini sudah
    terkirim, jangan kirim lagi (mis. bot restart sekitar jam 07.00).
    Gate stok (Sendy 9 Des 2026): kalau tidak ada Regular yang stok
    efektifnya >= 20, hari ini dilewati — rotasi tidak maju dan
    last_sent_date tidak ditandai.
    Kembalikan (ok, gagal) atau None kalau hari ini sudah terkirim
    atau dilewati gate stok."""
    now = int(time.time()) if now is None else int(now)
    today = time.strftime("%Y-%m-%d", time.gmtime(now + WIB_OFFSET))
    state = _load_morning_state()
    if state.get("last_sent_date") == today:
        return None
    if _po_broadcast_blocking_pids():
        log("broadcast pagi ditahan: antrean Pre-Order otomatis "
            "belum terpenuhi, dicoba lagi dalam jendela pagi")
        return None
    ready, _reason = _morning_stock_ready()
    if not ready:
        return None
    try:
        idx = int(state.get("next_index") or 0)
    except Exception:
        idx = 0
    text = morning_template_for_index(idx)
    ok, fail = broadcast_message(
        text, en_text=MORNING_TEMPLATES_EN[idx % len(MORNING_TEMPLATES_EN)],
        _job_id=_job_id)
    state["next_index"] = (idx + 1) % len(MORNING_TEMPLATES)
    state["last_sent_date"] = today
    _save_morning_state(state)
    log("broadcast pagi #%s terkirim: ok %s, gagal %s" % (idx + 1, ok, fail))
    return ok, fail


def _morning_window_open(now=None):
    """True jam 07.00-08.59 WIB dan broadcast pagi hari ini belum
    terkirim. Jendela susulan supaya restart / antrean Pre-Order
    sesaat jam 07.00 tidak menghilangkan broadcast hari itu
    (Sendy 15 Des 2026: broadcast harian 07.00 saat stok ada)."""
    now = int(time.time()) if now is None else int(now)
    t = time.gmtime(now + WIB_OFFSET)
    if t.tm_hour not in (7, 8):
        return False
    today = time.strftime("%Y-%m-%d", t)
    return _load_morning_state().get("last_sent_date") != today


def morning_broadcast_loop():
    """Thread latar: kirim ucapan pagi tiap 07.00 WIB. Kalau jam
    07.00 tertahan antrean Pre-Order / stok belum siap / bot baru
    restart, coba lagi tiap 10 menit sampai 09.00 WIB; gate stok
    dan Pre-Order di send_morning_broadcast tetap berlaku."""
    while True:
        try:
            if _morning_window_open():
                enqueue_broadcast("pagi", send_morning_broadcast,
                                  job=("pagi", {}, "pagi"))
                time.sleep(600)
                continue
            wait = _seconds_until_next_0700_wib()
            while wait > 0:
                step = min(wait, 60)
                time.sleep(step)
                wait -= step
            enqueue_broadcast("pagi", send_morning_broadcast,
                              job=("pagi", {}, "pagi"))
            time.sleep(600)
        except Exception as e:
            log("broadcast pagi error %s" % e)
            time.sleep(60)


# ---------------- Batal otomatis order yang ditinggal ----------------
# Review 2 Des 2026: order di layar pilih bayar / menunggu bukti bayar
# yang tidak ada aktivitas selama 2 jam dibatalkan sendiri supaya
# pembeli bisa order lagi (sebelumnya menggantung 11-34 jam dan
# pembeli tidak bisa bikin order baru). Hanya status yang BELUM bayar;
# awaiting_karuhun/awaiting_admin/auto_paid/placing_order/done TIDAK
# pernah disentuh di sini. Anchor waktu = created_at (order tidak
# punya updated_at; status yang tidak dibayar tidak berubah tanpa
# interaksi pembeli, jadi created_at sudah cukup).
def stale_order_sweep_once(now=None):
    """Satu sapuan: batalkan order awaiting_payment_choice /
    awaiting_proof yang berumur > 2 jam, kabari pembelinya sekali.
    Balik jumlah order yang dibatalkan."""
    now = int(time.time()) if now is None else int(now)
    try:
        orders = load_orders()
    except Exception:
        return 0
    cancelled = 0
    for o in list(orders):
        if o.get("status") not in STALE_ORDER_STATUSES:
            continue
        try:
            created = int(o.get("created_at") or 0)
        except Exception:
            continue
        if not created or now - created <= STALE_ORDER_TIMEOUT:
            continue
        fresh = find_order(load_orders(), o["order_id"])
        if not fresh or fresh.get("status") not in STALE_ORDER_STATUSES:
            continue
        fresh["status"] = "cancelled"
        fresh["cancelled_at"] = now
        save_one_order(fresh)
        cancelled += 1
        log("stale sweep: order %s dibatalkan otomatis (status %s, umur %s detik)"
            % (fresh["order_id"], o["status"], now - created))
        try:
            send_message(fresh.get("buyer_chat_id"),
                         "Pesanan %s dibatalkan otomatis karena tidak ada aktivitas selama 2 jam. "
                         "Kamu bisa order lagi kapan saja." % fresh["order_id"])
        except Exception as e:
            log("stale sweep: kabari pembeli %s gagal: %s"
                % (fresh["order_id"], e))
    return cancelled


def stale_order_sweep_loop():
    """Thread latar: sapu order yang ditinggal tiap 10 menit."""
    while True:
        try:
            stale_order_sweep_once()
        except Exception as e:
            log("stale sweep error %s" % e)
        time.sleep(STALE_ORDER_SWEEP_INTERVAL)


# ---------------- Laporan mingguan & bulanan ----------------
# Review 2 Des 2026, melengkapi ringkasan harian: tiap Senin 07.00 WIB
# kirim total minggu lalu, tiap tanggal 1 07.00 WIB kirim total bulan
# lalu (order selesai, pemasukan, untung = pemasukan - modal). Reuse
# build_daily_summary_text untuk stok/saldo; untung dihitung di sini.
def _period_done_stats(orders, start, end):
    """(jumlah order done, pemasukan Rp, modal Rp) dalam [start, end)
    WIB. Pemasukan = pay_total (fallback karuhun_amount); modal =
    modal_total order done. Dipakai laporan mingguan/bulanan."""
    done = []
    for o in orders:
        if not isinstance(o, dict) or o.get("status") != "done":
            continue
        try:
            cat = int(o.get("created_at") or 0)
        except Exception:
            continue
        if start <= cat < end:
            done.append(o)
    revenue = 0
    modal = 0
    for o in done:
        try:
            revenue += _order_revenue(o)
        except Exception:
            pass
        try:
            modal += _order_modal_cost(o)
        except Exception:
            pass
    return len(done), revenue, modal


def _stock_parts_text(balance, products):
    """Bagian 'Stok: ...' yang sama dengan ringkasan harian (angka
    efektif, dibatasi saldo). Dipakai laporan mingguan/bulanan."""
    stock_parts = []
    for pid, label in (("regular_1d", "1 Hari"), ("regular_3d", "3 Hari"),
                       ("regular_7d", "7 Hari"), ("hotmail", "Hotmail")):
        p = find_product(products, pid) if products else None
        if p is None:
            stock_parts.append("%s -" % label)
        else:
            stock_parts.append("%s %s" % (label, fmt_n(effective_stock(p, balance))))
    return ", ".join(stock_parts)


def build_period_summary_text(done_count, revenue, modal, label, balance, products):
    """Teks laporan mingguan/bulanan untuk admin. `label` misal
    '24-30 Nov' / 'Nov 2026'. Untung = pemasukan - modal."""
    bal_txt = "tidak diketahui" if balance is None else rp(balance)
    return ("📊 Ringkasan %s: %s order selesai, pemasukan %s, untung %s. "
            "Saldo supplier %s. Stok: %s." % (
                label, fmt_n(done_count), rp(revenue), rp(revenue - modal),
                bal_txt, _stock_parts_text(balance, products)))


def _last_week_bounds(epoch=None):
    """Batas epoch [awal, akhir) minggu lalu (Senin-Senin) WIB."""
    now = time.time() if epoch is None else epoch
    t = time.gmtime(now + WIB_OFFSET)
    start_today = calendar.timegm((t.tm_year, t.tm_mon, t.tm_mday,
                                   0, 0, 0, 0, 0, 0)) - WIB_OFFSET
    monday = start_today - t.tm_wday * 86400
    return monday - 7 * 86400, monday


def _last_month_bounds(epoch=None):
    """Batas epoch [awal, akhir) bulan lalu WIB."""
    now = time.time() if epoch is None else epoch
    t = time.gmtime(now + WIB_OFFSET)
    first_this = calendar.timegm((t.tm_year, t.tm_mon, 1,
                                  0, 0, 0, 0, 0, 0)) - WIB_OFFSET
    if t.tm_mon == 1:
        py, pm = t.tm_year - 1, 12
    else:
        py, pm = t.tm_year, t.tm_mon - 1
    first_prev = calendar.timegm((py, pm, 1, 0, 0, 0, 0, 0, 0)) - WIB_OFFSET
    return first_prev, first_this


def _week_label(start, end):
    """Label minggu '24-30 Nov' (awal-akhir WIB)."""
    a = time.gmtime(start + WIB_OFFSET)
    b = time.gmtime(end - 1 + WIB_OFFSET)
    if a.tm_mon == b.tm_mon:
        return "%d-%d %s" % (a.tm_mday, b.tm_mday, BULAN_ID[a.tm_mon - 1][:3])
    return "%d %s-%d %s" % (a.tm_mday, BULAN_ID[a.tm_mon - 1][:3],
                            b.tm_mday, BULAN_ID[b.tm_mon - 1][:3])


def _month_label(start):
    """Label bulan 'Nov 2026' (awal bulan WIB)."""
    t = time.gmtime(start + WIB_OFFSET)
    return "%s %s" % (BULAN_ID[t.tm_mon - 1], t.tm_year)


def _send_period_summary(start, end, label, now=None):
    """Kirim satu laporan periode ke admin. Balik teks yang dikirim."""
    try:
        orders = load_orders()
    except Exception:
        orders = []
    count, revenue, modal = _period_done_stats(orders, start, end)
    try:
        balance = refresh_balance_snapshot()
    except Exception:
        balance = load_balance_snapshot()
    try:
        products = get_products(force=True)
    except Exception:
        products = None
    text = build_period_summary_text(count, revenue, modal, label, balance, products)
    log("laporan periode: %s" % text)
    if ADMIN_CHAT_ID:
        send_message(ADMIN_CHAT_ID, text)
    return text


def send_weekly_summary(now=None):
    """Kirim ringkasan minggu lalu (Senin-Senin WIB) ke admin."""
    start, end = _last_week_bounds(now)
    return _send_period_summary(start, end,
                                "minggu lalu (%s)" % _week_label(start, end), now)


def send_monthly_summary(now=None):
    """Kirim ringkasan bulan lalu (WIB) ke admin."""
    start, end = _last_month_bounds(now)
    return _send_period_summary(start, end,
                                "bulan lalu (%s)" % _month_label(start), now)


def _period_report_sent():
    """Penanda laporan mingguan/bulanan yang sudah dikirim
    {\"weekly\": \"YYYY-MM-DD\", \"monthly\": \"YYYY-MM\"}."""
    try:
        stored = _load_json(PERIOD_REPORT_FILE, {})
        return stored if isinstance(stored, dict) else {}
    except Exception:
        return {}


def _mark_period_report_sent(kind, key):
    try:
        stored = _period_report_sent()
        stored[kind] = key
        _save_json(PERIOD_REPORT_FILE, stored)
    except Exception as e:
        log("simpan penanda laporan gagal: %s" % e)


def periodic_report_check(now=None):
    """Cek & kirim laporan mingguan/bulanan yang jatuh tempo. Senin
    WIB (setelah 07.00) -> minggu lalu; tanggal 1 WIB (setelah 07.00)
    -> bulan lalu. Tiap periode hanya dikirim sekali (penanda persisten
    supaya restart bot tidak mengulang). Balik daftar yang dikirim."""
    now = time.time() if now is None else now
    t = time.gmtime(now + WIB_OFFSET)
    if t.tm_hour < DAILY_SUMMARY_HOUR_WIB:
        return []
    sent = _period_report_sent()
    done = []
    if t.tm_wday == 0:  # Senin
        start, _ = _last_week_bounds(now)
        key = time.strftime("%Y-%m-%d", time.gmtime(start + WIB_OFFSET))
        if sent.get("weekly") != key:
            send_weekly_summary(now)
            _mark_period_report_sent("weekly", key)
            done.append("weekly")
    if t.tm_mday == 1:  # tanggal 1
        start, _ = _last_month_bounds(now)
        key = time.strftime("%Y-%m", time.gmtime(start + WIB_OFFSET))
        if sent.get("monthly") != key:
            send_monthly_summary(now)
            _mark_period_report_sent("monthly", key)
            done.append("monthly")
    return done


def periodic_report_loop():
    """Thread latar: cek laporan mingguan/bulanan tiap 10 menit
    (tahan restart: kalau bot nyala lagi setelah 07.00 di hari Senin /
    tanggal 1, laporan tetap terkirim di hari yang sama)."""
    while True:
        try:
            periodic_report_check()
        except Exception as e:
            log("periodic report error %s" % e)
        time.sleep(600)


# ---------------- Sapuan kredit order gagal ----------------
# Interval sapuan order (failed_order_credit_loop): 1 menit (Sendy,
# 3 Des 2026 21:04 WIB — 15 menit terlalu lama, pembeli pre-order
# menunggu kasian). Tiap putaran: selesaikan order berbayar yang
# gagal (kredit dompet, TANPA retry, sejak 2 Des 2026 23:09 WIB)
# dan poll order pre-order (GXP) ke MM. MM mengizinkan poll maks
# 1x/menit per order; jeda 60 detik + waktu poll sendiri (~1-2
# detik) jadi sekitar 61-62 detik antar poll, masih aman.
# DULU 900 detik (15 menit, sejak 30 Nov 2026).
CREDIT_SWEEP_INTERVAL = 60
_TEMPORARY_FAILURE_MARKERS = ("http_5", "http_429", "provision_incomplete",
                          "still_processing", "validation_error",
                          "domain tidak tersedia", "network", "timeout",
                          "connection", "catalog_unreadable")
# Kode error sementara yang sudah diperingatkan sekali (T5, anti-spam).
_UNKNOWN_FAILURE_CODES = set()
# Penolakan terminal yang SUDAH dikenal (analisa harian 12 Des 2026):
# out_of_stock/product_unavailable ditangani jalur PO/kredit,
# insufficient_balance/invalid_api_key/saldo kurang ditangani jalur
# kredit/admin. Tanpa daftar ini log menulis "kode error tidak
# dikenali" untuk error yang sebenarnya sudah dikenal (5x pada
# 11 Des 2026), menyesatkan saat membaca log.
_KNOWN_TERMINAL_MARKERS = ("out_of_stock", "product_unavailable",
                           "insufficient_balance", "invalid_api_key",
                           "saldo reseller kurang")


def _is_temporary_failure(order):
    """True kalau error order failed_api ini SEMENTARA (bukan penolakan
    jelas). Marker sementara (audit 2 Des 2026, T5): "network", "timeout",
    "connection", semua 5xx (500-599) dan 429, plus provision_incomplete /
    still_processing / validation_error / domain tidak tersedia /
    catalog_unreadable. Kode yang TIDAK dikenali di-log (sekali per nilai
    supaya ketahuan kalau ada error baru yang belum diklasifikasi)."""
    err = str(order.get("api_error") or "").lower()
    if not err:
        return True
    for m in _TEMPORARY_FAILURE_MARKERS:
        if m in err:
            return True
    # 5xx apa pun (500-599) dan 429 sementara walau tidak ada markernya.
    import re as _re
    if _re.search(r"\b(?:http_)?(?:429|5\d\d)\b", err):
        return True
    for m in _KNOWN_TERMINAL_MARKERS:
        if m in err:
            return False
    if err not in _UNKNOWN_FAILURE_CODES:
        _UNKNOWN_FAILURE_CODES.add(err)
        log("kode error tidak dikenali (dianggap gagal terminal): %r" % err)
    return False


def _find_unclaimed_mm_order(order, orders):
    """Cari order MM yang sudah terbuat dari percobaan pertama tapi bot
    tidak sempat membaca trx-nya (misal timeout 524). Cocokkan produk,
    jumlah, dan waktu pembuatan (dalam 15 menit setelah order dibuat),
    dan jangan ambil trx yang sudah diklaim order lain. Balik dict order
    MM atau None. Dipakai sapuan anti-duplikat (Sendy 1 Des 2026 19:45
    WIB: order 1D31AC duplikat 6KDCO + AKBEH, modal terpotong 2x)."""
    try:
        res = mm_request("GET", "/orders", timeout=30)
        _d = (res.get("json") or {}).get("data") or {}
        # Respons GET /orders MM: {"success": true, "data": {"orders": [...],
        # "total": N, ...}} — data adalah dict, daftarnya di kunci "orders"
        # (bukan list langsung). Salah baca di sini bikin fungsi ini selalu
        # return None (audit 1 Des 2026, temuan K1).
        mm_orders = _d.get("orders") if isinstance(_d, dict) else _d
        if not isinstance(mm_orders, list):
            return None
    except Exception as e:
        log("cari order MM lama gagal: %s" % e)
        return None
    # Perawatan 22 Des 2026, skenario (f): entri korup bukan dict /
    # quantity bukan angka di daftar order bot maupun respons MM
    # tidak boleh menggagalkan pencarian adopsi — resolver kredit
    # menunggu selamanya kalau pencarian ini selalu melempar.
    claimed = set()
    for o in orders or []:
        if isinstance(o, dict) and o.get("trx_id"):
            claimed.add(o.get("trx_id"))
    # Jendela adopsi (audit 2 Des 2026, K4): jangkarkan ke waktu create MM
    # TERAKHIR (mm_last_create_at), bukan created_at order bot. Order bot
    # bisa dibuat berjam-jam sebelum order MM-nya dibuat, jadi
    # jendela created_at+900 detik sudah lewat dan order MM yang sah
    # tidak pernah diadopsi — malah membuat order baru (duplikat).
    # Fallback ke created_at kalau mm_last_create_at belum tersimpan
    # (order dari sebelum perbaikan ini).
    anchor = (_safe_int(order.get("mm_last_create_at"))
              or _safe_int(order.get("created_at")))
    lo = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(anchor))
    hi = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(anchor + 900))
    best = None
    _cands = 0
    for m in mm_orders:
        if not isinstance(m, dict):
            continue
        if m.get("trx_id") in claimed:
            continue
        if m.get("product") != order.get("product"):
            continue
        if _safe_int(m.get("quantity")) != _safe_int(order.get("quantity")):
            continue
        mc = str(m.get("created_at") or "")
        if not (lo <= mc <= hi):
            continue
        if (m.get("status") or "") not in ("processing", "success", "partial"):
            continue
        _cands += 1
        if best is None or mc < str(best.get("created_at") or ""):
            best = m
    # Kandidat ambigu (worker paralel produk+jumlah sama): jangan
    # adopsi, bisa mengambil akun pembeli lain (audit 14 Des 2026).
    return best if _cands == 1 else None


def _adopt_mm_trx(order, trx):
    """Adopsi trx MM ke order ini, cek ulang di bawah DATA_LOCK
    (audit mendalam 15 Des 2026): _find_unclaimed_mm_order bekerja
    dari snapshot, dua order produk+jumlah sama yang resolve
    bersamaan bisa sama-sama melihat trx yang sama sebagai belum
    diklaim lalu akun yang sama terkirim ke dua pembeli. Di sini
    klaim diperiksa ulang terhadap data segar tepat sebelum simpan.
    Balik True kalau trx sekarang milik order ini."""
    if not trx:
        return False
    with DATA_LOCK:
        orders = load_orders()
        for o in orders:
            if (o.get("trx_id") == trx
                    and o.get("order_id") != order.get("order_id")):
                log("adopsi trx %s ditolak: sudah diklaim order %s"
                    % (trx, o.get("order_id")))
                return False
        fresh = find_order(orders, order.get("order_id"))
        if not fresh:
            return False
        fresh["trx_id"] = trx
        save_one_order(fresh)
        order["trx_id"] = trx
        return True


def _poll_mm_order_once(trx_id):
    """Sekali GET /orders/{trx}. Balik (status, data): 'done' kalau
    success/partial + ada akun, 'processing' kalau masih diproses,
    'failed' kalau MM jelas-jelas bilang gagal, dan 'unknown' kalau
    statusnya TIDAK BISA DIBACA (jaringan/timeout/5xx saat GET).
    'unknown' BUKAN 'failed' (audit 2 Des 2026, T7): pemanggil tidak
    boleh membuang trx dan membuat order baru hanya karena GET-nya
    gagal dibaca — itu yang bikin modal terpotong dua kali."""
    r = mm_get_order(trx_id)
    d = (r.get("json") or {}).get("data") or {}
    if r.get("ok") and d.get("status") in ("success", "partial") and (d.get("accounts") or []):
        return "done", d
    if r.get("ok") and d.get("status") == "processing":
        return "processing", d
    if r.get("ok"):
        return "failed", d
    return "unknown", d


def _mm_recent_order(product, quantity, since_epoch):
    """Cari order MM yang baru dibuat (produk + jumlah sama, dibuat
    setelah since_epoch, status processing/success/partial). Dipakai
    mm_create_order saat respons 202 tidak membawa trx_id: sebelum
    re-POST buta, pastikan dulu tidak ada order yang sudah terbuat di
    server (audit 2 Des 2026, K9). Balik dict order MM atau None.
    Worker paralel produk+jumlah sama (perawatan 16 Des 2026,
    skenario e): trx yang sudah diklaim order lain tidak pernah
    diambil, dan kandidat bebas lebih dari satu berarti ambigu —
    balik None, jangan adopsi akun pembeli lain. Pemanggil aman:
    jalur 202 re-POST dengan kunci idempotency yang sama, jalur
    5xx/timeout menyerahkan ke sapuan adopsi yang terjaga."""
    try:
        res = mm_request("GET", "/orders", timeout=30)
        _d = (res.get("json") or {}).get("data") or {}
        mm_orders = _d.get("orders") if isinstance(_d, dict) else _d
        if not isinstance(mm_orders, list):
            return None
    except Exception as e:
        log("cek order MM baru gagal: %s" % e)
        return None
    try:
        claimed = {o.get("trx_id") for o in load_orders()
                   if o.get("trx_id")}
    except Exception:
        claimed = set()
    lo = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(since_epoch))
    best = None
    _cands = 0
    for m in mm_orders:
        if m.get("trx_id") in claimed:
            continue
        if m.get("product") != product:
            continue
        if int(m.get("quantity") or 0) != int(quantity or 0):
            continue
        if (m.get("status") or "") not in ("processing", "success", "partial"):
            continue
        mc = str(m.get("created_at") or "")
        if mc < lo:
            continue
        _cands += 1
        if best is None or mc < str(best.get("created_at") or ""):
            best = m
    return best if _cands == 1 else None


def _record_mm_create(order, key, when_epoch=None):
    """Catat kunci idempotency aktif + waktu create MM terakhir di order
    (audit 2 Des 2026, K4). Retry berikutnya memakai kunci tersimpan
    (bukan selalu order_id), dan jendela adopsi _find_unclaimed_mm_order
    berjangkar ke waktu create ini, bukan created_at order bot."""
    order["mm_idempotency_key"] = key
    order["mm_last_create_at"] = int(when_epoch or time.time())


def _current_mm_idempotency_key(order):
    return (order.get("mm_idempotency_key")
            or order.get("order_id"))


def _rotate_mm_idempotency_key(order, reason=""):
    """Ganti kunci idempotency sesudah supplier MENOLAK create secara
    terminal dan terbukti tidak membuat akun / tidak menagih bersih.

    Bukti live 16 Des 2026: PO 50 akun gagal provision_incomplete
    03:07 WIB (charged 0, refunded penuh), lalu setiap sapuan memakai
    kunci order_id yang sama dan supplier mengembalikan kegagalan lama
    yang sama walau stok sudah melimpah dan order 500 akun lain sukses.
    Tanpa rotasi PO itu macet selamanya dan menahan broadcast/giveaway.
    Rotasi HANYA dipanggil pada penolakan terminal yang jelas, bukan
    timeout/5xx yang status order suppliernya belum diketahui."""
    try:
        attempt = int(order.get("mm_retry_attempt") or 0) + 1
    except (TypeError, ValueError):
        attempt = 1
    order["mm_retry_attempt"] = attempt
    key = "%s:retry:%s" % (order.get("order_id"), attempt)
    order["mm_idempotency_key"] = key
    log("kunci idempotency %s dirotasi ke percobaan %s (%s)" % (
        order.get("order_id"), attempt, reason or "penolakan terminal"))
    return key


def _mm_terminal_failure_safe_to_retry(data):
    """True kalau data order supplier terminal gagal tanpa akun dan
    tanpa tagihan bersih, sehingga create berikutnya aman memakai
    kunci idempotency baru. Tagihan yang belum direfund penuh atau
    akun yang sempat dibuat membuat rotasi TIDAK aman."""
    if not isinstance(data, dict):
        return False
    if data.get("accounts"):
        return False
    try:
        created = int(data.get("accounts_created") or 0)
    except (TypeError, ValueError):
        return False
    if created:
        return False
    try:
        charged = int(data.get("charged") or 0)
        refunded = int(data.get("refunded") or 0)
    except (TypeError, ValueError):
        return False
    return charged <= 0 or refunded >= charged


def credit_failed_order(order_id, restock=False):
    """Selesaikan order failed_api berbayar (DULU auto-retry; Sendy
    2 Des 2026 23:09: TIDAK ADA retry lagi). Kredit dompet pembeli +
    tutup order, TANPA membuat order MM baru. Parameter restock hanya
    dipertahankan supaya pemanggil lama (sapuan restock) tetap jalan;
    isinya sama: sapuan kredit. Balik True kalau order ditutup
    (dikredit, atau akun MM-nya ternyata jadi dan terkirim), False
    kalau status belum jelas (trx masih processing)."""
    orders = load_orders()
    order = find_order(orders, order_id)
    if not order:
        log("fulfill %s: order tidak ditemukan" % order_id)
        return False
    if not order or order.get("status") != "failed_api":
        return False
    return _resolve_failed_paid_order(order)


def credit_failed_orders_on_restock(restocked_pids):
    """Sapuan order gagal saat restock (DULU retry; Sendy 2 Des 2026
    23:09: tidak ada retry lagi). Dipicu sync_stock_once saat transisi
    efektif 0 -> >0. Untuk tiap order berbayar failed_api /
    failed_stock produk yang baru restock: selesaikan lewat
    _resolve_failed_paid_order (kredit dompet + tutup, TANPA order MM
    baru). Balik jumlah order yang diselesaikan/dicoba. Produk yang
    masih 0, order belum bayar, dan status lain tidak disentuh. Satu
    panggilan = satu episode restock; sync berikut tidak memanggil
    lagi karena snapshot sudah menyimpan stok baru (tidak ada
    transisi)."""
    restocked = set(restocked_pids or [])
    if not restocked:
        return 0
    try:
        orders = load_orders()
    except Exception as e:
        log("sapuan restock: gagal muat orders (%s)" % e)
        return 0
    tried = 0
    for order in list(orders):
        try:
            if not _is_wallet_paid_order(order):
                continue
            if (order.get("product") or "") not in restocked:
                continue
            _oid = order.get("order_id")
            if not _oid:
                continue
            if order.get("status") == "failed_api":
                log("sapuan restock %s: selesaikan order gagal (kredit dompet)" % _oid)
                if credit_failed_order(_oid, restock=True):
                    log("sapuan restock %s: selesai" % _oid)
                tried += 1
            elif order.get("status") == "failed_stock":
                fresh = find_order(load_orders(), _oid)
                if not fresh or fresh.get("status") != "failed_stock":
                    continue
                if fresh.get("delivery_parked"):
                    continue
                log("sapuan restock %s: failed_stock lama dikredit ke dompet" % _oid)
                if _resolve_failed_paid_order(fresh):
                    log("sapuan restock %s: selesai" % _oid)
                tried += 1
        except Exception as e:
            log("sapuan restock %s error: %s" % (order.get("order_id"), e))
    if tried:
        log("sapuan restock selesai: %s order diselesaikan untuk produk %s" % (tried, sorted(restocked)))
    return tried


# Audit mendalam 7 Des 2026, S9: klaim atomik resolver pre-order —
# dua sapuan (loop kredit + sapuan restock) tidak boleh memproses
# order preorder_waiting yang sama bersamaan (poll dobel, settle
# dobel). Klaim di memori (satu proses) seperti FULFILL_IN_PROGRESS.
_PREORDER_RESOLVING = set()
_PREORDER_RESOLVING_LOCK = threading.Lock()


def _resolve_preorder_waiting(order):
    """Klaim atomik + satu putaran sapuan pre-order (lihat
    _resolve_preorder_waiting_inner)."""
    _oid = order.get("order_id") if isinstance(order, dict) else None
    if not _oid:
        return False
    with _PREORDER_RESOLVING_LOCK:
        if _oid in _PREORDER_RESOLVING:
            return False
        _PREORDER_RESOLVING.add(_oid)
    try:
        return _resolve_preorder_waiting_inner(order)
    finally:
        with _PREORDER_RESOLVING_LOCK:
            _PREORDER_RESOLVING.discard(_oid)


def _resolve_preorder_waiting_inner(order):
    """Satu putaran sapuan untuk order pre-order (GXP GPY) yang
    menunggu admin supplier. SATU poll per panggilan: loop sapuan
    jalan tiap 15 menit, jadi tidak pernah lebih sering dari batas
    MM (max 1x/menit). done -> kirim akun; failed (misal
    po_cancelled) -> kredit dompet penuh + tutup; masih
    processing/unknown -> False, tetap menunggu. TIDAK PERNAH
    kredit selagi processing."""
    if not order or not _is_wallet_paid_order(order):
        return False
    fresh = find_order(load_orders(), order.get("order_id"))
    if not fresh or fresh.get("status") != "preorder_waiting":
        return False
    if fresh.get("balance_refunded") or fresh.get("wallet_credited"):
        # Audit mendalam 15 Des 2026: flag saja tidak membuktikan
        # kredit masuk (crash lama: flag tersimpan, kredit belum).
        # Ledger balances.json yang jadi bukti; tanpa entri ledger,
        # kredit sekarang lewat jalur terminal.
        if (_credit_ledger_entry("refund:%s" % fresh.get("order_id"))
                or not fresh.get("balance_refund_at")):
            if fresh.get("status") != "refunded":
                fresh["status"] = "refunded"
                save_one_order(fresh)
            return True
        return bool(_refund_balance_order_terminal(
            fresh, fresh.get("balance_refund_reason")
            or fresh.get("api_error") or "gagal supplier"))
    trx = fresh.get("trx_id")
    if fresh.get("po_regular") and not trx:
        # PO Regular tanpa trx: TIDAK adopsi order MM — PO yang belum
        # punya trx dipenuhi sapuan PO (po_regular_resume_once),
        # bukan resolver ini. Biarkan menunggu.
        return False
    if not trx:
        # Trx belum ketahuan (MM bilang processing tanpa trx_id):
        # adopsi order MM lewat idempotency_key, seperti resolver
        # order gagal.
        try:
            existing = _find_unclaimed_mm_order(fresh, load_orders())
        except Exception as e:
            log("sapuan preorder %s: cari order MM gagal (%s), tunggu berikut" % (fresh["order_id"], e))
            return False
        if existing:
            trx = existing.get("trx_id")
            if not _adopt_mm_trx(fresh, trx):
                return False
            log("sapuan preorder %s: adopsi order MM %s" % (fresh["order_id"], trx))
        else:
            log("sapuan preorder %s: order MM belum ketemu, tunggu berikut" % fresh["order_id"])
            return False
    st, d = _poll_mm_order_once(trx)
    if st == "done":
        return _settle_mm_success(fresh, d)
    if st == "failed":
        if d.get("accounts"):
            return _settle_mm_success(fresh, d)
        _err = (d.get("error") or {}).get("code") or "po_cancelled"
        _emsg = (d.get("error") or {}).get("message") or ""
        if fresh.get("po_regular") and _is_mm_out_of_stock(_err, _emsg):
            # PO Regular: trx gagal karena stok — hapus trx, kembali
            # antre (bukan dikredit). Sapuan PO coba lagi begitu stok
            # kembali.
            fresh["trx_id"] = None
            if _mm_terminal_failure_safe_to_retry(d):
                _rotate_mm_idempotency_key(fresh, "out_of_stock")
            save_one_order(fresh)
            _po_back_to_waiting(fresh, "out_of_stock")
            return True
        if fresh.get("po_regular"):
            return bool(_refund_balance_order_terminal(
                fresh, "pre-order Regular gagal supplier (%s)" % _err))
        return bool(_refund_balance_order_terminal(
            fresh, "pre-order dibatalkan supplier (%s)" % _err))
    log("sapuan preorder %s: MM %s masih processing, tunggu berikut" % (fresh["order_id"], trx))
    return False


def placing_order_reaper_once():
    """Sapuan order placing_order yatim (audit mendalam kedua 7 Des
    2026, S-G): order yang terjebak placing_order karena bot restart /
    pkill di tengah mm_create_order (s.d. 600 detik) sebelumnya hanya
    pulih kalau pembeli itu kembali (find_pending_order). Sekarang
    sapuan kredit (tiap 60 detik... interval loop) memeriksa semua
    placing_order dengan placing_since > 3600 detik dan tidak di
    FULFILL_IN_PROGRESS: poll trx sekali (logika yang sama seperti
    find_pending_order) — MM done/failed -> failed_api supaya sapuan
    mengadopsi/mengkredit, MM processing/unknown -> refresh waktu,
    tanpa trx dan thread tidak jalan -> failed_api. Balik jumlah
    order yang disentuh."""
    now = int(time.time())
    try:
        orders = load_orders()
    except Exception:
        return 0
    touched = 0
    changed = False
    for o in orders:
        # Perawatan 22 Des 2026, skenario (f): entri korup bukan
        # dict / placing_since bukan angka tidak boleh memacetkan
        # reaper — order yatim valid di belakangnya ikut nyangkut.
        if not isinstance(o, dict):
            continue
        if o.get("status") != "placing_order":
            continue
        since = (_safe_int(o.get("placing_since"))
                 or _safe_int(o.get("created_at")))
        if now - since <= PLACING_ORDER_TIMEOUT:
            continue
        if o.get("order_id") in FULFILL_IN_PROGRESS:
            continue
        _trx = o.get("trx_id")
        if _trx:
            _st, _d = _poll_mm_order_once(_trx)
            if _st == "processing" or _st == "unknown":
                o["placing_since"] = now
                changed = True
                touched += 1
                log("reaper %s: MM %s %s, biarkan placing_order (refresh)"
                    % (o.get("order_id"), _trx, _st))
                continue
            if _st == "done":
                o["status"] = "failed_api"
                o["api_error"] = "placing_order timeout, MM %s sudah sukses, adopsi trx" % _trx
                changed = True
                touched += 1
                continue
            # _st == "failed": MM jelas gagal -> aman diubah.
        o["status"] = "failed_api"
        o["api_error"] = "timeout placing_order (reaper), cek manual ke MM"
        changed = True
        touched += 1
    if changed:
        try:
            save_orders(orders)
        except Exception as e:
            log("reaper: save gagal %s" % e)
    return touched


def failed_order_credit_loop():
    """Thread latar: sapuan order gagal (DULU auto-retry 15 menit;
    Sendy 2 Des 2026 23:09: tidak ada retry lagi). Tiap
    CREDIT_SWEEP_INTERVAL detik, selesaikan order berbayar
    failed_api / failed_stock / failed_balance lewat
    _resolve_failed_paid_order (kredit dompet + tutup, TANPA order
    MM baru). Order pre-order (preorder_waiting, GXP GPY, 3 Des 2026)
    ikut disapukan lewat _resolve_preorder_waiting: satu poll per
    putaran, kirim akun kalau done, kredit penuh kalau failed,
    biarkan menunggu kalau masih processing."""
    while True:
        try:
            # S-F: penjaga in-progress — sapuan kredit (tiap putaran
            # bisa poll trx s.d. 60 detik per order) jangan tumpang
            # tindih dengan putaran berikutnya.
            if _sweep_try_acquire("failed_credit"):
                try:
                    for order in load_orders():
                        # Perawatan 22 Des 2026, skenario (f): entri
                        # korup / satu resolver yang melempar tidak
                        # boleh membatalkan seluruh putaran — sapuan
                        # PO dan reaper di bawah ikut tidak jalan
                        # tiap putaran dan order berbayar nyangkut.
                        if not isinstance(order, dict):
                            continue
                        try:
                            st = order.get("status")
                            if st in ("failed_api", "failed_stock", "failed_balance"):
                                if not _is_wallet_paid_order(order):
                                    continue
                                _resolve_failed_paid_order(order)
                            elif st == "preorder_waiting":
                                if not _is_wallet_paid_order(order):
                                    # Insiden 8 Des 2026: lewatan diam-diam di
                                    # sini menyembunyikan order GXP berbayar
                                    # yang tidak tersapu 40+ menit. Catat
                                    # supaya ketahuan di log, bukan diam.
                                    log("sapuan preorder %s: belum ada bukti bayar, lewati"
                                        % order.get("order_id"))
                                    continue
                                _resolve_preorder_waiting(order)
                        except Exception as _e:
                            log("sapuan order %s error, lanjut order "
                                "berikutnya: %s"
                                % (order.get("order_id"), _e))
                    # Sapuan PO Regular (Sendy, 6 Des 2026): jalan juga di
                    # loop ini (selalu jalan, walau QRIS dinamis mati) supaya
                    # PO tetap terpenuhi — sekali per putaran, dijaga kunci
                    # in-progress supaya tidak bentrok dengan loop 60 detik.
                    # Debit saldo menggantung karena crash (15 Des
                    # 2026): pulihkan sebelum sapuan PO supaya order
                    # yang baru ditandai bayar ikut antre dengan benar.
                    _reconcile_wallet_credits_once()
                    _reconcile_balance_debits_once()
                    po_regular_resume_once()
                    # S-G: reaper placing_order yatim (restart/pkill di
                    # tengah mm_create_order) — pulihkan tanpa menunggu
                    # pembeli kembali.
                    placing_order_reaper_once()
                finally:
                    _sweep_release("failed_credit")
        except Exception as e:
            log("sapuan order gagal error %s" % e)
        time.sleep(CREDIT_SWEEP_INTERVAL)


# Interval cek pesanan sudah dibayar tapi menunggu saldo (Sendy,
# 1 Des 2026): tiap 60 detik, bukan 15 menit, supaya begitu saldo
# reseller cukup, akun langsung dibuat tanpa menunggu lama.
PAID_WAITING_RESUME_INTERVAL = 5


def paid_waiting_resume_once():
    """Satu putaran: order awaiting_admin yang SUDAH dibayar via QRIS
    otomatis (Karuhun/iPaymu, auto_paid=True) dicoba penuhi lagi.
    Manual QRIS (auto_paid tidak ada) TIDAK ikut, karena uangnya belum
    tentu masuk dan harus dikonfirmasi admin dulu. Kalau saldo masih
    kurang, order tetap menunggu tanpa spam admin/pembeli (pesan
    peringatan hanya dikirim sekali saat pertama kali masuk
    awaiting_admin).
    Juga: order failed_balance (saldo reseller kurang saat create)
    langsung dikredit ke dompet pembeli dan ditutup (Sendy 2 Des
    2026 23:09: tidak ada retry lagi)."""
    orders = load_orders()
    for o in list(orders):
        # Perawatan 22 Des 2026, skenario (f): entri korup bukan
        # dict / tanpa order_id tidak boleh memacetkan sapuan ini.
        if not isinstance(o, dict) or not o.get("order_id"):
            continue
        if o.get("status") != "awaiting_admin":
            continue
        if not o.get("auto_paid"):
            continue
        # Order delivery-parked (T3): akun sudah dibuat, jangan fulfill
        # ulang (modal dobel). Admin kirim manual lewat admin_confirm.
        if o.get("delivery_parked"):
            continue
        # PO yang diklaim sapuan sudah antre di worker; jangan
        # antrekan ulang dengan source lama (audit 14 Des 2026:
        # _queue_fulfill merutekannya kembali ke antrean PO).
        # Perawatan 19 Des 2026, skenario (f): PO terklaim yang
        # TIDAK antre (fulfill_queued False) berarti crash/restart
        # di antara klaim sapuan dan worker jalan, atau antrean
        # gagal masuk. Dulu order itu nyangkut awaiting_admin
        # selamanya: sapuan PO hanya mengambil preorder_waiting
        # dan jalur ini melewati po_regular. Antrekan ulang dengan
        # source po_sweep (prioritas PO, bukan source bayar lama);
        # _queue_fulfill tetap menolak dobel kalau worker ternyata
        # sudah mengantrekannya.
        if o.get("fulfill_queued"):
            continue
        log("paid waiting resume %s (saldo dicek di fulfill)" % o["order_id"])
        _queue_fulfill(o["order_id"],
                       "po_sweep" if o.get("po_regular")
                       else (o.get("paid_source") or "karuhun"))
    # failed_balance: gagal terminal (saldo reseller kurang saat
    # create) — langsung dikredit ke dompet pembeli dan ditutup
    # (Sendy 2 Des 2026 23:09: tidak ada retry lagi), jangan
    # dilanjutkan walau saldo sudah cukup.
    for o in load_orders():
        if not isinstance(o, dict) or not o.get("order_id"):
            continue
        if o.get("status") != "failed_balance":
            continue
        if not _is_wallet_paid_order(o):
            continue
        _resolve_failed_paid_order(o)


_PO_SWEEP_IN_PROGRESS = [False]
_PO_SWEEP_LOCK = threading.Lock()


# ---------- KABARI SAYA (Sendy, 7 Des 2026: tiru MM) ----------
# Daftar tunggu stok: pembeli ketuk "Kabari saya kalau ready" di layar
# order yang habis, bot kabari dia begitu produk itu restock. Satu
# kali kabar, lalu namanya dihapus — daftar tidak menumpuk dan pembeli
# tidak dikabari dua kali untuk restock yang sama.
def _load_watchlist():
    d = _load_json_with_backup(STOCK_WATCHLIST_FILE, {})
    if not isinstance(d, dict):
        return {}
    out = {}
    for pid, ids in d.items():
        if isinstance(ids, list):
            out[pid] = [i for i in ids if isinstance(i, int)]
    return out


def _save_watchlist(data):
    with DATA_LOCK:
        try:
            if isinstance(_load_json(STOCK_WATCHLIST_FILE, {}), dict):
                _rotate_backup(STOCK_WATCHLIST_FILE)
        except Exception:
            pass
        _save_json(STOCK_WATCHLIST_FILE, data)


def watchlist_has(product_id, chat_id):
    if not product_id or not chat_id:
        return False
    return chat_id in _load_watchlist().get(product_id, [])


def watchlist_add(product_id, chat_id):
    """Daftarkan pembeli ke daftar tunggu produk. Balik True kalau
    baru didaftarkan, False kalau sudah ada (tidak dobel)."""
    if not product_id or not chat_id:
        return False
    with DATA_LOCK:
        data = _load_watchlist()
        ids = data.setdefault(product_id, [])
        if chat_id in ids:
            return False
        ids.append(chat_id)
        _save_watchlist(data)
        return True


def watchlist_notify_ready(product_id, product_name):
    """Kirim kabar ready ke semua pembeli di daftar tunggu produk itu,
    lalu kosongkan daftarnya (satu kali kabar). Pesan berbunyi seperti
    pengumuman umum (aturan Sendy 1 Des 2026), bukan pesan personal.
    Balik jumlah pembeli yang dikabari."""
    if product_id not in PO_REGULAR_PRODUCTS:
        return 0
    with DATA_LOCK:
        data = _load_watchlist()
        ids = list(data.get(product_id) or [])
        if not ids:
            return 0
        data[product_id] = []
        _save_watchlist(data)
    _dur = {v: k for k, v in DUR_TO_PRODUCT.items()}.get(product_id)
    _dur_label = {"1": "1 Hari", "3": "3 Hari", "7": "7 Hari"}.get(_dur)
    sent = 0
    for cid in ids:
        try:
            kb = None
            if _dur:
                kb = inline_keyboard(
                    [[("◈ Order %s" % _dur_label, "po_list:%s" % _dur,
                       "success")]])
            send_message(
                cid,
                "🔔 Stok %s sudah ready!\n\nSilakan order sekarang, "
                "stok cepat habis." % product_name,
                reply_markup=kb, _conn_kind="broadcast")
            sent += 1
        except Exception:
            continue
    return sent


# Percobaan ulang (re-test) sapuan PO (Sendy, 7 Des 2026 13:24 WIB):
# pengganti probe cron — begitu supplier restock, sapuan mencoba
# create pakai order pembeli itu sendiri, bukan akun palsu.
# PO_RETEST_INTERVAL: jeda minimum antar percobaan ulang per order
# (5 menit) supaya sapuan tidak menghantam supplier tiap menit saat
# stok memang masih habis. PO_RETEST_MIN_AGE: umur minimum batas
# belajar yang dipelajari TANPA angka katalog ('base' kosong) sebelum
# boleh dicoba lagi (10 menit) — batas yang baru dipelajari 1 menit
# lalu tidak langsung dicoba lagi.
PO_RETEST_INTERVAL = 300
PO_RETEST_MIN_AGE = 600


def _po_retest_type(order, product):
    """Tipe untuk percobaan ulang satu PO yang kedua tipenya terkunci
    batas belajar (sapuan biasa sudah menyerah lewat _resolve_tipe).
    Balik 'urut'/'acak' atau None kalau belum saatnya mencoba lagi.
    Syarat mencoba: (1) percobaan ulang terakhir order ini sudah
    >= 5 menit lalu; (2) katalog produk > 0; (3) untuk tipe yang
    dicoba, katalog NAIK dibanding angka katalog saat batas itu
    dipelajari ('base' di catatan batas) — naiknya katalog adalah
    sinyal restock; ATAU batas itu sudah berumur >= 10 menit (untuk
    batas lama tanpa 'base'). Tipe dicoba bergantian supaya restock
    di sisi mana pun ketemu (percobaan pertama pakai tipe pilihan
    pembeli). Create ke supplier adalah tesnya: berhasil -> batas
    terbuka dan akun terkirim; gagal -> tidak ada biaya (supplier
    hanya menagih kalau create berhasil), PO tetap antre."""
    if not order or not product:
        return None
    now = int(time.time())
    try:
        last = int(order.get("po_retest_at") or 0)
    except (TypeError, ValueError):
        last = 0
    if now - last < PO_RETEST_INTERVAL:
        return None
    raw = _safe_int(product.get("raw_stock"), None)
    if raw is None:
        raw = _safe_int(product.get("stock"), 0)
    if raw <= 0:
        return None
    data = load_stock_ceiling()
    pid = order.get("product")

    def _due(t):
        entry = data.get(_ceiling_key(pid, t))
        if entry is None:
            entry = data.get(pid)  # entri lama polos
        if entry is None or not _ceiling_fresh(entry):
            return False
        try:
            base = entry.get("base")
            base = None if base is None else int(base)
        except (TypeError, ValueError):
            base = None
        if base is not None:
            # Katalog naik dari base ATAU stok katalog sudah cukup
            # untuk order ini (restock kecil sesudah base raksasa
            # tetap sinyal, Sendy 14 Des 2026).
            return raw > base or raw >= int(order.get("quantity") or 0)
        try:
            age = now - int(entry.get("at") or 0)
        except (TypeError, ValueError):
            return False
        return age >= PO_RETEST_MIN_AGE

    cands = [t for t in ("urut", "acak") if _due(t)]
    if not cands:
        return None
    selected = order.get("tipe_selected") or order.get("tipe") or "urut"
    prev = order.get("po_retest_tipe")
    if prev in cands:
        others = [t for t in cands if t != prev]
        if others:
            return others[0]
        return prev
    if selected in cands:
        return selected
    return cands[0]


def po_regular_resume_once():
    """Satu putaran sapuan PO Regular (Sendy, 6 Des 2026): ambil order
    preorder_waiting + po_regular=True (tanpa trx — yang ber-trx
    dipoll _resolve_preorder_waiting), urut FIFO per (produk, tipe),
    SATU order per produk+tipe per putaran. Rotasi cepat (Sendy,
    6 Des 2026 17:30-17:32 WIB): tiap 1 menit cari Urut dan Acak
    sampai dapat (Urut dulu, kalau belum cukup Random; PO Acak
    sebaliknya). Kalau yang dapat tidak sesuai pilihan pembeli, tidak
    apa-apa — pembeli dikabari permintaan maaf sekali per order,
    karena akunnya sama saja. PO Otomatis tidak perlu dikabari
    (pembeli memang pilih fleksibel). Kalau stok
    + saldo reseller cukup untuk order paling awal, antrekan ke
    fulfill biasa (_queue_fulfill, sumber po_sweep). Kalau stok
    kurang, tetap menunggu. Kalau saldo kurang, tetap menunggu +
    kabari admin sekali. Idempoten: kunci in-progress supaya dua
    loop (60 detik + sapuan kredit) tidak menjalankan sapuan yang
    sama bersamaan."""
    with _PO_SWEEP_LOCK:
        if _PO_SWEEP_IN_PROGRESS[0]:
            return
        _PO_SWEEP_IN_PROGRESS[0] = True
    try:
        orders = load_orders()
        # Perawatan 21 Des 2026 pagi (skenario a): satu entri korup
        # bukan dict / quantity / created_at / modal_total bukan
        # angka di antrean tidak boleh memacetkan sapuan PO valid
        # di belakangnya saat restock besar datang.
        waiting = [o for o in orders
                   if isinstance(o, dict)
                   and o.get("status") == "preorder_waiting"
                   and o.get("po_regular") and not o.get("trx_id")
                   and not o.get("wallet_credited")]
        if not waiting:
            return
        # FIFO per (produk, tipe), lalu diproses menurut created_at
        # GLOBAL (bukan alfabetis antar-grup). Audit mendalam 7 Des
        # 2026, #6: urutan alfabetis membuat PO yang dibuat belakangan
        # di grup "hotmail" didahulukan atas PO yang lebih dulu di
        # grup "regular_1d". #4 (skip-ahead): dalam satu grup, PO
        # paling awal yang macet karena stok TIDAK BOLEH memacetkan
        # PO di belakangnya selamanya — lewati ke PO berikutnya dalam
        # grup yang sama (cadangan modal PO yang dilewati tetap
        # dihitung lewat before_created_at, jadi gilirannya tidak
        # dicuri). Tetap SATU PO yang diantrekan per (produk, tipe)
        # per putaran, supaya sapuan tidak membanjiri fulfill.
        groups = {}
        for o in waiting:
            key = (o.get("product"), o.get("tipe") or "urut")
            groups.setdefault(key, []).append(o)
        for key in groups:
            groups[key].sort(key=lambda x: (_safe_int(x.get("created_at"), 0),
                                            str(x.get("order_id") or "")))
        candidates = []
        for key in groups:
            candidates.extend(groups[key])
        candidates.sort(key=lambda x: (_safe_int(x.get("created_at"), 0),
                                       str(x.get("order_id") or "")))
        # Saldo live sekali per putaran.
        acc = mm_get_account()
        if not acc.get("ok"):
            return
        live_balance = _safe_int(
            ((acc.get("json") or {}).get("data") or {}).get("balance"), 0)
        products = get_products(force=True)
        if products is None:
            return
        # Audit mendalam 7 Des 2026, #5: modal PO yang sudah
        # diantrekan putaran ini harus dikurangkan dari saldo bebas
        # PO berikutnya — kalau tidak, dua PO bisa diantrekan
        # melebihi saldo dan yang kedua gagal di supplier.
        # Audit mendalam kedua 7 Des 2026, #6: kunci antrean per
        # PRODUK saja (dulu per produk+tipe — PO "otomatis" grup
        # sendiri, dua PO bisa diantrekan untuk stok fisik yang
        # sama) + jangan antrekan PO baru kalau masih ada order
        # produk itu yang sedang dipenuhi (awaiting_admin /
        # placing_order berbayar — lintas putaran). Unit yang sudah
        # dijanjikan putaran ini juga dilacak per produk.
        # Sendy 14 Des 2026: sapuan lama hanya mengantrekan SATU PO
        # per produk per menit, stok restock keburu habis disapu
        # reseller lain. Sekarang semua PO yang stok + saldo bebasnya
        # cukup diantrekan sekaligus dalam satu putaran (FIFO tetap),
        # unit order yang sedang dipenuhi dihitung sebagai komitmen
        # supaya tidak mengantrekan melebihi stok.
        _committed_this_sweep = 0
        _committed_units = {}
        # Komitmen per tipe (perawatan 18 Des 2026): restock terbagi
        # Urut 300 + Acak 300 dulu hanya mengantrekan sisi Urut,
        # karena komitmen total produk dikurangkan dari stok efektif
        # tipe pertama terus-menerus dan sapuan tidak pernah pindah
        # ke Acak yang masih penuh. Sekarang komitmen dilacak per
        # tipe; total produk tetap dibatasi katalog di bawah.
        # Order terkomitmen yang tipenya belum konkret (otomatis)
        # dihitung ke kedua tipe: belum tahu pool mana yang dipakai.
        _committed_tipe = {}
        for _o2 in orders:
            if (isinstance(_o2, dict)
                    and _o2.get("status") in ("awaiting_admin", "placing_order")
                    and _o2.get("auto_paid")):
                _pid2 = _o2.get("product")
                _q2 = max(0, _safe_int(_o2.get("quantity"), 0))
                _committed_units[_pid2] = (
                    _committed_units.get(_pid2, 0) + _q2)
                _t2 = _o2.get("tipe")
                for _tt in ((_t2,) if _t2 in ("urut", "acak")
                            else ("urut", "acak")):
                    _committed_tipe[(_pid2, _tt)] = (
                        _committed_tipe.get((_pid2, _tt), 0) + _q2)
        for o in candidates:
            _key = o.get("product")
            product = find_product(products, o.get("product"))
            if product is None:
                continue
            qty = max(0, _safe_int(o.get("quantity"), 0))
            if qty <= 0:
                continue
            # Stok efektif pakai saldo bebas (live - cadangan PO yang
            # dibayar lebih dulu; PO sendiri tidak dihitung) dikurangi
            # modal PO yang sudah diantrekan putaran ini.
            _free = live_balance - po_committed_modal(
                exclude_order_id=o.get("order_id"),
                before_created_at=_safe_int(o.get("created_at"), 0))
            # Modal kandidat yang baru diantrekan sudah terhitung di
            # po_committed_modal (statusnya awaiting_admin), jangan
            # dikurangkan dua kali (audit 14 Des 2026).
            # Rotasi cepat (Sendy, 6 Des 2026 17:30-17:32 WIB): tiap
            # 1 menit cari Urut dan Acak sampai dapat (Urut dulu,
            # kalau belum cukup Random; PO Acak sebaliknya). Pilihan
            # pembeli dibaca dari tipe_selected (order lama tanpa
            # field itu jatuh ke tipe tercatat). PO Otomatis (Sendy,
            # 6 Des 2026 03:08 WIB) sudah fleksibel sejak awal.
            if _domain_cap_blocks(o.get("product"),
                                  o.get("domain") or "otomatis", qty):
                # PO domain spesifik kering dilewati, fokus pembeli
                # lain (Sendy 15 Des 2026). Kalau stok otomatis
                # cukup, arahkan lagi pindah otomatis maks 1x/24 jam
                # selama belum menolak.
                _maybe_warn_po_domain_restock(o, product, _free)
                continue
            _sel = o.get("tipe_selected") or o.get("tipe") or "urut"
            _po_tipe, _sw = _resolve_tipe(
                product, qty, _sel, _free,
                committed={t: _committed_tipe.get((_key, t), 0)
                           for t in ("urut", "acak")})
            _is_retest = False
            if _po_tipe is None:
                # 7 Des 2026 (Sendy: matikan probe cron): kedua tipe
                # terkunci batas belajar — coba lagi pakai order
                # pembeli itu sendiri kalau sudah saatnya (katalog
                # naik / batas sudah tua). Bukan akun palsu, bukan
                # saldo keluar: create gagal tidak dipungut biaya.
                _po_tipe = _po_retest_type(o, product)
                if _po_tipe is None:
                    continue
                _is_retest = True
                _sw = _sel if (_po_tipe != _sel
                               and _sel in ("urut", "acak")) else None
            if _is_retest:
                _eff = effective_stock(product, _free, _po_tipe,
                                       ignore_ceiling=True)
            else:
                _eff = effective_stock(product, _free, _po_tipe)
            # Sisi tipe yang dipilih harus masih muat sesudah komitmen
            # tipe itu, dan total terkomitmen produk tidak boleh
            # melebihi katalog (tanpa batas belajar, stok efektif
            # tiap tipe sama dengan total katalog, jadi tanpa batas
            # total ini sapuan bisa mengantrekan katalog dua kali).
            _catalog = _safe_int(product.get("raw_stock"), None)
            if _catalog is None:
                _catalog = _safe_int(product.get("stock"), 0)
            if (_eff - _committed_tipe.get((_key, _po_tipe), 0) < qty
                    or _committed_units.get(_key, 0) + qty > _catalog):
                continue
            _need = _safe_int(o.get("modal_total"), 0)
            if _need <= 0:
                _need = qty * (MODAL_PER_ACCOUNT.get(_key) or 0)
            if _free < _need:
                _po_alert_balance_once(o)
                continue
            # Giliran tiba: antrekan ke fulfill biasa.
            fresh = find_order(load_orders(), o.get("order_id"))
            if not fresh or fresh.get("status") != "preorder_waiting":
                continue
            with DATA_LOCK:
                # Audit mendalam 7 Des 2026, #10: flip antrean ->
                # awaiting_admin dalam lock yang sama dengan batal PO
                # dan klaim fulfill, supaya PO tidak dibatalkan dan
                # dipenuhi bersamaan.
                _f2 = find_order(load_orders(), o.get("order_id"))
                if not _f2 or _f2.get("status") != "preorder_waiting":
                    continue
                _f2["status"] = "awaiting_admin"
                _f2["auto_paid"] = True
                # Kunci tipe konkret yang dikirim ke supplier (PO Otomatis
                # yang tadi fleksibel sekarang jadi Urut/Acak).
                _f2["tipe"] = _po_tipe
                if _is_retest:
                    # Percobaan ulang: worker fulfill mengabaikan batas
                    # belajar di pra-cek stok (create supplier yang
                    # memutuskan). Flag dipakai sekali saja.
                    # po_retest_at dicatat DI SINI, dalam save klaim yang
                    # sama sebelum _queue_fulfill (perawatan 16 Des
                    # 2026): dulu dicatat sesudah queue, kalah race versi
                    # dengan worker fulfill yang menyimpan berkali-kali,
                    # save-nya dibuang diam-diam oleh penjaga _v, jeda
                    # 5 menit tidak pernah berlaku, dan sapuan
                    # menghantam create supplier tiap ~8 detik
                    # (order PO 10 akun, 224x fade_qris gagal).
                    _f2["po_retest"] = True
                    _f2["po_retest_tipe"] = _po_tipe
                    _f2["po_retest_at"] = int(time.time())
                _f2["po_balance_warned"] = False
                if not _f2.get("paid_source"):
                    _f2["paid_source"] = "po_sweep"
                save_one_order(_f2)
                fresh = _f2
            if _queue_fulfill(fresh["order_id"], "po_sweep"):
                _committed_units[_key] = _committed_units.get(_key, 0) + qty
                _committed_tipe[(_key, _po_tipe)] = (
                    _committed_tipe.get((_key, _po_tipe), 0) + qty)
                _committed_this_sweep += _need
                # po_retest_at sudah dicatat saat klaim di atas, jangan
                # tulis lagi di sini (race versi dengan worker).
                # Tipe yang dapat tidak sesuai pilihan pembeli: kirim
                # permintaan maaf saja (Sendy, 6 Des 2026 17:32 WIB),
                # sekali per order (flag tipe_switch_noted dipakai
                # ulang supaya pembeli tidak dikabari dua kali kalau
                # gerbang bayar sudah kirim kalimat pindah tipe).
                # PO Otomatis tidak perlu dikabari.
                if _sw and _sel != "otomatis":
                    _send_po_tipe_apology(
                        fresh.get("buyer_chat_id"), fresh, _sw, _po_tipe)
            else:
                # Fulfill tidak jadi diantrekan: kembalikan ke
                # antrean, KECUALI order sudah diantrekan/diproses
                # thread lain (jangan rebut gilirannya).
                _back = find_order(load_orders(), fresh["order_id"])
                if (_back and _back.get("status") == "awaiting_admin"
                        and not _back.get("fulfill_queued")
                        and _back.get("order_id") not in FULFILL_IN_PROGRESS):
                    _back["status"] = "preorder_waiting"
                    _back["po_retest"] = False
                    save_one_order(_back)
    finally:
        with _PO_SWEEP_LOCK:
            _PO_SWEEP_IN_PROGRESS[0] = False


def paid_waiting_resume_loop():
    """Thread latar: cek tiap 60 detik order sudah dibayar tapi
    menunggu saldo. Jalan hanya kalau ada QRIS dinamis (Karuhun atau
    iPaymu), karena hanya order otomatis yang bisa auto_paid."""
    if not is_dynamic_enabled():
        return
    while True:
        try:
            paid_waiting_resume_once()
            # Sapuan PO Regular: jalan tiap 15 detik dan langsung
            # saat bot nyala (Sendy 14 Des 2026, stok restock cepat
            # habis disapu reseller lain).
            po_regular_resume_once()
        except Exception as e:
            log("paid waiting resume error %s" % e)
        time.sleep(PAID_WAITING_RESUME_INTERVAL)


DEFAULT_PREFS = {"workspace": "regular_1d",
                 "domain": "otomatis", "password": "", "tipe": "otomatis",
                 "lang": "id"}


def load_prefs():
    return _load_json(PREFS_FILE, {})


def save_prefs(prefs):
    _save_json(PREFS_FILE, prefs)


# ---- Channel Telegram toko (Sendy, 7 Des 2026) ----
# Bot TIDAK BISA membuat channel, hanya Sendy dari akun Telegram-nya.
# channel_id disimpan sebagai kunci TOP-LEVEL di prefs.json supaya
# tidak bentrok dengan kunci per-pengguna (chat_id numerik) di file
# yang sama.
# BEDAKAN DARI BOT (Sendy, 7 Des 2026 14:23 + 14:25 WIB): channel punya
# nama, foto, dan deskripsi SENDIRI, JANGAN disamakan dengan bot dan
# JANGAN kembalikan ke versi megaphone PROMO sebelumnya. Nama:
# "📢 BELI GSUITE PREMIUM CHANNEL". Foto: channel_avatar.png (versi
# polesan foto bot: karakter sama — lingkaran biru + pesawat kertas
# putih + tulisan BELI GSUITE PREMIUM — tapi latar navy gelap, tulisan
# putih, ring emas di lingkaran, subtext "CHANNEL" emas). Deskripsi di
# bawah ini teks PERSIS dari Sendy.
CHANNEL_TITLE = "📢 BELI GSUITE PREMIUM CHANNEL"
CHANNEL_AVATAR_FILE = os.path.join(BASE_DIR, "channel_avatar.png")
CHANNEL_DESCRIPTION = (
    "Channel info resmi BELI GSUITE PREMIUM — tempat pengumuman promo, "
    "stok ready, giveaway, dan testimoni. Ini bukan bot order. Order "
    "akun tetap lewat @Bahangarapan_bot.")


# Channel toko (Sendy, 7 Des 2026 14:20 WIB): SUDAH dibuat Sendy,
# @bahangarapan_channel, bot administrator dengan can_change_info=True.
# Nama, foto, dan deskripsi SUDAH dibedakan manual via Bot API
# (14:23 + 14:25 WIB): nama "📢 BELI GSUITE PREMIUM CHANNEL", foto
# channel_avatar.png versi polesan foto bot, deskripsi baru, plus pesan
# sambutan sudah dipost dan dipin. Nilai di bawah ini adalah DEFAULT
# supaya posting langsung jalan begitu deploy tanpa harus jalankan Set
# Channel dulu; channel_id yang tersimpan di prefs.json selalu menang
# atas default ini.
DEFAULT_CHANNEL_ID = -1005769320316


def get_channel_id():
    """ID channel toko: nilai tersimpan di prefs.json kalau ada, kalau
    belum ada pakai default channel Sendy (-1005769320316)."""
    try:
        prefs = load_prefs()
        cid = (prefs or {}).get("channel_id")
    except Exception:
        return DEFAULT_CHANNEL_ID
    if cid is None:
        return DEFAULT_CHANNEL_ID
    if isinstance(cid, str):
        cid = cid.strip()
        return cid or DEFAULT_CHANNEL_ID
    return cid


def set_channel_id(channel_id):
    """Simpan ID channel sebagai kunci top-level di prefs.json."""
    with DATA_LOCK:
        prefs = load_prefs()
        prefs["channel_id"] = channel_id
        save_prefs(prefs)
    return channel_id


def post_to_channel(text):
    """Kirim teks ke channel toko (saluran tambahan, teks sama persis
    seperti broadcast ke pengguna). Channel selalu terkonfigurasi
    (default -1005769320316 kalau prefs.json belum punya channel_id);
    kalau pengiriman gagal, kembalikan dict gagal tanpa melempar."""
    channel_id = get_channel_id()
    if not channel_id:
        return {"ok": False, "reason": "no_channel"}
    try:
        return tg_call("sendMessage",
                       {"chat_id": channel_id, "text": text})
    except Exception as e:
        log("post_to_channel gagal: %s" % e)
        return {"ok": False, "description": str(e)}


def _channel_avatar_bytes():
    """Baca foto channel dari channel_avatar.png di folder bot (bukan
    foto profil bot — channel dibedakan dari bot, Sendy 14:23 WIB).
    Balik bytes atau None kalau file tidak ada / tidak bisa dibaca."""
    try:
        with open(CHANNEL_AVATAR_FILE, "rb") as f:
            return f.read()
    except Exception as e:
        log("baca channel_avatar.png gagal: %s" % e)
        return None


def _channel_apply_photo(channel_id):
    """Atur foto channel dari channel_avatar.png. Balik (ok, catatan):
    catatan berisi keterangan error Telegram kalau ada."""
    data = _channel_avatar_bytes()
    if not data:
        return False, "file channel_avatar.png tidak ditemukan di folder bot"
    try:
        res = _send_multipart("setChatPhoto", channel_id, "photo",
                              "channel_avatar.png", data, "image/png")
    except Exception as e:
        log("setChatPhoto gagal: %s" % e)
        return False, str(e)
    if (res or {}).get("ok"):
        return True, ""
    return False, (res or {}).get("description") or ""


def _channel_apply_title(channel_id):
    """Atur nama channel jadi CHANNEL_TITLE. Balik (ok, catatan)."""
    try:
        res = tg_call("setChatTitle",
                      {"chat_id": channel_id, "title": CHANNEL_TITLE})
    except Exception as e:
        log("setChatTitle gagal: %s" % e)
        return False, str(e)
    if (res or {}).get("ok"):
        return True, ""
    return False, (res or {}).get("description") or ""


def _channel_apply_description(channel_id):
    """Atur deskripsi channel. Balik (ok, catatan)."""
    try:
        res = tg_call("setChatDescription",
                      {"chat_id": channel_id,
                       "description": CHANNEL_DESCRIPTION})
    except Exception as e:
        log("setChatDescription gagal: %s" % e)
        return False, str(e)
    if (res or {}).get("ok"):
        return True, ""
    return False, (res or {}).get("description") or ""


def channel_set_start(chat_id):
    """Mulai alur Set Channel (admin): minta ketik @username channel."""
    clear_state(chat_id)
    set_state(chat_id, input_state="channel_input")
    send_message(chat_id,
                 "📢 Set Channel\n\n"
                 "Channel saat ini: %s\n"
                 "Ketik @username channel toko.\n"
                 "Contoh: @namachannel\n\n"
                 "Bot harus sudah jadi admin di channel itu supaya bisa "
                 "kirim pesan dan ubah info channel." % get_channel_id())


def channel_set_finish(chat_id, username):
    """Verifikasi channel lewat getChat (tanpa kirim pesan tes), simpan
    channel_id, lalu OTOMATIS atur nama + foto + deskripsi channel
    (nilai beda dari bot, Sendy 14:23 WIB). Kalau getChat gagal,
    JANGAN simpan dan biarkan admin ketik lagi. Kalau setChatTitle /
    setChatPhoto / setChatDescription gagal, laporkan dengan jelas
    bahwa Sendy harus memberi bot hak ubah info channel; channel_id
    TETAP tersimpan supaya posting tetap bisa jalan."""
    username = (username or "").strip()
    if username and not username.startswith("@"):
        username = "@" + username
    res = tg_call("getChat", {"chat_id": username})
    if not (res or {}).get("ok"):
        send_message(chat_id,
                     "Channel %s tidak ditemukan atau bot tidak bisa melihatnya.\n"
                     "Pastikan username benar dan bot sudah ditambahkan ke channel itu, "
                     "lalu ketik lagi username-nya." % username)
        return False
    result = (res or {}).get("result") or {}
    channel_id = result.get("id")
    title = result.get("title") or username
    if not channel_id:
        send_message(chat_id,
                     "Channel %s tidak bisa dipakai (Telegram tidak mengembalikan ID channel).\n"
                     "Coba lagi nanti." % username)
        return False
    set_channel_id(channel_id)
    clear_state(chat_id)
    title_ok, title_note = _channel_apply_title(channel_id)
    photo_ok, photo_note = _channel_apply_photo(channel_id)
    desc_ok, desc_note = _channel_apply_description(channel_id)
    lines = ["✅ Channel sudah diatur: %s (%s)" % (title, username),
             "Channel ID tersimpan. Promo mingguan dan kabar stok ready sekarang juga dikirim ke channel ini.",
             "",
             "📣 Nama channel: %s" % ("berhasil diatur jadi %s." % CHANNEL_TITLE
                                      if title_ok else "belum berhasil diatur."),
             "🖼 Foto channel: %s" % ("berhasil diatur dari channel_avatar.png."
                                      if photo_ok else "belum berhasil diatur."),
             "📝 Deskripsi channel: %s" % ("berhasil diatur."
                                           if desc_ok else "belum berhasil diatur.")]
    if not (title_ok and photo_ok and desc_ok):
        lines += ["",
                  "Supaya nama, foto, dan deskripsi bisa diatur otomatis, beri bot hak \"Change channel info\" di channel ini: "
                  "buka pengaturan channel, tambahkan bot sebagai admin, lalu nyalakan hak ubah info channel. "
                  "Setelah itu tap 📢 Set Channel lagi.",
                  "Channel ID tetap tersimpan, posting ke channel tetap jalan selama bot bisa kirim pesan."]
        if title_note:
            lines.append("Nama: %s" % title_note)
        if photo_note:
            lines.append("Foto: %s" % photo_note)
        if desc_note:
            lines.append("Deskripsi: %s" % desc_note)
    send_message(chat_id, "\n".join(lines))
    return True


def get_prefs(chat_id):
    prefs = load_prefs()
    p = dict(DEFAULT_PREFS)
    p.update(prefs.get(str(chat_id)) or {})
    return p


def save_pref(chat_id, key, value):
    # Load-modify-save dibungkus DATA_LOCK (audit 2 Des 2026, S16).
    with DATA_LOCK:
        prefs = load_prefs()
        p = prefs.get(str(chat_id)) or dict(DEFAULT_PREFS)
        p[key] = value
        prefs[str(chat_id)] = p
        save_prefs(prefs)
        return p


# ---------------- Mode bahasa Inggris (Sendy 11 Des 2026 20:08 WIB) ----------------
# Pilihan bahasa per pengguna disimpan di prefs.json kunci "lang"
# ("id" default untuk semua pengguna lama/baru, "en" kalau dipilih).
# Default ID berperilaku PERSIS seperti bot sebelum fitur ini.
# Arsitektur dua lapis, sengaja minim sentuhan ke logika:
# 1) STRINGS + t(chat_id, kunci) untuk layar inti (beranda, menu,
#    layar Bahasa). Kunci hilang di EN jatuh ke ID, tidak crash,
#    tidak menampilkan kunci mentah.
# 2) PHRASES_EN: jaring pengaman frasa Indonesia -> Inggris yang
#    diterapkan di jalur kirim (send_message/edit/caption/markup/
#    jawaban callback) HANYA untuk penerima berbahasa EN. Teks ke
#    admin dan channel TIDAK pernah diterjemahkan. Dengan begitu
#    semua teks pembeli (order, bayar, notifikasi, broadcast per
#    penerima) ikut bahasa tanpa mengubah logika pembayaran dsb.
# Callback data lama tidak berubah; hanya callback baru:
# "language", "lang:id", "lang:en".

STRINGS = {
    "id": {
        "menu_order": "⚡ Beli",
        "menu_preorder": "◇ Pre-Order",
        "menu_balance": "💰 Saldo Saya",
        "menu_subscription": "◇ Langganan",
        "menu_info": "◈ Info",
        "menu_account": "👤 Akun Saya",
        "menu_language": "🌐 Bahasa / Language",
        "menu_settings": "⚙️ Setting Akun",
        "menu_giveaway": "🎁 Giveaway",
        "back": "« Kembali",
        "lang_title": "🌐 Pilih Bahasa / Choose Language",
        "lang_body": "Pilih bahasa tampilan bot. Pilihanmu tersimpan dan bisa diganti kapan saja.\n\nChoose the bot display language. Your choice is saved and can be changed anytime.",
        "lang_id_btn": "🇮🇩 Bahasa Indonesia",
        "lang_en_btn": "🇬🇧 English",
        "welcome_hello": "Halo {name} ✦",
        "welcome_balance": "◈ Saldo Saya: <b>{balance}</b>",
        "welcome_stock_head": "<blockquote>✦ Stok ❞</blockquote>",
        "welcome_price_head": "<blockquote>✦ Harga ❞</blockquote>",
        "welcome_regular_from": "◇ Regular mulai <b>{price}</b>/akun",
        "welcome_gacha_price": "◇ GSuite Gacha 0,5-10 Hari — {price}/akun (umur undian, tanpa garansi)",
        "welcome_hotmail_price": "◇ Hotmail <b>{price}</b>/akun",
        "welcome_gxp_price": "◇ GSuite Special <b>{price}</b>/akun",
        "welcome_stats_head": "<blockquote>✦ Statistik ❞</blockquote>",
        "welcome_stats_orders": "◈ <b>{orders}</b> order • <b>{users}</b> user",
        "welcome_stats_created": "◈ <b>{created}</b> akun dibuat",
        "stock_regular_1d": "Regular 1 HARI",
        "stock_regular_3d": "Regular 3 HARI",
        "stock_regular_7d": "Regular 7 HARI",
        "stock_out": "❌ Habis",
        "stock_paused": "⏸ Dijeda",
        "stock_po_suffix": " (bisa Pre-Order)",
        "you": "Kamu",
    },
    "en": {
        "menu_order": "⚡ Buy",
        "menu_preorder": "◇ Pre-Order",
        "menu_balance": "💰 My Balance",
        "menu_subscription": "◇ Subscription",
        "menu_info": "◈ Info",
        "menu_account": "👤 My Account",
        "menu_language": "🌐 Language",
        "menu_settings": "⚙️ Account Settings",
        "menu_giveaway": "🎁 Giveaway",
        "back": "« Back",
        "lang_title": "🌐 Pilih Bahasa / Choose Language",
        "lang_body": "Pilih bahasa tampilan bot. Pilihanmu tersimpan dan bisa diganti kapan saja.\n\nChoose the bot display language. Your choice is saved and can be changed anytime.",
        "lang_id_btn": "🇮🇩 Bahasa Indonesia",
        "lang_en_btn": "🇬🇧 English",
        "welcome_hello": "Hello {name} ✦",
        "welcome_balance": "◈ My Balance: <b>{balance}</b>",
        "welcome_stock_head": "<blockquote>✦ Stock ❞</blockquote>",
        "welcome_price_head": "<blockquote>✦ Prices ❞</blockquote>",
        "welcome_regular_from": "◇ Regular from <b>{price}</b>/account",
        "welcome_gacha_price": "◇ GSuite Gacha 0.5-10 Days — {price}/account (random lifetime, no warranty)",
        "welcome_hotmail_price": "◇ Hotmail <b>{price}</b>/account",
        "welcome_gxp_price": "◇ GSuite Special <b>{price}</b>/account",
        "welcome_stats_head": "<blockquote>✦ Statistics ❞</blockquote>",
        "welcome_stats_orders": "◈ <b>{orders}</b> orders • <b>{users}</b> users",
        "welcome_stats_created": "◈ <b>{created}</b> accounts created",
        "stock_regular_1d": "Regular 1 DAY",
        "stock_regular_3d": "Regular 3 DAYS",
        "stock_regular_7d": "Regular 7 DAYS",
        "stock_out": "❌ Out of stock",
        "stock_paused": "⏸ Paused",
        "stock_po_suffix": " (Pre-Order available)",
        "you": "You",
    },
}

_LANG_CACHE = {"path": None, "mtime": None, "map": {}}


def _lang_map():
    """Peta chat_id(str) -> lang dari prefs.json, di-cache per mtime
    supaya jalur kirim tidak membaca file tiap pesan. Gagal baca =
    peta kosong (semua ID), tidak pernah melempar."""
    try:
        path = PREFS_FILE
        mtime = os.path.getmtime(path)
    except Exception:
        return {}
    if _LANG_CACHE["path"] == path and _LANG_CACHE["mtime"] == mtime:
        return _LANG_CACHE["map"]
    try:
        prefs = load_prefs() or {}
        lang_map = {}
        for cid, p in prefs.items():
            if isinstance(p, dict) and p.get("lang") == "en":
                lang_map[str(cid)] = "en"
    except Exception:
        lang_map = {}
    _LANG_CACHE.update({"path": path, "mtime": mtime, "map": lang_map})
    return lang_map


def user_lang(chat_id):
    """Bahasa pengguna: "en" hanya kalau tersimpan eksplisit di
    prefs, selain itu "id". Chat grup/channel selalu "id".
    Admin mengikuti pilihannya sendiri (Sendy 11 Des 2026 20:26 WIB:
    dia coba pindah ke Inggris malah mental tetap Indonesia karena
    admin dipaksa ID; pemilik bot harus bisa ganti bahasa juga).
    Default admin tetap ID sampai dia sendiri memilih EN."""
    try:
        cid = int(chat_id)
    except Exception:
        return "id"
    if cid <= 0:
        return "id"
    return _lang_map().get(str(cid), "id")


def t(chat_id, key, **fmt):
    """Ambil string UI sesuai bahasa pengguna. Kunci hilang di EN
    jatuh ke ID; kunci tidak dikenal sama sekali balik apa adanya
    (tidak crash). Placeholder {nama} identik ID/EN."""
    lang = user_lang(chat_id)
    s = STRINGS.get(lang, {}).get(key)
    if s is None:
        s = STRINGS["id"].get(key, key)
    if fmt:
        try:
            return s.format(**fmt)
        except Exception:
            return s
    return s


# Frasa Indonesia -> Inggris untuk jaring pengaman jalur kirim.
# Urutan penerapan: frasa terpanjang dulu (diurutkan saat dipakai).
# JANGAN masukkan frasa yang bisa menabrak nama produk/email/akun
# (mis. kata tunggal umum yang muncul di alamat email pembeli).
PHRASES_EN = {
    '🎲 GSuite Gacha 0,5-10 Hari (BETA)': '🎲 GSuite Gacha 0.5-10 Days (BETA)',
    '◇ GSuite Regular (Paling Laris) 🔥': '◇ GSuite Regular (Best Seller) 🔥',
    '◇ GSuite Gacha 0,5-10 Hari': '◇ GSuite Gacha 0.5-10 Days',
    'Harga: Rp320/akun': 'Price: Rp320/account',
    'Umurnya undian, bisa setengah hari, bisa sampai 10 hari. Dapat umur panjang berarti hemat besar dibanding Regular 7 Hari Rp880.': 'The lifetime is random, from half a day up to 10 days. A long lifetime means big savings compared with Regular 7 Days at Rp880.',
    '⚠️ Baca dulu sebelum beli:': '⚠️ Read this before buying:',
    '• Umur akun tidak bisa dipilih.': '• The account lifetime cannot be chosen.',
    '• Domain dan password acak.': '• Random domain and password.',
    '• Tanpa garansi. Akun mati cepat tidak diganti dan tidak dikembalikan.': '• No warranty. Accounts that die early are not replaced or refunded.',
    '• Tidak bisa diperpanjang.': '• Cannot be extended.',
    '• Jangan simpan file penting di akun ini.': '• Do not store important files in this account.',
    'Butuh umur pasti? Pilih GSuite Regular 1, 3, atau 7 Hari.': 'Need a guaranteed lifetime? Choose GSuite Regular 1, 3, or 7 Days.',
    '🎲 Gacha 0,5-10 Hari': '🎲 Gacha 0.5-10 Days',
    'Umur undian 0,5-10 hari, tanpa garansi': 'Random lifetime 0.5-10 days, no warranty',
    'Akun dikirim begitu admin supplier mengirimnya, bisa makan waktu (bukan 1-4 menit seperti order biasa). Bot akan kabari kamu begitu akun sudah terkirim, jangan buat pesanan baru.': "Accounts are delivered once the supplier admin sends them, this can take time (not 1-4 minutes like a normal order). The bot will notify you once the accounts are delivered, please don't create a new order.",
    '<i>PRE-ORDER: bayar dulu, akun dikirim begitu admin supplier mengirimnya. Bisa makan waktu, bukan 1-4 menit. Kalau dibatalkan admin, uang balik penuh ke dompet kamu.</i>': '<i>PRE-ORDER: pay first, accounts are delivered once the supplier admin sends them. This can take time, not 1-4 minutes. If cancelled by the admin, your money is refunded in full to your wallet.</i>',
    'Saldo dipakai untuk bayar order (pilih "Bayar pakai Saldo"\ndi layar pilih bayar) dan menerima refund otomatis kalau\norder yang dibayar pakai saldo gagal di supplier.': 'Your balance is used to pay for orders (choose "Pay with Balance"\non the payment screen) and to receive automatic refunds if\nan order paid with balance fails at the supplier.',
    '⚠️ QRIS Otomatis sedang tidak bisa dipakai. QRIS Manual dijeda setiap hari jam 07:00–15:00 WIB, aktif lagi jam 15:00 WIB. Silakan coba lagi nanti atau batalkan.': '⚠️ Automatic QRIS cannot be used right now. Manual QRIS is paused daily 07:00–15:00 WIB and resumes at 15:00 WIB. Please try again later or cancel.',
    'Bot order ulang otomatis saat jatuh tempo, dengan email baru, dan bayar dari saldo. Saldo kurang -> siklus dilewati, dicoba lagi siklus berikutnya.': 'The bot reorders automatically when due, with a new email, paid from your balance. Insufficient balance -> the cycle is skipped and retried next cycle.',
    'Stok sedang habis, pesananmu otomatis jadi Pre-Order. Begitu stok ready, akun langsung dikirim. Batalkan kapan saja, uang kembali penuh ke dompet.': 'Stock is currently out, your order automatically becomes a Pre-Order. Once stock is ready, the accounts are delivered right away. Cancel anytime for a full refund to your wallet.',
    '• Akun tidak boleh dipakai untuk spam, penipuan, atau pelanggaran lain. Kalau disalahgunakan, akun bisa dibekukan atau dihapus tanpa ganti rugi.': '• Accounts must not be used for spam, fraud, or other violations. If misused, the account may be frozen or deleted without compensation.',
    'Sekali atur, bot order ulang otomatis tiap masa aktif habis, dengan email baru. Bayar dari saldo kamu, tidak perlu order manual lagi.': 'Set it once and the bot automatically reorders every time the active period ends, with a new email. Paid from your balance, no manual ordering needed.',
    '• ❌ Tidak bisa dipakai untuk mengaitkan pembayaran (misal GoPay, Google Pay) — batasan Google Workspace, bukan kerusakan akun': '• ❌ Cannot be used to link payments (e.g. GoPay, Google Pay) — a Google Workspace limitation, not an account defect',
    '🪙 Crypto — USDT / USDC\nBayar dari dompet crypto (BNB, Polygon, Arbitrum, Base), akun langsung dibuat otomatis setelah bayar.': '🪙 Crypto — USDT / USDC\nPay from your crypto wallet (BNB, Polygon, Arbitrum, Base), accounts are created automatically after payment.',
    'Pre-Order berlaku untuk semua durasi (1, 3, dan 7 Hari) yang sedang habis. Yang masih ada stok bisa dibeli langsung.': 'Pre-Order applies to all durations (1, 3, and 7 Days) that are out of stock. Those still in stock can be bought directly.',
    '⚠️ QRIS Otomatis sedang tidak bisa dipakai. QRIS Manual sudah tidak tersedia. Silakan coba lagi nanti atau batalkan.': '⚠️ Automatic QRIS cannot be used right now. Manual QRIS is no longer available. Please try again later or cancel.',
    'Kalau tidak mau menunggu restock, GSuite Special (Support Payment) masih bisa dipesan, akun dikirim begitu siap.': "If you don't want to wait for restock, GSuite Special (Support Payment) can still be ordered, accounts are delivered once ready.",
    'Pilih produk. Bot akan order ulang otomatis tiap habis masa aktif, dengan email baru, dan bayar dari saldo kamu.': 'Choose a product. The bot will automatically reorder each time the active period ends, with a new email, paid from your balance.',
    'Biar akun cepat dikirim, mau pindah ke Otomatis? Bot pilihkan domain lain yang stoknya cukup. Kalau tetap mau': 'So the accounts can be delivered faster, would you like to switch to Automatic? The bot will pick another domain with enough stock. If you still want',
    'gagal diproses supplier, bot sedang mengecek statusnya. Kalau terbukti gagal, uangnya masuk ke dompet kamu.': 'failed to be processed by the supplier, the bot is checking its status. If it is confirmed failed, your money goes into your wallet.',
    'QRIS Manual dijeda setiap hari jam 07:00–15:00 WIB, aktif lagi jam 15:00 WIB. Silakan pakai QRIS Otomatis.': 'Manual QRIS is paused daily 07:00–15:00 WIB and resumes at 15:00 WIB. Please use Automatic QRIS.',
    'Siap, domain diganti ke Otomatis. Bot coba lagi sebentar lagi, akun dikirim begitu dapat dari domain lain.': 'Done, the domain is switched to Automatic. The bot will try again shortly, accounts are delivered once obtained from another domain.',
    'Silakan kirim screenshot bukti bayar di chat ini. Admin akan konfirmasi, baru bot buatkan akun otomatis.': 'Please send a screenshot of your payment proof in this chat. The admin will confirm, then the bot creates your accounts automatically.',
    '✅ Testimoni kamu sudah terkirim dan menunggu persetujuan admin. Terima kasih sudah berbagi pengalaman!': '✅ Your testimonial has been sent and is waiting for admin approval. Thank you for sharing your experience!',
    'Domain dipakai untuk akun GSuite yang dibuat. Kalau pilih\nOtomatis, supplier yang pilihkan domainnya.': 'The domain is used for the GSuite accounts created. If you choose\nAutomatic, the supplier picks the domain for you.',
    'dibayar pakai saldo. Bot sedang buatkan akun ke supplier, tunggu 1-4 menit, jangan buat pesanan baru.': "was paid with balance. The bot is creating your accounts with the supplier, please wait 1-4 minutes and don't create a new order.",
    'dikonfirmasi admin. Bot sedang buatkan akun ke supplier, tunggu 1-4 menit, jangan buat pesanan baru.': "was confirmed by the admin. The bot is creating your accounts with the supplier, please wait 1-4 minutes and don't create a new order.",
    '• Admin tidak bertanggung jawab atas kerugian akibat akun suspend, banned, atau direset oleh Google': '• The admin is not responsible for losses due to accounts being suspended, banned, or reset by Google',
    'Bonus diberikan otomatis setelah order selesai (jumlahnya tertera di struk setelah order selesai).': 'Bonus accounts are given automatically after the order completes (the amount is shown on the receipt).',
    'Pesan dulu, akun dikirim begitu stok kembali. Uang kembali penuh ke dompet kalau kamu batalkan.': 'Order now, accounts are delivered once stock returns. Full refund to your wallet if you cancel.',
    '• Admin tidak bertanggung jawab atas kehilangan saldo, data, file, atau informasi di dalam akun': '• The admin is not responsible for loss of balance, data, files, or information in the accounts',
    '◈ 💳 GSuite Special (Support Payment): Pre-Order only — akun dikirim admin supplier begitu siap': '◈ 💳 GSuite Special (Support Payment): Pre-Order only — accounts are delivered by the supplier admin once ready',
    '⚠️ Crypto untuk jaringan itu sedang tidak bisa dipakai. Silakan pilih jaringan lain atau QRIS.': '⚠️ Crypto on that network cannot be used right now. Please choose another network or QRIS.',
    'Akun GSuite adalah akun Google sementara yang bisa kamu pakai buat berbagai kebutuhan harian.': 'GSuite accounts are temporary Google accounts you can use for various daily needs.',
    '✅ Selesaikan minimal 1 order di jendela undian (jam 20:00 kemarin sampai jam 20:00 hari ini).': '✅ Complete at least 1 order in the draw window (20:00 yesterday to 20:00 today, WIB).',
    'Bisa dipakai order lagi: order seperti biasa, lalu pilih 💰 Bayar pakai Saldo di layar bayar.': 'You can use it to order again: order as usual, then choose 💰 Pay with Balance on the payment screen.',
    'terdeteksi. Bot sedang buatkan akun ke supplier, tunggu 1-4 menit, jangan buat pesanan baru.': "detected. The bot is creating your accounts with the supplier, please wait 1-4 minutes and don't create a new order.",
    '📋 Syarat dan ketentuan berlaku. Giveaway bisa dihentikan kapan saja atas keputusan admin. 🙏': '📋 Terms and conditions apply. The giveaway may be stopped at any time by the admin. 🙏',
    '🏆 Pemenang dapat 10 akun GSuite Regular 1 Hari gratis, dikirim otomatis lewat chat bot. 📩': '🏆 The winner gets 10 free GSuite Regular 1 Day accounts, delivered automatically via this bot chat. 📩',
    'Bot mengecek pembayaran otomatis, akun langsung dibuat setelah bayar, tanpa kirim bukti.': 'The bot checks payment automatically, accounts are created right after payment, no proof needed.',
    '• Admin tidak bertanggung jawab atas tindakan ilegal yang dilakukan menggunakan akun ini': '• The admin is not responsible for illegal actions done using these accounts',
    'Cara pakai: login dengan email & password di atas. Gmail tidak bisa kirim/terima email.': 'How to use: log in with the email & password above. Gmail cannot send/receive email.',
    '⚠️ QRIS Otomatis sedang tidak bisa dipakai. Silakan pakai QRIS Manual, atau batalkan.': '⚠️ Automatic QRIS cannot be used right now. Please use Manual QRIS, or cancel.',
    '📢 Pemenang diumumkan lewat broadcast di bot ini dan di channel @bahangarapan_channel.': '📢 The winner is announced via broadcast in this bot and on the @bahangarapan_channel channel.',
    '◈ Google Drive 15GB dan layanan Google lainnya (Gmail tidak bisa kirim/terima email)': '◈ Google Drive 15GB and other Google services (Gmail cannot send/receive email)',
    'tetap diproses, saldo supplier sedang kurang. Admin akan topup, kamu akan dikabari.': 'is still being processed, the supplier balance is currently insufficient. The admin will top up and you will be notified.',
    '◈ Akun Regular aktif sesuai paket yang dipilih (1 / 3 / 7 hari, tergantung domain).': '◈ Regular accounts stay active according to the chosen package (1 / 3 / 7 days, depending on domain).',
    'Lebih murah, kirim screenshot bukti bayar, admin konfirmasi dulu baru akun dibuat.': 'Cheaper, send a screenshot of your payment proof, the admin confirms first, then the accounts are created.',
    'Pilih Workspace untuk mengatur domain dan password sesuai paket yang akan dipesan.': 'Choose a Workspace to set the domain and password for the package you will order.',
    '⚠️ QRIS Otomatis sedang tidak bisa dipakai. Silakan coba lagi nanti atau batalkan.': '⚠️ Automatic QRIS cannot be used right now. Please try again later or cancel.',
    '🎲 Setiap pembeli mendapatkan kesempatan undian otomatis, hasilnya diacak oleh bot.': '🎲 Every buyer gets an automatic draw entry, randomized by the bot.',
    'Bukti bayar harus berupa FOTO/screenshot transfer, teks saja tidak bisa dipakai.': 'Payment proof must be a PHOTO/screenshot of the transfer, text alone cannot be used.',
    'Bukti bayar pesanan %s sudah diterima admin, pesanan tidak bisa dibatalkan lagi.': 'Payment proof for order %s has been received by the admin, the order can no longer be cancelled.',
    'Pilih nominal top up di bawah, scan QRIS-nya, saldo masuk\notomatis begitu bayar.': 'Choose a top-up amount below, scan the QRIS code, and your\nbalance is credited automatically once paid.',
    '⏸ QRIS Otomatis dijeda sementara, belum bisa dipakai. Silakan pakai QRIS Manual.': '⏸ Automatic QRIS is temporarily paused and cannot be used yet. Please use Manual QRIS.',
    'di bawah minimal deposit jaringan crypto. Naikkan jumlah akun atau pakai QRIS.': 'below the crypto network minimum deposit. Increase the number of accounts or use QRIS.',
    '◈ Bisa buat uji coba aplikasi (tidak bisa mengaitkan pembayaran seperti GoPay)': '◈ Can be used for app trials (cannot link payments such as GoPay)',
    'Bayar sekali, akun langsung dibuat otomatis setelah bayar, tanpa kirim bukti.': 'Pay once, accounts are created automatically after payment, no proof needed.',
    'Oke, pre-order kamu tetap antre. Begitu stok kembali, akun langsung dikirim.': 'Okay, your pre-order stays in queue. Once stock returns, the accounts are delivered right away.',
    'dicek otomatis oleh bot, tidak perlu kirim bukti. Tunggu sampai akun dibuat.': 'is checked automatically by the bot, no need to send proof. Please wait until the accounts are created.',
    'dibatalkan admin (order macet direset). Kamu bisa order lagi lewat /start.': 'was cancelled by the admin (stuck order reset). You can order again via /start.',
    '📢 @bahangarapan_channel — info promo, stok ready, giveaway, dan testimoni.': '📢 @bahangarapan_channel — promos, stock updates, giveaways, and testimonials.',
    'Bayar dengan nominal yang TEPAT seperti di bawah (termasuk kode uniknya).': 'Pay the EXACT amount shown below (including the unique code).',
    'Password minimal 8 karakter dan tanpa spasi. Ketik lagi, atau tekan Acak.': 'Password must be at least 8 characters with no spaces. Type again, or tap Random.',
    'bisa dipakai order lagi. Permintaan batal kamu sudah diteruskan ke admin.': 'and can be used to order again. Your cancellation request has been forwarded to the admin.',
    'Stok %s sedang habis. Silakan Pre-Order, akun dikirim begitu stok ready.': 'Stock for %s is currently out. Please Pre-Order, accounts are delivered once stock is ready.',
    'Pre-order ini tidak bisa dibatalkan sekarang, coba lagi sebentar lagi.': 'This pre-order cannot be cancelled right now, please try again shortly.',
    'terdeteksi. Bot sedang buatkan pre-order ke supplier, tunggu sebentar.': 'detected. The bot is creating your pre-order with the supplier, please wait a moment.',
    'Bot mengecek pembayaran otomatis, akun langsung dibuat setelah bayar.': 'The bot checks payment automatically, accounts are created right after payment.',
    'Testimoninya kosong. Ketik testimoni kamu, atau /start untuk kembali.': 'Your testimonial is empty. Type your testimonial, or /start to go back.',
    'sudah giliran, bot sedang buatkan akun ke supplier. Tunggu sebentar.': 'is up next, the bot is creating the accounts with the supplier. Please wait a moment.',
    'Tekan Cek Status kalau sudah bayar, atau Batalkan kalau tidak jadi.': 'Tap Check Status once you have paid, or Cancel if you changed your mind.',
    '⚠️ QRIS top up dibuat tapi gambarnya tidak bisa dikirim. Coba lagi.': '⚠️ The top-up QRIS was created but its image could not be sent. Please try again.',
    'Daftar domain tidak bisa dimuat, hanya Otomatis yang bisa dipakai.': 'The domain list could not be loaded, only Automatic can be used.',
    'Ketik password baru di chat ini (minimal 8 karakter, tanpa spasi).': 'Type a new password in this chat (minimum 8 characters, no spaces).',
    'Contoh: Akun langsung aktif, harga bersahabat, admin fast respon.': 'Example: Accounts activated instantly, friendly prices, fast admin response.',
    'Kirim coin di jaringan yang dipilih. Salah jaringan, dana hilang.': 'Send the coin on the chosen network. Wrong network, funds are lost.',
    'Pilih dulu cara bayarnya di atas: QRIS Otomatis atau QRIS Manual.': 'Choose your payment method above first: Automatic QRIS or Manual QRIS.',
    '⚠️ QRIS top up sedang tidak bisa dibuat. Coba lagi sebentar lagi.': '⚠️ The top-up QRIS cannot be created right now. Please try again shortly.',
    'Kamu masih punya top up yang belum dibayar. Bayar dulu QRIS-nya,': 'You still have an unpaid top-up. Pay its QRIS first,',
    'Saldo supplier sedang tidak bisa dicek. Coba lagi sebentar lagi.': 'The supplier balance cannot be checked right now. Please try again shortly.',
    'kamu melebihi batas pembelian, tolong kurangi jumlah orderan, ya': 'you have exceeded the purchase limit, please reduce your order quantity',
    'sedang habis. Silakan Pre-Order, akun dikirim begitu stok ready.': 'is currently out of stock. Please Pre-Order, accounts are delivered once stock is ready.',
    '◈ Pre-Order: bayar dulu, akun dikirim admin supplier begitu siap': '◈ Pre-Order: pay first, accounts are delivered by the supplier admin once ready',
    'Kalau pre-order dibatalkan admin, uangmu balik penuh ke dompet.': 'If the pre-order is cancelled by the admin, your money is refunded in full to your wallet.',
    'maaf banget ya, pre-order GSuite Special (Support Payment) kamu': 'we are very sorry, your GSuite Special (Support Payment) pre-order',
    '• Segala penyalahgunaan akun sepenuhnya tanggung jawab pengguna': "• Any misuse of the accounts is fully the user's responsibility",
    'Begitu stok kembali, akun langsung dibuat dan dikirim ke sini.': 'Once stock returns, the accounts are created right away and delivered here.',
    'Pesanan itu tidak bisa diulangi. Silakan order baru dari menu.': 'That order cannot be repeated. Please place a new order from the menu.',
    'QRIS Manual sudah tidak tersedia. Silakan pakai QRIS Otomatis.': 'Manual QRIS is no longer available. Please use Automatic QRIS.',
    'Scan kode QRIS, lalu kirim screenshot bukti bayar di chat ini.': 'Scan the QRIS code, then send a screenshot of your payment proof in this chat.',
    '✅ Order ulang otomatis tiap 1/3/7 hari, email baru tiap siklus': '✅ Automatic reorder every 1/3/7 days, new email each cycle',
    'Bot mengecek stok setiap beberapa menit. Begitu stok kembali,': 'The bot checks stock every few minutes. Once stock returns,',
    'Kalau tidak mau menunggu, kamu bisa batalkan dan uang kembali': "If you don't want to wait, you can cancel and get a full",
    '<i>* Fee payment akan ditampilkan di langkah berikutnya.</i>': '<i>* The payment fee will be shown in the next step.</i>',
    'Akun di atas aktif 1 hari. Simpan baik-baik, jangan disebar.': 'The accounts above are active for 1 day. Keep them safe, do not share them.',
    'Pre-order ini sudah selesai, tidak perlu ganti domain lagi.': 'This pre-order is already completed, no need to change domain.',
    'gagal diproses supplier. Uangnya akan masuk ke dompet kamu,': 'failed to be processed by the supplier. Your money will go into your wallet,',
    '✦ Layanan sementara (harian), praktis, langsung siap pakai.': '✦ Temporary (daily) service, practical, ready to use right away.',
    'Atau tekan Acak supaya password dibuat acak oleh supplier.': 'Or tap Random so the password is generated randomly by the supplier.',
    'Katalog sedang tidak bisa dimuat. Coba lagi sebentar lagi.': 'The catalog cannot be loaded right now. Please try again shortly.',
    'Segera bayar sesuai nominal yang tampil, atau ketik /batal': 'Please pay the amount shown right away, or type /batal',
    'Tekan tombol di bawah untuk buat QRIS baru, atau batalkan.': 'Tap the button below to create a new QRIS code, or cancel.',
    'sedang habis. Akunnya sama saja dan bisa langsung dipakai.': 'accounts are currently out of stock. The accounts are just the same and ready to use.',
    '• ❌ Refresh token / API / client_id rusak tidak bergaransi': '• ❌ Broken refresh token / API / client_id is not covered by warranty',
    '⏸ Saldo kurang, siklus dilewati dan dicoba lagi berikutnya': '⏸ Insufficient balance: the cycle is skipped and retried next cycle',
    'Menunggu konfirmasi admin. Jangan buat pesanan baru dulu.': "Waiting for admin confirmation. Please don't create a new order yet.",
    'dibatalkan. QRIS-nya sudah dihapus, jangan transfer lagi.': "has been cancelled. Its QRIS code has been deleted, please don't transfer anymore.",
    'sudah diterima admin, pesanan tidak bisa dibatalkan lagi.': 'has been received by the admin, the order can no longer be cancelled.',
    '⏸ Produk ini sedang dijeda oleh admin, belum bisa dibeli.': '⏸ This product is paused by the admin and cannot be bought yet.',
    'Pilih dulu cara bayarnya, atau /batal untuk membatalkan.': 'Choose your payment method first, or /batal to cancel.',
    'Pre-Order: bayar dulu, akun dikirim begitu stok kembali.': 'Pre-Order: pay first, accounts are delivered once stock returns.',
    '• ❌ Gmail tidak bisa dipakai (dimatikan oleh organisasi)': '• ❌ Gmail cannot be used (disabled by the organization)',
    '! TIDAK ADA GARANSI untuk semua paket GSuite & YouTube.': '! NO WARRANTY for all GSuite & YouTube packages.',
    '⏰ Setiap hari jam 20:00 WIB, bot mengundi 1 pemenang. 🎉': '⏰ Every day at 20:00 WIB (GMT+7), the bot draws 1 winner. 🎉',
    'Admin akan konfirmasi, baru bot buatkan akun otomatis.': 'The admin will confirm, then the bot creates your accounts automatically.',
    'Pesananmu tetap antre, bot kabari begitu akun dikirim.': 'Your order stays in queue, the bot will notify you once the accounts are delivered.',
    'Stok belum cukup untuk minimal order, coba lagi nanti.': 'Stock is not enough for the minimum order yet, please try again later.',
    'untuk bayar pakai saldo. Top up dulu, atau bayar QRIS.': 'to pay with balance. Top up first, or pay with QRIS.',
    '⚠️ Salah jaringan, dana hilang dan tidak bisa kembali.': '⚠️ Wrong network, funds are lost and cannot be recovered.',
    'Saldo masuk otomatis begitu bayar, tanpa kirim bukti.': 'Your balance is credited automatically once paid, no proof needed.',
    'maaf banget ya order kamu sempat tertunda karena stok': "we are very sorry your order was delayed because the supplier's",
    'Belum bisa mengecek status, coba lagi sebentar lagi.': 'Cannot check the status yet, please try again shortly.',
    'Kirim screenshot bukti bayar yang baru untuk pesanan': 'Send a new payment proof screenshot for order',
    'Testimoni kamu dicek admin dulu sebelum diterbitkan.': 'Your testimonial is checked by the admin before publishing.',
    'sudah kembali ke dompet kamu. Saldo dompet sekarang:': 'has been returned to your wallet. Current wallet balance:',
    '<i>Otomatis: bot pakai tipe yang stoknya ready.</i>': '<i>Automatic: the bot uses whichever type is in stock.</i>',
    'Pesanan ini sudah tidak bisa dipilih cara bayarnya.': 'A payment method can no longer be chosen for this order.',
    'Pesanan ini sudah tidak menunggu pembayaran crypto.': 'This order is no longer waiting for crypto payment.',
    'Scan kode QRIS di bawah ini. QRIS berlaku 15 menit.': 'Scan the QRIS code below. The QRIS code is valid for 15 minutes.',
    'Akun kamu sudah terkirim, semoga lancar pakainya 😊': 'Your accounts have been delivered, hope they work smoothly 😊',
    'Pre-order ini sudah tidak bisa dibatalkan (status:': 'This pre-order can no longer be cancelled (status:',
    'Top up sedang tidak bisa dipakai. Coba lagi nanti.': 'Top-up cannot be used right now. Please try again later.',
    '• Minimal order 200 akun, makin banyak makin murah': '• Minimum order 200 accounts, the more the cheaper',
    '✦ Pilih workspace dulu, lalu set domain & password': '✦ Choose a workspace first, then set domain & password',
    'Kirim bukti bayar, atau /batal untuk membatalkan.': 'Send your payment proof, or /batal to cancel.',
    'Stok sedang habis, pesanan ini jadi Pre-Order dan': 'Stock is currently out, this order becomes a Pre-Order and',
    'Uang kembali penuh ke dompet kalau kamu batalkan.': 'Full refund to your wallet if you cancel.',
    '• Layanan ini bersifat as-is tanpa jaminan apapun': '• This service is provided as-is without any guarantee',
    '🪙 Pembayaran crypto belum bisa untuk pesanan ini.': '🪙 Crypto payment is not available for this order yet.',
    'Invoice crypto ini sudah kedaluwarsa/dibatalkan.': 'This crypto invoice has expired/been cancelled.',
    'Scan kode QRIS di bawah ini. QRIS berlaku 1 jam.': 'Scan the QRIS code below. The QRIS code is valid for 1 hour.',
    'pesananmu tetap antre sampai domain itu restock.': 'your order stays in queue until that domain is restocked.',
    'siklus sebelumnya masih Pre-Order menunggu stok.': 'the previous cycle is still a Pre-Order waiting for stock.',
    '• Format: email:password:refresh_token:client_id': '• Format: email:password:refresh_token:client_id',
    '• Limit: 20 akun/hari per user (reset 00:00 WIB)': '• Limit: 20 accounts/day per user (resets 00:00 WIB)',
    '◈ Login dengan email & password yang dikirim bot': '◈ Log in with the email & password sent by the bot',
    'Ketik jumlah akun yang mau dibeli (angka saja).': 'Type the number of accounts you want to buy (numbers only).',
    'Ketik testimoni kamu tentang toko ini (maksimal': 'Type your testimonial about this store (maximum',
    'Coba lagi sebentar lagi, jangan transfer dulu.': 'Please try again shortly, do not transfer yet.',
    'Pesanan ini sudah tidak bisa dibuat QRIS baru.': 'A new QRIS code can no longer be created for this order.',
    '2 Cek berkala sejam sekali di salah satu akun': '2 Check one of the accounts every hour',
    'PRE-ORDER: akun belum ada, bot antrekan dulu.': "PRE-ORDER: the accounts don't exist yet, the bot queues your order first.",
    'Riwayat pesanan, testimoni, dan refresh stok.': 'Order history, testimonials, and stock refresh.',
    '(jumlah pasti tampil setelah invoice dibuat)': '(the exact amount is shown after the invoice is created)',
    '3 Kalau sudah bisa, akun lain akan mengikuti': '3 Once it works, the other accounts will follow',
    'Langganan itu tidak ditemukan / sudah batal.': 'That subscription was not found / already cancelled.',
    'Order lagi dengan produk + jumlah yang sama:': 'Order again with the same product + quantity:',
    'sedang dijeda oleh admin, belum bisa dibeli.': 'is paused by the admin and cannot be bought yet.',
    '├ Garansi: hanya kalau akun tidak bisa login': '├ Warranty: only if the account cannot log in',
    '◈ Garansi: hanya kalau akun tidak bisa login': '◈ Warranty: only if the account cannot log in',
    'Ketik /batal untuk membatalkan pesanan ini.': 'Type /batal to cancel this order.',
    'Tekan tombol di bawah kalau sudah transfer.': 'Tap the button below once you have transferred.',
    'akan dipenuhi otomatis begitu stok kembali.': 'will be fulfilled automatically once stock returns.',
    '◈ Akun aktif sesuai masa paket (1/3/7 hari)': '◈ Accounts stay active according to the package period (1/3/7 days)',
    'Ketik /batal untuk membatalkan top up ini.': 'Type /batal to cancel this top-up.',
    'Pembayaran diterima, akun sedang dibuat...': 'Payment received, accounts are being created...',
    'yang kamu pilih sedang habis untuk pesanan': 'that you chose is out of stock for this',
    '◈ Cocok buat daftar aplikasi & login cepat': '◈ Great for app sign-ups & quick logins',
    '🔥 Yang paling laris, biasanya cepat habis!': '🔥 Our best seller, usually sells out fast!',
    'Daftar akun kosong dari supplier. Pesanan': 'The account list from the supplier is empty. Order',
    'akun langsung dibuat dan dikirim ke sini.': 'the accounts are created right away and delivered here.',
    '✅ Akun jadi otomatis dalam hitungan menit': '✅ Accounts are created automatically within minutes',
    '✓ Dengan membeli = setuju dengan S&K ini.': '✓ By buying = you agree to these Terms.',
    'Belum ada pembayaran masuk untuk pesanan': 'No payment has been received yet for order',
    'Bukti bayar ini sudah dipakai di pesanan': 'This payment proof has already been used for order',
    'Ketik /start untuk lihat menu dan order.': 'Type /start to see the menu and order.',
    'Password dipakai untuk akun yang dibuat.': 'The password is used for the accounts created.',
    'QRIS Otomatis sedang tidak bisa dipakai.': 'Automatic QRIS cannot be used right now.',
    '💰 Bayar dari saldo, harga normal berlaku': '💰 Paid from balance, normal price applies',
    'Tekan Batalkan kalau tidak jadi top up.': "Tap Cancel if you don't want to top up.",
    'atau kurang, atau /start untuk kembali.': 'or less, or /start to go back.',
    '• Akun dikirim otomatis dalam file .txt': '• Accounts are delivered automatically in a .txt file',
    '🎁 Selamat! Kamu Menang Giveaway Harian!': '🎁 Congratulations! You Won the Daily Giveaway!',
    '<i>Tekan Bayar untuk membuat QRIS.</i>': '<i>Tap Pay to create the QRIS code.</i>',
    'Kamu sudah punya langganan aktif untuk': 'You already have an active subscription for',
    'Saldo supplier sedang tidak bisa dicek': 'The supplier balance cannot be checked right now',
    'Tekan Batalkan kalau tidak jadi bayar.': "Tap Cancel if you don't want to pay.",
    'atau lebih, atau /start untuk kembali.': 'or more, or /start to go back.',
    'sedang maintenance, tidak bisa dibeli.': 'is under maintenance and cannot be bought.',
    '• Bisa untuk sign-up berbagai platform': '• Can be used to sign up on various platforms',
    '├ ◈ Bonus: otomatis (tertera di struk)': '├ ◈ Bonus: automatic (shown on the receipt)',
    'Belum ada testimoni yang diterbitkan.': 'No testimonials published yet.',
    'Jadilah yang pertama kirim testimoni!': 'Be the first to send a testimonial!',
    '◈ Gmail tidak bisa kirim/terima email': '◈ Gmail cannot send/receive email',
    '◈ HOTMAIL/OUTLOOK: TIDAK ADA GARANSI.': '◈ HOTMAIL/OUTLOOK: NO WARRANTY.',
    '⚡🎉 GSuite 1 Hari RESTOCK MELIMPAH! 🎉⚡': '⚡🎉 GSuite 1 Day RESTOCKED IN ABUNDANCE! 🎉⚡',
    'Coba lagi nanti atau cek paket lain.': 'Please try again later or check another package.',
    'DISCLAIMER & BATASAN TANGGUNG JAWAB:': 'DISCLAIMER & LIMITATION OF LIABILITY:',
    'Ini preview, pilihan tidak dihitung.': 'This is a preview, choices are not counted.',
    'Pesanan itu tidak bisa diorder lagi.': 'That order cannot be reordered.',
    'Saat ini dijeda, belum bisa dipakai.': 'Currently paused, cannot be used yet.',
    '• Cocok untuk monetisasi & streaming': '• Suitable for monetization & streaming',
    '✅ — bisa dibeli langsung / Pre-Order': '✅ — buy directly / Pre-Order',
    '4 Biasanya 3-5 jam, maksimal 24 jam': '4 Usually 3-5 hours, maximum 24 hours',
    'Buat order berikutnya, coba 7 Hari:': 'For your next order, try 7 Days:',
    'Terima kasih sudah sabar menunggu 🙏': 'Thank you for waiting patiently 🙏',
    'atau tunggu kedaluwarsa (15 menit).': 'or wait for it to expire (15 minutes).',
    'kredit toko. Saldo dompet sekarang:': 'store credit. Current wallet balance:',
    '• Semua member bisa order YouTube B': '• All members can order YouTube B',
    '✨ Stok 1 Hari sudah kembali banyak!': '✨ 1 Day stock is back in large quantity!',
    '👉 Ketik /start dan order sekarang 🚀': '👉 Type /start and order now 🚀',
    '<blockquote>✦ Harga ❞</blockquote>': '<blockquote>✦ Prices ❞</blockquote>',
    'Mohon maaf, akun yang dikirim tipe': 'Sorry, the delivered accounts are the',
    'Pilih paket dulu dari Beli Gsuite.': 'Choose a package first from Buy Gsuite.',
    'akun GSuite Regular 1 Hari GRATIS.': 'free GSuite Regular 1 Day accounts.',
    'per hari. Beli 1 Hari 7 kali habis': 'per day. Buying 1 Day 7 times costs',
    'sesuai jumlah di atas, di jaringan': 'in the amount above, on the',
    'sudah masuk ke dompet kamu sebagai': 'has been credited to your wallet as',
    '• Segera login setelah akun dibuat': '• Log in right after the account is created',
    '✅ Top up berhasil! Saldo bertambah': '✅ Top-up successful! Your balance increased by',
    'Dicoba lagi di siklus berikutnya.': 'It will be retried next cycle.',
    'Kamu tidak punya antrian di sini.': 'You have no queue entry here.',
    'Persingkat dulu, lalu kirim lagi.': 'Please shorten it, then send again.',
    'Simpan baik-baik, jangan disebar.': 'Keep them safe, do not share them.',
    'dibayar otomatis dari saldo kamu.': 'paid automatically from your balance.',
    '• YouTube A: akses tidak tersedia': '• YouTube A: access not available',
    '! Monitoring belum dikonfigurasi': '! Monitoring not configured yet',
    'GSuite X Payment GPY (Pre-Order)': 'GSuite Special (Support Payment) (Pre-Order)',
    'Oke, langganan kamu tetap jalan.': 'Okay, your subscription keeps running.',
    'Produk itu tidak bisa dilanggan.': 'That product cannot be subscribed to.',
    'pre-order kamu sudah dibatalkan.': 'your pre-order has been cancelled.',
    'tidak bisa diorder lagi (status:': 'cannot be reordered (status:',
    '• Google Drive 15GB bisa dipakai': '• Google Drive 15GB works',
    '• Masalah lain dari pihak Google': "• Other issues from Google's side",
    '(langsung diproses, tanpa QRIS)': '(processed instantly, no QRIS)',
    'Akun aktif 1 hari sejak dibuat.': 'The accounts are active for 1 day from creation.',
    'Buat pesanan baru lewat /start.': 'Please create a new order via /start.',
    'Tagihan siklus ini berubah dari': "This cycle's charge changed from",
    'kamu masih punya pesanan aktif.': 'you still have an active order.',
    'produk tidak tersedia / dijeda.': 'the product is unavailable / paused.',
    'tidak bisa diproses siklus ini.': 'it cannot be processed this cycle.',
    '• Akun kena verifikasi nomor HP': '• Accounts hit by phone number verification',
    '⏳ PRE-ORDER (MENUNGGU SUPPLIER)': '⏳ PRE-ORDER (WAITING FOR SUPPLIER)',
    '⏳ Pre-order (menunggu supplier)': '⏳ Pre-order (waiting for supplier)',
    'Akun yang jadi tetap terkirim.': 'The accounts that were created are still delivered.',
    'Batalkan dulu kalau mau ganti.': 'Cancel it first if you want to change.',
    'Kamu sudah masuk daftar tunggu': 'You are already on the waiting list for',
    'Kirim foto bukti bayar pesanan': 'Send the payment proof photo for order',
    'Pembayaran crypto belum aktif.': 'Crypto payment is not active yet.',
    'Pilih salah satu di bawah ini.': 'Choose one of the options below.',
    'atau /batal untuk membatalkan.': 'or /batal to cancel.',
    'ke saldo kamu. Saldo sekarang:': 'to your balance. Current balance:',
    'sedang HABIS. Coba lagi nanti.': 'is OUT OF STOCK. Please try again later.',
    '◈ Data fresh (baru di-refresh)': '◈ Fresh data (just refreshed)',
    '🔄 Beli Lagi (pesanan terakhir)': '🔄 Buy Again (last order)',
    'Minimal 200 akun, contoh: 250': 'Minimum 200 accounts, example: 250',
    'Nominal top up yang tersedia:': 'Available top-up amounts:',
    'QRIS dicek manual oleh admin.': 'QRIS is checked manually by the admin.',
    'Yakin batalkan pre-order ini?': 'Are you sure you want to cancel this pre-order?',
    'kembali penuh ke dompet kamu.': 'will be refunded in full to your wallet.',
    'sudah kedaluwarsa (15 menit).': 'has expired (15 minutes).',
    'tinggal sekitar 5 menit lagi.': 'has about 5 minutes left.',
    '• Akun kena "Oops" di YouTube': '• Accounts hit by "Oops" on YouTube',
    '• Simpan password dengan aman': '• Keep your password safe',
    'Langganan tidak bisa dibuat.': 'The subscription could not be created.',
    'Pesanan itu tidak ditemukan.': 'That order was not found.',
    'Pilih antrian yang mau dicek': 'Choose the queue you want to check',
    'Pre-order ini sudah selesai.': 'This pre-order is already completed.',
    'Testimoninya terlalu panjang': 'Your testimonial is too long',
    'sudah kembali ke saldo kamu.': 'has been returned to your balance.',
    '◈ BONUS AKUN REGULAR 1 HARI:': '◈ REGULAR 1 DAY BONUS ACCOUNTS:',
    '◈ Info Stok Google Workspace': '◈ Google Workspace Stock Info',
    '✅ Pre-order kamu sudah jadi!': '✅ Your pre-order is ready!',
    '❌ Bisa dibatalkan kapan saja': '❌ Cancel anytime',
    '💳 Pembayaran QRIS (otomatis)': '💳 QRIS Payment (automatic)',
    '1 LOGIN SEMUA AKUN! (WAJIB)': '1 LOG IN TO ALL ACCOUNTS! (REQUIRED)',
    'Jumlah harus angka. Contoh:': 'Quantity must be a number. Example:',
    'Minimal 10 akun, contoh: 25': 'Minimum 10 accounts, example: 25',
    'akun gagal dibuat supplier,': 'accounts failed to be created by the supplier,',
    'akun sudah dipesan otomatis': 'accounts have been ordered automatically',
    'dan dibayar dari saldo kamu': 'and paid from your balance',
    'saat ini habis, kurang dari': 'is currently out of stock, less than',
    '◈ Akun YouTube kena "Oops":': '◈ YouTube account hit by "Oops":',
    '◈ Info Akun GSuite Regular:': '◈ GSuite Regular Account Info:',
    '❌ Maksimal pembelian adalah': '❌ The maximum purchase is',
    'Belum ada akun untuk order': 'No accounts yet for order',
    'Belum ada langganan aktif.': 'No active subscription yet.',
    'Pesanan ini bukan milikmu.': 'This order does not belong to you.',
    'Tidak ada antrian di sini.': 'No queue here.',
    'dibatalkan admin supplier.': 'was cancelled by the supplier admin.',
    'sudah kedaluwarsa (1 jam).': 'has expired (1 hour).',
    '• Country/Region: Pakistan': '• Country/Region: Pakistan',
    '• Gunakan sesuai kebutuhan': '• Use as needed',
    '✏️ Jumlah Manual (Hotmail)': '✏️ Manual Quantity (Hotmail)',
    '✏️ Jumlah Manual (Regular)': '✏️ Manual Quantity (Regular)',
    '✕ Tidak Ada Garansi Untuk:': '✕ No Warranty For:',
    '❌ Minimal pembelian adalah': '❌ The minimum purchase is',
    '🌐 Domain Regular tersedia:': '🌐 Available Regular domains:',
    'Maaf, bukti bayar pesanan': 'Sorry, the payment proof for order',
    'Pembayaran crypto pesanan': 'Crypto payment for order',
    'maaf banget ya, pre-order': 'we are very sorry, your',
    'tidak bisa dicek sekarang': 'cannot be checked right now',
    '• YouTube B: semua member': '• YouTube B: all members',
    '⏰ Akun kamu hampir habis!': '⏰ Your accounts are about to expire!',
    '⏰ Pengingat: QRIS pesanan': '⏰ Reminder: the QRIS code for order',
    '⏰ Siapa cepat, dia dapat!': '⏰ First come, first served!',
    '⏳ Antrian PO GSuite X Pay': '⏳ GSuite X Pay PO Queue',
    '⏳ MENUNGGU BAYAR (CRYPTO)': '⏳ WAITING FOR PAYMENT (CRYPTO)',
    '⏳ Menunggu bayar (Crypto)': '⏳ Waiting for payment (Crypto)',
    '◈ Minimal order: 200 akun': '◈ Minimum order: 200 accounts',
    '◈ Paket YouTube (30 Hari)': '◈ YouTube Package (30 Days)',
    '⚠️ Stok %s saat ini habis': '⚠️ Stock %s is currently out',
    '🔔 Kabari saya kalau ready': '🔔 Notify me when ready',
    'Kamu masih punya pesanan': 'You still have an order',
    'Pilih jumlah per siklus.': 'Choose the quantity per cycle.',
    'Tidak ada pesanan aktif.': 'No active order.',
    'Tunggu konfirmasi admin.': 'Please wait for admin confirmation.',
    'Yakin batalkan langganan': 'Are you sure you want to cancel the subscription',
    'bot kabari begitu ready.': 'the bot will notify you once it is ready.',
    'order tidak bisa dibuat.': 'the order could not be created.',
    '◈ Hotmail/Outlook: mulai': '◈ Hotmail/Outlook: from',
    '◈ Minimal order: 20 akun': '◈ Minimum order: 20 accounts',
    '◈ Stok tersedia: ❌ Habis': '◈ Available stock: ❌ Out of stock',
    '✦ Tentang Layanan GSuite': '✦ About the GSuite Service',
    '(harga / tier berubah).': '(price / tier changed).',
    'Pembayaran QRIS pesanan': 'QRIS payment for order',
    'Silakan order sekarang,': 'Please order now,',
    'Voting tidak ditemukan.': 'Vote not found.',
    'buat seminggu, jatuhnya': 'for a week, which comes to',
    'dibatalkan/kedaluwarsa.': 'was cancelled/expired.',
    'ready, bot kabari kamu.': 'is ready, the bot will notify you.',
    '⏳ MENUNGGU BAYAR (QRIS)': '⏳ WAITING FOR PAYMENT (QRIS)',
    '⏳ Menunggu bayar (QRIS)': '⏳ Waiting for payment (QRIS)',
    '◈ Info HOTMAIL/OUTLOOK:': '◈ HOTMAIL/OUTLOOK Info:',
    '◈ Jumlah Lain (min 200)': '◈ Other Quantity (min 200)',
    '🔒 Voting sudah ditutup.': '🔒 Voting is closed.',
    '🪙 Pilih Jaringan Crypto': '🪙 Choose Crypto Network',
    'Garansi & Akun YouTube': 'Warranty & YouTube Accounts',
    'Hasil sementara (total': 'Interim results (total',
    'gagal dibuat supplier.': 'pre-order failed to be created by the supplier.',
    '◈ Lihat GSuite Special': '◈ View GSuite Special',
    '◈ Tanpa verifikasi OTP': '◈ No OTP verification',
    '🔥 STOK GSUITE READY! 🔥': '🔥 GSUITE STOCK IS BACK! 🔥',
    'Antri PO GSuite X Pay': 'GSuite X Pay PO Queue',
    'GSuite Regular 1 Hari': 'GSuite Regular 1 Day',
    'GSuite Regular 3 Hari': 'GSuite Regular 3 Days',
    'GSuite Regular 7 Hari': 'GSuite Regular 7 Days',
    'GSuite Regular 1, 3, dan 7 Hari': 'GSuite Regular 1, 3, and 7 Days',
    'GSuite Regular 1, 3, and 7 Hari': 'GSuite Regular 1, 3, and 7 Days',
    'Hanya admin yang bisa': 'Only the admin can',
    'Langganan dibatalkan.': 'Subscription cancelled.',
    'Total pesanan sekitar': 'Your order total is around',
    '• Akun suspend/banned': '• Suspended/banned accounts',
    '⏳ MENUNGGU KONFIRMASI': '⏳ WAITING FOR CONFIRMATION',
    '⏳ Menunggu konfirmasi': '⏳ Waiting for confirmation',
    '◈ 10 pesanan terakhir': '◈ Last 10 orders',
    '⚡ Pakai QRIS Otomatis': '⚡ Use Automatic QRIS',
    '🪙 Pilih jaringan lain': '🪙 Choose another network',
    'Akun menyusul begitu': 'The accounts will follow once',
    'Belum ada transaksi.': 'No transactions yet.',
    'GSuite X Payment GPY': 'GSuite Special (Support Payment)',
    'Konfirmasi Langganan': 'Subscription Confirmation',
    'Pilihan tidak valid.': 'Invalid choice.',
    'Regular (1/3/7 Hari)': 'Regular (1/3/7 Days)',
    'Saldo kamu sekarang:': 'Your current balance:',
    'dilewati siklus ini:': 'was skipped this cycle:',
    'lanjut ke pembayaran': 'continue to payment',
    'supplier lagi habis.': 'stock ran out.',
    '⏳ Pre-Order Diterima': '⏳ Pre-Order Received',
    '◈ Info Akun YouTube:': '◈ YouTube Account Info:',
    '✅ Aktifkan Langganan': '✅ Activate Subscription',
    '✅ Kamu akan dikabari': '✅ You will be notified',
    '✕ Crypto kedaluwarsa': '✕ Crypto expired',
    '✕ Gagal (stok habis)': '✕ Failed (out of stock)',
    '❌ Batalkan Pre-Order': '❌ Cancel Pre-Order',
    '❌ CRYPTO KEDALUWARSA': '❌ CRYPTO EXPIRED',
    '❌ GAGAL (STOK HABIS)': '❌ FAILED (OUT OF STOCK)',
    'Aktif sampai (WIB):': 'Active until (WIB):',
    'Bukti bayar pesanan': 'Payment proof for order',
    'Daftar akun pesanan': 'Account list for order',
    'Jumlah tidak valid.': 'Invalid quantity.',
    'Saldo kamu sekarang': 'Your current balance is',
    'YouTube B (35 Hari)': 'YouTube B (35 Days)',
    'yang belum selesai.': 'that is not finished yet.',
    '⏳ Antrian PO GSuite': '⏳ GSuite PO Queue',
    '◈ Ringkasan Pesanan': '◈ Order Summary',
    '⚠️ GAGAL KIRIM AKUN': '⚠️ ACCOUNT DELIVERY FAILED',
    '⚠️ Gagal kirim akun': '⚠️ Account delivery failed',
    '❌ Habis — Pre-Order': '❌ Out of stock — Pre-Order',
    '⭐ Testimoni Pembeli': '⭐ Buyer Testimonials',
    '💰 Total Bayar (Rp):': '💰 Total to Pay (Rp):',
    '💳 Pakai QRIS Manual': '💳 Use Manual QRIS',
    '🔄 Ganti ke Otomatis': '🔄 Switch to Automatic',
    '🪙 Pembayaran Crypto': '🪙 Crypto Payment',
    'Akun di atas aktif': 'The accounts above are active for',
    'Hasil akhir (total': 'Final results (total',
    'Langganan Otomatis': 'Automatic Subscription',
    'Pilih jumlah akun:': 'Choose the number of accounts:',
    'SYARAT & KETENTUAN': 'TERMS & CONDITIONS',
    'Siap, tetap tunggu': 'Okay, keep waiting for',
    'Syarat & Ketentuan': 'Terms & Conditions',
    'Tidak, tetap antre': 'No, keep queuing',
    'Tidak, tetap jalan': 'No, keep it running',
    'diterima supplier.': 'received by the supplier.',
    'karakter, maksimal': 'characters, maximum',
    'ke alamat di atas.': 'to the address above.',
    '↩️ REFUND KE SALDO': '↩️ REFUNDED TO BALANCE',
    '↩️ Refund ke saldo': '↩️ Refunded to balance',
    '⏳ PILIH PEMBAYARAN': '⏳ CHOOSE PAYMENT',
    '⏳ Pilih pembayaran': '⏳ Choose payment',
    '├ Total Transaksi:': '├ Total Transactions:',
    '◈ Kuota YouTube B:': '◈ YouTube B quota:',
    '◈ Total Transaksi:': '◈ Total Transactions:',
    '◈ Workspace aktif:': '◈ Active workspace:',
    '✅ Langganan aktif:': '✅ Subscription active:',
    '✅ Saya Sudah Bayar': '✅ I Have Paid',
    '✏️ Tulis Testimoni': '✏️ Write a Testimonial',
    '✕ QRIS kedaluwarsa': '✕ QRIS expired',
    '✦ Pilih Cara Bayar': '✦ Choose Payment Method',
    '❌ QRIS KEDALUWARSA': '❌ QRIS EXPIRED',
    '👁 Lihat Email Saja': '👁 View Emails Only',
    '📦 Regular 1 Hari —': '📦 Regular 1 Day —',
    '🔁 Langganan jalan:': '🔁 Subscription ran:',
    'Bayar pakai Saldo': 'Pay with Balance',
    'Harga per siklus:': 'Price per cycle:',
    'Minimal pembelian': 'The minimum purchase for',
    'Saldo yang masuk:': 'Balance credited:',
    'Siap, begitu stok': 'Okay, once stock for',
    'Tips & Disclaimer': 'Tips & Disclaimer',
    'kalau tidak jadi.': 'if you changed your mind.',
    'saldo kamu kurang': 'your balance is insufficient',
    'stok cepat habis.': 'stock runs out fast.',
    'untuk produk ini.': 'for this product.',
    '⏳ Antri Pre-Order': '⏳ Pre-Order Queue',
    '✦ Pengaturan Akun': '✦ Account Settings',
    '✦ QRIS Otomatis —': '✦ Automatic QRIS —',
    '✦ QRIS 1 —': '✦ QRIS 1 —',
    '✦ QRIS 2 —': '✦ QRIS 2 —',
    '(dijeda)': '(paused)',
    '⏸ QRIS 1 dijeda sementara, belum bisa dipakai. Silakan pakai QRIS 2.': '⏸ QRIS 1 is temporarily paused and cannot be used yet. Please use QRIS 2.',
    '⏸ QRIS 2 dijeda sementara, belum bisa dipakai. Silakan pakai QRIS 1.': '⏸ QRIS 2 is temporarily paused and cannot be used yet. Please use QRIS 1.',
    '✦ Bayar pakai QRIS 2': '✦ Pay with QRIS 2',
    '⚡ QRIS 2': '⚡ QRIS 2',
    '⭐ Tulis Testimoni': '⭐ Write a Testimonial',
    '🎁 Giveaway Harian': '🎁 Daily Giveaway',
    '💳 Pembayaran QRIS': '💳 QRIS Payment',
    'Buka link bayar:': 'Open payment link:',
    'Domain saat ini:': 'Current domain:',
    'Jumlah langganan': 'Subscription quantity must be',
    'PO GSuite X Pay:': 'GSuite X Pay PO:',
    'Perkiraan total:': 'Estimated total:',
    'Regular (1 Hari)': 'Regular (1 Day)',
    'Regular (3 Hari)': 'Regular (3 Days)',
    'Regular (7 Hari)': 'Regular (7 Days)',
    'dibuat supplier.': 'they are created by the supplier.',
    'domain pilihanmu': 'your chosen domain',
    'penuh ke dompet.': 'refund to your wallet.',
    'tidak ditemukan.': 'was not found.',
    '⏳ MENUNGGU BAYAR': '⏳ WAITING FOR PAYMENT',
    '⏳ MENUNGGU SALDO': '⏳ WAITING FOR BALANCE',
    '⏳ Menunggu bayar': '⏳ Waiting for payment',
    '⏳ Menunggu saldo': '⏳ Waiting for balance',
    '◈ Durasi: 1 hari': '◈ Duration: 1 day',
    '◈ Stok tersedia:': '◈ Available stock:',
    '🔄 Buat QRIS Baru': '🔄 Create New QRIS',
    'Acak (otomatis)': 'Random (automatic)',
    'Antri PO GSuite': 'GSuite PO Queue',
    'Pembayaran QRIS': 'QRIS payment',
    'Pengaturan Akun': 'Account Settings',
    'Posisi antrean:': 'Queue position:',
    'Riwayat Pesanan': 'Order History',
    'Saldo sekarang:': 'Current balance:',
    'Top up berhasil': 'Top-up successful',
    'hotmail terjual': 'hotmail sold',
    'stok (gabungan)': 'stock (combined)',
    '◈ QRIS Manual —': '◈ Manual QRIS —',
    '⚡ QRIS Otomatis': '⚡ Automatic QRIS',
    '✅ Order Selesai': '✅ Order Completed',
    '✅ Pilihan kamu:': '✅ Your choice:',
    '✦ Harga Satuan:': '✦ Unit Price:',
    '✦ Stok Melimpah': '✦ Plenty in Stock',
    '✦ Total Produk:': '✦ Product Total:',
    '📋 Salin Nominal': '📋 Copy Amount',
    '📧 Email pesanan': '📧 Emails for order',
    'Buat Langganan': 'Create Subscription',
    'Interval: tiap': 'Interval: every',
    'Regular 1 Hari': 'Regular 1 Day',
    'Regular 3 Hari': 'Regular 3 Days',
    'Regular 7 Hari': 'Regular 7 Days',
    'Siklus pertama': 'First cycle',
    'Total dibayar:': 'Total paid:',
    '⏱ ── DURASI ──': '⏱ ── DURATION ──',
    '⏳ Tetap tunggu': '⏳ Keep waiting for',
    '◈ Order 1 Hari': '◈ Order 1 Day',
    '◈ Order 3 Hari': '◈ Order 3 Days',
    '◈ Order 7 Hari': '◈ Order 7 Days',
    '🌐 Pilih Domain': '🌐 Choose Domain',
    '💳 Top Up Saldo': '💳 Balance Top-Up',
    '📦 ── JUMLAH ──': '📦 ── QUANTITY ──',
    '🔐 Set Password': '🔐 Set Password',
    '🛒 Akun dibeli:': '🛒 Accounts purchased:',
    '(tiap 1 hari)': '(every 1 day)',
    '(tiap 3 hari)': '(every 3 days)',
    '(tiap 7 hari)': '(every 7 days)',
    'Aktif sampai:': 'Active until:',
    'Bonus & Kuota': 'Bonus & Quota',
    'sudah kembali': 'has been returned',
    '⏳ Pre-Order •': '⏳ Pre-Order •',
    '⏳ Sisa waktu:': '⏳ Time remaining:',
    '◈ Jumlah Lain': '◈ Other Quantity',
    '💰 Saldo kamu:': '💰 Your balance:',
    '💳 QRIS Manual': '💳 Manual QRIS',
    'Batas bayar:': 'Payment deadline:',
    'Ketik jumlah': 'Type a quantity of',
    'Pilih jumlah': 'Choose a quantity of',
    'QRIS pesanan': 'The QRIS code for order',
    'Refresh Stok': 'Refresh Stock',
    'Saldo kurang': 'Your balance is short by',
    'Setting Akun': 'Account Settings',
    'Top Up Saldo': 'Top Up Balance',
    'Ya, Batalkan': 'Yes, Cancel',
    'Ya, batalkan': 'Yes, cancel',
    'membuat QRIS': 'create the QRIS code',
    'sudah ready!': 'is ready!',
    '✅ Bayar QRIS': '✅ Pay with QRIS',
    '✕ Dibatalkan': '✕ Cancelled',
    '✦ Cara Pakai': '✦ How to Use',
    '✨ Cara ikut:': '✨ How to join:',
    '❌ DIBATALKAN': '❌ CANCELLED',
    '🔀 ── TIPE ──': '🔀 ── TYPE ──',
    '🔄 Order Lagi': '🔄 Order Again',
    '🔍 Cek Status': '🔍 Check Status',
    '🛒 Order Lagi': '🛒 Order Again',
    '(kamu ketik': '(you typed',
    '(kamu minta': '(you asked for',
    'Antrian ke-': 'Queue position ',
    'ID Pesanan:': 'Order ID:',
    'Info Produk': 'Product Info',
    'Saldo kamu:': 'Your balance:',
    'Saldo masuk': 'Balance credited',
    'Sudah diset': 'Set',
    'Total Bayar': 'Total to Pay',
    'akun dibuat': 'accounts created',
    'atau lebih.': 'or more.',
    'dibatalkan.': 'has been cancelled.',
    'karena akun': 'type because',
    'kurang dari': 'less than',
    '└ Password:': '└ Password:',
    '✅ Pre-Order': '✅ Pre-Order',
    '✦ Info Akun': '✦ Account Info',
    '✦ Kelebihan': '✦ Advantages',
    '✦ Statistik': '✦ Statistics',
    '🔁 Langganan': '🔁 Subscription',
    '🔄 Beli Lagi': '🔄 Buy Again',
    '(min. 200)': '(min. 200)',
    '(otomatis)': '(automatic)',
    '<< Kembali': '<< Back',
    'ANTRIAN PO': 'PO QUEUE',
    'Akun kamu:': 'Your accounts:',
    'ID undian:': 'Draw ID:',
    'Kamu dapat': 'You get',
    'PO GSuite:': 'GSuite PO:',
    'Pembayaran': 'Payment',
    'Saldo Saya': 'My Balance',
    'Teks QRIS:': 'QRIS text:',
    'Tidak Jadi': 'Never Mind',
    'berikutnya': 'next',
    'jadi hemat': 'so you save',
    'karakter).': 'characters).',
    '⏳ DIPROSES': '⏳ PROCESSING',
    '⏳ Diproses': '⏳ Processing',
    '◈ Tanggal:': '◈ Date:',
    '✓ Otomatis': '✓ Automatic',
    '❌ Batalkan': '❌ Cancel',
    '⬅️ Kembali': '⬅️ Back',
    '(tersedia': '(available:',
    'Akun Saya': 'My Account',
    'Berurutan': 'Sequential',
    'Coba Lagi': 'Try Again',
    'Jaringan:': 'Network:',
    'Langganan': 'Subscription',
    'Pre-order': 'Pre-order',
    'Ringkasan': 'Summary',
    'Saat ini:': 'Current:',
    'September': 'September',
    'Tersedia:': 'Available:',
    'Testimoni': 'Testimonials',
    'akun tiap': 'accounts every',
    'baru saja': 'just now',
    'diterima.': 'received.',
    'pemilih):': 'voters):',
    '« Kembali': '« Back',
    '├ Domain:': '├ Domain:',
    '├ Durasi:': '├ Duration:',
    '├ Format:': '├ Format:',
    '├ Jumlah:': '├ Quantity:',
    '◈ Format:': '◈ Format:',
    '✅ SELESAI': '✅ COMPLETED',
    '✓ Selesai': '✓ Completed',
    '✕ Ditolak': '✕ Rejected',
    '✦ Bayar •': '✦ Pay •',
    '❌ DITOLAK': '❌ REJECTED',
    '(Halaman': '(Page',
    '⏭️ Halaman Berikutnya': '⏭️ Next Page',
    '⏮️ Halaman Sebelumnya': '⏮️ Previous Page',
    'Halaman': 'Page',
    '(dijeda)': '(paused)',
    'Batalkan': 'Cancel',
    'Desember': 'December',
    'Februari': 'February',
    'November': 'November',
    'Otomatis': 'Automatic',
    'Pesanan:': 'Order:',
    'akun ini': 'account order',
    'di sana)': 'there)',
    'ditolak.': 'was rejected.',
    'menunggu': 'waiting',
    'saat ini': 'currently',
    '┌ Paket:': '┌ Package:',
    '├ Saldo:': '├ Balance:',
    '✦ Harga:': '✦ Price:',
    '🎁 Bonus:': '🎁 Bonus:',
    '🗳 Voting': '🗳 Vote',
    '14 Hari': '14 Days',
    '30 Hari': '30 Days',
    '35 Hari': '35 Days',
    'Agustus': 'August',
    'Alamat:': 'Address:',
    'Dibuat:': 'Created:',
    'Januari': 'January',
    'Jumlah:': 'Quantity:',
    'Kembali': 'Back',
    'Oktober': 'October',
    'Pembeli': 'Buyer',
    'Pesanan': 'Order',
    'Produk:': 'Product:',
    'Selesai': 'Done',
    'Top up:': 'Top-up:',
    'antrian': 'in queue',
    'menjadi': 'to',
    '├ Tipe:': '├ Type:',
    '◈ Tips:': '◈ Tips:',
    '⚠️ Stok': '⚠️ Stock',
    '✕ Gagal': '✕ Failed',
    '✦ Bayar': '✦ Pay',
    '❌ GAGAL': '❌ FAILED',
    '💵 mulai': '💵 from',
    '(hemat': '(save',
    '1 Hari': '1 Day',
    '3 Hari': '3 Days',
    '7 Hari': '7 Days',
    'Dijeda': 'Paused',
    'Hasil:': 'Result:',
    'Lanjut': 'Continue',
    'Minggu': 'Sunday',
    'Profil': 'Profile',
    'Selasa': 'Tuesday',
    'adalah': 'is',
    '✓ Urut': '✓ Sequential',
    '🎲 Acak': '🎲 Random',
    '🔔 Stok': '🔔 Stock for',
    '(stok': '(stock',
    'April': 'April',
    'Batal': 'Cancel',
    'Bayar': 'Pay',
    'Habis': 'Out of stock',
    'Jumat': 'Friday',
    'Kamis': 'Thursday',
    'Kirim': 'Send',
    'Maret': 'March',
    'Nama:': 'Name:',
    'Order': 'Order',
    'Pass:': 'Password:',
    'Sabtu': 'Saturday',
    'Senin': 'Monday',
    'Tekan': 'Tap',
    'Tipe:': 'Type:',
    'Tutup': 'Close',
    'aktif': 'active',
    'butuh': 'needs',
    'menit': 'minutes',
    'untuk': 'to',
    'Acak': 'Random',
    'Akun': 'Account',
    'Hari': 'Day',
    'Juli': 'July',
    'Juni': 'June',
    'Rabu': 'Wednesday',
    'Uang': 'Your',
    'Urut': 'Sequential',
    'akun': 'accounts',
    'dari': 'of',
    'hari': 'days',
    'kamu': 'your',
    'tiap': 'every',
    'Hai': 'Hi',
    'Mei': 'May',
    'jam': 'hours',
    'mnt': 'min',
    '/akun': '/account',
    '1 hari': '1 day',
    '3 hari': '3 days',
    '7 hari': '7 days',
    '35 hari': '35 days',
    '❌ Pesanan': '❌ Order',
    'QRIS di atas sudah TIDAK BERLAKU, jangan transfer.': "The QRIS code above is NO LONGER VALID, please don't transfer.",
    'Pembayaran pesanan': 'Payment for order',
    'sudah masuk, akun sedang dibuat. Pesanan tidak bisa dibatalkan lagi.': 'has been received, the accounts are being created. The order can no longer be cancelled.',
    'tidak bisa dicek sekarang, coba batalkan lagi sebentar lagi.': 'cannot be checked right now, please try cancelling again shortly.',
    '📦 Katalog & Harga': '📦 Catalog & Prices',
    'Cara order: /start, tekan Order, pilih jumlah dan durasi,': 'How to order: /start, tap Order, choose quantity and duration,',
    'bayar QRIS, kirim foto bukti bayar, admin konfirmasi,': 'pay with QRIS, send a photo of your payment proof, the admin confirms,',
    'bot otomatis buatkan akun dan kirim ke kamu.': 'and the bot automatically creates the accounts and sends them to you.',
    'TERSEDIA stok': 'IN STOCK',
    'HABIS stok': 'OUT OF STOCK',
    'Harga': 'Price',
    'Total pesanan ini tidak bisa dihitung. Coba lagi atau pakai QRIS.': 'This order total cannot be calculated. Please try again or use QRIS.',
    'Pesanan ini sudah tidak bisa dibayar pakai saldo. Saldo sudah dikembalikan.': 'This order can no longer be paid with balance. Your balance has been returned.',
    'terpotong untuk pesanan': 'was deducted for order',
    'Bot sedang buatkan akun ke supplier, tunggu 1-4 menit, jangan buat pesanan baru.': "The bot is creating your accounts with the supplier, please wait 1-4 minutes and don't create a new order.",
    'Saldo kamu tidak cukup (saldo': 'Your balance is insufficient (balance',
    'Top up dulu, atau bayar pakai QRIS seperti biasa.': 'Top up first, or pay with QRIS as usual.',
    'QRIS top up': 'The top-up QRIS code',
    'sudah kedaluwarsa (15 menit). Saldo tidak bertambah. Silakan top up lagi.': 'has expired (15 minutes). Your balance was not increased. Please top up again.',
    'Saldo yang masuk:': 'Balance credited:',
    'order menuju diskon 3%': 'orders to 3% discount',
    'order menuju 5%': 'orders to 5%',
    'Diskon Setia': 'Loyalty Discount',
    'Tier & Promo Setia': 'Loyalty Tier & Promos',
    'Level Setia': 'Loyalty Level',
    '(maksimal)': '(maximum)',
    'Saldo kurang -&gt; siklus dilewati, dicoba lagi siklus berikutnya.': 'Insufficient balance -> the cycle is skipped and retried next cycle.',
}


_PROTECT_RE = re.compile(
    r"(<pre>.*?</pre>|<code>.*?</code>|"
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?::\S+)?|"
    r"https?://\S+|t\.me/\S+|@[A-Za-z0-9_]{3,})", re.S)


def _translate_segment_en(seg):
    for id_phrase in sorted(PHRASES_EN, key=len, reverse=True):
        if id_phrase not in seg:
            continue
        # Batas kata di sisi alfanumerik supaya frasa pendek tidak
        # menabrak kata lain / potongan email / username.
        pre = r"(?<![A-Za-z0-9_])" if id_phrase[0].isalnum() else ""
        post = r"(?![A-Za-z0-9_])" if id_phrase[-1].isalnum() else ""
        seg = re.sub(pre + re.escape(id_phrase) + post,
                     PHRASES_EN[id_phrase].replace("\\", "\\\\"),
                     seg)
    return seg


def translate_text_en(text):
    """Terjemahkan teks pembeli Indonesia -> Inggris per frasa.
    Email, URL, @username, dan blok <pre>/<code> (daftar akun,
    nominal salin) TIDAK disentuh. Teks yang sudah Inggris tidak
    mengandung frasa ID, jadi aman dilewatkan. Bukan string ->
    balik apa adanya."""
    if not isinstance(text, str) or not text:
        return text
    parts = _PROTECT_RE.split(text)
    return "".join(p if i % 2 else _translate_segment_en(p)
                   for i, p in enumerate(parts))


def _translate_markup_en(markup):
    """Salin markup dan terjemahkan teks tombolnya (callback_data
    dan copy_text TIDAK disentuh)."""
    if not isinstance(markup, dict):
        return markup
    rows = markup.get("inline_keyboard")
    if not isinstance(rows, list):
        return markup
    new_rows = []
    for row in rows:
        new_row = []
        for btn in row or []:
            if isinstance(btn, dict) and isinstance(btn.get("text"), str):
                btn = dict(btn)
                btn["text"] = translate_text_en(btn["text"])
            new_row.append(btn)
        new_rows.append(new_row)
    out = dict(markup)
    out["inline_keyboard"] = new_rows
    return out


def _outgoing(chat_id, text, markup=None):
    """Terapkan bahasa penerima pada teks + markup keluar. Untuk
    pengguna ID (default) ini no-op persis: objek yang sama balik."""
    if user_lang(chat_id) != "en":
        return text, markup
    return translate_text_en(text), _translate_markup_en(markup)


def show_language(chat_id, message=None):
    """Layar pilihan bahasa (Sendy 11 Des 2026): judul dwibahasa,
    centang pada bahasa aktif, kembali ke beranda."""
    lang = user_lang(chat_id)
    text = t(chat_id, "lang_title") + "\n\n" + t(chat_id, "lang_body")
    rows = [
        [(t(chat_id, "lang_id_btn") + (" ✅" if lang == "id" else ""),
          "lang:id", "primary")],
        [(t(chat_id, "lang_en_btn") + (" ✅" if lang == "en" else ""),
          "lang:en", "primary")],
        [(t(chat_id, "back"), "menu", "primary")],
    ]
    edit_nav(chat_id, message, text, reply_markup=inline_keyboard(rows))



def load_states():
    return _load_json(STATES_FILE, {})


def save_states(states):
    _save_json(STATES_FILE, states)


def get_state(chat_id):
    return load_states().get(str(chat_id)) or {}


def set_state(chat_id, input_state=None, draft=None):
    # Load-modify-save dibungkus DATA_LOCK (audit 2 Des 2026, S16).
    with DATA_LOCK:
        states = load_states()
        cur = states.get(str(chat_id)) or {}
        if input_state is not None:
            cur["input"] = input_state
        if draft is not None:
            cur["draft"] = draft
        if input_state is None and draft is None:
            cur = {}
        states[str(chat_id)] = cur
        save_states(states)


def clear_state(chat_id):
    # Load-modify-save dibungkus DATA_LOCK (audit 2 Des 2026, S16).
    with DATA_LOCK:
        states = load_states()
        states.pop(str(chat_id), None)
        save_states(states)


def load_offset():
    try:
        with open(OFFSET_FILE, encoding="utf-8") as f:
            return int(json.load(f).get("offset", 0))
    except Exception:
        return 0


def save_offset(offset):
    # Tulis atomik via _save_json (tmp + os.replace) supaya offset tidak
    # rusak kalau proses mati saat menulis (audit, temuan T5).
    _save_json(OFFSET_FILE, {"offset": offset})


# Heartbeat (30 Nov 2026): bukti loop utama masih jalan. Watchdog
# (cron gsuite-vm-watchdog) restart bot kalau file ini lebih tua dari
# 180 detik — proses yang hidup tapi tidak polling harus ketahuan.
_last_hb = [0.0]
# Audit mendalam 7 Des 2026, K1: getUpdates yang gagal berurutan harus
# ketahuan — sebelumnya loop utama diam total (tidur 5 detik, tanpa log)
# sementara heartbeat tetap segar, jadi supervisor menganggap bot sehat
# padahal tidak ada pesan yang terjawab. _GETUPDATES_LAST_OK = epoch
# getUpdates terakhir yang berhasil (0 = belum pernah berhasil);
# ditulis ke heartbeat.json supaya pemantau (supervisor/monitor) bisa
# memeriksa BUKAN HANYA umur heartbeat, tapi juga umur polling terakhir.
_GETUPDATES_LAST_OK = [0.0]
_GETUPDATES_FAIL_STREAK = [0]
_GETUPDATES_ALERT_AT = [0.0]
# Batas alert K1 (Sendy, 7 Des 2026 13:48 WIB): peringatan ke admin
# baru bunyi kalau getUpdates gagal 3x berurutan. Sebelumnya 409
# langsung bunyi di gagal ke-1 dan error lain di ke-6 — bentrok
# sesaat (mis. cek dari luar) memunculkan pesan seram padahal bot
# pulih sendiri dalam hitungan detik. 409 di gagal ke-3 ditangani
# blok K-C di loop utama (jeda polling + pesan ⛔), jadi alert ini
# tidak dobel dengan pesan itu.
_GETUPDATES_ALERT_MIN_STREAK = 3


def _getupdates_should_alert(streak):
    """Apakah kegagalan getUpdates ini layak dikabari ke admin:
    hanya kalau sudah gagal 3x berurutan."""
    return streak >= _GETUPDATES_ALERT_MIN_STREAK
# Audit mendalam kedua 7 Des 2026, K-C: pengaman 409 lintas-host.
# flock di _acquire_single_instance hanya satu-host — TIDAK bisa
# mencegah 409 kalau salinan kedua jalan di mesin lain (insiden
# 7 Des 2026 06:57 WIB: salinan di VM vs bot VPS). Satu-satunya
# detektor lintas-host adalah HTTP 409 itu sendiri. 409 3x
# berurutan -> tulis bot_409_stop.flag + alert keras + tidur 600
# detik antar percobaan getUpdates, TANPA keluar (exit kode 3 akan
# di-restart systemd 10 detik kemudian dan memperparah bentrok —
# unit VPS Restart=always tanpa RestartPreventExitStatus).
# Flag dihapus sendiri begitu polling pulih; supervisor /
# run_vm_bot.sh WAJIB menghormati flag (jangan nyalakan/restart
# selama flag ada). Prasyarat deploy untuk perilaku exit-3 yang
# lebih kuat: unit systemd Restart=on-failure +
# RestartPreventExitStatus=3 + StartLimitIntervalSec=600 /
# StartLimitBurst=3 (butuh keputusan Sendy — unit ada di VPS,
# bukan di repo).
_409_STOP_FLAG = os.path.join(BASE_DIR, "bot_409_stop.flag")
_409_STREAK = [0]
_409_STOP_SLEEP = 600
# Audit mendalam kedua 7 Des 2026, S-B: batch getUpdates malformasi
# berurutan (elemen bukan dict / tanpa update_id int).
_MALFORMED_BATCH_STREAK = [0]
_MALFORMED_ALERT_AT = [0.0]


def write_heartbeat():
    # Heartbeat harus selalu maju, supaya watchdog bisa membedakan bot
    # mati dan bot sibuk. Tulis atomik lewat _save_json (audit 2 Des 2026,
    # S14) dan dijaga interval minimal 10 detik supaya tidak membanjiri.
    # Interval diukur dengan MONOTONIC (2 Des 2026): penjaga berbasis
    # time.time() menekan tulisan heartbeat berjam-jam kalau jam sistem
    # dilompatkan mundur (RDP pernah +7 jam lalu dibetulkan), sehingga
    # heartbeat tampak basi padahal bot hidup. Isi file tetap epoch
    # dinding (ts) supaya pemantau bisa membandingkannya dengan jam nyata.
    now = time.time()
    mono = time.monotonic()
    if mono - _last_hb[0] < 10:
        return
    _last_hb[0] = mono
    try:
        _hb = {"ts": int(now), "pid": os.getpid(),
               "time": wib_str("%Y-%m-%d %H:%M:%S")}
        if _GETUPDATES_LAST_OK[0] > 0:
            _hb["last_getupdates_ok"] = int(_GETUPDATES_LAST_OK[0])
        _save_json(HEARTBEAT_FILE, _hb)
    except Exception:
        pass


def next_daily_create_seq():
    """Kode unik urutan PEMBUATAN order harian (WIB), reset tiap 00:00.
    Dipakai sebagai ujung nomor order (GSB-...-NNN), seperti kode unik
    Karuhun yang membedakan tiap pembayaran (Sendy, 2 Des 2026
    02:44 WIB). Berbeda dari next_daily_order_no yang hanya menghitung
    order yang sudah DIBAYAR: ini menghitung SEMUA order yang DIBUAT
    hari ini (termasuk yang dibatalkan sebelum bayar), supaya tiap
    nomor order unik. Disimpan di daily_create_count.json; kalau file
    hilang/rusak, dihitung ulang dari orders.json. Baca-tambah-tulis
    dibungkus DATA_LOCK supaya dua order yang dibuat bersamaan tidak
    dapat nomor yang sama."""
    with DATA_LOCK:
        today = time.strftime("%Y-%m-%d", time.gmtime(time.time() + 7 * 3600))
        data = {}
        try:
            with open(DAILY_CREATE_COUNT_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = {}
        if data.get("date") == today:
            n = int(data.get("count") or 0) + 1
        else:
            n = 1
            try:
                for o in load_orders():
                    ts = o.get("created_at") or 0
                    d = time.strftime("%Y-%m-%d", time.gmtime(ts + 7 * 3600))
                    if d == today:
                        n += 1
            except Exception:
                pass
        data = {"date": today, "count": n}
        try:
            _save_json(DAILY_CREATE_COUNT_FILE, data)
        except Exception as e:
            log("gagal simpan daily_create_count: %s" % e)
        return n


def new_order_id():
    """Nomor order: GSB-TANGGAL-JAM-HEX_ACAK-KODE_UNIK_HARIAN.
    Contoh: GSB-20261202-024500-9F3A_7C1E-001.
    Format baru (Sendy, 2 Des 2026 02:41-02:44 WIB): tambah jam
    (HHMMSS WIB) supaya order beda detik tidak pernah sama, 8 huruf
    acak (token_hex(4)) dengan simbol _ di tengah, dan kode unik
    harian (001, 002, ...) di belakang seperti kode unik Karuhun —
    reset tiap 00:00 WIB. Simbol _ dipilih karena AMAN di semua
    tempat ID ini dipakai (kunci idempotensi MM, nama file
    gsuite_<id>.txt di Windows, callback Telegram, deskripsi
    Karuhun); simbol lain (# @ ! / spasi) bisa ditolak MM / merusak
    nama file / diartikan hashtag. Format lama (GSB-TANGGAL-6HEX)
    tetap bisa dibaca kode lain yang mem-parsing ID (order lama
    tidak berubah)."""
    _hex = secrets.token_hex(4).upper()
    return "GSB-%s-%s-%s_%s-%03d" % (
        wib_str("%Y%m%d"), wib_str("%H%M%S"),
        _hex[:4], _hex[4:], next_daily_create_seq())


PLACING_ORDER_TIMEOUT = 3600  # detik; order placing lebih lama dari ini dianggap macet.
# HARUS lebih besar dari durasi maksimum mm_create_order (~33 menit:
# 6 percobaan x timeout 310 detik + jeda 20 detik). Dulu 600 detik,
# sehingga order yang masih sah diproses MM direset jadi failed_api
# lalu retry berjalan bersamaan dengan fulfill pertama -> order MM
# ganda, modal terpotong 2x (audit 1 Des 2026, temuan K4).


def find_pending_order(orders, chat_id):
    """Cari pesanan aktif pembeli. Order placing_order yang sudah lebih
    dari PLACING_ORDER_TIMEOUT detik dianggap macet (misal bot restart
    saat proses): status diubah jadi failed_api supaya pembeli tidak
    terkunci selamanya dan bisa order lagi. TAPI jangan ubah buta
    berdasarkan jam saja (audit 2 Des 2026, K3): cek dulu status MM-nya
    sekali. Hanya ubah ke failed_api kalau MM bilang failed / tidak
    ditemukan. Kalau MM bilang processing/success, biarkan placing_order
    dan refresh placing_since (fulfill mungkin masih jalan). Order tanpa
    trx_id yang thread fulfill-nya masih berjalan (FULFILL_IN_PROGRESS)
    JANGAN pernah diubah — thread itu mungkin masih di dalam
    mm_create_order dan belum sempat membaca trx-nya."""
    changed = False
    now = int(time.time())
    for o in orders:
        if (o.get("buyer_chat_id") == chat_id
                and o.get("status") == "placing_order"):
            since = o.get("placing_since") or o.get("created_at") or 0
            if now - since > PLACING_ORDER_TIMEOUT:
                _trx = o.get("trx_id")
                if not _trx and o.get("order_id") in FULFILL_IN_PROGRESS:
                    # Thread fulfill masih di dalam mm_create_order dan
                    # belum punya trx: jangan sentuh, refresh waktunya
                    # supaya tidak dicek lagi sebelum timeout berikut.
                    o["placing_since"] = now
                    changed = True
                    continue
                if _trx:
                    _st, _d = _poll_mm_order_once(_trx)
                    if _st == "processing":
                        # MM masih proses: jangan ubah jadi failed_api
                        # (itu yang bikin retry membuat order MM kedua).
                        # Refresh waktunya saja.
                        o["placing_since"] = now
                        changed = True
                        log("find_pending %s: MM %s masih processing, biarkan placing_order" % (
                            o.get("order_id"), _trx))
                        continue
                    if _st == "done":
                        # MM sudah sukses tapi bot belum sempat kirim
                        # akun (fulfill mati di tengah). Ubah ke
                        # failed_api supaya sapuan mengadopsi trx yang
                        # sudah sukses ini dan mengirim akunnya — TIDAK
                        # membuat order baru.
                        o["status"] = "failed_api"
                        o["api_error"] = "placing_order timeout, MM %s sudah sukses, adopsi trx" % _trx
                        changed = True
                        continue
                    if _st == "unknown":
                        # Status MM tidak bisa dibaca: jangan ubah
                        # berdasarkan dugaan. Refresh waktu, cek lagi
                        # di interaksi berikut.
                        o["placing_since"] = now
                        changed = True
                        continue
                    # _st == "failed": MM jelas gagal -> aman diubah.
                o["status"] = "failed_api"
                o["api_error"] = "timeout placing_order, cek manual ke MM"
                changed = True
    if changed:
        save_orders(orders)
    for o in orders:
        if o.get("buyer_chat_id") == chat_id and o.get("status") in (
                "awaiting_proof", "awaiting_ipaymu", "awaiting_karuhun", "awaiting_2328", "awaiting_admin", "placing_order",
                "awaiting_payment_choice"):
            return o
    return None


def find_order(orders, order_id):
    for o in orders:
        # Perawatan 21 Des 2026 pagi: entri korup bukan dict di
        # orders.json tidak boleh memacetkan pencarian order valid.
        if isinstance(o, dict) and o.get("order_id") == order_id:
            return o
    return None


def buyer_stats(chat_id):
    orders = load_orders()
    mine = [o for o in orders if o.get("buyer_chat_id") == chat_id]
    done = [o for o in mine if o.get("status") == "done"]
    total = sum(o.get("sell_total") or 0 for o in done)
    akun = sum(o.get("accounts_created") or o.get("quantity") or 0 for o in done)
    return total, akun


def gsuite_quantities_for_user(chat_id, dur):
    """Daftar jumlah GSuite yang ditampilkan ke pengguna ini.
    Qty 10 tampil untuk SEMUA pengguna sejak 9 Des 2026 (promo 10 pcs
    dihapus, qty 10 kini harga list normal). Sejak 10 Des 2026 tombol
    10 di SEMUA durasi Regular memesan 10 pcs di durasi itu (aturan
    lama pindah ke 1 Hari dicabut). YouTube B (dur 35) tidak berubah."""
    return list(GSUITE_QUANTITIES)


# ---------- LANGGANAN OTOMATIS (Sendy, 7 Des 2026) ----------
# File subscriptions.json:
#   {"subscriptions": [{"id": "SUB-XXXXXX", "pemilik": chat_id,
#     "product": "regular_7d", "quantity": 50, "tipe": "otomatis",
#     "interval_days": 7, "next_due": epoch, "status": "aktif"/
#     "dibatalkan", "dibuat": epoch, "terakhir": epoch|None,
#     "last_order_id": order_id|None}, ...]}
# Satu langganan aktif per produk per pengguna. Saat jatuh tempo,
# bot buatkan order lewat jalur order biasa (gerbang + harga yang
# sama, is_po=True supaya stok habis jadi Pre-Order berbayar dari
# dompet) lalu bayar pakai saldo. Saldo kurang -> kabari sekali,
# lewati siklus itu (next_due maju ke siklus berikut, tanpa retry).
SUBSCRIPTION_LABELS = {"regular_1d": "Regular 1 Hari",
                       "regular_3d": "Regular 3 Hari",
                       "regular_7d": "Regular 7 Hari"}


def _load_subscriptions():
    d = _load_json_with_backup(SUBSCRIPTIONS_FILE, {})
    if not isinstance(d, dict) or not isinstance(d.get("subscriptions"), list):
        return {"subscriptions": []}
    return d


def _save_subscriptions(data):
    # Audit mendalam kedua 7 Des 2026, K-B: guard dulu
    # _load_json(SUBSCRIPTIONS_FILE, None) — rotasi TIDAK PERNAH
    # jalan. Sekarang {} + seluruh simpan dibungkus DATA_LOCK.
    with DATA_LOCK:
        try:
            if isinstance(_load_json(SUBSCRIPTIONS_FILE, {}), dict):
                _rotate_backup(SUBSCRIPTIONS_FILE)
        except Exception:
            pass
        _save_json(SUBSCRIPTIONS_FILE, data)


def _sub_label(sub):
    return SUBSCRIPTION_LABELS.get(sub.get("product"), sub.get("product") or "-")


def subscription_create(chat_id, product_id, quantity):
    """Buat langganan aktif. Balik (sub, None) kalau berhasil,
    (None, pesan_gagal) kalau tidak (produk tidak bisa dilanggan /
    jumlah tidak valid / sudah ada langganan aktif produk itu)."""
    if product_id not in SUBSCRIPTION_PRODUCTS:
        return None, "Produk itu tidak bisa dilanggan."
    try:
        quantity = int(quantity or 0)
    except Exception:
        return None, "Jumlah tidak valid."
    if quantity < MIN_GSUITE_QTY or quantity > MAX_ORDER_QTY:
        return None, "Jumlah langganan %s-%s akun." % (MIN_GSUITE_QTY, MAX_ORDER_QTY)
    # S-H: cek duplikat + append atomik (dua create bersamaan untuk
    # pengguna+produk yang sama bisa lolos cek yang sama-sama kosong).
    with DATA_LOCK:
        data = _load_subscriptions()
        for s in data.get("subscriptions") or []:
            if (isinstance(s, dict) and s.get("pemilik") == chat_id and s.get("product") == product_id
                    and s.get("status") == "aktif"):
                return None, ("Kamu sudah punya langganan aktif untuk %s. "
                              "Batalkan dulu kalau mau ganti." % SUBSCRIPTION_LABELS.get(product_id))
        now = int(time.time())
        days = SUBSCRIPTION_DUR_DAYS[product_id]
        # S-B6: ID "SUB-" + 3 byte hex (~16,7 jt kombinasi) — ulang
        # generate sampai unik supaya dua langganan tidak berbagi ID.
        _existing_ids = {str(s.get("id") or "")
                         for s in data.get("subscriptions") or []
                         if isinstance(s, dict)}
        _sub_id = "SUB-" + secrets.token_hex(3).upper()
        while _sub_id in _existing_ids:
            _sub_id = "SUB-" + secrets.token_hex(3).upper()
        sub = {"id": _sub_id,
               "pemilik": chat_id, "product": product_id,
               "quantity": quantity,
               "tipe": (get_prefs(chat_id).get("tipe") or "otomatis"),
               "interval_days": days, "next_due": now + days * 86400,
               "status": "aktif", "dibuat": now, "terakhir": None,
               "last_order_id": None}
        data.setdefault("subscriptions", []).append(sub)
        _save_subscriptions(data)
    log("langganan %s dibuat %s: %s x%s tiap %s hari"
        % (sub["id"], chat_id, product_id, quantity, days))
    return sub, None


def _subscription_expected_charge(chat_id, product_id, quantity, product):
    """Tagihan per siklus langganan (harga order ulang, harga flat):
    rumus yang sama seperti create_order_and_show_qris
    (sell_price_for_user; topup 7% tier lama dihapus 9 Des 2026).
    Dipakai cek saldo sebelum order dibuat, supaya saldo kurang
    ketahuan sebelum ada order nyangkut."""
    sell_each = sell_price_for_user(product_id, quantity, chat_id)
    if sell_each is None:
        sell_each = product.get("price_per_account") or 0
    # Diskon Setia (12 Des 2026) berlaku juga langganan, dihitung
    # live tiap siklus dari order selesai pembeli saat itu.
    return loyalty_discounted_total(chat_id, sell_each * quantity)


def _subscription_resume_firing(sub, now):
    """Lanjutkan siklus langganan yang diklaim sebelum crash (audit
    mendalam 15 Des 2026). Klaim sub["firing"] disimpan persisten
    sebelum order dibuat; di sini order siklus itu dicari dan
    diselesaikan apa adanya:
    - order sudah berbayar: siklus dicatat selesai, next_due maju
      dari waktu klaim, TIDAK ada order/debit kedua.
    - order masih awaiting_payment_choice: bayar order yang sama
      (debit idempoten per order), bukan buat order baru.
    - order batal/kedaluwarsa: siklus dilewati, next_due maju.
    - order tidak ketemu: create tidak pernah mendarat; klaim
      dilepas dan siklus dicoba lagi sapuan berikut, maks 3x,
      sesudah itu dilewati supaya tidak macet selamanya.
    Balik True kalau siklus berakhir berbayar."""
    buyer = sub.get("pemilik")
    pid = sub.get("product")
    qty = _safe_int(sub.get("quantity"), 0)
    interval = _safe_int(sub.get("interval_days"),
                         SUBSCRIPTION_DUR_DAYS.get(pid, 7)) or 7
    firing = sub.get("firing") if isinstance(sub.get("firing"), dict) else {}
    started = _safe_int(firing.get("started_at"), now) or now
    orders = load_orders()
    order = None
    if firing.get("order_id"):
        order = find_order(orders, firing["order_id"])
    if order is None:
        # Crash di tengah create sebelum klaim tertaut: cari order
        # pembeli ini yang lahir sesudah klaim (tag langganan atau
        # produk+jumlah sama, masih menunggu bayar/diproses).
        _cands = [o for o in orders
                  if isinstance(o, dict)
                  and o.get("buyer_chat_id") == buyer
                  and _safe_int(o.get("created_at"), 0) >= started - 120
                  and (o.get("subscription_id") == sub.get("id")
                       or (o.get("product") == pid
                           and _safe_int(o.get("quantity"), 0) == qty
                           and o.get("status") in (
                               "awaiting_payment_choice",
                               "awaiting_admin", "preorder_waiting",
                               "placing_order")))]
        if len(_cands) == 1:
            order = _cands[0]
    if order is None:
        attempts = _safe_int(firing.get("attempts"), 1) or 1
        sub.pop("firing", None)
        if attempts >= 3:
            sub.pop("firing_attempts", None)
            sub["next_due"] = int(now) + interval * 86400
            log("langganan %s: klaim siklus tanpa order %sx, dilewati"
                % (sub.get("id"), attempts))
        else:
            sub["firing_attempts"] = attempts
            log("langganan %s: klaim siklus tanpa order, coba lagi "
                "sapuan berikut (percobaan %s)" % (sub.get("id"), attempts))
        return False
    status = order.get("status")
    if status in ("cancelled", "expired_karuhun"):
        sub.pop("firing", None)
        sub.pop("firing_attempts", None)
        sub["next_due"] = started + interval * 86400
        log("langganan %s: order siklus %s batal, siklus dilewati"
            % (sub.get("id"), order.get("order_id")))
        return False
    if status == "awaiting_payment_choice":
        # Order siklus sudah dibuat tapi belum dibayar (crash sebelum
        # pay_with_balance): bayar order yang sama sekarang.
        if not pay_with_balance(buyer, order["order_id"]):
            fresh = find_order(load_orders(), order["order_id"])
            if fresh and fresh.get("status") == "awaiting_payment_choice":
                fresh["status"] = "cancelled"
                fresh["cancelled_at"] = int(time.time())
                save_one_order(fresh)
            sub.pop("firing", None)
            sub.pop("firing_attempts", None)
            sub["next_due"] = started + interval * 86400
            send_message(buyer,
                         "🔁 Langganan %s (%s akun) dilewati siklus ini: "
                         "tidak bisa diproses. Dicoba lagi di siklus "
                         "berikutnya." % (_sub_label(sub), qty))
            return False
        order = find_order(load_orders(), order["order_id"]) or order
    # Order siklus sudah berbayar: catat selesai tanpa order kedua.
    _actual = _safe_int(order.get("balance_paid"), 0) or _safe_int(
        order.get("manual_total"), 0)
    sub["terakhir"] = started
    sub["last_order_id"] = order.get("order_id")
    if _actual:
        sub["last_charge"] = _actual
    sub.pop("firing", None)
    sub.pop("firing_attempts", None)
    sub["next_due"] = started + interval * 86400
    log("langganan %s: siklus pulih dari klaim, order %s sudah berbayar"
        % (sub.get("id"), order.get("order_id")))
    send_message(buyer,
                 "🔁 Langganan jalan: %s • %s akun sudah dipesan otomatis "
                 "dan dibayar dari saldo kamu (%s). Akun menyusul begitu "
                 "dibuat supplier."
                 % (_sub_label(sub), qty, rp(_actual)))
    return True


def _subscription_fire(sub, now):
    """Satu langganan jatuh tempo: buatkan order + bayar dari saldo.
    next_due SELALU maju ke siklus berikut (dari sekarang, bukan dari
    next_due lama — bot mati berhari-hari tidak menembak order
    susulan). Balik True kalau order berhasil dibayar."""
    buyer = sub.get("pemilik")
    pid = sub.get("product")
    # Perawatan 21 Des 2026 (skenario j): quantity/interval korup
    # ("abc") dulu melempar ValueError dan, lewat handler sapuan,
    # memacetkan langganan valid berikutnya. Fail-safe per langganan.
    qty = _safe_int(sub.get("quantity"), 0)
    interval = _safe_int(sub.get("interval_days"),
                         SUBSCRIPTION_DUR_DAYS.get(pid, 7)) or 7

    def _advance():
        sub["next_due"] = int(now) + interval * 86400

    def _skip(reason, reason_key, notify=True):
        # S-B5/R4: semua alasan skip dikabari ke pembeli (dulu hanya
        # saldo kurang yang dikabari, sisanya diam) — tapi SEKALI per
        # alasan per 24 jam, bukan tiap sapuan (sapuan jalan tiap
        # 10 menit, produk dijeda berhari-hari jangan jadi spam).
        log("langganan %s dilewati: %s" % (sub.get("id"), reason))
        if notify:
            _k = (str(sub.get("id")), reason_key)
            _last = _SUB_SKIP_NOTIFIED.get(_k) or 0
            if int(now) - _last >= 86400:
                _SUB_SKIP_NOTIFIED[_k] = int(now)
                send_message(buyer,
                             "🔁 Langganan %s (%s akun) dilewati siklus ini: %s "
                             "Dicoba lagi di siklus berikutnya."
                             % (_sub_label(sub), qty, reason))
        sub.pop("firing", None)
        _advance()
        return False

    # Audit mendalam 15 Des 2026, langganan tahan crash: siklus yang
    # sempat diklaim tapi bot crash sebelum next_due tersimpan
    # dilanjutkan dari klaimnya, BUKAN ditembak ulang sebagai siklus
    # baru (dulu: order + debit kedua untuk siklus yang sama).
    if sub.get("firing"):
        if not isinstance(sub.get("firing"), dict):
            return _skip("data siklus langganan tidak valid.", "corrupt")
        return _subscription_resume_firing(sub, now)
    if qty < MIN_GSUITE_QTY or qty > MAX_ORDER_QTY:
        return _skip("jumlah langganan tidak valid.", "corrupt")

    products = get_products(force=True)
    product = find_product(products, pid) if products else None
    if not product or is_paused(pid):
        return _skip("produk tidak tersedia / dijeda.", "unavailable")
    if find_pending_order(load_orders(), buyer):
        return _skip("kamu masih punya pesanan aktif.", "pending")
    # Area 2 #2: siklus sebelumnya masih Pre-Order menunggu — jangan
    # debit lagi untuk siklus baru (find_pending_order tidak menganggap
    # preorder_waiting sebagai pending).
    _last_oid = sub.get("last_order_id")
    if _last_oid:
        _last = find_order(load_orders(), _last_oid)
        if _last and _last.get("status") == "preorder_waiting":
            return _skip("siklus sebelumnya masih Pre-Order menunggu stok.",
                         "prev_po")
    # S-B7: simpan draf + input pembeli yang sedang aktif — _fire
    # menimpa draf dengan draf langganan; pulihkan sesudahnya supaya
    # order manual yang sedang disusun pembeli tidak hilang.
    try:
        _saved_state = dict(get_state(buyer))
    except Exception:
        _saved_state = {}
    _created_id = [None]
    try:
        users = load_users()
        username = ((users.get(str(buyer)) or {}).get("username") or "")
        _dur_map = {"regular_1d": "1", "regular_3d": "3", "regular_7d": "7"}
        set_state(buyer, draft={"product": pid, "quantity": qty,
                                "dur": _dur_map.get(pid) or "7",
                                "tipe": sub.get("tipe") or "otomatis"})
        # S2: tagihan dihitung SETELAH draf direset (dulu SEBELUM —
        # draf lama ikut terhitung, tampil Rp39.000 padahal
        # tagihan sebenarnya Rp43.500). Harga di sini = harga list
        # (topup tier lama + diskon lama dihapus 9 Des 2026).
        expected = _subscription_expected_charge(buyer, pid, qty, product)
        if get_user_balance(buyer) < expected:
            return _skip("saldo kamu kurang (%s, butuh %s)."
                         % (rp(get_user_balance(buyer)), rp(expected)),
                         "balance")
        # is_po=True: kalau stok habis, order jadi Pre-Order berbayar dari
        # dompet (aliran PO yang sudah ada); kalau stok cukup, order biasa.
        # show_payment=False: layar pilih bayar tidak ditampilkan — order
        # langsung dibayar dari saldo di bawah.
        # Langganan: harga list (diskon lama dihapus 9 Des 2026).
        # Klaim siklus persisten SEBELUM order dibuat: crash sesudah
        # ini dilanjutkan _subscription_resume_firing dari klaim ini.
        sub["firing"] = {"cycle_due": _safe_int(sub.get("next_due"), now) or now,
                         "started_at": int(now), "order_id": None,
                         "attempts": _safe_int(sub.get("firing_attempts"), 0) + 1}
        _subscription_save_one(sub)
        created = create_order_and_show_qris(
            buyer, username, is_po=True, show_payment=False)
        if not created or created.get("status") != "awaiting_payment_choice":
            # Gerbang di create_order gagal (pesan penjelas sudah dikirim
            # di sana, mis. produk dijeda / stok habis tanpa PO).
            return _skip("order tidak bisa dibuat.", "create", notify=False)
        _created_id[0] = created.get("order_id")
        # Tautkan order ke klaim siklus sebelum bayar, di order dan
        # di langganan, supaya resume sesudah crash menemukan order
        # yang sama dan tidak membuat order kedua.
        try:
            _tag = find_order(load_orders(), created["order_id"])
            if _tag:
                _tag["subscription_id"] = sub.get("id")
                _tag["subscription_cycle"] = sub["firing"]["cycle_due"]
                save_one_order(_tag)
            sub["firing"]["order_id"] = created["order_id"]
            _subscription_save_one(sub)
        except Exception as e:
            log("langganan %s: tautkan klaim siklus gagal %s"
                % (sub.get("id"), e))
        _actual = _safe_int(created.get("manual_total"), 0) or expected
        if not pay_with_balance(buyer, created["order_id"]):
            # Saldo berubah di antara cek dan bayar, atau gerbang gagal:
            # batalkan order yang baru dibuat supaya tidak nyangkut dan
            # menghalangi order manual pembeli.
            fresh = find_order(load_orders(), created["order_id"])
            if fresh and fresh.get("status") == "awaiting_payment_choice":
                fresh["status"] = "cancelled"
                save_one_order(fresh)
            return _skip("tidak bisa diproses siklus ini.", "payfail")
        sub["terakhir"] = int(now)
        sub["last_order_id"] = created["order_id"]
        # S-B4: tagihan siklus ini berubah dari siklus sebelumnya
        # (harga/tier naik) -> kabari eksplisit lama -> baru di pesan
        # sukses (persetujuan pra-bayar tidak mungkin di auto-renew).
        _prev_charge = sub.get("last_charge")
        sub["last_charge"] = _actual
        sub.pop("firing", None)
        sub.pop("firing_attempts", None)
        _advance()
        _msg = ("🔁 Langganan jalan: %s • %s akun sudah dipesan otomatis "
                "dan dibayar dari saldo kamu (%s). Akun menyusul begitu "
                "dibuat supplier." % (_sub_label(sub), qty, rp(_actual)))
        if _prev_charge and _safe_int(_prev_charge, 0) != _actual:
            _msg += ("\n\nTagihan siklus ini berubah dari %s menjadi %s "
                     "(harga / tier berubah)." % (rp(_prev_charge), rp(_actual)))
        # Area 2 #2: kalau hasil akhirnya Pre-Order (stok habis saat
        # bayar), kabari eksplisit — bukan pesan sukses normal.
        _paid = find_order(load_orders(), created["order_id"])
        if _paid and _paid.get("status") == "preorder_waiting":
            _msg += ("\n\nStok sedang habis, pesanan ini jadi Pre-Order dan "
                     "akan dipenuhi otomatis begitu stok kembali.")
        send_message(buyer, _msg)
        return True
    except Exception:
        # S-B8: exception di tengah _fire jangan tinggalkan order
        # nyangkut — batalkan order yang dibuat _fire ini kalau masih
        # di pilihan bayar, lalu lempar lagi supaya sweep mencatat +
        # memajukan next_due.
        try:
            if _created_id[0]:
                _f = find_order(load_orders(), _created_id[0])
                if _f and _f.get("status") == "awaiting_payment_choice":
                    _f["status"] = "cancelled"
                    save_one_order(_f)
        except Exception:
            pass
        raise
    finally:
        # S-B7: pulihkan draf + input pembeli.
        try:
            with DATA_LOCK:
                states = load_states()
                if _saved_state:
                    states[str(buyer)] = _saved_state
                else:
                    states.pop(str(buyer), None)
                save_states(states)
        except Exception:
            pass


# Throttle notifikasi skip langganan: (sub_id, alasan) -> epoch terakhir
# dikabari (sekali per 24 jam, di memori saja).
_SUB_SKIP_NOTIFIED = {}


def _subscription_save_one(sub):
    """Simpan satu langganan (merge): muat segar, ganti entri dengan id
    yang sama. Jangan timpa status 'dibatalkan' yang diubah admin di
    tengah _fire — pertahankan batalnya (next_due/terakhir tetap
    diambil dari hasil _fire)."""
    with DATA_LOCK:
        data = _load_subscriptions()
        _subs = data.setdefault("subscriptions", [])
        for _i, _s in enumerate(_subs):
            if isinstance(_s, dict) and str(_s.get("id")) == str(sub.get("id")):
                if _s.get("status") == "dibatalkan" and sub.get("status") != "dibatalkan":
                    _merged = dict(sub)
                    _merged["status"] = "dibatalkan"
                    _subs[_i] = _merged
                else:
                    _subs[_i] = sub
                break
        else:
            _subs.append(sub)
        _save_subscriptions(data)


def subscription_sweep_once(now=None):
    """Satu putaran sapuan langganan: semua langganan aktif yang sudah
    jatuh tempo diproses. Balik jumlah langganan yang benar-benar
    berhasil dibayar (S-B5: dulu len(due) walau semua dilewati)."""
    if not _sweep_try_acquire("subscription"):
        return 0
    try:
        return _subscription_sweep_once_inner(now)
    finally:
        _sweep_release("subscription")


def _subscription_sweep_once_inner(now=None):
    now = int(time.time()) if now is None else int(now)
    data = _load_subscriptions()
    # Perawatan 21 Des 2026 (skenario j): satu entri korup (bukan
    # dict / next_due "abc") dulu melempar di comprehension ini dan
    # memacetkan SEMUA langganan jatuh tempo tiap sapuan. Entri
    # korup dilewati, langganan valid tetap jalan. next_due korup
    # tanpa klaim firing dianggap belum jatuh tempo (fail-safe,
    # jangan debit berdasarkan tanggal yang tidak terbaca).
    due = [s for s in data.get("subscriptions") or []
           if isinstance(s, dict) and s.get("status") == "aktif"
           and (bool(s.get("firing"))
                or (isinstance(s.get("next_due"), (int, float))
                    and not isinstance(s.get("next_due"), bool)
                    and int(s.get("next_due")) <= now))]
    if not due:
        return 0
    paid = 0
    for sub in due:
        try:
            if _subscription_fire(sub, now):
                paid += 1
        except Exception as e:
            log("langganan %s error: %s" % (sub.get("id"), e))
            sub["next_due"] = (now + (_safe_int(
                sub.get("interval_days"), 7) or 7) * 86400)
        # K-E: simpan per langganan segera setelah _fire (reload segar
        # + merge dalam DATA_LOCK) — dulu load-sekali / save-sekali-di-
        # akhir: crash = order + debit ganda, dan batal admin bisa
        # tertimpa save akhir.
        _subscription_save_one(sub)
    return paid


def subscription_sweep_loop():
    """Thread latar: sapu langganan tiap SUBSCRIPTION_SWEEP_INTERVAL."""
    while True:
        try:
            subscription_sweep_once()
        except Exception as e:
            log("subscription sweep error %s" % e)
        time.sleep(SUBSCRIPTION_SWEEP_INTERVAL)


# ---------- PENGINGAT KADALUWARSA (Sendy, 7 Des 2026) ----------
# Dari order done: tanggal habis = expires_at supplier (kalau ada),
# kalau tidak created_at + durasi produk. Satu pengingat per order,
# 24 jam sebelum habis, dengan tombol order ulang (layar order yang
# sama seperti tombol "🔄 Beli Lagi" — produk + jumlah sudah terisi,
# pembeli tinggal tekan Bayar). Hotmail tidak punya masa aktif,
# jadi tidak diingatkan.
EXPIRY_DUR_DAYS = {"regular_1d": 1, "regular_3d": 3, "regular_7d": 7,
                   "gxp_gpy": 1}


def _set_order_done(order):
    """Tandai order selesai + catat waktu akun dikirim (delivered_at).
    Dipakai SEMUA jalur yang menutup order jadi done (fulfill biasa,
    sapuan adopsi trx, kirim ulang delivery_failed / delivery_parked),
    supaya pengingat kadaluarsa memakai waktu kirim, bukan waktu order
    dibuat (audit mendalam kedua 7 Des 2026, #7). Tidak menyimpan —
    pemanggil tetap save_one_order seperti biasa."""
    order["status"] = "done"
    order["delivered_at"] = int(time.time())
    # Audit mendalam 15 Des 2026: status done disimpan SEBELUM akun
    # dikirim; crash di antaranya dulu membuat akun tidak pernah
    # sampai dan tidak ada sapuan yang tahu. delivery_pending
    # menandai kewajiban kirim yang belum terbukti selesai;
    # deliver_accounts membersihkannya sesudah kirim berhasil, dan
    # sapuan delivery_failed ikut menggarap done+delivery_pending.
    if not order.get("accounts_delivered_at"):
        order["delivery_pending"] = True


def _order_expiry_epoch(order):
    """Epoch tanggal habis akun order ini, atau None kalau tidak bisa
    dihitung (mis. Hotmail yang tidak punya masa aktif)."""
    iso = order.get("expires_at")
    if iso is not None and not isinstance(iso, str):
        # E-B4: expires_at epoch (int/float, kadang milidetik) — dulu
        # ditelan diam-diam karena fromisoformat melempar.
        try:
            _e = float(iso)
            if _e > 1e12:
                _e = _e / 1000.0
            return int(_e)
        except Exception:
            pass
    if iso:
        try:
            from datetime import datetime, timezone
            s = str(iso).strip()
            if s.endswith("Z"):
                s = s[:-1] + "+00:00"
            dt = datetime.fromisoformat(s)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return int(dt.timestamp())
        except Exception:
            pass
    dur = EXPIRY_DUR_DAYS.get(order.get("product"))
    if not dur:
        return None
    try:
        # Audit mendalam kedua 7 Des 2026, #7: fallback dari waktu
        # akun DIKIRIM (delivered_at), bukan waktu order dibuat —
        # PO/GXP yang menunggu berhari-hari sebelum akun dikirim
        # pengingatnya jadi terlalu dini / sudah lewat.
        _base = int(order.get("delivered_at") or order.get("created_at") or 0)
        return _base + dur * 86400
    except Exception:
        return None


def expiry_reminder_sweep_once(now=None):
    """Satu putaran sapuan pengingat: order done yang habis dalam
    24 jam ke depan dan belum diingatkan -> kirim satu pengingat.
    Balik jumlah pengingat yang terkirim."""
    if not _sweep_try_acquire("expiry_reminder"):
        return 0
    try:
        return _expiry_reminder_sweep_once_inner(now)
    finally:
        _sweep_release("expiry_reminder")


def _expiry_reminder_sweep_once_inner(now=None):
    now = int(time.time()) if now is None else int(now)
    sent = 0
    for o in load_orders():
        if o.get("status") != "done" or o.get("expiry_reminded"):
            continue
        exp = _order_expiry_epoch(o)
        if not exp:
            continue
        # E-B2: jendela catch-up 1 jam ke belakang — sapuan jalan
        # tiap jam, order yang habis 5 menit sebelum sapuan jalan
        # tidak boleh terlewat selamanya.
        if -3600 < exp - now <= EXPIRY_REMINDER_BEFORE:
            buyer = o.get("buyer_chat_id")
            if not buyer:
                continue
            label = o.get("product_name") or o.get("product") or "GSuite"
            res = send_message(
                buyer,
                "⏰ Akun kamu hampir habis!\n"
                "\n"
                "Produk: %s\n"
                "Jumlah: %s akun\n"
                "Aktif sampai: %s\n"
                "\n"
                "Order lagi dengan produk + jumlah yang sama:" % (
                    label, o.get("quantity"),
                    wib_str("%d %b %Y, %H:%M WIB", exp)),
                reply_markup=inline_keyboard([
                    [("🔄 Order Lagi", "reorder:%s" % o.get("order_id"), "success")],
                    [("◈ Order", "order", "primary")],
                ]))
            if res.get("ok"):
                o["expiry_reminded"] = True
                try:
                    # S-I: hitung terkirim HANYA kalau save berhasil —
                    # dulu except: pass lalu sent += 1, jadi pengingat
                    # yang gagal tersimpan dihitung terkirim dan bisa
                    # terkirim ganda di sapuan berikut.
                    save_one_order(o)
                    sent += 1
                except Exception as e:
                    log("expiry reminder %s: save gagal setelah kirim (%s)"
                        % (o.get("order_id"), e))
    return sent


def expiry_reminder_loop():
    """Thread latar: sapu pengingat kadaluarsa tiap
    EXPIRY_REMINDER_INTERVAL (1 jam)."""
    while True:
        try:
            expiry_reminder_sweep_once()
        except Exception as e:
            log("expiry reminder error %s" % e)
        time.sleep(EXPIRY_REMINDER_INTERVAL)


def sell_price_for_user(product_id, quantity, chat_id):
    """Sell price per account for this order (one flat price for all
    users since 9 Dec 2026, Sendy: hapus semua jalur di bawah
    Rp50.000 untung per Rp100.000 modal).
    Dihapus 9 Des 2026: promo 10 pcs (qty 10 + pengguna baru ->
    Rp230/Rp190), promo GXP Rp1.350 Jumat-Minggu, dan tier lama
    grandfathered (harga lama + 7% topup). Qty 10 kini harga list
    normal Rp240 seperti jumlah lainnya. GXP harga list flat
    Rp2.400 setiap hari. Hotmail tidak pernah promo."""
    if product_id == "gxp_gpy":
        return gxp_sell_price()
    return tier_sell_price(product_id)


# ---------- TIER PENGGUNA SETIA + DISKON SETIA (Sendy, 12 Des 2026) ----------
# Tangga final disetujui 20:11 WIB: Pemula 0-2 (0%), Perunggu 3-5
# (3%), Perak 6-9 (3,5%), Emas 10-24 (5%), Berlian 25-49 (6%),
# Legenda 50-99 (7%), Sultan Abadi 100+ (10%). Berdasarkan order
# selesai berbayar, order lama ikut dihitung (retroaktif). Diskon
# diterapkan di TOTAL order (bukan per akun). Modal supplier dan
# gerbang saldo reseller TIDAK berubah. Top up saldo tidak didiskon.
# Admin diperlakukan sama seperti pembeli.
LOYALTY_PRODUCTS = {"regular_1d", "regular_3d", "regular_7d",
                    "hotmail", "gxp_gpy", GACHA_PRODUCT_ID}
# (min order, emoji, nama ID, nama EN, persen diskon)
LOYALTY_TIERS = (
    (0, "🌱", "Pemula", "Beginner", 0),
    (3, "🥉", "Perunggu", "Bronze", 3),
    (6, "🥈", "Perak", "Silver", 3.5),
    (10, "🥇", "Emas", "Gold", 5),
    (25, "💎", "Berlian", "Diamond", 6),
    (50, "👑", "Legenda", "Legend", 7),
    (100, "🏆", "Sultan Abadi", "Eternal Sultan", 10),
)


def _loyalty_is_en(chat_id):
    try:
        return user_lang(chat_id) == "en"
    except Exception:
        return False


def _fmt_pct(pct, en=False):
    """3 -> '3', 3.5 -> '3,5' (ID) / '3.5' (EN). Tanpa ekor nol."""
    try:
        v = float(pct or 0)
    except (TypeError, ValueError):
        v = 0.0
    s = ("%.1f" % v).rstrip("0").rstrip(".")
    return s if en else s.replace(".", ",")


def loyalty_completed_count(chat_id, orders=None):
    """Jumlah order selesai BERBAYAR pembeli ini untuk tier setia.
    Dihitung: status done, produk Regular/Hotmail/GSuite Special,
    nominal bayar > 0. Tidak dihitung: batal/refund/kedaluwarsa,
    giveaway (harga 0 / penanda giveaway), TopNod, order tes, top up
    (top up bukan order)."""
    if orders is None:
        orders = load_orders()
    n = 0
    for o in orders or []:
        if not isinstance(o, dict):
            continue
        if str(o.get("buyer_chat_id")) != str(chat_id):
            continue
        if o.get("status") != "done":
            continue
        if o.get("product") not in LOYALTY_PRODUCTS:
            continue
        if o.get("is_giveaway") or o.get("giveaway"):
            continue
        if str(o.get("order_id") or "").startswith("GSB-TEST"):
            continue
        _amt = o.get("manual_total")
        if _amt is None:
            _amt = o.get("sell_total")
        if _amt is None:
            _amt = o.get("pay_total")
        try:
            if float(_amt or 0) <= 0:
                continue
        except (TypeError, ValueError):
            continue
        n += 1
    return n


def loyalty_tier_index_for_count(count):
    idx = 0
    for i, tier in enumerate(LOYALTY_TIERS):
        if count >= tier[0]:
            idx = i
    return idx


def loyalty_tier_for_count(count):
    return LOYALTY_TIERS[loyalty_tier_index_for_count(count)]


def _loyalty_pct_for_count(count):
    return loyalty_tier_for_count(count)[4]


def loyalty_discount_pct(chat_id, orders=None):
    """Persen diskon setia pembeli ini sekarang (0/3/3.5/5/6/7/10)."""
    return _loyalty_pct_for_count(loyalty_completed_count(chat_id, orders))


def _apply_loyalty_pct(base_total, pct):
    """Total sesudah diskon pct% (boleh desimal, mis. 3.5),
    dibulatkan ke rupiah terdekat (setengah ke atas). Contoh:
    2400 -> 2316 (Perak 3,5%) / 2160 (Sultan 10%)."""
    base_total = int(base_total or 0)
    if not pct or base_total <= 0:
        return base_total
    per_mille = int(round(float(pct) * 10))
    return (base_total * (1000 - per_mille) + 500) // 1000


def loyalty_discounted_total(chat_id, base_total, orders=None):
    """Total yang ditagih ke pembeli sesudah Diskon Setia."""
    return _apply_loyalty_pct(base_total,
                              loyalty_discount_pct(chat_id, orders))


def _tier_label(tier, en=False):
    return "%s %s" % (tier[1], tier[3] if en else tier[2])


def loyalty_total_text(chat_id, base_total, orders=None):
    """Teks total layar order/pembayaran (HTML): harga lama dicoret
    + harga diskon + label tier, contoh preview:
    <s>Rp2.400</s> <b>Rp2.316</b> (🥈 Perak · Diskon Setia 3,5%).
    Tanpa diskon: harga biasa saja."""
    count = loyalty_completed_count(chat_id, orders)
    tier = loyalty_tier_for_count(count)
    pct = tier[4]
    if not pct:
        return rp(base_total)
    en = _loyalty_is_en(chat_id)
    return "<s>%s</s> <b>%s</b> (%s · %s %s%%)" % (
        rp(base_total), rp(_apply_loyalty_pct(base_total, pct)),
        _tier_label(tier, en),
        "Loyalty Discount" if en else "Diskon Setia",
        _fmt_pct(pct, en))


def loyalty_order_total_text(order):
    """Teks total dari order yang sudah dibuat (field base_total +
    loyalty_discount_pct yang dibekukan saat order dibuat, boleh
    desimal). Label tier diturunkan dari persen beku itu. Order lama
    tanpa field tampil total biasa."""
    base = order.get("base_total")
    try:
        pct = float(order.get("loyalty_discount_pct") or 0)
    except (TypeError, ValueError):
        pct = 0.0
    total = order.get("manual_total") or order.get("sell_total") or 0
    if not pct or not base or int(base) == int(total):
        return rp(total)
    en = _loyalty_is_en(order.get("buyer_chat_id"))
    tier = None
    for t in LOYALTY_TIERS:
        if float(t[4]) == pct:
            tier = t
    label = (_tier_label(tier, en) + " · ") if tier else ""
    return "<s>%s</s> <b>%s</b> (%s%s %s%%)" % (
        rp(base), rp(total), label,
        "Loyalty Discount" if en else "Diskon Setia",
        _fmt_pct(pct, en))


def _loyalty_progress_bar(count, next_min):
    """Bar progres 20 blok: terisi sebanding count/next_min
    (1/3 -> 7 blok, 7/10 -> 14, 10/25 -> 8, sesuai preview)."""
    if not next_min:
        return "█" * 20
    filled = int(round(20.0 * min(count, next_min) / next_min))
    filled = max(0, min(20, filled))
    return "█" * filled + "░" * (20 - filled)


def loyalty_home_lines(chat_id, orders=None):
    """Baris tier di beranda, di bawah sapaan (preview Sendy)."""
    count = loyalty_completed_count(chat_id, orders)
    idx = loyalty_tier_index_for_count(count)
    tier = LOYALTY_TIERS[idx]
    en = _loyalty_is_en(chat_id)
    if idx >= len(LOYALTY_TIERS) - 1:
        if en:
            return ["%s Tier · %s%% discount active · highest level 👑"
                    % (_tier_label(tier, True), _fmt_pct(tier[4], True))]
        return ["%s Tier %s · diskon %s%% aktif · level tertinggi 👑"
                % (tier[1], tier[2], _fmt_pct(tier[4]))]
    nxt = LOYALTY_TIERS[idx + 1]
    bar = _loyalty_progress_bar(count, nxt[0])
    if en:
        if tier[4]:
            line = ("%s Tier · %s%% discount active · %d/%d orders to %s"
                    % (_tier_label(tier, True), _fmt_pct(tier[4], True),
                       count, nxt[0], _tier_label(nxt, True)))
        else:
            line = ("%s Tier · %d/%d orders to %s"
                    % (_tier_label(tier, True), count, nxt[0],
                       _tier_label(nxt, True)))
    else:
        if tier[4]:
            line = ("%s Tier %s · diskon %s%% aktif · %d/%d order menuju %s"
                    % (tier[1], tier[2], _fmt_pct(tier[4]),
                       count, nxt[0], _tier_label(nxt)))
        else:
            line = ("%s Tier %s · %d/%d order menuju %s"
                    % (tier[1], tier[2], count, nxt[0], _tier_label(nxt)))
    return [line, bar]


def loyalty_status_line(chat_id, orders=None):
    """Blok status tier untuk menu Akun Saya (preview Sendy
    12 Des 2026 20:11 WIB)."""
    count = loyalty_completed_count(chat_id, orders)
    idx = loyalty_tier_index_for_count(count)
    tier = LOYALTY_TIERS[idx]
    en = _loyalty_is_en(chat_id)
    if idx >= len(LOYALTY_TIERS) - 1:
        if en:
            return ("🏅 Your Tier: %s\n"
                    "Active discount: %s%% on all orders\n"
                    "%d completed orders. You are our most loyal "
                    "customer of all time! 👑"
                    % (_tier_label(tier, True), _fmt_pct(tier[4], True),
                       count))
        return ("🏅 Tier Kamu: %s\n"
                "Diskon aktif: %s%% di semua order\n"
                "%d order selesai. Kamu pelanggan paling setia "
                "sepanjang masa! 👑"
                % (_tier_label(tier), _fmt_pct(tier[4]), count))
    nxt = LOYALTY_TIERS[idx + 1]
    bar = _loyalty_progress_bar(count, nxt[0])
    if en:
        if tier[4]:
            head = "Active discount: %s%% on all orders" % _fmt_pct(tier[4], True)
        else:
            head = "Discount not active yet"
        return ("🏅 Your Tier: %s\n%s\n"
                "Progress: %d/%d orders to %s (%s%% discount)\n%s"
                % (_tier_label(tier, True), head, count, nxt[0],
                   _tier_label(nxt, True), _fmt_pct(nxt[4], True), bar))
    if tier[4]:
        head = "Diskon aktif: %s%% di semua order" % _fmt_pct(tier[4])
    else:
        head = "Diskon belum aktif"
    return ("🏅 Tier Kamu: %s\n%s\n"
            "Progres: %d/%d order menuju %s (diskon %s%%)\n%s"
            % (_tier_label(tier), head, count, nxt[0],
               _tier_label(nxt), _fmt_pct(nxt[4]), bar))


def loyalty_tier_counts(orders=None):
    """Jumlah pengguna per tier untuk panel admin (Sendy 12 Des 2026
    20:12 WIB): dihitung dari order selesai berbayar yang sama,
    retroaktif. Pengguna yang pernah muncul di orders (pembeli apa
    pun) masuk hitungan; yang belum pernah order tidak dihitung.
    Balik list sejajar LOYALTY_TIERS."""
    if orders is None:
        orders = load_orders()
    buyers = []
    seen = set()
    for o in orders or []:
        if not isinstance(o, dict):
            continue
        cid = o.get("buyer_chat_id")
        if cid is None or str(cid) in seen:
            continue
        seen.add(str(cid))
        buyers.append(cid)
    counts = [0] * len(LOYALTY_TIERS)
    for cid in buyers:
        counts[loyalty_tier_index_for_count(
            loyalty_completed_count(cid, orders))] += 1
    return counts


def loyalty_tier_counts_text(orders=None):
    counts = loyalty_tier_counts(orders)
    lines = ["🏅 Pengguna per Tier Setia:"]
    for tier, n in zip(LOYALTY_TIERS, counts):
        lines.append("%s %s: %s" % (tier[1], tier[2], fmt_n(n)))
    return "\n".join(lines)


# ----- Pesan selamat naik tier: sekali, tanpa spam pembeli lama -----
# State tier terakhir per pembeli di loyalty_tiers.json. Saat startup
# (init_loyalty_tier_state) semua pembeli yang sudah ada dicatat
# diam-diam pada tier mereka sekarang, jadi pembeli lama yang sudah
# tinggi TIDAK menerima pesan selamat. Sesudah itu, order selesai
# yang menaikkan tier melewati state memicu tepat satu pesan; state
# disimpan SEBELUM kirim supaya penyelesaian yang sama / crash tidak
# mengirim dobel.

def _load_loyalty_tier_state():
    data = _load_json(LOYALTY_TIERS_FILE, {})
    return data if isinstance(data, dict) else {}


def _save_loyalty_tier_state(state):
    _save_json(LOYALTY_TIERS_FILE, state)
    try:
        _save_json(LOYALTY_TIERS_FILE + ".bak", state)
    except Exception:
        pass


def init_loyalty_tier_state(orders=None):
    """Inisialisasi diam-diam state tier untuk pembeli yang sudah ada
    (dipanggil saat startup). Hanya menambah yang belum tercatat;
    tidak pernah mengirim pesan."""
    if orders is None:
        orders = load_orders()
    with DATA_LOCK:
        state = _load_loyalty_tier_state()
        changed = False
        seen = set()
        for o in orders or []:
            if not isinstance(o, dict):
                continue
            cid = o.get("buyer_chat_id")
            if cid is None or str(cid) in seen:
                continue
            seen.add(str(cid))
            if str(cid) not in state:
                state[str(cid)] = loyalty_tier_index_for_count(
                    loyalty_completed_count(cid, orders))
                changed = True
        if changed:
            _save_loyalty_tier_state(state)
    return state


def maybe_notify_loyalty_tier_up(order, orders=None):
    """Dipanggil sesudah order selesai + tersimpan. Kirim pesan
    selamat tepat sekali saat tier pembeli naik melewati state
    tercatat. Pembeli yang belum tercatat (baru sesudah startup)
    dicatat diam-diam pada tier sekarang. Balik True kalau pesan
    dikirim."""
    try:
        chat_id = order.get("buyer_chat_id")
        if chat_id is None:
            return False
        if orders is None:
            orders = load_orders()
        count = loyalty_completed_count(chat_id, orders)
        idx = loyalty_tier_index_for_count(count)
        with DATA_LOCK:
            state = _load_loyalty_tier_state()
            prev = state.get(str(chat_id))
            if prev is None:
                state[str(chat_id)] = idx
                _save_loyalty_tier_state(state)
                return False
            try:
                prev = int(prev)
            except (TypeError, ValueError):
                prev = idx
            if idx <= prev:
                if idx != prev:
                    state[str(chat_id)] = idx
                    _save_loyalty_tier_state(state)
                return False
            state[str(chat_id)] = idx
            _save_loyalty_tier_state(state)
        tier = LOYALTY_TIERS[idx]
        en = _loyalty_is_en(chat_id)
        if en:
            text = ("🎉 Congratulations! You reached the %s tier, "
                    "your %s%% discount is now active on all your orders!"
                    % (_tier_label(tier, True), _fmt_pct(tier[4], True)))
        else:
            text = ("🎉 Selamat! Kamu naik ke tier %s, diskon %s%% "
                    "sekarang aktif di semua order kamu!"
                    % (_tier_label(tier), _fmt_pct(tier[4])))
        send_message(chat_id, text)
        return True
    except Exception as e:
        log("pesan naik tier gagal: %s" % e)
        return False


LOYALTY_INFO_TEXT_ID = (
    "🏅 <b>TIER PENGGUNA SETIA</b> 🏅\n"
    "\n"
    "Makin sering kamu order, makin besar diskonnya. Otomatis aktif, tanpa kode voucher! 🎉\n"
    "\n"
    "🌱 <b>Pemula</b> — 0-2 order selesai\n"
    "🥉 <b>Perunggu</b> — 3-5 order selesai · diskon <b>3%</b>\n"
    "🥈 <b>Perak</b> — 6-9 order selesai · diskon <b>3,5%</b>\n"
    "🥇 <b>Emas</b> — 10-24 order selesai · diskon <b>5%</b>\n"
    "💎 <b>Berlian</b> — 25-49 order selesai · diskon <b>6%</b>\n"
    "👑 <b>Legenda</b> — 50-99 order selesai · diskon <b>7%</b>\n"
    "🏆 <b>Sultan Abadi</b> — 100+ order selesai · diskon <b>10%</b>\n"
    "\n"
    "📌 <b>Cara kerjanya:</b>\n"
    "• Yang dihitung order yang sudah selesai dan terbayar. Order lama kamu ikut dihitung!\n"
    "• Diskon langsung kepotong otomatis tiap order, termasuk Pre-Order dan Langganan.\n"
    "• Top up saldo tidak ikut didiskon.\n"
    "• Cek tier dan progres kamu kapan saja di menu <b>Akun Saya</b>.\n"
    "\n"
    "🎁 <b>Promo lain yang lagi jalan:</b>\n"
    "• Giveaway harian jam 20:00 WIB, hadiah 10 akun Regular 1 Hari gratis untuk pembeli beruntung hari itu!\n"
    "\n"
    "Makin setia, makin hemat. Yuk naik tier! 🚀")

LOYALTY_INFO_TEXT_EN = (
    "🏅 <b>LOYAL CUSTOMER TIERS</b> 🏅\n"
    "\n"
    "The more often you order, the bigger your discount. It activates automatically, no voucher code needed! 🎉\n"
    "\n"
    "🌱 <b>Beginner</b> — 0-2 completed orders\n"
    "🥉 <b>Bronze</b> — 3-5 completed orders · <b>3%</b> discount\n"
    "🥈 <b>Silver</b> — 6-9 completed orders · <b>3.5%</b> discount\n"
    "🥇 <b>Gold</b> — 10-24 completed orders · <b>5%</b> discount\n"
    "💎 <b>Diamond</b> — 25-49 completed orders · <b>6%</b> discount\n"
    "👑 <b>Legend</b> — 50-99 completed orders · <b>7%</b> discount\n"
    "🏆 <b>Eternal Sultan</b> — 100+ completed orders · <b>10%</b> discount\n"
    "\n"
    "📌 <b>How it works:</b>\n"
    "• Completed, paid orders count. Your past orders count too!\n"
    "• The discount is deducted automatically on every order, including Pre-Orders and Subscriptions.\n"
    "• Balance top-ups are not discounted.\n"
    "• Check your tier and progress anytime in the <b>My Account</b> menu.\n"
    "\n"
    "🎁 <b>Other running promos:</b>\n"
    "• Daily giveaway at 20:00 WIB, a prize of 10 free Regular 1 Day accounts for that day's lucky buyer!\n"
    "\n"
    "The more loyal, the more you save. Level up your tier! 🚀")


def show_loyalty_info(chat_id, message=None):
    """Halaman Tier & Promo Setia di menu Info (Sendy 12 Des 2026)."""
    en = _loyalty_is_en(chat_id)
    edit_nav(chat_id, message,
             LOYALTY_INFO_TEXT_EN if en else LOYALTY_INFO_TEXT_ID,
             parse_mode="HTML",
             reply_markup=inline_keyboard([
                 [("« Kembali", "info", "primary")],
             ]))


def bot_stats():
    """Statistik bot: total order, jumlah user, total akun dibuat,
    dan total Hotmail terjual. Pesanan batal/ditolak/gagal tidak dihitung."""
    orders = load_orders()
    valid = [o for o in orders if o.get("status") not in (
        "cancelled", "rejected", "failed_stock", "failed_api", "refunded")]
    users = len({o.get("buyer_chat_id") for o in valid})
    created = sum(o.get("accounts_created") or 0 for o in valid)
    hotmail_sold = sum(o.get("accounts_created") or o.get("quantity") or 0
                       for o in valid if o.get("product") == "hotmail")
    return len(valid), users, created, hotmail_sold


# ---------------- Layar utama dan menu ----------------

def _stock_line(label, product, min_qty, chat_id=None):
    """Satu baris stok per produk di menu sambutan (Sendy 4 Des 2026):
    jangan digabung, tiap produk tampil dengan stok aslinya. Kalau stok
    efektif di bawah minimum order, produk itu tidak bisa dibeli —
    tampil Habis saja, bukan angka, supaya pembeli tidak merasa dibohongi
    (total gabungan pernah membuat 1 Hari terbaca punya stok 45).
    Sejak 6 Des 2026 (PO Regular, keputusan Sendy no. 5): baris Regular
    yang Habis ditambah "(bisa Pre-Order)" — HANYA kalau produknya ada
    dan tersedia (bukan maintenance/dijeda), supaya pembeli tahu ada
    jalan lain. _stock_line hanya dipakai baris Regular di /start."""
    if product is None:
        return "◇ %s: %s" % (label, t(chat_id, "stock_out"))
    if is_paused(product.get("id")):
        return "◇ %s: %s" % (label, t(chat_id, "stock_paused"))
    stock = product.get("stock") or 0
    if not product.get("available") or stock < min_qty:
        if product.get("available"):
            return "◇ %s: %s%s" % (label, t(chat_id, "stock_out"),
                                   t(chat_id, "stock_po_suffix"))
        return "◇ %s: %s" % (label, t(chat_id, "stock_out"))
    return "◇ %s: <b>%s</b> ✅" % (label, fmt_n(stock))


def _stock_section(label, product, min_qty):
    """Satu bagian stok per produk di layar Info Stok (Sendy 4 Des 2026):
    jangan digabung, tiap produk tampil dengan stok aslinya. Stok di bawah
    minimum order = Habis (tidak bisa dibeli), tanpa angka."""
    if product is None or not product.get("available"):
        return "◈ %s\n! Maintenance" % label
    if is_paused(product.get("id")):
        return "◈ %s\n⏸ Dijeda" % label
    stock = product.get("stock") or 0
    if stock < min_qty:
        return "◈ %s\n✦ Stok Habis" % label
    return "◈ %s\n✦ Stok Tersedia\nTersedia: %s akun" % (label, fmt_n(stock))


def order_price_lines(chat_id):
    """Daftar harga LENGKAP untuk layar Order (perapihan beranda,
    Sendy 7 Des 2026 22:00 WIB): harga lengkap PINDAH dari /start ke
    sini. Harga yang tampil adalah harga JUAL, modal tidak pernah
    tampil; satu harga flat untuk semua pengguna (tier dihapus
    9 Des 2026)."""
    _p1 = tier_sell_price("regular_1d")
    _p3 = tier_sell_price("regular_3d")
    _p7 = tier_sell_price("regular_7d")
    _ph = tier_sell_price("hotmail")
    _pg = tier_sell_price(GACHA_PRODUCT_ID)
    # Urutan Sendy 22 Des 2026: Regular paling laris duluan, lalu
    # Hotmail, Special, Gacha paling bawah; tanda ◇, tanpa emoji.
    return ["<blockquote>✦ Harga ❞</blockquote>",
            "◇ Regular 1 Hari: <b>%s</b>" % rp(_p1),
            "◇ Regular 3 Hari: <b>%s</b> <b><i>(hemat %d%%)</i></b>" % (
                rp(_p3), _hemat_vs_1d(_p3, 3, _p1)),
            "◇ Regular 7 Hari: <b>%s</b> <b><i>(hemat %d%%)</i></b>" % (
                rp(_p7), _hemat_vs_1d(_p7, 7, _p1)),
            "◇ Hotmail/Outlook: mulai <b>%s</b>" % rp(_ph),
            gxp_price_line(),
            "◇ GSuite Gacha 0,5-10 Hari: <b>%s</b> (umur undian, tanpa garansi)" % rp(_pg)]


def welcome_text(chat_id, username, products):
    """Sambutan RINGKAS (Sendy 5 Des 2026, disetujui di main chat):
    ~14 baris, tombol langsung kelihatan tanpa scroll. Yang dihapus
    dari /start: tanggal/jam, Username, ID, Total Transaksi, baris
    YouTube B, kalimat lembut GXP, seluruh Statistik — semuanya
    PINDAH ke /info (Username, ID, Total Transaksi, tanggal,
    Statistik). Yang tetap: Saldo Saya di bawah Halo. Label stok
    Regular ("Regular 1 HARI" dst), Hotmail PALING BAWAH di bawah
    GXP, GXP di Stok pakai ⭐ di awal kalimat.
    Perapihan beranda (Sendy 7 Des 2026 22:00 WIB): daftar harga
    lengkap PINDAH ke layar Order; di beranda tinggal daftar ringkas
    harga ke bawah (Regular mulai + Hotmail + GSuite Special,
    10 Des 2026 22:38 WIB, ikut tier pengguna).
    Harga yang tampil adalah harga JUAL, modal tidak pernah tampil."""
    reg1 = find_product(products, "regular_1d")
    reg3 = find_product(products, "regular_3d")
    reg7 = find_product(products, "regular_7d")
    hot = find_product(products, "hotmail")
    gxp = find_product(products, "gxp_gpy")
    gacha = find_product(products, GACHA_PRODUCT_ID)
    first = html.escape((load_users().get(str(chat_id)) or {}).get("first_name") \
        or username or t(chat_id, "you"))
    lines = [t(chat_id, "welcome_hello", name=first),
             t(chat_id, "welcome_balance",
               balance=rp(get_user_balance(chat_id)))]
    # Tier Pengguna Setia (Sendy 12 Des 2026): lencana + progres
    # tepat di bawah sapaan.
    lines += loyalty_home_lines(chat_id)
    lines += ["", t(chat_id, "welcome_stock_head")]
    if reg1 or reg3 or reg7:
        # Label Regular (Sendy 5 Des 2026): "Regular 1 HARI" dst;
        # mode EN: Regular 1 DAY / 3 DAYS / 7 DAYS.
        lines.append(_stock_line(t(chat_id, "stock_regular_1d"), reg1,
                                 MIN_GSUITE_QTY, chat_id))
        lines.append(_stock_line(t(chat_id, "stock_regular_3d"), reg3,
                                 MIN_GSUITE_QTY, chat_id))
        lines.append(_stock_line(t(chat_id, "stock_regular_7d"), reg7,
                                 MIN_GSUITE_QTY, chat_id))
    # Urutan stok beranda (Sendy 22 Des 2026): Regular, Hotmail,
    # Special, Gacha paling bawah, sama dengan menu Order.
    if hot:
        if is_paused("hotmail"):
            lines.append("◇ Hotmail: %s" % t(chat_id, "stock_paused"))
        elif not hot.get("available"):
            lines.append("◇ Hotmail: ⏸ <i>Maintenance</i>")
        else:
            # Aturan yang sama seperti Regular (Sendy 4 Des 2026): stok
            # di bawah minimum order tidak bisa dibeli — tampil Habis.
            hot_stock = hot.get("stock") or 0
            if hot_stock < MIN_HOTMAIL_QTY:
                lines.append("◇ Hotmail: %s" % t(chat_id, "stock_out"))
            else:
                lines.append("◇ Hotmail: <b>%s</b> ✅" % fmt_n(hot_stock))
    else:
        lines.append("◇ Hotmail: %s" % t(chat_id, "stock_out"))
    if gxp:
        if is_paused("gxp_gpy"):
            lines.append("◇ GSuite Special: %s" % t(chat_id, "stock_paused"))
        elif not gxp.get("available"):
            lines.append("◇ GSuite Special: ⏸ <i>Maintenance</i>")
        else:
            # Stok GXP sesuai saldo reseller (Sendy 11 Des 2026): bukan
            # 999+ lagi. get_products sudah membatasi "stock" GXP jadi
            # saldo/modal (pre_order), sama seperti stok produk lain.
            # Di bawah minimum order 20 = tidak bisa dibeli = Habis.
            gxp_stock = gxp.get("stock") or 0
            if gxp_stock < MIN_GXP_QTY:
                lines.append("◇ GSuite Special: %s" % t(chat_id, "stock_out"))
            else:
                lines.append("◇ GSuite Special: <b>%s</b> ( <b><i>Pre-Order</i></b>) ✅"
                             % fmt_n(gxp_stock))
    # Gacha paling bawah (Sendy 22 Des 2026), tanda ◇ tanpa emoji.
    _gacha_stock = (gacha or {}).get("stock") or 0
    _en = user_lang(chat_id) == "en"
    if gacha and gacha.get("available") and not is_paused(GACHA_PRODUCT_ID) \
            and _gacha_stock >= MIN_GACHA_QTY:
        lines.append("◇ Gacha %s: %s %s" % (
            "0.5-10 Days" if _en else "0,5-10 Hari",
            fmt_n(_gacha_stock), "accounts" if _en else "akun"))
    else:
        lines.append("◇ Gacha %s: %s" % (
            "0.5-10 Days" if _en else "0,5-10 Hari",
            t(chat_id, "stock_out")))
    # Prices are flat for all users (Sendy 9 Des 2026): 240/560/880/
    # 1270, GXP 2400. Perapihan beranda (Sendy 7 Des 2026 22:00 WIB):
    # di beranda tinggal SATU baris ringkas — Regular mulai (harga
    # 1 Hari, yang termurah), Hotmail, dan GXP (harga flat);
    # daftar lengkapnya ada di layar Order (order_price_lines).
    _p1 = tier_sell_price("regular_1d")
    _ph = tier_sell_price("hotmail")
    lines += ["",
              t(chat_id, "welcome_price_head"),
              t(chat_id, "welcome_regular_from", price=rp(_p1)),
              t(chat_id, "welcome_hotmail_price", price=rp(_ph)),
              t(chat_id, "welcome_gxp_price", price=rp(gxp_sell_price())),
              t(chat_id, "welcome_gacha_price",
                price=rp(tier_sell_price(GACHA_PRODUCT_ID)))]
    # Statistik ringkas di beranda paling bawah, di bawah Harga
    # (Sendy 19 Des 2026 20:47 WIB, pindah dari Info): bukti sosial
    # order, user pembeli, akun dibuat. Uptime dan hotmail terjual
    # tidak ditampilkan di beranda.
    _n_order, _n_user, _n_created, _n_hotmail = bot_stats()
    lines += ["",
              t(chat_id, "welcome_stats_head"),
              t(chat_id, "welcome_stats_orders",
                orders=fmt_n(_n_order), users=fmt_n(_n_user)),
              t(chat_id, "welcome_stats_created",
                created=fmt_n(_n_created))]
    return "\n".join(lines)


BANNER_FILE = os.path.join(BASE_DIR, "banner.jpg")

BANNER_SEEN_FILE = os.path.join(BASE_DIR, "banner_seen.json")


def _load_banner_seen():
    """chat_id yang sudah pernah menerima banner /start (Sendy 9 Des
    2026): banner cuma dikirim sekali per orang, /start berikutnya
    teks saja, supaya galeri media tidak penuh foto banner yang sama.
    Daftar mulai kosong: pengguna lama menerima foto satu kali lagi
    di /start berikutnya, lalu tidak pernah lagi."""
    seen = _load_json_with_backup(BANNER_SEEN_FILE, [])
    return set(seen) if isinstance(seen, list) else set()


def _mark_banner_seen(chat_id):
    seen = _load_banner_seen()
    if chat_id in seen:
        return
    seen.add(chat_id)
    data = sorted(seen)
    try:
        _save_json(BANNER_SEEN_FILE, data)
        _save_json(BANNER_SEEN_FILE + ".bak", data)
    except Exception as e:
        log("simpan banner_seen gagal: %s" % e)


def send_menu_photo(chat_id, username, products=None):
    """Kirim /start sebagai foto banner + caption sambutan (ala MM).
    Kalau banner tidak ada atau caption kepanjangan (>1024 karakter),
    fallback kirim teks biasa.
    Banner sekali saja (Sendy 9 Des 2026): chat yang sudah pernah
    menerima banner langsung dapat teks biasa. chat_id baru dicatat
    HANYA kalau kirim foto berhasil (ok); kalau gagal dan fallback
    ke teks, tidak dicatat supaya /start berikutnya tetap mencoba
    kirim foto."""
    products = products or get_products()
    text = welcome_text(chat_id, username, products)
    kb = main_menu_keyboard(chat_id, products)
    if (os.path.isfile(BANNER_FILE) and len(text) <= 1024
            and chat_id not in _load_banner_seen()):
        res = send_photo_cached(chat_id, BANNER_FILE, caption=text, reply_markup=kb,
                                parse_mode="HTML")
        if res.get("ok"):
            _mark_banner_seen(chat_id)
            return res
        log("send banner gagal, fallback teks: %s" % res.get("description"))
    # welcome_text berisi tag HTML (<b>, <blockquote>, <i>); tanpa
    # parse_mode="HTML" Telegram menampilkan tag mentah ke pengguna.
    # REGRESI 9 Des 2026 13:07 WIB (banner sekali saja): jalur teks
    # ini kehilangan parse_mode, /start pengguna lama jadi ancur.
    return send_message(chat_id, text, reply_markup=kb, parse_mode="HTML")


def show_menu(chat_id, username, message=None, force=False):
    """Tampilkan menu utama. Kalau dipanggil dari tombol, edit pesan
    yang ditekan (foto -> caption, teks -> teks) ala MM, satu pesan
    tidak menumpuk; kalau tidak bisa, kirim foto baru."""
    products = get_products(force=force)
    text = welcome_text(chat_id, username, products)
    if message and len(text) <= 1024:
        res = edit_nav(chat_id, message, text,
                       reply_markup=main_menu_keyboard(chat_id, products), parse_mode="HTML",
                       fallback_send=False)
        if res.get("ok"):
            return res
    return send_menu_photo(chat_id, username, products)


def show_saldo(chat_id, message=None):
    """Layar Saldo Saya (fitur deposit, Sendy 2 Des 2026): saldo
    pembeli + tombol top up. Saldo dipakai untuk bayar order (tombol
    "Bayar pakai Saldo" di layar pilih bayar) dan menerima refund
    otomatis kalau order yang dibayar pakai saldo gagal. Top up lewat
    QRIS Otomatis Karuhun, saldo yang masuk = nominal yang dipilih
    (kode unik 1-99 rupiah masuk ShopeePay, bukan bagian saldo)."""
    bal = get_user_balance(chat_id)
    text = ("💰 Saldo Saya\n"
            "\n"
            "Saldo kamu: %s\n"
            "\n"
            "Saldo dipakai untuk bayar order (pilih \"Bayar pakai Saldo\"\n"
            "di layar pilih bayar) dan menerima refund otomatis kalau\n"
            "order yang dibayar pakai saldo gagal di supplier.\n"
            "\n"
            "Pilih nominal top up di bawah, scan QRIS-nya, saldo masuk\n"
                "otomatis begitu bayar." % rp(bal))
    rows = [[("➕ Top Up %s" % rp(a), "topup:%s" % a, "success")]
            for a in TOPUP_AMOUNTS]
    rows.append([("◈ Order", "order", "primary")])
    rows.append([("« Kembali", "menu", "primary")])
    edit_nav(chat_id, message, text, reply_markup=inline_keyboard(rows))


# ---------------- Menu 👤 Akun Saya (perapihan beranda, Sendy 7 Des 2026 22:00 WIB) ----------------
# History, Testimoni, Settings, dan Refresh Stok pindah dari beranda
# ke menu ini (Langganan keluar ke beranda, Sendy 8 Des 2026).
# Refresh Stok tetap berarti refresh stok lalu tampilkan
# beranda lagi (callback "stock" yang sudah ada), bukan layar baru.

def show_account(chat_id, message=None):
    """Menu Akun Saya: History, Testimoni, Refresh Stok, plus
    kembali ke beranda. Settings pindah ke beranda sebagai
    "⚙️ Setting Akun" (Sendy 11 Des 2026 15:37 WIB)."""
    text = ("👤 Akun Saya\n"
            "\n"
            "Riwayat pesanan, testimoni, dan refresh stok.\n"
            "\n"
            + loyalty_status_line(chat_id))
    rows = [
        [("◈ History", "riwayat", "primary")],
        [("⭐ Testimoni", "testimoni", "primary")],
        [("↻ Refresh Stok", "stock", "primary")],
        [("« Kembali", "menu", "primary")],
    ]
    edit_nav(chat_id, message, text, reply_markup=inline_keyboard(rows))


# ---------------- Layar 🔁 Langganan (Sendy, 7 Des 2026) ----------------

def show_subscriptions(chat_id, message=None):
    """Layar daftar langganan aktif pengguna + buat/batalkan."""
    subs = [s for s in _load_subscriptions().get("subscriptions") or []
            if s.get("pemilik") == chat_id and s.get("status") == "aktif"]
    lines = ["🔁 Langganan Otomatis",
             "",
             "Sekali atur, bot order ulang otomatis tiap masa aktif "
             "habis, dengan email baru. Bayar dari saldo kamu, tidak "
             "perlu order manual lagi.",
             "",
             "✅ Order ulang otomatis tiap 1/3/7 hari, email baru tiap siklus",
             "💰 Bayar dari saldo, harga normal berlaku",
             "⏸ Saldo kurang, siklus dilewati dan dicoba lagi berikutnya",
             "❌ Bisa dibatalkan kapan saja",
             ""]
    rows = []
    if not subs:
        lines.append("Belum ada langganan aktif.")
    for s in subs:
        lines.append("• %s • %s akun • tiap %s hari • berikutnya %s" % (
            _sub_label(s), s.get("quantity"), s.get("interval_days"),
            wib_str("%d %b %Y", s.get("next_due") or 0)))
        rows.append([("❌ Batalkan %s" % _sub_label(s),
                      "sub:cancel:%s" % s.get("id"), "danger")])
    rows.append([("➕ Buat Langganan", "sub:new", "success")])
    rows.append([("« Kembali", "menu", "primary")])
    edit_nav(chat_id, message, "\n".join(lines), reply_markup=inline_keyboard(rows))


def show_subscription_new(chat_id, message=None):
    """Layar buat langganan, langkah 1: pilih produk."""
    text = ("🔁 Buat Langganan\n"
            "\n"
            "Pilih produk. Bot akan order ulang otomatis tiap habis "
            "masa aktif, dengan email baru, dan bayar dari saldo kamu.")
    rows = [[("Regular 1 Hari (tiap 1 hari)", "sub:prod:regular_1d", "primary")],
            [("Regular 3 Hari (tiap 3 hari)", "sub:prod:regular_3d", "primary")],
            [("Regular 7 Hari (tiap 7 hari)", "sub:prod:regular_7d", "primary")],
            [("« Kembali", "sub:list", "primary")]]
    edit_nav(chat_id, message, text, reply_markup=inline_keyboard(rows))


def show_subscription_qty(chat_id, product_id, message=None):
    """Layar buat langganan, langkah 2: pilih jumlah per siklus."""
    text = ("🔁 Buat Langganan — %s\n"
            "\n"
            "Pilih jumlah per siklus." % SUBSCRIPTION_LABELS.get(product_id, product_id))
    rows = []
    row = []
    for q in GSUITE_QUANTITIES:
        row.append(("%s" % q, "sub:qty:%s:%s" % (product_id, q), "primary"))
        if len(row) == 3:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([("« Kembali", "sub:new", "primary")])
    edit_nav(chat_id, message, text, reply_markup=inline_keyboard(rows))


def show_subscription_confirm(chat_id, product_id, quantity, message=None):
    """Layar buat langganan, langkah 3: konfirmasi (harga per siklus
    + saldo saat ini)."""
    products = get_products()
    product = find_product(products, product_id) if products else None
    if product is not None:
        charge = _subscription_expected_charge(chat_id, product_id, quantity, product)
        _base_charge = (sell_price_for_user(product_id, quantity, chat_id)
                        or product.get("price_per_account") or 0) * quantity
        charge_txt = loyalty_total_text(chat_id, _base_charge)
    else:
        charge_txt = "tidak bisa dicek sekarang"
    text = ("🔁 Konfirmasi Langganan\n"
            "\n"
            "Produk: %s\n"
            "Jumlah: %s akun\n"
            "Interval: tiap %s hari\n"
            "Harga per siklus: %s\n"
            "Saldo kamu: %s\n"
            "\n"
            "Bot order ulang otomatis saat jatuh tempo, dengan email "
            "baru, dan bayar dari saldo. "
            "Saldo kurang -&gt; siklus dilewati, dicoba lagi siklus "
            "berikutnya." % (
                SUBSCRIPTION_LABELS.get(product_id, product_id), quantity,
                SUBSCRIPTION_DUR_DAYS.get(product_id, "-"), charge_txt,
                rp(get_user_balance(chat_id))))
    rows = [[("✅ Aktifkan Langganan", "sub:confirm:%s:%s" % (product_id, quantity), "success")],
            [("« Kembali", "sub:list", "primary")]]
    edit_nav(chat_id, message, text, reply_markup=inline_keyboard(rows),
             parse_mode="HTML")


# ---------- VOTING (Sendy, 7 Des 2026) ----------
# Alur admin: /vote atau /admin -> Buat Voting -> ketik pertanyaan ->
# ketik pilihan satu-satu (min 2, maks 5) -> Selesai -> preview ->
# Kirim ke Semua Pengguna. Pengguna ketuk tombol A/B/C, satu orang
# satu suara, ketuk pilihan lain = pindah suara. Setelah vote, pesan
# pengguna menampilkan pilihan yang dipilih + jumlah suara live per
# pilihan. Admin lihat hasil di /admin -> Hasil Voting, dan bisa
# menutup voting (tombol vote sesudahnya tidak lagi menghitung).
# Keputusan default (tunggu Sendy kalau mau diubah): pengguna BOLEH
# lihat hasil live setelah vote, dan BOLEH ganti pilihan selama
# voting masih dibuka.


def _load_votes():
    """Muat votes.json; toleran terhadap file belum ada / rusak."""
    d = _load_json_with_backup(VOTES_FILE, {})
    if not isinstance(d, dict) or not isinstance(d.get("polls"), list):
        return {"polls": []}
    return d


def _save_votes(data):
    # Pola yang sama seperti penyimpanan data lain: guard + rotasi .bak
    # dibungkus DATA_LOCK, supaya dua tulisan bersamaan tidak saling
    # menimpa suara.
    with DATA_LOCK:
        try:
            if isinstance(_load_json(VOTES_FILE, {}), dict):
                _rotate_backup(VOTES_FILE)
        except Exception:
            pass
        _save_json(VOTES_FILE, data)


def _vote_active_poll(data=None):
    """Voting yang sedang dibuka, atau None. Satu aktif dalam satu waktu."""
    data = data if data is not None else _load_votes()
    for p in data.get("polls") or []:
        if isinstance(p, dict) and p.get("status") == "open":
            return p
    return None


def _vote_latest_poll(data=None):
    """Voting terakhir (aktif didahulukan), atau None."""
    data = data if data is not None else _load_votes()
    polls = [p for p in data.get("polls") or [] if isinstance(p, dict)]
    if not polls:
        return None
    active = _vote_active_poll(data)
    if active is not None:
        return active
    return polls[-1]


def _vote_find_poll(poll_id, data=None):
    data = data if data is not None else _load_votes()
    for p in data.get("polls") or []:
        if isinstance(p, dict) and p.get("poll_id") == poll_id:
            return p
    return None


def _vote_counts(poll):
    """Jumlah suara per pilihan, [n_A, n_B, ...]."""
    counts = [0] * len(poll.get("options") or [])
    votes = poll.get("votes") or {}
    if not isinstance(votes, dict):
        return counts
    for v in votes.values():
        try:
            idx = int(v)
        except Exception:
            continue
        if 0 <= idx < len(counts):
            counts[idx] += 1
    return counts


def _vote_results_lines(poll):
    """Baris hasil 'A. Pilihan — 3 suara (60%)' per pilihan."""
    counts = _vote_counts(poll)
    total = sum(counts)
    lines = []
    for i, opt in enumerate(poll.get("options") or []):
        pct = (100 * counts[i] // total) if total else 0
        lines.append("%s. %s — %s suara (%s%%)" % (
            VOTE_OPTION_LABELS[i], opt, counts[i], pct))
    return lines, total


def vote_message_text(poll):
    """Teks voting persis seperti yang diterima pengguna."""
    lines = ["🗳 Voting",
             "",
             poll.get("question") or "",
             "",
             "Pilih salah satu di bawah ini."]
    return "\n".join(lines)


def vote_keyboard(poll):
    """Tombol A/B/C untuk pengguna (callback vote:<poll_id>:<idx>)."""
    rows = []
    for i, opt in enumerate(poll.get("options") or []):
        rows.append([("%s. %s" % (VOTE_OPTION_LABELS[i], opt),
                      "vote:%s:%s" % (poll.get("poll_id"), i), "primary")])
    return inline_keyboard(rows)


def _vote_preview_keyboard(poll):
    """Keyboard preview admin: tombol vote yang sama seperti pengguna,
    tapi callback-nya vote:preview (tidak dihitung), ditambah baris
    aksi admin Kirim / Ubah / Batal."""
    rows = []
    for i, opt in enumerate(poll.get("options") or []):
        rows.append([("%s. %s" % (VOTE_OPTION_LABELS[i], opt),
                      "vote:preview:%s" % i, "primary")])
    rows.append([("📣 Kirim ke Semua Pengguna", "vote:send", "success")])
    rows.append([("✏️ Ubah", "vote:edit", "primary"),
                 ("❌ Batal", "vote:cancel", "danger")])
    return inline_keyboard(rows)


def _vote_draft_options_text(draft):
    lines = []
    for i, opt in enumerate(draft.get("options") or []):
        lines.append("%s. %s" % (VOTE_OPTION_LABELS[i], opt))
    return "\n".join(lines)


def vote_start(chat_id):
    """Mulai buat voting baru (admin). Tolak kalau masih ada yang aktif."""
    active = _vote_active_poll()
    if active is not None:
        send_message(chat_id,
                     "Masih ada voting yang dibuka:\n\n%s\n\n"
                     "Tutup dulu voting itu sebelum buat yang baru." % (
                         active.get("question") or ""))
        show_vote_results(chat_id)
        return
    clear_state(chat_id)
    set_state(chat_id, input_state="vote_question")
    send_message(chat_id,
                 "🗳 Buat Voting\n\n"
                 "Ketik pertanyaan votingnya.\n"
                 "Contoh: Apa yang paling kamu mau dari toko ini?")


def vote_show_options_prompt(chat_id, draft):
    """Minta pilihan berikutnya (setelah pertanyaan / tiap pilihan)."""
    opts = draft.get("options") or []
    n = len(opts)
    lines = ["🗳 Buat Voting",
             "",
             "Pertanyaan: %s" % (draft.get("question") or ""),
             ""]
    if opts:
        lines.append("Pilihan sejauh ini:")
        lines.append(_vote_draft_options_text(draft))
        lines.append("")
    lines.append("Ketik pilihan %s (maksimal %s pilihan)." % (
        VOTE_OPTION_LABELS[n] if n < VOTE_MAX_OPTIONS else "-",
        VOTE_MAX_OPTIONS))
    rows = []
    if n >= VOTE_MIN_OPTIONS:
        rows.append([("✅ Selesai", "vote:opt:done", "success")])
    rows.append([("❌ Batal", "vote:opt:cancel", "danger")])
    set_state(chat_id, input_state="vote_option",
              draft={"question": draft.get("question") or "",
                     "options": list(opts)})
    send_message(chat_id, "\n".join(lines),
                 reply_markup=inline_keyboard(rows) if rows else None)


def vote_show_preview(chat_id, draft=None, message=None):
    """Layar preview: persis seperti yang diterima pengguna (pertanyaan
    + tombol A/B/C) + tombol aksi admin Kirim / Ubah / Batal."""
    if draft is None:
        draft = (get_state(chat_id).get("draft") or {})
    poll = {"poll_id": "preview", "question": draft.get("question") or "",
            "options": draft.get("options") or []}
    text = ("📣 Preview voting (yang dilihat pengguna):\n\n"
            + vote_message_text(poll))
    kb = _vote_preview_keyboard(poll)
    if message is not None:
        edit_nav(chat_id, message, text, reply_markup=kb)
    else:
        send_message(chat_id, text, reply_markup=kb)


def vote_send_broadcast(chat_id):
    """Buat voting dari draf admin lalu kirim ke semua pengguna.
    Balik (poll, ok, fail) atau (None, 0, 0) kalau draf tidak valid."""
    draft = (get_state(chat_id).get("draft") or {})
    question = (draft.get("question") or "").strip()
    options = [str(o).strip() for o in (draft.get("options") or [])
               if str(o).strip()]
    if not question or len(options) < VOTE_MIN_OPTIONS:
        send_message(chat_id,
                     "Voting belum lengkap: butuh pertanyaan + minimal %s pilihan." % VOTE_MIN_OPTIONS)
        return None, 0, 0
    options = options[:VOTE_MAX_OPTIONS]
    with DATA_LOCK:
        data = _load_votes()
        if _vote_active_poll(data) is not None:
            send_message(chat_id,
                         "Masih ada voting yang dibuka. Tutup dulu sebelum kirim yang baru.")
            return None, 0, 0
        poll = {"poll_id": "VOTE-" + wib_str("%Y%m%d-%H%M%S")
                  + "-" + secrets.token_hex(2),
                "question": question,
                "options": options,
                "votes": {},
                "status": "open",
                "created_at": int(time.time()),
                "closed_at": None,
                "sent_ok": 0,
                "sent_fail": 0}
        data.setdefault("polls", []).append(poll)
        _save_votes(data)
    # Kirim ke semua pengguna di antrean broadcast latar (12 Des
    # 2026): handler langsung bebas, admin dikabari sesudah selesai.
    clear_state(chat_id)

    def _kirim_voting():
        ok, fail = broadcast_message(vote_message_text(poll),
                                     reply_markup=vote_keyboard(poll))
        with DATA_LOCK:
            data = _load_votes()
            saved = _vote_find_poll(poll.get("poll_id"), data)
            if saved is not None:
                saved["sent_ok"] = ok
                saved["sent_fail"] = fail
                _save_votes(data)
        send_message(chat_id,
                     "🗳 Voting terkirim ke %s pengguna, gagal %s.\n"
                     "Lihat hasil di /admin → 📊 Hasil Voting." % (ok, fail))
        log("voting %s terkirim: ok %s, gagal %s"
            % (poll.get("poll_id"), ok, fail))

    enqueue_broadcast("voting", _kirim_voting,
                      job=("voting",
                           {"poll_id": poll.get("poll_id"),
                            "admin_chat_id": chat_id},
                           "voting:%s" % poll.get("poll_id")))
    send_message(chat_id,
                 "🗳 Voting sedang dikirim di belakang layar, "
                 "hasilnya dikabari begitu selesai.")
    return poll, 0, 0


def vote_cast(chat_id, poll_id, idx, message=None):
    """Catat / pindah suara pengguna. Satu orang satu suara.
    Balik True kalau suara tercatat, False kalau tidak (misal voting
    sudah ditutup / tidak ditemukan). Pesan pengguna diedit supaya
    menampilkan pilihan yang dipilih + jumlah suara live."""
    try:
        idx = int(idx)
    except Exception:
        return False
    # Cek + catat suara di bawah lock; kirim/edit pesan SETELAH lock
    # dilepas (audit 2 Des 2026, S-D: jangan kirim sambil pegang lock).
    _closed_poll = None
    poll = None
    with DATA_LOCK:
        data = _load_votes()
        poll = _vote_find_poll(poll_id, data)
        if poll is None:
            return False
        if poll.get("status") != "open":
            _closed_poll = poll
        else:
            options = poll.get("options") or []
            if idx < 0 or idx >= len(options):
                return False
            votes = poll.get("votes")
            if not isinstance(votes, dict):
                votes = {}
                poll["votes"] = votes
            votes[str(chat_id)] = idx
            _save_votes(data)
    if _closed_poll is not None:
        _vote_show_closed_to_user(chat_id, _closed_poll, message)
        return False
    # Edit pesan pengguna: pilihan yang dipilih + hasil live.
    counts, total = _vote_results_lines(poll)
    text = (vote_message_text(poll)
            + "\n\n✅ Pilihan kamu: %s. %s" % (
                VOTE_OPTION_LABELS[idx], options[idx])
            + "\n\nHasil sementara (total %s pemilih):\n" % total
            + "\n".join(counts))
    if message is not None and message.get("message_id"):
        res = edit_message(chat_id, message["message_id"], text,
                           reply_markup=vote_keyboard(poll))
        if not res.get("ok") and "message is not modified" not in str(res.get("description") or ""):
            send_message(chat_id, text, reply_markup=vote_keyboard(poll))
    else:
        send_message(chat_id, text, reply_markup=vote_keyboard(poll))
    return True


def _vote_show_closed_to_user(chat_id, poll, message=None):
    """Tampilkan hasil akhir ke pengguna yang mengetuk voting yang
    sudah ditutup (tombol vote tidak lagi menghitung)."""
    counts, total = _vote_results_lines(poll)
    text = (vote_message_text(poll)
            + "\n\n🔒 Voting sudah ditutup.\n\nHasil akhir (total %s pemilih):\n" % total
            + "\n".join(counts))
    if message is not None and message.get("message_id"):
        res = edit_message(chat_id, message["message_id"], text)
        if not res.get("ok") and "message is not modified" not in str(res.get("description") or ""):
            send_message(chat_id, text)
    else:
        send_message(chat_id, text)


def show_vote_results(chat_id, message=None):
    """Layar admin: voting aktif/terakhir + jumlah suara + persen."""
    poll = _vote_latest_poll()
    if poll is None:
        text = ("📊 Hasil Voting\n\nBelum ada voting.")
        rows = [[("🗳 Buat Voting", "vote:new", "success")],
                [("« Kembali ke Panel Admin", "admin_panel", "primary")]]
        if message is not None:
            edit_nav(chat_id, message, text, reply_markup=inline_keyboard(rows))
        else:
            send_message(chat_id, text, reply_markup=inline_keyboard(rows))
        return
    counts, total = _vote_results_lines(poll)
    status = "Dibuka" if poll.get("status") == "open" else "Ditutup"
    lines = ["📊 Hasil Voting",
             "",
             "🗳 %s" % (poll.get("question") or ""),
             "Status: %s" % status,
             "Total pemilih: %s" % total,
             ""]
    lines.extend(counts)
    if poll.get("sent_ok") or poll.get("sent_fail"):
        lines.append("")
        lines.append("Terkirim ke %s pengguna, gagal %s." % (
            poll.get("sent_ok") or 0, poll.get("sent_fail") or 0))
    rows = []
    if poll.get("status") == "open":
        rows.append([("🔒 Tutup Voting", "vote:close", "danger")])
    else:
        rows.append([("🗳 Buat Voting Baru", "vote:new", "success")])
    rows.append([("« Kembali ke Panel Admin", "admin_panel", "primary")])
    text = "\n".join(lines)
    if message is not None:
        edit_nav(chat_id, message, text, reply_markup=inline_keyboard(rows))
    else:
        send_message(chat_id, text, reply_markup=inline_keyboard(rows))


def vote_close(chat_id):
    """Tutup voting yang sedang dibuka (admin)."""
    with DATA_LOCK:
        data = _load_votes()
        poll = _vote_active_poll(data)
        if poll is None:
            send_message(chat_id, "Tidak ada voting yang sedang dibuka.")
            return None
        poll["status"] = "closed"
        poll["closed_at"] = int(time.time())
        _save_votes(data)
    send_message(chat_id, "🔒 Voting ditutup: %s" % (poll.get("question") or ""))
    show_vote_results(chat_id)
    log("voting %s ditutup admin" % poll.get("poll_id"))
    return poll


# ---------- TESTIMONI PEMBELI (Sendy, 7 Des 2026) ----------
# Alur: pembeli ketuk ⭐ Testimoni di menu Akun Saya -> layar 5 testimoni
# terbit terbaru -> ✏️ Tulis Testimoni -> ketik teks (maks 300 karakter)
# -> tersimpan pending -> admin terima pesan + tombol ✅ Terbitkan /
# ❌ Tolak. Yang diterbitkan tampil di layar + dipost ke channel kalau
# helper post_to_channel tersedia (dibuat pekerja lain; kalau belum ada,
# dilewati diam-diam). Admin bisa hapus testimoni terbit dari layar
# (tombol 🗑 Hapus hanya terlihat oleh admin, non-admin tidak melihatnya).


def _load_testimonials():
    """Muat testimonials.json; toleran terhadap file belum ada / rusak."""
    d = _load_json_with_backup(TESTIMONIALS_FILE, {})
    if not isinstance(d, dict) or not isinstance(d.get("items"), list):
        return {"items": []}
    return d


def _save_testimonials(data):
    # Pola yang sama seperti _save_votes: guard + rotasi .bak
    # dibungkus DATA_LOCK, supaya dua tulisan bersamaan tidak saling
    # menimpa.
    with DATA_LOCK:
        try:
            if isinstance(_load_json(TESTIMONIALS_FILE, {}), dict):
                _rotate_backup(TESTIMONIALS_FILE)
        except Exception:
            pass
        _save_json(TESTIMONIALS_FILE, data)


def _testi_find(testi_id, data=None):
    data = data if data is not None else _load_testimonials()
    for t in data.get("items") or []:
        if isinstance(t, dict) and t.get("id") == testi_id:
            return t
    return None


def _testi_published(data=None):
    """Testimoni berstatus published, terbaru dulu. Tiebreaker indeks
    sisipan: dua testimoni yang diterbitkan dalam detik yang sama tetap
    urut (yang masuk belakangan = lebih baru)."""
    data = data if data is not None else _load_testimonials()
    items = [(i, t) for i, t in enumerate(data.get("items") or [])
             if isinstance(t, dict) and t.get("status") == "published"]
    items.sort(key=lambda p: (p[1].get("published_at")
                              or p[1].get("created_at") or 0, p[0]),
               reverse=True)
    return [t for _, t in items]


def _mask_username(username):
    """Sensor username untuk tampilan publik: 2 huruf awal + *** +
    huruf akhir (mis. sendycrypto -> se***o). Nama pendek (<=3 huruf)
    hanya huruf pertama + ***. Username utuh tetap tersimpan di
    testimonials.json dan tetap terlihat di notif admin."""
    u = (username or "").strip()
    if not u:
        return ""
    if len(u) <= 3:
        return u[0] + "***"
    return u[:2] + "***" + u[-1]


def testi_show_list(chat_id, message=None):
    """Layar ⭐ Testimoni: 5 testimoni terbit terbaru + tombol tulis
    testimoni + kembali. Admin melihat tombol 🗑 Hapus per testimoni;
    non-admin tidak."""
    items = _testi_published()[:TESTI_SHOW_COUNT]
    is_admin = (chat_id == ADMIN_CHAT_ID)
    lines = ["⭐ Testimoni Pembeli", ""]
    if not items:
        lines.append("Belum ada testimoni yang diterbitkan.")
        lines.append("Jadilah yang pertama kirim testimoni!")
    for i, t in enumerate(items, 1):
        _name = ("@" + _mask_username(t.get("username"))) \
            if t.get("username") else "Pembeli"
        lines.append('%s. "%s"' % (i, t.get("text") or ""))
        lines.append("— %s" % _name)
        lines.append("")
    rows = [[("✏️ Tulis Testimoni", "testi:new", "success")]]
    if is_admin:
        for i, t in enumerate(items, 1):
            rows.append([("🗑 Hapus testimoni %s" % i,
                          "testi:del:%s" % t.get("id"), "danger")])
    rows.append([("« Kembali", "account", "primary")])
    text = "\n".join(lines).rstrip("\n")
    edit_nav(chat_id, message, text, reply_markup=inline_keyboard(rows))


def testi_start(chat_id):
    """Minta pembeli ketik testimoninya (maks 300 karakter)."""
    clear_state(chat_id)
    set_state(chat_id, input_state="testi_text")
    send_message(chat_id,
                 "⭐ Tulis Testimoni\n\n"
                 "Ketik testimoni kamu tentang toko ini "
                 "(maksimal %s karakter).\n"
                 "Contoh: Akun langsung aktif, harga bersahabat, "
                 "admin fast respon.\n\n"
                 "Testimoni kamu dicek admin dulu sebelum diterbitkan."
                 % TESTI_MAX_LEN)


def testi_submit(chat_id, username, text):
    """Simpan testimoni baru sebagai pending + kabari admin.
    Balik item yang disimpan."""
    text = (text or "").strip()
    item = {"id": "TESTI-" + wib_str("%Y%m%d-%H%M%S")
            + "-" + secrets.token_hex(2),
            "user_id": chat_id,
            "username": username or "",
            "text": text,
            "status": "pending",
            "created_at": int(time.time()),
            "published_at": None}
    with DATA_LOCK:
        data = _load_testimonials()
        data.setdefault("items", []).append(item)
        _save_testimonials(data)
    clear_state(chat_id)
    send_message(chat_id,
                 "✅ Testimoni kamu sudah terkirim dan menunggu "
                 "persetujuan admin. Terima kasih sudah berbagi pengalaman!")
    if ADMIN_CHAT_ID:
        _name = ("@" + username) if username else "Pembeli %s" % chat_id
        send_message(ADMIN_CHAT_ID,
                     "⭐ Testimoni Baru (menunggu persetujuan)\n\n"
                     '"%s"\n\nDari: %s' % (text, _name),
                     reply_markup=inline_keyboard([
                         [("✅ Terbitkan",
                           "testi:approve:%s" % item["id"], "success")],
                         [("❌ Tolak",
                           "testi:reject:%s" % item["id"], "danger")],
                     ]))
    log("testimoni %s dari %s menunggu persetujuan" % (item["id"], chat_id))
    return item


def testi_approve(chat_id, testi_id, message=None):
    """Admin terbitkan testimoni pending: status published, tampil di
    layar ⭐ Testimoni saja. Channel TIDAK ikut dipost lagi (Sendy
    8 Des 2026 19:12 WIB: channel hanya untuk pengumuman pemenang
    giveaway). Balik item, atau None kalau tidak ditemukan / sudah
    diproses."""
    with DATA_LOCK:
        data = _load_testimonials()
        item = _testi_find(testi_id, data)
        if item is None:
            send_message(chat_id, "Testimoni tidak ditemukan.")
            return None
        if item.get("status") != "pending":
            send_message(chat_id, "Testimoni ini sudah diproses sebelumnya.")
            return None
        item["status"] = "published"
        item["published_at"] = int(time.time())
        _save_testimonials(data)
    send_message(chat_id,
                 "✅ Testimoni diterbitkan dan tampil di layar ⭐ Testimoni.")
    log("testimoni %s diterbitkan admin" % testi_id)
    return item


def testi_reject(chat_id, testi_id, message=None):
    """Admin tolak testimoni pending: status rejected, tidak tampil.
    Balik item, atau None kalau tidak ditemukan / sudah diproses."""
    with DATA_LOCK:
        data = _load_testimonials()
        item = _testi_find(testi_id, data)
        if item is None:
            send_message(chat_id, "Testimoni tidak ditemukan.")
            return None
        if item.get("status") != "pending":
            send_message(chat_id, "Testimoni ini sudah diproses sebelumnya.")
            return None
        item["status"] = "rejected"
        _save_testimonials(data)
    send_message(chat_id, "❌ Testimoni ditolak dan tidak diterbitkan.")
    log("testimoni %s ditolak admin" % testi_id)
    return item


def testi_delete(chat_id, testi_id, message=None):
    """Admin hapus testimoni terbit dari layar (entri dihapus total),
    lalu layar testimoni ditampilkan ulang. Balik True kalau terhapus."""
    with DATA_LOCK:
        data = _load_testimonials()
        item = _testi_find(testi_id, data)
        if item is None:
            send_message(chat_id, "Testimoni tidak ditemukan.")
            return False
        if item.get("status") != "published":
            send_message(chat_id,
                         "Hanya testimoni yang sudah terbit yang bisa "
                         "dihapus dari layar.")
            return False
        data["items"] = [t for t in data.get("items") or []
                         if t.get("id") != testi_id]
        _save_testimonials(data)
    send_message(chat_id, "🗑 Testimoni dihapus dari layar.")
    testi_show_list(chat_id, message=message)
    log("testimoni %s dihapus admin" % testi_id)
    return True


# Teks layar info Giveaway Harian (Sendy 9 Des 2026 19:37 WIB):
# undian tiap hari jam 20:00 WIB, hadiah 10 akun Regular 1 Hari.
# Teks disetujui Sendy 9 Des 2026 19:37 WIB.
GIVEAWAY_INFO_TEXT = (
    "🎁 Giveaway Harian\n"
    "\n"
    "⏰ Setiap hari jam 20:00 WIB, bot mengundi 1 pemenang. 🎉\n"
    "🏆 Pemenang dapat 10 akun GSuite Regular 1 Hari gratis, "
    "dikirim otomatis lewat chat bot. 📩\n"
    "\n"
    "✨ Cara ikut:\n"
    "✅ Selesaikan minimal 1 order di jendela undian (jam 20:00 "
    "kemarin sampai jam 20:00 hari ini).\n"
    "🎲 Setiap pembeli mendapatkan kesempatan undian otomatis, "
    "hasilnya diacak oleh bot.\n"
    "📢 Pemenang diumumkan lewat broadcast di bot ini dan di "
    "channel @bahangarapan_channel.\n"
    "\n"
    "📋 Syarat dan ketentuan berlaku. Giveaway bisa dihentikan "
    "kapan saja atas keputusan admin. 🙏")

# S&K carousel 5 pages, in the supplier order, with the supplier texts.
# No member ranking system: that is the supplier loyalty program, not used
# in this store. No renewal mention anywhere (see header docstring).
SK_PAGES = [
    ("Ringkasan",
     "! TIDAK ADA GARANSI untuk semua paket GSuite & YouTube.\n"
     "◈ HOTMAIL/OUTLOOK: TIDAK ADA GARANSI."),
    ("Bonus & Kuota",
     "◈ BONUS AKUN REGULAR 1 HARI:\n"
     "Bonus diberikan otomatis setelah order selesai (jumlahnya tertera di struk setelah order selesai).\n"
     "◈ Akun Regular aktif sesuai paket yang dipilih (1 / 3 / 7 hari, tergantung domain).\n"
     "━━━━━━━━━━━━━━━━━━━━━━\n"
     "◈ Kuota YouTube B:\n"
     "• Semua member bisa order YouTube B\n"
     "• Limit: 20 akun/hari per user (reset 00:00 WIB)"),
    ("Garansi & Akun YouTube",
     "✕ Tidak Ada Garansi Untuk:\n"
     "• Akun kena verifikasi nomor HP\n"
     "• Akun suspend/banned\n"
     "• Akun kena \"Oops\" di YouTube\n"
     "• Masalah lain dari pihak Google\n"
     "━━━━━━━━━━━━━━━━━━━━━━\n"
     "◈ Akun YouTube kena \"Oops\":\n"
     "1 LOGIN SEMUA AKUN! (WAJIB)\n"
     "2 Cek berkala sejam sekali di salah satu akun\n"
     "3 Kalau sudah bisa, akun lain akan mengikuti\n"
     "4 Biasanya 3-5 jam, maksimal 24 jam\n"
     "━━━━━━━━━━━━━━━━━━━━━━\n"
     "◈ Info Akun YouTube:\n"
     "• Country/Region: Pakistan\n"
     "• Cocok untuk monetisasi & streaming\n"
     "• YouTube A: akses tidak tersedia\n"
     "• YouTube B: semua member"),
    ("Info Produk",
     "◈ Info Akun GSuite Regular:\n"
     "• Google Drive 15GB bisa dipakai\n"
     "• ❌ Gmail tidak bisa dipakai (dimatikan oleh organisasi)\n"
     "• Bisa untuk sign-up berbagai platform\n"
     "• ❌ Tidak bisa dipakai untuk mengaitkan pembayaran (misal GoPay, Google Pay) — batasan Google Workspace, bukan kerusakan akun\n"
     "━━━━━━━\n"
     "◈ Info HOTMAIL/OUTLOOK:\n"
     "• Format: email:password:refresh_token:client_id\n"
     "• Minimal order 200 akun, makin banyak makin murah\n"
     "• Akun dikirim otomatis dalam file .txt\n"
     "• ❌ Refresh token / API / client_id rusak tidak bergaransi"),
    ("Tips & Disclaimer",
     "◈ Tips:\n"
     "• Segera login setelah akun dibuat\n"
     "• Akun tidak boleh dipakai untuk spam, penipuan, atau pelanggaran lain. Kalau disalahgunakan, akun bisa dibekukan atau dihapus tanpa ganti rugi.\n"
     "• Gunakan sesuai kebutuhan\n"
     "• Simpan password dengan aman\n"
     "━━━━━━━━━━━━━━━━━━━━━━\n"
     "DISCLAIMER & BATASAN TANGGUNG JAWAB:\n"
     "• Admin tidak bertanggung jawab atas tindakan ilegal yang dilakukan menggunakan akun ini\n"
     "• Segala penyalahgunaan akun sepenuhnya tanggung jawab pengguna\n"
     "• Admin tidak bertanggung jawab atas kehilangan saldo, data, file, atau informasi di dalam akun\n"
     "• Admin tidak bertanggung jawab atas kerugian akibat akun suspend, banned, atau direset oleh Google\n"
     "• Layanan ini bersifat as-is tanpa jaminan apapun\n"
     "━━━━━━━━━━━━━━━━━━━━━━\n"
     "✓ Dengan membeli = setuju dengan S&K ini."),
]


def show_sk(chat_id, page=1, message=None):
    page = max(1, min(len(SK_PAGES), page))
    title, body = SK_PAGES[page - 1]
    text = "◈ SYARAT & KETENTUAN\n%s\n\n%s" % (title, body)
    rows = [[("«", "skpage:%s" % (page - 1), "primary"),
             ("%s/%s" % (page, len(SK_PAGES)), "noop", "primary"),
             ("»", "skpage:%s" % (page + 1), "primary")],
            [("« Kembali", "info", "primary")]]
    kb = inline_keyboard(rows)
    edit_nav(chat_id, message, text, kb)


def show_info(chat_id, username, message=None):
    # Exact supplier Info text (UI baru 29 Nov 2026), branded for this
    # store, dengan koreksi Gmail / kait pembayaran yang terverifikasi.
    # Channel toko ditampilkan di sini (Sendy 7 Des 2026): info
    # @bahangarapan_channel + tombol Channel. /start TIDAK disentuh.
    # PINDAHAN DARI /start (Sendy 5 Des 2026, /start dipangkas supaya
    # tombol kelihatan tanpa scroll): info user (Username, ID, Total
    # Transaksi, tanggal) + Statistik bot kini tampil di /info.
    total, akun = buyer_stats(chat_id)
    text = ("✦ Tentang Layanan GSuite\n"
            "Akun GSuite adalah akun Google sementara yang bisa kamu pakai buat berbagai kebutuhan harian.\n"
            "✦ Kelebihan\n"
            "◈ Tanpa verifikasi OTP\n"
            "◈ Cocok buat daftar aplikasi & login cepat\n"
            "◈ Google Drive 15GB dan layanan Google lainnya (Gmail tidak bisa kirim/terima email)\n"
            "◈ Bisa buat uji coba aplikasi (tidak bisa mengaitkan pembayaran seperti GoPay)\n"
            "✦ Layanan sementara (harian), praktis, langsung siap pakai.\n"
            "✦ Cara Pakai\n"
            "◈ Login dengan email & password yang dikirim bot\n"
            "◈ Akun aktif sesuai masa paket (1/3/7 hari)\n"
            "◈ Gmail tidak bisa kirim/terima email\n"
            "\n"
            "BELI GSUITE PREMIUM\n"
            "\n"
            "✦ Info Akun\n"
            "◈ Username: %s\n"
            "◈ ID: <a href=\"tg://user?id=%s\">%s</a>\n"
            "◈ Total Transaksi: <b>%s</b>\n"
            "◈ Tanggal: %s\n"
            "\n"
            "✦ Channel\n"
            "📢 @bahangarapan_channel — info promo, stok ready, giveaway, dan testimoni." % (
                ("@" + username) if username else "-", chat_id, chat_id,
                rp(total), wib_long_str()))
    edit_nav(chat_id, message, text, parse_mode="HTML", reply_markup=inline_keyboard([
        [("◈ Profil", "profil", "primary")],
        [("🏅 Tier & Promo Setia", "loyalty_info", "primary")],
        # S&K pindah ke dalam Info (perapihan beranda, Sendy 7 Des 2026
        # 22:00 WIB): tombol S&K tidak lagi di beranda.
        [("📄 Syarat & Ketentuan", "sk", "primary")],
        [("📢 Channel", "https://t.me/bahangarapan_channel", "url")],
        [("« Kembali", "menu", "primary")],
    ]))


def show_giveaway(chat_id, message=None):
    """Layar info Giveaway Harian (Sendy 9 Des 2026): undian tiap
    hari jam 20:00 WIB, hadiah 10 akun Regular 1 Hari."""
    edit_nav(chat_id, message, GIVEAWAY_INFO_TEXT,
             reply_markup=inline_keyboard([
                 [("« Kembali", "menu", "primary")],
             ]))


def show_profil(chat_id, username, message=None):
    total, akun = buyer_stats(chat_id)
    text = ("👤 User Profile\n"
            "┌ ID: %s\n"
            "├ Username: %s\n"
            "├ Total Transaksi: %s\n"
            "├ Saldo: %s\n"
            "└ Tier: %s\n"
            "\n"
            "🛒 Akun dibeli: %s\n"
            "📅 %s" % (
                chat_id, ("@" + username) if username else "-",
                rp(total), rp(get_user_balance(chat_id)),
                _tier_label(loyalty_tier_for_count(
                    loyalty_completed_count(chat_id)),
                    _loyalty_is_en(chat_id)), akun,
                wib_str("%d %b %Y, %H:%M")))
    edit_nav(chat_id, message, text, reply_markup=inline_keyboard([
        [("« Kembali", "info", "primary")],
    ]))


STATUS_LABEL = {
    "done": "✅ SELESAI",
    "awaiting_proof": "⏳ MENUNGGU BAYAR",
    "awaiting_payment_choice": "⏳ PILIH PEMBAYARAN",
    "awaiting_ipaymu": "⏳ MENUNGGU BAYAR (QRIS)",
    "awaiting_karuhun": "⏳ MENUNGGU BAYAR (QRIS)",
    "awaiting_2328": "⏳ MENUNGGU BAYAR (CRYPTO)",
    "awaiting_admin": "⏳ MENUNGGU KONFIRMASI",
    "placing_order": "⏳ DIPROSES",
    "preorder_waiting": "⏳ PRE-ORDER (MENUNGGU SUPPLIER)",
    "expired_ipaymu": "❌ QRIS KEDALUWARSA",
    "expired_karuhun": "❌ QRIS KEDALUWARSA",
    "expired_2328": "❌ CRYPTO KEDALUWARSA",
    "cancelled": "❌ DIBATALKAN",
    "rejected": "❌ DITOLAK",
    "failed_stock": "❌ GAGAL (STOK HABIS)",
    "failed_api": "❌ GAGAL",
    "failed_balance": "⏳ MENUNGGU SALDO",
    "refunded": "↩️ REFUND KE SALDO",
    "delivery_failed": "⚠️ GAGAL KIRIM AKUN",
}


HISTORY_STATUS = {
    "done": "✓ Selesai",
    "cancelled": "✕ Dibatalkan",
    "rejected": "✕ Ditolak",
    "awaiting_proof": "⏳ Menunggu bayar",
    "awaiting_payment_choice": "⏳ Pilih pembayaran",
    "awaiting_ipaymu": "⏳ Menunggu bayar (QRIS)",
    "awaiting_karuhun": "⏳ Menunggu bayar (QRIS)",
    "awaiting_2328": "⏳ Menunggu bayar (Crypto)",
    "awaiting_admin": "⏳ Menunggu konfirmasi",
    "placing_order": "⏳ Diproses",
    "preorder_waiting": "⏳ Pre-order (menunggu supplier)",
    "expired_ipaymu": "✕ QRIS kedaluwarsa",
    "expired_karuhun": "✕ QRIS kedaluwarsa",
    "expired_2328": "✕ Crypto kedaluwarsa",
    "failed_stock": "✕ Gagal (stok habis)",
    "failed_api": "✕ Gagal",
    "failed_balance": "⏳ Menunggu saldo",
    "refunded": "↩️ Refund ke saldo",
    "delivery_failed": "⚠️ Gagal kirim akun",
}


def show_riwayat(chat_id, message=None):
    orders = load_orders()
    mine = [o for o in orders if o.get("buyer_chat_id") == chat_id]
    mine = sorted(mine, key=lambda o: o.get("created_at") or 0, reverse=True)[:10]
    if not mine:
        text = ("✦ Riwayat Pesanan\n"
                "◈ 10 pesanan terakhir\n"
                "\n"
                "Belum ada transaksi.")
    else:
        lines = ["✦ Riwayat Pesanan",
                 "◈ 10 pesanan terakhir"]
        for i, o in enumerate(mine, 1):
            lines.append("%s. %s · %s" % (i, o.get("order_id"),
                                          rp(o.get("sell_total") or 0)))
            lines.append("◈ %s · %s" % (
                wib_date_time_str(o.get("created_at") or 0),
                HISTORY_STATUS.get(o.get("status"), o.get("status"))))
        text = "\n".join(lines)
    # Beli Lagi (review 2 Des 2026): ulangi pesanan terakhir yang
    # selesai dalam satu ketuk.
    _rows = []
    _last_done = None
    for _o in (mine or []):
        if _o.get("status") == "done":
            _last_done = _o
            break
    if _last_done is not None:
        _rows.append([("🔄 Beli Lagi (pesanan terakhir)", "reorder:%s" % _last_done["order_id"], "success")])
    _rows.append([("« Kembali", "account", "primary")])
    edit_nav(chat_id, message, text, reply_markup=inline_keyboard(_rows))


def show_stock(chat_id, message=None):
    """Refresh Stock screen in the supplier format: Regular / YouTube /
    YouTube B sections, totals line, update timestamp, 'Data fresh'."""
    products = get_products(force=False)
    reg1 = find_product(products, "regular_1d")
    reg3 = find_product(products, "regular_3d")
    reg7 = find_product(products, "regular_7d")
    ytb = find_product(products, "youtube_b_35d")

    # Per produk, jangan digabung (Sendy 4 Des 2026): total gabungan di
    # bawah judul "Regular (1 Hari)" membuat pembeli kira 1 Hari punya
    # stok sebanyak total semua durasi.
    reg_section = "\n".join((
        _stock_section("Regular (1 Hari)", reg1, MIN_GSUITE_QTY),
        _stock_section("Regular (3 Hari)", reg3, MIN_GSUITE_QTY),
        _stock_section("Regular (7 Hari)", reg7, MIN_GSUITE_QTY),
    ))

    if is_paused("youtube_b_35d"):
        ytb_section = "◈ YouTube B\n! Maintenance"
    elif ytb and ytb.get("available"):
        ytb_section = ("◈ YouTube B\n"
                       "✦ Stok Melimpah\n"
                       "Tersedia: %s akun" % fmt_n(ytb.get("stock") or 0))
    else:
        ytb_section = "◈ YouTube B\n! Maintenance"

    # Total gabungan dihapus (Sendy 4 Des 2026): angka total membuat
    # pembeli kira satu produk punya stok sebanyak total semua produk.
    text = ("◈ Info Stok Google Workspace\n"
            "───────────────────────────────────\n"
            "%s\n"
            "───────────────────────────────────\n"
            "◈ Paket YouTube (30 Hari)\n"
            "! Monitoring belum dikonfigurasi\n"
            "───────────────────────────────────\n"
            "%s\n"
            "═══════════════════════════════════\n"
            "◈ Update: %s WIB\n"
            "◈ Data fresh (baru di-refresh)" % (
                reg_section, ytb_section,
                wib_str("%d/%m/%Y %H:%M")))
    edit_nav(chat_id, message, text, reply_markup=inline_keyboard([
        [("« Kembali", "menu", "primary")],
    ]))


def show_admin_panel(chat_id):
    """Panel admin (/admin): saldo reseller, stok live, pesanan pending.
    Khusus admin: pembeli biasa tidak melihat panel ini (termasuk
    ringkasan pengguna per tier setia)."""
    if ADMIN_CHAT_ID and chat_id != ADMIN_CHAT_ID:
        send_message(chat_id, "Panel ini khusus admin.")
        return
    res = mm_get_account()
    if res.get("ok"):
        data = (res.get("json") or {}).get("data") or {}
        bal = rp(data.get("balance", 0))
        status = data.get("status") or "-"
    else:
        bal = "gagal cek"
        status = "-"
    products = get_products(force=True)
    reg1 = find_product(products, "regular_1d")
    reg3 = find_product(products, "regular_3d")
    reg7 = find_product(products, "regular_7d")
    ytb = find_product(products, "youtube_b_35d")
    hot = find_product(products, "hotmail")
    orders = load_orders()
    # Pre-Order Regular + GXP (Sendy, 6 Des 2026): preorder_waiting
    # ikut tampil di Pesanan Pending supaya admin melihat PO yang
    # menunggu giliran / admin supplier.
    pending = [o for o in orders if o.get("status") in (
        "awaiting_proof", "awaiting_ipaymu", "awaiting_karuhun", "awaiting_2328", "awaiting_admin", "placing_order",
        "awaiting_payment_choice", "preorder_waiting")]
    n_users = len(load_users())
    paused = load_paused()
    # Kalau dinamis mati, pembeli langsung ke QRIS statis tanpa lewat
    # layar pilih bayar, jadi jeda harian tidak berlaku: Manual buka
    # seharian sebagai satu-satunya cara bayar.
    if not MANUAL_QRIS_ENABLED:
        manual_status = "❌ dimatikan — semua pembayaran otomatis"
    elif not is_dynamic_enabled():
        manual_status = "✅ aktif — dinamis mati, Manual satu-satunya"
    elif is_manual_qris_paused():
        manual_status = "⏸ dijeda — tiap hari 07:00–15:00 WIB"
    else:
        manual_status = "✅ aktif — jeda tiap hari 07:00–15:00 WIB"
    _prov_now = get_karuhun_provider()
    _prov_name = KARUHUN_PROVIDER_NAMES.get(_prov_now, _prov_now)
    _prov_rows = [[("🔄 Pindah ke %s" % KARUHUN_PROVIDER_NAMES.get(_sel, _sel),
                    "karuhun_provider:" + _sel, "primary")]
                  for _sel in KARUHUN_PROVIDER_CHOICES if _sel != _prov_now]
    text = ("🔧 Panel Admin\n"
            "\n"
            "Saldo reseller: %s (status %s)\n"
            "Stok live: Regular 1H %s, 3H %s, 7H %s, YouTube B %s, Hotmail %s\n"
            "Pesanan pending: %s\n"
            "QRIS Manual: %s\n"
            "Provider Karuhun: %s\n"
            "Total pengguna: %s\n"
            "\n"
            "Jeda jualan: tap tombol produk untuk jeda / lanjutkan.\n"
            "Tombol admin: Restart Bot, Diagnosa QRIS, Status, Log Terakhir.\n"
            "Perintah admin: /saldo, /stok, /users, /broadcast <pesan>, /resetorder <ID>, /laporan" % (
                bal, status,
                fmt_n((reg1 or {}).get("stock") or 0),
                fmt_n((reg3 or {}).get("stock") or 0),
                fmt_n((reg7 or {}).get("stock") or 0),
                fmt_n((ytb or {}).get("stock") or 0),
                fmt_n((hot or {}).get("stock") or 0),
                len(pending), manual_status, _prov_name, n_users))
    _ch = get_channel_id()
    text += "\nChannel toko: %s" % _ch
    # Pengguna per tier setia (Sendy 12 Des 2026 20:12 WIB), khusus
    # panel admin, dihitung retroaktif dari order selesai berbayar.
    text += "\n\n" + loyalty_tier_counts_text(orders)
    send_message(chat_id, text, reply_markup=inline_keyboard([
        [("👥 Pengguna", "users"), ("📋 Pesanan Pending", "admin_pending")],
        [("💰 Cadangan Dompet", "admin_wallet"), ("📈 Keuntungan Bersih", "admin_profit")],
        [("🗳 Buat Voting", "vote:new", "primary"),
         ("📊 Hasil Voting", "vote:results", "primary")],
        [("📢 Set Channel", "channel:set", "primary")],
    ] + _prov_rows + [
        [("⏸ Jeda Regular 1H" if not paused.get("regular_1d") else "▶️ Jual Regular 1H", "pause:regular_1d"),
         ("⏸ Jeda Regular 3H" if not paused.get("regular_3d") else "▶️ Jual Regular 3H", "pause:regular_3d")],
        [("⏸ Jeda Regular 7H" if not paused.get("regular_7d") else "▶️ Jual Regular 7H", "pause:regular_7d"),
         ("⏸ Jeda YT B" if not paused.get("youtube_b_35d") else "▶️ Jual YT B", "pause:youtube_b_35d")],
        [("⏸ Jeda Hotmail" if not paused.get("hotmail") else "▶️ Jual Hotmail", "pause:hotmail"),
         ("⏸ Jeda GXP" if not paused.get("gxp_gpy") else "▶️ Jual GXP", "pause:gxp_gpy")],
        [("⏸ Jeda Gacha" if not paused.get(GACHA_PRODUCT_ID) else "▶️ Jual Gacha", "pause:" + GACHA_PRODUCT_ID)],
        [("🔄 Restart Bot", "admin_restart"), ("🩺 Diagnosa QRIS", "admin_diag")],
        [("📊 Status", "admin_status"), ("📋 Log Terakhir", "admin_log")],
        [("← Kembali ke Menu", "menu")],
    ]))


def admin_git_version():
    """Versi kode yang sedang jalan (commit git pendek), best effort."""
    try:
        r = subprocess.run(["git", "rev-parse", "--short", "HEAD"],
                           cwd=BASE_DIR, capture_output=True, text=True,
                           timeout=10)
        v = (r.stdout or "").strip()
        return v or "-"
    except Exception:
        return "-"


def admin_restart(chat_id):
    """Restart bot dari menu admin: bot keluar, watchdog di Altare
    menarik git pull lalu menyalakan bot lagi (kembali ~1 menit).
    Bukan restart VPS/server. Jangan dipakai saat ada order sedang
    diproses ke supplier."""
    # Tolak restart kalau ada order sedang diproses ke supplier:
    # os._exit(0) di tengah mm_create_order meninggalkan order
    # placing_order tanpa kepastian, lalu retry bisa membuat duplikat
    # (audit 1 Des 2026, temuan T6).
    try:
        for o in load_orders():
            if o.get("status") == "placing_order":
                send_message(chat_id,
                             "⛔ Ada order %s sedang diproses ke supplier. "
                             "Tunggu sampai selesai dulu, baru restart." % o.get("order_id"))
                return
    except Exception:
        pass
    send_message(chat_id, "🔄 Bot restart, kembali dalam ~1 menit.\n"
                 "Jangan tap Restart lagi sampai bot kembali.\n"
                 "Cek dengan tombol 📊 Status setelah 1 menit.")
    # Audit mendalam 7 Des 2026, R3: cek Ulang placing_order TEPAT
    # sebelum os._exit — order bisa masuk placing_order di antara cek
    # awal dan exit (fulfill worker jalan di thread lain). Kalau ada,
    # batalkan restart supaya order tidak ditinggal tanpa kepastian.
    try:
        for o in load_orders():
            if o.get("status") == "placing_order":
                send_message(chat_id,
                             "⛔ Batal restart: order %s baru saja mulai diproses ke supplier. "
                             "Tunggu sampai selesai dulu, baru restart." % o.get("order_id"))
                return
    except Exception:
        pass
    sys.stdout.flush()
    os._exit(0)


def admin_diag(chat_id):
    """Jalankan diag_qris.py sebagai subprocess, kirim hasilnya ke admin.
    Sama seperti jalan dari konsol: bikin 1 pembayaran tes Rp2.048
    yang tidak dibayar dan kedaluwarsa sendiri dalam 1 jam.
    (audit 2 Des 2026, S9): rate limit 1x per 5 menit — tiap run
    membuat transaksi Karuhun/iPaymu baru (dan membakar saldo/kode
    unik); admin yang menekan berulang kali tidak boleh membanjiri
    gateway dengan pembayaran tes."""
    _now = time.time()
    if _now - _LAST_DIAG_AT[0] < 300:
        send_message(chat_id,
                     "🩺 Diagnosa QRIS sudah dijalankan %s detik lalu. "
                     "Tunggu %s detik lagi (maks 1x per 5 menit)." % (
                         int(_now - _LAST_DIAG_AT[0]),
                         int(300 - (_now - _LAST_DIAG_AT[0]))))
        return
    _LAST_DIAG_AT[0] = _now
    send_message(chat_id, "🩺 Diagnosa QRIS jalan, tunggu sebentar...")
    try:
        r = subprocess.run([sys.executable, "diag_qris.py"],
                           cwd=BASE_DIR, capture_output=True, text=True,
                           timeout=90)
        out = (r.stdout or "").strip() or "(tidak ada output)"
        err = (r.stderr or "").strip()
        if err:
            out += "\n\nSTDERR:\n" + err
    except subprocess.TimeoutExpired:
        send_message(chat_id, "🩺 Diagnosa QRIS: timeout (lebih dari 90 detik). Coba lagi nanti.")
        return
    except Exception as e:
        send_message(chat_id, "🩺 Diagnosa QRIS gagal dijalankan: %s" % e)
        return
    if len(out) > 3500:
        out = "...\n" + out[-3500:]
    send_message(chat_id, "🩺 Hasil Diagnosa QRIS\n\n" + out)


def admin_status(chat_id):
    """Pesan ringkas kesehatan bot: uptime, versi, QRIS dinamis, saldo
    reseller, pesanan pending."""
    res = mm_get_account()
    if res.get("ok"):
        bal = rp(((res.get("json") or {}).get("data") or {}).get("balance", 0))
    else:
        bal = "gagal cek"
    orders = load_orders()
    # Pre-Order (Sendy, 6 Des 2026): preorder_waiting ikut terhitung
    # pesanan pending, sama seperti di panel admin dan daftar pending.
    pending = [o for o in orders if o.get("status") in (
        "awaiting_proof", "awaiting_ipaymu", "awaiting_karuhun", "awaiting_2328", "awaiting_admin", "placing_order",
        "awaiting_payment_choice", "preorder_waiting")]
    send_message(chat_id, "📊 Status Bot\n"
                 "\n"
                 "Uptime: %s\n"
                 "Versi kode: %s\n"
                 "QRIS dinamis: %s\n"
                 "QRIS Manual: %s\n"
                 "Crypto 2328: %s\n"
                 "Saldo reseller: %s\n"
                 "Pesanan pending: %s" % (
                     format_uptime(), admin_git_version(),
                     ("Karuhun aktif" if KARUHUN_ENABLED else
                      "iPaymu aktif" if IPAYMU_ENABLED else "mati"),
                     "aktif" if MANUAL_QRIS_ENABLED else "mati",
                     "aktif" if PAY2328_ENABLED else "mati",
                     bal, len(pending)))


def admin_log(chat_id):
    """Kirim 15 baris terakhir log bot ke admin.
    Dulu baca bot.log (file redirect nohup lama) — file itu sudah
    tidak ada sejak bot jalan via systemd, jadi tombol Log selalu
    menjawab 'tidak ditemukan' (Sendy, 7 Des 2026 13:53 WIB).
    Sekarang baca LOG_FILE (gsuite_bot.log), tempat log() menulis."""
    path = LOG_FILE
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
    except OSError:
        send_message(chat_id, "📋 Log gsuite_bot.log tidak ditemukan di server.")
        return
    tail = "".join(lines[-15:]).strip() or "(log kosong)"
    if len(tail) > 3500:
        tail = "...\n" + tail[-3500:]
    send_message(chat_id, "📋 Log Terakhir (gsuite_bot.log)\n\n" + tail)


# ---------------- CADANGAN DOMPET / SALDO WAJIB (Sendy 4 Des 2026) ----------------
# Buyer wallet balance is a debt that must be payable whenever they
# order with balance. Every Rp of wallet spent consumes reseller modal;
# the required reserve = the sum of each user's worst-case modal
# equivalent: the largest modal/paid ratio is Hotmail 800/1270 = 63,0%
# since 9 Dec 2026 (promo GXP Rp1.350 + promo 10 pcs + tier lama
# dihapus; sebelumnya GXP promo 1000/1350 = 74,1%).
# (lihat _wallet_worst_modal_paid_pair). YouTube B
# is excluded (maintenance, not sold). The equivalent is computed per
# user, rounded up, without floats. This screen only reads data — it
# never touches the order/pay flow.
WALLET_RESERVE_WARN_COOLDOWN = 3600
_LAST_WALLET_RESERVE_WARN_AT = [0]


def _paid_price_per_account(pid, tier=None):
    """What the buyer pays per account of this product in the worst
    case for the wallet reserve: list price minus the maximum
    Diskon Setia 10% (Sultan Abadi, Sendy 12 Des 2026), floored per
    account. Cadangan dompet harus menutup kasus terburuk itu
    (Hotmail 800/1143 = 70,0%). Tier argument kept for callers and
    ignored."""
    base = tier_sell_price(pid)
    if base is None or base <= 0:
        return 0
    return base * 90 // 100


def _wallet_worst_modal_paid_pair(tier=None):
    """Worst (modal, paid) product pair for the wallet reserve:
    the largest modal/paid ratio. Since Tier Sultan Abadi 10%
    (12 Dec 2026): Hotmail 800/1143 = 70,0% (list 1270 minus 10%,
    floored)."""
    best_modal, best_paid = 0, 1
    for pid, modal in MODAL_PER_ACCOUNT.items():
        if pid == "youtube_b_35d":
            continue
        paid = _paid_price_per_account(pid, tier)
        if paid and modal * best_paid > best_modal * paid:
            best_modal, best_paid = modal, paid
    return best_modal, best_paid


def _wallet_modal_equivalent(balance, tier):
    """Worst-case reseller modal if the whole balance were spent on
    the worst product (see _wallet_worst_modal_paid_pair).
    Rounded up per user, without floats."""
    balance = int(balance or 0)
    if balance <= 0:
        return 0
    modal, paid = _wallet_worst_modal_paid_pair(tier)
    if modal <= 0 or paid <= 0:
        return 0
    return -(-balance * modal // paid)


def _wallet_spending_power(cid, bal):
    """Daya beli efektif pengguna = saldo dompetnya.
    Poin loyalitas dihapus 9 Des 2026, jadi tidak ada lagi
    nilai tukar poin di sini."""
    return int(bal)


def _wallet_balance_entries():
    """[(chat_id, saldo)] pengguna bersaldo positif dari balances.json.
    Perawatan 20 Des 2026 (skenario c): satu saldo korup ("abc",
    None, rec bukan dict) dulu melempar ValueError/AttributeError ke
    kunci cadangan dompet dan ringkasan cadangan — gerbang bayar bisa
    crash hanya karena satu entri rusak. Sekarang entri korup
    diabaikan, saldo angka polos/string angka tetap dihitung
    (fail-safe: cadangan tidak boleh kurang gara-gara bentuk data)."""
    bals = _load_balances().get("users") or {}
    if not isinstance(bals, dict):
        return []
    entries = []
    for cid, rec in bals.items():
        bal = _safe_int(rec.get("balance") if isinstance(rec, dict)
                        else rec, 0)
        if bal > 0:
            entries.append((cid, bal))
    return entries


def _wallet_reserve_required_entries(entries):
    """Required reseller reserve (Rp) from a list of (chat_id, wallet
    balance): the sum of each user's worst-case modal equivalent.
    The caller adds the PO reserve."""
    return sum(_wallet_modal_equivalent(_wallet_spending_power(cid, bal),
                                        "new")
               for cid, bal in entries)


# Kunci cadangan dompet SEMENTARA (Sendy, 18 Des 2026 06:25 WIB):
# top-up supplier ditutup (mungkin perbaikan), jadi order QRIS baru
# tidak boleh memakai saldo yang dicadangkan untuk dompet pembeli.
# Toggle lewat file flag supaya bisa dilepas tanpa restart begitu
# top-up buka lagi: hapus file ini, kunci langsung lepas.
# Pembayaran pakai dompet, sapuan PO, giveaway, dan langganan TIDAK
# dikunci (mereka memang berhak memakai cadangan).
# Isi file flag boleh berupa angka pelepasan sebagian (Sendy 19 Des
# 2026 19:28 WIB, admin supplier lagi libur): kunci dikurangi angka
# itu supaya sebagian saldo bisa dipakai jualan QRIS, tetapi tidak
# pernah di bawah buffer giveaway. Isi kosong/bukan angka = kunci
# penuh seperti semula.
WALLET_RESERVE_LOCK_FLAG = os.path.join(BASE_DIR,
                                        "wallet_reserve_lock.flag")
WALLET_RESERVE_LOCK_GIVEAWAY_BUFFER = 1500


def _wallet_reserve_lock_modal():
    """Modal (Rp) yang dikunci untuk dompet pembeli + buffer giveaway
    harian (10 Regular 1 Hari). 0 kalau flag tidak ada (kunci lepas).
    Cadangan PO TIDAK termasuk di sini: pemanggil sudah menguranginya
    lewat po_committed_modal() sendiri."""
    if not os.path.exists(WALLET_RESERVE_LOCK_FLAG):
        return 0
    release = 0
    try:
        with open(WALLET_RESERVE_LOCK_FLAG) as fh:
            release = max(0, int((fh.read() or "").strip() or 0))
    except (OSError, ValueError):
        release = 0
    entries = _wallet_balance_entries()
    return max(WALLET_RESERVE_LOCK_GIVEAWAY_BUFFER,
               _wallet_reserve_required_entries(entries)
               + WALLET_RESERVE_LOCK_GIVEAWAY_BUFFER - release)


def _wallet_reserve_lock_blocked(chat_id, order):
    """True kalau kunci cadangan dompet memblokir pembayaran
    non-dompet order ini (pesan batas sudah terkirim di sini).

    Kunci cadangan dompet SEMENTARA (Sendy, 18 Des 2026 06:25 WIB):
    top-up supplier ditutup, pembayaran baru selain dompet (QRIS
    Otomatis, QRIS Manual, crypto; PO maupun biasa) tidak boleh
    memakai saldo yang dicadangkan untuk dompet pembeli. Pembayaran
    pakai dompet tetap boleh dan tidak lewat sini. Saldo bebas =
    saldo live - cadangan PO (order ini tidak dihitung) - cadangan
    dompet. Fail-closed kalau saldo live tidak bisa dibaca.
    Perawatan 18 Des 2026 pagi: gerbang ini sebelumnya hanya ada di
    QRIS Otomatis, jalur Manual/crypto yang dormant jadi celah
    kalau diaktifkan lagi selama kunci aktif."""
    lock_modal = _wallet_reserve_lock_modal()
    if lock_modal <= 0:
        return False
    acc = mm_get_account()
    if not acc.get("ok"):
        send_message(chat_id, "Saldo supplier sedang tidak bisa dicek. Coba lagi sebentar lagi.")
        return True
    # Perawatan 22 Des 2026 pagi (skenario c): saldo live /
    # modal_total / quantity korup dulu crash gerbang ini, dan
    # modal_total negatif lolos memakai cadangan dompet.
    # Fail-closed: angka tidak terbaca = tidak boleh memakai
    # cadangan; modal korup/negatif jatuh ke qty x modal katalog.
    _data = (acc.get("json") or {}).get("data") or {}
    if not isinstance(_data, dict) or _data.get("balance") is None:
        send_message(chat_id, "Saldo supplier sedang tidak bisa dicek. Coba lagi sebentar lagi.")
        return True
    live = _safe_int(_data.get("balance"), -1)
    if live < 0:
        send_message(chat_id, "Saldo supplier sedang tidak bisa dicek. Coba lagi sebentar lagi.")
        return True
    if not isinstance(order, dict):
        send_message(chat_id, "kamu melebihi batas pembelian, tolong kurangi jumlah orderan, ya")
        return True
    free = (live
            - po_committed_modal(exclude_order_id=order.get("order_id"))
            - lock_modal)
    modal_total = _safe_int(order.get("modal_total"), 0)
    if modal_total <= 0:
        modal_total = ((MODAL_PER_ACCOUNT.get(order.get("product")) or 0)
                       * max(0, _safe_int(order.get("quantity"), 0)))
    if modal_total <= 0 or free < modal_total:
        send_message(chat_id, "kamu melebihi batas pembelian, tolong kurangi jumlah orderan, ya")
        return True
    return False


def wallet_reserve_summary():
    """Ringkasan cadangan dompet: jumlah pengguna bersaldo, total dompet,
    saldo wajib, saldo reseller (live, fallback snapshot), cukup/kurang.
    Saldo reseller None kalau tidak bisa dicek."""
    entries = _wallet_balance_entries()
    total = sum(bal for _, bal in entries)
    # PO modal reserve (Sendy, 6 Dec 2026): required reseller balance
    # = each user's worst-case modal equivalent + the modal
    # of all waiting Regular POs — the reseller balance must cover
    # both, so a PO's turn never runs out of modal. With no waiting PO,
    # the value is the same as before the PO feature.
    po_committed = po_committed_modal()
    required = _wallet_reserve_required_entries(entries) + po_committed
    reseller = None
    try:
        res = mm_get_account()
        if res.get("ok"):
            reseller = int(((res.get("json") or {}).get("data") or {}).get("balance") or 0)
    except Exception:
        reseller = None
    if reseller is None:
        try:
            reseller = load_balance_snapshot()
        except Exception:
            reseller = None
    if reseller is not None:
        reseller = int(reseller)
    return {"n_users": len(entries), "entries": entries, "total": total,
            "po_committed": po_committed,
            "required": required, "reseller": reseller,
            "sufficient": (reseller is None or reseller >= required),
            "shortfall": (required - reseller)
                         if reseller is not None and reseller < required else 0}


WALLET_RESERVE_PAGE_SIZE = 20


def show_wallet_reserve(chat_id, page=1, message_id=None):
    """Layar admin: semua saldo dompet pembeli + saldo wajib reseller.
    Daftar diurutkan dari saldo terbesar, 20 pengguna per halaman
    (Sendy, 13 Des 2026); ringkasan saldo tampil di semua halaman.
    Pindah halaman mengedit pesan yang sama bila message_id ada."""
    s = wallet_reserve_summary()
    users = load_users()
    if s["reseller"] is None:
        res_line = "Saldo reseller sekarang: gagal cek"
        status = "Status: tidak bisa dicek (saldo supplier gagal dibaca)"
    elif s["sufficient"]:
        res_line = "Saldo reseller sekarang: %s" % rp(s["reseller"])
        status = "✅ CUKUP — lebih %s dari saldo wajib" % rp(s["reseller"] - s["required"])
    else:
        res_line = "Saldo reseller sekarang: %s" % rp(s["reseller"])
        status = "🚨🚨 KURANG %s — topup dulu di portal supplier! 🚨🚨" % rp(s["shortfall"])
    head = ("💰 Cadangan Dompet Pembeli\n"
            "\n"
            "Pengguna bersaldo: %s orang\n"
            "Total saldo dompet: %s\n"
            "Saldo wajib reseller: %s\n"
            "Cadangan Pre-Order: %s\n"
            "%s\n"
            "%s\n"
            "\n"
            "Saldo wajib = sum of each user's worst-case modal equivalent "
            "(harga flat) + Pre-Order reserve (modal of POs already "
            "paid, so a PO's turn never runs out of balance)." % (
                s["n_users"], rp(s["total"]), rp(s["required"]),
                rp(s.get("po_committed") or 0),
                res_line, status))
    ordered = sorted(s["entries"], key=lambda kv: kv[1], reverse=True)
    pages = max(1, (len(ordered) + WALLET_RESERVE_PAGE_SIZE - 1)
                // WALLET_RESERVE_PAGE_SIZE)
    try:
        page = int(page)
    except (TypeError, ValueError):
        page = 1
    page = min(max(1, page), pages)
    lines = [head, ""]
    if pages > 1:
        lines.append("Halaman %s dari %s" % (page, pages))
        lines.append("")
    if not ordered:
        lines.append("Belum ada pengguna yang punya saldo dompet.")
    start = (page - 1) * WALLET_RESERVE_PAGE_SIZE
    for i, (cid, bal) in enumerate(
            ordered[start:start + WALLET_RESERVE_PAGE_SIZE], start + 1):
        u = users.get(str(cid)) or users.get(cid) or {}
        if u.get("username"):
            label = "@" + u["username"]
        elif u.get("first_name"):
            label = u["first_name"]
        else:
            label = "chat %s" % cid
        lines.append("%s. %s — %s" % (i, label, rp(bal)))
    rows = []
    if pages > 1:
        nav = []
        if page > 1:
            nav.append(("⏮️ Halaman Sebelumnya",
                        "admin_wallet:%s" % (page - 1)))
        if page < pages:
            nav.append(("⏭️ Halaman Berikutnya",
                        "admin_wallet:%s" % (page + 1)))
        rows.append(nav)
    rows.append([("← Kembali ke Panel Admin", "admin_panel")])
    text = "\n".join(lines)
    if message_id:
        edit_message(chat_id, message_id, text,
                     reply_markup=inline_keyboard(rows))
    else:
        send_message(chat_id, text, reply_markup=inline_keyboard(rows))


PROFIT_PRODUCT_LABELS = {
    "regular_1d": "Regular 1 Hari",
    "regular_3d": "Regular 3 Hari",
    "regular_7d": "Regular 7 Hari",
    "hotmail": "Hotmail/Outlook",
    "gxp_gpy": "GSuite Special (Support Payment)",
    GACHA_PRODUCT_ID: "🎲 GSuite Gacha 0,5-10 Hari",
    "topnod": "TopNod (jasa referral, sudah ditutup)",
    "youtube_b_35d": "YouTube B",
}


def _order_revenue(order):
    """Uang yang benar-benar diterima dari pembeli untuk order done
    ini. Audit mendalam kedua 7 Des 2026, S5: pay_total salah untuk
    tiga jalur — Karuhun: penerimaan = karuhun_paid_amount /
    karuhun_amount (manual_total + kode unik Rp1-99), bukan
    pay_total; iPaymu / QRIS Manual: pay_total itu gross termasuk
    fee, penerimaan = manual_total; crypto 2328: kredit IDR =
    manual_total. Saldo: balance_paid."""
    if not isinstance(order, dict):
        return 0
    if order.get("paid_via_balance"):
        return int(order.get("balance_paid") or order.get("manual_total") or 0)
    if order.get("pay2328_payer_amount"):
        return int(order.get("manual_total") or 0)
    # Fallback terakhir pay_total: order lama/fixture yang tidak
    # mencatat manual_total/karuhun_amount. Order asli selalu punya
    # manual_total, jadi ini tidak pernah dipakai di live.
    return int(order.get("karuhun_paid_amount")
               or order.get("karuhun_amount")
               or order.get("manual_total") or order.get("pay_total") or 0)


def _order_modal_cost(order):
    """Modal yang benar-benar ditagih supplier untuk order done ini:
    charged MM kalau ada (order parsial: hanya akun yang jadi),
    fallback modal_total."""
    if not isinstance(order, dict):
        return 0
    if order.get("charged") is not None:
        return int(order.get("charged") or 0)
    return int(order.get("modal_total") or 0)


def profit_summary():
    """Keuntungan bersih kumulatif (Sendy 6 Des 2026): dari order
    selesai saja — total yang dibayar pembeli dikurangi total modal
    ke supplier. Order batal/gagal/refund tidak dihitung (uangnya
    sudah dikembalikan ke pembeli). Saldo dompet pembeli yang belum
    dibelanjakan dicatat terpisah (uang titipan, bukan untung). Biaya
    topup MM, langganan Karuhun, dan VPS tidak masuk hitungan ini
    (dibayar di luar bot)."""
    done = [o for o in load_orders() if o.get("status") == "done"]
    revenue = 0
    modal = 0
    qty = 0
    per_product = {}
    first_at = None
    for o in done:
        paid = _order_revenue(o)
        cost = _order_modal_cost(o)
        revenue += paid
        modal += cost
        qty += int(o.get("quantity") or 0)
        pid = o.get("product") or "lainnya"
        e = per_product.setdefault(pid, {"n": 0, "revenue": 0, "modal": 0})
        e["n"] += 1
        e["revenue"] += paid
        e["modal"] += cost
        try:
            ts = int(o.get("created_at") or 0)
        except Exception:
            ts = 0
        if ts and (first_at is None or ts < first_at):
            first_at = ts
    wallet_total = sum(bal for _, bal in _wallet_balance_entries())
    return {"n_done": len(done), "qty": qty, "revenue": revenue,
            "modal": modal, "profit": revenue - modal,
            "per_product": per_product, "first_at": first_at,
            "wallet_total": wallet_total}


def show_profit_summary(chat_id):
    """Layar admin: keuntungan bersih kumulatif dari order selesai,
    sejak order selesai pertama sampai sekarang. Angka dihitung live
    dari orders.json, jadi bertambah sendiri begitu ada order baru
    yang selesai."""
    s = profit_summary()
    if not s["n_done"]:
        send_message(chat_id,
                     "📈 Keuntungan Bersih\n\nBelum ada order selesai.",
                     reply_markup=inline_keyboard([
                         [("← Kembali ke Panel Admin", "admin_panel")]]))
        return
    if s["first_at"]:
        t = time.gmtime(s["first_at"] + WIB_OFFSET)
        since = "Sejak %d %s %d sampai sekarang\n" % (
            t.tm_mday, BULAN_ID[t.tm_mon - 1][:3], t.tm_year)
    else:
        since = ""
    text = ("📈 Keuntungan Bersih\n"
            "\n"
            "%s"
            "Order selesai: %s\n"
            "Akun terjual: %s\n"
            "\n"
            "Total dibayar pembeli: %s\n"
            "Total modal ke supplier: %s\n"
            "Keuntungan bersih: %s\n" % (
                since, fmt_n(s["n_done"]), fmt_n(s["qty"]),
                rp(s["revenue"]), rp(s["modal"]), rp(s["profit"])))
    if s["per_product"]:
        lines = ["", "Rincian per produk:"]
        for pid in sorted(s["per_product"],
                          key=lambda p: -s["per_product"][p]["revenue"]):
            e = s["per_product"][pid]
            label = PROFIT_PRODUCT_LABELS.get(pid, pid)
            lines.append("• %s — %s order, untung %s" % (
                label, fmt_n(e["n"]), rp(e["revenue"] - e["modal"])))
        text += "\n".join(lines) + "\n"
    text += ("\n"
             "Saldo dompet pembeli yang belum dibelanjakan: %s "
             "(uang titipan, bukan untung)\n"
             "Dihitung dari order yang selesai saja. Biaya topup MM, "
             "langganan Karuhun, dan VPS tidak masuk hitungan ini."
             % rp(s["wallet_total"]))
    send_message(chat_id, text, reply_markup=inline_keyboard([
        [("← Kembali ke Panel Admin", "admin_panel")]]))


def _check_wallet_reserve_warn():
    """Peringatan admin kalau saldo reseller di bawah saldo wajib
    (Sendy 4 Des 2026 01:48 WIB: pakai emoji mencolok). Dipanggil dari
    sync stok tiap 3 menit; throttle 1 jam supaya tidak spam."""
    try:
        entries = _wallet_balance_entries()
        total = sum(bal for _, bal in entries)
        # The PO modal reserve is included (Sendy, 6 Dec 2026): the
        # required balance = each user's worst-case modal equivalent
        # + the modal of waiting POs.
        required = _wallet_reserve_required_entries(entries) + po_committed_modal()
        bal = load_balance_snapshot()
        if bal is None or bal >= required:
            return
        now = time.time()
        if now - _LAST_WALLET_RESERVE_WARN_AT[0] < WALLET_RESERVE_WARN_COOLDOWN:
            return
        _LAST_WALLET_RESERVE_WARN_AT[0] = now
        if ADMIN_CHAT_ID:
            send_message(ADMIN_CHAT_ID,
                         "🚨🚨 SALDO WAJIB KURANG! 🚨🚨\n"
                         "\n"
                         "Total saldo dompet pembeli: %s\n"
                         "Saldo wajib reseller: %s\n"
                         "Saldo reseller sekarang: %s\n"
                         "\n"
                         "⚠️ KURANG %s — topup dulu di portal supplier "
                         "supaya order pakai saldo tidak gagal.\n"
                         "\n"
                         "Cek rincian di /admin → 💰 Cadangan Dompet." % (
                             rp(total), rp(required), rp(bal),
                             rp(required - bal)))
    except Exception as e:
        log("wallet reserve warn gagal: %s" % e)


def admin_pending(chat_id):
    """Daftar pesanan pending untuk admin: ID, pembeli, produk, status,
    total bayar, dan waktu dibuat. Maksimal 10 terbaru. Dipakai admin
    untuk mengecek order yang belum selesai (misal pembeli berhenti di
    tengah jalan sebelum bayar)."""
    orders = load_orders()
    # Pre-Order Regular + GXP (Sendy, 6 Des 2026): preorder_waiting
    # ikut tampil di Pesanan Pending supaya admin melihat PO yang
    # menunggu giliran / admin supplier.
    pending = [o for o in orders if o.get("status") in (
        "awaiting_proof", "awaiting_ipaymu", "awaiting_karuhun", "awaiting_2328", "awaiting_admin", "placing_order",
        "awaiting_payment_choice", "preorder_waiting")]
    if not pending:
        send_message(chat_id, "📋 Pesanan Pending\n\nTidak ada pesanan pending.")
        return
    pending.sort(key=lambda o: o.get("created_at") or 0, reverse=True)
    lines = ["📋 Pesanan Pending (%s)" % len(pending)]
    for o in pending[:10]:
        status = STATUS_LABEL.get(o.get("status"), o.get("status"))
        buyer = (("@" + o["buyer_username"]) if o.get("buyer_username")
                 else ("chat %s" % o.get("buyer_chat_id")))
        when = wib_str("%d %b %H:%M",
                       o.get("created_at") or 0)
        pay_total = o.get("pay_total") or o.get("sell_total") or 0
        manual_total = o.get("manual_total") or o.get("sell_total") or 0
        st = o.get("status")
        if st == "awaiting_payment_choice":
            total = "Otomatis %s / Manual %s" % (rp(pay_total), rp(manual_total))
        elif st in ("awaiting_proof", "awaiting_admin"):
            total = "Manual %s" % rp(manual_total)
        elif st == "awaiting_ipaymu":
            total = "Otomatis %s" % rp(pay_total)
        elif st == "awaiting_2328":
            total = "Crypto %s" % _fmt_crypto(
                o.get("pay2328_payer_amount") or "?",
                o.get("pay2328_currency") or "")
        elif st == "preorder_waiting":
            # PO Regular: jumlah yang sudah dibayar pembeli; GXP:
            # jumlah QRIS / manual yang dibayar.
            if o.get("po_regular"):
                total = "Pre-Order %s" % rp(_po_paid_amount(o))
            else:
                total = "Pre-Order %s" % rp(
                    o.get("karuhun_paid_amount")
                    or o.get("karuhun_amount") or o.get("manual_total")
                    or o.get("pay_total") or 0)
        else:
            total = "Diproses"
        lines.append("\n%s\n%s - %s akun\n%s\n%s | %s\n%s" % (
            o.get("order_id"), o.get("product_name"), o.get("quantity"),
            status, buyer, when, total))
    send_message(chat_id, "\n".join(lines))


# ---------------- Settings (pengaturan pembeli) ----------------

def show_settings(chat_id, message=None):
    """Layar Settings ala supplier: Workspace, Domain, Password."""
    prefs = get_prefs(chat_id)
    ws = prefs.get("workspace") or "regular_1d"
    ws_label = "Regular (1/3/7 Hari)" if ws == "regular_1d" else "YouTube B (35 Hari)"
    domain = prefs.get("domain") or "otomatis"
    pw = "Sudah diset" if prefs.get("password") else "Acak"
    text = ("✦ Pengaturan Akun\n"
            "Pilih Workspace untuk mengatur domain dan password sesuai paket yang akan dipesan.\n"
            "◈ Workspace aktif: %s\n"
            "✦ Pilih workspace dulu, lalu set domain & password" % ws_label)
    rows = [
        [("✓ ◈ Regular" if ws == "regular_1d" else "◈ Regular", "ws:regular_1d",
          "success" if ws == "regular_1d" else "primary"),
         ("✓ ◈ YT B" if ws == "youtube_b_35d" else "◈ YT B", "ws:youtube_b_35d",
          "success" if ws == "youtube_b_35d" else "primary")],
        [("◈ Domain: %s" % (domain if domain != "otomatis" else "Otomatis"), "set_domain", "primary")],
        [("◈ Password: %s" % pw, "set_pass", "primary")],
        # Akun Saya + Bahasa/Language pindah dari beranda ke sini,
        # paling bawah sebelum Kembali (Sendy 17 Des 2026).
        [(t(chat_id, "menu_account"), "account", "primary"),
         (t(chat_id, "menu_language"), "language", "primary")],
        [("« Kembali", "menu", "primary")],
    ]
    kb = inline_keyboard(rows)
    edit_nav(chat_id, message, text, kb)


def show_set_domain(chat_id, message=None):
    prefs = get_prefs(chat_id)
    cur = prefs.get("domain") or "otomatis"
    data = get_domains()
    domains = data.get("by_product", {}).get("regular_1d") or data.get("domains") or []
    text = ("🌐 Pilih Domain\n"
            "\n"
            "Domain dipakai untuk akun GSuite yang dibuat. Kalau pilih\n"
            "Otomatis, supplier yang pilihkan domainnya.\n"
            "\n"
            "Domain saat ini: %s" % (
                cur if cur != "otomatis" else "Otomatis"))
    rows = [[("✓ Otomatis" if cur == "otomatis" else "Otomatis", "dom:otomatis",
             "success" if cur == "otomatis" else "primary")]]
    for d in domains[:12]:
        label = ("✓ " if d == cur else "") + "@" + d
        rows.append([(label, "dom:" + d,
                      "success" if d == cur else "primary")])
    if not domains:
        text += "\n\nDaftar domain tidak bisa dimuat, hanya Otomatis yang bisa dipakai."
    rows.append([("« Kembali", "settings", "primary")])
    edit_nav(chat_id, message, text, reply_markup=inline_keyboard(rows))


def show_set_pass(chat_id, message=None):
    prefs = get_prefs(chat_id)
    text = ("🔐 Set Password\n"
            "\n"
            "Password dipakai untuk akun yang dibuat.\n"
            "Saat ini: %s\n"
            "\n"
            "Ketik password baru di chat ini (minimal 8 karakter, tanpa spasi).\n"
            "Atau tekan Acak supaya password dibuat acak oleh supplier." % (
                "Sudah diset" if prefs.get("password") else "Acak"))
    rows = [
        [("🎲 Acak", "pass:acak", "primary")],
        [("« Kembali", "settings", "primary")],
    ]
    edit_nav(chat_id, message, text, reply_markup=inline_keyboard(rows))
    set_state(chat_id, input_state="password")


# ---------------- Alur order ----------------

# Banner layar Order (Sendy 5 Des 2026, push GXP): banner v2 gaya
# sendiri (bg abu muda, lingkaran navy + paper plane putih, teks hitam
# tebal "PILIH PRODUK", file order_banner.jpg). PENTING: kalau file
# banner diganti, hapus entri "order_banner.jpg" di photo_file_ids.json
# di VPS, kalau tidak Telegram tetap menampilkan foto lama.
ORDER_BANNER_FILE = "order_banner.jpg"
# Message Effect confetti (Bot API 7.4+): dites live 5 Des 2026 —
# 5046509860389126442 JALAN (5066970843586925436 = EFFECT_ID_INVALID).
ORDER_BANNER_EFFECT_ID = "5046509860389126442"


def _order_menu_keyboard(products, chat_id=None):
    """Keyboard layar Order (dipakai show_order_menu dan
    show_order_menu_with_banner supaya label/warna satu sumber).
    Hanya GSuite Regular hijau, Special biru biasa supaya pembeli
    terdorong ke Regular (Sendy 22 Des 2026 04:04 WIB); Gacha di
    bawah Special; semua tombol tanda ◇ tanpa emoji. Hotmail di bawah
    minimum order (200) tampil "❌ Habis" biru — BUKAN hijau dengan
    angka stok (Sendy 5 Des 2026: layar Order harus pakai aturan
    bisa-dibeli yang sama dengan /start)."""
    hot = find_product(products, "hotmail")
    hot_stock = hot.get("stock") if hot else 0
    if hot and hot_stock >= MIN_HOTMAIL_QTY:
        hot_label = "◇ HOTMAIL/OUTLOOK (stok %s)" % fmt_n(hot_stock)
    else:
        hot_label = "◇ HOTMAIL/OUTLOOK (Habis)"
    return inline_keyboard([
        [("◇ GSuite Regular (Paling Laris) 🔥", "order_gsuite", "success")],
        [(hot_label, "order_hotmail", "primary")],
        [("◇ GSUITE SPECIAL (SUPPORT PAYMENT)", "order_gxp", "primary")],
        [("◇ GSuite Gacha 0,5-10 Hari — %s/akun"
          % rp(tier_sell_price(GACHA_PRODUCT_ID)), "order_gacha", "primary")],
        # Pre-Order + Langganan pindah dari beranda ke menu Order,
        # paling bawah, Langganan terakhir sebelum Kembali
        # (Sendy 17 Des 2026, preview disetujui).
        [(t(chat_id, "menu_preorder"), "preorder_list", "primary")],
        [(t(chat_id, "menu_subscription"), "sub:list", "primary")],
        [("« Kembali", "menu", "primary")],
    ])


def show_order_menu(chat_id, message=None):
    """Layar Order ala supplier UI baru: pilih produk GSuite / Hotmail.
    YouTube B tidak ada di menu ini (supplier juga tidak menampilkannya);
    YTB dipesan lewat workspace di Settings (durasi 35 hari).
    Perapihan beranda (Sendy 7 Des 2026 22:00 WIB): daftar harga
    lengkap tampil di sini (pindahan dari /start)."""
    products = get_products(force=False)
    text = "◈ Order\n\n" + "\n".join(order_price_lines(chat_id))
    edit_nav(chat_id, message, text,
             reply_markup=_order_menu_keyboard(products, chat_id), parse_mode="HTML")


def show_order_menu_with_banner(chat_id, message=None):
    """Layar Order dengan banner + efek confetti (Sendy 5 Des 2026,
    push GXP): hapus pesan menu lama, lalu kirim foto banner FRESH
    (order_banner.jpg) dengan message_effect_id confetti. Efek hanya
    berlaku di pesan BARU, bukan edit — makanya pesan lama dihapus
    dulu dan banner dikirim sebagai pesan baru. Kalau kirim banner
    gagal (file hilang / efek bermasalah), jatuh ke layar Order teks
    biasa supaya pembeli tidak terjebak."""
    if message and message.get("message_id"):
        delete_message(chat_id, message["message_id"])
    products = get_products(force=False)
    path = os.path.join(BASE_DIR, ORDER_BANNER_FILE)
    if os.path.isfile(path):
        # Caption banner memuat daftar harga lengkap (pindahan dari
        # /start, Sendy 7 Des 2026 22:00 WIB) supaya harga terlihat
        # di layar Order yang ber-banner ini.
        caption = "◈ Order\n\n" + "\n".join(order_price_lines(chat_id))
        res = send_photo_cached(chat_id, path, caption=caption,
                                reply_markup=_order_menu_keyboard(products, chat_id),
                                message_effect_id=ORDER_BANNER_EFFECT_ID,
                                parse_mode="HTML")
        if res.get("ok"):
            return res
        log("banner layar Order gagal (%s), fallback teks" % res.get("description"))
    show_order_menu(chat_id)
    return {"ok": False, "description": "fallback teks"}


def show_preorder_list(chat_id, message=None):
    """Daftar Pre-Order (Sendy, 6 Des 2026): satu tempat untuk semua
    produk yang bisa di-pre-order — Regular 1/3/7 Hari (PO antrean
    bot) + GSuite X Payment GPY (pre-order manual supplier).
    Perilaku (klarifikasi Sendy 6 Des 2026 01:30 WIB):
    - Regular DUA mode: stok ada = beli LANGSUNG seperti biasa (tombol
      "Beli", masuk layar order normal); stok habis = Pre-Order
      (tombol "Pre-Order", layar order menampilkan tombol Pre-Order).
    - GXP SELALU pre-order only: tidak pernah ada mode beli langsung,
      menekannya masuk alur order GXP yang sudah berjalan (order_gxp).
    Produk dijeda/maintenance tampil tanpa tombol."""
    products = get_products(force=False)
    balance = _available_reseller_balance()
    lines = ["⏳ Pre-Order",
             "",
             "Pesan dulu, akun dikirim begitu stok kembali. Uang kembali penuh ke dompet kalau kamu batalkan.",
             "",
             # Perjelas (Sendy, 6 Des 2026 02:48 WIB): Pre-Order bukan
             # cuma 1 Hari — berlaku untuk SEMUA durasi (1, 3, 7 Hari)
             # yang sedang habis. Yang masih ada stok tetap beli langsung.
             "Pre-Order berlaku untuk semua durasi (1, 3, dan 7 Hari) yang sedang habis. Yang masih ada stok bisa dibeli langsung.",
             ""]
    rows = []
    for pid, dur, label in (("regular_1d", "1", "Regular 1 Hari"),
                            ("regular_3d", "3", "Regular 3 Hari"),
                            ("regular_7d", "7", "Regular 7 Hari")):
        p = find_product(products, pid) if products else None
        if not p or not p.get("available"):
            lines.append("◈ %s: ⏸ Maintenance" % label)
            continue
        if is_paused(pid):
            lines.append("◈ %s: ⏸ Dijeda" % label)
            continue
        st = effective_stock(p, balance)
        if st >= MIN_GSUITE_QTY:
            # Pre-Order juga tertulis di baris yang masih ada stok
            # (Sendy, 6 Des 2026 02:55 WIB): pembeli harus lihat
            # "Pre-Order" di SEMUA durasi Regular, bukan cuma yang habis.
            lines.append("◈ %s: <b>%s</b> ✅ — bisa dibeli langsung / Pre-Order" % (label, fmt_n(st)))
            # Tombolnya juga (Sendy, 6 Des 2026 03:20-03:21 WIB): dia
            # maksud tombol 3 & 7 Hari bertuliskan "Pre-Order", BUKAN
            # "Beli" — di daftar Pre-Order semua tombol Regular
            # bertuliskan Pre-Order. Bukan "Beli / Pre-Order".
            rows.append([("◈ %s • Pre-Order" % label, "po_list:%s" % dur, "primary")])
        else:
            lines.append("◈ %s: ❌ Habis — Pre-Order" % label)
            rows.append([("◈ %s • Pre-Order" % label, "po_list:%s" % dur, "primary")])
    gxp = find_product(products, "gxp_gpy") if products else None
    if gxp and gxp.get("available") and not is_paused("gxp_gpy"):
        lines.append("◈ 💳 GSuite Special (Support Payment): Pre-Order only — akun dikirim admin supplier begitu siap")
        rows.append([("◈ 💳 GSuite Special • Pre-Order", "order_gxp", "success")])
    elif gxp and is_paused("gxp_gpy"):
        lines.append("◈ 💳 GSuite Special (Support Payment): ⏸ Dijeda")
    elif gxp:
        lines.append("◈ 💳 GSuite Special (Support Payment): ⏸ Maintenance")
    # Layar Antrian Pre-Order (Sendy, 6 Des 2026 02:00 WIB): pintu
    # masuk untuk melihat jumlah + detail antrean PO.
    rows.append([("⏳ Antri Pre-Order", "po_queue", "primary")])
    rows.append([("« Kembali", "menu", "primary")])
    edit_nav(chat_id, message, "\n".join(lines),
             reply_markup=inline_keyboard(rows), parse_mode="HTML")


def _po_queue_counts():
    """Jumlah antrean PO live per kategori (Sendy, 6 Des 2026 02:00
    WIB): Regular = preorder_waiting + po_regular; GXP = GXP
    preorder_waiting. Dihitung live dari orders.json saat layar
    dibuka, bukan angka tetap. Balik (n_regular, n_gxp)."""
    n_reg = 0
    n_gxp = 0
    try:
        for o in load_orders():
            if o.get("status") != "preorder_waiting":
                continue
            if o.get("po_regular"):
                n_reg += 1
            elif o.get("product") == "gxp_gpy":
                n_gxp += 1
    except Exception:
        pass
    return n_reg, n_gxp


def _po_wait_text(created_at):
    """Lama menunggu sejak created_at, dibaca manusia ('baru saja',
    '45 mnt', '2 jam 15 mnt', '1 hari 3 jam')."""
    try:
        secs = max(0, int(time.time()) - int(created_at or 0))
    except Exception:
        return "-"
    if secs < 60:
        return "baru saja"
    mins = secs // 60
    if mins < 60:
        return "%s mnt" % mins
    hours = mins // 60
    if hours < 24:
        rem = mins % 60
        return "%s jam %s mnt" % (hours, rem) if rem else "%s jam" % hours
    days = hours // 24
    rem_h = hours % 24
    return "%s hari %s jam" % (days, rem_h) if rem_h else "%s hari" % days


def _po_gxp_position(order):
    """Posisi FIFO order GXP di antrean preorder_waiting GXP (urut
    created_at, lalu order_id). Balik (posisi, total)."""
    waiting = [o for o in load_orders()
               if o.get("status") == "preorder_waiting"
               and o.get("product") == "gxp_gpy"
               and not o.get("po_regular")]
    waiting.sort(key=lambda x: (x.get("created_at") or 0,
                                x.get("order_id") or ""))
    total = len(waiting)
    for i, o in enumerate(waiting, 1):
        if o.get("order_id") == order.get("order_id"):
            return i, total
    return total + 1, total + 1


def show_po_queue(chat_id, message=None):
    """Layar Antrian Pre-Order (Sendy, 6 Des 2026 02:00 WIB, meniru
    layar MM 'ANTRIAN PRE-ORDER'): jumlah antrean LIVE per kategori
    + tombol cek tiap antrean. Angka dihitung live dari orders.json
    saat layar dibuka (angka 7/0 di preview hanya contoh). Tombol
    Kembali balik ke menu Daftar Pre-Order."""
    n_reg, n_gxp = _po_queue_counts()
    lines = ["ANTRIAN PO",
             "PO GSuite: %s antrian" % n_reg,
             "PO GSuite X Pay: %s antrian" % n_gxp,
             "",
             "Pilih antrian yang mau dicek"]
    rows = [
        [("⏳ Antrian PO GSuite (%s)" % n_reg, "po_queue:regular", "primary")],
        [("⏳ Antrian PO GSuite X Pay (%s)" % n_gxp, "po_queue:gxp", "primary")],
        [("<< Kembali", "preorder_list", "primary")],
    ]
    edit_nav(chat_id, message, "\n".join(lines),
             reply_markup=inline_keyboard(rows), parse_mode="HTML")


def show_po_queue_detail(chat_id, category, message=None):
    """Detail antrean satu kategori (Sendy, 6 Des 2026 02:00 WIB).
    category: 'regular' (PO Regular) atau 'gxp' (PO GXP).
    PRIVASI: pembeli hanya melihat PO MILIKNYA SENDIRI (tanpa nama/
    ID/jumlah orang lain). Admin (Sendy) melihat SEMUA PO menunggu
    di kategori itu (pembeli sebagai tautan tg://user). Urutan FIFO
    per produk+tipe (Regular) / per produk (GXP). Kalau panjang,
    dipecah per ~3500 karakter (pola yang sama seperti daftar
    dompet admin)."""
    is_admin = (chat_id == ADMIN_CHAT_ID)
    if category == "regular":
        title = "Antri PO GSuite"
        waiting = [o for o in load_orders()
                   if o.get("status") == "preorder_waiting"
                   and o.get("po_regular")]
    else:
        title = "Antri PO GSuite X Pay"
        waiting = [o for o in load_orders()
                   if o.get("status") == "preorder_waiting"
                   and o.get("product") == "gxp_gpy"
                   and not o.get("po_regular")]
    waiting.sort(key=lambda x: (x.get("created_at") or 0,
                                x.get("order_id") or ""))
    if not is_admin:
        waiting = [o for o in waiting
                   if o.get("buyer_chat_id") == chat_id]
    if not waiting:
        if is_admin:
            text = "%s\n\nTidak ada antrian di sini." % title
        else:
            text = ("%s\n\nKamu tidak punya antrian di sini." % title)
        rows = []
        if not is_admin:
            rows.append([("⏳ Pre-Order", "preorder_list", "primary")])
        rows.append([("<< Kembali", "po_queue", "primary")])
        edit_nav(chat_id, message, text,
                 reply_markup=inline_keyboard(rows), parse_mode="HTML")
        return
    # Satu blok per PO: produk/jumlah + posisi FIFO + lama menunggu.
    blocks = []
    for o in waiting:
        if category == "regular":
            pos, total = po_regular_queue_position(o)
            label = _po_product_label(o)
        else:
            pos, total = _po_gxp_position(o)
            label = "%s - %s akun" % (
                o.get("product_name") or "GSuite Special (Support Payment)",
                o.get("quantity") or 0)
        wait = _po_wait_text(o.get("created_at"))
        if is_admin:
            buyer = o.get("buyer_username")
            if buyer:
                buyer_link = "<a href=\"tg://user?id=%s\">@%s</a>" % (
                    o.get("buyer_chat_id"), buyer)
            else:
                buyer_link = "<a href=\"tg://user?id=%s\">chat %s</a>" % (
                    o.get("buyer_chat_id"), o.get("buyer_chat_id"))
            blocks.append("%s\n%s • Antrian ke-%s dari %s • menunggu %s" % (
                buyer_link, label, pos, total, wait))
        else:
            blocks.append("◈ %s\nAntrian ke-%s dari %s • menunggu %s" % (
                label, pos, total, wait))
    head = "%s (%s antrian)" % (title, len(waiting))
    # Pecah jadi beberapa pesan supaya tidak melebihi batas Telegram
    # (pola daftar dompet admin); tombol Kembali di pesan terakhir.
    msgs = []
    cur = head
    for blk in blocks:
        if len(cur) + 2 + len(blk) > 3500 and cur != head:
            msgs.append(cur)
            cur = head + "\n\n" + blk
        else:
            cur = cur + "\n\n" + blk
    if cur:
        msgs.append(cur)
    back_kb = inline_keyboard([[("<< Kembali", "po_queue", "primary")]])
    for idx, m in enumerate(msgs):
        if idx == 0:
            edit_nav(chat_id, message, m,
                     reply_markup=back_kb if len(msgs) == 1 else None,
                     parse_mode="HTML")
        elif idx == len(msgs) - 1:
            send_message(chat_id, m, reply_markup=back_kb,
                         parse_mode="HTML")
        else:
            send_message(chat_id, m, parse_mode="HTML")


DUR_TO_PRODUCT = {"1": "regular_1d", "3": "regular_3d",
                  "7": "regular_7d", "35": "youtube_b_35d"}

# Payload /start dari tombol Pesan di website Sendy Store (3 Des 2026):
# t.me/Bahangarapan_bot?start=web_1d dst. langsung masuk layar order
# produk itu, tanpa lewat menu sambutan. Payload tidak dikenal -> menu biasa.
WEB_START_TO_DUR = {"web_1d": "1", "web_3d": "3", "web_7d": "7"}


# ---------------- Pre-Order Regular (Sendy, 6 Des 2026) ----------------
# Antrean PO di bot sendiri (API MM tidak punya PO Regular — hanya
# gxp_gpy yang punya flag pre_order; POST /orders Regular sinkron,
# stok habis = 409 out_of_stock, saldo tidak terpotong). Pembeli bayar
# dulu saat stok habis, bot buatkan akun begitu stok kembali (sapuan
# tiap 60 detik, FIFO per produk+tipe). Dipakai ulang: status
# preorder_waiting + mesin fulfill biasa (_queue_fulfill).
# GXP TIDAK disentuh: push/upsell GXP (STOCK_EMPTY_GXP_LINE/BUTTON,
# tombol GXP di /start dan layar Order, harga dinamis, alur GXP) tetap
# seperti semula — PO Regular hanya tambahan di sampingnya.
PO_REGULAR_PRODUCTS = ("regular_1d", "regular_3d", "regular_7d")
PO_MENU_SUFFIX = " (bisa Pre-Order)"
# Teks persis dari draf desain yang disetujui Sendy (bagian 5).
PO_SUMMARY_WARN = (
    "⚠️ Stok %s saat ini habis, kurang dari %s akun.\n"
    "Pre-Order: bayar dulu, akun dikirim begitu stok kembali.\n"
    "Uang kembali penuh ke dompet kalau kamu batalkan.")
PO_SUMMARY_NOTE = (
    "Pre-Order: bayar dulu, akun dikirim begitu stok kembali.\n"
    "Uang kembali penuh ke dompet kalau kamu batalkan.")


def _po_product_label(order):
    """'Regular 7 Hari - 50 akun (Random)' untuk pesan PO."""
    return "%s - %s akun (%s)" % (
        order.get("product_name") or "GSuite",
        order.get("quantity") or 0,
        _tipe_label_name(order.get("tipe")))


def _po_paid_amount(order):
    """Jumlah yang dibayar pembeli untuk order PO (dipakai pesan antrean
    + batal): saldo yang dipotong kalau bayar pakai saldo, kalau tidak
    yang dibayar QRIS (karuhun_amount, termasuk kode unik) atau
    manual_total."""
    if order.get("paid_via_balance"):
        return int(order.get("balance_paid") or order.get("manual_total") or 0)
    # Audit mendalam kedua 7 Des 2026, S4: utamakan nominal token
    # yang benar-benar dibayar (karuhun_paid_amount, token QRIS lama
    # hasil regen) — ini varian F8 yang terlewat di jalur batal PO.
    return int(order.get("karuhun_paid_amount")
               or order.get("karuhun_amount") or order.get("manual_total") or 0)


def _po_ahead_pids(orders=None):
    """Produk Regular yang masih punya PO berbayar belum terpenuhi,
    termasuk yang sudah diklaim sapuan (awaiting_admin/placing_order).
    Prioritas PO tidak hilang hanya karena statusnya berubah."""
    return {o.get("product") for o in (orders if orders is not None
                                       else load_orders())
            if isinstance(o, dict)
            and o.get("po_regular") and not o.get("wallet_credited")
            and o.get("status") in ("preorder_waiting", "awaiting_admin",
                                    "placing_order")}


def _po_broadcast_blocking_pids(orders=None):
    """Produk yang antrean PO-nya menahan broadcast stok ready.

    PO domain terkunci yang domainnya terbukti kering (cap segar di
    bawah jumlah order) tidak bisa memakai stok umum yang diumumkan,
    jadi tidak menahan broadcast selamanya (anomali 15 Des 2026:
    3 PO priceinuk/kutleas menahan kabar ready padahal stok umum
    ribuan). PO domain otomatis dan PO yang sudah diklaim sapuan
    tetap menahan, prioritas stoknya tidak berubah."""
    blocking = set()
    for o in (orders if orders is not None else load_orders()):
        if not isinstance(o, dict):
            continue
        if not (o.get("po_regular") and not o.get("wallet_credited")
                and o.get("status") in ("preorder_waiting",
                                        "awaiting_admin",
                                        "placing_order")):
            continue
        if (o.get("status") == "preorder_waiting"
                and _domain_cap_blocks(o.get("product"),
                                       o.get("domain") or "otomatis",
                                       o.get("quantity") or 0)):
            continue
        blocking.add(o.get("product"))
    return blocking


def po_committed_modal(exclude_order_id=None, before_created_at=None,
                       orders=None):
    """Total modal (Rp) semua PO Regular yang menunggu (status
    preorder_waiting + po_regular). Cadangan modal PO (Sendy, 6 Des
    2026): saldo reseller yang bebas dipakai order baru = saldo live
    - cadangan ini, supaya saldo yang dibutuhkan PO yang sudah dibayar
    tidak dipakai order biasa yang masuk belakangan. exclude_order_id:
    jangan hitung order ini. before_created_at: hanya hitung PO yang
    dibuat SEBELUM waktu itu — order biasa hanya kalah prioritas dari
    PO yang dibayar lebih dulu darinya, bukan dari PO yang datang
    belakangan.
    Audit mendalam kedua 7 Des 2026, #1: cadangan diperluas ke
    order yang SUDAH dibayar tapi belum dipenuhi (awaiting_admin /
    placing_order + auto_paid — uangnya sudah masuk, modalnya pasti
    terpakai) dan ke order yang QRIS-nya sudah dibuat tapi belum
    dibayar (awaiting_karuhun / awaiting_ipaymu — reservasi modal
    sampai QRIS kedaluwarsa, TTL 900 detik + grace). Sebelumnya
    hanya PO yang dihitung, jadi dua pembeli bisa membayar untuk
    stok/saldo terakhir yang sama dan yang kedua gagal lalu jadi
    PO/kredit. awaiting_admin TANPA auto_paid tidak dihitung: itu
    QRIS Manual yang buktinya belum dikonfirmasi admin (uang belum
    tentu masuk).
    orders: daftar order eksplisit (mis. orders fresh VPS yang dibaca
    giveaway dari VM, orders lokalnya basi); None = load_orders()."""
    total = 0
    _now = int(time.time())
    # Perawatan 20 Des 2026 (skenario c): dulu satu modal_total korup
    # ("abc") melempar ValueError dan except di luar mengembalikan 0 —
    # SELURUH cadangan PO hilang, saldo yang sudah dibayar pembeli PO
    # bisa dipakai order baru. Sekarang per order: modal_total korup/
    # hilang jatuh ke qty x modal katalog, order korup lain dilewati
    # tanpa meng-nol-kan sisanya.
    for o in (orders if orders is not None else load_orders()):
        try:
            if not isinstance(o, dict):
                continue
            if exclude_order_id and o.get("order_id") == exclude_order_id:
                continue
            _modal = _safe_int(o.get("modal_total"), 0)
            if _modal <= 0:
                _modal = ((MODAL_PER_ACCOUNT.get(o.get("product")) or 0)
                          * max(0, _safe_int(o.get("quantity"), 0)))
            if not _modal:
                continue
            _created = _safe_int(o.get("created_at"), 0)
            _st = o.get("status")
            if _st == "preorder_waiting" and o.get("po_regular"):
                if (before_created_at is not None
                        and _created >= before_created_at):
                    continue
                total += _modal
            elif _st in ("awaiting_admin", "placing_order") and o.get("auto_paid"):
                if (before_created_at is not None
                        and _created >= before_created_at
                        and not o.get("po_regular")):
                    continue
                total += _modal
            elif _st in ("awaiting_karuhun", "awaiting_ipaymu"):
                # QRIS belum dibayar tidak mengalahkan PO berbayar
                # yang lebih dulu (audit 14 Des 2026).
                if (before_created_at is not None
                        and _created >= before_created_at):
                    continue
                _exp = (_safe_int(o.get("karuhun_expires_at_server"), 0)
                        or _safe_int(o.get("ipaymu_expired_at"), 0)
                        or (_created + KARUHUN_QRIS_TTL))
                if _now <= _exp + PAYMENT_GRACE_SECONDS:
                    total += _modal
        except Exception:
            continue
    return total


def _available_reseller_balance():
    """Saldo reseller yang bebas dipakai order baru: snapshot - cadangan
    modal PO. None kalau snapshot belum diketahui (pemanggil pakai stok
    MM apa adanya, seperti biasa)."""
    bal = load_balance_snapshot()
    if bal is None:
        return None
    return max(0, int(bal) - po_committed_modal())


def po_regular_queue_position(order):
    """(posisi, total) antrean PO Regular untuk produk+tipe order ini,
    FIFO dari yang paling awal (created_at, lalu order_id)."""
    try:
        same = [o for o in load_orders()
                if isinstance(o, dict)
                and o.get("status") == "preorder_waiting" and o.get("po_regular")
                and o.get("product") == order.get("product")
                and (o.get("tipe") or "urut") == (order.get("tipe") or "urut")]
        same.sort(key=lambda o: (_safe_int(o.get("created_at"), 0),
                                 str(o.get("order_id") or "")))
        for i, o in enumerate(same, 1):
            if o.get("order_id") == order.get("order_id"):
                return i, len(same)
    except Exception:
        pass
    return 1, 1


def _set_po_regular_waiting(order):
    """Tandai order PO Regular yang sudah dibayar dan masuk antrean:
    status preorder_waiting + po_regular=True, kirim pesan antrean ke
    pembeli (dengan tombol batalkan) + kabari admin. Idempoten: kalau
    order sudah preorder_waiting, jangan kirim pesan dua kali. Balik
    True kalau order sekarang di antrean."""
    fresh = find_order(load_orders(), order.get("order_id"))
    if not fresh:
        return False
    if fresh.get("status") == "preorder_waiting" and fresh.get("po_regular"):
        return True
    if fresh.get("status") not in ("awaiting_payment_choice", "awaiting_admin",
                                   "awaiting_ipaymu", "awaiting_karuhun",
                                   "awaiting_2328"):
        return False
    fresh["status"] = "preorder_waiting"
    fresh["po_regular"] = True
    fresh["preorder_since"] = int(time.time())
    fresh["api_error"] = ""
    save_one_order(fresh)
    pos, total = po_regular_queue_position(fresh)
    label = _po_product_label(fresh)
    send_message(fresh["buyer_chat_id"],
                 "⏳ Pre-Order Diterima\n"
                 "\n"
                 "ID Pesanan: %s\n"
                 "Produk: %s\n"
                 "Total dibayar: %s\n"
                 "\n"
                 "Posisi antrean: %s dari %s untuk produk ini.\n"
                 "Bot mengecek stok setiap beberapa menit. Begitu stok kembali,\n"
                 "akun langsung dibuat dan dikirim ke sini.\n"
                 "\n"
                 "Kalau tidak mau menunggu, kamu bisa batalkan dan uang kembali\n"
                 "penuh ke dompet." % (
                     fresh["order_id"], label, rp(_po_paid_amount(fresh)),
                     pos, total),
                 reply_markup=inline_keyboard([
                     [("❌ Batalkan Pre-Order",
                       "po_cancel:%s" % fresh["order_id"], "danger")],
                     [("⏳ Antri Pre-Order", "po_queue", "primary")],
                 ]))
    if ADMIN_CHAT_ID:
        send_message(ADMIN_CHAT_ID,
                     "⏳ Order %s PRE-ORDER (%s, trx belum dibuat): menunggu stok kembali.\n"
                     "Bot pantau otomatis, posisi antrean %s dari %s." % (
                         fresh["order_id"], label, pos, total))
    return True


def _convert_paid_to_po(order):
    """Ubah order yang SUDAH DIBAYAR jadi Pre-Order Regular karena
    gagal di MM dengan out_of_stock (Pengaman Maintenance, Sendy
    6 Des 2026 01:57 WIB): uang pembeli TIDAK dikredit ke dompet —
    tetap dipegang untuk antrean, sapuan 60 detik yang sama akan
    buatkan order MM begitu stok ready, akun langsung dikirim.
    Kirim SATU pesan ke pembeli (teks konversi persis desain +
    detail antrean + tombol Batalkan Pre-Order + tombol Antri
    Pre-Order) + kabari admin. HANYA untuk out_of_stock; gagal
    terminal lain tetap dikredit (aturan tanpa-retry). Balik True
    kalau order sekarang di antrean."""
    fresh = find_order(load_orders(), order.get("order_id"))
    if not fresh:
        return False
    if fresh.get("status") == "preorder_waiting" and fresh.get("po_regular"):
        return True
    if fresh.get("status") in ("done", "refunded", "cancelled",
                               "delivery_failed"):
        return False
    fresh["status"] = "preorder_waiting"
    fresh["po_regular"] = True
    fresh["is_po"] = True
    # PO dari Otomatis tetap fleksibel (Sendy, 6 Des 2026 03:08 WIB):
    # sapuan kirim tipe mana dulu yang ready, bukan stuck di tipe
    # yang barusan gagal di supplier.
    if fresh.get("tipe_selected") == "otomatis":
        fresh["tipe"] = "otomatis"
    fresh["trx_id"] = None
    # Percobaan create sebelumnya sudah ditolak terminal karena stok;
    # kunci yang sama bisa mengembalikan penolakan lama selamanya.
    _rotate_mm_idempotency_key(fresh, "convert_paid_to_po")
    fresh["preorder_since"] = int(time.time())
    fresh["api_error"] = ""
    save_one_order(fresh)
    pos, total = po_regular_queue_position(fresh)
    label = _po_product_label(fresh)
    send_message(fresh["buyer_chat_id"],
                 "Stok sedang habis, pesananmu otomatis jadi Pre-Order. "
                 "Begitu stok ready, akun langsung dikirim. Batalkan kapan "
                 "saja, uang kembali penuh ke dompet.\n"
                 "\n"
                 "ID Pesanan: %s\n"
                 "Produk: %s\n"
                 "Total dibayar: %s\n"
                 "\n"
                 "Posisi antrean: %s dari %s untuk produk ini." % (
                     fresh["order_id"], label, rp(_po_paid_amount(fresh)),
                     pos, total),
                 reply_markup=inline_keyboard([
                     [("❌ Batalkan Pre-Order",
                       "po_cancel:%s" % fresh["order_id"], "danger")],
                     [("⏳ Antri Pre-Order", "po_queue", "primary")],
                 ]))
    if ADMIN_CHAT_ID:
        send_message(ADMIN_CHAT_ID,
                     "⏳ Order %s OTOMATIS JADI PRE-ORDER (%s): gagal di supplier karena stok habis, uang pembeli tetap dipegang untuk antrean.\n"
                     "Bot pantau otomatis, posisi antrean %s dari %s." % (
                         fresh["order_id"], label, pos, total))
    return True


def _maybe_offer_domain_switch(order, code="", msg=""):
    """Tawarkan pindah domain ke pembeli yang PO-nya macet karena
    domain pilihannya kering (Sendy, 7 Des 2026 12:24 WIB: "Coba chat
    via bot arahkan pembeli untuk beli domain lain. Jika mau makan
    syukurlah. Tapi jika tetep ngotot gapapa.").
    Dikirim SATU kali per order, hanya kalau error supplier menyebut
    domain yang dikunci pembeli itu. Pembeli yang memilih Otomatis
    langsung dilayani sapuan berikutnya; yang memilih tetap tunggu
    tidak ditawari lagi (flag domain_offer_declined). Balik True kalau
    tawaran terkirim."""
    order_id = order.get("order_id")
    if not order_id:
        return False
    fresh = find_order(load_orders(), order_id)
    if not fresh or fresh.get("status") != "preorder_waiting" \
            or not fresh.get("po_regular"):
        return False
    if fresh.get("domain_offer_sent") or fresh.get("domain_offer_declined"):
        return False
    domain = fresh.get("domain")
    if not domain or domain in ("", "otomatis"):
        return False
    _err = "%s %s" % (code or "", msg or fresh.get("api_error") or "")
    dom = _mm_shortage_domain(_err)
    if not dom and "domain tidak tersedia" in _err.lower():
        # Pesan supplier tidak menyebut nama domain, domain kering
        # adalah domain spesifik yang dikunci order ini.
        dom = str(domain).lower()
    if not dom or dom.lower() != str(domain).lower():
        return False
    n = _parse_available_count(_err)
    qty = fresh.get("quantity") or 0
    _tersedia = (" (tersedia %s di sana)" % n) if n is not None else ""
    send_message(
        fresh["buyer_chat_id"],
        "Domain %s yang kamu pilih sedang habis untuk pesanan %s akun "
        "ini%s. Biar akun cepat dikirim, mau pindah ke Otomatis? Bot "
        "pilihkan domain lain yang stoknya cukup. Kalau tetap mau "
        "%s, pesananmu tetap antre sampai domain itu restock." % (
            domain, qty, _tersedia, domain),
        reply_markup=inline_keyboard([
            [("🔄 Ganti ke Otomatis",
              "po_domain:auto:%s" % order_id, "success")],
            [("⏳ Tetap tunggu %s" % domain,
              "po_domain:keep:%s" % order_id, "primary")],
        ]))
    fresh["domain_offer_sent"] = True
    fresh["domain_offer_at"] = int(time.time())
    fresh["domain_offer_auto_ready"] = True
    save_one_order(fresh)
    log("tawaran pindah domain dikirim ke pembeli order %s (domain %s)"
        % (order_id, domain))
    return True


def _po_back_to_waiting(order, reason=""):
    """Kembalikan order PO ke antrean (preorder_waiting) setelah upaya
    fulfill gagal karena stok/saldo — JANGAN dikredit (uang pembeli
    tetap menunggu giliran, sama seperti aturan GXP: tidak pernah
    kredit selagi masih processing). Balik True kalau order sekarang
    di antrean."""
    fresh = find_order(load_orders(), order.get("order_id"))
    if not fresh:
        return False
    if fresh.get("status") == "preorder_waiting":
        return True
    fresh["status"] = "preorder_waiting"
    fresh["api_error"] = str(reason)[:200] if reason else ""
    save_one_order(fresh)
    return True


def _po_alert_balance_once(order):
    """Kabari admin SEKALI kalau PO sudah giliran tapi saldo reseller
    kurang (draf desain bagian 5). Flag po_balance_warned di order
    menjaga supaya tidak spam tiap sapuan; dibersihkan saat PO
    berhasil diantrekan ke fulfill."""
    fresh = find_order(load_orders(), order.get("order_id"))
    if not fresh or fresh.get("po_balance_warned"):
        return False
    fresh["po_balance_warned"] = True
    save_one_order(fresh)
    if ADMIN_CHAT_ID:
        send_message(ADMIN_CHAT_ID,
                     "PO %s sudah giliran tapi saldo reseller kurang. "
                     "PO tetap menunggu, topup dulu supaya bisa dibuatkan." % (
                         order.get("order_id")))
    return True


def _send_po_done_opener(order):
    """Pesan pembuka 'Pre-order kamu sudah jadi!' (draf desain bagian
    5) — dikirim SEBELUM daftar akun standar, saat PO terpenuhi."""
    send_message(order["buyer_chat_id"],
                 "✅ Pre-order kamu sudah jadi!\n"
                 "\n"
                 "ID Pesanan: %s\n"
                 "Produk: %s\n"
                 "\n"
                 "Akun kamu:" % (
                     order.get("order_id"), _po_product_label(order)))


def gsuite_summary_text(chat_id, qty, dur, tipe, po_mode=False,
                        tipe_label=None, tipe_switch_line=None,
                        show_otomatis_note=False):
    """Teks ringkasan pesanan GSuite ala supplier. Total dihitung live
    (jumlah x harga jual). Domain Otomatis, Password acak otomatis,
    gaya email Berurut/Acak ikut pengaturan pembeli.
    po_mode (Pre-Order Regular, Sendy 6 Dec 2026): pilihan pembeli
    habis, jadi ringkasan menampilkan peringatan PO (teks persis draf
    desain) dan tombolnya Pre-Order, bukan Bayar.
    tipe_label: label baris Tipe (misal "Random (otomatis)" kalau
    Tipe Otomatis yang memilih). tipe_switch_line: baris pendek
    pindah otomatis tebal-miring (kalimat persis Sendy).
    show_otomatis_note: sisipkan "Otomatis: bot pakai tipe yang
    stoknya ready." setelah baris Tipe."""
    products = get_products(force=False)
    product_id = DUR_TO_PRODUCT.get(dur, "regular_1d")
    product = find_product(products, product_id)
    prefs = get_prefs(chat_id)
    # Harga di sini harus SAMA dengan yang dipakai
    # create_order_and_show_qris (sell_price_for_user) supaya tidak
    # ada selisih antara yang dilihat pembeli dan yang ditagihkan.
    sell_each = sell_price_for_user(product_id, qty, chat_id)
    sell_total = sell_each * qty
    # Total = yang benar-benar ditagih: harga list dikurangi Diskon
    # Setia pembeli (12 Des 2026). YouTube B tidak ikut diskon.
    _total_bayar = (loyalty_total_text(chat_id, sell_total)
                    if product_id in LOYALTY_PRODUCTS else rp(sell_total))
    domain = prefs.get("domain") or "otomatis"
    password = prefs.get("password") or ""
    stock = product.get("stock") if product else 0
    avail = product.get("available") if product else False
    paket = "YouTube B" if dur == "35" else "Regular"
    lines = ["◈ Ringkasan Pesanan",
             "┌ Paket: %s" % paket,
             "├ Jumlah: %s pcs" % qty,
             "├ ◈ Bonus: otomatis (tertera di struk)",
             "├ Durasi: %s hari" % dur,
             "├ Tipe: %s" % (tipe_label or ("Urut" if tipe == "urut" else "Random")),
             "├ Domain: %s" % (html.escape(domain) if domain != "otomatis" else "Otomatis"),
             "└ Password: %s" % ("••••••••••" if password else "Acak (otomatis)"),
             "└─────────────────────",
             "✦ Harga Satuan: %s" % rp(sell_each),
             "✦ Total Produk: %s" % _total_bayar,
             "<i>◈ Akun %s aktif %s hari. Tekan %s untuk %s.</i>" % (
                 paket, dur, "Pre-Order" if po_mode else "Bayar",
                 "lanjut ke pembayaran" if po_mode else "membuat QRIS"),
             "<i>* Fee payment akan ditampilkan di langkah berikutnya.</i>"]
    if show_otomatis_note:
        # Baris miring di bawah baris Tipe (preview 1): jelaskan
        # Otomatis sekali saja, tanpa penjelasan tambahan lain.
        for _i, _ln in enumerate(lines):
            if _ln.startswith("├ Tipe:"):
                lines.insert(_i + 1,
                             "<i>Otomatis: bot pakai tipe yang stoknya ready.</i>")
                break
    if is_paused(product_id):
        lines.append("⏸ Produk ini sedang dijeda oleh admin, belum bisa dibeli.")
    if product_id == "youtube_b_35d" or not avail:
        lines.append("⚠️ %s sedang maintenance, tidak bisa dibeli." % (
            html.escape(product.get("name")) if product else paket))
    elif (stock or 0) < qty:
        if po_mode:
            # Pre-Order Regular (Sendy, 6 Des 2026): teks persis draf desain.
            lines.append(PO_SUMMARY_WARN % (
                html.escape(product.get("name")) if product else paket, qty))
        else:
            lines.append("⚠️ Stok %s saat ini %s, kurang dari %s." % (
                html.escape(product.get("name")) if product else "-", fmt_n(stock), qty))
    elif po_mode:
        # Stok katalog cukup, tapi KEDUA tipe kurang (batas belajar /
        # saldo): PO tetap ditawarkan. Satu tipe kurang saja bukan PO
        # lagi — Tipe Otomatis memindahkannya ke tipe satunya.
        lines.append(PO_SUMMARY_NOTE)
    if tipe_switch_line:
        # Baris pindah otomatis (Sendy, 6 Des 2026 01:43 WIB).
        lines.append(tipe_switch_line)
    return "\n".join(lines), product_id


# Upsell 7 Hari (Sendy 4 Des 2026): satu pesan tawaran setelah akun
# 1 Hari terkirim. Baris hemat 💡 di layar order 1 Hari DIHAPUS 5 Des
# 2026 atas kata Sendy (fungsi upsell_7d_nudge_text ikut dihapus);
# pesan setelah terkirim ini TIDAK disentuh.
UPSELL_7D_BUTTON = "⚡ Lihat 7 Hari"
# 7 Hari offer text sent after 1 Hari accounts are delivered
# (Sendy 4 Dec 2026). The numbers follow the buyer's tier (see
# upsell_7d_after_delivery_text); the constant below is the NEW tier
# text (default).
UPSELL_7D_AFTER_DELIVERY_TEXT = (
    "Akun kamu sudah terkirim, semoga lancar pakainya 😊\n\n"
    "Buat order berikutnya, coba 7 Hari: Rp880 buat seminggu, "
    "jatuhnya Rp125 per hari. Beli 1 Hari 7 kali habis Rp1.680, "
    "jadi hemat Rp800.")


def upsell_7d_after_delivery_text(chat_id=None):
    """7 Hari offer text after delivery: Rp880/Rp125/Rp1.680/save
    Rp800 (harga flat 9 Des 2026). Per-day is rounded down
    (880//7=125)."""
    p1 = tier_sell_price("regular_1d")
    p7 = tier_sell_price("regular_7d")
    if chat_id is not None:
        # Angka upsell ikut Diskon Setia pembeli (12 Des 2026),
        # sama seperti yang akan ditagih di order berikutnya.
        p1 = loyalty_discounted_total(chat_id, p1 * 7)
        p7 = loyalty_discounted_total(chat_id, p7)
        return ("Akun kamu sudah terkirim, semoga lancar pakainya 😊\n\n"
                "Buat order berikutnya, coba 7 Hari: %s buat seminggu, "
                "jatuhnya %s per hari. Beli 1 Hari 7 kali habis %s, "
                "jadi hemat %s." % (rp(p7), rp(p7 // 7), rp(p1),
                                    rp(p1 - p7)))
    return ("Akun kamu sudah terkirim, semoga lancar pakainya 😊\n\n"
            "Buat order berikutnya, coba 7 Hari: %s buat seminggu, "
            "jatuhnya %s per hari. Beli 1 Hari 7 kali habis %s, "
            "jadi hemat %s." % (rp(p7), rp(p7 // 7), rp(p1 * 7),
                                rp(p1 * 7 - p7)))


def _send_upsell_7d_after_delivery(order):
    """Kirim tawaran 7 Hari sekali saja setelah akun 1 Hari terkirim.
    Hanya regular_1d; flag upsell_7d_sent di order menjaga supaya
    kirim ulang akun (delivery resend / kirim manual admin) tidak
    menduplikasi pesan ini. Order gagal/kredit tidak pernah sampai
    sini karena deliver_accounts hanya dipanggil saat akun berhasil
    dibuat dan terkirim."""
    if order.get("product") != "regular_1d":
        return
    if order.get("upsell_7d_sent"):
        return
    order["upsell_7d_sent"] = True
    try:
        save_one_order(order)
    except Exception:
        pass
    send_message(order["buyer_chat_id"],
                 upsell_7d_after_delivery_text(order["buyer_chat_id"]),
                 reply_markup=inline_keyboard([
                     [(UPSELL_7D_BUTTON,
                       "oview7:%s" % (order.get("quantity")
                                      or DEFAULT_GSUITE_QTY),
                       "success")],
                 ]))


def _default_order_dur(prefs):
    """Durasi default layar order (Sendy 7 Des 2026 12:43 WIB: 1 Hari
    untuk Regular, diubah dari 7 Hari; pembeli baru langsung diarahkan
    ke 1 Hari). 35 Hari untuk workspace YouTube B."""
    if (prefs.get("workspace") or "regular_1d") == "youtube_b_35d":
        return "35"
    return "1"


# ---------------- Tipe Otomatis (Sendy, 6 Des 2026) ----------------
# TIPE di layar order Regular: Otomatis (default, paling atas),
# Urut, Random. Otomatis = bot pilih tipe yang stoknya ready,
# utamakan Urut, kalau habis pindah sendiri ke Random (dan
# sebaliknya). Aturan yang sama berlaku kalau pembeli pilih manual
# Urut/Random dan tipe itu habis: langsung pindah ke satunya.
# Kalau tipe yang dipakai habis, order tetap jalan pakai tipe
# satunya, cuma SATU baris pendek tebal-miring (kalimat persis
# Sendy) — di ringkasan order DAN sebagai isi pesan bawah yang
# terpisah. Peringatan panjang lama (_tipe_shortage_text) dan
# pesan HABIS panjang (_stock_out_message + _other_available_text)
# DIHAPUS 6 Des 2026: tidak ada lagi angka stok, sebutan durasi
# lain, atau suruhan cek stok di pesan itu. Kalau KEDUA tipe habis:
# tampil Habis + Pre-Order (PO Regular, bukan pesan panjang).
TIPE_SWITCH_LINES = {
    "urut": "<b><i>Akun Berurutan sedang habis, pindah ke Akun Random.</i></b>",
    "acak": "<b><i>Akun Random sedang habis, pindah ke Akun Berurutan.</i></b>",
}
# CATATAN (Pengaman Maintenance, Sendy 6 Des 2026 01:57 WIB):
# konversi order BELUM dibayar jadi PO di gerbang bayar DIHAPUS —
# gerbang sekarang membatalkan order + tampilkan layar order (Habis
# + tombol Pre-Order), pembeli yang menekan Pre-Order sendiri.
# Konversi hanya untuk order SUDAH DIBAYAR yang gagal stok di MM:
# _convert_paid_to_po (di bawah, bagian PO Regular).


def _resolve_tipe(product, qty, selected, balance=None, strict=False,
                  committed=None):
    """Pilih tipe konkret untuk order Regular (Tipe Otomatis, Sendy
    6 Des 2026). selected: 'otomatis' | 'urut' | 'acak' (pilihan
    pembeli). Balik (tipe, switched_from): tipe = 'urut'/'acak'
    yang stok efektifnya cukup, atau None kalau KEDUA tipe habis;
    switched_from = tipe asal yang habis ('urut'/'acak') kalau
    terjadi pindah, None kalau tidak pindah. Otomatis dan manual
    Urut sama-sama utamakan Urut, kalau habis pindah ke Random;
    manual Random utamakan Random, kalau habis pindah ke Urut.
    Stok diukur dengan effective_stock per tipe (katalog + batas
    belajar + saldo - cadangan PO). product None (katalog gagal
    dimuat) -> tipe pilihan apa adanya, tanpa pindah.
    strict=True (gerbang bayar): satu tipe tanpa batas belajar hanya
    dianggap punya setengah total katalog (kunci campuran, Sendy
    6 Des 2026). Sapuan PO dan fulfill TIDAK strict: mereka yang
    membuktikan stok lewat percobaan create ke supplier.
    committed (sapuan PO, 18 Des 2026): dict tipe -> unit yang sudah
    dijanjikan ke order terantre/terklaim putaran ini. Stok efektif
    satu tipe dikurangi komitmen tipe itu saja, supaya restock yang
    terbagi Urut+Acak (mis. 300+300) tidak berhenti di sisi pertama
    sementara sisi satunya masih penuh."""
    if product is None:
        if selected == "acak":
            return "acak", None
        return "urut", None
    if product.get("id") == GACHA_PRODUCT_ID:
        # Gacha satu pool acak: tidak ada tipe Urut, tidak ada pindah.
        try:
            _ok = effective_stock(product, balance, "acak",
                                  strict=strict) >= qty
        except Exception:
            _ok = False
        return ("acak", None) if _ok else (None, None)

    def _enough(t):
        try:
            _used = int((committed or {}).get(t) or 0)
            return (effective_stock(product, balance, t, strict=strict)
                    - _used) >= qty
        except Exception:
            return False

    if selected == "acak":
        first, second = "acak", "urut"
    else:
        first, second = "urut", "acak"
    if _enough(first):
        return first, None
    if _enough(second):
        # Otomatis artinya kedua tipe dipakai bersamaan dan bot
        # memilih saat order (Sendy 20 Des 2026 04:53 WIB): tidak
        # ada kalimat "tipe X sedang habis, pindah ke Y" untuk
        # pilihan Otomatis. Kalimat pindah hanya untuk pembeli yang
        # memilih manual Urut/Random lalu tipenya habis.
        return second, (None if selected == "otomatis" else first)
    return None, None


def _tipe_label_name(tipe):
    """Nama tipe untuk pesan/struk: 'Urut' / 'Random' / 'Otomatis'."""
    return {"urut": "Urut", "acak": "Random",
            "otomatis": "Otomatis"}.get(tipe or "urut", "Random")


def _tipe_switch_line(switched_from):
    """Satu baris pendek tebal-miring (kalimat persis Sendy, 6 Des
    2026) untuk tipe yang habis. switched_from = tipe yang habis
    ('urut'/'acak'), None kalau tidak ada pindah."""
    return TIPE_SWITCH_LINES.get(switched_from or "")


def _send_tipe_switch_line(chat_id, order, switched_from):
    """Kirim baris pendek pindah otomatis sebagai pesan terpisah
    (pesan bawah, preview 3). Hanya SATU kali per order: flag
    tipe_switch_noted di order menjaga supaya gerbang bayar yang
    lain (buat order + QRIS) tidak mengirim pesan yang sama dua
    kali. Balik True kalau pesan dikirim."""
    line = _tipe_switch_line(switched_from)
    if not line or not order:
        return False
    if order.get("tipe_switch_noted"):
        return False
    order["tipe_switch_noted"] = True
    try:
        save_one_order(order)
    except Exception:
        pass
    send_message(chat_id, line)
    return True


def _po_tipe_apology_text(switched_from, delivered):
    """Teks permintaan maaf sapuan PO Regular (Sendy, 6 Des 2026
    17:32 WIB): tipe yang dapat tidak sesuai pilihan pembeli, tidak
    apa-apa karena akunnya sama saja. switched_from = tipe yang
    diminta tapi habis ('urut'/'acak'), delivered = tipe yang
    akhirnya dikirim ('urut'/'acak')."""
    _want = "Berurutan" if switched_from == "urut" else "Random"
    _got = "Random" if delivered == "acak" else "Berurutan"
    return ("Mohon maaf, akun yang dikirim tipe %s karena akun %s "
            "sedang habis. Akunnya sama saja dan bisa langsung dipakai."
            % (_got, _want))


def _send_po_tipe_apology(chat_id, order, switched_from, delivered):
    """Kirim permintaan maaf sapuan PO ke pembeli, sekali per order.
    Flag tipe_switch_noted dipakai ulang supaya pembeli tidak
    dikabari dua kali kalau gerbang bayar sudah kirim kalimat
    pindah tipe. Balik True kalau pesan dikirim."""
    if not order:
        return False
    if order.get("tipe_switch_noted"):
        return False
    order["tipe_switch_noted"] = True
    try:
        save_one_order(order)
    except Exception:
        pass
    send_message(chat_id, _po_tipe_apology_text(switched_from, delivered))
    return True


# ---------------- Pengaman Maintenance ala MM (Sendy, 6 Des 2026) ----------------
# Pembeli TIDAK BOLEH bisa bayar kalau stok kosong (contoh bot MM:
# tekan beli saat stok habis -> popup "Regular B sedang maintenance!"
# dan tidak bisa bayar). Di semua gerbang bayar, kalau produk
# maintenance (stok habis untuk jumlah yang diminta), jawab callback
# dengan popup ALERT (answerCallbackQuery show_alert=True, harus
# ditekan OK) + tampilkan layar order (Habis + tombol Pre-Order).
# Callback query yang sedang diproses disimpan per thread, karena
# gerbang dipanggil dari handle_callback di thread yang sama.
MAINTENANCE_POPUP_TEXT = (
    "Stok %s sedang habis. Silakan Pre-Order, akun dikirim begitu stok ready.")
_CURRENT_CALLBACK_QUERY = threading.local()


def _set_current_callback_query_id(qid):
    """Simpan id callback query yang sedang diproses di thread ini.
    Mengikat query baru otomatis menandai BELUM dijawab — jawaban
    tepat satu kali berlaku per callback query, bukan per thread."""
    _CURRENT_CALLBACK_QUERY.query_id = qid
    _CURRENT_CALLBACK_QUERY.answered = False


def _current_callback_query_id():
    return getattr(_CURRENT_CALLBACK_QUERY, "query_id", None)


def _reset_callback_answered():
    """Tandai callback query aktif sebagai BELUM dijawab (awal tiap
    handle_callback)."""
    _CURRENT_CALLBACK_QUERY.answered = False


def _callback_answered():
    return bool(getattr(_CURRENT_CALLBACK_QUERY, "answered", False))


def _answer_callback_once(text=None, show_alert=False):
    """Jawab callback query aktif TEPAT SATU KALI. Telegram hanya
    menerima satu jawaban per callback_query_id; jawaban kedua gagal
    400 'query is too old...'. Mana pun yang terpanggil duluan (popup
    alert maintenance atau jawaban polos) menang, yang lain diam.
    Balik True kalau Telegram menerima jawaban."""
    if _callback_answered():
        return False
    qid = _current_callback_query_id()
    if not qid:
        return False
    payload = {"callback_query_id": qid}
    if text is not None:
        _cid = getattr(_CURRENT_CALLBACK_QUERY, "chat_id", None)
        if _cid and user_lang(_cid) == "en":
            text = translate_text_en(text)
        payload["text"] = text
    if show_alert:
        payload["show_alert"] = True
    try:
        res = tg_call("answerCallbackQuery", payload)
    except Exception:
        return False
    # Audit mendalam 7 Des 2026, S10: tandai answered HANYA kalau
    # Telegram menerima jawaban. Sebelumnya flag ditandai sebelum
    # tg_call, jadi jawaban yang gagal (timeout) tetap dianggap sudah
    # dijawab dan spinner pembeli tidak pernah ditutup oleh percobaan
    # berikutnya.
    if bool((res or {}).get("ok")):
        _CURRENT_CALLBACK_QUERY.answered = True
        return True
    return False


def _answer_callback_plain_once():
    """Jawaban polos sekali (tutup spinner) — dipakai sebagai jaring
    pengaman di akhir cabang bayar, kalau popup maintenance belum
    menjawab callback ini."""
    return _answer_callback_once()


def _answer_maintenance_popup(product_name):
    """Jawab callback aktif dengan popup alert maintenance ala MM.
    Balik True kalau popup terkirim, False kalau tidak ada callback
    aktif atau callback sudah dijawab (pemanggil tampilkan layar
    Habis + Pre-Order saja, tanpa popup). Kegagalan jawab diabaikan
    — layar tetap tampil sebagai fallback, pembeli tidak pernah
    dibiarkan tanpa opsi Pre-Order."""
    text = MAINTENANCE_POPUP_TEXT % (product_name or "Produk")
    return _answer_callback_once(text, show_alert=True)


def _show_order_screen_for_order(chat_id, order):
    """Tampilkan layar order (Habis + tombol Pre-Order) untuk order
    yang dibatalkan gerbang karena stok habis. Durasi + tipe diambil
    dari order (draft sudah dibersihkan saat order dibuat, jadi tidak
    bisa dibaca dari state). show_gsuite_order menyimpan draft lagi,
    jadi tombol Pre-Order di layar itu langsung berfungsi."""
    _dur_map = {"regular_1d": "1", "regular_3d": "3", "regular_7d": "7"}
    dur = _dur_map.get(order.get("product") or "")
    if not dur:
        return
    show_gsuite_order(chat_id, qty=int(order.get("quantity") or 0),
                      dur=dur, tipe=order.get("tipe") or "otomatis")


def show_gsuite_order(chat_id, qty=None, dur=None, tipe=None, message=None):
    """Ringkasan GSuite dengan tombol jumlah / durasi / tipe (edit pesan).
    Jumlah hanya pilihan tetap, ala supplier (tanpa Jumlah Lain)."""
    prefs = get_prefs(chat_id)
    draft = get_state(chat_id).get("draft") or {}
    if qty is None:
        if draft.get("product") in DUR_TO_PRODUCT.values():
            qty = draft.get("quantity") or DEFAULT_GSUITE_QTY
            dur = dur or draft.get("dur") or _default_order_dur(prefs)
            tipe = tipe or draft.get("tipe") or prefs.get("tipe") or "otomatis"
        else:
            qty = DEFAULT_GSUITE_QTY
            dur = dur or _default_order_dur(prefs)
            tipe = tipe or prefs.get("tipe") or "otomatis"
    if dur is None:
        dur = _default_order_dur(prefs)
    if tipe is None:
        tipe = prefs.get("tipe") or "otomatis"
    # Tipe Otomatis (Sendy, 6 Des 2026): YouTube B (dur 35) tidak
    # punya pilihan tipe — normalkan Otomatis ke Urut (default lama)
    # supaya alurnya persis seperti sebelum fitur ini.
    if dur == "35" and tipe == "otomatis":
        tipe = "urut"
    # Pre-Order Regular (Sendy, 6 Des 2026) + Tipe Otomatis: kalau
    # pilihan pembeli habis — stok katalog kurang dari jumlah, ATAU
    # KEDUA tipe kurang (satu tipe kurang saja PINDAH ke satunya,
    # bukan Pre-Order) — tombol Bayar diganti tombol Pre-Order.
    # Hanya Regular 1/3/7 Hari; produk dijeda / maintenance tidak
    # ikut (ordernya ditolak di create).
    # selected = pilihan pembeli (otomatis/urut/acak, disimpan di
    # draft); resolved = tipe konkret yang dipakai order.
    _po_mode = False
    _po_pid = DUR_TO_PRODUCT.get(dur)
    _selected_tipe = tipe
    _resolved_tipe = tipe if tipe in ("urut", "acak") else "urut"
    _switch_line = None
    _domain_direction = False
    if _po_pid in PO_REGULAR_PRODUCTS:
        _po_prod = find_product(get_products(), _po_pid)
        if (_po_prod and _po_prod.get("available")
                and not is_paused(_po_pid)):
            _po_bal = _available_reseller_balance()
            _resolved_tipe, _switched_from = _resolve_tipe(
                _po_prod, qty, _selected_tipe, _po_bal, strict=True)
            if _switched_from:
                _switch_line = _tipe_switch_line(_switched_from)
            # 7 Des 2026: domain yang dikunci pembeli sudah terbukti
            # kering untuk jumlah ini -> layar tampil Habis + Pre-Order.
            if (_resolved_tipe is not None and _domain_cap_blocks(
                    _po_pid, prefs.get("domain"), qty)):
                # Domain spesifik habis tapi stok otomatis cukup:
                # arahkan pindah otomatis, bukan Habis/Pre-Order
                # (Sendy 15 Des 2026).
                if _domain_auto_available(
                        _po_prod, prefs.get("domain"), qty, _po_bal):
                    _domain_direction = True
                else:
                    _resolved_tipe = None
                    _switch_line = None
            if ((_po_prod.get("stock") or 0) < qty
                    or _resolved_tipe is None):
                _po_mode = True
    _display_tipe = (_resolved_tipe if _resolved_tipe is not None
                     else (_selected_tipe if _selected_tipe in ("urut", "acak")
                           else "urut"))
    if _selected_tipe == "otomatis":
        _tipe_label = "%s (otomatis)" % (
            "Urut" if _display_tipe == "urut" else "Random")
    else:
        _tipe_label = "Urut" if _display_tipe == "urut" else "Random"
    text, product_id = gsuite_summary_text(
        chat_id, qty, dur, _display_tipe,
        po_mode=_po_mode, tipe_label=_tipe_label,
        tipe_switch_line=_switch_line,
        show_otomatis_note=(_selected_tipe == "otomatis"))
    if _domain_direction:
        text += "\n\n" + _domain_auto_text(prefs.get("domain"), qty)
    # Baris upsell 7 Hari (💡) DIHAPUS dari layar ini 5 Des 2026 atas
    # kata Sendy — fungsi upsell_7d_nudge_text ikut dihapus. Pesan
    # tawaran 7 Hari SETELAH akun terkirim TIDAK disentuh
    # (UPSELL_7D_AFTER_DELIVERY_TEXT masih live).
    qrow = []
    for q in gsuite_quantities_for_user(chat_id, dur):
        # Tombol 10 label jumlah biasa (promo 10 pcs dihapus 9 Des
        # 2026; 10 pcs dibuka semua durasi 10 Des 2026): mengetuknya
        # di 3/7 Hari memesan 10 pcs di durasi itu.
        label = ("✓ %spcs" % q) if q == qty else ("%spcs" % q)
        qrow.append((label, "oq:%s" % q,
                     "success" if q == qty else "primary"))
    # Baris durasi: ketiga tombol selalu tampil (10 pcs dibuka semua
    # durasi 10 Des 2026; aturan lama hanya 1 Hari tampil saat qty 10
    # dicabut).
    dur_row = [("✓ 1 Hari" if dur == "1" else "1 Hari", "odur:1",
                    "success" if dur == "1" else "primary"),
                   ("✓ 3 Hari" if dur == "3" else "3 Hari", "odur:3",
                    "success" if dur == "3" else "primary"),
                   ("✓ 7 Hari" if dur == "7" else "7 Hari", "odur:7",
                    "success" if dur == "7" else "primary")]
    # Desain layar Order baru (Sendy 5 Des 2026, disetujui 13:03 WIB):
    # judul kelompok TRANSPARAN (tanpa style, callback noop yang sudah
    # ada) di atas tiap kelompok; Bayar SATU BARIS PENUH hijau dengan
    # Total Produk dinamis (harga yang sama dengan ringkasan); Kembali
    # SATU BARIS PENUH transparan di bawah Bayar. Merah TIDAK dipakai
    # di layar ini (khusus Batalkan saja).
    pay_total = loyalty_discounted_total(
        chat_id, sell_price_for_user(product_id, qty, chat_id) * qty) \
        if product_id in LOYALTY_PRODUCTS else \
        sell_price_for_user(product_id, qty, chat_id) * qty
    # Audit mendalam kedua 7 Des 2026, R1: tombol Bayar/Pre-Order
    # menampilkan tagihan sebenarnya = sell x qty (topup 7% tier
    # lama dihapus 9 Des 2026), sama seperti baris Total Produk di
    # ringkasan (F5).
    # TIPE (Sendy, 6 Des 2026): Otomatis paling atas (default, hijau
    # terpilih), Urut + Random di bawahnya (preview 1). Pilihan yang
    # tampil hijau = pilihan pembeli (selected), bukan tipe hasil
    # resolusi. YouTube B tetap dua tombol lama (tanpa Otomatis).
    _urut_btn = (("✓ Urut" if _selected_tipe == "urut" else "Urut"),
                 "otipe:urut",
                 "success" if _selected_tipe == "urut" else "primary")
    _acak_btn = (("✓ Random" if _selected_tipe == "acak" else "Random"),
                 "otipe:acak",
                 "success" if _selected_tipe == "acak" else "primary")
    if _po_pid in PO_REGULAR_PRODUCTS:
        tipe_rows = [[("✓ Otomatis" if _selected_tipe == "otomatis" else "Otomatis",
                       "otipe:otomatis",
                       "success" if _selected_tipe == "otomatis" else "primary")],
                     [_urut_btn, _acak_btn]]
    else:
        tipe_rows = [[_urut_btn, _acak_btn]]
    rows = [[("📦 ── JUMLAH ──", "noop")],
            qrow[:3], qrow[3:],
            [("⏱ ── DURASI ──", "noop")],
            dur_row,
            [("🔀 ── TIPE ──", "noop")],
            *tipe_rows,
            [("⏳ Pre-Order • %s" % rp(pay_total), "po_bayar", "success")]
            if _po_mode else
            [("✦ Bayar • %s" % rp(pay_total), "bayar", "success")],
            [("« Kembali", "order")]]
    if _domain_direction:
        rows.insert(len(rows) - 2,
                    [("🔄 Ganti ke Otomatis", "domain_auto_screen",
                      "success")])
        rows.insert(len(rows) - 2,
                    [("⏳ Tetap tunggu %s" % prefs.get("domain"),
                      "domain_keep_screen", "primary")])
    # Kabari saya kalau ready (Sendy, 7 Des 2026: tiru MM): di layar
    # order yang habis, pembeli boleh minta dikabari gratis tanpa
    # bayar dulu. Tombol tampil beda kalau dia sudah terdaftar.
    if _po_mode and _po_pid in PO_REGULAR_PRODUCTS:
        _nlabel = ("✅ Kamu akan dikabari" if watchlist_has(_po_pid, chat_id)
                   else "🔔 Kabari saya kalau ready")
        rows.insert(len(rows) - 1,
                    [(_nlabel, "notify:%s" % _po_pid, "primary")])
    # Baris 35 Hari hanya untuk workspace YouTube B; supplier tidak
    # menampilkannya di ringkasan Regular. Disisipkan setelah baris
    # durasi, sebelum judul TIPE.
    if dur == "35" or (prefs.get("workspace") or "regular_1d") == "youtube_b_35d":
        rows.insert(5, [("✓ 35 Hari (YT B)" if dur == "35" else "35 Hari (YT B)", "odur:35",
                        "success" if dur == "35" else "primary")])
    # (Tombol "Lihat 7 Hari" di layar 1 Hari DIHAPUS 4 Des 2026 08:18:
    # dobel dengan tombol 7 Hari di baris durasi, apalagi 7 Hari kini
    # jadi durasi default. Baris hemat 💡 di atas juga DIHAPUS 5 Des
    # 2026 atas kata Sendy; pesan tawaran setelah terkirim tetap ada.)
    kb = inline_keyboard(rows)
    _draft = {"product": product_id, "quantity": qty,
              "tipe": tipe, "dur": dur}
    set_state(chat_id, draft=_draft)
    edit_nav(chat_id, message, text, kb, parse_mode="HTML")


def hotmail_summary_text(chat_id, qty):
    product = find_product(get_products(force=False), "hotmail")
    sell_each = sell_price_for_user("hotmail", qty, chat_id)
    sell_total = sell_each * qty
    # Total = yang benar-benar ditagih sesudah Diskon Setia.
    _total_bayar = loyalty_total_text(chat_id, sell_total)
    stock = product.get("stock") if product else 0
    avail = product.get("available") if product else False
    lines = ["◈ Ringkasan Pesanan",
             "┌ Paket: Hotmail/Outlook",
             "├ Jumlah: %s pcs" % qty,
             "├ Format: email:password:refresh_token:client_id",
             "└─────────────────────",
             "✦ Harga Satuan: %s" % rp(sell_each),
             "✦ Total Produk: %s" % _total_bayar,
             "<i>Tekan Bayar untuk membuat QRIS.</i>"]
    if is_paused("hotmail"):
        lines.append("⏸ Produk ini sedang dijeda oleh admin, belum bisa dibeli.")
    if not avail or (stock or 0) < qty:
        lines.append("⚠️ Stok Hotmail saat ini %s, kurang dari %s." % (
            fmt_n(stock), qty))
    return "\n".join(lines)


def show_hotmail_intro(chat_id, message=None):
    """Layar HOTMAIL/OUTLOOK ala supplier UI baru: stok, minimal order,
    harga, pilih jumlah. (Tanpa janji garansi, sama dengan S&K toko:
    review 2 Des 2026.) Di bawah minimum order (200) tampil Habis
    dan HANYA tombol Kembali — aturan bisa-dibeli yang sama dengan
    /start (Sendy 5 Des 2026): jangan tampilkan tombol jumlah untuk
    stok yang tidak bisa dipesan."""
    product = find_product(get_products(force=False), "hotmail")
    stock = product.get("stock") if product else 0
    sell_each = sell_price_for_user("hotmail", MIN_HOTMAIL_QTY, chat_id)
    if stock < MIN_HOTMAIL_QTY:
        text = ("◈ HOTMAIL/OUTLOOK\n"
                "◈ Stok tersedia: ❌ Habis\n"
                "◈ Minimal order: 200 akun\n"
                "Stok belum cukup untuk minimal order, coba lagi nanti.")
        kb = inline_keyboard([
            [("« Kembali", "order", "primary")],
        ])
        edit_nav(chat_id, message, text, kb)
        return
    text = ("◈ HOTMAIL/OUTLOOK\n"
            "◈ Stok tersedia: %s akun\n"
            "◈ Minimal order: 200 akun\n"
            "✦ Harga:\n"
            "• 200+ akun: %s/akun\n"
            "Pilih jumlah akun:" % (fmt_n(stock), rp(sell_each)))
    kb = inline_keyboard([
        [("200", "ohq:200", "success")],
        [("◈ Jumlah Lain", "ohqty_custom", "primary")],
        [("« Kembali", "order", "primary")],
    ])
    edit_nav(chat_id, message, text, kb)


def show_hotmail_order(chat_id, qty=None, message=None):
    """Ringkasan Hotmail dengan tombol jumlah (edit pesan)."""
    draft = get_state(chat_id).get("draft") or {}
    if qty is None:
        qty = draft.get("quantity") if draft.get("product") == "hotmail" else DEFAULT_HOTMAIL_QTY
        qty = qty or DEFAULT_HOTMAIL_QTY
    text = hotmail_summary_text(chat_id, qty)
    qrow = []
    for q in HOTMAIL_QUANTITIES:
        label = ("✓ %spcs" % q) if q == qty else ("%spcs" % q)
        qrow.append((label, "ohq:%s" % q,
                     "success" if q == qty else "primary"))
    rows = [qrow,
            [("◈ Jumlah Lain (min 200)", "ohqty_custom", "primary")],
            [("✦ Bayar", "bayar", "success"), ("« Kembali", "order", "primary")]]
    kb = inline_keyboard(rows)
    _draft = {"product": "hotmail", "quantity": qty, "tipe": "urut"}
    set_state(chat_id, draft=_draft)
    edit_nav(chat_id, message, text, kb, parse_mode="HTML")

def gacha_page_text(chat_id):
    """Halaman produk GSuite Gacha, teks persis preview disetujui
    Sendy 22 Des 2026. Stok efektif dari get_products (dibatasi
    saldo/modal); di bawah min 20 tampil Habis."""
    product = find_product(get_products(force=False), GACHA_PRODUCT_ID)
    stock = (product or {}).get("stock") or 0
    avail = bool(product and product.get("available")
                 and not is_paused(GACHA_PRODUCT_ID)
                 and stock >= MIN_GACHA_QTY)
    stock_line = ("Stok: %s akun" % fmt_n(stock)) if avail else "Stok: ❌ Habis"
    return ("🎲 GSuite Gacha 0,5-10 Hari (BETA)\n"
            "Harga: %s/akun\n"
            "%s\n"
            "\n"
            "Umurnya undian, bisa setengah hari, bisa sampai 10 hari. "
            "Dapat umur panjang berarti hemat besar dibanding Regular 7 Hari Rp880.\n"
            "\n"
            "⚠️ Baca dulu sebelum beli:\n"
            "• Umur akun tidak bisa dipilih.\n"
            "• Domain dan password acak.\n"
            "• Tanpa garansi. Akun mati cepat tidak diganti dan tidak dikembalikan.\n"
            "• Tidak bisa diperpanjang.\n"
            "• Jangan simpan file penting di akun ini.\n"
            "\n"
            "Butuh umur pasti? Pilih GSuite Regular 1, 3, atau 7 Hari."
            % (rp(tier_sell_price(GACHA_PRODUCT_ID)), stock_line))


def show_gacha_intro(chat_id, message=None):
    """Halaman Gacha + pilihan jumlah 20/50/100/200. Stok habis:
    hanya tombol Kembali, tanpa Pre-Order (Sendy 22 Des 2026)."""
    product = find_product(get_products(force=False), GACHA_PRODUCT_ID)
    stock = (product or {}).get("stock") or 0
    text = gacha_page_text(chat_id)
    if not product or not product.get("available") \
            or is_paused(GACHA_PRODUCT_ID) or stock < MIN_GACHA_QTY:
        kb = inline_keyboard([[("« Kembali", "order", "primary")]])
        edit_nav(chat_id, message, text, kb)
        return
    qrow = [(str(q), "ogcq:%s" % q, "primary") for q in GACHA_QUANTITIES]
    kb = inline_keyboard([qrow, [("« Kembali", "order", "primary")]])
    edit_nav(chat_id, message, text, kb)


def gacha_summary_text(chat_id, qty):
    product = find_product(get_products(force=False), GACHA_PRODUCT_ID)
    sell_each = sell_price_for_user(GACHA_PRODUCT_ID, qty, chat_id)
    sell_total = sell_each * qty
    _total_bayar = loyalty_total_text(chat_id, sell_total)
    stock = (product or {}).get("stock") or 0
    avail = bool(product and product.get("available"))
    lines = ["◈ Ringkasan Pesanan",
             "┌ Paket: 🎲 GSuite Gacha 0,5-10 Hari (BETA)",
             "├ Jumlah: %s pcs" % qty,
             "├ Format: email:password",
             "├ Umur undian 0,5-10 hari, tanpa garansi",
             "└─────────────────────",
             "✦ Harga Satuan: %s" % rp(sell_each),
             "✦ Total Produk: %s" % _total_bayar,
             "<i>Tekan Bayar untuk membuat QRIS.</i>"]
    if is_paused(GACHA_PRODUCT_ID):
        lines.append("⏸ Produk ini sedang dijeda oleh admin, belum bisa dibeli.")
    if not avail or stock < qty:
        lines.append("⚠️ Stok Gacha saat ini %s, kurang dari %s." % (
            fmt_n(stock), qty))
    return "\n".join(lines)


def show_gacha_order(chat_id, qty=None, message=None):
    draft = get_state(chat_id).get("draft") or {}
    if qty is None:
        qty = draft.get("quantity") if draft.get("product") == GACHA_PRODUCT_ID else DEFAULT_GACHA_QTY
        qty = qty or DEFAULT_GACHA_QTY
    if qty not in GACHA_QUANTITIES:
        qty = DEFAULT_GACHA_QTY
    text = gacha_summary_text(chat_id, qty)
    qrow = []
    for q in GACHA_QUANTITIES:
        label = ("✓ %spcs" % q) if q == qty else ("%spcs" % q)
        qrow.append((label, "ogcq:%s" % q,
                     "success" if q == qty else "primary"))
    product = find_product(get_products(force=False), GACHA_PRODUCT_ID)
    stock = (product or {}).get("stock") or 0
    can_pay = bool(product and product.get("available")
                   and not is_paused(GACHA_PRODUCT_ID) and stock >= qty)
    rows = [qrow]
    if can_pay:
        rows.append([("✦ Bayar", "bayar", "success"),
                     ("« Kembali", "order_gacha", "primary")])
    else:
        rows.append([("« Kembali", "order_gacha", "primary")])
    set_state(chat_id, draft={"product": GACHA_PRODUCT_ID,
                              "quantity": qty, "tipe": "acak"})
    edit_nav(chat_id, message, text, inline_keyboard(rows), parse_mode="HTML")


def gxp_summary_text(chat_id, qty):
    """GXP GPY order summary (Pre-Order, Sendy 3 Dec 2026).
    Harga flat Rp2.400 setiap hari sejak 9 Des 2026 (promo Rp1.350
    Jumat-Minggu + tier lama dihapus)."""
    product = find_product(get_products(force=False), "gxp_gpy")
    sell_each = gxp_sell_price()
    sell_total = sell_each * qty
    # Total = yang benar-benar ditagih sesudah Diskon Setia.
    _total_bayar = loyalty_total_text(chat_id, sell_total)
    avail = product.get("available") if product else False
    lines = ["◈ Ringkasan Pesanan",
             "┌ Paket: GSuite Special (Support Payment) — Pre-Order",
             "├ Jumlah: %s pcs" % qty,
             "├ Format: email|password",
             "├ Durasi: 1 hari",
             "├ Garansi: hanya kalau akun tidak bisa login",
             "└─────────────────────",
             "✦ Harga Satuan: %s" % rp(sell_each),
             "✦ Total Produk: %s" % _total_bayar,
             "<i>PRE-ORDER: bayar dulu, akun dikirim begitu admin supplier mengirimnya. Bisa makan waktu, bukan 1-4 menit. Kalau dibatalkan admin, uang balik penuh ke dompet kamu.</i>",
             "<i>Tekan Bayar untuk membuat QRIS.</i>"]
    if is_paused("gxp_gpy"):
        lines.append("⏸ Produk ini sedang dijeda oleh admin, belum bisa dibeli.")
    if not avail:
        lines.append("⚠️ GSuite Special (Support Payment) sedang maintenance, tidak bisa dibeli.")
    return "\n".join(lines)


def show_gxp_intro(chat_id, message=None):
    """GSUITE X PAYMENT GPY screen, supplier-style: pre-order info,
    minimum order, price, pick a quantity. Harga flat Rp2.400 setiap
    hari sejak 9 Des 2026 (promo Rp1.350 Jumat-Minggu dihapus)."""
    sell_each = gxp_sell_price()
    price_line = "• 20+ akun: %s/akun" % rp(sell_each)
    text = ("◈ 💳 GSUITE SPECIAL (SUPPORT PAYMENT)\n"
            "◈ Pre-Order: bayar dulu, akun dikirim admin supplier begitu siap\n"
            "◈ Minimal order: 20 akun\n"
            "◈ Format: email|password\n"
            "◈ Durasi: 1 hari\n"
            "◈ Garansi: hanya kalau akun tidak bisa login\n"
            "✦ Harga:\n"
            "%s\n"
            "Pilih jumlah akun:" % price_line)
    qrow = []
    for q in GXP_QUANTITIES:
        qrow.append(("%spcs" % q, "ogq:%s" % q, "primary"))
    kb = inline_keyboard([qrow[:3], qrow[3:],
                          [("« Kembali", "order", "primary")]])
    edit_nav(chat_id, message, text, kb)


def show_gxp_order(chat_id, qty=None, message=None):
    """Ringkasan GXP GPY dengan tombol jumlah (edit pesan)."""
    draft = get_state(chat_id).get("draft") or {}
    if qty is None:
        qty = draft.get("quantity") if draft.get("product") == "gxp_gpy" else DEFAULT_GXP_QTY
        qty = qty or DEFAULT_GXP_QTY
    text = gxp_summary_text(chat_id, qty)
    qrow = []
    for q in GXP_QUANTITIES:
        label = ("✓ %spcs" % q) if q == qty else ("%spcs" % q)
        qrow.append((label, "ogq:%s" % q,
                     "success" if q == qty else "primary"))
    rows = [qrow[:3], qrow[3:],
            [("✦ Bayar", "bayar", "success"), ("« Kembali", "order", "primary")]]
    kb = inline_keyboard(rows)
    set_state(chat_id, draft={"product": "gxp_gpy", "quantity": qty, "tipe": "urut"})
    edit_nav(chat_id, message, text, kb, parse_mode="HTML")


# Jeda QRIS Manual HARIAN (Sendy, 30 Nov 2026 08:03 WIB): QRIS Manual
# dijeda SETIAP HARI jam 07:00-15:00 WIB, aktif 15:00-07:00 WIB.
# (Sebelumnya jeda sekali 30 Nov 07:35-15:00 WIB; diubah jadi harian.)
MANUAL_QRIS_PAUSE_START_HOUR = 7   # WIB
MANUAL_QRIS_PAUSE_END_HOUR = 15    # WIB


def is_manual_qris_paused(epoch=None):
    """True kalau QRIS Manual sedang dijeda (jam WIB 07:00-15:00).
    Jeda harian HANYA berlaku kalau QRIS dinamis nyala; kalau dinamis
    mati, Manual buka seharian sebagai satu-satunya cara bayar.
    Dinamis = iPaymu atau Karuhun."""
    if not MANUAL_QRIS_ENABLED:
        return True
    if not is_dynamic_enabled():
        return False
    t = time.gmtime((time.time() if epoch is None else epoch) + WIB_OFFSET)
    return MANUAL_QRIS_PAUSE_START_HOUR <= t.tm_hour < MANUAL_QRIS_PAUSE_END_HOUR


def show_payment_choice(chat_id, order, orders):
    """Tampilkan pilihan cara bayar (keputusan Sendy 29 Nov 2026):
    QRIS Otomatis (dinamis, cepat) atau QRIS Manual (statis, murah).
    Sendy 1 Des 2026: QRIS Otomatis TETAP tampil walau dinamis mati,
    tapi tidak bisa dipakai, keterangan (dijeda)."""
    order_id = order["order_id"]
    pay_total = order.get("pay_total") or order.get("sell_total") or 0
    # Manual = target (new-tier sell price without fee / old-tier
    # + 7% modal); old orders without this field still show the old
    # sell price.
    manual_total = order.get("manual_total") or order.get("sell_total") or 0
    crypto_line = ""
    if PAY2328_ENABLED:
        crypto_line = ("\n"
                       "🪙 Crypto — USDT / USDC\n"
                       "Bayar dari dompet crypto (BNB, Polygon, Arbitrum, Base), "
                       "akun langsung dibuat otomatis setelah bayar.")
    manual_block = ""
    if MANUAL_QRIS_ENABLED and not is_manual_qris_paused():
        manual_block = ("\n"
                        "\n"
                        "◈ QRIS Manual — %s\n"
                        "Lebih murah, kirim screenshot bukti bayar, admin konfirmasi dulu baru akun dibuat." % rp(manual_total))
    # QRIS 1 = Bahan Garapan, QRIS 2 = Panamun (Sendy, 17 Des 2026).
    # Yang aktif mengikuti provider global: sekarang Panamun, jadi
    # QRIS 1 tampil memudar (coret + tombol polos tanpa warna) dan
    # dijeda, QRIS 2 hijau aktif. Kalau provider global dikembalikan
    # ke Bahan Garapan, giliran QRIS 2 yang memudar/dijeda.
    _active_provider = get_karuhun_provider()
    _qris1_active = (_active_provider == "shopee:shopee-1"
                     and is_dynamic_enabled())
    _qris2_active = (not _qris1_active and is_dynamic_enabled())
    if _qris1_active:
        qris1_block = ("✦ QRIS 1 — %s\n"
                       "Bayar sekali, akun langsung dibuat otomatis setelah bayar, tanpa kirim bukti." % rp(pay_total))
        qris1_row = [("✦ QRIS 1 — %s" % rp(pay_total), "pay:auto:%s" % order_id, "success")]
    else:
        qris1_block = ("<s>✦ QRIS 1 — %s (dijeda)\n"
                       "Saat ini dijeda, belum bisa dipakai.</s>" % rp(pay_total))
        qris1_row = [("✦ QRIS 1 — %s (dijeda)" % rp(pay_total), "pay:qris1_paused:%s" % order_id)]
    if _qris2_active:
        qris2_block = ("\n\n✦ QRIS 2 — %s\n"
                       "Bayar sekali, akun langsung dibuat otomatis setelah bayar, tanpa kirim bukti." % rp(pay_total))
        qris2_row = [("✦ QRIS 2 — %s" % rp(pay_total), "pay:auto:%s" % order_id, "success")]
    else:
        qris2_block = ("\n\n<s>✦ QRIS 2 — %s (dijeda)\n"
                       "Saat ini dijeda, belum bisa dipakai.</s>" % rp(pay_total))
        qris2_row = [("✦ QRIS 2 — %s (dijeda)" % rp(pay_total), "pay:qris2_paused:%s" % order_id)]
    auto_block = qris1_block + qris2_block
    # Bayar pakai saldo SELALU tampil (Sendy, 6 Des 2026 03:27 WIB,
    # preview disetujui): saldo cukup -> teks saldo + tombol hijau
    # "Bayar pakai Saldo" PALING ATAS, di atas QRIS Otomatis; saldo
    # kurang (termasuk Rp0) -> teks saldo + kekurangan + tombol biru
    # "Top Up Saldo" (callback "saldo", layar Saldo Saya yang sudah
    # ada). Blok saldo ditaruh SEBELUM blok QRIS di teks, sesuai
    # preview. Balance charge = the net target (manual_total: new-tier
    # sell price without fee / old-tier + 7% modal, promo included),
    # same as pay_total when Karuhun is used. pay_with_balance logic
    # is NOT changed.
    _bal = get_user_balance(chat_id)
    _charge = order.get("manual_total") or pay_total
    balance_row = None
    topup_row = None
    if _bal >= _charge and _charge > 0:
        balance_block = ("💰 Saldo kamu: %s\n"
                         "💰 Bayar pakai Saldo — %s (langsung diproses, tanpa QRIS)\n\n" % (
                             rp(_bal), rp(_charge)))
        balance_row = [("💰 Bayar pakai Saldo — %s" % rp(_charge), "pay:balance:%s" % order_id, "success")]
    else:
        balance_block = ("💰 Saldo kamu: %s\n"
                         "Saldo kurang %s untuk bayar pakai saldo. Top up dulu, atau bayar QRIS.\n\n" % (
                             rp(_bal), rp(max(0, _charge - _bal))))
        topup_row = [("💰 Top Up Saldo", "saldo", "primary")]
    # Pre-Order Regular (Sendy, 6 Des 2026): teks persis draf desain.
    _po_block = ""
    if order.get("is_po"):
        _po_block = ("\n\nPRE-ORDER: akun belum ada, bot antrekan dulu.\n"
                     "Begitu stok kembali, akun langsung dibuat dan dikirim ke sini.")
    _loyalty_block = ""
    if float(order.get("loyalty_discount_pct") or 0):
        _loyalty_block = ("✦ Total Produk: %s\n\n"
                          % loyalty_order_total_text(order))
    text = ("✦ Pilih Cara Bayar\n"
            "\n"
            "Pesanan: %s\n"
            "Produk: %s - %s akun%s\n"
            "\n"
            "%s%s%s%s%s" % (
                order_id, html.escape(str(order.get("product_name") or "")),
                order.get("quantity"), _po_block, _loyalty_block,
                balance_block, auto_block, manual_block, crypto_line))
    rows = []
    if balance_row:
        rows.append(balance_row)
    if topup_row:
        rows.append(topup_row)
    rows.append(qris1_row)
    rows.append(qris2_row)
    if MANUAL_QRIS_ENABLED and not is_manual_qris_paused():
        rows.append([("◈ QRIS Manual — %s" % rp(manual_total), "pay:manual:%s" % order_id, "primary")])
    if PAY2328_ENABLED:
        rows.append([("🪙 Crypto USDT/USDC", "pay:crypto:%s" % order_id, "primary")])
    rows.append([("❌ Batalkan", "batalkan", "danger")])
    kb = inline_keyboard(rows)
    res = send_message(chat_id, text, reply_markup=kb, parse_mode="HTML")
    if res.get("ok"):
        order["qris_buttons_message_id"] = (res.get("result") or {}).get("message_id")
        save_orders(orders)


# _other_available_text dan _stock_out_message DIHAPUS 6 Des 2026
# (Tipe Otomatis + PO Regular, Sendy): pesan HABIS panjang yang
# mereka hasilkan diganti baris pendek pindah otomatis (satu tipe
# habis) dan Habis + Pre-Order (produk habis). Tidak ada pemakai
# tersisa di kode.


def show_dynamic_qris(chat_id, order, orders):
    """QRIS Otomatis (dinamis): buat pembayaran, kirim QR-nya, bot cek
    otomatis lewat polling. Provider dipilih otomatis: Karuhun kalau
    dikonfigurasi (pengganti iPaymu, 1 Des 2026), iPaymu kalau Karuhun
    tidak ada. Balik True kalau QR terkirim (status jadi
    awaiting_karuhun / awaiting_ipaymu), False kalau gagal (status
    kembali ke awaiting_payment_choice, pemanggil tawarkan manual)."""
    # Cek stok LIVE sesaat sebelum QRIS dibuat (Sendy 1 Des 2026):
    # pembeli yang lolos cek saat tekan Bayar bisa kena stok habis /
    # maintenance mendadak sebelum QRIS dibuat. Kalau stok live sudah
    # tidak cukup, JANGAN buat QRIS supaya pembeli tidak bisa bayar
    # dan tidak perlu refund. Cek ini mencakup Karuhun dan iPaymu.
    order_id = order["order_id"]
    product_id = order.get("product")
    quantity = order.get("quantity") or 0
    product_name = order.get("product_name") or "GSuite"
    # Kunci cadangan dompet (lihat _wallet_reserve_lock_blocked).
    # Penanda _reserve_lock_blocked hanya di memori: pemanggil
    # membuangnya dan diam (pesan batas sudah terkirim di gerbang),
    # penanda tidak pernah ikut tersimpan.
    if _wallet_reserve_lock_blocked(chat_id, order):
        order["status"] = "awaiting_payment_choice"
        save_orders(orders)
        order["_reserve_lock_blocked"] = True
        return False
    products = get_products(force=True)
    product = find_product(products, product_id) if products else None
    if not product:
        send_message(chat_id, "Katalog sedang tidak bisa dimuat. Coba lagi sebentar lagi.")
        order["status"] = "awaiting_payment_choice"
        save_orders(orders)
        return False
    # Pre-order (GXP GPY): stok MM null = tidak dibatasi jumlah,
    # gerbang stok dilewati (saldo sudah dicek saat tekan Bayar).
    # Pre-Order Regular (Sendy, 6 Des 2026): gerbang stok JUGA dilewati
    # — PO memang dibuat untuk bayar saat stok habis.
    # Pesan HABIS panjang DIHAPUS 6 Des 2026. Pengaman Maintenance
    # (Sendy, 6 Des 2026 01:57 WIB): kalau stok habis mendadak setelah
    # layar bayar, order TIDAK dibuatkan QRIS dan TIDAK diubah jadi
    # PO otomatis — order dibatalkan, popup alert ala MM, layar order
    # tampil ulang (Habis + tombol Pre-Order). Pembeli yang mau PO
    # menekan tombol Pre-Order sendiri. Pemanggil (pay:auto: /
    # karuhun:regen:) melihat status cancelled dan diam (tidak kirim
    # pesan generik), jadi layar order adalah satu-satunya yang tampil.
    _is_po = bool(order.get("is_po"))
    if not _is_po and not product.get("available"):
        send_message(chat_id, "⚠️ %s sedang maintenance, tidak bisa dibeli." % (
            product.get("name") or product_name))
        order["status"] = "cancelled"
        save_orders(orders)
        if product_id in PO_REGULAR_PRODUCTS:
            _show_order_screen_for_order(chat_id, order)
        return False
    if not _is_po and not product.get("pre_order") and (product.get("stock") or 0) < quantity:
        if product_id in PO_REGULAR_PRODUCTS:
            _answer_maintenance_popup(product.get("name") or product_name)
            order["status"] = "cancelled"
            save_orders(orders)
            _show_order_screen_for_order(chat_id, order)
            return False
        send_message(chat_id, "⚠️ %s sedang HABIS. Coba lagi nanti." % (
            product.get("name") or product_name))
        order["status"] = "cancelled"
        save_orders(orders)
        return False
    # Batas stok belajar per tipe (Sendy 4 Des 2026): katalog bisa
    # menampilkan stok yang cukup, tapi tipe yang dipilih pembeli
    # (Berurut/Acak) stoknya lebih kecil dari jumlah yang diminta.
    # Pre-Order Regular: dilewati juga (alasan di atas).
    # Tipe Otomatis (Sendy, 6 Des 2026): kalau tipe yang dipilih
    # habis, PINDAH ke satunya + SATU baris pendek (sekali per
    # order), lanjut buat QRIS. Kalau kedua tipe habis (Regular):
    # ubah jadi Pre-Order, bukan batalkan.
    if not _is_po and not product.get("pre_order"):
        _ceiling = get_stock_ceiling(product_id, order.get("tipe"),
                                     catalog_stock=product.get("raw_stock"))
        # Kunci campuran (Sendy 6 Des 2026): Regular SELALU dicek
        # ulang secara strict sesaat sebelum QRIS dibuat — total
        # katalog campuran tidak boleh dianggap penuh di satu tipe
        # (kasus 21:58 WIB: katalog 11, Random tanpa batas, order
        # 10 akun lolos lalu gagal "tersedia 6"). Produk lain tetap
        # seperti dulu: hanya dicek kalau batasnya kurang.
        # Audit mendalam 7 Des 2026, #2: _resolve_tipe sebelumnya
        # dipanggil dengan balance=None (fail-open: saldo tidak
        # membatasi sama sekali kalau snapshot basi/hilang). Sekarang
        # saldo live dibaca dari mm_get_account() dikurangi cadangan
        # PO; kalau saldo live tidak bisa dibaca, JANGAN buat QRIS
        # (fail-closed) supaya pembeli tidak bayar untuk stok yang
        # tidak bisa dibuktikan.
        # Audit mendalam kedua 7 Des 2026, #5: cek saldo live SELALU
        # untuk non-PO — dulu Hotmail/YouTube B lolos hanya dengan
        # snapshot stok (basi s.d. 10 menit), pembeli bisa bayar untuk
        # stok yang modalnya tidak cukup. Regular: strict
        # _resolve_tipe seperti dulu. Lainnya: cukup _free >= modal.
        _check_strict = product_id in PO_REGULAR_PRODUCTS
        _need_live = (_check_strict
                      or (_ceiling is not None and _ceiling < quantity)
                      or product_id not in PO_REGULAR_PRODUCTS)
        if _need_live:
            _acc = mm_get_account()
            if not _acc.get("ok"):
                send_message(chat_id, "Saldo supplier sedang tidak bisa dicek. Coba lagi sebentar lagi.")
                order["status"] = "awaiting_payment_choice"
                save_orders(orders)
                return False
            _live = ((_acc.get("json") or {}).get("data") or {}).get("balance") or 0
            _free = max(0, int(_live) - po_committed_modal(
                exclude_order_id=order_id,
                before_created_at=order.get("created_at")))
            if not _check_strict:
                _modal_total = (product.get("price_per_account") or 0) * quantity
                if _free < _modal_total:
                    send_message(chat_id, "⚠️ %s sedang HABIS. Coba lagi nanti." % (
                        product.get("name") or product_name))
                    order["status"] = "cancelled"
                    save_orders(orders)
                    return False
                # Modal cukup — lanjut buat QRIS.
            else:
                _resolved, _switched = _resolve_tipe(
                    product, quantity, order.get("tipe") or "urut", _free,
                    strict=_check_strict)
                # 7 Des 2026: domain yang dikunci pembeli sudah
                # terbukti kering untuk jumlah ini -> jalankan jalur
                # maintenance yang sama (popup + layar order Habis).
                if _resolved is not None and _domain_cap_blocks(
                        product_id, order.get("domain"),
                        quantity):
                    if _domain_auto_available(
                            product, order.get("domain"), quantity, _free):
                        order["status"] = "awaiting_payment_choice"
                        save_one_order(order)
                        _send_domain_auto_direction(
                            chat_id, order_id, order.get("domain"),
                            quantity)
                        return False
                    _resolved = None
                    _switched = None
                if _resolved is not None:
                    if _switched:
                        order["tipe"] = _resolved
                        save_one_order(order)
                        _send_tipe_switch_line(chat_id, order, _switched)
                elif product_id in PO_REGULAR_PRODUCTS:
                    # Pengaman Maintenance: kedua tipe habis — popup +
                    # batalkan + layar order (Habis + Pre-Order).
                    _answer_maintenance_popup(product.get("name") or product_name)
                    order["status"] = "cancelled"
                    save_orders(orders)
                    _show_order_screen_for_order(chat_id, order)
                    return False
                else:
                    send_message(chat_id, "⚠️ %s sedang HABIS. Coba lagi nanti." % (
                        product.get("name") or product_name))
                    order["status"] = "cancelled"
                    save_orders(orders)
                    return False
    elif not _is_po and product.get("pre_order"):
        # Audit mendalam kedua 7 Des 2026, #5: GXP tidak dibatasi
        # stok, tapi saldo reseller tetap harus menutup modal —
        # kalau tidak, QRIS dibuat untuk order yang tidak bisa
        # dipenuhi. Fail-closed kalau saldo tidak bisa dibaca.
        _acc = mm_get_account()
        if not _acc.get("ok"):
            send_message(chat_id, "Saldo supplier sedang tidak bisa dicek. Coba lagi sebentar lagi.")
            order["status"] = "awaiting_payment_choice"
            save_orders(orders)
            return False
        _live = ((_acc.get("json") or {}).get("data") or {}).get("balance") or 0
        _free = max(0, int(_live) - po_committed_modal(
            exclude_order_id=order_id,
            before_created_at=order.get("created_at")))
        _modal_total = (product.get("price_per_account") or 0) * quantity
        if _free < _modal_total:
            send_message(chat_id, "⚠️ %s sedang HABIS. Coba lagi nanti." % (
                product.get("name") or product_name))
            order["status"] = "cancelled"
            save_orders(orders)
            return False
    # Audit mendalam 7 Des 2026, S10: gerbang lolos — jawab callback
    # polos SEKARANG (sebelum pembuatan transaksi Karuhun/iPaymu
    # yang lambat), supaya spinner pembeli langsung tertutup dan
    # callback tidak kedaluwarsa. Popup maintenance di atas tetap
    # bisa menang kalau gerbang gagal, karena jawaban ini hanya
    # berjalan kalau gerbang lolos. No-op kalau bukan dari callback.
    _answer_callback_plain_once()
    if KARUHUN_ENABLED:
        return show_karuhun_qris(chat_id, order, orders)
    pay_total = order.get("pay_total") or order.get("sell_total") or 0
    # Hapus pesan pilihan cara bayar supaya tombolnya tidak bisa ditekan lagi.
    choice_id = order.get("qris_buttons_message_id")
    if choice_id:
        delete_message(chat_id, choice_id)
        order["qris_buttons_message_id"] = None
    created = ipaymu_create_qris(order)
    if not created.get("ok"):
        log("ipaymu create %s gagal: %s" % (order_id, created.get("error")))
        order["status"] = "awaiting_payment_choice"
        order["ipaymu_trx_id"] = None
        save_orders(orders)
        if ADMIN_CHAT_ID:
            manual_note = ("Pembeli ditawari QRIS Manual."
                           if not is_manual_qris_paused()
                           else "QRIS Manual sedang dijeda, pembeli tidak ditawari Manual.")
            send_message(ADMIN_CHAT_ID,
                         "⚠️ QRIS dinamis gagal untuk order %s (%s). %s" % (
                             order_id, created.get("error"), manual_note))
        return False
    trx, qr_url, qr_str, pay_url, _exp = ipaymu_payment_fields(created.get("json"))
    order["status"] = "awaiting_ipaymu"
    order["ipaymu_trx_id"] = trx
    order["ipaymu_expired_at"] = int(time.time()) + 3600
    save_orders(orders)
    # Nominal Total Bayar TIDAK ditaruh di caption foto: <pre> di caption
    # foto tidak bisa diklik untuk salin di HP Android (Sendy 1 Des 2026,
    # video: 4210 diketuk tapi tidak tersalin). Nominal dikirim sebagai
    # pesan TEKS terpisah sesudah foto, di situ <pre> bisa diklik salin.
    # Nominal tetap tampil SATU kali (hanya di pesan teks itu). Jalur
    # fallback (tanpa foto) mengirim teks lengkap sebagai pesan teks,
    # di situ <pre> memang bisa diklik, jadi tidak diubah.
    caption = ("💳 Pembayaran QRIS (otomatis)\n"
               "\n"
               "Pesanan: %s\n"
               "Produk: %s - %s akun\n"
               "\n"
               "Scan kode QRIS di bawah ini. QRIS berlaku 1 jam.\n"
               "Bot mengecek pembayaran otomatis, akun langsung dibuat setelah bayar, tanpa kirim bukti.\n"
               "\n"
               "Ketik /batal untuk membatalkan pesanan ini." % (
                   html.escape(order_id), html.escape(product_name), quantity))
    amount_text = ("💰 Total Bayar (Rp):\n"
                   "<pre>%s</pre>" % pay_total)
    text = caption + "\n\n" + amount_text
    kb = inline_keyboard([
        [("❌ Batalkan", "batalkan")],
    ])
    # Tombol salin nominal (copy_text, Bot API 7.0+). WAJIB ada: di HP
    # Android blok kode <pre> TIDAK punya ikon salin dan tidak bisa
    # diklik salin (Sendy 1 Des 2026, screenshot).
    amt_kb = inline_keyboard([
        [("📋 Salin Nominal", str(pay_total), "copy")],
    ])
    # Kirim QR lewat beberapa jalan, berurutan: gambar QR yang dibuat
    # lokal dari QrString dulu (paling bisa diandalkan), kalau itu
    # tidak ada coba unduh gambar dari iPaymu, kalau itu gagal coba
    # link bayar. Pembeli HARUS scan gambar, bukan salin kode:
    # QrString tidak pernah dikirim sebagai teks (keputusan Sendy
    # 29 Nov 01:50).
    qr_path = ipaymu_qr_image_local(qr_str, order_id)
    if not qr_path and qr_url:
        qr_path = ipaymu_download_qr(qr_url, order_id)
    sent_qr = False
    via_photo = False
    if qr_path:
        qris_res = send_photo(chat_id, qr_path, caption=caption, parse_mode="HTML")
        try:
            os.remove(qr_path)
        except OSError:
            pass
        if qris_res.get("ok"):
            sent_qr = True
            via_photo = True
            amt_res = send_message(chat_id, amount_text, reply_markup=amt_kb,
                                   parse_mode="HTML")
            order["total_message_id"] = ((amt_res.get("result") or {}).get("message_id")
                                         if amt_res.get("ok") else None)
    if not sent_qr and pay_url:
        qris_res = send_message(
            chat_id, text + "\n\nBuka link bayar: %s" % pay_url,
            reply_markup=kb, parse_mode="HTML")
        if qris_res.get("ok"):
            sent_qr = True
    if sent_qr:
        order["qris_message_id"] = (qris_res.get("result") or {}).get("message_id")
        if via_photo:
            btn_res = send_message(chat_id, "Tekan Batalkan kalau tidak jadi bayar.",
                                   reply_markup=kb)
            order["qris_buttons_message_id"] = (btn_res.get("result") or {}).get("message_id")
        else:
            order["qris_buttons_message_id"] = order["qris_message_id"]
        save_orders(orders)
        return True
    # QR tidak bisa dikirim sama sekali: kembali ke pilihan cara bayar.
    # (T22): JANGAN hapus ipaymu_trx_id / ipaymu_create_json — transaksi
    # iPaymu sudah dibuat dan masih live 1 jam; retry memakai ulang
    # transaksi yang sama (ipaymu_create_qris reuse), bukan buat baru.
    order["status"] = "awaiting_payment_choice"
    save_orders(orders)
    log("ipaymu QR %s tidak bisa dikirim (trx %s dipertahankan untuk retry)"
        % (order_id, order.get("ipaymu_trx_id")))
    if ADMIN_CHAT_ID:
        send_message(ADMIN_CHAT_ID,
                     "⚠️ QRIS dinamis order %s dibuat tapi gambarnya tidak bisa dikirim. "
                     "Pembeli ditawari QRIS Manual." % order_id)
    return False


def show_karuhun_qris(chat_id, order, orders):
    """QRIS Otomatis via Karuhun (1 Des 2026): buat transaksi Karuhun,
    kirim QR dinamisnya, bot cek otomatis lewat polling. Nominal yang
    dibayar pembeli = target + kode unik Karuhun (tampil di Total
    Bayar). QRIS berlaku 15 menit; kalau kedaluwarsa, pembeli bisa
    buat QRIS baru lewat tombol regen. Balik True kalau QR terkirim
    (status jadi awaiting_karuhun), False kalau gagal.
    (audit 2 Des 2026, T11): token + (qris_string/qris_url/payment_link)
    + amount DIVALIDASI sebelum order disimpan sebagai awaiting_karuhun.
    Kalau ada field hilang/tidak valid, create dianggap gagal (log +
    alert admin, order tetap di awaiting_payment_choice) — jangan sampai
    pembeli menunggu QR yang tidak pernah bisa dibayar. karuhun_expired_at
    baru di-set SETELAH pesan QR terkonfirmasi terkirim; kalau pengiriman
    gagal, token DIPERTAHANKAN (tidak dihapus) supaya retry memakai
    transaksi live yang sama, bukan membuat transaksi kedua.
    (S17): kedaluwarsa diutamakan dari server (expires_at/expired_at/
    ttl_seconds) kalau ada; fallback ke now + TTL. Keduanya di-log."""
    order_id = order["order_id"]
    product_name = order.get("product_name") or "GSuite"
    quantity = order.get("quantity") or 0
    # Hapus pesan pilihan cara bayar supaya tombolnya tidak bisa ditekan lagi.
    choice_id = order.get("qris_buttons_message_id")
    if choice_id:
        delete_message(chat_id, choice_id)
        order["qris_buttons_message_id"] = None
    now = int(time.time())
    # Reuse transaksi live yang sudah dibuat tapi QR-nya gagal terkirim
    # (T11): jangan buat transaksi Karuhun kedua untuk order yang sama.
    token = qr_str = qr_url = pay_url = pay_amount = None
    server_exp = None
    _reuse = False
    _tok = order.get("karuhun_token")
    _created_at = int(order.get("karuhun_created_at") or 0)
    if _tok and order.get("karuhun_qris_string") and _created_at \
            and now - _created_at < KARUHUN_QRIS_TTL:
        token = _tok
        qr_str = order.get("karuhun_qris_string")
        qr_url = order.get("karuhun_qris_url")
        pay_url = order.get("karuhun_payment_link")
        pay_amount = order.get("karuhun_amount")
        server_exp = order.get("karuhun_expires_at_server")
        _reuse = True
        log("karuhun %s: pakai ulang transaksi live %s (QR gagal terkirim sebelumnya)"
            % (order_id, token))
    else:
        if _tok:
            # Token lama sudah kedaluwarsa di server: simpan ke daftar
            # lama (dengan stempel waktu, T10) sebelum membuat yang baru.
            _old = order.get("karuhun_old_tokens") or []
            _old.append({"token": _tok,
                         "amount": order.get("karuhun_amount"),
                         "at": _created_at or now})
            order["karuhun_old_tokens"] = _old[-3:]
        created = karuhun_create_transaction(order)
        if not created.get("ok"):
            log("karuhun create %s gagal: %s" % (order_id, created.get("error")))
            order["status"] = "awaiting_payment_choice"
            order["karuhun_token"] = None
            save_orders(orders)
            if ADMIN_CHAT_ID:
                _note = ("Pembeli ditawari QRIS Manual."
                         if MANUAL_QRIS_ENABLED and not is_manual_qris_paused()
                         else "QRIS Manual sedang tidak tersedia.")
                send_message(ADMIN_CHAT_ID,
                             "⚠️ QRIS dinamis (Karuhun) gagal untuk order %s (%s). %s" % (
                                 order_id, created.get("error"), _note))
            return False
        data = (created.get("json") or {}).get("data") or {}
        token = data.get("token") or data.get("id")
        qr_str = data.get("qris_string")
        qr_url = data.get("qris_url")
        pay_url = data.get("payment_link")
        # Nominal PASTI yang harus dibayar pembeli = target + kode unik.
        # (S5): JANGAN simpan karuhun_amount dari fallback (manual_total
        # = target TANPA kode unik) tanpa validasi terhadap respons
        # Karuhun. Kalau respons tidak membawa amount, create dianggap
        # gagal — nominal yang salah membuat reconcile tidak bisa
        # mencocokkan pembayaran dan pembeli terlihat belum bayar.
        _amt = data.get("amount")
        if not isinstance(_amt, (int, float)) or int(_amt) <= 0:
            log("karuhun create %s: respons tidak membawa amount valid (%r)" % (order_id, _amt))
            order["status"] = "awaiting_payment_choice"
            order["karuhun_token"] = None
            save_orders(orders)
            if ADMIN_CHAT_ID:
                _note = "Pembeli tetap di pilihan bayar."
                send_message(ADMIN_CHAT_ID,
                             "⚠️ QRIS dinamis (Karuhun) gagal untuk order %s: respons Karuhun tidak membawa nominal. "
                             "%s" % (order_id, _note))
            return False
        pay_amount = int(_amt)
        server_exp = _server_expiry_epoch(data)
        # T11: validasi SEBELUM menyimpan awaiting_karuhun. Tanpa token
        # atau tanpa QR/link apa pun, atau nominal tidak valid, pembeli
        # tidak bisa membayar — anggap create gagal.
        if not token or not (qr_str or qr_url or pay_url) \
                or not isinstance(pay_amount, (int, float)) or int(pay_amount) <= 0:
            log("karuhun create %s: respons tidak valid (token=%s, qr=%s, url=%s, link=%s, amount=%s)"
                % (order_id, bool(token), bool(qr_str), bool(qr_url), bool(pay_url), pay_amount))
            order["status"] = "awaiting_payment_choice"
            order["karuhun_token"] = None
            save_orders(orders)
            if ADMIN_CHAT_ID:
                _note = "Pembeli tetap di pilihan bayar."
                send_message(ADMIN_CHAT_ID,
                             "⚠️ QRIS dinamis (Karuhun) gagal untuk order %s: respons Karuhun tidak lengkap "
                             "(token/QR/nominal hilang). %s" % (order_id, _note))
            return False
        # Simpan token + QR + waktu buat SEBELUM mengirim (T11): kalau
        # kirim gagal, retry memakai transaksi live ini (bukan buat baru).
        # Status tetap awaiting_payment_choice sampai QR terkonfirmasi
        # terkirim; karuhun_expired_at baru di-set setelah itu.
        order["karuhun_token"] = token
        order["karuhun_amount"] = int(pay_amount)
        order["karuhun_qris_string"] = qr_str
        order["karuhun_qris_url"] = qr_url
        order["karuhun_payment_link"] = pay_url
        order["karuhun_created_at"] = now
        if server_exp:
            order["karuhun_expires_at_server"] = server_exp
        save_orders(orders)
    # Kedaluwarsa: utamakan server (S17), fallback now + TTL. Log keduanya
    # supaya selisih server-vs-lokal ketahuan.
    exp = server_exp or (now + KARUHUN_QRIS_TTL)
    if server_exp:
        log("karuhun %s: expiry server %s, fallback lokal %s" % (
            order_id, wib_str("%H:%M:%S", server_exp), wib_str("%H:%M:%S", now + KARUHUN_QRIS_TTL)))
    caption = ("💳 Pembayaran QRIS (otomatis)\n"
                   "\n"
                   "Pesanan: %s\n"
                   "Produk: %s - %s akun\n"
                   "\n"
                   "Scan kode QRIS di bawah ini. QRIS berlaku 15 menit.\n"
                   "Bot mengecek pembayaran otomatis, akun langsung dibuat setelah bayar, tanpa kirim bukti.\n"
                   "Bayar dengan nominal yang TEPAT seperti di bawah (termasuk kode uniknya).\n"
                   "\n"
                   "Ketik /batal untuk membatalkan pesanan ini." % (
                       html.escape(order_id), html.escape(product_name), quantity))
    # Countdown (Sendy, 1 Des 2026): simpan caption dasar supaya poller
    # bisa update angka sisa waktu tiap menit; tampilkan 15 menit di awal.
    order["karuhun_caption_base"] = caption
    order["karuhun_countdown_min"] = 15
    caption = caption + "\n\n⏳ Sisa waktu: 15 menit"
    amount_text = ("💰 Total Bayar (Rp):\n"
                   "<pre>%s</pre>" % pay_amount)
    text = caption + "\n\n" + amount_text
    kb = inline_keyboard([
        [("❌ Batalkan", "batalkan")],
    ])
    amt_kb = inline_keyboard([
        [("📋 Salin Nominal", str(pay_amount), "copy")],
    ])
    qr_path = karuhun_qr_image_local(qr_str, order_id)
    if not qr_path and qr_url:
        qr_path = ipaymu_download_qr(qr_url, order_id)
    sent_qr = False
    via_photo = False
    if qr_path:
        _cancel_kb = None
        qris_res = send_photo(chat_id, qr_path, caption=caption,
                              reply_markup=_cancel_kb, parse_mode="HTML")
        try:
            os.remove(qr_path)
        except OSError:
            pass
        if qris_res.get("ok"):
            sent_qr = True
            via_photo = True
            amt_res = send_message(chat_id, amount_text, reply_markup=amt_kb,
                                   parse_mode="HTML")
            order["total_message_id"] = ((amt_res.get("result") or {}).get("message_id")
                                         if amt_res.get("ok") else None)
    if not sent_qr and pay_url:
        qris_res = send_message(
            chat_id, text + "\n\nBuka link bayar: %s" % pay_url,
            reply_markup=kb, parse_mode="HTML")
        if qris_res.get("ok"):
            sent_qr = True
    if sent_qr:
        # Baru sekarang order jadi awaiting_karuhun + expired_at di-set
        # (T11/S17): QR terkonfirmasi terkirim ke pembeli.
        order["status"] = "awaiting_karuhun"
        order["karuhun_token"] = token
        order["karuhun_amount"] = int(pay_amount)
        order["karuhun_expired_at"] = int(exp)
        order["qris_message_id"] = (qris_res.get("result") or {}).get("message_id")
        if via_photo:
            # (3 Des 2026, Sendy): pesan + tombol Batalkan di layar QRIS
            # dihapus. QRIS sudah ada countdown 15 menit yang otomatis
            # membatalkan kalau tidak dibayar, dan order yang belum
            # dibayar tetap bisa dibatalkan lewat /batal / menu order.
            # Jadi tidak ada lagi pesan tombol terpisah di sini.
            order["qris_buttons_message_id"] = None
        else:
            order["qris_buttons_message_id"] = order["qris_message_id"]
        save_orders(orders)
        return True
    # QR tidak bisa dikirim: token DIPERTAHANKAN (T11) supaya retry
    # memakai transaksi live yang sama. Status kembali ke pilihan bayar.
    order["status"] = "awaiting_payment_choice"
    save_orders(orders)
    log("karuhun QR %s tidak bisa dikirim (token %s dipertahankan untuk retry)" % (order_id, token))
    if ADMIN_CHAT_ID:
        _note = "Pembeli ditawari QRIS Manual."
        send_message(ADMIN_CHAT_ID,
                     "⚠️ QRIS dinamis (Karuhun) order %s dibuat tapi gambarnya tidak bisa dikirim. "
                     "Token dipertahankan; pembeli bisa coba lagi tanpa transaksi baru. "
                     "%s" % (order_id, _note))
    return False


def _server_expiry_epoch(data):
    """Ambil kedaluwarsa dari respons server kalau ada (audit 2 Des 2026,
    S17): data.get("expires_at") / "expired_at" (epoch detik/ms atau ISO)
    atau "expires_in_seconds" / "ttl_seconds" (durasi dari sekarang).
    Balik epoch (int) atau None kalau server tidak memberi expiry."""
    if not isinstance(data, dict):
        return None
    for key in ("expires_at", "expired_at"):
        val = data.get(key)
        if val is None:
            continue
        if isinstance(val, (int, float)) and val > 0:
            return int(_normalize_epoch_ts(val))
        if isinstance(val, str) and val.strip():
            try:
                from datetime import datetime, timezone
                s = val.strip()
                if s.endswith("Z"):
                    s = s[:-1] + "+00:00"
                dt = datetime.fromisoformat(s)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return int(dt.timestamp())
            except Exception:
                continue
    for key in ("expires_in_seconds", "ttl_seconds"):
        val = data.get(key)
        if isinstance(val, (int, float)) and val > 0:
            return int(time.time()) + int(val)
    return None


def show_static_qris(chat_id, order, orders):
    """QRIS Manual (statis): kirim foto QRIS statis, pembeli kirim
    screenshot bukti bayar, admin konfirmasi, baru akun dibuat."""
    order_id = order["order_id"]
    product_name = order.get("product_name") or "GSuite"
    quantity = order.get("quantity") or 0
    manual_total = order.get("manual_total") or order.get("sell_total") or 0
    # Kunci cadangan dompet (perawatan 18 Des 2026 pagi): jalur
    # Manual dormant ini tidak boleh jadi celah memakai cadangan
    # dompet kalau diaktifkan lagi selama kunci aktif, PO maupun
    # biasa, sama seperti QRIS Otomatis.
    if _wallet_reserve_lock_blocked(chat_id, order):
        order["status"] = "awaiting_payment_choice"
        save_orders(orders)
        return
    # Gerbang stok (audit mendalam 7 Des 2026, #7): QRIS Manual
    # sebelumnya TANPA gerbang stok sama sekali — pembeli bisa kirim
    # bukti bayar untuk stok yang sudah habis, lalu admin harus
    # menolak manual. Jalur ini dormant (MANUAL_QRIS_ENABLED=false),
    # tapi gerbang tetap dipasang supaya kalau diaktifkan lagi tidak
    # ada celah. Disamakan dengan gerbang dinamis: available + stok
    # live (saldo live − cadangan PO) + _resolve_tipe strict untuk
    # Regular. Pre-Order (is_po) dan produk pre_order (GXP):
    # gerbang dilewati, seperti jalur dinamis.
    if not order.get("is_po"):
        _products = get_products(force=True)
        _product = find_product(_products, order.get("product")) if _products else None
        if _product is None:
            send_message(chat_id, "Katalog sedang tidak bisa dimuat. Coba lagi sebentar lagi.")
            return
        if not _product.get("available"):
            send_message(chat_id, "⚠️ %s sedang maintenance, tidak bisa dibeli." % (
                _product.get("name") or product_name))
            order["status"] = "cancelled"
            save_orders(orders)
            if order.get("product") in PO_REGULAR_PRODUCTS:
                _show_order_screen_for_order(chat_id, order)
            return
        if not _product.get("pre_order"):
            _acc = mm_get_account()
            if not _acc.get("ok"):
                send_message(chat_id, "Saldo supplier sedang tidak bisa dicek. Coba lagi sebentar lagi.")
                return
            _live = ((_acc.get("json") or {}).get("data") or {}).get("balance") or 0
            _free = max(0, int(_live) - po_committed_modal(
                exclude_order_id=order_id,
                before_created_at=order.get("created_at")))
            if order.get("product") in PO_REGULAR_PRODUCTS:
                _resolved, _switched = _resolve_tipe(
                    _product, quantity, order.get("tipe") or "urut", _free,
                    strict=True)
                # 7 Des 2026: domain yang dikunci pembeli sudah
                # terbukti kering untuk jumlah ini -> jalankan jalur
                # maintenance yang sama (popup + layar order Habis).
                if _resolved is not None and _domain_cap_blocks(
                        order.get("product"),
                        order.get("domain"), quantity):
                    if _domain_auto_available(
                            _product, order.get("domain"), quantity,
                            _free):
                        order["status"] = "awaiting_payment_choice"
                        save_one_order(order)
                        _send_domain_auto_direction(
                            chat_id, order_id, order.get("domain"),
                            quantity)
                        return
                    _resolved = None
                    _switched = None
                if _resolved is None:
                    _answer_maintenance_popup(
                        _product.get("name") or product_name)
                    order["status"] = "cancelled"
                    save_orders(orders)
                    _show_order_screen_for_order(chat_id, order)
                    return
                if _switched:
                    order["tipe"] = _resolved
                    save_one_order(order)
                    _send_tipe_switch_line(chat_id, order, _switched)
            elif effective_stock(_product, _free, order.get("tipe")) < quantity:
                send_message(chat_id, "⚠️ %s sedang HABIS. Coba lagi nanti." % product_name)
                order["status"] = "cancelled"
                save_orders(orders)
                return
    # Hapus pesan pilihan cara bayar supaya tombolnya tidak bisa ditekan lagi.
    choice_id = order.get("qris_buttons_message_id")
    if choice_id:
        delete_message(chat_id, choice_id)
        order["qris_buttons_message_id"] = None
    order["status"] = "awaiting_proof"
    save_orders(orders)
    qris = QRIS_STATIC_TEXT or ""
    # Nominal Total Bayar TIDAK ditaruh di caption foto: <pre> di caption
    # foto tidak bisa diklik untuk salin di HP Android (Sendy 1 Des 2026,
    # video: 4210 diketuk tapi tidak tersalin). Nominal dikirim sebagai
    # pesan TEKS terpisah sesudah foto, di situ <pre> bisa diklik salin.
    # Nominal tetap tampil SATU kali (hanya di pesan teks itu).
    caption = ("💳 Pembayaran QRIS\n"
               "\n"
               "Pesanan: %s\n"
               "Produk: %s - %s akun\n"
               "\n"
               "Scan kode QRIS, lalu kirim screenshot bukti bayar di chat ini.\n"
               "Admin akan konfirmasi, baru bot buatkan akun otomatis.\n"
               "QRIS dicek manual oleh admin.\n"
               "\n"
               "Ketik /batal untuk membatalkan pesanan ini." % (
                   html.escape(order_id), html.escape(product_name), quantity))
    amount_text = ("💰 Total Bayar (Rp):\n"
                   "<pre>%s</pre>" % manual_total)
    if not QRIS_STATIC_TEXT:
        caption += "\n\nTeks QRIS:\n%s" % qris
    kb = inline_keyboard([
        [("✅ Saya Sudah Bayar", "sudah_bayar", "success")],
        [("❌ Batalkan", "batalkan", "danger")],
    ])
    # Tombol salin nominal (copy_text, Bot API 7.0+): ketuk langsung
    # menyalin angka. WAJIB ada, karena di HP Android blok kode <pre>
    # TIDAK punya ikon salin dan tidak bisa diklik salin (Sendy 1 Des
    # 2026, screenshot). Tanpa tombol ini nominal tidak bisa disalin
    # sama sekali di Android.
    amt_kb = inline_keyboard([
        [("📋 Salin Nominal", str(manual_total), "copy")],
    ])
    # Kirim gambar QRIS sebagai foto kalau file qris.jpg/png ada di folder
    # bot, supaya pembeli bisa scan. Kalau tidak ada, kirim teks saja.
    # Simpan message_id foto QRIS + pesan tombolnya di order, supaya
    # saat pembeli batal, foto QRIS bisa dihapus/dipudarkan (fade_qris),
    # bukan dibiarkan tetap bisa di-scan.
    qris_res = send_qris_photo(chat_id, caption, parse_mode="HTML")
    if qris_res.get("ok"):
        order["qris_message_id"] = (qris_res.get("result") or {}).get("message_id")
        amt_res = send_message(chat_id, amount_text, reply_markup=amt_kb,
                               parse_mode="HTML")
        order["total_message_id"] = ((amt_res.get("result") or {}).get("message_id")
                                     if amt_res.get("ok") else None)
        btn_res = send_message(chat_id, "Tekan tombol di bawah kalau sudah transfer.",
                               reply_markup=kb)
        order["qris_buttons_message_id"] = (btn_res.get("result") or {}).get("message_id")
    else:
        # Foto gagal: kirim semuanya sebagai pesan TEKS (di situ <pre>
        # bisa diklik salin), jadi nominal tetap ada dan bisa disalin.
        txt_res = send_message(chat_id, caption + "\n\n" + amount_text,
                               reply_markup=kb, parse_mode="HTML")
        order["qris_message_id"] = (txt_res.get("result") or {}).get("message_id")
        order["qris_buttons_message_id"] = order["qris_message_id"]
    save_orders(orders)


def crypto_qr_image_local(address, order_id):
    """Buat gambar QR dari alamat deposit crypto (segno), sama
    polanya dengan ipaymu_qr_image_local."""
    if not address:
        return None
    try:
        import segno
    except ImportError:
        log("segno belum terpasang, QR crypto tidak bisa dibuat lokal")
        return None
    try:
        path = os.path.join(tempfile.gettempdir(),
                            "crypto_qr_%s.png" % order_id)
        segno.make(address, error="m").save(path, scale=8, border=2)
        return path
    except Exception as e:
        log("crypto buat QR lokal %s gagal: %s" % (order_id, e))
        return None


def _crypto_stock_gate(chat_id, order, orders=None):
    """Gerbang stok live untuk crypto (audit 2 Des 2026, T13).
    Audit mendalam 7 Des 2026, #1: gerbang ini sebelumnya hanya
    memakai stok total + snapshot saldo mentah — tanpa strict,
    tanpa per-tipe, tanpa cadangan PO — jadi pembeli crypto bisa
    lolos untuk tipe yang stoknya tidak ada (kasus yang sama dengan
    6 Des 21:58 WIB di jalur QRIS). Sekarang disamakan dengan
    gerbang dinamis show_dynamic_qris: saldo live mm_get_account()
    dikurangi cadangan PO, lalu _resolve_tipe strict untuk Regular
    (kunci campuran). Pre-Order (is_po) dan produk pre_order (GXP):
    gerbang dilewati, seperti jalur dinamis. Pesan HABIS panjang
    DIHAPUS 6 Des 2026 (Tipe Otomatis + PO Regular). Pengaman
    Maintenance (Sendy, 6 Des 2026 01:57 WIB): Regular yang stoknya
    habis — popup alert ala MM + order dibatalkan + layar order
    tampil ulang (Habis + tombol Pre-Order). Maintenance / produk
    tanpa PO: pesan pendek + order dibatalkan."""
    # Kunci cadangan dompet (perawatan 18 Des 2026 pagi): crypto
    # dormant tidak boleh jadi celah memakai cadangan dompet kalau
    # diaktifkan lagi selama kunci aktif, PO maupun biasa.
    if _wallet_reserve_lock_blocked(chat_id, order):
        order["status"] = "awaiting_payment_choice"
        save_one_order(order)
        return False
    if order.get("is_po"):
        return True
    products = get_products(force=True)
    if products is None:
        send_message(chat_id, "Katalog sedang tidak bisa dimuat. Coba lagi sebentar lagi.")
        return False
    product = find_product(products, order.get("product"))
    if not product or not product.get("available"):
        order["status"] = "cancelled"
        save_one_order(order)
        send_message(chat_id, "⚠️ %s sedang maintenance, tidak bisa dibeli." % (
            (product or {}).get("name") or order.get("product_name") or "Produk"))
        if order.get("product") in PO_REGULAR_PRODUCTS:
            _show_order_screen_for_order(chat_id, order)
        return False
    if product.get("pre_order"):
        return True
    # Saldo live (fail-closed: kalau tidak bisa dibaca, jangan
    # tawarkan crypto — pembeli bisa bayar untuk stok yang tidak
    # bisa dibuktikan).
    acc = mm_get_account()
    if not acc.get("ok"):
        send_message(chat_id, "Saldo supplier sedang tidak bisa dicek. Coba lagi sebentar lagi.")
        return False
    _live = ((acc.get("json") or {}).get("data") or {}).get("balance") or 0
    _free = max(0, int(_live) - po_committed_modal(
        exclude_order_id=order.get("order_id"),
        before_created_at=order.get("created_at")))
    _qty = int(order.get("quantity") or 0)
    if order.get("product") in PO_REGULAR_PRODUCTS:
        _resolved, _switched = _resolve_tipe(
            product, _qty, order.get("tipe") or "urut", _free, strict=True)
        if _resolved is None:
            _answer_maintenance_popup(
                product.get("name") or order.get("product_name") or "Produk")
            order["status"] = "cancelled"
            save_one_order(order)
            _show_order_screen_for_order(chat_id, order)
            return False
        if _switched:
            order["tipe"] = _resolved
            save_one_order(order)
            _send_tipe_switch_line(chat_id, order, _switched)
        return True
    if effective_stock(product, _free, order.get("tipe")) < _qty:
        order["status"] = "cancelled"
        save_one_order(order)
        send_message(chat_id, "⚠️ %s sedang HABIS. Coba lagi nanti." % (
            order.get("product_name") or "Produk"))
        return False
    return True


def show_crypto_choices(chat_id, order, orders):
    """Pilih jaringan crypto: 4 pilihan Sendy (USDT BNB, USDT
    Polygon, USDT Arbitrum, USDC Base). Hanya yang aktif di 2328
    dan minimal depositnya terpenuhi yang tampil. Balik True kalau
    ada pilihan, False kalau tidak ada (pemanggil kembali ke pilihan
    cara bayar)."""
    order_id = order["order_id"]
    # Gerbang stok live (T13): jangan tawarkan crypto kalau stok habis.
    # Kalau gerbang membatalkan order (Pengaman Maintenance: popup +
    # layar order Habis + Pre-Order), cukup berhenti, tanpa pesan
    # tambahan.
    if not _crypto_stock_gate(chat_id, order, orders):
        return False
    # Audit mendalam 7 Des 2026, S10: gerbang lolos — jawab callback
    # polos SEKARANG (sebelum hitung tarif + kirim pilihan yang
    # lambat). Popup maintenance di gerbang tetap bisa menang kalau
    # gerbang gagal. No-op kalau bukan dari callback.
    _answer_callback_plain_once()
    choice_id = order.get("qris_buttons_message_id")
    if choice_id:
        delete_message(chat_id, choice_id)
        order["qris_buttons_message_id"] = None
    amount_usd = pay2328_usd_amount(order)
    directions = pay2328_directions()
    rows = []
    for key, cur, hint, label in CRYPTO_CHOICES:
        d, _ = _pay2328_resolve_choice(key, directions)
        if not d:
            continue
        try:
            min_dep = float(d.get("min_deposit") or 0)
        except (TypeError, ValueError):
            min_dep = 0
        if min_dep and amount_usd < min_dep:
            continue
        rows.append([("🪙 %s" % label, "pay:2328:%s:%s" % (order_id, key))])
    if not rows:
        send_message(chat_id,
                     "🪙 Pembayaran crypto belum bisa untuk pesanan ini.\n\n"
                     "Total pesanan sekitar $%.2f, di bawah minimal deposit "
                     "jaringan crypto. Naikkan jumlah akun atau pakai QRIS." % amount_usd,
                     reply_markup=inline_keyboard([
                         [("⚡ QRIS 2", "pay:auto:%s" % order_id, "success")],
                         [("💳 QRIS Manual", "pay:manual:%s" % order_id, "primary")],
                         [("❌ Batalkan", "batalkan", "danger")],
                     ]))
        return False
    text = ("🪙 Pilih Jaringan Crypto\n\n"
            "Pesanan: %s\n"
            "Produk: %s - %s akun\n"
            "Perkiraan total: $%.2f (jumlah pasti tampil setelah invoice dibuat)\n\n"
            "Kirim coin di jaringan yang dipilih. Salah jaringan, dana hilang." % (
                order_id, order.get("product_name"), order.get("quantity"), amount_usd))
    rows.append([("⬅️ Kembali", "pay:back:%s" % order_id)])
    res = send_message(chat_id, text, reply_markup=inline_keyboard(rows))
    if res.get("ok"):
        order["qris_buttons_message_id"] = (res.get("result") or {}).get("message_id")
        save_orders(orders)
    return True


def show_crypto_payment(chat_id, order, orders, choice_key):
    """Buat invoice H2H 2328 untuk jaringan yang dipilih, kirim QR
    alamat + instruksi. Balik True kalau invoice terkirim (status
    jadi awaiting_2328), False kalau gagal (status kembali ke
    awaiting_payment_choice, pemanggil tawarkan pilihan lain).
    (T14): order yang SUDAH punya invoice live (pay2328_uuid belum
    kedaluwarsa) TIDAK boleh ganti jaringan — tampilkan ulang invoice
    yang sudah ada, bukan buat invoice kedua. (T13): gerbang stok
    live di awal, seperti show_dynamic_qris."""
    order_id = order["order_id"]
    product_name = order.get("product_name") or "GSuite"
    quantity = order.get("quantity") or 0
    # Gerbang stok live (T13). Kalau gerbang membatalkan order
    # (Pengaman Maintenance: popup + layar order Habis + Pre-Order),
    # balik False — pemanggil melihat status cancelled dan diam
    # (tidak kirim pesan fallback crypto).
    if not _crypto_stock_gate(chat_id, order, orders):
        return False
    # Audit mendalam 7 Des 2026, S10: gerbang lolos — jawab callback
    # polos SEKARANG (sebelum buat invoice 2328 yang lambat).
    # Popup maintenance di gerbang tetap bisa menang kalau gerbang
    # gagal. No-op kalau bukan dari callback.
    _answer_callback_plain_once()
    # Jangan ganti jaringan kalau invoice live sudah ada (T14):
    # tampilkan ulang invoice yang sudah ada.
    _now = int(time.time())
    if order.get("pay2328_uuid") and order.get("pay2328_expired_at") \
            and _now < int(order["pay2328_expired_at"]) - 60 \
            and order.get("pay2328_address"):
        log("2328 %s: invoice %s masih live, tampilkan ulang (tolak ganti jaringan)"
            % (order_id, order["pay2328_uuid"]))
        order["status"] = "awaiting_2328"
        save_orders(orders)
        return _send_2328_invoice(chat_id, order, orders)
    choice_id = order.get("qris_buttons_message_id")
    if choice_id:
        delete_message(chat_id, choice_id)
        order["qris_buttons_message_id"] = None
    created = pay2328_create_payment(order, choice_key)
    if not created.get("ok"):
        log("2328 create %s gagal: %s" % (order_id, created.get("error")))
        order["status"] = "awaiting_payment_choice"
        save_orders(orders)
        if ADMIN_CHAT_ID:
            send_message(ADMIN_CHAT_ID,
                         "⚠️ Crypto 2328 gagal untuk order %s (%s). "
                         "Pembeli ditawari pilihan lain." % (
                             order_id, created.get("error")))
        return False
    payment = created["payment"]
    label = created.get("label") or choice_key
    network = payment.get("network") or ""
    currency = payment.get("payer_currency") or ""
    payer_amount = payment.get("payer_amount") or ""
    address = payment.get("address") or ""
    order["status"] = "awaiting_2328"
    order["pay2328_uuid"] = payment.get("uuid")
    order["pay2328_address"] = address
    order["pay2328_payer_amount"] = payer_amount
    order["pay2328_currency"] = currency
    order["pay2328_network"] = network
    order["pay2328_label"] = label
    # Kedaluwarsa dari invoice server (T14/S17), bukan now + 3600 buta.
    order["pay2328_expired_at"] = int(created.get("expired_at") or (_now + 3600))
    save_orders(orders)
    return _send_2328_invoice(chat_id, order, orders)


def _send_2328_invoice(chat_id, order, orders):
    """Kirim/tampilkan ulang invoice crypto yang tersimpan di order
    (alamat, jumlah, jaringan, label, batas bayar). Dipakai baik
    setelah invoice baru dibuat maupun saat menampilkan ulang invoice
    live yang sudah ada (T14). Balik True kalau terkirim."""
    order_id = order["order_id"]
    product_name = order.get("product_name") or "GSuite"
    quantity = order.get("quantity") or 0
    label = order.get("pay2328_label") or ""
    network = order.get("pay2328_network") or ""
    currency = order.get("pay2328_currency") or ""
    payer_amount = order.get("pay2328_payer_amount") or ""
    address = order.get("pay2328_address") or ""
    exp_wib = wib_str("%d %b %Y, %H:%M WIB", order.get("pay2328_expired_at") or 0)
    amount_txt = _fmt_crypto(payer_amount, currency)
    text = ("🪙 Pembayaran Crypto\n"
            "\n"
            "Pesanan: %s\n"
            "Produk: %s - %s akun\n"
            "Jaringan: %s (%s)\n"
            "Jumlah: %s\n"
            "Alamat:\n"
            "%s\n"
            "\n"
            "Kirim %s sesuai jumlah di atas, di jaringan %s.\n"
            "⚠️ Salah jaringan, dana hilang dan tidak bisa kembali.\n"
            "Batas bayar: %s\n"
            "Bot mengecek pembayaran otomatis, akun langsung dibuat setelah bayar." % (
                order_id, product_name, quantity, label, network,
                amount_txt, address, amount_txt, network, exp_wib))
    kb = inline_keyboard([
        [("🔍 Cek Status", "2328check:%s" % order_id, "primary")],
        [("❌ Batalkan", "batalkan", "danger")],
    ])
    # Kirim QR alamat (segno lokal) dulu; kalau gagal, kirim teks saja.
    # Pola sama dengan QRIS dinamis: tombol hidup di pesan terpisah.
    qr_path = crypto_qr_image_local(address, order_id)
    sent = False
    if qr_path:
        res = send_photo(chat_id, qr_path, caption=text)
        try:
            os.remove(qr_path)
        except OSError:
            pass
        if res.get("ok"):
            sent = True
            order["qris_message_id"] = (res.get("result") or {}).get("message_id")
            btn_res = send_message(
                chat_id,
                "Tekan Cek Status kalau sudah bayar, atau Batalkan kalau tidak jadi.",
                reply_markup=kb)
            order["qris_buttons_message_id"] = (btn_res.get("result") or {}).get("message_id")
    if not sent:
        res = send_message(chat_id, text, reply_markup=kb)
        if res.get("ok"):
            sent = True
            order["qris_message_id"] = (res.get("result") or {}).get("message_id")
            order["qris_buttons_message_id"] = order["qris_message_id"]
    if sent:
        save_orders(orders)
        return True
    order["status"] = "awaiting_payment_choice"
    save_orders(orders)
    log("2328 QR %s tidak bisa dikirim" % order_id)
    if ADMIN_CHAT_ID:
        send_message(ADMIN_CHAT_ID,
                     "⚠️ Invoice crypto order %s dibuat tapi instruksinya "
                     "tidak bisa dikirim. Pembeli ditawari pilihan lain." % order_id)
    return False


# Cooldown notifikasi admin "saldo reseller kurang" (Sendy 1 Des 2026):
# pembeli yang spam retry (mis. @Chintyadevi08, 5x dalam 10 menit)
# bikin chat admin kebanjiran notif yang sama. Admin cukup dikabari
# sekali per pembeli+produk per jam; pembeli tetap dikasih tahu tiap
# kali dia coba. Disimpan di memori saja (reset kalau bot restart,
# itu tidak apa-apa: habis restart satu notif wajar).
_balance_notify_at = {}
BALANCE_NOTIFY_COOLDOWN = 3600  # detik (1 jam)
# Cooldown per produk untuk peringatan "harga jual <= modal live" (S22).
_SELL_BELOW_MODAL_ALERT = {}
# Rekam admin alert "MM_API_KEY hilang" (S10): terakhir dikirim, throttle 1 jam.
_MM_KEY_ALERT_AT = [0]
# Rekam admin alert "sync saldo basi" (S3): terakhir dikirim, throttle 1 jam.
_BALANCE_STALE_ALERT_AT = [0]
# Snapshot saldo dianggap basi setelah 10 menit (S3).
BALANCE_STALE_SECONDS = 600


def create_order_and_show_qris(chat_id, username, is_po=False, show_payment=True,
                               skip_coupon=False):
    """Buat order lalu tampilkan pilihan cara bayar. is_po=True kalau
    pembeli menekan tombol Pre-Order (PO Regular, Sendy 6 Des 2026):
    gerbang stok + saldo dilewati, order masuk antrean PO setelah
    bayar. Kalau stok ternyata cukup, PO berubah jadi order biasa
    (beli langsung kalau stok ada, PO kalau habis). show_payment=False
    (langganan otomatis, Sendy 7 Des 2026): order langsung dibayar
    dari saldo oleh pemanggil, layar pilih bayar tidak ditampilkan.
    skip_coupon: DIABAIKAN (dulu langganan melewatkan kupon/voucher;
    diskon lama dihapus 9 Des 2026, jadi tidak ada lagi yang
    dilewatkan). Balik dict order yang dibuat, atau None kalau
    order tidak jadi dibuat."""
    draft = get_state(chat_id).get("draft") or {}
    product_id = draft.get("product")
    quantity = draft.get("quantity")
    if not product_id or not quantity:
        send_message(chat_id, "Pilih paket dulu dari Beli Gsuite.",
                     reply_markup=main_menu_keyboard(chat_id))
        return
    orders = load_orders()
    existing = find_pending_order(orders, chat_id)
    if existing:
        label = STATUS_LABEL.get(existing["status"], existing["status"])
        if existing["status"] == "awaiting_payment_choice":
            hint = "Pilih dulu cara bayarnya, atau /batal untuk membatalkan."
        else:
            hint = "Kirim bukti bayar, atau /batal untuk membatalkan."
        send_message(chat_id, "Kamu masih punya pesanan %s (%s) yang belum selesai.\n%s" % (
            existing["order_id"], label, hint))
        return
    products = get_products(force=True)
    product = find_product(products, product_id) if products else None
    if not product:
        send_message(chat_id, "Katalog sedang tidak bisa dimuat. Coba lagi sebentar lagi.")
        return
    # Minimum ikut API MM: Regular 10 akun (min_quantity 10, kelipatan
    # 10), Hotmail 200 akun, GXP GPY 20 akun. Dicek lagi di sini
    # sebagai pertahanan terakhir, selain validasi saat pilih jumlah
    # dan saat ketik manual.
    if product_id == GACHA_PRODUCT_ID:
        min_qty = MIN_GACHA_QTY
        if quantity not in GACHA_QUANTITIES:
            send_message(chat_id, "Jumlah GSuite Gacha hanya bisa %s akun." % (
                "/".join(str(q) for q in GACHA_QUANTITIES)))
            return
    elif product_id == "gxp_gpy":
        min_qty = MIN_GXP_QTY
    elif product_id == "hotmail":
        min_qty = MIN_HOTMAIL_QTY
    else:
        min_qty = MIN_GSUITE_QTY
    if quantity < min_qty:
        send_message(chat_id, "Minimal pembelian %s adalah %s akun (kamu minta %s).\n"
                     "Pilih jumlah %s atau lebih." % (
                         product.get("name"), min_qty, quantity, min_qty))
        return
    if is_paused(product_id):
        send_message(chat_id, "⏸ %s sedang dijeda oleh admin, belum bisa dibeli.\n"
                     "Coba lagi nanti atau cek paket lain." % product.get("name"))
        return
    prefs = get_prefs(chat_id)
    # Tipe Otomatis + Pre-Order Regular (Sendy, 6 Des 2026): pesan
    # HABIS panjang DIHAPUS — tidak ada lagi angka stok, "minimum
    # order", sebutan durasi lain, atau suruhan cek stok.
    # - Produk maintenance: tolak dengan pesan pendek.
    # - Produk habis (stok katalog < jumlah): kalau PO, lanjut
    #   (gerbang dilewati, PO memang bayar dulu); kalau bukan PO,
    #   tampilkan lagi layar order (tombolnya sudah Pre-Order),
    #   TANPA pesan baru. Hotmail (tanpa PO): pesan pendek.
    # - Satu tipe habis: pindah otomatis ke satunya + SATU baris
    #   pendek tebal-miring sebagai pesan bawah (sekali per order).
    # - Kedua tipe habis: sama seperti produk habis (PO / layar order).
    _is_po_regular = bool(is_po) and product_id in PO_REGULAR_PRODUCTS
    # Prioritas Pre-Order (Sendy 14 Des 2026): selama masih ada
    # antrean PO berbayar untuk produk ini, order baru TIDAK boleh
    # menyalip mengambil stok restock — order baru ikut antre
    # Pre-Order di belakang mereka.
    _po_queue_ahead = (product_id in PO_REGULAR_PRODUCTS
                       and product_id in _po_ahead_pids(orders))
    if _po_queue_ahead:
        _is_po_regular = True
    if not product.get("available"):
        send_message(chat_id, "⚠️ %s sedang maintenance, tidak bisa dibeli." % (
            product.get("name") or product_id))
        return
    if not product.get("pre_order") and (product.get("stock") or 0) < quantity:
        if _is_po_regular:
            pass  # PO: gerbang stok dilewati
        elif product_id in PO_REGULAR_PRODUCTS:
            # Pengaman Maintenance (Sendy, 6 Des 2026 01:57 WIB):
            # popup alert ala MM + layar order tampil ulang (Habis +
            # tombol Pre-Order). Order TIDAK dibuat, pembeli tidak
            # bisa bayar untuk stok yang tidak ada.
            _answer_maintenance_popup(product.get("name") or product_id)
            show_gsuite_order(chat_id, qty=quantity,
                              dur=draft.get("dur") or "7",
                              tipe=draft.get("tipe") or "otomatis")
            return
        else:
            send_message(chat_id, "⚠️ %s sedang HABIS. Coba lagi nanti." % (
                product.get("name") or product_id))
            return
    # Gerbang per tipe: stok katalog adalah max lintas tipe, jadi
    # order Berurut bisa lolos padahal tipe Urut stoknya kurang.
    # Sekarang bukan ditolak — Tipe Otomatis memindahkan ke tipe
    # satunya (gerbang yang sama ada di show_dynamic_qris dan
    # pay_with_balance sebagai pertahanan kedua dan ketiga).
    _selected_tipe = draft.get("tipe") or prefs.get("tipe") or "otomatis"
    _resolved_tipe = _selected_tipe
    _switched_from = None
    if not product.get("pre_order"):
        _resolved_tipe, _switched_from = _resolve_tipe(
            product, quantity, _selected_tipe, _available_reseller_balance(),
            strict=True)
        # Audit mendalam kedua 7 Des 2026, #9: snapshot saldo bisa
        # basi s.d. 10 menit — kalau dengan snapshot kedua tipe
        # habis, coba sekali lagi dengan saldo live sebelum order
        # jadi PO / ditolak HABIS (order yang sebenarnya bisa
        # langsung dibeli jangan jadi PO). Gagal baca live -> tetap
        # keputusan lama.
        if _resolved_tipe is None:
            _acc9 = mm_get_account()
            if _acc9.get("ok"):
                _live9 = max(0, int(((_acc9.get("json") or {}).get("data") or {}).get("balance") or 0)
                             - po_committed_modal(before_created_at=int(time.time())))
                _resolved_tipe, _switched_from = _resolve_tipe(
                    product, quantity, _selected_tipe, _live9, strict=True)
        # 7 Des 2026: domain yang dikunci pembeli sudah terbukti
        # kering untuk jumlah ini -> perlakukan seperti kedua tipe
        # habis (popup + layar order Habis + Pre-Order). PO yang
        # dibuat sengaja tetap lolos (pembeli memang mau antre).
        if (_resolved_tipe is not None and _domain_cap_blocks(
                product_id,
                prefs.get("domain") or "otomatis", quantity)):
            if _domain_auto_available(
                    product, prefs.get("domain"), quantity,
                    _available_reseller_balance()):
                send_message(
                    chat_id,
                    _domain_auto_text(prefs.get("domain"), quantity),
                    reply_markup=inline_keyboard([
                        [("🔄 Ganti ke Otomatis", "domain_auto_screen",
                          "success")],
                        [("⏳ Tetap tunggu %s" % prefs.get("domain"),
                          "domain_keep_screen", "primary")],
                    ]))
                return
            _resolved_tipe = None
            _switched_from = None
        if _resolved_tipe is None:
            if _is_po_regular:
                pass  # PO: kedua tipe habis, tetap antre
            elif product_id in PO_REGULAR_PRODUCTS:
                # Pengaman Maintenance (Sendy, 6 Des 2026 01:57 WIB):
                # kedua tipe habis = produk maintenance untuk jumlah
                # ini. Popup alert ala MM + layar order tampil ulang
                # (Habis + tombol Pre-Order). Order TIDAK dibuat.
                _answer_maintenance_popup(product.get("name") or product_id)
                show_gsuite_order(chat_id, qty=quantity,
                                  dur=draft.get("dur") or "7",
                                  tipe=draft.get("tipe") or "otomatis")
                return
            else:
                send_message(chat_id, "⚠️ %s sedang HABIS. Coba lagi nanti." % (
                    product.get("name") or product_id))
                return
        elif _switched_from:
            # Pindah otomatis: kirim baris pendek sekali (pesan
            # bawah); order yang dibuat menandai sudah dikabari
            # supaya gerbang QRIS tidak mengirimnya dua kali.
            send_message(chat_id, _tipe_switch_line(_switched_from))
    # PO jadi order biasa kalau stok ternyata cukup (Sendy, 6 Des
    # 2026 01:30 WIB): Regular = beli langsung kalau stok ada, PO
    # kalau habis. Jadi is_po final hanya True kalau stok
    # benar-benar tidak cukup untuk order ini.
    _final_is_po = bool(_is_po_regular) and (
        _resolved_tipe is None or _po_queue_ahead)
    # Tipe yang disimpan di order: tipe konkret yang dipakai (hasil
    # resolusi); kalau PO (kedua tipe habis), tipe PILIHAN pembeli —
    # PO Otomatis dicatat tetap "otomatis" (Sendy, 6 Des 2026 03:08
    # WIB), BUKAN jatuh ke "urut", supaya sapuan bisa kirim tipe
    # mana dulu yang ready. Tanpa ini PO Otomatis stuck menunggu
    # Urut saja.
    _order_tipe = (_selected_tipe if _po_queue_ahead
                   else _resolved_tipe if _resolved_tipe is not None
                   else _selected_tipe)
    # Cek saldo reseller DULU sebelum QRIS tampil: kalau saldo kurang,
    # pembeli tidak boleh sampai bayar. Dulu cek ini hanya ada saat admin
    # konfirmasi, sesudah pembeli transfer, jadi uang pembeli bisa nyangkut.
    # Pre-Order Regular (Sendy, 6 Des 2026): gerbang saldo DILEWATI —
    # PO memang bayar dulu, dipenuhi belakangan saat saldo cukup;
    # sapuan yang kabari admin kalau saldo kurang saat giliran tiba.
    # Order biasa: saldo yang bebas dipakai = saldo live - cadangan
    # modal PO, supaya saldo yang dibutuhkan PO yang sudah dibayar
    # tidak dipakai order biasa yang masuk belakangan.
    modal_total = (product.get("price_per_account") or 0) * quantity
    if _final_is_po:
        acc = None
    else:
        acc = mm_get_account()
    if acc is None:
        pass  # PO: lanjut tanpa cek saldo reseller
    elif acc.get("ok"):
        balance = ((acc.get("json") or {}).get("data") or {}).get("balance") or 0
        # Kunci cadangan dompet sementara (18 Des 2026): saldo bebas
        # order QRIS baru = saldo - cadangan PO - cadangan dompet.
        _lock_modal = _wallet_reserve_lock_modal()
        if balance - po_committed_modal() - _lock_modal < modal_total:
            # Sendy 1 Des 2026: jangan sebut angka (tidak konsisten
            # dengan saldo live MM); cukup kalimat ini.
            send_message(chat_id, "kamu melebihi batas pembelian, tolong kurangi jumlah orderan, ya",
                         reply_markup=main_menu_keyboard(chat_id))
            if ADMIN_CHAT_ID:
                # Cooldown: jangan spam admin kalau pembeli yang sama
                # retry berkali-kali; cukup sekali per jam.
                key = (chat_id, product_id)
                now = time.time()
                last = _balance_notify_at.get(key) or 0
                if now - last >= BALANCE_NOTIFY_COOLDOWN:
                    _balance_notify_at[key] = now
                    send_message(ADMIN_CHAT_ID, "⛔ Pembeli (chat %s) mau order %s - %s akun, tapi saldo reseller kurang: %s, butuh %s.%s\n"
                                 "Topup dulu di portal, baru pembeli bisa order." % (
                                     chat_id, product.get("name"), quantity,
                                     rp(balance), rp(modal_total),
                                     (" (kunci cadangan dompet %s aktif)"
                                      % rp(_lock_modal)) if _lock_modal else ""))
            return
    else:
        err = ((acc.get("json") or {}).get("error") or {})
        send_message(chat_id, "Saldo supplier sedang tidak bisa dicek (%s %s).\n"
                     "Coba lagi sebentar lagi, jangan transfer dulu." % (
                         err.get("code"), err.get("message")),
                     reply_markup=main_menu_keyboard(chat_id))
        return
    # Audit mendalam 7 Des 2026, S10: semua gerbang lolos — jawab
    # callback polos SEKARANG (sebelum hitung harga + buat QRIS yang
    # lambat). Popup maintenance di atas tetap bisa menang kalau
    # gerbang gagal. No-op kalau bukan dari callback.
    _answer_callback_plain_once()
    # Harga jual flat untuk semua pengguna (Sendy 9 Des 2026: promo
    # 10 pcs + tier lama dihapus). Prices are frozen on the order
    # (sell_each / sell_total / manual_total / pay_total /
    # price_tier="new") so the payable total, QRIS, and admin
    # notification stay consistent. Modal does NOT change (balance
    # checks still use modal).
    sell_each = sell_price_for_user(product_id, quantity, chat_id)
    if sell_each is None:
        sell_each = product.get("price_per_account") or 0
    # Diskon Setia bertingkat (Sendy 12 Des 2026): base_total =
    # harga list, sell_total/manual_total/pay_total = yang benar-
    # benar ditagih sesudah diskon, dibekukan di order. Gerbang
    # saldo reseller di atas tetap memakai modal_total, bukan
    # harga jual, jadi diskon tidak meloloskan/memlokir gerbang.
    base_total = sell_each * quantity
    loyalty_pct = (loyalty_discount_pct(chat_id, orders)
                   if product_id in LOYALTY_PRODUCTS else 0)
    sell_total = _apply_loyalty_pct(base_total, loyalty_pct)
    modal_total = (product.get("price_per_account") or 0) * quantity
    # 7% topup fee (Sendy decision 29 Nov 2026) DULU ditagih ke
    # pembeli tier lama; sejak 6 Des 2026 biaya topup sudah termasuk
    # di harga jual, jadi topup_cost = 0 dan target = sell_total.
    # Tier lama (yang masih membayar +7%) dihapus 9 Des 2026.
    # Otomatis = grossed-up target (iPaymu fee on top); Manual =
    # target only (no iPaymu fee).
    topup_cost = 0
    net_target = sell_total + topup_cost
    # Harga Otomatis: kalau Karuhun yang dipakai (pengganti iPaymu,
    # 1 Des 2026), TIDAK ada gross-up — Karuhun tidak memotong fee
    # persen, jadi pay_total = net_target (sama seperti Manual),
    # ditambah kode unik kecil oleh Karuhun saat QRIS dibuat. Kalau
    # iPaymu yang dipakai, gross-up tetap berlaku (fee 2,3%/2,5%).
    if KARUHUN_ENABLED and not IPAYMU_ENABLED:
        pay_total, pay_fee = net_target, 0
    else:
        pay_total, pay_fee = ipaymu_gross_up(net_target)
    order_id = new_order_id()
    order = {
        "order_id": order_id, "buyer_chat_id": chat_id,
        "buyer_username": username, "product": product_id,
        "product_name": product.get("name"), "quantity": quantity,
        "modal_each": product.get("price_per_account") or 0,
        "modal_total": (product.get("price_per_account") or 0) * quantity,
        "sell_each": sell_each, "sell_total": sell_total,
        "base_total": base_total,
        "loyalty_discount_pct": loyalty_pct,
        "loyalty_discount_amount": base_total - sell_total,
        "topup_cost": topup_cost, "manual_total": net_target,
        "pay_total": pay_total, "pay_fee": pay_fee,
        "price_tier": "new",
        "domain": ("otomatis" if product_id == GACHA_PRODUCT_ID
                   else prefs.get("domain") or "otomatis"),
        "req_password": ("" if product_id == GACHA_PRODUCT_ID
                         else prefs.get("password") or ""),
        "tipe": ("acak" if product_id == GACHA_PRODUCT_ID else _order_tipe),
        "tipe_selected": _selected_tipe,
        "is_po": _final_is_po,
        "tipe_switch_noted": bool(_switched_from),
        "nama": "Gsuite (Default)",
        "status": "awaiting_payment_choice", "created_at": int(time.time()),
        "proof_file_id": None, "trx_id": None, "accounts": [],
    }
    orders.append(order)
    save_orders(orders)
    clear_state(chat_id)
    # Pembeli pilih cara bayar (keputusan Sendy 29 Nov 2026, kedua
    # fitur tetap nyala): QRIS Otomatis (dinamis, cepat, total sudah
    # termasuk fee iPaymu) atau QRIS Manual (statis, lebih murah,
    # kirim bukti + tunggu konfirmasi admin). Sendy 1 Des 2026:
    # QRIS Otomatis tetap tampil walau dinamis mati, dengan
    # keterangan (dijeda); pembeli pilih Manual.
    if show_payment:
        show_payment_choice(chat_id, order, orders)
    return order


def handle_reorder(chat_id, username, order_id, message=None):
    """Tombol '🛒 Order Lagi' dari pesan kredit dompet (Sendy 4 Des 2026):
    buatkan order baru dengan produk + jumlah yang sama seperti order
    lama yang gagal, lalu tampilkan layar pilih bayar (di situ ada tombol
    'Bayar pakai Saldo' kalau saldo cukup). Harga dihitung ulang seperti
    order baru (promo 10 pcs tetap berlaku karena order lama yang gagal
    tidak dihitung sebagai order selesai). Gerbang yang sama seperti
    order baru (dijeda / maintenance / stok termasuk batas stok belajar
    / saldo reseller) dipakai ulang lewat create_order_and_show_qris —
    kalau tidak lolos, pembeli diberi tahu dan order tidak dibuat."""
    orders = load_orders()
    old = find_order(orders, order_id)
    if not old or old.get("buyer_chat_id") != chat_id:
        send_message(chat_id, "Pesanan itu tidak ditemukan.")
        return
    if old.get("status") != "refunded":
        send_message(chat_id, "Pesanan %s tidak bisa diorder lagi (status: %s)." % (
            order_id, STATUS_LABEL.get(old.get("status"), old.get("status"))))
        return
    product_id = old.get("product")
    quantity = old.get("quantity") or 0
    if not product_id or not quantity:
        send_message(chat_id, "Pesanan itu tidak bisa diorder lagi.")
        return
    _dur_map = {"regular_1d": "1", "regular_3d": "3", "regular_7d": "7"}
    set_state(chat_id, draft={"product": product_id, "quantity": quantity,
                              "dur": _dur_map.get(product_id) or "",
                              "tipe": old.get("tipe") or "urut"})
    create_order_and_show_qris(chat_id, username)


# ---------------- Bukti bayar dan konfirmasi admin ----------------

def handle_proof(chat_id, message):
    orders = load_orders()
    order = find_pending_order(orders, chat_id)
    if not order:
        return False
    if order["status"] == "awaiting_ipaymu":
        send_message(chat_id, "Pembayaran QRIS pesanan %s dicek otomatis oleh bot, tidak perlu kirim bukti. Tunggu sampai akun dibuat." % order["order_id"])
        return True
    if order["status"] == "awaiting_karuhun":
        send_message(chat_id, "Pembayaran QRIS pesanan %s dicek otomatis oleh bot, tidak perlu kirim bukti. Tunggu sampai akun dibuat." % order["order_id"])
        return True
    if order["status"] == "awaiting_2328":
        send_message(chat_id, "Pembayaran crypto pesanan %s dicek otomatis oleh bot, tidak perlu kirim bukti. Tunggu sampai akun dibuat." % order["order_id"])
        return True
    if order["status"] != "awaiting_proof":
        return False
    photo = message.get("photo") or []
    doc = message.get("document") or {}
    doc_is_image = (doc.get("mime_type") or "").startswith("image/")
    if not photo and not doc_is_image:
        # Bukti bayar harus foto/screenshot. Teks acak bukan bukti.
        send_message(chat_id, "Bukti bayar harus berupa FOTO/screenshot transfer, "
                     "teks saja tidak bisa dipakai.\n"
                     "Kirim foto bukti bayar pesanan %s, atau /batal untuk membatalkan." % order["order_id"])
        return True
    if photo:
        file_id = photo[-1].get("file_id")
    else:
        file_id = doc.get("file_id")
    # (audit 2 Des 2026, T2): bukti bayar tidak boleh dipakai ulang.
    # Insiden 30 Nov 2026: pembeli Mas memakai ulang screenshot bukti
    # order gagal untuk order baru dan Sendy rugi Rp6.000. Tolak bukti
    # yang file_id-nya sudah dipakai order lain, kabari admin.
    if file_id:
        for _other in orders:
            if _other.get("order_id") == order["order_id"]:
                continue
            if _other.get("proof_file_id") == file_id:
                send_message(chat_id,
                             "Bukti bayar ini sudah dipakai di pesanan %s. "
                             "Kirim screenshot bukti bayar yang baru untuk pesanan %s." % (
                                 _other["order_id"], order["order_id"]))
                if ADMIN_CHAT_ID:
                    send_message(ADMIN_CHAT_ID,
                                 "⚠️ Bukti bayar order %s DITOLAK: foto yang sama sudah dipakai di order %s "
                                 "(pembeli %s). Kemungkinan bukti dipakai ulang." % (
                                     order["order_id"], _other["order_id"],
                                     order.get("buyer_username") or chat_id))
                log("bukti %s ditolak: sudah dipakai di order %s"
                    % (order["order_id"], _other["order_id"]))
                return True
    text = message.get("text") or message.get("caption") or ""
    order["status"] = "awaiting_admin"
    order["proof_file_id"] = file_id
    order["proof_text"] = text
    # (audit 2 Des 2026, T20): stempel waktu bukti diterima — cancel
    # ditolak setelah bukti masuk (admin mungkin sedang konfirmasi).
    order["proof_received_at"] = int(time.time())
    save_orders(orders)
    send_message(chat_id, "Bukti bayar pesanan %s diterima.\n"
                 "Menunggu konfirmasi admin. Jangan buat pesanan baru dulu." % order["order_id"])
    if ADMIN_CHAT_ID:
        # Pesan ini hanya untuk admin: harga modal supplier boleh tampil di sini.
        # Peringatan 30 Nov 2026 19:03 WIB: pembeli Mas pakai ulang bukti bayar
        # order gagal untuk order baru, Sendy konfirm tanpa cek saldo dan rugi
        # Rp6.000. Selalu cek uang benar-benar masuk sebelum konfirm.
        recent = [x for x in orders if x.get("buyer_chat_id") == chat_id
                  and x.get("order_id") != order["order_id"]
                  and (order.get("created_at") or 0) - (x.get("created_at") or 0) < 86400]
        warn = ""
        if recent:
            warn = ("\n⚠️ Pembeli ini punya %s order lain dalam 24 jam terakhir (%s). "
                    "Pastikan uang order ini benar-benar masuk sebelum konfirm." % (
                        len(recent), ", ".join(x.get("order_id") for x in recent)))
        admin_text = ("Bukti bayar masuk\n"
                      "Order: %s\n"
                      "Pembeli: %s (chat %s)\n"
                      "Produk: %s - %s akun\n"
                      "Total bayar: %s | Modal: %s\n"
                      "Domain: %s | Tipe: %s\n"
                      "Bukti: %s\n"
                      "Konfirmasi kalau uang sudah masuk, baru bot order ke supplier.\n"
                      "⚠️ Cek saldo DANA/bank kamu dulu sebelum konfirm. Screenshot bisa dipalsukan/dipakai ulang.%s" % (
                          order["order_id"], order.get("buyer_username") or "-",
                          chat_id, order["product_name"], order["quantity"],
                          rp(order.get("manual_total") or order["sell_total"]),
                          rp(order["modal_total"]),
                          order.get("domain"), order.get("tipe"),
                          ("foto, lihat forward di bawah" if file_id else text or "-"),
                          warn))
        kb = inline_keyboard([
            [("Konfirmasi bayar, proses order", "confirm:%s" % order["order_id"])],
            [("Tolak / refund manual", "reject:%s" % order["order_id"])],
        ])
        res = send_message(ADMIN_CHAT_ID, admin_text, reply_markup=kb)
        if res.get("ok"):
            order["admin_notify_message_id"] = (res.get("result") or {}).get("message_id")
        if file_id:
            fwd = tg_call("forwardMessage", {"chat_id": ADMIN_CHAT_ID,
                                             "from_chat_id": chat_id,
                                             "message_id": message.get("message_id")})
            if fwd.get("ok"):
                order["admin_proof_message_id"] = (fwd.get("result") or {}).get("message_id")
        save_orders(orders)
    else:
        log("ADMIN_CHAT_ID belum diisi, bukti %s tidak diteruskan" % order["order_id"])
    return True


def format_account_line(account, password, product=None):
    """Satu baris akun untuk pembeli: email:password. Password-nya
    password order yang sama untuk semua akun. Kalau akun dari supplier
    sudah lengkap (misal Hotmail: email:password:refresh_token:
    client_id, atau GXP: email|password), dipakai apa adanya supaya
    tidak dobel / tidak rusak."""
    a = str(account)
    if product == GACHA_PRODUCT_ID and "|" in a:
        # Gacha supplier format email|password -> kirim email:password.
        return a.replace("|", ":", 1)
    # GXP GPY (3 Des 2026): akun "email|password" sudah lengkap;
    # kalau ditempel ":password" lagi, barisnya jadi rusak.
    if ":" in a or "|" in a:
        return a
    return "%s:%s" % (a, password) if password else a


# Panduan singkat saat akun dikirim (review 2 Des 2026): pembeli baru
# sering bingung cara login dan masa aktif; Gmail memang tidak bisa
# kirim/terima (batasan Google Workspace, bukan kerusakan akun).
DELIVERY_GUIDE_TEXT = ("Cara pakai: login dengan email & password di atas. "
                       "Akun aktif sesuai masa di atas. "
                       "Gmail tidak bisa kirim/terima email.")


def deliver_accounts(order):
    """Kirim akun ke pembeli. Balik True kalau akun berhasil terkirim
    (file atau minimal satu chunk teks), False kalau semua pengiriman
    gagal. Kalau gagal total, kabari admin supaya bisa ditindaklanjuti
    (audit 1 Des 2026, temuan S1): sebelumnya order tetap berstatus
    done walau akun tidak pernah sampai ke pembeli.
    (audit 2 Des 2026, T3): pengiriman dicoba 3x dengan backoff
    (5s/15s/30s) sebelum menyerah — gagal kirim sering sesaat (glitch
    Telegram), bukan pembeli blokir. Header hanya dikirim sekali
    (flag delivery_header_sent) supaya retry tidak menduplikasi header.
    Kalau tetap gagal, pemanggil memarkir order sebagai delivery_failed
    dan loop berkala mencoba lagi; kalau pembeli memang tidak bisa
    dikirimi (blokir/hapus), order diparkir ke awaiting_admin supaya
    admin kirim manual."""
    chat_id = order["buyer_chat_id"]
    accounts = order.get("accounts") or []
    if not isinstance(accounts, list):
        # Akun korup (bukan list): jangan kirim per karakter, parkir
        # lewat jalur daftar kosong supaya admin tindak lanjut.
        accounts = []
    trx = order.get("trx_id") or "-"
    dur = {"regular_1d": "1 hari", "regular_3d": "3 hari",
           "regular_7d": "7 hari", "youtube_b_35d": "35 hari",
           "gxp_gpy": "1 hari",
           GACHA_PRODUCT_ID: "undian 0,5-10 hari"}.get(
               order["product"], "")
    if not order.get("delivery_header_sent"):
        header = ("✅ Order Selesai\n"
                  "ID: %s\n"
                  "Domain: %s\n"
                  "%s akun x %s\n"
                  "Nama: %s\n"
                  "Pass: %s\n"
                  "Tipe: %s\n"
                  "Dibuat: %s\n"
                  "Aktif sampai (WIB): %s\n"
                  "Hasil: %s/%s" % (
                      order["order_id"],
                      order.get("domain_final") or order.get("domain") or "-",
                      order.get("accounts_created") or len(accounts),
                      dur if dur else "-",
                      order.get("nama") or "-",
                      order.get("password") or order.get("req_password") or "-",
                      "Urut" if order.get("tipe") == "urut" else "Acak",
                      wib_str("%d %b %Y, %H:%M WIB", order.get("created_at") or 0),
                      wib_from_iso(order.get("expires_at")),
                      order.get("accounts_created") or len(accounts),
                      order["quantity"]))
        if order.get("bonus_accounts"):
            header += "\n🎁 Bonus: %s akun" % order["bonus_accounts"]
        _hr = send_message(chat_id, header)
        if _hr.get("ok"):
            order["delivery_header_sent"] = True
            try:
                save_one_order(order)
            except Exception:
                pass
    # Daftar akun dikirim sebagai email:password (seperti bot MM),
    # bukan email saja.
    pw = order.get("password") or order.get("req_password") or ""
    lines = [format_account_line(a, pw, order.get("product")) for a in accounts]
    # Perawatan pagi 17 Des 2026, skenario (f): file akun yang sudah
    # terbukti terkirim dicatat persisten (delivery_file_sent) tepat
    # sesudah kirim berhasil. Dulu penanda selesai hanya ditulis di
    # akhir deliver_accounts, jadi crash di antara kirim file dan
    # akhir fungsi membuat retry mengirim file akun yang sama dobel.
    sent_file = bool(order.get("delivery_file_sent"))
    # Progres chunk persisten (perawatan 16 Des 2026, skenario h):
    # kalau pengiriman teks sebagian gagal di tengah chunk, retry
    # hanya mengirim chunk yang belum sampai. Dulu retry mengulang
    # semua chunk (dan file) dari awal, pembeli menerima akun dobel.
    _chunks_sent = set()
    # Perawatan pagi 20 Des 2026, skenario (h): progres chunk korup
    # (bukan list, mis. angka) tidak boleh crash pengiriman akun.
    _raw_chunks = order.get("delivery_chunks_sent")
    for _ci in (_raw_chunks if isinstance(_raw_chunks, (list, tuple, set))
                else []):
        try:
            _chunks_sent.add(int(_ci))
        except (TypeError, ValueError):
            pass
    if accounts and not _chunks_sent and not sent_file:
        fname = "gsuite_%s.txt" % order["order_id"]
        fpath = os.path.join(BASE_DIR, fname)
        # Retry 3x dengan backoff (T3): glitch Telegram sesaat tidak
        # boleh langsung jadi delivery_failed.
        for _attempt in range(3):
            try:
                with open(fpath, "w", encoding="utf-8") as f:
                    f.write("\n".join(lines))
                result = send_document(chat_id, fpath,
                                       caption="Daftar akun pesanan %s" % order["order_id"])
                sent_file = bool(result.get("ok"))
            except Exception as e:
                log("write/send txt error %s" % e)
                sent_file = False
            finally:
                # Hapus file kredensial dari server setelah terkirim,
                # supaya tidak menumpuk dan tidak tersebar.
                try:
                    if os.path.exists(fpath):
                        os.remove(fpath)
                except Exception as e:
                    log("hapus txt gagal %s" % e)
            if sent_file:
                order["delivery_file_sent"] = True
                try:
                    save_one_order(order)
                except Exception:
                    pass
                break
            if _attempt < 2:
                time.sleep((5, 15)[_attempt])
    if not sent_file and accounts:
        # Fallback: kirim akun per chunk agar tidak kena batas 4096 karakter.
        # Chunk yang sudah terkirim (delivery_chunks_sent) dilewati dan
        # progres disimpan tiap chunk berhasil, tahan crash/retry.
        chunk_size = 5 if order["product"] == "hotmail" else 10
        chunk_ok = True
        for _idx, i in enumerate(range(0, len(lines), chunk_size)):
            if _idx in _chunks_sent:
                continue
            r = send_message(chat_id, "\n".join(lines[i:i + chunk_size]))
            if r.get("ok"):
                _chunks_sent.add(_idx)
                order["delivery_chunks_sent"] = sorted(_chunks_sent)
                try:
                    save_one_order(order)
                except Exception:
                    pass
            else:
                chunk_ok = False
        sent_file = chunk_ok
    if not accounts:
        send_message(chat_id, "Daftar akun kosong dari supplier. Pesanan %s dibatalkan." % order.get("order_id"))
        return False
    if not sent_file:
        # Semua pengiriman akun gagal (misal pembeli blokir bot / Telegram
        # error): jangan diam, kabari admin supaya bisa ditindaklanjuti.
        if ADMIN_CHAT_ID and not order.get("delivery_failed_notified"):
            order["delivery_failed_notified"] = True
            try:
                save_one_order(order)
            except Exception:
                pass
            send_message(ADMIN_CHAT_ID,
                         "⚠️ Akun order %s GAGAL terkirim ke pembeli %s "
                         "(%s akun). Akun sudah dibuat di supplier. "
                         "Cek dan kirim manual ke pembeli." % (
                             order.get("order_id"), order.get("buyer_chat_id"),
                             len(accounts)))
        return False
    send_message(chat_id,
                 "Akun di atas aktif %s. Simpan baik-baik, jangan disebar.\n\n%s" % (
                     dur if dur else "-", DELIVERY_GUIDE_TEXT),
                 reply_markup=inline_keyboard([
                     [("👁 Lihat Email Saja", "emails:%s" % order["order_id"], "primary")],
                     [("🔄 Beli Lagi", "reorder:%s" % order["order_id"], "success")],
                     [("📄 Syarat & Ketentuan", "sk", "primary")],
                 ]))
    # Upsell 7 Hari (Sendy 4 Des 2026): satu pesan tawaran setelah
    # akun 1 Hari terkirim (hanya regular_1d, sekali per order).
    _send_upsell_7d_after_delivery(order)
    order["accounts_delivered_at"] = int(time.time())
    order["delivery_pending"] = False
    try:
        save_one_order(order)
    except Exception:
        pass
    return True


# Interval retry delivery_failed (T3) + jumlah percobaan sebelum parkir.
DELIVERY_RESEND_INTERVAL = 300  # 5 menit
DELIVERY_RESEND_MAX = 3


def delivery_failed_resend_once():
    """Satu sapuan order delivery_failed (audit 2 Des 2026, T3): coba
    kirim ulang akunnya. Berhasil -> status done. Masih gagal setelah
    3 sapuan -> parkir di awaiting_admin (tanpa auto_paid, uang sudah
    lunas tapi akun belum sampai) dengan akun tersimpan di order,
    supaya admin bisa kirim manual ke pembeli. Dijalankan saat startup
    dan tiap 5 menit oleh delivery_failed_resend_loop."""
    orders = load_orders()
    for o in list(orders):
        # done+delivery_pending = crash sesudah status done tersimpan
        # tapi sebelum akun terbukti terkirim (15 Des 2026).
        if not (o.get("status") == "delivery_failed"
                or (o.get("status") == "done"
                    and o.get("delivery_pending")
                    and o.get("accounts"))):
            continue
        fresh = find_order(load_orders(), o["order_id"])
        if not fresh or not (fresh.get("status") == "delivery_failed"
                             or (fresh.get("status") == "done"
                                 and fresh.get("delivery_pending"))):
            continue
        o = fresh
        # Perawatan pagi 20 Des 2026, skenario (h): hitungan retry
        # korup tidak boleh memacetkan kirim ulang order lain.
        try:
            tries = int(o.get("delivery_retry_count") or 0) + 1
        except (TypeError, ValueError):
            tries = 1
        o["delivery_retry_count"] = tries
        save_one_order(o)
        log("kirim ulang akun %s (percobaan %s/%s)" % (o["order_id"], tries, DELIVERY_RESEND_MAX))
        if deliver_accounts(o):
            _set_order_done(o)
            o["delivery_failed_notified"] = False
            save_one_order(o)
            maybe_notify_loyalty_tier_up(o)
            log("kirim ulang akun %s berhasil, order done" % o["order_id"])
            continue
        if tries >= DELIVERY_RESEND_MAX:
            # Pembeli kemungkinan memblokir bot / menghapus akun:
            # parkir ke admin dengan akun tersimpan untuk kirim manual.
            # Jangan spam admin tiap sapuan — hanya sekali saat parkir.
            if not o.get("delivery_parked_notified"):
                o["delivery_parked_notified"] = True
                o["status"] = "awaiting_admin"
                o["delivery_parked"] = True
                save_one_order(o)
                if ADMIN_CHAT_ID:
                    send_message(ADMIN_CHAT_ID,
                                 "⚠️ Order %s: akun %s tidak bisa dikirim ke pembeli "
                                 "setelah %sx percobaan (mungkin pembeli memblokir bot). "
                                 "Order diparkir ke admin. Akun tersimpan di order — "
                                 "kirim manual ke pembeli, lalu konfirmasi order ini."
                                 % (o["order_id"], o.get("accounts_created") or len(o.get("accounts") or []),
                                    DELIVERY_RESEND_MAX))
            else:
                o["status"] = "awaiting_admin"
                save_one_order(o)


def delivery_failed_resend_loop():
    """Thread berkala delivery_failed (T3): sapuan startup + tiap 5 menit."""
    # Sapuan pertama langsung saat bot nyala (order yang gagal terkirim
    # sebelum bot mati tidak menunggu 5 menit).
    try:
        delivery_failed_resend_once()
    except Exception as e:
        log("kirim ulang akun startup gagal: %s" % e)
    while True:
        try:
            time.sleep(DELIVERY_RESEND_INTERVAL)
            delivery_failed_resend_once()
        except Exception as e:
            log("kirim ulang akun loop error %s" % e)


def send_emails_only(chat_id, order_id):
    orders = load_orders()
    order = find_order(orders, order_id)
    if not order:
        send_message(chat_id, "Order %s tidak ditemukan." % order_id)
        return
    if order.get("buyer_chat_id") != chat_id and chat_id != ADMIN_CHAT_ID:
        send_message(chat_id, "Pesanan ini bukan milikmu.")
        return
    accounts = order.get("accounts") or []
    if not accounts:
        send_message(chat_id, "Belum ada akun untuk order %s." % order_id)
        return
    emails = []
    for a in accounts:
        a = str(a)
        emails.append(a.split(":")[0] if ":" in a else a)
    # Kirim bersambung per halaman (maks ~4000 karakter), jangan potong diam-diam.
    pages = []
    current = "📧 Email pesanan %s:" % order_id
    for email in emails:
        if len(current) + 1 + len(email) > 4000:
            pages.append(current)
            current = email
        else:
            current += "\n" + email
    pages.append(current)
    for i, page in enumerate(pages, 1):
        if len(pages) > 1:
            page = "%s\n\n(Halaman %s/%s)" % (page, i, len(pages))
        send_message(chat_id, page)


def next_daily_order_no():
    """Nomor urut order harian (WIB), reset tiap 00:00. Disimpan di
    daily_order_count.json; kalau file hilang/rusak, dihitung ulang dari
    orders.json (order yang sudah dapat notifikasi ORDER BARU hari ini).
    Sendy 1 Des 2026 20:02 WIB: ID transaksi saja susah dihitung kalau
    transaksi banyak, dia mau tahu ini orderan ke-berapa hari ini dan
    berapa total orderan hari itu. Hanya order yang sudah dibayar
    (dapat notifikasi ORDER BARU) yang dihitung, bukan yang dibatalkan
    sebelum bayar. Baca-tambah-tulis dibungkus DATA_LOCK dan tulis
    memakai _save_json (atomik), supaya dua fulfill bersamaan tidak
    dapat nomor yang sama (audit 1 Des 2026, temuan T4)."""
    with DATA_LOCK:
        today = time.strftime("%Y-%m-%d", time.gmtime(time.time() + 7 * 3600))
        data = {}
        try:
            with open(DAILY_COUNT_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = {}
        if data.get("date") == today:
            n = int(data.get("count") or 0) + 1
        else:
            # Hari baru (atau file hilang): hitung dari orders.json.
            n = 1
            try:
                for o in load_orders():
                    if not o.get("new_order_notified"):
                        continue
                    ts = o.get("created_at") or 0
                    d = time.strftime("%Y-%m-%d", time.gmtime(ts + 7 * 3600))
                    if d == today:
                        n += 1
            except Exception:
                pass
        data = {"date": today, "count": n}
        try:
            _save_json(DAILY_COUNT_FILE, data)
        except Exception as e:
            log("gagal simpan daily_order_count: %s" % e)
        return n


def fade_order_admin_msgs(order):
    """DULU: hapus pesan admin per-order yang sudah selesai (Memproses +
    PESANAN API BERHASIL) supaya chat admin tidak numpuk (Sendy 30 Nov
    2026 19:03 WIB). SEKARANG DINONAKTIFKAN: Sendy 1 Des 2026 19:57 WIB
    minta jejak order tetap tersimpan sebagai riwayat (order baru ->
    diproses -> berhasil, seperti MM), jadi pesan-pesan itu TIDAK dihapus
    lagi. Fungsi dibiarkan sebagai no-op supaya mudah diaktifkan lagi
    kalau dia berubah pikiran."""
    return


# ---------------- Antrean fulfill (audit 2 Des 2026, T8) ----------------
# fulfill_paid_order memanggil MM dan bisa menahan ~310-600 detik.
# Kalau poll loop memanggilnya langsung, satu order yang lambat
# menahan deteksi bayar SEMUA pembeli lain. Solusi: poll/retry/
# reconcile HANYA mengantrekan (order_id, source) ke _FULFILL_QUEUE;
# satu worker thread memproses antrean berurutan. Klaim atomik K1
# tetap yang mencegah dua fulfill untuk order yang sama. Flag
# fulfill_queued mencegah antrean ganda untuk order yang sama di
# jendela antara antre dan klaim; dibersihkan worker setelah selesai.
_FULFILL_QUEUE = queue.PriorityQueue()
_FULFILL_SEQ = [0]
_FULFILL_SEQ_LOCK = threading.Lock()
_FULFILL_WORKER_STARTED = [False]


def _queue_fulfill(order_id, source):
    """Antrekan fulfill satu order ke worker. Balik True kalau
    berhasil diantrekan, False kalau order sudah tidak menunggu bayar
    atau sudah diantrekan/diproses.
    Pre-Order Regular (Sendy, 6 Des 2026): order PO yang sudah dibayar
    TIDAK diantrekan ke worker fulfill (stoknya belum ada) — langsung
    masuk antrean PO (preorder_waiting) lewat _set_po_regular_waiting
    (dipanggil di luar lock supaya kirim pesan tidak menahan lock).
    Ini satu-satunya pintu masuk PO ke antrean, jadi semua sumber
    pembayaran (Karuhun, iPaymu, 2328, saldo, admin) lewat sini."""
    _is_po = False
    try:
        with DATA_LOCK:
            orders = load_orders()
            order = find_order(orders, order_id)
            if not order:
                return False
            # Sapuan PO (source "po_sweep") sengaja TIDAK dirutekan
            # ke antrean PO: order itu SUDAH di antrean, dan sapuan
            # baru saja memutuskan gilirannya tiba — antrekan ke
            # worker fulfill biasa supaya akun dibuat. Tanpa
            # pengecualian ini PO tidak pernah terpenuhi (rute PO
            # mengembalikannya ke preorder_waiting + pesan dobel).
            # Bukti bayar persisten untuk semua provider otomatis
            # (audit 14 Des 2026: iPaymu/2328 tidak ditandai).
            if source in ("ipaymu", "2328", "karuhun", "balance"):
                if not order.get("auto_paid") or not order.get("paid_source"):
                    order["auto_paid"] = True
                    order["paid_source"] = source
                    save_one_order(order)
                    order = find_order(load_orders(), order_id) or order
            _is_po = (bool(order.get("is_po"))
                      and order.get("product") in PO_REGULAR_PRODUCTS
                      and source != "po_sweep")
            # Order langsung yang dibuat sebelum antrean PO ada pun
            # tidak boleh menyalip saat bayar (14 Des 2026): kalau
            # ada antrean PO berbayar untuk produk yang sama, order
            # ini ikut antre di belakang mereka.
            if (not _is_po and source != "po_sweep"
                    and order.get("product") in PO_REGULAR_PRODUCTS
                    and order.get("product") in _po_ahead_pids(
                        [o for o in orders
                         if o.get("order_id") != order_id])):
                order["is_po"] = True
                save_one_order(order)
                _is_po = True
            if _is_po:
                pass  # antrean PO ditangani di bawah, di luar lock
            else:
                if order.get("status") not in ("awaiting_admin", "awaiting_ipaymu",
                                               "awaiting_karuhun", "awaiting_2328"):
                    return False
                # Order yang diparkir karena akun gagal terkirim (T3) TIDAK
                # boleh di-fulfill ulang: akunnya sudah dibuat di supplier.
                # Fulfill ulang akan membuat order MM BARU (modal dobel).
                # Admin yang kirim manual lewat admin_confirm.
                if order.get("delivery_parked"):
                    return False
                if order.get("fulfill_queued") or order_id in FULFILL_IN_PROGRESS:
                    return False
                order["fulfill_queued"] = True
                save_one_order(order)
    except Exception as e:
        log("queue fulfill %s gagal: %s" % (order_id, e))
        return False
    if _is_po:
        return _set_po_regular_waiting(order)
    # Prioritas antrean fulfill: sapuan Pre-Order (pembeli lama yang
    # sudah bayar dan menunggu) selalu di depan order baru.
    with _FULFILL_SEQ_LOCK:
        _FULFILL_SEQ[0] += 1
        _seq = _FULFILL_SEQ[0]
    _FULFILL_QUEUE.put((0 if source == "po_sweep" else 1, _seq,
                        order_id, source))
    return True


def _fulfill_worker():
    """Worker tunggal: ambil (order_id, source) dari antrean dan
    penuhi. Tidak pernah mati — tiap item dibungkus try/except supaya
    satu order yang error tidak membunuh antrean."""
    while True:
        try:
            _prio, _seq, order_id, source = _FULFILL_QUEUE.get()
        except Exception:
            continue
        try:
            fulfill_paid_order(order_id, source)
        except Exception as e:
            log("fulfill worker %s error: %s" % (order_id, e))
        finally:
            # Bersihkan flag antre supaya order bisa diantrekan lagi
            # kalau fulfill ditolak klaimnya / gagal sebelum klaim.
            try:
                _o = find_order(load_orders(), order_id)
                if _o and _o.get("fulfill_queued"):
                    _o["fulfill_queued"] = False
                    save_one_order(_o)
            except Exception:
                pass
            _FULFILL_QUEUE.task_done()


def _clear_stale_fulfill_queued():
    """Bersihkan flag fulfill_queued nyangkut dari proses sebelumnya
    (startup sesudah crash/restart): antrean worker di memori hilang,
    jadi flag persisten itu tidak boleh memblokir antrean ulang.
    Perawatan 22 Des 2026, skenario (f): entri order korup bukan
    dict dulu membuat pembersihan ini gagal total (exception ditelan
    pemanggil) dan order berbayar valid tidak pernah bisa antre lagi.
    Balik jumlah flag yang dibersihkan."""
    orders = load_orders()
    changed = 0
    for o in orders:
        if isinstance(o, dict) and o.get("fulfill_queued"):
            o["fulfill_queued"] = False
            changed += 1
    if changed:
        save_orders(orders)
    return changed


def _start_fulfill_worker():
    if _FULFILL_WORKER_STARTED[0]:
        return
    _FULFILL_WORKER_STARTED[0] = True
    # Tiga worker paralel (14 Des 2026): stok restock hilang dalam
    # hitungan menit, satu worker berurutan terlalu lambat mengambil
    # stok untuk antrean Pre-Order. Klaim atomik per order tetap
    # mencegah fulfill ganda.
    for _i in range(3):
        t = threading.Thread(target=_fulfill_worker, daemon=True,
                             name="fulfill-worker-%d" % _i)
        t.start()


def fulfill_paid_order(order_id, source):
    """Proses order yang sudah dibayar (source "admin" = konfirmasi manual
    admin, "ipaymu"/"karuhun" = pembayaran QRIS terdeteksi polling).
    KLAIM ATOMIK (audit 2 Des 2026, K1): sebelum memproses, klaim order
    di bawah DATA_LOCK — muat fresh, pastikan status masih menunggu
    bayar, tolak kalau ada fulfill lain yang sedang berjalan
    (FULFILL_IN_PROGRESS), lalu set placing_order + placing_since dan
    simpan. Baru setelah klaim dilepas lock-nya, panggil worker
    (_fulfill_paid_order_inner) yang memanggil MM (bisa sampai 600
    detik). Tanpa klaim ini, dua thread (poll Karuhun, poll 2328,
    admin confirm, paid_waiting_retry) bisa memproses order yang sama
    bersamaan dan modal terpotong dua kali / akun terkirim dua kali.
    Klaim dibersihkan di finally supaya tidak nyangkut kalau worker
    melempar."""
    _missing = False
    with DATA_LOCK:
        orders = load_orders()
        order = find_order(orders, order_id)
        if not order:
            # Audit mendalam 7 Des 2026, S8: pesan JANGAN dikirim
            # sambil memegang DATA_LOCK — tandai saja, kirim di luar.
            _missing = True
        else:
            if order.get("status") not in ("awaiting_admin", "awaiting_ipaymu",
                                           "awaiting_karuhun", "awaiting_2328"):
                return False
            # Order delivery-parked (T3): akun sudah dibuat, jangan fulfill
            # ulang (modal dobel). Admin kirim manual lewat admin_confirm.
            if order.get("delivery_parked"):
                return False
            if order_id in FULFILL_IN_PROGRESS:
                log("fulfill %s ditolak: sudah ada fulfill yang berjalan" % order_id)
                return False
            FULFILL_IN_PROGRESS.add(order_id)
            order["status"] = "placing_order"
            order["placing_since"] = int(time.time())
            order["fulfill_claimed_by"] = source
            # Audit mendalam 7 Des 2026, F6: konfirmasi admin = bukti bayar
            # untuk QRIS Manual (satu-satunya jalur bayar yang tidak
            # menandai auto_paid saat deteksi). Tanpa ini, order manual
            # yang gagal di supplier tidak lolos gerbang _is_wallet_paid_order
            # dan tidak bisa dikredit. Jalur lain sudah menandai auto_paid
            # sebelum antre (Karuhun/iPaymu/2328/saldo/PO sweep).
            if source == "admin":
                order["auto_paid"] = True
            save_one_order(order)
    if _missing:
        if ADMIN_CHAT_ID:
            send_message(ADMIN_CHAT_ID, "Order %s tidak ditemukan." % order_id)
        return False
    try:
        return _fulfill_paid_order_inner(order_id, source)
    except Exception:
        # Perawatan pagi 17 Des 2026, skenario (f): worker melempar
        # exception di tengah fulfill (bukan crash proses) dulu
        # meninggalkan order placing_order tanpa thread yang jalan,
        # baru dipulihkan reaper sesudah 1 jam. Tandai failed_api
        # sekarang supaya sapuan kredit langsung mengadopsi trx MM
        # yang mungkin sudah terbuat / mengkredit dompet pembeli.
        # Hanya kalau status masih placing_order: status lain
        # (done/preorder_waiting/delivery_failed) berarti inner
        # sudah menyelesaikan transisinya sendiri.
        try:
            with DATA_LOCK:
                _o = find_order(load_orders(), order_id)
                if _o and _o.get("status") == "placing_order":
                    _o["status"] = "failed_api"
                    _o["api_error"] = ("fulfill worker exception, "
                                       "sapuan kredit memulihkan")
                    save_one_order(_o)
        except Exception as _e:
            log("fulfill %s exception + tandai failed_api gagal: %s"
                % (order_id, _e))
        raise
    finally:
        with _FULFILL_LOCK:
            FULFILL_IN_PROGRESS.discard(order_id)


def _set_preorder_waiting(order, trx_id):
    """Tandai order pre-order (GXP GPY) yang sudah dibuat di supplier
    dan menunggu admin mengirim akun. Status 'preorder_waiting'
    (BUKAN failed_api): sapuan hanya mem-poll berkala, tidak pernah
    mengkredit selagi processing; kalau admin batalkan (failed, misal
    po_cancelled) baru dikredit penuh ke dompet."""
    if trx_id:
        order["trx_id"] = trx_id
    order["status"] = "preorder_waiting"
    order["preorder_since"] = int(time.time())
    order["api_error"] = ""
    save_one_order(order)
    send_message(order["buyer_chat_id"],
                 "✅ Pre-Order %s diterima supplier.\n"
                 "Akun dikirim begitu admin supplier mengirimnya, bisa makan waktu (bukan 1-4 menit seperti order biasa). Bot akan kabari kamu begitu akun sudah terkirim, jangan buat pesanan baru.\n"
                 "Kalau pre-order dibatalkan admin, uangmu balik penuh ke dompet." % order["order_id"])
    if ADMIN_CHAT_ID:
        send_message(ADMIN_CHAT_ID,
                     "⏳ Order %s PRE-ORDER (GSuite Special (Support Payment), trx %s): menunggu admin supplier kirim akun. Bot pantau otomatis." % (
                         order["order_id"], trx_id or "belum ketahuan"))


def _fulfill_paid_order_inner(order_id, source):
    """Worker fulfill (dipanggil fulfill_paid_order setelah klaim atomik).
    Cek saldo + stok, buat order ke MM, kirim akun. Balik True kalau
    akun terkirim. JANGAN panggil langsung dari luar: tanpa klaim,
    dua thread bisa memproses order yang sama bersamaan (K1)."""
    orders = load_orders()
    order = find_order(orders, order_id)
    if not order:
        if ADMIN_CHAT_ID:
            send_message(ADMIN_CHAT_ID, "Order %s tidak ditemukan." % order_id)
        return False
    if order["status"] not in ("awaiting_admin", "placing_order", "awaiting_ipaymu",
                               "awaiting_karuhun", "awaiting_2328"):
        if ADMIN_CHAT_ID:
            send_message(ADMIN_CHAT_ID, "Order %s sudah %s, tidak bisa diproses lagi." % (
                order_id, order["status"]))
        return False
    # Pre-Order Regular (Sendy, 6 Des 2026): order PO yang sedang
    # dipenuhi — kalau stok/saldo belum cukup, order KEMBALI ke
    # antrean (preorder_waiting), BUKAN dikredit. Hanya gagal terminal
    # non-stok yang dikredit (aturan tanpa-retry).
    _is_po = bool(order.get("po_regular"))
    # Percobaan ulang (re-test) dari sapuan PO (Sendy, 7 Des 2026):
    # order ini dikirim untuk menguji apakah stok sudah kembali
    # walau batas belajar masih terkunci — pra-cek stok di bawah
    # mengabaikan batas itu, create ke supplier yang memutuskan.
    # Flag dipakai sekali saja.
    _retest = bool(order.get("po_retest"))
    if _retest:
        order["po_retest"] = False
        save_one_order(order)
    if not MM_API_KEY:
        # (audit 2 Des 2026, S10): alert sekali lalu throttle 1x/jam —
        # jangan spam admin tiap fulfill/poll gagal karena key kosong.
        _alert_mm_key_missing()
        if _is_po:
            _po_back_to_waiting(order, "kunci supplier belum ada")
        return
    # Notifikasi ORDER BARU (persisten, tidak dihapus) saat pembayaran
    # terdeteksi, supaya admin punya riwayat order. Sendy 1 Des 2026
    # 19:57 WIB: mau jejak order baru -> diproses -> berhasil seperti MM.
    # Dikirim sekali saja per order (flag new_order_notified), walau
    # fulfill dipanggil ulang (misal saldo kurang lalu topup).
    if not order.get("new_order_notified"):
        _no = next_daily_order_no()
        order["daily_no"] = _no
        _paid_total = (order.get("karuhun_paid_amount")
                       or order.get("karuhun_amount")
                       or order.get("manual_total") or 0)
        _buyer = order.get("buyer_username")
        _buyer_label = ("@" + _buyer) if _buyer else str(order.get("buyer_chat_id") or "-")
        if source == "karuhun":
            _prov = (order.get("karuhun_provider")
                     or get_karuhun_provider() or "").lower()
            if _prov == "shopee:panamun":
                _via = "Karuhun (QRIS 2 Panamun)"
            elif _prov == "shopee:shopee-1":
                _via = "Karuhun (QRIS 1 Bahan Garapan)"
            elif _prov.startswith("shopee"):
                _via = "Karuhun (ShopeePay)"
            elif _prov.startswith("gopay"):
                _via = "Karuhun (GoPay)"
            elif "dana" in _prov:
                _via = "Karuhun (DANA)"
            else:
                _via = "Karuhun"
        else:
            _via = {"ipaymu": "iPaymu", "balance": "Saldo Pembeli",
                    "admin": "Manual (konfirmasi admin)", "2328": "Crypto 2328"}.get(source, source)
        send_message(ADMIN_CHAT_ID, "📥 ORDER BARU DITERIMA\n\n"
                     "🔔Nomor order : #%s\n"
                     "ID Order: %s\n"
                     "Pembeli: %s\n"
                     "Produk: %s\n"
                     "Jumlah: %s akun\n"
                     "Total dibayar: %s\n"
                     "Via: %s" % (_no, order_id, _buyer_label, order.get("product_name"),
                                   order.get("quantity"), rp(_paid_total), _via))
        order["new_order_notified"] = True
        save_one_order(order)
    # Cek saldo reseller DULU sebelum potong: kalau saldo kurang, jangan
    # proses order. Pesanan tetap awaiting_admin supaya bisa dikonfirmasi
    # ulang setelah admin topup.
    acc = mm_get_account()
    if acc.get("ok"):
        balance = ((acc.get("json") or {}).get("data") or {}).get("balance") or 0
        need = order.get("modal_total") or 0
        # Cadangan modal PO (Sendy, 6 Des 2026): saldo yang bebas
        # dipakai order ini = saldo live - modal PO yang dibayar
        # lebih dulu (PO sendiri tidak dihitung). PO yang dipenuhi
        # hanya kalah dari PO yang lebih dulu.
        _bal_avail = max(0, balance - po_committed_modal(
            exclude_order_id=order_id,
            before_created_at=order.get("created_at")))
        if _bal_avail < need:
            if _is_po:
                # PO: saldo belum cukup — kembali antre + kabari admin
                # sekali (bukan dikredit, bukan spam tiap sapuan).
                _po_back_to_waiting(order, "saldo reseller kurang")
                _po_alert_balance_once(order)
                return
            if source in ("ipaymu", "karuhun", "balance"):
                # (Sendy 2 Des 2026 23:09: tidak ada retry lagi) —
                # saldo reseller kurang = order gagal terminal: uang
                # pembeli langsung masuk dompet (kredit toko), order
                # ditutup. Admin tetap dikabari supaya topup MM untuk
                # order berikutnya.
                order["paid_source"] = source
                save_one_order(order)
                _refund_balance_order_terminal(
                    order, "saldo reseller kurang (%s, butuh %s)" % (rp(_bal_avail), rp(need)))
                send_message(ADMIN_CHAT_ID,
                             "Topup MM dulu ya: saldo reseller %s, order %s butuh %s. "
                             "Order sudah dikredit ke dompet pembeli. "
                             "Topup di portal (min Rp10.000, biaya sekitar Rp1.000) supaya order berikutnya bisa jalan." % (
                                 rp(_bal_avail), order_id, rp(need)))
                fade_order_admin_msgs(order)
                return
            else:
                send_message(ADMIN_CHAT_ID, "⛔ Saldo reseller kurang: %s, butuh %s untuk order %s.\n"
                             "Topup dulu di portal, lalu konfirmasi ulang. Pesanan TIDAK diproses, saldo tidak terpotong." % (
                                 rp(_bal_avail), rp(need), order_id))
                send_message(order["buyer_chat_id"], "Pesanan %s tetap diproses, saldo supplier sedang kurang. Admin akan topup, kamu akan dikabari." % order_id)
            return
    else:
        err = ((acc.get("json") or {}).get("error") or {})
        if _is_po:
            # PO: gagal baca saldo — kembali antre, coba sapuan berikut.
            _po_back_to_waiting(order, "gagal cek saldo reseller")
            return
        if source in ("ipaymu", "karuhun"):
            # Poller coba lagi 30 detik lagi tanpa spam pembeli/admin.
            log("fulfill %s: gagal cek saldo (%s %s), coba lagi nanti" % (
                order_id, err.get("code"), err.get("message")))
            return
        send_message(ADMIN_CHAT_ID, "Gagal cek saldo reseller (%s %s), order %s TIDAK diproses. Coba konfirmasi ulang sebentar lagi." % (
            err.get("code"), err.get("message"), order_id))
        return
    # Cek stok live sekali lagi sebelum potong saldo. Pakai saldo LIVE
    # yang baru dibaca di atas (bukan snapshot yang bisa basi sampai
    # 3 menit), supaya order yang sudah dibayar tidak salah dibatalkan
    # sebagai failed_stock sesaat setelah admin topup (audit, temuan T1).
    # Bedakan "katalog tidak bisa dibaca" dari "stok habis" (audit
    # 2 Des 2026, T12): kalau get_products gagal (None), order BELUM
    # pernah dicoba ke supplier dan statusnya belum jelas — JANGAN
    # jadikan failed_api (sapuan akan mengkreditnya padahal supplier
    # belum tentu gagal). Kembalikan ke awaiting_admin + auto_paid
    # supaya paid_waiting mencoba pemenuhan lagi begitu katalog bisa
    # dibaca.
    products = get_products(force=True)
    if products is None:
        log("fulfill %s: katalog tidak bisa dibaca, tunggu pemenuhan berikut" % order_id)
        if _is_po:
            _po_back_to_waiting(order, "katalog tidak bisa dibaca")
            return
        order["status"] = "awaiting_admin"
        order["auto_paid"] = True
        if not order.get("paid_source"):
            order["paid_source"] = source
        save_one_order(order)
        return
    product = find_product(products, order["product"])
    if product is not None:
        # Stok efektif pakai saldo bebas (live - cadangan PO), supaya
        # order biasa tidak memakai modal yang dicadangkan untuk PO.
        # Re-test mengabaikan batas belajar (lihat _retest di atas).
        product["stock"] = effective_stock(
            product, _bal_avail, order.get("tipe"), ignore_ceiling=_retest)
    # Pre-order (GXP GPY): stok MM null = tidak dibatasi jumlah,
    # gerbang stok dilewati (saldo live sudah dicek di atas).
    if not product or not product.get("available") or (not product.get("pre_order") and (product.get("stock") or 0) < order["quantity"]):
        if _is_po:
            # PO: stok belum kembali — kembali antre, bukan dikredit.
            _po_back_to_waiting(order, "stok habis")
            return
        # Pengaman Maintenance (Sendy, 6 Des 2026 01:57 WIB): order
        # SUDAH DIBAYAR tapi stok habis saat diproses (produk ada,
        # tersedia, bukan pre-order, stok efektif < jumlah) — JANGAN
        # dikredit; otomatis jadi Pre-Order, uang tetap dipegang
        # untuk antrean, sapuan buatkan begitu stok kembali. Produk
        # tidak ketemu / tidak tersedia (maintenance) tetap dikredit
        # seperti dulu (bukan kekurangan stok).
        if (product and product.get("available")
                and not product.get("pre_order")
                and (product.get("stock") or 0) < order["quantity"]
                and order.get("product") in PO_REGULAR_PRODUCTS):
            if not order.get("paid_source"):
                order["paid_source"] = source
            save_one_order(order)
            _convert_paid_to_po(order)
            fade_order_admin_msgs(order)
            return
        # (Sendy 2 Des 2026 23:09: tidak ada retry lagi) — stok habis
        # saat order diproses = gagal terminal: uang pembeli langsung
        # masuk dompet (kredit toko), order ditutup, jangan parkir
        # menunggu restock. Pembeli bisa order lagi begitu stok kembali.
        if not order.get("paid_source"):
            order["paid_source"] = source
        save_one_order(order)
        _refund_balance_order_terminal(
            order, "stok %s habis" % order.get("product_name"))
        fade_order_admin_msgs(order)
        return
    is_preorder = bool(product and product.get("pre_order"))
    order["status"] = "placing_order"
    order["placing_since"] = int(time.time())
    order["stock_waiting"] = False
    save_one_order(order)
    if is_preorder:
        # Pre-order (GXP GPY): JANGAN janji 1-4 menit — akun dikirim
        # admin supplier manual, bisa makan waktu.
        send_message(order["buyer_chat_id"], "Pembayaran %s terdeteksi. Bot sedang buatkan pre-order ke supplier, tunggu sebentar." % order_id)
    elif _is_po:
        # PO Regular: pesan "sudah giliran" dikirim SETELAH
        # mm_create_order berhasil (di bawah) — dulu dikirim di
        # sini, sebelum create, jadi kalau create gagal dan PO
        # kembali antre diam-diam, pembeli sudah dikabari giliran
        # tiba padahal tidak terjadi apa-apa (audit mendalam
        # kedua 7 Des 2026, #6).
        pass
    elif source in ("ipaymu", "karuhun"):
        send_message(order["buyer_chat_id"], "Pembayaran QRIS %s terdeteksi. Bot sedang buatkan akun ke supplier, tunggu 1-4 menit, jangan buat pesanan baru." % order_id)
    elif source == "balance":
        send_message(order["buyer_chat_id"], "Pesanan %s dibayar pakai saldo. Bot sedang buatkan akun ke supplier, tunggu 1-4 menit, jangan buat pesanan baru." % order_id)
    else:
        send_message(order["buyer_chat_id"], "Pembayaran %s dikonfirmasi admin. Bot sedang buatkan akun ke supplier, tunggu 1-4 menit, jangan buat pesanan baru." % order_id)
    # QRIS sekali pakai: begitu pembayaran diterima, hapus/pudarkan foto
    # QRIS-nya seperti bot MM, supaya tidak bisa di-scan lagi.
    fade_qris(order["buyer_chat_id"], order)
    _proc = None
    if not order.get("processing_message_id"):
        # Kirim sekali saja per order: pesan Memproses sekarang persisten
        # (tidak dihapus lagi), jadi pengiriman ulang tiap percobaan akan
        # menumpuk duplikat di chat admin.
        _proc = send_message(ADMIN_CHAT_ID, "Memproses order %s ke supplier%s (via %s)..." % (
            order_id, " (PRE-ORDER GXP, menunggu admin supplier)" if is_preorder else " (timeout 300 detik)", source))
        order["processing_message_id"] = ((_proc.get("result") or {}).get("message_id")
                                          if _proc.get("ok") else None)
        save_one_order(order)
    domain = order.get("domain") if order.get("domain") not in (None, "", "otomatis") else None
    if order.get("product") == GACHA_PRODUCT_ID:
        # Gacha: domain & password acak dari supplier, tipe acak.
        domain = None
        order["tipe"] = "acak"
    req_password = order.get("req_password") or None
    # PO Otomatis (Sendy, 6 Des 2026 03:08 WIB): jangan pernah kirim
    # "otomatis" ke supplier — kunci tipe konkret dulu (Urut dulu,
    # kalau belum cukup Random). Sapuan sudah mengunci sebelum
    # antrekan; ini jaring pengaman kalau ada jalur lain yang sampai
    # ke sini. Kalau keduanya belum cukup, order kembali antre.
    if order.get("tipe") == "otomatis":
        _res, _sw = _resolve_tipe(
            find_product(get_products(), order.get("product")),
            int(order.get("quantity") or 0), "otomatis",
            _available_reseller_balance())
        if _res is None:
            if order.get("po_regular"):
                _po_back_to_waiting(order, "tipe otomatis belum ready")
            return False
        order["tipe"] = _res
        save_one_order(order)
    email_style = "berurut" if order.get("tipe") == "urut" else "acak"
    _mm_key = _current_mm_idempotency_key(order)
    _record_mm_create(order, _mm_key)
    save_one_order(order)
    res = mm_create_order(order["product"], order["quantity"], _mm_key,
                          domain=domain, password=(None if order.get("product") == GACHA_PRODUCT_ID else req_password), email_style=email_style,
                          preorder=is_preorder)
    if not res.get("ok"):
        payload = res.get("json") or {}
        err = payload.get("error") or res.get("error") or {}
        code = err.get("code", "unknown")
        msg = err.get("message", "")
        # Simpan trx kalau MM sempat membuat order tapi responsnya
        # error (misal still_processing dengan trx_id, K9), supaya
        # sapuan nanti mengadopsi trx itu, bukan membuat order baru.
        if isinstance(err, dict) and err.get("trx_id"):
            order["trx_id"] = err["trx_id"]
        if code == "insufficient_balance":
            # Saldo habis SETELAH cek saldo lolos (saldo berubah di
            # antara cek dan create, atau order lain memakai saldo).
            # PO: saldo belum cukup — kembali antre + kabari admin
            # sekali, bukan dikredit (uang PO tetap menunggu giliran).
            if _is_po:
                _rotate_mm_idempotency_key(order, "insufficient_balance")
                save_one_order(order)
                _po_back_to_waiting(order, "saldo reseller kurang (402)")
                _po_alert_balance_once(order)
                save_one_order(order)
                return
            # (Sendy 2 Des 2026 23:09: tidak ada retry lagi) — gagal
            # terminal: uang pembeli langsung masuk dompet (kredit
            # toko), order ditutup. Admin tetap dikabari supaya topup
            # MM untuk order berikutnya. (Perbaikan 6 Des 2026: JANGAN
            # save_one_order(order) di sini — _refund_balance_order_
            # terminal sudah menyimpan status "refunded" lewat salinan
            # segar; menyimpan `order` yang basi (placing_order)
            # menimpa refunded kembali jadi placing_order.)
            _refund_balance_order_terminal(
                order, "saldo reseller kurang (402)")
            send_message(ADMIN_CHAT_ID,
                         "Topup MM dulu ya: saldo reseller kurang saat buat order %s. "
                         "Order sudah dikredit ke dompet pembeli. "
                         "Topup di portal (min Rp10.000, biaya sekitar Rp1.000) supaya order berikutnya bisa jalan." % order_id)
            fade_order_admin_msgs(order)
            return
        if is_preorder and order.get("trx_id"):
            # Pre-order (GXP GPY): MM sudah terima order-nya (trx
            # dibuat, pre_order waiting). BUKAN gagal: tandai
            # preorder_waiting, sapuan yang mem-poll sampai admin
            # supplier kirim akun / batalkan. Jangan pakai kalimat
            # "gagal diproses supplier" untuk order yang hanya menunggu.
            _set_preorder_waiting(order, order["trx_id"])
            fade_order_admin_msgs(order)
            save_one_order(order)
            return
        if _is_po and _is_mm_out_of_stock(code, msg):
            # PO Regular: MM bilang stok tidak cukup — catat batas
            # belajar, order kembali antre, bukan gagal. Sapuan
            # berikut coba lagi begitu stok kembali. Audit mendalam
            # 7 Des 2026, #3: sebelumnya hanya varian kode yang
            # persis "out_of_stock" yang kembali antre; varian lain
            # ("Out of stock", "stok ... tidak cukup (tersedia N)")
            # salah dikredit sehingga antrean PO hilang.
            note_mm_out_of_stock(order.get("product"), code, msg, order.get("tipe"),
                                 product.get("raw_stock") if product else None)
            _rotate_mm_idempotency_key(order, code or "out_of_stock")
            save_one_order(order)
            _po_back_to_waiting(order, "%s %s" % (code, msg))
            # 7 Des 2026: kalau macetnya karena domain pilihan pembeli
            # yang kering, tawarkan pindah ke Otomatis (satu kali).
            _maybe_offer_domain_switch(order, code, msg)
            fade_order_admin_msgs(order)
            return
        order["status"] = "failed_api"
        order["api_error"] = "%s %s" % (code, msg)
        save_one_order(order)
        # Batas stok belajar (Sendy 4 Des 2026): kalau MM bilang stok
        # tidak cukup, angka "tersedia N"-nya dicatat supaya pembeli
        # berikut tidak bisa bayar untuk stok yang tidak ada.
        note_mm_out_of_stock(order.get("product"), code, msg, order.get("tipe"),
                             product.get("raw_stock") if product else None)
        if code == "invalid_api_key":
            # Kunci supplier salah: kabari admin cara perbaikinya
            # (pesan ini tetap dikirim walau order langsung dikredit).
            send_message(ADMIN_CHAT_ID,
                         "API key salah / sudah diganti (401). Ganti key di portal, salin key LENGKAP yang tampil sekali (bukan yang tersensor di Profil), isi .env, restart bot.")
        _trx = order.get("trx_id")
        if _trx:
            # Ada trx: status belum jelas (order MM mungkin sedang
            # diproses) — poll sampai terminal. Sukses/gagal ditangani
            # penanganan umum di bawah; masih processing -> biarkan
            # failed_api, sapuan berikut poll lagi.
            _resolved = None
            _d = None
            for _ in range(15):
                _st, _d = _poll_mm_order_once(_trx)
                if _st in ("done", "failed"):
                    _resolved = _st
                    break
                time.sleep(20)
            if _resolved:
                res = {"ok": True, "json": {"data": _d}}
            else:
                log("fulfill %s: MM %s masih processing, serahkan ke sapuan berikut" % (order_id, _trx))
                if _is_po:
                    # PO: trx masih diproses — kembali antre (trx
                    # tetap tersimpan), sapuan preorder yang mem-poll.
                    _po_back_to_waiting(order, "trx masih diproses")
                    return
                send_message(ADMIN_CHAT_ID,
                             "Order %s: status ke supplier masih dicek (trx %s masih diproses). "
                             "Kalau terbukti gagal, uang masuk dompet pembeli." % (order_id, _trx))
                send_message(order["buyer_chat_id"],
                             "Pesanan %s gagal diproses supplier, bot sedang mengecek statusnya. "
                             "Kalau terbukti gagal, uangnya masuk ke dompet kamu." % order_id)
                fade_order_admin_msgs(order)
                save_one_order(order)
                return
        elif not _is_temporary_failure(order):
            # Penolakan jelas (stok habis, validasi, maintenance,
            # kunci salah, dsb): gagal terminal -> kredit dompet
            # langsung, jangan tunggu sapuan. KECUALI out_of_stock
            # untuk Regular berbayar: otomatis jadi Pre-Order
            # (Pengaman Maintenance, Sendy 6 Des 2026 01:57 WIB).
            if (not _is_po and order.get("product") in PO_REGULAR_PRODUCTS
                    and _is_mm_out_of_stock(code, msg)):
                _convert_paid_to_po(order)
                # 7 Des 2026: kalau gagalnya karena domain pilihan
                # pembeli yang kering, tawarkan pindah ke Otomatis.
                _maybe_offer_domain_switch(order, code, msg)
                fade_order_admin_msgs(order)
                return
            _refund_balance_order_terminal(order, "%s %s" % (code, msg))
            fade_order_admin_msgs(order)
            return
        else:
            # Error sementara (5xx, timeout, dsb): belum jelas order
            # masuk atau tidak. Biarkan failed_api; sapuan berikut
            # adopsi + poll dulu, baru kredit kalau terbukti gagal.
            # PO: jangan jadikan failed_api (sapuan kredit akan
            # mengkreditnya) — kembali antre. Kalau order MM sudah
            # terbuat, adopsi trx-nya supaya sapuan preorder yang
            # mem-poll, bukan membuat order baru.
            if _is_po:
                try:
                    _existing = _find_unclaimed_mm_order(order, load_orders())
                except Exception:
                    _existing = None
                if _existing and _existing.get("trx_id"):
                    # Cek ulang klaim di bawah lock (perawatan
                    # 16 Des 2026): snapshot _find_unclaimed bisa
                    # basi, dua resolver paralel bisa melihat trx
                    # yang sama sebagai bebas.
                    _adopt_mm_trx(order, _existing["trx_id"])
                elif code == "provision_incomplete":
                    _rotate_mm_idempotency_key(order, code)
                    save_one_order(order)
                _po_back_to_waiting(order, "%s %s" % (code, msg))
                return
            log("fulfill %s: create gagal (%s), serahkan ke sapuan berikut" % (order_id, code))
            send_message(ADMIN_CHAT_ID,
                         "Order %s gagal: %s %s. Status ke supplier sedang dicek; "
                         "kalau terbukti gagal, uang masuk dompet pembeli." % (order_id, code, msg))
            send_message(order["buyer_chat_id"],
                         "Pesanan %s gagal diproses supplier, bot sedang mengecek statusnya. "
                         "Kalau terbukti gagal, uangnya masuk ke dompet kamu." % order_id)
            fade_order_admin_msgs(order)
            save_one_order(order)
            return
    if _is_po:
        # Audit mendalam kedua 7 Des 2026, #6: kabari "sudah
        # giliran" HANYA setelah mm_create_order berhasil dipanggil
        # (sampai di sini = MM menerima order / trx terbuat) —
        # dulu dikirim sebelum create.
        send_message(order["buyer_chat_id"], "Pre-order %s sudah giliran, bot sedang buatkan akun ke supplier. Tunggu sebentar." % order_id)
    data = (res.get("json") or {}).get("data") or {}
    status = data.get("status")
    # Kalau MM masih memproses (status "processing"), JANGAN langsung
    # umumkan berhasil dan JANGAN buang ke delivery_failed (audit
    # 2 Des 2026, K2): poll trx-nya sampai selesai. Kalau akhirnya
    # gagal -> failed_api (sapuan berikut mengkredit dompet). Kalau
    # masih processing setelah ~5 menit -> failed_api +
    # still_processing, trx tetap tersimpan supaya sapuan mengadopsi
    # trx yang sama.
    if status == "processing" and data.get("trx_id"):
        _tid = data["trx_id"]
        order["trx_id"] = _tid
        _record_mm_create(order, order.get("mm_idempotency_key") or order_id)
        save_one_order(order)
        if is_preorder:
            # Pre-order (GXP GPY): akun dikirim admin manual, bisa
            # berjam-jam. JANGAN poll 5 menit di sini dan JANGAN
            # jadikan failed_api — tandai preorder_waiting, sapuan
            # yang mem-poll berkala (max 1x/menit per order).
            _set_preorder_waiting(order, _tid)
            fade_order_admin_msgs(order)
            save_one_order(order)
            return
        _resolved = None
        for _ in range(15):
            _st, _d = _poll_mm_order_once(_tid)
            if _st == "done":
                data = _d
                status = _d.get("status")
                _resolved = "done"
                break
            if _st == "failed":
                data = _d
                status = _d.get("status")
                _resolved = "failed"
                break
            # processing / unknown: tunggu, jangan buang trx.
            time.sleep(20)
        if _resolved is None:
            if _is_po:
                # PO: trx masih diproses — kembali antre (trx tetap
                # tersimpan), sapuan preorder yang mem-poll.
                _po_back_to_waiting(order, "trx masih diproses")
                return
            order["status"] = "failed_api"
            order["api_error"] = "still_processing: order %s masih diproses MM, sapuan berikut poll lagi" % _tid
            save_one_order(order)
            log("fulfill %s: MM %s masih processing, serahkan ke sapuan berikut" % (order_id, _tid))
            return
    if status in ("success", "partial") and (data.get("accounts") or []):
        order["trx_id"] = data.get("trx_id")
        order["accounts"] = data.get("accounts") or []
        order["accounts_created"] = data.get("accounts_created")
        order["bonus_accounts"] = data.get("bonus_accounts")
        order["password"] = data.get("password")
        order["domain_final"] = data.get("domain")
        order["expires_at"] = data.get("expires_at")
        order["charged"] = data.get("charged")
        order["refunded"] = data.get("refunded")
        _set_order_done(order)
        save_one_order(order)
        # Order berhasil dibuat: katalog terbukti benar, hapus batas
        # stok belajar produk ini (Sendy 4 Des 2026).
        clear_stock_ceiling(order.get("product"), order.get("tipe"))
        # 7 Des 2026: order berhasil di domain ini membuktikan batas
        # domain itu sudah basi — hapus supaya pembeli berikutnya
        # dengan domain yang sama tidak ditahan sia-sia.
        clear_domain_cap(order.get("product"),
                         order.get("domain_final") or order.get("domain"))
        # KREDIT PARSIAL DOMPET: akun yang gagal dibuat supplier
        # masuk ke dompet pembeli (harga jual per akun); akun
        # yang jadi tetap dikirim seperti biasa.
        _balance_partial_refund(order, data)
    else:
        if is_preorder and status == "processing":
            # Pre-order (GXP GPY): MM bilang processing tapi tidak
            # bawa trx_id. Order sudah dibuat di supplier; sapuan
            # akan adopsi order MM-nya lewat idempotency_key.
            _set_preorder_waiting(order, order.get("trx_id"))
            fade_order_admin_msgs(order)
            save_one_order(order)
            return
        # MM bilang gagal (atau status tidak dikenal): JANGAN kirim
        # "PESANAN API BERHASIL" (audit 2 Des 2026, K2). Gagal terminal
        # (Sendy 2 Des 2026 23:09: tidak ada retry lagi) -> uang
        # pembeli langsung masuk dompet (kredit toko), order ditutup.
        # KECUALI out_of_stock (Pengaman Maintenance, Sendy 6 Des
        # 2026 01:57 WIB): PO kembali antre, order berbayar Regular
        # otomatis jadi Pre-Order — bukan dikredit.
        _merr = data.get("error") or {}
        _mcode = _merr.get("code", status or "failed")
        _mmsg = _merr.get("message", "")
        if _is_mm_out_of_stock(_mcode, _mmsg):
            note_mm_out_of_stock(order.get("product"), _mcode, _mmsg,
                                 order.get("tipe"),
                                 product.get("raw_stock") if product else None)
            if _is_po:
                # PO: order MM gagal karena stok — hapus trx (order
                # gagal, bukan yang bisa dipoll), kembali antre.
                order["trx_id"] = None
                if _mm_terminal_failure_safe_to_retry(data):
                    _rotate_mm_idempotency_key(
                        order, _mcode or "out_of_stock")
                save_one_order(order)
                _po_back_to_waiting(order, "out_of_stock")
                fade_order_admin_msgs(order)
                return
            if order.get("product") in PO_REGULAR_PRODUCTS:
                order["trx_id"] = None
                save_one_order(order)
                _convert_paid_to_po(order)
                fade_order_admin_msgs(order)
                return
        if _is_po and _is_temporary_failure(
                {"api_error": "%s %s" % (_mcode, _mmsg)}):
            # PO Regular gagal sementara (mis. provision_incomplete
            # 300/300 saat restock 14 Des 2026 23:57 WIB): order MM
            # memang gagal, tapi pembeli PO tidak boleh kehilangan
            # antrean dan direfund terminal. Kembali antre seperti
            # jalur stok habis; sapuan coba lagi di restock berikut.
            order["trx_id"] = None
            if _mm_terminal_failure_safe_to_retry(data):
                _rotate_mm_idempotency_key(
                    order, _mcode or "gagal terminal")
            save_one_order(order)
            _po_back_to_waiting(order, "%s %s" % (_mcode, _mmsg))
            fade_order_admin_msgs(order)
            return
        order["trx_id"] = data.get("trx_id") or order.get("trx_id")
        order["status"] = "failed_api"
        order["api_error"] = "%s %s" % (_mcode, _mmsg)
        save_one_order(order)
        note_mm_out_of_stock(order.get("product"),
                             _mcode, _mmsg, order.get("tipe"),
                             product.get("raw_stock") if product else None)
        if _refund_balance_order_terminal(order, order["api_error"]):
            fade_order_admin_msgs(order)
            # (Perbaikan 6 Des 2026: JANGAN save_one_order(order) di
            # sini — terminal sudah menyimpan status "refunded" lewat
            # salinan segar; menyimpan `order` yang basi (failed_api)
            # menimpa refunded kembali jadi failed_api.)
            return
        # Kredit tidak jalan (misal sudah dikredit sebelumnya): pastikan
        # statusnya tertutup sebagai refunded, jangan biarkan nyangkut
        # di failed_api.
        if order.get("balance_refunded") or order.get("wallet_credited"):
            order["status"] = "refunded"
            save_one_order(order)
            fade_order_admin_msgs(order)
            return
        log("fulfill %s: MM status %s, kredit dompet gagal (%s), cek manual" % (
            order_id, status, order["api_error"][:80]))
        send_message(ADMIN_CHAT_ID,
                     "⚠️ Order %s gagal di supplier (status MM: %s) tapi tidak bisa dikredit ke dompet pembeli. Cek manual." % (
                         order_id, status))
        fade_order_admin_msgs(order)
        save_one_order(order)
        return
    # SUKSES terkonfirmasi (status success/partial + akun ada): baru
    # sekarang kirim "PESANAN API BERHASIL" ke admin (format bot MM).
    created = order.get("accounts_created") or len(order.get("accounts") or [])
    bonus = order.get("bonus_accounts") or 0
    if bonus:
        jumlah = "%s dipesan → %s akun (bonus %s)" % (order["quantity"], created, bonus)
    else:
        jumlah = "%s akun" % created
    admin_text = ("✅ PESANAN API BERHASIL\n"
                  "─────────────────\n"
                  "ID Transaksi\n"
                  "%s\n"
                  "\n"
                  "Produk\n"
                  "%s\n"
                  "\n"
                  "Jumlah\n"
                  "%s\n"
                  "\n"
                  "Akun dibuat\n"
                  "%s berhasil\n"
                  "\n"
                  "Domain\n"
                  "%s\n"
                  "\n"
                  "Password\n"
                  "%s\n"
                  "\n"
                  "Gaya email\n"
                  "%s\n"
                  "─────────────────\n"
                  "Dibayar %s\n"
                  "Sisa saldo %s" % (
                      order["trx_id"], order.get("product_name"),
                      jumlah, created,
                      order.get("domain_final") or order.get("domain") or "-",
                      order.get("password") or order.get("req_password") or "-",
                      "Berurut" if order.get("tipe") == "urut" else "Acak",
                      rp(order.get("charged") or 0),
                      rp(balance - (order.get("charged") or 0))))
    if order.get("refunded"):
        admin_text += "\nRefund %s" % rp(order.get("refunded"))
    _ok = send_message(ADMIN_CHAT_ID, admin_text)
    order["success_message_id"] = ((_ok.get("result") or {}).get("message_id")
                                   if _ok.get("ok") else None)
    save_one_order(order)
    if _is_po:
        # PO Regular: pesan pembuka "Pre-order kamu sudah jadi!"
        # SEBELUM daftar akun standar.
        _send_po_done_opener(order)
    if not deliver_accounts(order):
        order["status"] = "delivery_failed"
        save_one_order(order)
        log("fulfill %s: akun gagal terkirim, status delivery_failed" % order_id)
        return False
    # Order selesai: pudarkan pesan admin per-order biar chat tidak numpuk.
    fade_order_admin_msgs(order)
    save_one_order(order)
    maybe_notify_loyalty_tier_up(order)
    return True


def fade_admin_notify(order, done_text, button_message_id=None):
    """Pudarkan notifikasi bukti bayar di chat admin setelah dikonfirmasi
    atau ditolak: hapus pesan notifikasi + forward bukti bayarnya.
    Kalau hapus gagal (misal pesan sudah terlalu lama), edit teks
    notifikasi jadi penanda selesai dan hapus tombolnya, supaya tidak
    bisa ditekan lagi. Dipakai admin_confirm dan admin_reject."""
    if not order or not ADMIN_CHAT_ID:
        return
    proof_id = order.get("admin_proof_message_id")
    if proof_id:
        delete_message(ADMIN_CHAT_ID, proof_id)
    notify_id = order.get("admin_notify_message_id")
    if notify_id:
        res = delete_message(ADMIN_CHAT_ID, notify_id)
        if not res.get("ok"):
            edit_message(ADMIN_CHAT_ID, notify_id, done_text,
                         reply_markup={"inline_keyboard": []})
    if button_message_id and button_message_id != notify_id:
        res = delete_message(ADMIN_CHAT_ID, button_message_id)
        if not res.get("ok"):
            edit_message(ADMIN_CHAT_ID, button_message_id, done_text,
                         reply_markup={"inline_keyboard": []})


def admin_confirm(order_id, admin_chat_id, button_message_id=None):
    """Konfirmasi manual admin (tombol di pesan bukti bayar). Guard status
    di sini, eksekusi di fulfill_paid_order. Hanya awaiting_admin yang
    bisa dikonfirmasi (audit 2 Des 2026, K1): placing_order berarti
    sudah ada fulfill yang berjalan, jadi tolak supaya tidak dobel."""
    orders = load_orders()
    order = find_order(orders, order_id)
    if not order:
        send_message(admin_chat_id, "Order %s tidak ditemukan." % order_id)
        return
    if order["status"] != "awaiting_admin":
        send_message(admin_chat_id, "Order %s sudah %s, tidak bisa dikonfirmasi lagi." % (
            order_id, order["status"]))
        return
    # Order yang diparkir karena akun gagal terkirim (T3): akunnya SUDAH
    # dibuat di supplier dan tersimpan di order. Jangan panggil fulfill
    # (itu akan membuat order MM BARU dan modal terpotong lagi) — cukup
    # coba kirim ulang akun yang tersimpan. Berhasil -> done.
    if order.get("delivery_parked") and order.get("accounts"):
        if deliver_accounts(order):
            _set_order_done(order)
            order["delivery_parked"] = False
            save_one_order(order)
            maybe_notify_loyalty_tier_up(order)
            send_message(admin_chat_id,
                         "✅ Akun order %s berhasil dikirim ulang ke pembeli." % order_id)
        else:
            send_message(admin_chat_id,
                         "⚠️ Akun order %s masih gagal dikirim ke pembeli. "
                         "Coba kirim manual dari daftar akun di order ini." % order_id)
        return
    # Pudarkan dulu notifikasi adminnya sebelum proses order (bisa
    # sampai 300 detik), supaya tombol tidak bisa ditekan dua kali.
    fade_admin_notify(order, "✅ Sudah dikonfirmasi, order %s sedang diproses." % order_id,
                      button_message_id=button_message_id)
    _queue_fulfill(order_id, "admin")


def admin_reject(order_id, admin_chat_id, button_message_id=None):
    """Tolak order (tombol di pesan bukti bayar). Guard status (audit
    2 Des 2026, K5): hanya order Manual yang masih awaiting_admin dan
    BELUM dibayar (tanpa auto_paid) yang boleh ditolak. Order yang
    sudah placing_order/done, atau sudah dibayar otomatis (auto_paid),
    TIDAK boleh ditolak — modal sudah terpotong / akun sedang dibuat.
    Muat fresh di bawah lock supaya tidak menimpa status yang baru
    berubah."""
    with DATA_LOCK:
        orders = load_orders()
        order = find_order(orders, order_id)
        if not order:
            send_message(admin_chat_id, "Order %s tidak ditemukan." % order_id)
            return
        if order.get("status") != "awaiting_admin" or order.get("auto_paid"):
            send_message(admin_chat_id,
                         "Order %s sudah %s, tidak bisa ditolak lagi." % (
                             order_id, order.get("status")))
            return
        order["status"] = "rejected"
        save_one_order(order)
    fade_admin_notify(order, "❌ Order %s ditolak." % order_id,
                      button_message_id=button_message_id)
    send_message(admin_chat_id, "Order %s ditolak. Refund pembeli secara manual kalau sudah transfer." % order_id)
    send_message(order["buyer_chat_id"], "Maaf, bukti bayar pesanan %s ditolak." % order_id)


# ---------------- Handler update Telegram ----------------

def handle_input_state(chat_id, username, text):
    """Tangani teks saat bot menunggu input (password / jumlah manual)."""
    state = get_state(chat_id).get("input")
    if state == "password":
        pw = text.strip()
        if len(pw) < 8 or " " in pw:
            send_message(chat_id, "Password minimal 8 karakter dan tanpa spasi. Ketik lagi, atau tekan Acak.")
            return True
        save_pref(chat_id, "password", pw)
        clear_state(chat_id)
        show_settings(chat_id)
        return True
    if state in ("qty_gsuite", "qty_hotmail"):
        draft = get_state(chat_id).get("draft") or {}
        is_hotmail = state == "qty_hotmail"
        min_qty = MIN_HOTMAIL_QTY if is_hotmail else MIN_GSUITE_QTY
        try:
            qty = int(text.strip().replace(".", "").replace(",", ""))
        except ValueError:
            send_message(chat_id, "Jumlah harus angka. Contoh: %s" % min_qty)
            return True
        if qty < min_qty:
            send_message(chat_id, "❌ Minimal pembelian adalah %s akun (kamu ketik %s).\n"
                         "Ketik jumlah %s atau lebih, atau /start untuk kembali." % (
                             min_qty, qty, min_qty))
            return True
        # Audit mendalam 7 Des 2026, S12: batas atas jumlah per order.
        if qty > MAX_ORDER_QTY:
            send_message(chat_id, "❌ Maksimal pembelian adalah %s akun (kamu ketik %s).\n"
                         "Ketik jumlah %s atau kurang, atau /start untuk kembali." % (
                             MAX_ORDER_QTY, qty, MAX_ORDER_QTY))
            return True
        clear_state(chat_id)
        if is_hotmail:
            show_hotmail_order(chat_id, qty=qty)
        else:
            show_gsuite_order(chat_id, qty=qty, dur=draft.get("dur") or "7",
                              tipe=draft.get("tipe") or "otomatis")
        return True
    if state == "vote_question":
        # Admin buat voting: pertanyaan dulu, lalu pilihan satu-satu.
        q = text.strip()
        if len(q) < 3:
            send_message(chat_id,
                         "Pertanyaannya terlalu pendek. Ketik pertanyaan votingnya.")
            return True
        if len(q) > 300:
            send_message(chat_id,
                         "Pertanyaannya terlalu panjang (maksimal 300 karakter). Ketik lagi yang lebih pendek.")
            return True
        vote_show_options_prompt(
            chat_id, {"question": q, "options": []})
        return True
    if state == "vote_option":
        # Admin buat voting: tiap pesan teks = satu pilihan.
        draft = get_state(chat_id).get("draft") or {}
        question = (draft.get("question") or "").strip()
        opts = list(draft.get("options") or [])
        if not question:
            clear_state(chat_id)
            send_message(chat_id,
                         "Draf voting hilang, mulai lagi dari /admin → 🗳 Buat Voting.")
            return True
        opt = text.strip()
        if not opt:
            send_message(chat_id, "Pilihannya kosong. Ketik teks pilihan.")
            return True
        if len(opt) > 80:
            send_message(chat_id,
                         "Pilihannya terlalu panjang (maksimal 80 karakter). Ketik lagi yang lebih pendek.")
            return True
        if any(o.lower() == opt.lower() for o in opts):
            send_message(chat_id,
                         "Pilihan itu sudah ada. Ketik pilihan lain.")
            return True
        if len(opts) >= VOTE_MAX_OPTIONS:
            send_message(chat_id,
                         "Sudah %s pilihan (maksimal). Tap ✅ Selesai untuk lanjut ke preview." % VOTE_MAX_OPTIONS)
            return True
        opts.append(opt)
        draft = {"question": question, "options": opts}
        if len(opts) >= VOTE_MAX_OPTIONS:
            # Sudah maksimal: bersihkan input yang menunggu, simpan
            # draf saja, langsung tampilkan preview.
            clear_state(chat_id)
            set_state(chat_id, draft=draft)
            vote_show_preview(chat_id, draft)
            return True
        vote_show_options_prompt(chat_id, draft)
        return True
    if state == "channel_input":
        # Admin set channel: ketik @username channel. "batal" membatalkan.
        # channel_set_finish TIDAK membersihkan state kalau getChat gagal,
        # supaya admin bisa ketik lagi username yang benar.
        username = text.strip()
        if username.lower() == "batal":
            clear_state(chat_id)
            send_message(chat_id, "Set channel dibatalkan.")
            return True
        if not username:
            send_message(chat_id,
                         "Username channel kosong. Ketik @username channel, contoh: @namachannel.")
            return True
        channel_set_finish(chat_id, username)
        return True
    if state == "testi_text":
        # Pembeli kirim testimoni: maks 300 karakter, lebih panjang
        # ditolak dengan pesan minta persingkat (jangan dipotong
        # diam-diam); input tetap menunggu supaya bisa ketik ulang.
        txt = text.strip()
        if not txt:
            send_message(chat_id,
                         "Testimoninya kosong. Ketik testimoni kamu, "
                         "atau /start untuk kembali.")
            return True
        if len(txt) > TESTI_MAX_LEN:
            send_message(chat_id,
                         "Testimoninya terlalu panjang (%s karakter, "
                         "maksimal %s). Persingkat dulu, lalu kirim lagi."
                         % (len(txt), TESTI_MAX_LEN))
            return True
        testi_submit(chat_id, username, txt)
        return True
    return False


def _cmd(text):
    """Ambil token perintah dari pesan (audit 2 Des 2026, S8): kata
    pertama, huruf kecil, sufiks @namabot dibuang. startswith("/start")
    akan cocok juga dengan "/startfoo" atau "/start123" — perintah
    harus dicocokkan SECARA EKSAK supaya teks yang kebetulan berawalan
    sama tidak menjalankan perintah admin."""
    if not text:
        return ""
    tok = text.strip().split()[0].lower()
    if "@" in tok:
        tok = tok.split("@", 1)[0]
    return tok


def handle_message(msg):
    chat = msg.get("chat") or {}
    chat_id = chat.get("id")
    from_user = msg.get("from") or {}
    username = from_user.get("username") or ""
    first_name = from_user.get("first_name") or ""
    text = (msg.get("text") or "").strip()
    if not chat_id:
        return
    track_user(chat_id, username, first_name)
    cmd = _cmd(text)
    if cmd == "/start":
        clear_state(chat_id)
        _parts = text.strip().split()
        _payload = _parts[1].lower() if len(_parts) > 1 else ""
        if _payload in WEB_START_TO_DUR:
            # Deep link dari website: langsung layar order produk itu.
            show_gsuite_order(chat_id, dur=WEB_START_TO_DUR[_payload])
            return
        if _payload == "web_hotmail":
            show_hotmail_intro(chat_id)
            return
        if _payload == "web_gxp":
            # Deep link GXP dari website (Sendy 5 Des 2026, push GXP):
            # langsung layar intro GXP.
            show_gxp_intro(chat_id)
            return
        show_menu(chat_id, username)
        return
    if cmd == "/info":
        show_info(chat_id, username)
        return
    if cmd == "/admin":
        if not _is_admin_message(msg):
            send_message(chat_id, "❌ Akses Ditolak\n"
                         "Kamu tidak memiliki izin untuk mengakses menu admin.")
            return
        show_admin_panel(chat_id)
        return
    if cmd == "/users":
        if not _is_admin_message(msg):
            send_message(chat_id, "Perintah ini hanya untuk admin.")
            return
        show_users(chat_id)
        return
    if cmd == "/katalog":
        send_message(chat_id, format_catalog(get_products(force=False), chat_id),
                     reply_markup=main_menu_keyboard(chat_id))
        return
    if cmd == "/batal":
        order = cancel_pending_order(chat_id)
        if order and order.get("status") == "cancelled":
            send_message(chat_id, "Pesanan %s dibatalkan. QRIS-nya sudah dihapus, jangan transfer lagi." % order["order_id"])
        elif not order:
            # Tidak ada order aktif: mungkin yang menunggu adalah
            # topup saldo (15 Des 2026).
            if not cancel_pending_topup(chat_id):
                send_message(chat_id, "Tidak ada pesanan aktif.")
        return
    if cmd == "/saldo":
        if not _is_admin_message(msg):
            send_message(chat_id, "Perintah ini hanya untuk admin.")
            return
        res = mm_get_account()
        if res.get("ok"):
            data = (res.get("json") or {}).get("data") or {}
            send_message(chat_id, "Saldo reseller: %s\nStatus: %s\nReseller ID: %s" % (
                rp(data.get("balance", 0)), data.get("status"), data.get("reseller_id")))
        else:
            err = ((res.get("json") or {}).get("error") or {})
            send_message(chat_id, "Gagal cek saldo: %s %s" % (err.get("code"), err.get("message")))
        return
    if cmd == "/stok":
        show_stock(chat_id)
        return
    if cmd == "/vote":
        if not _is_admin_message(msg):
            send_message(chat_id, "Perintah ini hanya untuk admin.")
            return
        vote_start(chat_id)
        return
    if cmd == "/broadcast":
        if not _is_admin_message(msg):
            send_message(chat_id, "Perintah ini hanya untuk admin.")
            return
        pesan = text[len("/broadcast"):].strip()
        if not pesan:
            send_message(chat_id, "Pakai: /broadcast <pesan>\nContoh: /broadcast Stok Regular sudah ready, sikat!")
            return
        # Preview + konfirmasi dulu sebelum kirim (aturan Sendy 1 Des 2026:
        # broadcast SELALU preview dulu; audit, catatan N3).
        _set_broadcast_pending(chat_id, pesan)
        send_message(chat_id,
                     "📣 Preview broadcast:\n\n%s\n\nKirim ke semua pengguna?" % pesan,
                     reply_markup=inline_keyboard([
                         [("✅ Kirim", "broadcast:confirm", "success")],
                         [("❌ Batal", "broadcast:cancel", "danger")],
                     ]))
        return
    if cmd == "/resetorder":
        if not _is_admin_message(msg):
            send_message(chat_id, "Perintah ini hanya untuk admin.")
            return
        parts = text.split()
        if len(parts) < 2:
            send_message(chat_id, "Pakai: /resetorder <ORDER_ID>\nContoh: /resetorder GSB-20261128-ABCDEF")
            return
        orders = load_orders()
        order = find_order(orders, parts[1].strip())
        if not order:
            send_message(chat_id, "Order %s tidak ditemukan." % parts[1].strip())
            return
        # Guard seperti cancel (audit 2 Des 2026, T1): reset TIDAK boleh
        # membatalkan order yang sudah dibayar / sedang diproses / selesai.
        # Cek gateway dulu, fail closed (kalau tidak bisa dicek, tolak).
        _st = order.get("status")
        _refuse = None
        if _st in ("placing_order", "done", "delivery_failed"):
            _refuse = "Order %s sudah %s, tidak bisa direset." % (order["order_id"], _st)
        elif _st == "awaiting_karuhun":
            _pstate, _, _ = _karuhun_check_any_paid(order)
            if _pstate != "unpaid":
                _refuse = ("Order %s tidak bisa direset: pembayaran %s. "
                           "Cek dulu ke Karuhun/admin." % (
                               order["order_id"],
                               "sudah masuk" if _pstate == "paid" else "tidak bisa dicek sekarang"))
        elif _st == "awaiting_ipaymu" and order.get("ipaymu_trx_id"):
            _ires = ipaymu_check_transaction(order["ipaymu_trx_id"])
            if not _ires.get("ok"):
                _refuse = "Order %s tidak bisa direset: status bayar iPaymu tidak bisa dicek sekarang." % order["order_id"]
            else:
                _, _idata = _ipaymu_status(_ires.get("json"))
                _istate, _ = gateway_payment_state(_idata)
                if _istate != "unpaid":
                    _refuse = "Order %s tidak bisa direset: pembayaran %s." % (
                        order["order_id"], "sudah masuk" if _istate == "paid" else "tidak bisa dicek sekarang")
        elif _st == "awaiting_2328":
            _info = pay2328_get_payment(order["order_id"])
            if not _info:
                _refuse = "Order %s tidak bisa direset: status bayar crypto tidak bisa dicek sekarang." % order["order_id"]
            elif _info.get("payment_status") in ("paid", "overpaid"):
                _refuse = "Order %s tidak bisa direset: pembayaran crypto sudah masuk." % order["order_id"]
        elif _st == "awaiting_admin" and (order.get("auto_paid") or order.get("proof_received_at")):
            _refuse = "Order %s tidak bisa direset: sudah dibayar / bukti sudah diterima admin." % order["order_id"]
        if _refuse:
            log("resetorder %s ditolak: %s" % (order["order_id"], _refuse))
            send_message(chat_id, _refuse)
            return
        # Minta konfirmasi eksplisit (T1): reset membatalkan order dan
        # pembeli harus order ulang — jangan sekali ketik langsung jalan.
        _RESET_PENDING[order["order_id"]] = {"admin": chat_id, "at": int(time.time())}
        send_message(chat_id,
                     "Reset order %s?\nStatus sekarang: %s\n"
                     "Order jadi dibatalkan dan pembeli harus order lagi." % (
                         order["order_id"], _st),
                     reply_markup=inline_keyboard([
                         [("✅ Ya, reset order ini", "reset:confirm:%s" % order["order_id"], "danger")],
                         [("❌ Batal", "reset:cancel:%s" % order["order_id"])],
                     ]))
        return
    if cmd == "/laporan":
        if not _is_admin_message(msg):
            send_message(chat_id, "Perintah ini hanya untuk admin.")
            return
        send_weekly_summary()
        send_monthly_summary()
        return
    # Input yang ditunggu (nama custom / password) didahulukan.
    if text and handle_input_state(chat_id, username, text):
        return
    # Bukti bayar: foto/dokumen gambar atau teks saat menunggu bukti.
    if msg.get("photo") or msg.get("document") or text:
        if handle_proof(chat_id, msg):
            return
    send_message(chat_id, "Ketik /start untuk lihat menu dan order.",
                 reply_markup=main_menu_keyboard(chat_id))


# ---------- Beli Lagi (review 2 Des 2026) ----------
# Pembeli lama tidak perlu mengulang semua langkah: tombol "🔄 Beli
# Lagi" mengulang produk + jumlah terakhir dalam satu ketuk. Harga
# tetap harga normal saat itu (promo hanya kalau pembeli masih
# memenuhi syarat — show_gsuite_order yang menentukannya), dan cek
# stok/saldo tetap jalan saat tekan Bayar seperti order biasa.
REORDER_DUR = {"regular_1d": "1", "regular_3d": "3", "regular_7d": "7"}


def _reorder_params(chat_id, order):
    """Parameter ulangi order (produk, jumlah, durasi, tipe) atau None
    kalau order bukan milik pembeli ini / produknya tidak bisa diulang
    (YouTube B dijeda permanen). Dipisah supaya bisa dites."""
    if not isinstance(order, dict):
        return None
    if order.get("buyer_chat_id") != chat_id:
        return None
    pid = order.get("product")
    try:
        qty = int(order.get("quantity") or 0)
    except Exception:
        qty = 0
    if pid == "hotmail":
        if qty < MIN_HOTMAIL_QTY:
            return None
        return {"product": "hotmail", "quantity": qty, "dur": None,
                "tipe": order.get("tipe") or "urut"}
    if pid == GACHA_PRODUCT_ID:
        if qty not in GACHA_QUANTITIES:
            return None
        return {"product": GACHA_PRODUCT_ID, "quantity": qty, "dur": None,
                "tipe": "acak"}
    if pid == "gxp_gpy":
        if qty < MIN_GXP_QTY:
            return None
        return {"product": "gxp_gpy", "quantity": qty, "dur": None,
                "tipe": order.get("tipe") or "urut"}
    if pid in REORDER_DUR:
        if qty < MIN_GSUITE_QTY:
            return None
        return {"product": pid, "quantity": qty, "dur": REORDER_DUR[pid],
                "tipe": order.get("tipe") or "urut"}
    return None


def handle_callback(query):
    data = query.get("data") or ""
    msg = query.get("message") or {}
    chat = msg.get("chat") or {}
    chat_id = chat.get("id")
    from_user = query.get("from") or {}
    username = from_user.get("username") or ""
    first_name = from_user.get("first_name") or ""
    message_id = msg.get("message_id")
    # Pengaman Maintenance (Sendy, 6 Des 2026): simpan id callback
    # query di thread ini, supaya gerbang bayar bisa menjawabnya
    # dengan popup alert kalau produk maintenance.
    _set_current_callback_query_id(query.get("id"))
    _CURRENT_CALLBACK_QUERY.chat_id = chat_id
    _reset_callback_answered()
    # Cabang bayar yang bisa kena gerbang maintenance JANGAN dijawab
    # polos di sini: Telegram hanya menerima SATU jawaban per
    # callback_query_id, jadi jawaban polos di sini akan membuat
    # popup alert gerbang gagal 400 'query is too old...'. Cabang
    # itu menjawab sendiri tepat satu kali (popup kalau maintenance,
    # polos kalau tidak) lewat finally di tiap cabangnya. Cabang
    # "reorder:" tidak masuk daftar — cabangnya hanya menampilkan
    # layar order, tidak mencapai gerbang (cabang reorder kedua yang
    # memanggil handle_reorder tidak terjangkau).
    _defer_answer = (
        data == "bayar" or data == "po_bayar"
        or data.startswith("pay:balance:")
        or data.startswith("pay:auto:")
        or data.startswith("karuhun:regen:")
        or data.startswith("pay:crypto:")
        or data.startswith("pay:2328:"))
    if not _defer_answer:
        _answer_callback_once()
    if not chat_id:
        return
    track_user(chat_id, username, first_name)
    if data == "noop":
        return
    if data == "menu":
        clear_state(chat_id)
        show_menu(chat_id, username, message=msg)
        return
    if data == "saldo":
        show_saldo(chat_id, message=msg)
        return
    if data == "account":
        # Menu Akun Saya (perapihan beranda, Sendy 7 Des 2026 22:00 WIB).
        show_account(chat_id, message=msg)
        return
    if data == "language":
        # Layar pilihan bahasa (Sendy 11 Des 2026 20:08 WIB).
        show_language(chat_id, message=msg)
        return
    if data in ("lang:id", "lang:en"):
        save_pref(chat_id, "lang", data.split(":", 1)[1])
        _LANG_CACHE["mtime"] = None
        show_menu(chat_id, username, message=msg)
        return
    # ---- Testimoni Pembeli (Sendy, 7 Des 2026) ----
    if data == "testimoni":
        testi_show_list(chat_id, message=msg)
        return
    if data == "testi:new":
        testi_start(chat_id)
        return
    if data.startswith("testi:approve:"):
        if not _is_admin_callback(query):
            send_message(chat_id, "Hanya admin yang bisa menerbitkan testimoni.")
            return
        testi_approve(chat_id, data.split(":", 2)[2], message=msg)
        return
    if data.startswith("testi:reject:"):
        if not _is_admin_callback(query):
            send_message(chat_id, "Hanya admin yang bisa menolak testimoni.")
            return
        testi_reject(chat_id, data.split(":", 2)[2], message=msg)
        return
    if data.startswith("testi:del:"):
        if not _is_admin_callback(query):
            send_message(chat_id, "Hanya admin yang bisa menghapus testimoni.")
            return
        testi_delete(chat_id, data.split(":", 2)[2], message=msg)
        return
    if data == "sk":
        show_sk(chat_id, 1, message=msg)
        return
    if data.startswith("skpage:"):
        try:
            page = int(data.split(":", 1)[1])
        except ValueError:
            return
        show_sk(chat_id, page, message=msg)
        return
    if data == "info":
        show_info(chat_id, username, message=msg)
        return
    if data == "loyalty_info":
        show_loyalty_info(chat_id, message=msg)
        return
    if data == "giveaway":
        show_giveaway(chat_id, message=msg)
        return
    if data == "profil":
        show_profil(chat_id, username, message=msg)
        return
    if data == "riwayat":
        show_riwayat(chat_id, message=msg)
        return
    if data == "stock":
        # Refresh Stock ala supplier: ambil stok live dan edit pesan
        # yang ditekan (foto -> caption, teks -> teks).
        show_menu(chat_id, username, message=msg, force=True)
        return
    if data == "users":
        if not _is_admin_callback(query):
            send_message(chat_id, "Hanya admin yang bisa melihat daftar pengguna.")
            return
        show_users(chat_id)
        return
    if data == "admin_panel":
        if not _is_admin_callback(query):
            send_message(chat_id, "Hanya admin yang bisa membuka panel admin.")
            return
        show_admin_panel(chat_id)
        return
    if data == "admin_restart":
        if not _is_admin_callback(query):
            send_message(chat_id, "Hanya admin yang bisa restart bot.")
            return
        admin_restart(chat_id)
        return
    if data == "admin_diag":
        if not _is_admin_callback(query):
            send_message(chat_id, "Hanya admin yang bisa diagnosa QRIS.")
            return
        # (S9): konfirmasi dulu — diagnosa membuat 1 pembayaran tes
        # Rp2.048 yang tidak dibayar (membakar 1 kode unik Karuhun).
        # Jangan jalan hanya karena tombol tertekan tidak sengaja.
        _DIAG_PENDING.add(chat_id)
        send_message(chat_id,
                     "🩺 Diagnosa QRIS membuat 1 pembayaran tes Rp2.048 "
                     "yang tidak dibayar (kedaluwarsa sendiri 1 jam). Lanjutkan?",
                     reply_markup=inline_keyboard([
                         [("✅ Ya, jalankan diagnosa", "admin_diag:confirm", "success")],
                         [("❌ Batal", "admin_diag:cancel", "danger")],
                     ]))
        return
    if data == "admin_diag:confirm":
        if not _is_admin_callback(query):
            send_message(chat_id, "Hanya admin yang bisa diagnosa QRIS.")
            return
        if chat_id not in _DIAG_PENDING:
            send_message(chat_id, "Tidak ada diagnosa yang menunggu konfirmasi.")
            return
        _DIAG_PENDING.discard(chat_id)
        admin_diag(chat_id)
        return
    if data == "admin_diag:cancel":
        if not _is_admin_callback(query):
            send_message(chat_id, "Hanya admin yang bisa diagnosa QRIS.")
            return
        _DIAG_PENDING.discard(chat_id)
        send_message(chat_id, "Diagnosa QRIS dibatalkan.")
        return
    if data == "admin_status":
        if not _is_admin_callback(query):
            send_message(chat_id, "Hanya admin yang bisa lihat status.")
            return
        admin_status(chat_id)
        return
    if data == "admin_log":
        if not _is_admin_callback(query):
            send_message(chat_id, "Hanya admin yang bisa lihat log.")
            return
        admin_log(chat_id)
        return
    if data == "admin_pending":
        if not _is_admin_callback(query):
            send_message(chat_id, "Hanya admin yang bisa lihat pesanan pending.")
            return
        admin_pending(chat_id)
        return
    if data == "admin_wallet" or data.startswith("admin_wallet:"):
        if not _is_admin_callback(query):
            send_message(chat_id, "Hanya admin yang bisa lihat cadangan dompet.")
            return
        _page = 1
        if ":" in data:
            try:
                _page = int(data.split(":", 1)[1])
            except ValueError:
                _page = 1
        show_wallet_reserve(chat_id, page=_page,
                            message_id=message_id if ":" in data else None)
        return
    if data == "admin_profit":
        if not _is_admin_callback(query):
            send_message(chat_id, "Hanya admin yang bisa lihat keuntungan bersih.")
            return
        show_profit_summary(chat_id)
        return
    if data.startswith("pause:"):
        if not _is_admin_callback(query):
            send_message(chat_id, "Hanya admin yang bisa jeda jualan.")
            return
        pid = data.split(":", 1)[1]
        # Load-modify-save dibungkus DATA_LOCK (audit 2 Des 2026, S16).
        with DATA_LOCK:
            paused = load_paused()
            if paused.get(pid):
                paused.pop(pid, None)
                note = "▶️ Jualan %s dilanjutkan lagi." % pid
            else:
                paused[pid] = True
                note = "⏸ Jualan %s dijeda. Pembeli tidak bisa bayar sampai dilanjutkan." % pid
            save_paused(paused)
        send_message(chat_id, note)
        show_admin_panel(chat_id)
        return
    if data.startswith("karuhun_provider:"):
        if not _is_admin_callback(query):
            send_message(chat_id, "Hanya admin yang bisa ganti provider Karuhun.")
            return
        _cur = get_karuhun_provider()
        _sel = data.split(":", 1)[1]
        if _sel == "switch":
            _idx = (KARUHUN_PROVIDER_CHOICES.index(_cur)
                    if _cur in KARUHUN_PROVIDER_CHOICES else -1)
            _new = KARUHUN_PROVIDER_CHOICES[(_idx + 1) % len(KARUHUN_PROVIDER_CHOICES)]
        elif _sel in KARUHUN_PROVIDER_CHOICES:
            _new = _sel
        else:
            send_message(chat_id, "Provider Karuhun tidak dikenal.")
            return
        if set_karuhun_provider(_new):
            send_message(chat_id,
                         "Provider Karuhun diganti: %s → %s. "
                         "Transaksi baru langsung memakai %s, tanpa restart." % (
                             KARUHUN_PROVIDER_NAMES.get(_cur, _cur),
                             KARUHUN_PROVIDER_NAMES.get(_new, _new),
                             KARUHUN_PROVIDER_NAMES.get(_new, _new)))
            log("admin ganti provider Karuhun: %s -> %s" % (_cur, _new))
        else:
            send_message(chat_id, "Gagal ganti provider Karuhun. Coba lagi.")
        show_admin_panel(chat_id)
        return
    if data == "settings":
        show_settings(chat_id, message=msg)
        return
    if data.startswith("ws:"):
        ws = data.split(":", 1)[1]
        if ws in ("regular_1d", "youtube_b_35d"):
            save_pref(chat_id, "workspace", ws)
            show_settings(chat_id, message=msg)
        return
    if data == "set_domain":
        show_set_domain(chat_id, message=msg)
        return
    if data == "set_pass":
        show_set_pass(chat_id, message=msg)
        return
    if data.startswith("dom:"):
        domain = data.split(":", 1)[1]
        save_pref(chat_id, "domain", domain)
        clear_state(chat_id)
        show_settings(chat_id, message=msg)
        return
    if data == "pass:acak":
        save_pref(chat_id, "password", "")
        clear_state(chat_id)
        show_settings(chat_id, message=msg)
        return
    if data == "order":
        # Layar Order pakai banner + efek confetti (Sendy 5 Des 2026).
        show_order_menu_with_banner(chat_id, message=msg)
        return
    if data == "order_gsuite":
        show_gsuite_order(chat_id, message=msg)
        return
    if data == "order_youtube":
        show_gsuite_order(chat_id, qty=DEFAULT_GSUITE_QTY, dur="35",
                          tipe=get_prefs(chat_id).get("tipe") or "otomatis",
                          message=msg)
        return
    if data == "order_gacha":
        show_gacha_intro(chat_id, message=msg)
        return
    if data == "order_hotmail":
        show_hotmail_intro(chat_id, message=msg)
        return
    if data == "order_gxp":
        show_gxp_intro(chat_id, message=msg)
        return
    if data.startswith("reorder:"):
        _oid = data.split(":", 1)[1]
        _order = find_order(load_orders(), _oid)
        _params = _reorder_params(chat_id, _order) if _order else None
        if not _params:
            send_message(chat_id, "Pesanan itu tidak bisa diulangi. Silakan order baru dari menu.")
            return
        if _params["product"] == "hotmail":
            show_hotmail_order(chat_id, qty=_params["quantity"], message=msg)
        elif _params["product"] == GACHA_PRODUCT_ID:
            show_gacha_order(chat_id, qty=_params["quantity"], message=msg)
        elif _params["product"] == "gxp_gpy":
            show_gxp_order(chat_id, qty=_params["quantity"], message=msg)
        else:
            show_gsuite_order(chat_id, qty=_params["quantity"],
                              dur=_params["dur"], tipe=_params["tipe"],
                              message=msg)
        return
    if data.startswith("oq:"):
        try:
            qty = int(data.split(":", 1)[1])
        except ValueError:
            return
        draft = get_state(chat_id).get("draft") or {}
        # Audit mendalam 7 Des 2026, S12: callback buatan bisa minta
        # jumlah di atas batas tombol (maks 500). Tolak + tampilkan
        # layar jumlah dengan 500.
        if qty > MAX_ORDER_QTY:
            send_message(chat_id, "❌ Maksimal pembelian adalah %s akun." % MAX_ORDER_QTY)
            show_gsuite_order(chat_id, qty=MAX_ORDER_QTY, dur=draft.get("dur") or "7",
                              tipe=draft.get("tipe") or "otomatis", message=msg)
            return
        if qty == draft.get("quantity"):
            return
        show_gsuite_order(chat_id, qty=qty, dur=draft.get("dur") or "7",
                          tipe=draft.get("tipe") or "otomatis", message=msg)
        return
    if data.startswith("odur:"):
        dur = data.split(":", 1)[1]
        # Audit mendalam 7 Des 2026, S12: durasi tak dikenal (callback
        # buatan) sebelumnya jatuh diam-diam ke default — tolak.
        if dur not in ("1", "3", "7", "35"):
            log("callback odur tak dikenal: %s" % dur)
            return
        draft = get_state(chat_id).get("draft") or {}
        if dur == draft.get("dur"):
            return
        show_gsuite_order(chat_id, qty=draft.get("quantity") or DEFAULT_GSUITE_QTY,
                          dur=dur, tipe=draft.get("tipe") or "otomatis",
                          message=msg)
        return
    if data.startswith("oview7:"):
        # Upsell 7 Hari (Sendy 4 Des 2026): tombol di pesan tawaran
        # setelah akun 1 Hari terkirim — buka layar order 7 Hari
        # dengan jumlah yang sama seperti order yang baru selesai.
        try:
            qty = int(data.split(":", 1)[1])
        except ValueError:
            qty = DEFAULT_GSUITE_QTY
        show_gsuite_order(chat_id, qty=qty, dur="7",
                          tipe=get_prefs(chat_id).get("tipe") or "otomatis",
                          message=msg)
        return
    if data.startswith("otipe:"):
        tipe = data.split(":", 1)[1]
        # Audit mendalam 7 Des 2026, S12: tipe tak dikenal (callback
        # buatan) sebelumnya jatuh diam-diam ke default — tolak.
        if tipe not in ("urut", "acak", "otomatis"):
            log("callback otipe tak dikenal: %s" % tipe)
            return
        draft = get_state(chat_id).get("draft") or {}
        if tipe == draft.get("tipe"):
            return
        show_gsuite_order(chat_id, qty=draft.get("quantity") or DEFAULT_GSUITE_QTY,
                          dur=draft.get("dur") or "7", tipe=tipe,
                          message=msg)
        return
    if data.startswith("ohq:"):
        try:
            qty = int(data.split(":", 1)[1])
        except ValueError:
            return
        draft = get_state(chat_id).get("draft") or {}
        if qty == draft.get("quantity"):
            return
        show_hotmail_order(chat_id, qty=qty, message=msg)
        return
    if data.startswith("ogcq:"):
        try:
            qty = int(data.split(":", 1)[1])
        except ValueError:
            return
        if qty not in GACHA_QUANTITIES:
            return
        show_gacha_order(chat_id, qty=qty, message=msg)
        return
    if data.startswith("ogq:"):
        try:
            qty = int(data.split(":", 1)[1])
        except ValueError:
            return
        if qty not in GXP_QUANTITIES:
            return
        show_gxp_order(chat_id, qty=qty, message=msg)
        return
    if data == "oqty_custom":
        set_state(chat_id, input_state="qty_gsuite")
        send_message(chat_id, "✏️ Jumlah Manual (Regular)\n\nKetik jumlah akun yang mau dibeli (angka saja).\nMinimal 10 akun, contoh: 25")
        return
    if data == "ohqty_custom":
        set_state(chat_id, input_state="qty_hotmail")
        send_message(chat_id, "✏️ Jumlah Manual (Hotmail)\n\nKetik jumlah akun yang mau dibeli (angka saja).\nMinimal 200 akun, contoh: 250")
        return
    if data.startswith("topup:"):
        try:
            _amt = int(data.split(":", 1)[1])
        except ValueError:
            return
        create_topup(chat_id, username, _amt)
        return
    if data.startswith("pay:balance:"):
        try:
            order_id = data.split(":", 2)[2]
            pay_with_balance(chat_id, order_id)
        finally:
            _answer_callback_plain_once()
        return
    if data.startswith("reorder:"):
        order_id = data.split(":", 1)[1]
        handle_reorder(chat_id, username, order_id, message=msg)
        return
    if data == "bayar":
        try:
            create_order_and_show_qris(chat_id, username)
        finally:
            _answer_callback_plain_once()
        return
    if data == "po_bayar":
        # Pre-Order Regular (Sendy, 6 Des 2026): tombol Pre-Order di
        # layar order saat stok habis — buat order PO (gerbang stok +
        # saldo dilewati, jadi order biasa kalau stok ternyata cukup).
        try:
            create_order_and_show_qris(chat_id, username, is_po=True)
        finally:
            _answer_callback_plain_once()
        return
    if data.startswith("notify:"):
        # Kabari saya kalau ready (Sendy, 7 Des 2026: tiru MM):
        # daftar tunggu stok, gratis — bot kabari sekali begitu
        # produk itu restock, lalu nama dihapus dari daftar.
        _pid = data.split(":", 1)[1]
        if _pid not in PO_REGULAR_PRODUCTS:
            return
        _name = WATCHLIST_PRODUCT_NAMES.get(_pid) or _pid
        if watchlist_add(_pid, chat_id):
            send_message(chat_id,
                         "Siap, begitu stok %s ready, bot kabari kamu." % _name)
        else:
            send_message(chat_id,
                         "Kamu sudah masuk daftar tunggu %s, bot kabari "
                         "begitu ready." % _name)
        return
    if data == "preorder_list":
        show_preorder_list(chat_id, message=msg)
        return
    if data.startswith("po_list:"):
        dur = data.split(":", 1)[1]
        if dur not in ("1", "3", "7"):
            return
        draft = get_state(chat_id).get("draft") or {}
        show_gsuite_order(chat_id, qty=draft.get("quantity") or DEFAULT_GSUITE_QTY,
                          dur=dur, tipe=draft.get("tipe") or "otomatis",
                          message=msg)
        return
    if data == "po_queue":
        show_po_queue(chat_id, message=msg)
        return
    if data == "po_queue:regular":
        show_po_queue_detail(chat_id, "regular", message=msg)
        return
    if data == "po_queue:gxp":
        show_po_queue_detail(chat_id, "gxp", message=msg)
        return
    if data.startswith("po_cancel:"):
        order_id = data.split(":", 1)[1]
        orders = load_orders()
        order = find_order(orders, order_id)
        if not order or order.get("buyer_chat_id") != chat_id:
            return
        if order.get("status") != "preorder_waiting" or not order.get("po_regular"):
            send_message(chat_id, "Pre-order ini sudah tidak bisa dibatalkan (status: %s)." % (
                STATUS_LABEL.get(order.get("status"), order.get("status"))))
            return
        # Konfirmasi batal (teks persis draf desain bagian 5).
        send_message(chat_id,
                     "Yakin batalkan pre-order ini?\n\n"
                     "ID Pesanan: %s\n"
                     "Produk: %s\n"
                     "Uang %s kembali penuh ke dompet kamu." % (
                         order_id, _po_product_label(order),
                         rp(_po_paid_amount(order))),
                     reply_markup=inline_keyboard([
                         [("Ya, batalkan", "po_cancel_yes:%s" % order_id, "danger")],
                         [("Tidak, tetap antre", "po_cancel_no:%s" % order_id, "primary")],
                     ]))
        return
    if data.startswith("po_cancel_yes:"):
        order_id = data.split(":", 1)[1]
        # Audit mendalam 7 Des 2026, #10: cek status + kredit + tandai
        # refunded WAJIB dalam satu DATA_LOCK (satu kunci dengan klaim
        # fulfill dan flip sapuan PO). Sebelumnya cek di luar lock:
        # sapuan bisa mengantrekan PO ke fulfill di antara cek dan
        # kredit, lalu pembeli dapat uang kembali DAN akun tetap
        # dibuat. Pesan ke pembeli dikirim SETELAH lock dilepas.
        _cancel_outcome = None  # None = berhasil; "gone" / "credit_failed"
        _cancel_status = None
        _cancel_amount = 0
        with DATA_LOCK:
            orders = load_orders()
            order = find_order(orders, order_id)
            if not order or order.get("buyer_chat_id") != chat_id:
                _cancel_outcome = "gone"
                _cancel_status = None
            elif order.get("status") != "preorder_waiting" or not order.get("po_regular"):
                _cancel_outcome = "gone"
                _cancel_status = order.get("status")
            else:
                _cancel_amount = _po_paid_amount(order)
                # Kredit penuh via low-level _refund_balance_order (bukan
                # _refund_balance_order_terminal — fungsi itu mengirim pesan
                # generiknya sendiri; teks batal PO di sini memakai draf
                # desain persis).
                if _refund_balance_order(
                        order, _cancel_amount,
                        "pre-order Regular dibatalkan pembeli"):
                    fresh = find_order(load_orders(), order_id)
                    if fresh:
                        fresh["status"] = "refunded"
                        save_one_order(fresh)
                else:
                    _cancel_outcome = "credit_failed"
        if _cancel_outcome == "gone":
            if _cancel_status is None:
                return
            send_message(chat_id, "Pre-order ini sudah tidak bisa dibatalkan (status: %s)." % (
                STATUS_LABEL.get(_cancel_status, _cancel_status)))
            return
        if _cancel_outcome == "credit_failed":
            send_message(chat_id, "Pre-order ini tidak bisa dibatalkan sekarang, coba lagi sebentar lagi.")
            return
        amount = _cancel_amount
        bal = get_user_balance(chat_id)
        hello = ("@" + username) if username else (first_name or "kamu")
        send_message(chat_id,
                     "Hai %s, pre-order kamu sudah dibatalkan.\n"
                     "%s sudah kembali ke dompet kamu. Saldo dompet sekarang:\n"
                     "%s. Bisa dipakai order lagi: order seperti biasa, lalu "
                     "pilih 💰 Bayar pakai Saldo di layar bayar.\n"
                     "Terima kasih sudah sabar menunggu 🙏" % (
                         hello, rp(amount), rp(bal)))
        if ADMIN_CHAT_ID:
            send_message(ADMIN_CHAT_ID,
                         "⏳ Pre-order %s dibatalkan pembeli (%s), %s kembali ke dompet." % (
                             order_id, _po_product_label(order), rp(amount)))
        # Hapus pesan konfirmasi (tombol Ya/Tidak) supaya tidak
        # ditekan dua kali.
        if message_id:
            delete_message(chat_id, message_id)
        return
    if data.startswith("po_cancel_no:"):
        # Batalkan niat batal: hapus pesan konfirmasi, PO tetap antre.
        if message_id:
            delete_message(chat_id, message_id)
        send_message(chat_id, "Oke, pre-order kamu tetap antre. Begitu stok kembali, akun langsung dikirim.")
        return
    if data == "domain_auto_screen":
        # Arahkan domain spesifik habis -> otomatis (15 Des 2026).
        save_pref(chat_id, "domain", "otomatis")
        _draft = get_state(chat_id).get("draft") or {}
        show_gsuite_order(chat_id, qty=_draft.get("quantity"),
                          dur=_draft.get("dur"),
                          tipe=_draft.get("tipe"))
        return
    if data == "domain_keep_screen":
        _dom = get_prefs(chat_id).get("domain")
        send_message(chat_id,
                     "Siap, tetap tunggu %s. Tekan Pre-Order untuk antre "
                     "sampai domain itu restock." % _dom)
        return
    if data.startswith("domain_auto:"):
        # Gerbang bayar: order belum bayar, ganti domain order +
        # prefs ke otomatis lalu tampilkan pilihan bayar lagi.
        order_id = data.split(":", 1)[1]
        with DATA_LOCK:
            orders = load_orders()
            order = find_order(orders, order_id)
            if not order or order.get("buyer_chat_id") != chat_id:
                return
            if order.get("status") == "preorder_waiting":
                order["domain_original"] = order.get("domain")
                order["domain"] = "otomatis"
                order["domain_switched"] = True
                save_one_order(order)
                send_message(chat_id, "Siap, domain diganti ke Otomatis. Bot coba lagi sebentar lagi, akun dikirim begitu dapat dari domain lain.")
                return
            order["domain_original"] = order.get("domain")
            order["domain"] = "otomatis"
            order["domain_switched"] = True
            order["status"] = "awaiting_payment_choice"
            save_one_order(order)
        save_pref(chat_id, "domain", "otomatis")
        show_payment_choice(chat_id, order, load_orders())
        return
    if data.startswith("domain_keep:"):
        order_id = data.split(":", 1)[1]
        orders = load_orders()
        order = find_order(orders, order_id)
        if not order or order.get("buyer_chat_id") != chat_id:
            return
        send_message(chat_id,
                     "Siap, tetap tunggu %s. Pesanan bisa dilanjutkan "
                     "sebagai Pre-Order dari layar order." % (
                         order.get("domain") or "domain pilihanmu"))
        _show_order_screen_for_order(chat_id, order)
        return
    if data.startswith("po_domain:auto:"):
        # Pembeli mau pindah ke Otomatis (tawaran 7 Des 2026): ganti
        # domain order jadi otomatis, sapuan berikut buatkan akun dari
        # domain lain yang stoknya cukup. Cek + ganti dalam satu
        # DATA_LOCK seperti po_cancel_yes, supaya tidak balapan dengan
        # klaim fulfill sapuan.
        order_id = data.split(":", 2)[2]
        _switched = None  # None = berhasil; "gone" / "done"
        _old_domain = None
        with DATA_LOCK:
            orders = load_orders()
            order = find_order(orders, order_id)
            if not order or order.get("buyer_chat_id") != chat_id:
                _switched = "gone"
            elif order.get("status") != "preorder_waiting" or not order.get("po_regular"):
                _switched = "done"
            else:
                _old_domain = order.get("domain")
                order["domain_original"] = _old_domain
                order["domain"] = "otomatis"
                order["domain_switched"] = True
                save_one_order(order)
        if _switched == "gone":
            return
        if _switched == "done":
            send_message(chat_id, "Pre-order ini sudah selesai, tidak perlu ganti domain lagi.")
            return
        if message_id:
            edit_message(chat_id, message_id,
                         "Siap, domain diganti ke Otomatis. Bot coba lagi sebentar lagi, akun dikirim begitu dapat dari domain lain.")
        else:
            send_message(chat_id, "Siap, domain diganti ke Otomatis. Bot coba lagi sebentar lagi, akun dikirim begitu dapat dari domain lain.")
        log("pembeli order %s pindah domain %s -> otomatis (tawaran diterima)"
            % (order_id, _old_domain))
        return
    if data.startswith("po_domain:keep:"):
        # Pembeli tetap mau domain pilihannya: tandai supaya tidak
        # ditawari lagi, PO tetap antre seperti biasa.
        order_id = data.split(":", 2)[2]
        _kept = None
        _keep_domain = None
        with DATA_LOCK:
            orders = load_orders()
            order = find_order(orders, order_id)
            if not order or order.get("buyer_chat_id") != chat_id:
                _kept = "gone"
            elif order.get("status") != "preorder_waiting" or not order.get("po_regular"):
                _kept = "done"
            else:
                _keep_domain = order.get("domain")
                order["domain_offer_declined"] = True
                save_one_order(order)
        if _kept == "gone":
            return
        if _kept == "done":
            send_message(chat_id, "Pre-order ini sudah selesai.")
            return
        if message_id:
            edit_message(chat_id, message_id,
                         "Siap, tetap tunggu %s. Pesananmu tetap antre, bot kabari begitu akun dikirim." % (_keep_domain or "domain pilihanmu"))
        else:
            send_message(chat_id, "Siap, tetap tunggu %s. Pesananmu tetap antre, bot kabari begitu akun dikirim." % (_keep_domain or "domain pilihanmu"))
        return
    if data.startswith(("pay:qris1_paused:", "pay:qris2_paused:",
                        "pay:auto_paused:")):
        # Sendy 1 Des 2026: tombol QRIS Otomatis tetap tampil walau
        # dinamis mati, tapi tidak bisa dipakai. Ketuk -> beri tahu
        # dijeda, pesanan tetap menunggu pilih cara bayar.
        order_id = data.split(":", 2)[2]
        orders = load_orders()
        order = find_order(orders, order_id)
        if not order or order.get("buyer_chat_id") != chat_id:
            return
        if order.get("status") != "awaiting_payment_choice":
            send_message(chat_id, "Pesanan ini sudah tidak bisa dipilih cara bayarnya.")
            return
        if data.startswith("pay:qris1_paused:"):
            send_message(chat_id, "⏸ QRIS 1 dijeda sementara, belum bisa dipakai. Silakan pakai QRIS 2.")
        elif data.startswith("pay:qris2_paused:"):
            send_message(chat_id, "⏸ QRIS 2 dijeda sementara, belum bisa dipakai. Silakan pakai QRIS 1.")
        else:
            send_message(chat_id, "⏸ QRIS Otomatis dijeda sementara, belum bisa dipakai. Silakan pakai QRIS Manual.")
        return
    if data.startswith("pay:auto:"):
        order_id = data.split(":", 2)[2]
        # (audit 2 Des 2026, S11): ketukan ganda. Jawaban callback
        # ditunda untuk cabang bayar (lihat awal handle_callback);
        # di sini abaikan ketukan kedua yang datang sebelum transaksi
        # pertama selesai dibuat, supaya tidak tercipta dua transaksi
        # Karuhun/iPaymu untuk satu order. Cek fresh status dulu,
        # lalu kunci per order.
        with _PAY_AUTO_LOCK:
            if order_id in _PAY_AUTO_IN_PROGRESS:
                _answer_callback_plain_once()
                return
            _PAY_AUTO_IN_PROGRESS.add(order_id)
        try:
            orders = load_orders()
            order = find_order(orders, order_id)
            if not order or order.get("buyer_chat_id") != chat_id:
                return
            if order.get("status") != "awaiting_payment_choice":
                # Order sudah awaiting_karuhun/ipaymu/2328 (ketukan
                # pertama berhasil membuat QR): abaikan diam-diam,
                # jangan buat transaksi baru. Status lain (expired/
                # cancelled/done): beri tahu pembeli.
                if order.get("status") in ("awaiting_karuhun", "awaiting_ipaymu", "awaiting_2328"):
                    return
                send_message(chat_id, "Pesanan ini sudah tidak bisa dipilih cara bayarnya.")
                return
            order["karuhun_provider"] = get_karuhun_provider()
            if show_dynamic_qris(chat_id, order, orders):
                return
            # Kunci cadangan dompet (18 Des 2026): pesan batas sudah
            # terkirim di show_dynamic_qris, buang penanda memori dan
            # diam, jangan kirim pesan generik QRIS tidak bisa dipakai.
            if order.pop("_reserve_lock_blocked", None):
                return
            # Kalau order dibatalkan karena stok habis (Pengaman
            # Maintenance di show_dynamic_qris: popup + layar order
            # Habis + Pre-Order), jangan kirim pesan generik lagi
            # supaya tidak membingungkan.
            if order.get("status") == "cancelled":
                return
            if not MANUAL_QRIS_ENABLED:
                kb = inline_keyboard([
                    [("❌ Batalkan", "batalkan", "danger")],
                ])
                send_message(chat_id, "⚠️ QRIS Otomatis sedang tidak bisa dipakai. QRIS Manual sudah tidak tersedia. Silakan coba lagi nanti atau batalkan.", reply_markup=kb)
            elif is_manual_qris_paused():
                kb = inline_keyboard([
                    [("❌ Batalkan", "batalkan", "danger")],
                ])
                send_message(chat_id, "⚠️ QRIS Otomatis sedang tidak bisa dipakai. QRIS Manual dijeda setiap hari jam 07:00–15:00 WIB, aktif lagi jam 15:00 WIB. Silakan coba lagi nanti atau batalkan.", reply_markup=kb)
            else:
                kb = inline_keyboard([
                    [("💳 Pakai QRIS Manual", "pay:manual:%s" % order_id, "success")],
                    [("❌ Batalkan", "batalkan", "danger")],
                ])
                send_message(chat_id, "⚠️ QRIS Otomatis sedang tidak bisa dipakai. Silakan pakai QRIS Manual, atau batalkan.", reply_markup=kb)
        finally:
            # Jaring pengaman jawaban callback (Pengaman Maintenance):
            # cabang bayar menjawab tepat satu kali — popup kalau
            # gerbang maintenance, polos kalau tidak.
            _answer_callback_plain_once()
            with _PAY_AUTO_LOCK:
                _PAY_AUTO_IN_PROGRESS.discard(order_id)
        return
    if data.startswith("karuhun:regen:"):
        try:
            order_id = data.split(":", 2)[2]
            orders = load_orders()
            order = find_order(orders, order_id)
            if not order or order.get("buyer_chat_id") != chat_id:
                return
            if order.get("status") != "expired_karuhun":
                send_message(chat_id, "Pesanan ini sudah tidak bisa dibuat QRIS baru.")
                return
            if not KARUHUN_ENABLED:
                send_message(chat_id, "QRIS Otomatis sedang tidak bisa dipakai.")
                return
            order["status"] = "awaiting_payment_choice"
            # Simpan token/nominal lama sebelum diganti QRIS baru, supaya
            # pembayaran ke QRIS lama tetap bisa terdeteksi (audit, S3).
            # Naikkan penghitung regen untuk Idempotency-Key (audit, S4).
            # (T10): sertakan stempel waktu "at" supaya _karuhun_order_tokens
            # bisa membuang token yang QR-nya sudah kedaluwarsa di server,
            # dan batasi daftar ke 3 terakhir.
            if order.get("karuhun_token"):
                old_list = order.get("karuhun_old_tokens") or []
                old_list.append({"token": order.get("karuhun_token"),
                                 "amount": order.get("karuhun_amount"),
                                 "at": int(time.time())})
                order["karuhun_old_tokens"] = old_list[-3:]
            order["karuhun_regen_count"] = int(order.get("karuhun_regen_count") or 0) + 1
            # QRIS baru belum di-fade: tanpa reset ini countdown QRIS
            # regen tidak pernah jalan (qris_faded masih True dari
            # QRIS lama yang kedaluwarsa, perawatan 16 Des 2026).
            order["qris_faded"] = False
            order["karuhun_provider"] = get_karuhun_provider()
            save_orders(orders)
            if show_dynamic_qris(chat_id, order, orders):
                return
            # Kunci cadangan dompet (18 Des 2026): pesan batas sudah
            # terkirim, buang penanda memori dan diam.
            if order.pop("_reserve_lock_blocked", None):
                return
            # Kalau order dibatalkan karena stok habis (Pengaman
            # Maintenance di show_dynamic_qris: popup + layar order
            # Habis + Pre-Order), jangan kirim pesan generik lagi.
            if order.get("status") == "cancelled":
                return
            send_message(chat_id, "⚠️ QRIS Otomatis sedang tidak bisa dipakai. Silakan coba lagi nanti atau batalkan.")
            return
        finally:
            _answer_callback_plain_once()
        return
    if data.startswith("pay:manual:"):
        order_id = data.split(":", 2)[2]
        orders = load_orders()
        order = find_order(orders, order_id)
        if not order or order.get("buyer_chat_id") != chat_id:
            return
        if order.get("status") != "awaiting_payment_choice":
            send_message(chat_id, "Pesanan ini sudah tidak bisa dipilih cara bayarnya.")
            return
        if not MANUAL_QRIS_ENABLED:
            send_message(chat_id, "QRIS Manual sudah tidak tersedia. Silakan pakai QRIS Otomatis.")
            return
        if is_manual_qris_paused():
            send_message(chat_id, "QRIS Manual dijeda setiap hari jam 07:00–15:00 WIB, aktif lagi jam 15:00 WIB. Silakan pakai QRIS Otomatis.")
            return
        show_static_qris(chat_id, order, orders)
        return
    if data.startswith("pay:crypto:"):
        try:
            order_id = data.split(":", 2)[2]
            orders = load_orders()
            order = find_order(orders, order_id)
            if not order or order.get("buyer_chat_id") != chat_id:
                return
            if order.get("status") != "awaiting_payment_choice":
                send_message(chat_id, "Pesanan ini sudah tidak bisa dipilih cara bayarnya.")
                return
            if not PAY2328_ENABLED:
                send_message(chat_id, "Pembayaran crypto belum aktif.")
                return
            show_crypto_choices(chat_id, order, orders)
            return
        finally:
            _answer_callback_plain_once()
        return
    if data.startswith("pay:2328:"):
        try:
            parts = data.split(":")
            if len(parts) != 4:
                return
            order_id, choice_key = parts[2], parts[3]
            orders = load_orders()
            order = find_order(orders, order_id)
            if not order or order.get("buyer_chat_id") != chat_id:
                return
            if order.get("status") != "awaiting_payment_choice":
                send_message(chat_id, "Pesanan ini sudah tidak bisa dipilih cara bayarnya.")
                return
            if show_crypto_payment(chat_id, order, orders, choice_key):
                return
            # Kalau order dibatalkan karena stok habis (Pengaman
            # Maintenance di show_crypto_payment: popup + layar order
            # Habis + Pre-Order), jangan kirim pesan generik lagi
            # supaya tidak membingungkan.
            if order.get("status") == "cancelled":
                return
            kb = inline_keyboard([
                [("🪙 Pilih jaringan lain", "pay:crypto:%s" % order_id, "primary")],
                [("⚡ Pakai QRIS Otomatis", "pay:auto:%s" % order_id, "success")],
                [("💳 Pakai QRIS Manual", "pay:manual:%s" % order_id, "primary")],
                [("❌ Batalkan", "batalkan", "danger")],
            ])
            send_message(chat_id, "⚠️ Crypto untuk jaringan itu sedang tidak bisa dipakai. Silakan pilih jaringan lain atau QRIS.", reply_markup=kb)
            return
        finally:
            _answer_callback_plain_once()
        return
    if data.startswith("pay:back:"):
        order_id = data.split(":", 2)[2]
        orders = load_orders()
        order = find_order(orders, order_id)
        if not order or order.get("buyer_chat_id") != chat_id:
            return
        if order.get("status") != "awaiting_payment_choice":
            send_message(chat_id, "Pesanan ini sudah tidak bisa dipilih cara bayarnya.")
            return
        picker_id = order.get("qris_buttons_message_id")
        if picker_id:
            delete_message(chat_id, picker_id)
            order["qris_buttons_message_id"] = None
            save_orders(orders)
        show_payment_choice(chat_id, order, orders)
        return
    if data.startswith("2328check:"):
        order_id = data.split(":", 1)[1]
        orders = load_orders()
        order = find_order(orders, order_id)
        if not order or order.get("buyer_chat_id") != chat_id:
            return
        if order.get("status") != "awaiting_2328":
            send_message(chat_id, "Pesanan ini sudah tidak menunggu pembayaran crypto.")
            return
        info = pay2328_get_payment(order_id)
        if not info:
            send_message(chat_id, "Belum bisa mengecek status, coba lagi sebentar lagi.")
            return
        st = info.get("payment_status")
        if st in ("paid", "overpaid"):
            send_message(chat_id, "Pembayaran diterima, akun sedang dibuat...")
            _queue_fulfill(order_id, "2328")
        elif st == "cancel":
            send_message(chat_id, "Invoice crypto ini sudah kedaluwarsa/dibatalkan.")
        else:
            send_message(chat_id, "Belum ada pembayaran masuk untuk pesanan %s (status: %s). Kirim %s ke alamat di atas." % (
                order_id, st,
                _fmt_crypto(order.get("pay2328_payer_amount") or "?",
                            order.get("pay2328_currency") or "")))
        return
    if data == "sudah_bayar":
        _o = find_pending_order(load_orders(), chat_id)
        if _o and _o.get("status") == "awaiting_payment_choice":
            send_message(chat_id, "Pilih dulu cara bayarnya di atas: QRIS Otomatis atau QRIS Manual.")
            return
        if _o and _o.get("status") == "awaiting_ipaymu":
            send_message(chat_id, "Pembayaran QRIS pesanan %s dicek otomatis oleh bot, tidak perlu kirim bukti. Tunggu sampai akun dibuat." % _o["order_id"])
            return
        if _o and _o.get("status") == "awaiting_karuhun":
            send_message(chat_id, "Pembayaran QRIS pesanan %s dicek otomatis oleh bot, tidak perlu kirim bukti. Tunggu sampai akun dibuat." % _o["order_id"])
            return
        if _o and _o.get("status") == "awaiting_2328":
            send_message(chat_id, "Pembayaran crypto pesanan %s dicek otomatis oleh bot, tidak perlu kirim bukti. Tunggu sampai akun dibuat." % _o["order_id"])
            return
        send_message(chat_id, "Silakan kirim screenshot bukti bayar di chat ini. "
                     "Admin akan konfirmasi, baru bot buatkan akun otomatis.")
        return
    if data == "broadcast:confirm":
        if not _is_admin_callback(query):
            send_message(chat_id, "Perintah ini hanya untuk admin.")
            return
        pesan = _pop_broadcast_pending(chat_id)
        if not pesan:
            send_message(chat_id, "Tidak ada broadcast yang menunggu konfirmasi.")
            return
        def _kirim_manual():
            ok, fail = broadcast_message(pesan)
            send_message(chat_id, "📣 Broadcast terkirim ke %s pengguna, gagal %s." % (ok, fail))

        enqueue_broadcast("manual", _kirim_manual,
                          job=("manual",
                               {"text": pesan, "admin_chat_id": chat_id},
                               None))
        send_message(chat_id,
                     "📣 Broadcast sedang dikirim di belakang layar, "
                     "bot tetap merespon. Hasilnya dikabari begitu selesai.")
        return
    if data == "broadcast:cancel":
        if not _is_admin_callback(query):
            send_message(chat_id, "Perintah ini hanya untuk admin.")
            return
        _pop_broadcast_pending(chat_id)
        send_message(chat_id, "Broadcast dibatalkan.")
        return
    # ---- Voting (Sendy, 7 Des 2026) ----
    if data == "vote:new":
        if not _is_admin_callback(query):
            send_message(chat_id, "Hanya admin yang bisa buat voting.")
            return
        vote_start(chat_id)
        return
    if data == "vote:results":
        if not _is_admin_callback(query):
            send_message(chat_id, "Hanya admin yang bisa lihat hasil voting.")
            return
        show_vote_results(chat_id, message=msg)
        return
    if data == "vote:opt:done":
        if not _is_admin_callback(query):
            send_message(chat_id, "Hanya admin yang bisa buat voting.")
            return
        _draft = (get_state(chat_id).get("draft") or {})
        _opts = _draft.get("options") or []
        if not (_draft.get("question") or "").strip() or len(_opts) < VOTE_MIN_OPTIONS:
            send_message(chat_id,
                         "Minimal %s pilihan dulu sebelum selesai. Ketik pilihan berikutnya." % VOTE_MIN_OPTIONS)
            return
        # Bersihkan input yang menunggu, simpan draf saja, tampilkan preview.
        clear_state(chat_id)
        set_state(chat_id, draft={"question": _draft.get("question"),
                                  "options": list(_opts)})
        vote_show_preview(chat_id, {"question": _draft.get("question"),
                                    "options": list(_opts)})
        return
    if data == "vote:opt:cancel":
        if not _is_admin_callback(query):
            send_message(chat_id, "Hanya admin yang bisa buat voting.")
            return
        clear_state(chat_id)
        send_message(chat_id, "Pembuatan voting dibatalkan.")
        return
    if data == "vote:send":
        if not _is_admin_callback(query):
            send_message(chat_id, "Hanya admin yang bisa kirim voting.")
            return
        vote_send_broadcast(chat_id)
        return
    if data == "vote:edit":
        if not _is_admin_callback(query):
            send_message(chat_id, "Hanya admin yang bisa ubah voting.")
            return
        _draft = (get_state(chat_id).get("draft") or {})
        if not (_draft.get("question") or "").strip():
            send_message(chat_id,
                         "Draf voting hilang, mulai lagi dari /admin → 🗳 Buat Voting.")
            return
        vote_show_options_prompt(chat_id, _draft)
        return
    if data == "vote:cancel":
        if not _is_admin_callback(query):
            send_message(chat_id, "Hanya admin yang bisa batalkan voting.")
            return
        clear_state(chat_id)
        send_message(chat_id, "Voting dibatalkan, tidak dikirim.")
        return
    if data == "vote:close":
        if not _is_admin_callback(query):
            send_message(chat_id, "Hanya admin yang bisa tutup voting.")
            return
        vote_close(chat_id)
        return
    if data.startswith("vote:preview:"):
        # Tombol A/B/C di layar preview admin: hanya contoh tampilan,
        # tidak dihitung sebagai suara.
        send_message(chat_id, "Ini preview, pilihan tidak dihitung.")
        return
    if data.startswith("vote:"):
        # Suara pengguna: vote:<poll_id>:<idx>. Callback query sudah
        # dijawab di awal handle_callback; konfirmasi tampil lewat
        # edit pesan pengguna di vote_cast.
        _parts = data.split(":")
        if len(_parts) != 3:
            log("callback vote tidak valid dari %s: %r" % (chat_id, data))
            return
        try:
            _idx = int(_parts[2])
        except ValueError:
            log("callback vote idx bukan angka dari %s: %r" % (chat_id, data))
            return
        if not vote_cast(chat_id, _parts[1], _idx, message=msg):
            _poll = _vote_find_poll(_parts[1])
            if _poll is None:
                send_message(chat_id, "Voting tidak ditemukan.")
            elif _poll.get("status") != "open":
                pass  # hasil akhir sudah ditampilkan vote_cast
            else:
                send_message(chat_id, "Pilihan tidak valid.")
        return
    # ---- Channel Telegram toko (Sendy, 7 Des 2026) ----
    if data == "channel:set":
        if not _is_admin_callback(query):
            send_message(chat_id, "Hanya admin yang bisa atur channel.")
            return
        channel_set_start(chat_id)
        return
    if data.startswith("reset:confirm:"):
        # (audit 2 Des 2026, T1): konfirmasi reset — cek ulang guard
        # dengan data fresh (status bisa berubah sejak /resetorder).
        if not _is_admin_callback(query):
            send_message(chat_id, "Perintah ini hanya untuk admin.")
            return
        _rid = data.split(":", 2)[2]
        _RESET_PENDING.pop(_rid, None)
        _orders = load_orders()
        _ord = find_order(_orders, _rid)
        if not _ord:
            send_message(chat_id, "Order %s tidak ditemukan." % _rid)
            return
        if _ord.get("status") in ("placing_order", "done", "delivery_failed",
                                  "cancelled"):
            send_message(chat_id, "Order %s sudah %s, tidak bisa direset." % (_rid, _ord.get("status")))
            return
        if _ord.get("status") in ("awaiting_karuhun", "awaiting_ipaymu", "awaiting_2328"):
            send_message(chat_id, "Order %s masih menunggu pembayaran, tidak bisa direset. "
                         "Batalkan dulu lewat /batal atau tunggu kedaluwarsa." % _rid)
            return
        _ord["status"] = "cancelled"
        _ord["api_error"] = "direset admin (%s)" % wib_str("%H:%M")
        save_orders(_orders)
        log("resetorder %s dikonfirmasi admin, order dibatalkan" % _rid)
        send_message(chat_id, "Order %s direset jadi dibatalkan. Pembeli bisa order lagi." % _rid)
        send_message(_ord["buyer_chat_id"], "Pesanan %s dibatalkan admin (order macet direset). Kamu bisa order lagi lewat /start." % _rid)
        return
    if data.startswith("reset:cancel:"):
        if not _is_admin_callback(query):
            send_message(chat_id, "Perintah ini hanya untuk admin.")
            return
        _rid = data.split(":", 2)[2]
        _RESET_PENDING.pop(_rid, None)
        send_message(chat_id, "Reset order %s dibatalkan." % _rid)
        return
    # ---- 4 fitur baru (Sendy, 7 Des 2026) ----
    if data == "sub:list":
        show_subscriptions(chat_id, message=msg)
        return
    if data == "sub:new":
        show_subscription_new(chat_id, message=msg)
        return
    if data.startswith("sub:prod:"):
        pid = data.split(":", 2)[2]
        if pid not in SUBSCRIPTION_PRODUCTS:
            return
        show_subscription_qty(chat_id, pid, message=msg)
        return
    if data.startswith("sub:qty:"):
        parts = data.split(":")
        if len(parts) != 4:
            return
        pid = parts[2]
        if pid not in SUBSCRIPTION_PRODUCTS:
            return
        try:
            qty = int(parts[3])
        except ValueError:
            return
        if qty not in GSUITE_QUANTITIES:
            return
        show_subscription_confirm(chat_id, pid, qty, message=msg)
        return
    if data.startswith("sub:confirm:"):
        parts = data.split(":")
        if len(parts) != 4:
            return
        pid = parts[2]
        try:
            qty = int(parts[3])
        except ValueError:
            return
        sub, err = subscription_create(chat_id, pid, qty)
        if sub is None:
            send_message(chat_id, err or "Langganan tidak bisa dibuat.")
            show_subscriptions(chat_id, message=msg)
            return
        send_message(chat_id,
                     "✅ Langganan aktif: %s • %s akun tiap %s hari. "
                     "Siklus pertama %s, dibayar otomatis dari saldo kamu." % (
                         _sub_label(sub), qty, sub["interval_days"],
                         wib_str("%d %b %Y", sub["next_due"])))
        show_subscriptions(chat_id, message=msg)
        return
    # (sub:cancel_yes/no dicek SEBELUM sub:cancel: — awalan
    # "sub:cancel:" juga cocok dengan "sub:cancel_yes:".)
    if data.startswith("sub:cancel_yes:"):
        sid = data.split(":", 2)[2]
        _sdata = _load_subscriptions()
        _done = False
        for s in _sdata.get("subscriptions") or []:
            if (s.get("id") == sid and s.get("pemilik") == chat_id
                    and s.get("status") == "aktif"):
                s["status"] = "dibatalkan"
                _done = True
        if _done:
            _save_subscriptions(_sdata)
            # JANGAN hapus pesan konfirmasi: layar daftar di bawah
            # mengedit pesan ini jadi daftar terbaru (edit pesan yang
            # sudah dihapus gagal diam-diam dan daftar tidak refresh).
            send_message(chat_id, "Langganan dibatalkan.")
        else:
            send_message(chat_id, "Langganan itu tidak ditemukan / sudah batal.")
        show_subscriptions(chat_id, message=msg)
        return
    if data.startswith("sub:cancel_no:"):
        if message_id:
            delete_message(chat_id, message_id)
        send_message(chat_id, "Oke, langganan kamu tetap jalan.")
        return
    if data.startswith("sub:cancel:"):
        sid = data.split(":", 2)[2]
        sub = next((s for s in _load_subscriptions().get("subscriptions") or []
                    if s.get("id") == sid and s.get("pemilik") == chat_id
                    and s.get("status") == "aktif"), None)
        if not sub:
            send_message(chat_id, "Langganan itu tidak ditemukan / sudah batal.")
            return
        send_message(chat_id,
                     "Yakin batalkan langganan %s (%s akun tiap %s hari)?" % (
                         _sub_label(sub), sub.get("quantity"), sub.get("interval_days")),
                     reply_markup=inline_keyboard([
                         [("Ya, batalkan", "sub:cancel_yes:%s" % sid, "danger")],
                         [("Tidak, tetap jalan", "sub:cancel_no:%s" % sid, "primary")],
                     ]))
        return
    if data == "batalkan":
        # Tombol Batalkan di pesan QRIS topup membatalkan topup-nya,
        # bukan order lain yang kebetulan aktif (15 Des 2026).
        _topup_btn = None
        for _t in load_topups():
            if (_t.get("buyer_chat_id") == chat_id
                    and _t.get("status") == "awaiting_karuhun"
                    and message_id in (_t.get("qris_buttons_message_id"),
                                       _t.get("qris_message_id"))):
                _topup_btn = _t
                break
        if _topup_btn and cancel_pending_topup(
                chat_id, topup_id=_topup_btn.get("topup_id")):
            return
        order = cancel_pending_order(chat_id, button_message_id=message_id)
        if order and order.get("status") == "cancelled":
            send_message(chat_id, "Pesanan %s dibatalkan. QRIS-nya sudah dihapus, jangan transfer lagi." % order["order_id"],
                         reply_markup=main_menu_keyboard(chat_id))
        elif not order:
            if not cancel_pending_topup(chat_id):
                send_message(chat_id, "Tidak ada pesanan aktif.",
                             reply_markup=main_menu_keyboard(chat_id))
        return
    if data.startswith("emails:"):
        send_emails_only(chat_id, data.split(":", 1)[1])
        return
    if data.startswith("confirm:"):
        if not _is_admin_callback(query):
            send_message(chat_id, "Hanya admin yang bisa konfirmasi.")
            return
        admin_confirm(data.split(":", 1)[1], chat_id, button_message_id=message_id)
        return
    if data.startswith("reject:"):
        if not _is_admin_callback(query):
            send_message(chat_id, "Hanya admin yang bisa menolak.")
            return
        admin_reject(data.split(":", 1)[1], chat_id, button_message_id=message_id)
        return
    # Audit mendalam 7 Des 2026, R1: callback tak dikenal sebelumnya
    # diabaikan diam-diam — tidak ada jejak di log kalau ada tombol
    # usang / callback buatan yang ditekan. Catat supaya bisa dilacak.
    log("callback tak dikenal dari %s: %r" % (chat_id, data))


# ---------------- Guard single-instance + heartbeat thread ----------------
def _is_admin_callback(query):
    """Gate admin untuk callback (audit 2 Des 2026, S7): SELALU cek
    query["from"]["id"] == ADMIN_ID, bukan cuma chat_id. Di grup/channel
    chat_id != penekan tombol; tanpa cek from.id, orang lain bisa
    menekan tombol admin. Balik True hanya kalau penekannya admin."""
    try:
        _from = query.get("from") or {}
        _fid = _from.get("id")
        _cid = (query.get("message") or {}).get("chat", {}).get("id")
        return bool(ADMIN_CHAT_ID) and _fid == ADMIN_CHAT_ID and _cid == ADMIN_CHAT_ID
    except Exception:
        return False


def _is_admin_message(msg):
    """Gate admin untuk perintah (S7): cek message["from"]["id"]."""
    try:
        _from = msg.get("from") or {}
        return bool(ADMIN_CHAT_ID) and _from.get("id") == ADMIN_CHAT_ID \
            and msg.get("chat", {}).get("id") == ADMIN_CHAT_ID
    except Exception:
        return False


# (audit 2 Des 2026, S14): dua proses bot tidak boleh jalan bersamaan —
# keduanya membaca/menulis orders.json yang sama dan saling menimpa
# status (ini sumber hilangnya order D5E885). Guard: file PID/lock
# dengan flock non-blocking; proses kedua keluar dengan pesan jelas.
# (S6): heartbeat ditulis dari thread terpisah supaya tetap maju walau
# loop utama sedang diblokir handler/fulfill yang panjang; watchdog
# tidak me-restart bot yang sebenarnya masih bekerja.
_PID_FILE = os.path.join(BASE_DIR, "gsuite_bot.pid")
_lock_fp = [None]


def _acquire_single_instance():
    """Kunci file PID. Balik True kalau berhasil, False kalau ada
    proses bot lain yang sedang jalan. Unix pakai fcntl.flock,
    Windows pakai msvcrt.locking (fcntl TIDAK ADA di Windows —
    tanpa fallback ini bot tidak bisa jalan di RDP sama sekali,
    karena ImportError ditelan except dan main() mengira ada bot
    lain yang sedang jalan)."""
    try:
        # R-3: buka "a+" (JANGAN "w") — "w" memotong file SEBELUM
        # lock didapat, jadi dua proses yang start bersamaan bisa
        # saling menghapus pid satu sama lain. Kunci dulu, baru tulis.
        fp = open(_PID_FILE, "a+", encoding="utf-8")
        try:
            import fcntl
            fcntl.flock(fp, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except ImportError:
            # Windows: kunci 1 byte pertama secara non-blocking.
            import msvcrt
            fp.seek(0)
            msvcrt.locking(fp.fileno(), msvcrt.LK_NBLCK, 1)
        fp.seek(0)
        fp.truncate()
        fp.write(str(os.getpid()))
        fp.flush()
        _lock_fp[0] = fp
        return True
    except Exception as e:
        try:
            log("single-instance guard gagal: %s" % e)
        except Exception:
            pass
        return False


def _heartbeat_loop():
    """Thread heartbeat: tulis tiap 10 detik, tidak diblokir handler."""
    while True:
        try:
            write_heartbeat()
        except Exception:
            pass
        time.sleep(10)


def main():
    # Paksa stdout/stderr ke UTF-8 sedini mungkin (insiden 2 Des 2026:
    # di Windows stdout default charmap dan print() karakter Unicode
    # melempar UnicodeEncodeError yang mematikan pemrosesan update).
    # Ini pertahanan lapis kedua; log() sendiri sudah anti-gagal.
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        if hasattr(sys.stderr, "reconfigure"):
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    if len(sys.argv) > 1 and sys.argv[1] == "--test-products":
        products = get_products(force=True)
        if not products:
            print("FAIL: GET /products gagal")
            return 2
        for p in products:
            print("%s | %s | modal %s | min %s | stok %s | available %s" % (
                p.get("id"), p.get("name"), p.get("price_per_account"),
                p.get("min_quantity"), p.get("stock"), p.get("available")))
        print("OK: %s produk dibaca live tanpa key" % len(products))
        return 0
    if len(sys.argv) > 1 and sys.argv[1] == "--test-config":
        print("BOT_TOKEN: %s" % ("ADA" if BOT_TOKEN else "KOSONG"))
        print("MM_API_KEY: %s" % ("ADA" if MM_API_KEY else "KOSONG"))
        print("ADMIN_CHAT_ID: %s" % (ADMIN_CHAT_ID if ADMIN_CHAT_ID else "KOSONG"))
        print("QRIS_STATIC_TEXT: %s" % ("ADA" if QRIS_STATIC_TEXT else "KOSONG"))
        print("IPAYMU_VA: %s" % ("ADA" if IPAYMU_VA else "KOSONG"))
        print("IPAYMU_API_KEY: %s" % ("ADA" if IPAYMU_API_KEY else "KOSONG"))
        print("IPAYMU: %s (%s)" % ("AKTIF" if IPAYMU_ENABLED else "NONAKTIF",
                                    "production" if IPAYMU_PRODUCTION else "sandbox"))
        print("KARUHUN_API_KEY: %s" % ("ADA" if KARUHUN_API_KEY else "KOSONG"))
        print("KARUHUN_PROVIDER: %s (efektif)" % get_karuhun_provider())
        print("KARUHUN: %s" % ("AKTIF" if KARUHUN_ENABLED else "NONAKTIF"))
        print("MANUAL_QRIS: %s" % ("AKTIF" if MANUAL_QRIS_ENABLED else "NONAKTIF"))
        print("2328_PROJECT_ID: %s" % ("ADA" if PAY2328_PROJECT_ID else "KOSONG"))
        print("2328_API_KEY: %s" % ("ADA" if PAY2328_API_KEY else "KOSONG"))
        print("2328: %s" % ("AKTIF" if PAY2328_ENABLED else "NONAKTIF"))
        return 0
    if len(sys.argv) > 1 and sys.argv[1] == "--set-commands":
        if not BOT_TOKEN:
            print("BOT_TOKEN belum diisi di .env.")
            return 2
        res = tg_call("setMyCommands", {"commands": [
            {"command": "start", "description": "Menu utama dan beli GSuite"},
            {"command": "info", "description": "Tentang layanan & informasi"},
            {"command": "admin", "description": "Panel admin"},
            {"command": "vote", "description": "Buat voting (admin)"},
        ]})
        if res.get("ok"):
            # Default scope alone did not reach buyers (30 Nov 2026):
            # the buyer's chat returned no commands. Also set the
            # all_private_chats scope so every buyer sees the menu.
            res2 = tg_call("setMyCommands", {"commands": [
                {"command": "start", "description": "Menu utama dan beli GSuite"},
                {"command": "info", "description": "Tentang layanan & informasi"},
                {"command": "admin", "description": "Panel admin"},
            {"command": "vote", "description": "Buat voting (admin)"},
            ], "scope": {"type": "all_private_chats"}})
            if not res2.get("ok"):
                print("OK setMyCommands default, tapi all_private_chats gagal: %s" % res2.get("description"))
                return 2
            mb = tg_call("setChatMenuButton", {"menu_button": {"type": "commands"}})
            if mb.get("ok"):
                print("OK setMyCommands + setChatMenuButton: /start, /info, /admin")
            else:
                print("OK setMyCommands, tapi setChatMenuButton gagal: %s" % mb.get("description"))
            return 0
        print("FAIL setMyCommands: %s" % res.get("description"))
        return 2
    if not BOT_TOKEN:
        print("BOT_TOKEN belum diisi di .env. Isi dulu, lalu jalankan lagi.")
        print("Tes tanpa token: python3 gsuite_bot.py --test-products")
        return 2
    # Fail fast (audit 2 Des 2026, S10/S20): tanpa MM_API_KEY bot tidak
    # bisa order ke supplier sama sekali — lebih baik tidak jalan
    # daripada jalan tapi semua order gagal diam-diam. --test-products
    # di atas tetap bisa jalan tanpa key (endpoint publik).
    if not MM_API_KEY:
        print("MM_API_KEY belum diisi di .env. Bot tidak bisa order ke supplier. Isi dulu, lalu jalankan lagi.")
        return 2
    # Guard single-instance (S14): tolak start kedua supaya dua proses
    # tidak saling menimpa orders.json.
    if not _acquire_single_instance():
        print("Bot sudah jalan (file %s terkunci). Jangan jalankan dua proses bot bersamaan." % _PID_FILE)
        return 2
    # Log gateway mana yang benar-benar aktif, tanpa nilai rahasia (S20).
    log("gateway aktif: karuhun=%s (provider %s), ipaymu=%s, 2328=%s, manual_qris=%s" % (
        "YA" if KARUHUN_ENABLED else "TIDAK", get_karuhun_provider(),
        "YA" if IPAYMU_ENABLED else "TIDAK",
        "YA" if PAY2328_ENABLED else "TIDAK",
        "YA" if MANUAL_QRIS_ENABLED else "TIDAK"))
    log("gsuite-bot mulai, admin=%s, key MM %s" % (
        ADMIN_CHAT_ID, "ADA" if MM_API_KEY else "KOSONG"))
    # Worker fulfill (T8): poll/retry/reconcile hanya mengantrekan,
    # worker yang memanggil MM (bisa 600 detik) tanpa menahan poll.
    # Tier Pengguna Setia: catat tier pembeli lama diam-diam supaya
    # pesan selamat naik tier tidak membanjiri mereka saat deploy.
    try:
        init_loyalty_tier_state()
    except Exception as e:
        log("init state tier setia gagal: %s" % e)
    _start_fulfill_worker()
    log("fulfill worker jalan (antrean)")
    # Antrean broadcast persisten: lanjutkan job yang belum selesai
    # dari proses sebelumnya (15 Des 2026).
    try:
        _recover_broadcast_queue()
    except Exception as e:
        log("pulihkan antrean broadcast gagal: %s" % e)
    # Heartbeat dari thread terpisah (S6): tetap maju walau loop utama
    # sedang sibuk, supaya watchdog tidak me-restart bot yang sehat.
    threading.Thread(target=_heartbeat_loop, daemon=True, name="heartbeat").start()
    # Muat draf broadcast yang menunggu konfirmasi (S8): kalau bot
    # restart sebelum admin konfirmasi, draf tetap bisa dikonfirmasi.
    try:
        _BROADCAST_PENDING.update(_load_broadcast_pending())
    except Exception:
        pass
    # Bersihkan flag fulfill_queued yang nyangkut dari proses sebelumnya
    # (T8): kalau bot mati saat order diantre, flagnya tidak boleh
    # memblokir antrean ulang.
    try:
        _clear_stale_fulfill_queued()
    except Exception:
        pass
    _RESTOCK_CREDIT_ENABLED[0] = True
    threading.Thread(target=stock_sync_loop, daemon=True).start()
    log("stock sync jalan tiap %s detik" % STOCK_SYNC_INTERVAL)
    log("sapuan order gagal saat restock aktif: order gagal berbayar langsung dikredit ke dompet (tidak ada retry lagi)")
    threading.Thread(target=daily_summary_loop, daemon=True).start()
    log("ringkasan harian jalan tiap 07.00 WIB")
    threading.Thread(target=morning_broadcast_loop, daemon=True).start()
    log("broadcast ucapan pagi jalan tiap 07.00 WIB (30 template, rotasi)")
    threading.Thread(target=stale_order_sweep_loop, daemon=True).start()
    log("batal otomatis order ditinggal jalan tiap %s detik" % STALE_ORDER_SWEEP_INTERVAL)
    threading.Thread(target=periodic_report_loop, daemon=True).start()
    log("laporan mingguan/bulanan jalan (Senin + tanggal 1, 07.00 WIB)")
    threading.Thread(target=failed_order_credit_loop, daemon=True).start()
    log("sapuan order gagal (kredit dompet, tanpa retry) jalan tiap %s detik" % CREDIT_SWEEP_INTERVAL)
    # Sapuan startup delivery_failed (T3): coba kirim ulang akun yang
    # gagal terkirim sebelum bot mati, lalu loop berkala menjaganya.
    threading.Thread(target=delivery_failed_resend_loop, daemon=True).start()
    log("kirim ulang akun gagal jalan tiap %s detik" % DELIVERY_RESEND_INTERVAL)
    # 4 fitur baru (Sendy, 7 Des 2026): pengingat kadaluarsa (1 jam)
    # + sapuan langganan otomatis (10 menit).
    threading.Thread(target=expiry_reminder_loop, daemon=True).start()
    log("pengingat kadaluarsa jalan tiap %s detik" % EXPIRY_REMINDER_INTERVAL)
    threading.Thread(target=subscription_sweep_loop, daemon=True).start()
    log("sapuan langganan jalan tiap %s detik" % SUBSCRIPTION_SWEEP_INTERVAL)
    if IPAYMU_ENABLED:
        threading.Thread(target=ipaymu_poll_loop, daemon=True).start()
        log("ipaymu poll jalan tiap 30 detik (%s)" % (
            "production" if IPAYMU_PRODUCTION else "sandbox"))
        threading.Thread(target=ipaymu_reconcile_loop, daemon=True).start()
        log("ipaymu reconcile jalan tiap %s detik" % IPAYMU_RECONCILE_INTERVAL)
    if KARUHUN_ENABLED:
        threading.Thread(target=karuhun_poll_loop, daemon=True).start()
        log("karuhun poll jalan tiap 30 detik (provider %s)" % get_karuhun_provider())
        threading.Thread(target=karuhun_reconcile_loop, daemon=True).start()
        log("karuhun reconcile jalan tiap %s detik" % KARUHUN_RECONCILE_INTERVAL)
    log("saldo pembeli aktif: top up QRIS + bayar pakai saldo + kredit dompet otomatis kalau order gagal (tanpa retry)")
    if is_dynamic_enabled():
        threading.Thread(target=paid_waiting_resume_loop, daemon=True).start()
        log("paid waiting resume jalan tiap %s detik" % PAID_WAITING_RESUME_INTERVAL)
    if PAY2328_ENABLED:
        threading.Thread(target=pay2328_poll_loop, daemon=True).start()
        log("2328 poll jalan tiap 30 detik")
        threading.Thread(target=pay2328_reconcile_loop, daemon=True).start()
        log("2328 reconcile jalan tiap %s detik" % PAY2328_RECONCILE_INTERVAL)
    # DIHAPUS 29 Nov 2026 atas kata Sendy (12:12 WIB): jangan kirim
    # "BOT ON!!!" ke admin setiap bot nyala, karena tiap perbaikan /
    # restart bot spam pesan itu. Bot diam saat nyala; status nyala
    # cukup tercatat di log ("gsuite-bot mulai...").
    offset = load_offset()
    while True:
        write_heartbeat()
        try:
            res = tg_call("getUpdates", {"offset": offset, "timeout": 30}, timeout=40)
            if not res.get("ok"):
                # Audit mendalam 7 Des 2026, K1: kegagalan getUpdates
                # TIDAK BOLEH diam. Sebelumnya loop hanya tidur 5 detik
                # dan lanjut tanpa log/alert, sementara heartbeat tetap
                # segar — bot mati diam-diam tanpa ada yang tahu.
                # Hitung gagal berurutan, log, dan kabari admin
                # (throttle 15 menit). 409 Conflict = ada proses lain
                # yang polling token yang sama: jangan retry buta,
                # tidur lebih lama + alert supaya ketahuan.
                _GETUPDATES_FAIL_STREAK[0] += 1
                _streak = _GETUPDATES_FAIL_STREAK[0]
                _ecode = res.get("error_code")
                _edesc = str(res.get("description") or "")[:160]
                if _streak == 1 or _streak % 12 == 0:
                    log("getUpdates gagal ke-%s (code %s): %s"
                        % (_streak, _ecode, _edesc))
                if _ecode == 409:
                    # K-C: 409 = ada proses lain yang polling token
                    # yang sama (lintas-host). 3x berurutan -> stop-flag
                    # + tidur panjang, tanpa keluar (lihat _409_STOP_FLAG).
                    _409_STREAK[0] += 1
                    if _409_STREAK[0] >= 3:
                        if not os.path.exists(_409_STOP_FLAG):
                            try:
                                with open(_409_STOP_FLAG, "w", encoding="utf-8") as _f:
                                    _f.write("409 x%s pid %s %s\n" % (
                                        _409_STREAK[0], os.getpid(),
                                        time.strftime("%Y-%m-%d %H:%M:%S")))
                            except Exception:
                                pass
                            if ADMIN_CHAT_ID:
                                send_message(ADMIN_CHAT_ID,
                                             "⛔ Bot JEDA polling: Telegram menolak getUpdates "
                                             "dengan code 409 (%s kali berurutan) — ada proses bot "
                                             "lain yang memakai token yang sama. Bot ini tidak "
                                             "akan polling dulu (cek 10 menit sekali) sampai "
                                             "proses lain itu mati. JANGAN nyalakan bot lain."
                                             % _409_STREAK[0])
                        time.sleep(_409_STOP_SLEEP)
                        continue
                if _getupdates_should_alert(_streak):
                    if time.time() - _GETUPDATES_ALERT_AT[0] > 900:
                        _GETUPDATES_ALERT_AT[0] = time.time()
                        if ADMIN_CHAT_ID:
                            send_message(ADMIN_CHAT_ID,
                                         "⚠️ Bot tidak bisa mengambil pesan "
                                         "Telegram (%s gagal berurutan, code %s). "
                                         "Pesan pembeli mungkin tidak terjawab. "
                                         "Cek bot/log." % (_streak, _ecode))
                # S-C: 429 getUpdates — hormati retry_after (maks 60
                # detik) supaya tidak menembak rate limit terus.
                if _ecode == 429:
                    try:
                        _wait429 = int(res.get("retry_after") or 5)
                    except Exception:
                        _wait429 = 5
                    time.sleep(max(1, min(60, _wait429)))
                else:
                    time.sleep(30 if _ecode == 409 else 5)
                continue
            _GETUPDATES_FAIL_STREAK[0] = 0
            _409_STREAK[0] = 0
            # Polling pulih setelah stop 409: hapus flag + kabari.
            if os.path.exists(_409_STOP_FLAG):
                try:
                    os.remove(_409_STOP_FLAG)
                except Exception:
                    pass
                log("409 stop-flag dihapus: polling pulih")
                if ADMIN_CHAT_ID:
                    send_message(ADMIN_CHAT_ID,
                                 "✅ Bot polling lagi: getUpdates berhasil setelah jeda 409. "
                                 "Proses bot lain sudah tidak bentrok.")
            _GETUPDATES_LAST_OK[0] = time.time()
            _max_seen = None
            _malformed = 0
            for upd in res.get("result") or []:
                # Satu update error tidak boleh membuang sisa batch
                # (audit 2 Des 2026, K7): tiap update diproses dalam
                # try/except sendiri, dan offset dimajukan + disimpan
                # PER UPDATE setelah handler sukses. Update yang gagal
                # di-log dengan update_id-nya (lalu dilewati supaya
                # loop tidak macet di update beracun yang sama).
                try:
                    _uid = upd.get("update_id")
                except Exception:
                    _malformed += 1
                    log("update batch bukan dict, dilewati: %r" % (upd,)[:200])
                    continue
                if not isinstance(_uid, int):
                    # Audit mendalam kedua 7 Des 2026, S-B: _uid None /
                    # bukan int — dulu offset+1 melompati update valid
                    # berikut. Jangan majukan offset untuk elemen ini;
                    # max_seen di akhir putaran yang memajukan.
                    _malformed += 1
                    log("update tanpa update_id int, dilewati: %r" % (upd,)[:200])
                    continue
                if _max_seen is None or _uid > _max_seen:
                    _max_seen = _uid
                try:
                    if "callback_query" in upd:
                        handle_callback(upd["callback_query"])
                    elif "message" in upd:
                        handle_message(upd["message"])
                    else:
                        # Audit mendalam 7 Des 2026, R2: update bukan
                        # message/callback (mis. my_chat_member,
                        # channel_post, edited_message) sebelumnya
                        # diabaikan tanpa jejak — log jenisnya supaya
                        # perilaku aneh (mis. bot dikeluarkan dari
                        # grup) tidak hilang diam-diam.
                        log("update %s bukan message/callback, dilewati: %s"
                            % (_uid, sorted(upd.keys())))
                except Exception as e:
                    log("update %s gagal diproses: %s" % (_uid, e))
                offset = _uid + 1
                # Simpan offset SETELAH handler selesai, bukan sebelum:
                # kalau proses mati di tengah handler, update itu tidak
                # hilang dan akan diproses ulang (audit, catatan N1).
                # Audit mendalam 7 Des 2026, S11: gagal simpan offset
                # jangan diam-diam — offset di memori tetap maju, tapi
                # log supaya restart nanti (yang memproses ulang
                # update itu) bisa dijelaskan.
                try:
                    save_offset(offset)
                except Exception as e:
                    log("save_offset gagal (offset memori %s): %s" % (offset, e))
            # S-B: pastikan offset melewati update valid tertinggi yang
            # terlihat di batch ini (menutupi elemen malformasi yang
            # terselip di antaranya). Batch yang SELURUHNYA malformasi
            # tidak bisa dimajukan dengan aman (update_id tidak
            # diketahui) — alert ke admin setelah 3 batch berurutan.
            if _max_seen is not None and offset < _max_seen + 1:
                offset = _max_seen + 1
                try:
                    save_offset(offset)
                except Exception as e:
                    log("save_offset gagal (offset memori %s): %s" % (offset, e))
            if _malformed:
                _MALFORMED_BATCH_STREAK[0] += 1
                if (_MALFORMED_BATCH_STREAK[0] >= 3
                        and time.time() - _MALFORMED_ALERT_AT[0] > 900
                        and ADMIN_CHAT_ID):
                    _MALFORMED_ALERT_AT[0] = time.time()
                    send_message(ADMIN_CHAT_ID,
                                 "⚠️ Bot menerima %s batch update Telegram yang rusak "
                                 "berurutan (elemen tanpa update_id). Pesan mungkin "
                                 "tidak terjawab. Cek bot/log." % _MALFORMED_BATCH_STREAK[0])
            else:
                _MALFORMED_BATCH_STREAK[0] = 0
        except KeyboardInterrupt:
            break
        except Exception as e:
            log("loop error %s" % e)
            time.sleep(5)


if __name__ == "__main__":
    sys.exit(main())
