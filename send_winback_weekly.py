"""Broadcast win-back mingguan bot GSuite @Bahangarapan_bot.

Voucher: WINBACK15, hemat 15%, min 20 akun, berlaku 24 jam, scope "all"
(boleh dipakai semua pengguna — voucher hanya ditegakkan diam-diam
oleh min_qty, teks broadcast TIDAK menyebut pembelian minimal).
Target: pembeli yang order done terakhirnya 14-60 hari lalu, tidak ada
order sejak itu, maks 1x per 30 hari per pembeli.

JADWAL (cron gsuite-winback-weekly, tiap Senin 19:00 WIB):
- Pertama: Senin 14 Des 2026 19:00 WIB.

Cara pakai (dijalankan dari salinan ini, koordinator yang deploy):
  python3 send_winback_weekly.py --dry-run   # lihat target + teks, tidak kirim
  python3 send_winback_weekly.py             # buat/aktifkan WINBACK15 lalu broadcast

Alur: ambil users.json + orders.json + vouchers.json + winback_state.json
TERBARU dari VPS via scp, pilih target, buat WINBACK15 (atau pakai yang
sudah aktif), kirim vouchers.json + winback_state.json yang berubah
kembali ke VPS SEBELUM broadcast, lalu broadcast via Bot API langsung
(tidak polling, jadi tidak bentrok dengan bot VPS yang sedang jalan).
Token dibaca dari vm-run/.env (mode 600), tidak dicetak.
Idempotent: jalan dua kali di hari yang sama tidak mengirim dua kali —
target yang sudah dikirimi hari ini tercatat di winback_state.json
(debounce 30 hari) dan voucher yang masih aktif dipakai ulang.
Kalau orders.json / vouchers.json / winback_state.json VPS tidak bisa
diambil, BATAL (jangan kirim dari data basi). users.json boleh fallback
ke backup monitor (hanya dipakai untuk validasi target).

JANGAN kirim broadcast tanpa persetujuan Sendy (aturan preview
broadcast bot GSuite). JANGAN post ke channel — broadcast ini hanya DM.
Teks: sebut diskon persen saja, JANGAN sebut nominal harga, JANGAN
sebut nominal hemat, JANGAN tulis kalimat soal pembelian minimal
20 akun (min qty tetap ditegakkan diam-diam oleh voucher).
"""
import argparse
import datetime
import json
import os
import subprocess
import sys
import time
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))

CODE = "WINBACK15"
PCT = 15
MIN_QTY = 20
DURATION_SECONDS = 24 * 3600  # 24 jam
SCOPE = "all"
MAX_USES = 0  # tanpa batas pemakaian total, satu kali per pengguna

MIN_DAYS = 14
MAX_DAYS = 60
DEBOUNCE_DAYS = 30

EXCLUDED_CHAT_IDS = {581445854, 5310306538, 8498473221}
TEST_ORDER_ID = "GSB-TEST-1"
ACTIVE_STATUSES = ("awaiting_proof", "awaiting_payment_choice",
                   "awaiting_ipaymu", "awaiting_karuhun", "awaiting_2328",
                   "awaiting_admin", "placing_order", "preorder_waiting",
                   "delivery_failed")

TEXT = ("🎉 Kangen order lagi? Kami kasih kamu hemat 15% buat order "
        "berikutnya di @Bahangarapan_bot! ✨\n"
        "\n"
        "Kode WINBACK15: ketik kodenya di layar order, di tombol "
        "Pakai Voucher. Berlaku 24 jam aja, jangan sampai kelewatan! ⏰\n"
        "\n"
        "Yuk order lagi sekarang! 🚀")

VPS = "root@207.180.238.59"
VPS_PORT = "20200"
VPS_DIR = "/root/gsuite-bot"
SSH_KEY = os.path.expanduser("~/.ssh/id_ed25519")
KNOWN_HOSTS = "/home/hatch/.ssh/known_hosts"
WIB = datetime.timezone(datetime.timedelta(hours=7))


def _to_int(v, default=0):
    try:
        return int(v)
    except Exception:
        try:
            return int(float(v))
        except Exception:
            return default


def _order_time(o):
    """Waktu acuan order: delivered_at or created_at (campuran str/int)."""
    return _to_int(o.get("delivered_at") or o.get("created_at") or 0)


