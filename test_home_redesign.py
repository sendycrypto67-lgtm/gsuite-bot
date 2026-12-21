"""Tests for the home tidy-up (Sendy 7 Des 2026 22:00 WIB):
- /start: stock + ONE short price line; full price list moves to Order.
- Main menu: 5 buttons only (Order, Saldo Saya, Langganan,
  Info, Akun Saya). GXP button removed from home (still in Order).
- Pre-Order button ONLY when a Regular product is out of stock.
- History, Testimoni, Settings, Refresh Stok move into "Akun Saya"
  (tukar posisi Testimoni/Langganan, Sendy 8 Des 2026 11:53 WIB).
- S&K moves into Info.
Mock-based, no network, no Telegram. Run: python3 test_home_redesign.py
"""
import json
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


NEW = 111111
OLD = 222222

TMP_BAL = "/tmp/test_home_redesign_balances.json"
TMP_REF = "/tmp/test_home_redesign_referrals.json"
TMP_SUB = "/tmp/test_home_redesign_subscriptions.json"
for _pf in (TMP_BAL, TMP_REF, TMP_SUB):
    try:
        os.remove(_pf)
    except Exception:
        pass
b.USER_BALANCES_FILE = TMP_BAL
b.REFERRALS_FILE = TMP_REF
b.SUBSCRIPTIONS_FILE = TMP_SUB

sent = []
edits = []
state_store = {}
orders_now = []
paused_now = set()
catalog_now = []


def _cat(s1=3000, s3=1000, s7=600, hot=275):
    def p(pid, stock):
        return {"id": pid, "stock": stock, "raw_stock": stock,
                "available": True, "price_per_account": 150}
    return [p("regular_1d", s1), p("regular_3d", s3), p("regular_7d", s7),
            p("hotmail", hot),
            {"id": "gxp_gpy", "name": "GSuite X Payment GPY", "stock": 0,
             "raw_stock": 0, "available": True, "price_per_account": 1000,
             "pre_order": True}]


def install_stubs(catalog=None):
    global catalog_now
    catalog_now = [dict(p) for p in (catalog if catalog is not None else _cat())]
    sent.clear()
    edits.clear()
    state_store.clear()
    paused_now.clear()
    b.load_orders = lambda: [dict(o) for o in orders_now]
    b.get_products = lambda force=False: [dict(p) for p in catalog_now]
    b.get_prefs = lambda chat_id: {}
    b.get_state = lambda cid: state_store.get(str(cid)) or {}
    b.set_state = lambda cid, input_state=None, draft=None: None
    b.clear_state = lambda cid: state_store.pop(str(cid), None)
    b.is_paused = lambda pid: pid in paused_now
    b.bot_stats = lambda: (0, 0, 0, 0)
    b.buyer_stats = lambda cid: (0, 0)
    b.get_user_balance = lambda cid: 0
    b.load_users = lambda: {str(NEW): {"username": "newuser"}}
    b.send_message = lambda cid, text, reply_markup=None, parse_mode=None: (
        sent.append((cid, text, reply_markup)) or {"ok": True})
    b.edit_nav = lambda cid, message, text, reply_markup=None, parse_mode=None, **kw: (
        edits.append((cid, text, reply_markup)) or {"ok": True})
    b.tg_call = lambda method, body=None: {"ok": True}
    b.track_user = lambda *a, **k: None
    b.delete_message = lambda cid, mid: {"ok": True}


def flat(kb):
    return [(btn.get("text"), btn.get("callback_data"))
            for row in (kb or {}).get("inline_keyboard") or []
            for btn in row]


def cb(data, cid=NEW, username="newuser"):
    b.handle_callback({"id": "q1", "data": data,
                       "message": {"message_id": 5, "chat": {"id": cid}},
                       "from": {"id": cid, "username": username}})


def reset_tier():
    for _pf in (TMP_BAL, TMP_REF):
        try:
            os.remove(_pf)
        except Exception:
            pass


# Mesin tier dihapus 9 Des 2026 (harga flat untuk semua pengguna);
# set_old_tier tidak lagi dibutuhkan dan dihapus.


