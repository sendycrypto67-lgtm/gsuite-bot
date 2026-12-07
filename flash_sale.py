"""Promo Kilat bot GSuite @Bahangarapan_bot: voucher KILAT15 + broadcast.

Voucher: KILAT15, hemat 15%, min 20 akun, berlaku 3 jam, scope "all"
(boleh dipakai semua pengguna, lama maupun baru — bukan cuma order
pertama). Broadcast dikirim ke SEMUA pengguna.

JADWAL (jalankan manual, TIDAK ada cron di skrip ini):
- Run pertama: Sabtu 12 Des 2026, 19:00-22:00 WIB.
- Berikutnya: tiap tanggal 25 jam 19:00 WIB (gajian), berlaku 3 jam
  sampai 22:00 WIB.

Cara pakai (dijalankan dari salinan ini, koordinator yang deploy):
  python3 flash_sale.py --dry-run   # lihat teks + jumlah penerima, tidak kirim
  python3 flash_sale.py             # buat/aktifkan KILAT15 lalu broadcast

Alur: ambil users.json + vouchers.json TERBARU dari VPS via scp,
buat KILAT15 (atau pakai yang sudah ada kalau masih aktif), kirim
vouchers.json yang berubah kembali ke VPS, lalu broadcast via Bot API
langsung (tidak polling, jadi tidak bentrok dengan bot VPS yang
sedang jalan). Token dibaca dari vm-run/.env (mode 600), tidak dicetak.
Idempotent: jalan dua kali dalam satu jendela 3 jam tidak membuat
duplikat — KILAT15 yang masih aktif dipakai ulang apa adanya.
Kalau KILAT15 lama sudah kedaluwarsa/tidak aktif (mis. run bulan
lalu), kode yang sama diaktifkan ulang 3 jam dari sekarang, bukan
dibuat duplikat.

JANGAN kirim broadcast tanpa persetujuan Sendy (aturan preview
broadcast bot GSuite).
"""
import argparse
import json
import os
import subprocess
import sys
import time
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))

CODE = "KILAT15"
PCT = 15
MIN_QTY = 20
DURATION_SECONDS = 3 * 3600  # 3 jam
SCOPE = "all"
MAX_USES = 0  # tanpa batas pemakaian total, satu kali per pengguna

TEXT = ("⚡ Promo Kilat, cuma 3 jam!\n"
        "\n"
        "Kode KILAT15: hemat 15% buat order di bot kami. Yang sudah "
        "pernah order juga bisa pakai, bukan cuma order pertama. "
        "Ketik kodenya di layar order, di tombol Pakai Voucher.\n"
        "\n"
        "Syarat: pembelian 20 akun, berlaku sampai jam 22:00 malam "
        "ini. Satu kali pakai per pengguna.\n"
        "\n"
        "Yuk order sekarang di @Bahangarapan_bot, sebelum waktunya habis!")

VPS = "root@207.180.238.59"
VPS_PORT = "20200"
VPS_DIR = "/root/gsuite-bot"
SSH_KEY = os.path.expanduser("~/.ssh/id_ed25519")
KNOWN_HOSTS = "/home/hatch/.ssh/known_hosts"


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


def _scp_get(vps_path, tmp):
    r = subprocess.run(
        ["scp", "-i", SSH_KEY, "-o", "IdentitiesOnly=yes",
         "-o", "ConnectTimeout=15",
         "-o", "UserKnownHostsFile=" + KNOWN_HOSTS,
         "-P", VPS_PORT, VPS + ":" + vps_path, tmp],
        capture_output=True, text=True, timeout=60)
    return r.returncode == 0


def _scp_put(tmp, vps_path):
    r = subprocess.run(
        ["scp", "-i", SSH_KEY, "-o", "IdentitiesOnly=yes",
         "-o", "ConnectTimeout=15",
         "-o", "UserKnownHostsFile=" + KNOWN_HOSTS,
         "-P", VPS_PORT, tmp, VPS + ":" + vps_path],
        capture_output=True, text=True, timeout=60)
    return r.returncode == 0


def fetch_json(name):
    """Ambil <name>.json terbaru dari VPS; fallback ke backup monitor."""
    tmp = "/tmp/%s_fresh_flash_sale.json" % name
    if _scp_get("%s/%s.json" % (VPS_DIR, name), tmp):
        with open(tmp, encoding="utf-8") as f:
            return json.load(f), "vps", tmp
    fb = os.path.join(BASE, "backups", "vps", "%s.json" % name)
    with open(fb, encoding="utf-8") as f:
        return json.load(f), "backup-monitor", fb


def user_ids(users):
    uids = users.get("users", users) if isinstance(users, dict) else users
    out = []
    for cid in uids.keys():
        try:
            out.append(int(cid))
        except Exception:
            continue
    return out


