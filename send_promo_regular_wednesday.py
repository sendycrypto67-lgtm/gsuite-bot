"""Kirim broadcast promo Regular tengah minggu (Rabu 19:00 WIB).
Keputusan Sendy 7 Des 2026 05:34 WIB ("terserah kamu, yang paling
bagus saja"): jadwal promo 2x seminggu, Jumat 09:00 GXP + Rabu 19:00
Regular. Teks di bawah ini dari draf broadcast_gxp_dan_mingguan.md,
JANGAN ubah tanpa persetujuan Sendy.

Rotasi produk tiap minggu (jangkar Rabu 9 Des 2026 = minggu 3 Hari):
- minggu 0: 3 Hari, minggu 1: 7 Hari, minggu 2: 1 Hari + promo 10 pcs,
  lalu ulang.

Aturan kirim (sama seperti promo GXP Jumat):
- HANYA jalan hari Rabu (guard weekday). Di luar Rabu, keluar tanpa kirim.
- LEWATI kalau hari ini sudah ada broadcast stok (restock/habis) dari
  bot VPS (tercatat "broadcast selesai:" di vm_bot.log hari ini).
- Ambil users.json TERBARU dari VPS via scp (fallback: backup monitor),
  kirim via Bot API langsung, tidak polling jadi tidak bentrok dengan
  bot VPS yang sedang jalan. Token dibaca dari vm-run/.env (mode 600),
  tidak dicetak. Hasil dicatat ke broadcast_promo.log.
- --dry-run: hanya tampilkan teks minggu ini + jumlah penerima, tidak kirim.
"""
import datetime
import json
import os
import subprocess
import sys
import time
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = os.path.join(BASE, "broadcast_promo.log")
ANCHOR = datetime.date(2026, 12, 9)  # Rabu pertama: minggu 3 Hari
TEXTS = [
    ("3 Hari",
     "Butuh akun GSuite Premium yang lebih awet? Akun 3 Hari di bot kami "
     "lebih hemat dibanding beli harian. Silakan order lewat bot kami: "
     "@Bahangarapan_bot"),
    ("7 Hari",
     "Buat yang butuh akun GSuite Premium seminggu penuh, akun 7 Hari di "
     "bot kami paling hemat, sampai 48% dibanding beli harian. Silakan "
     "order lewat bot kami: @Bahangarapan_bot"),
    ("1 Hari + promo 10 pcs",
     "Buat pengguna baru, ada harga spesial untuk 10 akun pertama di bot "
     "kami. Silakan order lewat bot kami: @Bahangarapan_bot"),
]

VPS = "root@207.180.238.59"
SSH_KEY = os.path.expanduser("~/.ssh/id_ed25519")
SSH_BASE = ["ssh", "-i", SSH_KEY, "-o", "IdentitiesOnly=yes",
            "-o", "ConnectTimeout=15", "-o", "BatchMode=yes",
            "-o", "UserKnownHostsFile=/home/hatch/.ssh/known_hosts",
            "-p", "20200", VPS]
WIB = datetime.timezone(datetime.timedelta(hours=7))


def week_text(today):
    idx = ((today - ANCHOR).days // 7) % 3
    return TEXTS[idx]


def log_line(msg):
    line = "%s %s" % (datetime.datetime.now(WIB).strftime("%Y-%m-%d %H:%M:%S"), msg)
    print(line)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def load_env():
    env = {}
    with open(os.path.join(BASE, "vm-run", ".env")) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def fetch_users():
    tmp = "/tmp/users_fresh_promo_regular.json"
    r = subprocess.run(
        ["scp", "-i", SSH_KEY, "-o", "IdentitiesOnly=yes",
         "-o", "ConnectTimeout=15",
         "-o", "UserKnownHostsFile=/home/hatch/.ssh/known_hosts",
         "-P", "20200", VPS + ":/root/gsuite-bot/users.json", tmp],
        capture_output=True, text=True, timeout=60)
    if r.returncode == 0:
        with open(tmp) as f:
            return json.load(f), "vps"
    fb = os.path.join(BASE, "backups", "vps", "users.json")
    with open(fb) as f:
        return json.load(f), "backup-monitor"


def stock_broadcast_today(today):
    """True kalau hari ini sudah ada broadcast stok dari bot VPS.
    Cek 2x (jeda 15 detik) seperti aturan monitor; kalau SSH tetap
    gagal, kembalikan None (tidak bisa dipastikan)."""
    for attempt in (1, 2):
        try:
            r = subprocess.run(
                SSH_BASE + ["grep -c '^%s.*broadcast selesai:' "
                            "/root/gsuite-bot/vm_bot.log" % today],
                capture_output=True, text=True, timeout=30)
            if r.returncode == 0:
                return int(r.stdout.strip()) > 0
        except Exception:
            pass
        if attempt == 1:
            time.sleep(15)
    return None


def main():
    dry = "--dry-run" in sys.argv
    now = datetime.datetime.now(WIB)
    today = now.strftime("%Y-%m-%d")
    if now.weekday() != 2:
        log_line("SKIP promo Regular: hari ini %s, bukan Rabu" % now.strftime("%A"))
        return
    name, text = week_text(now.date())
    users, src = fetch_users()
    log_line("Promo Regular Rabu (%s): pengguna (%s): %d" % (name, src, len(users)))
    if dry:
        print("TEKS:\n%s" % text)
        print("DRY-RUN: tidak kirim ke %d pengguna" % len(users))
        return
    stock = stock_broadcast_today(today)
    if stock is None:
        log_line("SKIP promo Regular: cek broadcast stok gagal (SSH 2x), "
                 "tidak berani kirim buta")
        return
    if stock:
        log_line("SKIP promo Regular: hari ini sudah ada broadcast stok")
        return
    env = load_env()
    token = env.get("BOT_TOKEN", "")
    if not token:
        log_line("BOT_TOKEN tidak ada di .env")
        sys.exit(1)
    ok = fail = 0
    failed_ids = []
    for cid in list(users.keys()):
        try:
            data = json.dumps({"chat_id": int(cid), "text": text}).encode()
            req = urllib.request.Request(
                "https://api.telegram.org/bot%s/sendMessage" % token,
                data=data, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                res = json.loads(resp.read())
            if res.get("ok"):
                ok += 1
            else:
                fail += 1
                failed_ids.append(cid)
        except Exception as e:
            fail += 1
            failed_ids.append(cid)
            print("gagal ke %s: %s" % (cid, e))
        time.sleep(0.05)
    log_line("Promo Regular Rabu (%s) selesai: ok %d, gagal %d" % (name, ok, fail))
    # Channel toko (Sendy, 7 Des 2026): teks yang sama juga ke channel,
    # sekali. Import lazy dari gsuite_bot; kalau tidak ada, lewati
    # diam-diam (channel belum dikonfigurasi / modul tidak kebaca).
    try:
        from gsuite_bot import post_to_channel
    except Exception:
        post_to_channel = None
    if post_to_channel is not None:
        try:
            post_to_channel(text)
        except Exception:
            pass
    if failed_ids:
        print("Gagal ke: %s" % ", ".join(failed_ids))


if __name__ == "__main__":
    main()
