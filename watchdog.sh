#!/bin/bash
# Watchdog bot GSuite (@Bahangarapan_bot) di Altare.
# Tugas: jaga bot tetap jalan. Kalau proses bot mati, restart otomatis.
# Dibuat 29 Nov 2026 setelah bot mati diam-diam (ketahuan 12:01 WIB,
# penyebab pasti tidak ketahuan karena bot.log lama tertimpa restart).
#
# Cara pasang (di konsol Altare, folder /root/gsuite-bot):
#   chmod +x watchdog.sh
#   (nohup ./watchdog.sh > watchdog.log 2>&1 &)
#   ps aux | grep -E "watchdog|gsuite_bot" | grep -v grep
# Supaya watchdog ikut nyala kalau server restart, tambahkan perintah
# yang sama di menu Startup konsol Altare.
#
# Aturan:
# - Log bot di-APPEND (>>), bukan ditimpa (>), supaya jejak crash
#   tidak hilang saat restart.
# - Sebelum restart, git pull dulu supaya kode terbaru ikut jalan.
# - Kalau bot crash 3x berturut-turut dalam waktu singkat (mati lagi
#   kurang dari 2 menit setelah nyala), berhenti restart otomatis dan
#   tunggu 10 menit. Ini supaya tidak spam "BOT ON!!!" ke admin dan
#   tidak restart tanpa henti kalau penyebabnya kode yang rusak.
# - Uji cepat: WATCHDOG_SLEEP=2 WATCHDOG_START_WAIT=1 ./watchdog.sh

cd "${WATCHDOG_DIR:-/root/gsuite-bot}" || exit 1

SLEEP_SECS=${WATCHDOG_SLEEP:-60}
START_WAIT=${WATCHDOG_START_WAIT:-10}
QUICK_CRASH_SECS=120
MAX_QUICK_CRASHES=3
COOLDOWN_SECS=600

CRASHES=0
LAST_START=0

while true; do
  if ! pgrep -f '^python3 gsuite_bot.py$' > /dev/null; then
    NOW=$(date +%s)
    if [ "$LAST_START" -gt 0 ] && [ $((NOW - LAST_START)) -lt "$QUICK_CRASH_SECS" ]; then
      CRASHES=$((CRASHES + 1))
    else
      CRASHES=0
    fi
    if [ "$CRASHES" -ge "$MAX_QUICK_CRASHES" ]; then
      echo "$(date '+%Y-%m-%d %H:%M:%S') bot crash berulang (${CRASHES}x), berhenti restart otomatis 10 menit. Cek manual." >> watchdog.log
      sleep "$COOLDOWN_SECS"
      CRASHES=0
      continue
    fi
    echo "$(date '+%Y-%m-%d %H:%M:%S') bot mati, restart otomatis..." >> watchdog.log
    timeout 60 git pull >> watchdog.log 2>&1
    (nohup python3 gsuite_bot.py >> bot.log 2>&1 &)
    LAST_START=$(date +%s)
    sleep "$START_WAIT"
  fi
  sleep "$SLEEP_SECS"
done