# ---------- 1. menu utama: 5 tombol, tanpa GXP/History/dll ----------
install_stubs(_cat())
_kb = b.main_menu_keyboard(NEW, products=[dict(p) for p in catalog_now])
_btns = flat(_kb)
check("R1 beranda: tepat 5 tombol callback (Order, Saldo, Info, Setting Akun, Giveaway)",
      [cb_ for _, cb_ in _btns if cb_] == ["order", "saldo", "info",
                                    "settings", "giveaway"],
      repr(_btns))
check("R2 beranda: TIDAK ada tombol GXP di beranda",
      not any(cb_ == "order_gxp" for _, cb_ in _btns), repr(_btns))
check("R3 beranda: History/Testimoni/Refresh/S&K TIDAK di beranda; Setting Akun ADA di bawah Akun Saya",
      not any(cb_ in ("riwayat", "testimoni", "stock", "sk")
              for _, cb_ in _btns)
      and ("⚙️ Setting Akun", "settings") in _btns, repr(_btns))
check("R4 beranda: Pre-Order sudah pindah ke menu Order",
      not any(cb_ == "preorder_list" for _, cb_ in _btns), repr(_btns))

# ---------- 2. Pre-Order kondisional ----------
install_stubs(_cat(s1=9))
_kb = b.main_menu_keyboard(NEW, products=[dict(p) for p in catalog_now])
_btns = flat(_kb)
check("R5 Pre-Order tidak di beranda walau Regular 1 Hari stok 9",
      ("⏳ Pre-Order", "preorder_list") not in _btns, repr(_btns))
_rows = [[(btn.get("text"), btn.get("callback_data"), btn.get("style"))
          for btn in row] for row in _kb["inline_keyboard"]]
check("R6 di bawah Beli sekarang Saldo Saya berdampingan Info",
      _rows[1] == [("💰 Saldo Saya", "saldo", "primary"), ("◈ Info", "info", "primary")],
      repr(_rows))
install_stubs(_cat(s3=0))
_kb = b.main_menu_keyboard(NEW, products=[dict(p) for p in catalog_now])
check("R7 Pre-Order tidak di beranda walau Regular 3 Hari stok 0",
      ("⏳ Pre-Order", "preorder_list") not in flat(_kb))
install_stubs(_cat(s1=9))
paused_now.add("regular_1d")
_kb = b.main_menu_keyboard(NEW, products=[dict(p) for p in catalog_now])
check("R8 Pre-Order tetap tidak di beranda walau yang habis dijeda",
      ("⏳ Pre-Order", "preorder_list") not in flat(_kb))
install_stubs(_cat())
_kb = b.main_menu_keyboard(NEW)
check("R9 tanpa katalog, beranda tetap 5 tombol",
      [cb_ for _, cb_ in flat(_kb) if cb_] == ["order", "saldo", "info",
                                               "settings", "giveaway"])

# ---------- 3. sambutan: harga ringkas ke bawah ----------
install_stubs(_cat())
reset_tier()
text = b.welcome_text(NEW, "newuser", [dict(p) for p in catalog_now])
_gxp_today = b.rp(b.gxp_sell_price(chat_id=NEW))
check("R10 sambutan: harga ringkas ke bawah (Regular mulai Rp240, Hotmail Rp1.270, GSuite Special hari ini)",
      "◈ Regular mulai <b>Rp240</b>/akun" in text
      and "◈ Hotmail <b>Rp1.270</b>/akun" in text
      and "◈ 💳 GSuite Special <b>%s</b>/akun" % _gxp_today in text,
      text[-400:])
check("R11 sambutan: TIDAK ada lagi daftar harga 5 baris",
      "◈ Regular 1 Hari: <b>Rp240</b>" not in text
      and "◈ Regular 3 Hari:" not in text
      and "◈ Regular 7 Hari:" not in text
      and "◈ Hotmail/Outlook: mulai" not in text
      and "GSuite X Payment GPY:" not in text, text[-400:])
check("R12 sambutan: stok tetap tampil + header Harga tetap ada + <= 1024 karakter",
      "◈ Regular 1 HARI:" in text and "<blockquote>✦ Harga ❞</blockquote>" in text
      and len(text) <= 1024, "len=%d" % len(text))
