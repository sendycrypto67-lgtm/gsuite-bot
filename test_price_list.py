"""Logic tests for the /start price list (Sendy 3 Des 2026, opsi B;
GXP push Sendy 5 Des 2026): 3 Hari + 7 Hari menonjolkan hemat persen
(tebal + miring). Harga tidak berubah. Aturan baru 5 Des 2026: baris
GXP PALING ATAS (list Rp1.500, promo Rp1.350 hemat 10% Jumat-Minggu),
emoji Regular (⚡) dan Hotmail (📬) dihapus SEMENTARA supaya GXP
menonjol, baris lembut GXP di bawah Harga, caption tetap <= 1024
karakter supaya /start tetap terkirim sebagai foto banner.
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
            p("hotmail", 275), p("gxp_gpy", 0, True)]


b.bot_stats = lambda: (0, 0, 0, 0)
b.buyer_stats = lambda cid: (0, 0)
b.get_user_balance = lambda cid: 0
b.is_paused = lambda pid: pid == "youtube_b_35d"

text = b.welcome_text(12345, "testuser", _fake_products())
check("P1 1 Hari Rp200, tanpa emoji petir (dihapus sementara 5 Des)",
      "◈ Regular 1 Hari: <b>Rp200</b>" in text
      and "◈ Regular 1 Hari: <b>Rp200</b> ⚡" not in text, text[-600:])
check("P2 3 Hari Rp470 + hemat 22% tebal miring, tanpa petir",
      "◈ Regular 3 Hari: <b>Rp470</b> <b><i>(hemat 22%)</i></b>" in text
      and "Rp470</b> <b><i>(hemat 22%)</i></b> ⚡" not in text)
check("P3 7 Hari Rp800 + hemat 43% tebal miring, tanpa petir",
      "◈ Regular 7 Hari: <b>Rp800</b> <b><i>(hemat 43%)</i></b>" in text
      and "Rp800</b> <b><i>(hemat 43%)</i></b> ⚡" not in text)
check("P4 Hotmail mulai Rp1.050, tanpa kotak surat (dihapus sementara)",
      "◈ Hotmail/Outlook: mulai <b>Rp1.050</b>" in text
      and "Rp1.050</b> 📬" not in text)
check("P5 tidak ada kata dibanding",
      "dibanding" not in text.lower())
check("P6 tidak ada kata lebih hemat",
      "lebih hemat" not in text.lower())
check("P7 harga jual tidak berubah",
      b.SELL_PRICE_PER_ACCOUNT["regular_1d"] == 200
      and b.SELL_PRICE_PER_ACCOUNT["regular_3d"] == 470
      and b.SELL_PRICE_PER_ACCOUNT["regular_7d"] == 800
      and b.SELL_PRICE_PER_ACCOUNT["hotmail"] == 1050)
# GXP paling atas (Sendy 5 Des 2026, push GXP).
_gxp_idx = text.find("GSuite X Payment GPY")
_reg1_idx = text.find("Regular 1 Hari")
check("P8 baris harga GXP PALING ATAS, di atas Regular 1 Hari",
      _gxp_idx != -1 and _gxp_idx < _reg1_idx, text[-600:])
_today_price = b.rp(b.gxp_sell_price())
check("P9 baris harga GXP memuat harga hari ini %s + Pre-Order" % _today_price,
      _today_price in text and "Pre-Order" in text, text[-600:])
check("P10 baris lembut GXP ada di bawah Harga",
      "✦ GSuite X Payment (Pre-Order) bisa dipesan kapan saja, "
      "akun dikirim begitu siap." in text)
check("P11 caption masih <= 1024 (foto banner /start tetap tampil)",
      len(text) <= 1024, "len=%d" % len(text))
check("P12 tidak ada baris YouTube ganda",
      text.count("YouTube") == 1, text)
check("P13 baris Tier dihapus dari sambutan (caption 1024)",
      "Tier:" not in text)

print("---")
print("PASS %d FAIL %d" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