def select_winback_targets(orders, state, now=None):
    """Pilih chat_id pembeli yang layak dikirimi win-back.

    Syarat: punya order done terakhir 14-60 hari lalu (delivered_at
    or created_at), tidak ada order apa pun sejak itu, tidak ada
    order pending/PO aktif, belum dikirimi dalam 30 hari terakhir,
    bukan admin / akun bot / order tes GSB-TEST-1.
    Balik daftar chat_id terurut (stabil, untuk dry-run yang bisa
    dibandingkan antar run)."""
    now = int(time.time()) if now is None else int(now)
    last_sent = (state or {}).get("last_sent") or {}
    by_buyer = {}
    for o in orders or []:
        if not isinstance(o, dict):
            continue
        if o.get("order_id") == TEST_ORDER_ID:
            continue
        buyer = o.get("buyer_chat_id")
        if not buyer:
            continue
        try:
            buyer = int(buyer)
        except Exception:
            continue
        by_buyer.setdefault(buyer, []).append(o)
    targets = []
    for buyer in sorted(by_buyer):
        if buyer in EXCLUDED_CHAT_IDS:
            continue
        mine = by_buyer[buyer]
        if any(o.get("status") in ACTIVE_STATUSES for o in mine):
            continue
        done = [o for o in mine if o.get("status") == "done"]
        if not done:
            continue
        last_done = max(_order_time(o) for o in done)
        if not last_done:
            continue
        age = now - last_done
        if age < MIN_DAYS * 86400 or age > MAX_DAYS * 86400:
            continue
        if any(_order_time(o) > last_done for o in mine):
            continue
        last = _to_int(last_sent.get(str(buyer)) or 0)
        if last and now - last < DEBOUNCE_DAYS * 86400:
            continue
        targets.append(buyer)
    return targets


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


def _ssh_ok():
    r = subprocess.run(
        ["ssh", "-i", SSH_KEY, "-o", "IdentitiesOnly=yes",
         "-o", "ConnectTimeout=15", "-o", "BatchMode=yes",
         "-o", "UserKnownHostsFile=" + KNOWN_HOSTS,
         "-p", VPS_PORT, VPS, "true"],
        capture_output=True, text=True, timeout=30)
    return r.returncode == 0


def fetch_json(name, required=True):
    """Ambil <name>.json terbaru dari VPS; fallback ke backup monitor
    hanya kalau tidak required (users). Balik (data, sumber, path)."""
    tmp = "/tmp/%s_fresh_winback.json" % name
    if _scp_get("%s/%s.json" % (VPS_DIR, name), tmp):
        with open(tmp, encoding="utf-8") as f:
            return json.load(f), "vps", tmp
    if not required:
        fb = os.path.join(BASE, "backups", "vps", "%s.json" % name)
        with open(fb, encoding="utf-8") as f:
            return json.load(f), "backup-monitor", fb
    raise RuntimeError("%s.json VPS tidak bisa diambil" % name)


def fetch_state():
    """Ambil winback_state.json dari VPS. Kalau file belum ada di VPS
    (run pertama), balik state kosong — tapi hanya kalau SSH ke VPS
    bisa (VPS terjangkau); kalau VPS tidak terjangkau sama sekali,
    batal."""
    tmp = "/tmp/winback_state_fresh.json"
    if _scp_get("%s/winback_state.json" % VPS_DIR, tmp):
        with open(tmp, encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict) or not isinstance(
                data.get("last_sent"), dict):
            data = {"last_sent": {}}
        return data, tmp
    if _ssh_ok():
        return {"last_sent": {}}, tmp
    raise RuntimeError("winback_state.json VPS tidak bisa diambil "
                       "dan VPS tidak terjangkau, batal")


def ensure_voucher(vouchers_path):
    """Buat/aktifkan ulang WINBACK15 di salinan vouchers.json setempat.
    Balik (voucher_dict, aksi) dengan aksi "dipakai-ulang" /
    "dibuat" / "diaktifkan-ulang". voucher_create hanya kenal hari
    (days, min 1), jadi voucher baru dibuat 1 hari lalu expires_at
    dipendekkan ke 24 jam dari sekarang."""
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
        raise RuntimeError("gagal buat voucher WINBACK15: %s" % note)
    data = b._load_vouchers()
    for v in data.get("vouchers") or []:
        if str(v.get("code") or "").upper() == CODE:
            v["expires_at"] = now + DURATION_SECONDS
            b._save_vouchers(data)
            return dict(v), "dibuat"
    raise RuntimeError("voucher WINBACK15 tidak ketemu setelah dibuat")


