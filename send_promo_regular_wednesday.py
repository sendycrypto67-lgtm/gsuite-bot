"""Kirim broadcast promo Regular tengah minggu (Rabu 19:00 WIB).
Keputusan Sendy 7 Des 2026 05:34 WIB ("terserah kamu, yang paling
bagus saja"): jadwal promo 2x seminggu, Jumat 09:00 GXP + Rabu 19:00
Regular. Promo GXP Jumat DIHAPUS 9 Des 2026 (harga GXP flat Rp1.590,
tidak ada lagi jalur di bawah untung Rp50.000); yang tersisa hanya
promo Rabu Regular ini. Teks di bawah ini dari draf
broadcast_gxp_dan_mingguan.md, JANGAN ubah tanpa persetujuan Sendy.

Rotasi produk tiap minggu (jangkar Rabu 9 Des 2026 = minggu 3 Hari):
- minggu 0: 3 Hari, minggu 1: 7 Hari, lalu ulang.
  (Entri minggu ke-2 "1 Hari + promo 10 pcs" dihapus 9 Des 2026
  bersama promo 10 pcs.)

Aturan kirim:
- HANYA jalan hari Rabu (guard weekday). Di luar Rabu, keluar tanpa kirim.
- LEWATI kalau hari ini sudah ada broadcast stok (restock/habis) dari
  bot VPS (tercatat "broadcast selesai:" di vm_bot.log hari ini).
- LEWATI kalau stok produk yang dipromosikan di bawah 20 atau masih ada
  Pre-Order berbayar yang bisa memakai stok itu (domain otomatis /
  domain spesifik yang belum terbukti kering). Promo tidak boleh
  mengundang pembeli baru melompati antrean yang sudah bayar; pelajaran
  9 Des 2026 promo terkirim saat stok produknya praktis habis.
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
PROMO_MIN_STOCK = 20
TEXTS = [
    ("3 Hari",
     "Butuh akun GSuite Premium yang lebih awet? Akun 3 Hari di bot kami "
     "lebih hemat dibanding beli harian. Silakan order lewat bot kami: "
     "@Bahangarapan_bot"),
    ("7 Hari",
     "Buat yang butuh akun GSuite Premium seminggu penuh, akun 7 Hari di "
     "bot kami paling hemat, sampai 48% dibanding beli harian. Silakan "
     "order lewat bot kami: @Bahangarapan_bot"),
]

VPS = "root@207.180.238.59"
SSH_KEY = os.path.expanduser("~/.ssh/id_ed25519")
SSH_BASE = ["ssh", "-i", SSH_KEY, "-o", "IdentitiesOnly=yes",
            "-o", "ConnectTimeout=15", "-o", "BatchMode=yes",
            "-o", "UserKnownHostsFile=/home/hatch/.ssh/known_hosts",
            "-p", "20200", VPS]
WIB = datetime.timezone(datetime.timedelta(hours=7))


def week_text(today):
    idx = ((today - ANCHOR).days // 7) % 2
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


def promo_product_id(name):
    return {"3 Hari": "regular_3d", "7 Hari": "regular_7d"}.get(name)


def blocking_preorders(orders, domain_caps, product_id, now=None):
    """PO berbayar yang masih berhak atas stok produk promo.

    Domain otomatis selalu memblokir. Domain spesifik hanya tidak
    memblokir kalau cap segar (<12 jam) membuktikan stok domain itu
    di bawah jumlah order, sama seperti aturan broadcast bot."""
    now = int(now or time.time())
    blocking = []
    for order in orders or []:
        if order.get("product") != product_id:
            continue
        if order.get("status") not in (
                "preorder_waiting", "awaiting_admin", "placing_order"):
            continue
        if not (order.get("auto_paid") or order.get("paid_source")
                or order.get("po_regular")):
            continue
        domain = order.get("domain") or "otomatis"
        if domain == "otomatis":
            blocking.append(order)
            continue
        cap = (domain_caps or {}).get("%s:%s" % (product_id, domain)) or {}
        try:
            cap_n = int(cap.get("n"))
            cap_at = int(cap.get("at") or 0)
            qty = int(order.get("quantity") or 0)
        except (TypeError, ValueError):
            blocking.append(order)
            continue
        if not (now - cap_at < 12 * 3600 and cap_n < qty):
            blocking.append(order)
    return blocking


def promo_guard(name):
    """Balik (boleh_kirim, alasan). Cek stok supplier live + antrean PO
    dari VPS; gagal cek berarti tidak kirim buta."""
    product_id = promo_product_id(name)
    if not product_id:
        return False, "produk promo tidak dikenal"
    env = load_env()
    key = env.get("MM_API_KEY", "")
    if not key:
        return False, "MM_API_KEY tidak ada"
    req = urllib.request.Request(
        "https://apimmprojectgsuite.my.id/api/v1/products",
        headers={"X-API-Key": key, "User-Agent": "gsuite-bot/1.0",
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        payload = json.load(resp)
    data = payload.get("data") or {}
    items = data.get("products") if isinstance(data, dict) else data
    product = next((x for x in (items or [])
                    if x.get("id") == product_id), None)
    if not product:
        return False, "produk %s tidak ada di katalog supplier" % product_id
    try:
        stock = int(product.get("stock") or 0)
    except (TypeError, ValueError):
        stock = 0
    if stock < PROMO_MIN_STOCK:
        return False, "stok %s hanya %d (< %d)" % (
            name, stock, PROMO_MIN_STOCK)
    remote = (
        "python3 -c \"import json; "
        "print(json.dumps({'orders': json.load(open('/root/gsuite-bot/orders.json')), "
        "'domain_caps': json.load(open('/root/gsuite-bot/domain_caps.json'))}))\"")
    r = subprocess.run(SSH_BASE + [remote], capture_output=True,
                       text=True, timeout=30)
    if r.returncode != 0:
        return False, "cek antrean Pre-Order gagal"
    state = json.loads(r.stdout)
    blocking = blocking_preorders(
        state.get("orders"), state.get("domain_caps"), product_id)
    if blocking:
        return False, "%d Pre-Order %s masih menunggu stok" % (
            len(blocking), name)
    return True, "stok %s %d, antrean Pre-Order bersih" % (name, stock)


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
    try:
        allowed, reason = promo_guard(name)
    except Exception as e:
        log_line("SKIP promo Regular: cek stok/antrean gagal (%s), "
                 "tidak berani kirim buta" % e)
        return
    if not allowed:
        log_line("SKIP promo Regular: %s" % reason)
        return
    log_line("Promo Regular lolos cek stok/antrean: %s" % reason)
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
    # Channel TIDAK ikut dipost lagi (Sendy 8 Des 2026 19:12 WIB:
    # channel hanya untuk pengumuman pemenang giveaway).
    if failed_ids:
        print("Gagal ke: %s" % ", ".join(failed_ids))


if __name__ == "__main__":
    main()
