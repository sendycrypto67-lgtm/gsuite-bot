#!/usr/bin/env python3
"""Supervisor bot GSuite: jaga bot tetap hidup, restart kalau mati/macet.
Dijalankan dari sesi utama agen (setsid), BUKAN dari cron worker, karena
restart dari worker TIDAK BERTAHAN (mati lagi dalam ~5 menit, terbukti
30 Nov 18:24 dan 1 Des 02:29/02:34/02:39). Supervisor ini sendiri harus
dinyalakan dari sesi utama: setsid nohup python3 supervisor.py >> supervisor.log 2>&1 < /dev/null &
Cek tiap 20 detik: proses (pgrep) + umur heartbeat (maks 120 dtk).
Kalau mati/macet: pkill sisa proses, nyalakan lagi pakai setsid.
Log: ~/workspace/gsuite-bot-rebuild/supervisor.log

Audit mendalam kedua 7 Des 2026:
- K-C: hormati bot_409_stop.flag — selama flag ada (bot mendeteksi
  409 lintas-host), JANGAN nyalakan/restart bot. Flag dihapus bot
  sendiri begitu polling pulih.
- K-D: backoff crash — 3 crash cepat (dalam 5 menit) -> cooldown
  600 detik sebelum nyalakan lagi, supaya restart tanpa syarat tidak
  memperparah bentrok / membanjiri log.
- S-J: last_getupdates_ok yang hilang setelah bot jalan > 60 detik =
  basi (bukan sehat); ts yang hilang (KeyError) ditangani dengan log,
  bukan restart buta.
- R-4: pola pgrep berjangkar "^python3 gsuite_bot.py$" rapuh (tidak
  cocok path absolut / flag -u) — pakai pgrep -f "gsuite_bot.py" +
  cek pid heartbeat hidup via os.kill(pid, 0).
- R-5: start_bot menyimpan + memakai ulang handle file log (dulu
  open(...,"a") tiap restart tanpa pernah ditutup -> bocor fd).
"""
import json
import os
import subprocess
import time

BASE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(BASE, "supervisor.log")
HB = os.path.join(BASE, "heartbeat.json")
BOT = os.path.join(BASE, "gsuite_bot.py")
STOP_FLAG = os.path.join(BASE, "bot_409_stop.flag")

# K-D: 3 crash dalam 5 menit -> cooldown 600 detik.
CRASH_WINDOW = 300
CRASH_MAX = 3
CRASH_COOLDOWN = 600

_log_fh = [None]


def log(msg):
    line = "%s supervisor: %s\n" % (
        time.strftime("%Y-%m-%d %H:%M:%S"), msg)
    try:
        with open(LOG, "a") as f:
            f.write(line)
    except Exception:
        pass


def _bot_log_handle():
    # R-5: satu handle file log dipakai ulang tiap restart (dulu
    # open(...,"a") baru tiap start_bot tanpa pernah ditutup).
    if _log_fh[0] is None or _log_fh[0].closed:
        _log_fh[0] = open(os.path.join(BASE, "bot_vm.log"), "a")
    return _log_fh[0]


def _bot_pids():
    """PID proses bot (pgrep -f gsuite_bot.py, tanpa anchor rapuh)."""
    try:
        r = subprocess.run(
            ["pgrep", "-f", "gsuite_bot\\.py"],
            capture_output=True, text=True)
    except Exception:
        return []
    if r.returncode != 0:
        return []
    pids = []
    for line in (r.stdout or "").splitlines():
        try:
            pids.append(int(line.strip()))
        except Exception:
            pass
    return pids


def bot_alive():
    if not _bot_pids():
        return False
    try:
        with open(HB) as f:
            hb = json.load(f)
    except Exception:
        return False
    # S-J: ts hilang -> log + anggap tidak sehat (dulu KeyError
    # langsung melempar ke except luar -> restart buta tanpa jejak).
    try:
        ts = hb["ts"]
    except Exception:
        log("heartbeat tanpa ts, anggap bot macet")
        return False
    if (time.time() - ts) >= 120:
        return False
    # Audit mendalam 7 Des 2026, K1: heartbeat segar saja tidak
    # cukup — bot bisa hidup tapi getUpdates gagal terus (tidak ada
    # pesan terjawab). Bot menulis last_getupdates_ok ke heartbeat
    # (hanya setelah getUpdates pertama berhasil); kalau field itu
    # ada dan sudah basi > 300 detik, bot dianggap macet dan
    # di-restart.
    # S-J: field TIDAK ADA setelah bot jalan > 60 detik = basi juga
    # (dulu dianggap sehat — bot yang belum pernah polling sukses
    # lolos dari pantauan).
    last_ok = hb.get("last_getupdates_ok")
    if last_ok:
        if (time.time() - last_ok) >= 300:
            return False
    elif (time.time() - ts) >= 60:
        log("heartbeat tanpa last_getupdates_ok setelah 60 detik, anggap polling macet")
        return False
    # R-4: pid heartbeat harus benar-benar hidup (bukan zombie /
    # proses lain yang kebetulan cocok pgrep).
    try:
        os.kill(int(hb.get("pid") or 0), 0)
    except Exception:
        log("pid heartbeat %s tidak hidup" % hb.get("pid"))
        return False
    return True


def start_bot():
    # PENTING: jalankan dengan path RELATIF "gsuite_bot.py" (cwd=BASE),
    # persis seperti perintah manual, supaya command line-nya
    # "python3 gsuite_bot.py" dan cocok dengan pola pgrep yang dipakai
    # di mana-mana. Kalau pakai path absolut, pgrep tidak cocok,
    # supervisor mengira bot mati dan menyalakan bot kedua (duplikat,
    # 1 Des 02:46 WIB).
    subprocess.Popen(
        ["setsid", "nohup", "python3", "gsuite_bot.py"],
        stdout=_bot_log_handle(),
        stderr=subprocess.STDOUT,
        stdin=subprocess.DEVNULL,
        start_new_session=True, cwd=BASE)
    log("bot dinyalakan")


def main():
    log("supervisor mulai")
    _crashes = []
    while True:
        try:
            # K-C: hormati stop-flag 409 — jangan nyalakan/restart
            # selama flag ada (ada proses bot lain yang polling).
            if os.path.exists(STOP_FLAG):
                log("stop-flag 409 ada, supervisor diam (tidak restart)")
                time.sleep(20)
                continue
            if not bot_alive():
                now = time.time()
                _crashes = [t for t in _crashes if now - t < CRASH_WINDOW]
                _crashes.append(now)
                if len(_crashes) >= CRASH_MAX:
                    # K-D: 3 crash cepat -> cooldown 600 detik.
                    log("3 crash dalam %s detik, cooldown %s detik"
                        % (CRASH_WINDOW, CRASH_COOLDOWN))
                    _crashes = []
                    time.sleep(CRASH_COOLDOWN)
                    continue
                subprocess.run(
                    ["pkill", "-f", "gsuite_bot\\.py"],
                    capture_output=True)
                time.sleep(2)
                start_bot()
        except Exception as e:
            log("error: %r" % (e,))
        time.sleep(20)


if __name__ == "__main__":
    main()
