"""Bangun baseline loyalitas SEKALI saat deploy 9 Des 2026.

Hitung done_count per pengguna dari orders.json LIVE VPS, tulis
loyalty_milestones.json {"baseline": {...}, "awarded": {},
"baseline_ready": true} lalu scp ke VPS SEBELUM bot baru direstart.
Tanpa file ini, hook loyalitas tidak menerbitkan kupon apa pun
(baseline_ready=False = aman); dengan file ini, hanya milestone yang
dilewati SETELAH deploy yang menerbitkan kupon — pengguna yang saat
deploy sudah 10 done TIDAK dapat kupon retroaktif.

Cara pakai (dari salinan ini, SEBELUM restart bot):
  python3 build_loyalty_baseline.py
  # lalu verifikasi isi /tmp/loyalty_milestones.json, baru restart.
"""
import json
import os
import subprocess
import sys

VPS = "root@207.180.238.59"
VPS_PORT = "20200"
VPS_DIR = "/root/gsuite-bot"
SSH_KEY = os.path.expanduser("~/.ssh/id_ed25519")
KNOWN_HOSTS = "/home/hatch/.ssh/known_hosts"
TMP_ORDERS = "/tmp/orders_fresh_loyalty_baseline.json"
OUT = "/tmp/loyalty_milestones.json"


def main():
    r = subprocess.run(
        ["scp", "-i", SSH_KEY, "-o", "IdentitiesOnly=yes",
         "-o", "ConnectTimeout=15",
         "-o", "UserKnownHostsFile=" + KNOWN_HOSTS,
         "-P", VPS_PORT, VPS + ":/root/gsuite-bot/orders.json", TMP_ORDERS],
        capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        print("GAGAL ambil orders.json dari VPS: %s" % r.stderr.strip())
        return 1
    with open(TMP_ORDERS, encoding="utf-8") as f:
        orders = json.load(f)
    baseline = {}
    total_done = 0
    for o in orders:
        if not isinstance(o, dict):
            continue
        if o.get("status") != "done":
            continue
        buyer = o.get("buyer_chat_id")
        if not buyer:
            continue
        baseline[str(buyer)] = baseline.get(str(buyer), 0) + 1
        total_done += 1
    data = {"baseline": baseline, "awarded": {}, "baseline_ready": True}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, sort_keys=True)
    print("Total order: %d, done: %d, pengguna dengan done: %d"
          % (len(orders), total_done, len(baseline)))
    print("Milestone sudah dilewati saat deploy (tidak dapat retroaktif): "
          ">=3: %d, >=5: %d, >=10: %d" % (
              sum(1 for v in baseline.values() if v >= 3),
              sum(1 for v in baseline.values() if v >= 5),
              sum(1 for v in baseline.values() if v >= 10)))
    r = subprocess.run(
        ["scp", "-i", SSH_KEY, "-o", "IdentitiesOnly=yes",
         "-o", "ConnectTimeout=15",
         "-o", "UserKnownHostsFile=" + KNOWN_HOSTS,
         "-P", VPS_PORT, OUT, VPS + ":/root/gsuite-bot/loyalty_milestones.json"],
        capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        print("GAGAL kirim loyalty_milestones.json ke VPS: %s" % r.stderr.strip())
        return 1
    print("loyalty_milestones.json terkirim ke VPS: %s" % OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
