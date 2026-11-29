#!/bin/bash
# Restart bot GSuite + watchdog (dipakai kalau ada update kode).
# Cara pakai: cd /root/gsuite-bot && ./restart.sh
cd /root/gsuite-bot || exit 1
pkill -f "watchdog.sh" || true
pkill -f '^python3 gsuite_bot.py$' || true
sleep 3
git pull
(nohup python3 gsuite_bot.py >> bot.log 2>&1 &)
sleep 8
(nohup ./watchdog.sh > watchdog.log 2>&1 &)
sleep 2
tail -5 bot.log
ps aux | grep -E "watchdog|gsuite_bot" | grep -v grep
