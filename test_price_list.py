"""Logic tests for the /start price list (Sendy 3 Des 2026, opsi B):
3 Hari + 7 Hari menonjolkan hemat persen (tebal + miring), emoji petir
1/2/3, Hotmail emoji kotak surat. Harga tidak berubah.
Mock-based, no RDP, no network, no Telegram. Run: python3 test_price_list.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

PASS = []
FAIL = []


def check(name, cond, extra=""):
    if cond:
        PASS.append(name)
        print("PASS %s" % name)
    else:
        FAIL.append(name)
        print("FAIL %s %s" % (name, extra))


def _fake_products():
    def p(pid, stock=100, available=True):
        return {"id": pid, "stock": stock, "available": available}
    return [p("regular_1d", 3000), p("regular_3d", 1000),
            p("regular_7d", 600), p("youtube_b_35d", 0, False),
            p("hotmail", 275)]


b.bot_stats = lambda: (0, 0, 0, 0)
b.buyer_stats = lambda cid: (0, 0)
b.get_user_balance = lambda cid: 0
b.is_paused = lambda pid: pid == "youtube_b_35d"

text = b.welcome_text(12345, "testuser", _fake_products())
check("P1 1 Hari Rp200 + 1 petir",
      "◈ Regular 1 Hari: <b>Rp200</b> ⚡" in text, text[-600:])
check("P2 3 Hari Rp450 + hemat 25% tebal miring + 2 petir",
      "◈ Regular 3 Hari: <b>Rp450</b> <b><i>(hemat 25%)</i></b> ⚡⚡" in text)
check("P3 7 Hari Rp750 + hemat 46% tebal miring + 3 petir",
      "◈ Regular 7 Hari: <b>Rp750</b> <b><i>(hemat 46%)</i></b> ⚡⚡⚡" in text)
check("P4 Hotmail mulai Rp1.050 + kotak surat",
      "◈ Hotmail/Outlook: mulai <b>Rp1.050</b> 📬" in text)
check("P5 tidak ada kata dibanding",
      "dibanding" not in text.lower())
check("P6 tidak ada kata lebih hemat",
      "lebih hemat" not in text.lower())
check("P7 harga jual tidak berubah",
      b.SELL_PRICE_PER_ACCOUNT["regular_1d"] == 200
      and b.SELL_PRICE_PER_ACCOUNT["regular_3d"] == 450
      and b.SELL_PRICE_PER_ACCOUNT["regular_7d"] == 750
      and b.SELL_PRICE_PER_ACCOUNT["hotmail"] == 1050)

print("---")
print("PASS %d FAIL %d" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
