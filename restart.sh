#!/bin/bash
# Restart bot GSuite + watchdog (dipakai kalau ada update kode).
# Cara pakai: cd /root/gsuite-bot && ./restart.sh
cd /root/gsuite-bot || exit 1
pkill -f "watchdog.sh" || true
pkill -f '^python3 gsuite_bot.py$' || true
sleep 3
# Bersihkan dulu perubahan lokal di file ini sendiri (misal mode berubah
# karena chmod +x), supaya git pull tidak dibatalkan dengan error
# "Your local changes ... would be overwritten by merge".
git checkout -- restart.sh
git pull
(nohup python3 gsuite_bot.py >> bot.log 2>&1 &)
sleep 8
(nohup ./watchdog.sh > watchdog.log 2>&1 &)
sleep 2
tail -5 bot.log
ps aux | grep -E "watchdog|gsuite_bot" | grep -v grep
