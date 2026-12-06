"""Jalankan seluruh suite tes bot GSuite.

Tiap file test_*.py adalah skrip mandiri yang men-stub fungsi modul
gsuite_bot; digabung dalam satu proses mereka saling mengotori
(test_balance men-stub mm_create_order/deliver_accounts, test_gxp
men-stub load_orders/send_message, dst.), jadi tiap file dijalankan
sebagai proses terpisah dan hasilnya digabung di sini.
Pemakaian: python3 run_tests.py
"""
import glob
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def run_file(path):
    """Jalankan satu file tes, balik (pass, fail)."""
    name = os.path.basename(path)
    if name == "test_sk.py":
        code = ("import test_sk\n"
                "for _n in ('test_sk_has_five_pages',"
                "'test_sk_page5_bans_spam_fraud',"
                "'test_sk_page5_states_sanction',"
                "'test_sk_page5_keeps_disclaimer'):\n"
                "    getattr(test_sk, _n)()\n"
                "print('test_sk: 4/4 ok')\n")
        r = subprocess.run([sys.executable, "-c", code], cwd=HERE,
                           capture_output=True, text=True, timeout=120)
        if r.returncode == 0 and "4/4 ok" in r.stdout:
            return 4, 0
        return 0, 4
    r = subprocess.run([sys.executable, path], cwd=HERE,
                       capture_output=True, text=True, timeout=300)
    out = r.stdout + r.stderr
    total_pass = total_fail = 0
    for line in out.splitlines():
        m = re.search(r"(\d+) passed, (\d+) failed", line)
        if m:
            total_pass += int(m.group(1))
            total_fail += int(m.group(2))
            continue
        m = re.search(r"PASS (\d+)[, ]+FAIL (\d+)", line)
        if m:
            total_pass += int(m.group(1))
            total_fail += int(m.group(2))
    if r.returncode != 0 and total_fail == 0 and total_pass == 0:
        total_fail = 1
    return total_pass, total_fail


def main():
    grand_pass = grand_fail = 0
    for path in sorted(glob.glob(os.path.join(HERE, "test_*.py"))):
        name = os.path.basename(path)
        # Audit mendalam 7 Des 2026, area 5: file *_live_once.py
        # memanggil API Telegram asli (test_start_live_once.py kirim
        # send_menu_photo + deleteMessage dengan BOT_TOKEN asli tiap
        # run) dan menyumbang 0 tes — keluarkan dari suite.
        if name.endswith("_live_once.py"):
            print("%-32s SKIP (live_once, bukan tes suite)" % name)
            continue
        p, f = run_file(path)
        print("%-32s PASS %d FAIL %d" % (name, p, f))
        grand_pass += p
        grand_fail += f
    print("TOTAL PASS %d FAIL %d" % (grand_pass, grand_fail))
    return 1 if grand_fail else 0


if __name__ == "__main__":
    sys.exit(main())
