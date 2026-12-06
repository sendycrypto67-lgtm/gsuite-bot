#!/usr/bin/env python3
"""Supervisor bot GSuite: jaga bot tetap hidup, restart kalau mati/macet.
Dijalankan dari sesi utama agen (setsid), BUKAN dari cron worker, karena
restart dari worker TIDAK BERTAHAN (mati lagi dalam ~5 menit, terbukti
30 Nov 18:24 dan 1 Des 02:29/02:34/02:39). Supervisor ini sendiri harus
dinyalakan dari sesi utama: setsid nohup python3 supervisor.py >> supervisor.log 2>&1 < /dev/null &
Cek tiap 20 detik: proses (pgrep berjangkar) + umur heartbeat (maks 120 dtk).
Kalau mati/macet: pkill sisa proses, nyalakan lagi pakai setsid.
Log: ~/workspace/gsuite-bot-rebuild/supervisor.log
"""
import json
import os
import subprocess
import time

BASE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(BASE, "supervisor.log")
HB = os.path.join(BASE, "heartbeat.json")
BOT = os.path.join(BASE, "gsuite_bot.py")


def log(msg):
    line = "%s supervisor: %s\n" % (
        time.strftime("%Y-%m-%d %H:%M:%S"), msg)
    with open(LOG, "a") as f:
        f.write(line)


def bot_alive():
    r = subprocess.run(
        ["pgrep", "-f", "^python3 gsuite_bot.py$"],
        capture_output=True, text=True)
    if r.returncode != 0:
        return False
    try:
        with open(HB) as f:
            hb = json.load(f)
        ts = hb["ts"]
        if (time.time() - ts) >= 120:
            return False
        # Audit mendalam 7 Des 2026, K1: heartbeat segar saja tidak
        # cukup — bot bisa hidup tapi getUpdates gagal terus (tidak ada
        # pesan terjawab). Bot menulis last_getupdates_ok ke heartbeat
        # (hanya setelah getUpdates pertama berhasil); kalau field itu
        # ada dan sudah basi > 300 detik, bot dianggap macet dan
        # di-restart. Field tidak ada (bot lama) = cek ts saja.
        last_ok = hb.get("last_getupdates_ok")
        if last_ok and (time.time() - last_ok) >= 300:
            return False
        return True
    except Exception:
        return False


def start_bot():
    # PENTING: jalankan dengan path RELATIF "gsuite_bot.py" (cwd=BASE),
    # persis seperti perintah manual, supaya command line-nya
    # "python3 gsuite_bot.py" dan cocok dengan pola pgrep berjangkar
    # "^python3 gsuite_bot.py$" yang dipakai di mana-mana. Kalau pakai
    # path absolut, pgrep tidak cocok, supervisor mengira bot mati dan
    # menyalakan bot kedua (duplikat, 1 Des 02:46 WIB).
    subprocess.Popen(
        ["setsid", "nohup", "python3", "gsuite_bot.py"],
        stdout=open(os.path.join(BASE, "bot_vm.log"), "a"),
        stderr=subprocess.STDOUT,
        stdin=subprocess.DEVNULL,
        start_new_session=True, cwd=BASE)
    log("bot dinyalakan")


def main():
    log("supervisor mulai")
    while True:
        try:
            if not bot_alive():
                subprocess.run(
                    ["pkill", "-f", "^python3 gsuite_bot.py$"],
                    capture_output=True)
                time.sleep(2)
                start_bot()
        except Exception as e:
            log("error: %r" % (e,))
        time.sleep(20)


if __name__ == "__main__":
    main()