check("R13 sambutan: tetap ringkas (<= 22 baris, +Gacha 22 Des 2026) dan tanpa channel",
      len(text.splitlines()) <= 22 and "Channel" not in text
      and "bahangarapan_channel" not in text, "lines=%d" % len(text.splitlines()))
check("R13b statistik ringkas di beranda bawah Harga, tanpa uptime/hotmail",
      "<blockquote>✦ Statistik ❞</blockquote>" in text
      and text.find("✦ Statistik") > text.find("✦ Harga")
      and "akun dibuat" in text and "Uptime" not in text
      and "hotmail terjual" not in text, text[-400:])

# ---------- 4. harga lengkap di layar Order ----------
reset_tier()
lines = b.order_price_lines(NEW)
joined = "\n".join(lines)
check("R14 Order: harga lengkap 240/560 hemat 22%/880 hemat 48%/1270",
      "◈ Regular 1 Hari: <b>Rp240</b>" in joined
      and "◈ Regular 3 Hari: <b>Rp560</b> <b><i>(hemat 22%)</i></b>" in joined
      and "◈ Regular 7 Hari: <b>Rp880</b> <b><i>(hemat 48%)</i></b>" in joined
      and "◈ Hotmail/Outlook: mulai <b>Rp1.270</b>" in joined, joined)
check("R15 Order tier baru: baris harga GXP ada di daftar Order",
      "GSuite Special (Support Payment)" in joined and _gxp_today in joined, joined)
lines = b.order_price_lines(OLD)
joined = "\n".join(lines)
_gxp_old = b.rp(b.gxp_sell_price(chat_id=OLD))
check("R16 pengguna lama: harga FLAT sama 240/560/880/1270, GXP " + _gxp_old,
      "◈ Regular 1 Hari: <b>Rp240</b>" in joined
      and "◈ Regular 3 Hari: <b>Rp560</b> <b><i>(hemat 22%)</i></b>" in joined
      and "◈ Regular 7 Hari: <b>Rp880</b> <b><i>(hemat 48%)</i></b>" in joined
      and "◈ Hotmail/Outlook: mulai <b>Rp1.270</b>" in joined
      and _gxp_old in joined, joined)
reset_tier()

# ---------- 5. layar Order tampil + banner ----------
install_stubs(_cat())
b.show_order_menu(NEW)
check("R17 layar Order (teks): judul + harga lengkap + GXP tetap bisa dipilih",
      edits[-1][1].startswith("◈ Order")
      and "◈ Regular 1 Hari: <b>Rp240</b>" in edits[-1][1]
      and "GSuite Special (Support Payment)" in edits[-1][1]
      and ("◈ 💳 GSUITE SPECIAL (SUPPORT PAYMENT)", "order_gxp") in flat(edits[-1][2]),
      edits[-1][1][:300])

photo_calls = []
_deleted = []
_real_send_photo = b.send_photo_cached
b.send_photo_cached = lambda cid, path, caption=None, reply_markup=None, **kw: (
    photo_calls.append((cid, os.path.basename(path), caption,
                        kw.get("message_effect_id"))) or {"ok": True})
b.delete_message = lambda cid, mid: _deleted.append(mid) or {"ok": True}
b.show_order_menu_with_banner(NEW, message={"message_id": 55})
check("R18 layar Order (banner): foto + caption harga lengkap + efek confetti",
      len(photo_calls) == 1 and photo_calls[0][1] == "order_banner.jpg"
      and photo_calls[0][2].startswith("◈ Order")
      and "◈ Regular 1 Hari: <b>Rp240</b>" in (photo_calls[0][2] or "")
      and "GSuite Special (Support Payment)" in (photo_calls[0][2] or "")
      and photo_calls[0][3] == "5046509860389126442", repr(photo_calls))
b.send_photo_cached = _real_send_photo