def stock_broadcast_today(today):
    """True kalau hari ini sudah ada broadcast stok dari bot VPS.
    Cek 2x (jeda 15 detik); kalau SSH tetap gagal, kembalikan None
    (tidak bisa dipastikan -> batal, jangan kirim buta)."""
    ssh_base = ["ssh", "-i", SSH_KEY, "-o", "IdentitiesOnly=yes",
                "-o", "ConnectTimeout=15", "-o", "BatchMode=yes",
                "-o", "UserKnownHostsFile=" + KNOWN_HOSTS,
                "-p", VPS_PORT, VPS]
    for attempt in (1, 2):
        try:
            r = subprocess.run(
                ssh_base + ["grep -c '^%s.*broadcast selesai:' "
                            "/root/gsuite-bot/vm_bot.log" % today],
                capture_output=True, text=True, timeout=30)
            if r.returncode == 0:
                return int(r.stdout.strip()) > 0
        except Exception:
            pass
        if attempt == 1:
            time.sleep(15)
    return None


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
    ap = argparse.ArgumentParser(description="Broadcast win-back mingguan")
    ap.add_argument("--dry-run", action="store_true",
                    help="tampilkan teks + target, tidak kirim")
    args = ap.parse_args(argv)
    now = datetime.datetime.now(WIB)
    today = now.strftime("%Y-%m-%d")
    if now.weekday() != 0:
        print("SKIP win-back: hari ini %s, bukan Senin" % now.strftime("%A"))
        return 0
    env = load_env()
    token = env.get("BOT_TOKEN") or env.get("TELEGRAM_BOT_TOKEN")
    if not token and not args.dry_run:
        print("BOT_TOKEN tidak ada di .env")
        return 1
    orders, osrc, _opath = fetch_json("orders")
    if osrc != "vps":
        print("orders.json VPS tidak bisa diambil, batal")
        return 1
    vouchers, vsrc, vpath = fetch_json("vouchers")
    if vsrc != "vps":
        print("vouchers.json VPS tidak bisa diambil, batal")
        return 1
    state, spath = fetch_state()
    targets = select_winback_targets(orders, state)
    print("Target win-back: %d pembeli" % len(targets))
    if args.dry_run:
        print("--- teks broadcast (dry-run, tidak dikirim) ---")
        print(TEXT)
        print("--- akhir teks ---")
        print("Target: %s" % (", ".join(str(t) for t in targets) or "-"))
        print("Voucher WINBACK15: %s (dry-run, tidak dibuat/diubah)"
              % ("sudah ada" if any(
                  str(v.get("code") or "").upper() == CODE
                  for v in vouchers.get("vouchers") or []) else "belum ada"))
        return 0
    stock = stock_broadcast_today(today)
    if stock is None:
        print("Tidak bisa memastikan broadcast stok hari ini, batal")
        return 1
    if stock:
        print("SKIP win-back: hari ini sudah ada broadcast stok")
        return 0
    voucher, aksi = ensure_voucher(vpath)
    print("Voucher WINBACK15 %s: %d%%, min %d akun, scope %s, "
          "berlaku sampai %s" % (
              aksi, voucher.get("pct"), voucher.get("min_qty"),
              voucher.get("scope"),
              time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(
                  voucher.get("expires_at")))))
    if aksi in ("dibuat", "diaktifkan-ulang"):
        if not _scp_put(vpath, "%s/vouchers.json" % VPS_DIR):
            print("GAGAL kirim vouchers.json ke VPS, broadcast dibatalkan")
            return 1
        print("vouchers.json terkirim ke VPS")
    ok, fail, failed_ids = send_broadcast(token, targets)
    print("Broadcast selesai: ok %d, gagal %d" % (ok, fail))
    if failed_ids:
        print("Gagal ke: %s" % ", ".join(str(i) for i in failed_ids))
    # Catat debounce 30 hari HANYA untuk yang berhasil dikirimi,
    # lalu kirim state kembali ke VPS.
    now_epoch = int(time.time())
    state.setdefault("last_sent", {})
    for cid in targets:
        if cid not in failed_ids:
            state["last_sent"][str(cid)] = now_epoch
    with open(spath, "w", encoding="utf-8") as f:
        json.dump(state, f)
    if not _scp_put(spath, "%s/winback_state.json" % VPS_DIR):
        print("PERINGATAN: winback_state.json gagal terkirim ke VPS "
              "(debounce tidak tersimpan, run berikut bisa kirim ulang)")
        return 1
    print("winback_state.json terkirim ke VPS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