def ensure_voucher(vouchers_path):
    """Buat/aktifkan ulang KILAT15 di salinan vouchers.json setempat.

    Balik (voucher_dict, aksi) dengan aksi "dipakai-ulang" /
    "dibuat" / "diaktifkan-ulang". voucher_create hanya kenal hari
    (days, min 1), jadi voucher baru dibuat 1 hari lalu expires_at
    dipendekkan ke 3 jam dari sekarang.
    """
    import gsuite_bot as b
    b.VOUCHERS_FILE = vouchers_path
    b.log = lambda *a, **k: None
    now = int(time.time())
    existing = b._voucher_by_code(CODE)
    if existing and existing.get("status") == "aktif" \
            and int(existing.get("expires_at") or 0) > now:
        return dict(existing), "dipakai-ulang"
    if existing:
        data = b._load_vouchers()
        for v in data.get("vouchers") or []:
            if str(v.get("code") or "").upper() == CODE:
                v.update({"pct": PCT, "min_qty": MIN_QTY,
                          "expires_at": now + DURATION_SECONDS,
                          "max_uses": MAX_USES, "uses": 0, "used_by": [],
                          "status": "aktif", "dibuat": now,
                          "dibuat_oleh": b.ADMIN_CHAT_ID, "scope": SCOPE})
                b._save_vouchers(data)
                return dict(v), "diaktifkan-ulang"
    voucher, note = b.voucher_create(
        b.ADMIN_CHAT_ID, CODE, PCT, MIN_QTY, 1, MAX_USES, scope=SCOPE)
    if voucher is None:
        raise RuntimeError("gagal buat voucher KILAT15: %s" % note)
    data = b._load_vouchers()
    for v in data.get("vouchers") or []:
        if str(v.get("code") or "").upper() == CODE:
            v["expires_at"] = now + DURATION_SECONDS
            b._save_vouchers(data)
            return dict(v), "dibuat"
    raise RuntimeError("voucher KILAT15 tidak ketemu setelah dibuat")


def send_broadcast(token, targets):
    ok = fail = 0
    failed_ids = []
    for cid in targets:
        try:
            data = json.dumps({"chat_id": cid, "text": TEXT}).encode()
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
    return ok, fail, failed_ids


def main(argv=None):
    ap = argparse.ArgumentParser(description="Promo Kilat KILAT15")
    ap.add_argument("--dry-run", action="store_true",
                    help="tampilkan teks + jumlah penerima, tidak kirim")
    args = ap.parse_args(argv)
    env = load_env()
    token = env.get("TELEGRAM_BOT_TOKEN") or env.get("BOT_TOKEN") or ""
    if not token and not args.dry_run:
        print("BOT_TOKEN tidak ada di .env")
        sys.exit(1)
    users, usrc, _upath = fetch_json("users")
    targets = user_ids(users)
    vouchers, vsrc, vpath = fetch_json("vouchers")
    print("Pengguna (%s): %d" % (usrc, len(targets)))
    print("Vouchers (%s): %d voucher" % (vsrc, len(vouchers.get("vouchers") or [])))
    if args.dry_run:
        print("--- teks broadcast (dry-run, tidak dikirim) ---")
        print(TEXT)
        print("--- akhir teks ---")
        print("Penerima: %d pengguna" % len(targets))
        print("Voucher KILAT15: %s (dry-run, tidak dibuat/diubah)"
              % ("sudah ada" if any(
                  str(v.get("code") or "").upper() == CODE
                  for v in vouchers.get("vouchers") or []) else "belum ada"))
        return 0
    if vsrc != "vps":
        print("vouchers.json VPS tidak bisa diambil, batal: voucher "
              "harus dibuat di data VPS yang terbaru, bukan backup")
        sys.exit(1)
    voucher, aksi = ensure_voucher(vpath)
    print("Voucher KILAT15 %s: %d%%, min %d akun, scope %s, "
          "berlaku sampai %s" % (
              aksi, voucher.get("pct"), voucher.get("min_qty"),
              voucher.get("scope"),
              time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(
                  voucher.get("expires_at")))))
    if aksi in ("dibuat", "diaktifkan-ulang"):
        if not _scp_put(vpath, "%s/vouchers.json" % VPS_DIR):
            print("GAGAL kirim vouchers.json ke VPS, broadcast dibatalkan")
            sys.exit(1)
        print("vouchers.json terkirim ke VPS")
    ok, fail, failed_ids = send_broadcast(token, targets)
    print("Broadcast selesai: ok %d, gagal %d" % (ok, fail))
    if failed_ids:
        print("Gagal ke: %s" % ", ".join(str(i) for i in failed_ids))
    return 0


if __name__ == "__main__":
    sys.exit(main())