# ---------- 6. menu Akun Saya ----------
install_stubs(_cat())
edits.clear()
b.show_account(NEW)
check("R19 Akun Saya: judul + 3 item (History, Testimoni, Refresh Stok); Settings sudah pindah ke beranda",
      "👤 Akun Saya" in edits[-1][1]
      and flat(edits[-1][2]) == [("◈ History", "riwayat"),
                                 ("⭐ Testimoni", "testimoni"),
                                 ("↻ Refresh Stok", "stock"),
                                 ("« Kembali", "menu")],
      repr(flat(edits[-1][2])))
edits.clear()
cb("account")
check("R20 callback Akun Saya membuka menu Akun Saya",
      edits and "👤 Akun Saya" in edits[-1][1]
      and ("⭐ Testimoni", "testimoni") in flat(edits[-1][2]),
      repr(edits[-1][1][:200] if edits else edits))

# ---------- 7. anak Akun Saya jalan + kembali ke Akun Saya ----------
edits.clear()
cb("riwayat")
check("R21 History dari Akun Saya: tampil + tombol Kembali ke Akun Saya",
      edits and "Riwayat Pesanan" in edits[-1][1]
      and ("« Kembali", "account") in flat(edits[-1][2]),
      repr(flat(edits[-1][2]) if edits else edits))
edits.clear()
cb("sub:list")
check("R22 Langganan dari beranda: tampil + tombol Kembali ke beranda",
      edits and "Langganan Otomatis" in edits[-1][1]
      and ("« Kembali", "menu") in flat(edits[-1][2]),
      repr(flat(edits[-1][2]) if edits else edits))
edits.clear()
cb("settings")
check("R23 Setting Akun dari beranda: tampil + tombol Kembali ke beranda",
      edits and "Pengaturan Akun" in edits[-1][1]
      and ("« Kembali", "menu") in flat(edits[-1][2]),
      repr(flat(edits[-1][2]) if edits else edits))
edits.clear()
cb("stock")
check("R24 Refresh Stok dari Akun Saya: refresh lalu beranda tampil lagi",
      edits and edits[-1][1].startswith("Halo ")
      and ("⚡ Beli", "order") in flat(edits[-1][2]),
      repr(edits[-1][1][:200] if edits else edits))

# ---------- 8. S&K di dalam Info ----------
install_stubs(_cat())
edits.clear()
b.show_info(NEW, "newuser")
check("R25 Info: ada tombol Syarat & Ketentuan (callback sk)",
      ("📄 Syarat & Ketentuan", "sk") in flat(edits[-1][2]),
      repr(flat(edits[-1][2])))
check("R26 Info: tombol Channel + Profil + Kembali tetap ada",
      any(cb_ == "profil" for _, cb_ in flat(edits[-1][2]))
      and any(cb_ == "menu" for _, cb_ in flat(edits[-1][2]))
      and any((btn.get("url") or "") == "https://t.me/bahangarapan_channel"
              for row in (edits[-1][2] or {}).get("inline_keyboard", [])
              for btn in row))
edits.clear()
b.show_sk(NEW, 1)
check("R27 S&K: halaman 1 tampil + tombol Kembali ke Info",
      edits and "SYARAT & KETENTUAN" in edits[-1][1]
      and ("« Kembali", "info") in flat(edits[-1][2]),
      repr(flat(edits[-1][2]) if edits else edits))
edits.clear()
cb("sk")
check("R28 callback S&K membuka S&K (dari Info)",
      edits and "SYARAT & KETENTUAN" in edits[-1][1],
      repr(edits[-1][1][:200] if edits else edits))
edits.clear()
cb("skpage:2")
check("R29 S&K halaman 2 bisa dibuka + kembali ke Info",
      edits and "Bonus & Kuota" in edits[-1][1]
      and ("« Kembali", "info") in flat(edits[-1][2]))

# ---------- 9. GXP tetap bisa dipesan dari layar Order ----------
install_stubs(_cat())
edits.clear()
cb("order_gxp")
check("R30 GXP dari layar Order: intro Pre-Order tampil + pilih jumlah",
      edits and "💳 GSUITE SPECIAL (SUPPORT PAYMENT)" in edits[-1][1]
      and ("20pcs", "ogq:20") in flat(edits[-1][2]),
      repr(edits[-1][1][:300] if edits else edits))

