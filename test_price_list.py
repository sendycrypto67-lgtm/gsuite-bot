"""Logic tests for the price list (Sendy 3 Des 2026, opsi B;
GXP push Sendy 5 Des 2026; harga baru Sendy 6 Des 2026; harga lengkap
PINDAH dari /start ke layar Order, Sendy 7 Des 2026 22:00 WIB):
3 Hari + 7 Hari menonjolkan hemat persen (tebal + miring). Aturan baru
9 Des 2026: baris GXP PALING ATAS (list Rp2.400 flat setiap hari),
emoji Regular (⚡) dan Hotmail (📬) dihapus SEMENTARA
supaya GXP menonjol, baris lembut GXP di bawah Harga, caption tetap
<= 1024 karakter supaya /start tetap terkirim sebagai foto banner.
Harga baru (tier default): 1 Hari Rp240, 3 Hari Rp560 (hemat 22%),
7 Hari Rp880 (hemat 48%), Hotmail Rp1.270.
Mock-based, no RDP, no network, no Telegram. Run: python3 test_price_list.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

# Audit mendalam kedua 7 Des 2026: pin file data ke /tmp supaya
# tes tidak pernah membaca/menulis data live (REFERRALS_FILE ditulis
# kupon_aktif saat menemukan kupon kedaluwarsa; PRICE_TIER_FILE
# dihapus 9 Des 2026 bersama mesin tier).
_PIN_REF = "/tmp/test_price_list_referrals.json"
try:
    os.remove(_PIN_REF)
except Exception:
    pass
b.REFERRALS_FILE = _PIN_REF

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
            p("hotmail", 275), p("gxp_gpy", 161, True)]


b.bot_stats = lambda: (0, 0, 0, 0)
b.buyer_stats = lambda cid: (0, 0)
b.get_user_balance = lambda cid: 0
b.is_paused = lambda pid: pid == "youtube_b_35d"

text = b.welcome_text(12345, "testuser", _fake_products())
# Harga lengkap PINDAH ke layar Order (perapihan beranda, Sendy 7 Des
# 2026 22:00 WIB): P1-P4 dicek di order_price_lines, bukan /start.
_order_text = "\n".join(b.order_price_lines(12345))
check("P1 1 Hari Rp240, tanpa emoji petir (dihapus sementara 5 Des)",
      "◇ Regular 1 Hari: <b>Rp240</b>" in _order_text
      and "◇ Regular 1 Hari: <b>Rp240</b> ⚡" not in _order_text, _order_text[-600:])
check("P2 3 Hari Rp560 + hemat 22% tebal miring, tanpa petir",
      "◇ Regular 3 Hari: <b>Rp560</b> <b><i>(hemat 22%)</i></b>" in _order_text
      and "Rp560</b> <b><i>(hemat 22%)</i></b> ⚡" not in _order_text)
check("P3 7 Hari Rp880 + hemat 48% tebal miring, tanpa petir",
      "◇ Regular 7 Hari: <b>Rp880</b> <b><i>(hemat 48%)</i></b>" in _order_text
      and "Rp880</b> <b><i>(hemat 48%)</i></b> ⚡" not in _order_text)
check("P4 Hotmail mulai Rp1.270, tanpa kotak surat (dihapus sementara)",
      "◇ Hotmail/Outlook: mulai <b>Rp1.270</b>" in _order_text
      and "Rp1.270</b> 📬" not in _order_text)
check("P5 tidak ada kata dibanding",
      "dibanding" not in text.lower())
check("P6 tidak ada kata lebih hemat",
      "lebih hemat" not in text.lower())
check("P7 harga jual flat (harga 9 Des 2026)",
      b.SELL_PRICE_PER_ACCOUNT["regular_1d"] == 240
      and b.SELL_PRICE_PER_ACCOUNT["regular_3d"] == 560
      and b.SELL_PRICE_PER_ACCOUNT["regular_7d"] == 880
      and b.SELL_PRICE_PER_ACCOUNT["hotmail"] == 1270)
# GXP paling atas di LAYAR ORDER (Sendy 5 Des 2026, push GXP; harga
# lengkap pindah dari /start ke Order, Sendy 7 Des 2026 22:00 WIB).
_gxp_idx = _order_text.find("GSuite Special (Support Payment)")
_reg1_idx = _order_text.find("Regular 1 Hari")
check("P8 baris harga GXP di bawah Regular (22 Des 2026), di atas Gacha",
      _gxp_idx != -1 and _reg1_idx < _gxp_idx < _order_text.find("GSuite Gacha"), _order_text[-600:])
_today_price = b.rp(b.gxp_sell_price())
check("P9 baris harga GXP di layar Order memuat harga hari ini %s + Pre-Order" % _today_price,
      _today_price in _order_text and "Pre-Order" in _order_text, _order_text[-600:])
check("P9b /start harga ringkas ke bawah (Regular mulai + Hotmail + GSuite Special)",
      "◇ Regular mulai <b>Rp240</b>/akun" in text
      and "◇ Hotmail <b>Rp1.270</b>/akun" in text
      and "◇ GSuite Special <b>%s</b>/akun" % _today_price in text
      and "GXP" not in text, text[-400:])
check("P10 baris lembut GXP di bawah Harga DIHAPUS (pindah: /start ringkas)",
      "✦ GSuite X Payment (Pre-Order) bisa dipesan kapan saja, "
      "akun dikirim begitu siap." not in text)
check("P11 caption masih <= 1024 (foto banner /start tetap tampil)",
      len(text) <= 1024, "len=%d" % len(text))
check("P12 tidak ada baris YouTube sama sekali (YouTube B mati permanen)",
      "YouTube" not in text, text)
check("P13 baris Tier dihapus dari sambutan (caption 1024)",
      "Tier:" not in text)
# /start ringkas (Sendy 5 Des 2026, disetujui di main chat): 14 baris,
# Username/ID/Total Transaksi/tanggal/Statistik pindah ke /info.
check("P14 sambutan: tanpa Username/ID/Total Transaksi, Statistik ringkas ada",
      "Username:" not in text and "◈ ID:" not in text
      and "Total Transaksi:" not in text
      and "<blockquote>✦ Statistik ❞</blockquote>" in text
      and "BELI GSUITE PREMIUM" not in text, text)
check("P15 label stok Regular: Regular 1 HARI, bukan GSUITE REGULAR 1 HARI",
      "◇ Regular 1 HARI:" in text and "GSUITE REGULAR" not in text, text)
check("P16 baris stok GXP: 💳 di awal, stok sesuai saldo (161), bukan 999+",
      "◇ GSuite Special: <b>161</b> ( <b><i>Pre-Order</i></b>) ✅" in text
      and "999+" not in text, text)
_gxp_habis = _fake_products()
_gxp_habis[-1]["stock"] = 0
check("P16b stok GXP di bawah min 20 tampil Habis",
      "◇ GSuite Special: ❌ Habis" in b.welcome_text(12345, "testuser", _gxp_habis),
      b.welcome_text(12345, "testuser", _gxp_habis))
check("P17 Saldo Saya tetap di bawah Halo",
      text.splitlines()[0].startswith("Halo ")
      and text.splitlines()[1].startswith("◈ Saldo Saya:"), text[:200])
check("P18 sambutan ringkas: <= 22 baris (+Gacha 22 Des 2026)",
      len(text.splitlines()) <= 22, "lines=%d" % len(text.splitlines()))

# /info menampung pindahan dari /start (Sendy 5 Des 2026).
_captured = {}


def _fake_edit_nav(chat_id, message, text, reply_markup=None,
                   parse_mode=None, fallback_send=True):
    _captured["text"] = text
    return {"ok": True}


b.edit_nav = _fake_edit_nav
b.show_info(12345, "testuser")
_info = _captured["text"]
check("P19 /info memuat Username, ID, Total Transaksi, tanggal, tanpa Statistik",
      "Username: @testuser" in _info and "◈ ID:" in _info
      and "Total Transaksi:" in _info and "Tanggal:" in _info
      and "Statistik" not in _info, _info[-600:])
check("P20 /info tetap menjelaskan layanan (tidak rusak)",
      "Tentang Layanan GSuite" in _info)

print("---")
print("PASS %d FAIL %d" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