# ---------- 10. tombol TopNod DIHAPUS ----------
# (Sendy 11 Des 2026 04:07 WIB: jasa TopNod ditutup total, bot
# @topnodreff_bot dimatikan. Tombol tidak ada lagi di beranda; Giveaway
# jadi tombol paling bawah.)
install_stubs(_cat())
_kb = b.main_menu_keyboard(NEW, products=[dict(p) for p in catalog_now])
_rows = _kb["inline_keyboard"]
check("R31 TopNod dihapus: TIDAK ADA tombol TopNod, Giveaway paling bawah",
      not any(btn.get("text") == "🎡 TopNod" for row in _rows for btn in row)
      and not any("topnodreff_bot" in (btn.get("url") or "")
                  for row in _rows for btn in row)
      and _rows[-1] == [{"text": "🎁 Giveaway",
                         "callback_data": "giveaway",
                         "style": "primary"}],
      repr(_rows))
install_stubs(_cat(s1=9))
_kb_po = b.main_menu_keyboard(NEW, products=[dict(p) for p in catalog_now])
check("R32 TopNod dihapus: tetap tidak ada walau Pre-Order muncul",
      not any(btn.get("text") == "🎡 TopNod"
              for row in _kb_po["inline_keyboard"] for btn in row)
      and _kb_po["inline_keyboard"][-1] == [
          {"text": "🎁 Giveaway", "callback_data": "giveaway",
           "style": "primary"}],
      repr(_kb_po["inline_keyboard"]))
_kb2 = b.main_menu_keyboard(NEW)
check("R33 TopNod dihapus: tetap tidak ada walau tanpa katalog",
      not any(btn.get("text") == "🎡 TopNod"
              for row in _kb2["inline_keyboard"] for btn in row)
      and _kb2["inline_keyboard"][-1] == [
          {"text": "🎁 Giveaway", "callback_data": "giveaway",
           "style": "primary"}],
      repr(_kb2))
check("R34 inline_keyboard: tombol URL 4 elemen membawa style",
      b.inline_keyboard([[("X", "https://t.me/x", "url", "danger")]]) ==
      {"inline_keyboard": [[{"text": "X", "url": "https://t.me/x",
                             "style": "danger"}]]})

# ---------- 11. tombol Giveaway paling bawah ----------
# (Sendy 9 Des 2026 19:37 WIB, disetujui: tombol info giveaway
# harian di beranda, biru, callback. Sejak 11 Des 2026 tombol TopNod
# dihapus, jadi Giveaway jadi tombol paling bawah.)
install_stubs(_cat())
_kb = b.main_menu_keyboard(NEW, products=[dict(p) for p in catalog_now])
_rows = _kb["inline_keyboard"]
check("R35 Giveaway: ADA tombol, paling bawah, biru",
      any(btn.get("text") == "🎁 Giveaway" for row in _rows for btn in row)
      and _rows[-1] == [{"text": "🎁 Giveaway",
                         "callback_data": "giveaway",
                         "style": "primary"}],
      repr(_rows))
install_stubs(_cat())
edits.clear()
cb("giveaway")
check("R36 Giveaway diklik: tampil info harian 20:00 + 10 akun + "
      "undian otomatis acak + broadcast bot + channel + tombol Kembali",
      edits and "Giveaway Harian" in edits[-1][1]
      and "20:00 WIB" in edits[-1][1]
      and "10 akun" in edits[-1][1]
      and "kesempatan undian otomatis" in edits[-1][1]
      and "diacak oleh bot" in edits[-1][1]
      and "broadcast di bot" in edits[-1][1]
      and "@bahangarapan_channel" in edits[-1][1]
      and "Syarat dan ketentuan berlaku" in edits[-1][1]
      and ("« Kembali", "menu") in flat(edits[-1][2]),
      repr(edits[-1][1][:300] if edits else edits))
check("R37 teks info Giveaway: tanpa kata 'aku', tanpa em-dash",
      " aku " not in (" " + b.GIVEAWAY_INFO_TEXT + " ")
      and "—" not in b.GIVEAWAY_INFO_TEXT,
      repr(b.GIVEAWAY_INFO_TEXT))

print("---")
print("PASS %d FAIL %d" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
