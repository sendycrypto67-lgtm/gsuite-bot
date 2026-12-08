"""Tests for Testimoni Pembeli (Sendy 7 Des 2026): pembeli kirim
testimoni dari menu utama (maks 300 karakter) -> tersimpan pending ->
admin 581445854 setujui/tolak lewat tombol -> yang disetujui tampil di
layar ⭐ Testimoni (5 terbaru); TIDAK dipost ke channel lagi (Sendy
8 Des 2026 19:12 WIB: channel hanya untuk pengumuman pemenang
giveaway) -> admin bisa hapus dari layar (tombol hapus
hanya terlihat admin).

Mock-based, no RDP, no network, no Telegram, no bot live. Semua file
data yang dibaca kode dipin ke fixture /tmp dan dipulihkan di akhir
(pelajaran insiden price_tier.json 6 Des 2026: pin SEMUA file, bukan
cuma satu). Run: python3 test_testimonials.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

PASS = []
FAIL = []


def check(name, ok, extra=""):
    if ok:
        PASS.append(name)
        print("PASS %s" % name)
    else:
        FAIL.append(name)
        print("FAIL %s %s" % (name, extra))


ADMIN = 999001
USER1 = 111001
USER2 = 111002
USER3 = 111003

TMP = "/tmp/test_testimonials"
TMP_TESTI = TMP + "_testimonials.json"
TMP_STATES = TMP + "_states.json"
TMP_USERS = TMP + "_users.json"
TMP_ORDERS = TMP + "_orders.json"
TMP_PAUSED = TMP + "_paused.json"
TMP_REF = TMP + "_referrals.json"
TMP_KARUHUN = TMP + "_karuhun.json"
TMP_VOTES = TMP + "_votes.json"
TMP_PRICE_TIER = TMP + "_price_tier.json"
TMP_BALANCES = TMP + "_balances.json"
TMP_VOUCHERS = TMP + "_vouchers.json"
TMP_POINTS = TMP + "_points.json"
TMP_SUBS = TMP + "_subscriptions.json"
TMP_CEILING = TMP + "_stock_ceiling.json"
TMP_DOMAIN_CAP = TMP + "_domain_caps.json"
TMP_WATCHLIST = TMP + "_stock_watchlist.json"
TMP_LOG = TMP + "_gsuite_bot.log"
TMP_PREFS = TMP + "_prefs.json"
TMP_STOCK = TMP + "_stock_snapshot.json"

_ORIG = {
    "TESTIMONIALS_FILE": b.TESTIMONIALS_FILE,
    "STATES_FILE": b.STATES_FILE,
    "USERS_FILE": b.USERS_FILE,
    "ORDERS_FILE": b.ORDERS_FILE,
    "PAUSED_FILE": b.PAUSED_FILE,
    "REFERRALS_FILE": b.REFERRALS_FILE,
    "KARUHUN_PROVIDER_FILE": b.KARUHUN_PROVIDER_FILE,
    "VOTES_FILE": b.VOTES_FILE,
    "PRICE_TIER_FILE": b.PRICE_TIER_FILE,
    "USER_BALANCES_FILE": b.USER_BALANCES_FILE,
    "VOUCHERS_FILE": b.VOUCHERS_FILE,
    "POINTS_FILE": b.POINTS_FILE,
    "SUBSCRIPTIONS_FILE": b.SUBSCRIPTIONS_FILE,
    "STOCK_CEILING_FILE": b.STOCK_CEILING_FILE,
    "DOMAIN_CAP_FILE": b.DOMAIN_CAP_FILE,
    "STOCK_WATCHLIST_FILE": b.STOCK_WATCHLIST_FILE,
    "LOG_FILE": b.LOG_FILE,
    "PREFS_FILE": b.PREFS_FILE,
    "STOCK_FILE": b.STOCK_FILE,
    "ADMIN_CHAT_ID": b.ADMIN_CHAT_ID,
}
b.TESTIMONIALS_FILE = TMP_TESTI
b.STATES_FILE = TMP_STATES
b.USERS_FILE = TMP_USERS
b.ORDERS_FILE = TMP_ORDERS
b.PAUSED_FILE = TMP_PAUSED
b.REFERRALS_FILE = TMP_REF
b.KARUHUN_PROVIDER_FILE = TMP_KARUHUN
b.VOTES_FILE = TMP_VOTES
b.PRICE_TIER_FILE = TMP_PRICE_TIER
b.USER_BALANCES_FILE = TMP_BALANCES
b.VOUCHERS_FILE = TMP_VOUCHERS
b.POINTS_FILE = TMP_POINTS
b.SUBSCRIPTIONS_FILE = TMP_SUBS
b.STOCK_CEILING_FILE = TMP_CEILING
b.DOMAIN_CAP_FILE = TMP_DOMAIN_CAP
b.STOCK_WATCHLIST_FILE = TMP_WATCHLIST
b.LOG_FILE = TMP_LOG
b.PREFS_FILE = TMP_PREFS
b.STOCK_FILE = TMP_STOCK
b.ADMIN_CHAT_ID = ADMIN

CATALOG = [
    {"id": "regular_1d", "name": "Regular 1 Hari", "stock": 100,
     "raw_stock": 100, "available": True, "price_per_account": 150},
    {"id": "regular_3d", "name": "Regular 3 Hari", "stock": 100,
     "raw_stock": 100, "available": True, "price_per_account": 350},
    {"id": "regular_7d", "name": "Regular 7 Hari", "stock": 100,
     "raw_stock": 100, "available": True, "price_per_account": 550},
    {"id": "youtube_b_35d", "name": "YouTube B", "stock": 0,
     "raw_stock": 0, "available": True, "price_per_account": 2000},
    {"id": "hotmail", "name": "Hotmail", "stock": 500,
     "raw_stock": 500, "available": True, "price_per_account": 800},
    {"id": "gxp_gpy", "name": "GXP", "stock": 0,
     "raw_stock": 0, "available": True, "price_per_account": 1000},
]

USERS_FIXTURE = {
    str(USER1): {"username": "u1", "first_name": "U1"},
    str(USER2): {"username": "u2", "first_name": "U2"},
    str(USER3): {"username": "u3", "first_name": "U3"},
}

ALL_TMP = (TMP_TESTI, TMP_STATES, TMP_USERS, TMP_ORDERS, TMP_PAUSED,
           TMP_REF, TMP_KARUHUN, TMP_VOTES, TMP_PRICE_TIER, TMP_BALANCES,
           TMP_VOUCHERS, TMP_POINTS, TMP_SUBS, TMP_CEILING, TMP_DOMAIN_CAP,
           TMP_WATCHLIST, TMP_LOG, TMP_PREFS, TMP_STOCK)


def reset_files():
    for p in ALL_TMP:
        if os.path.exists(p):
            os.remove(p)
        if os.path.exists(p + ".bak"):
            os.remove(p + ".bak")
    with open(TMP_USERS, "w", encoding="utf-8") as f:
        json.dump(USERS_FIXTURE, f)
    with open(TMP_ORDERS, "w", encoding="utf-8") as f:
        json.dump([], f)
    with open(TMP_PAUSED, "w", encoding="utf-8") as f:
        json.dump({}, f)
    with open(TMP_REF, "w", encoding="utf-8") as f:
        json.dump({"codes": {}, "user_codes": {}, "referrals": [],
                   "coupons": []}, f)
    with open(TMP_KARUHUN, "w", encoding="utf-8") as f:
        json.dump({}, f)
    with open(TMP_BALANCES, "w", encoding="utf-8") as f:
        json.dump({}, f)
    with open(TMP_VOUCHERS, "w", encoding="utf-8") as f:
        json.dump({"vouchers": []}, f)
    with open(TMP_POINTS, "w", encoding="utf-8") as f:
        json.dump({}, f)
    with open(TMP_SUBS, "w", encoding="utf-8") as f:
        json.dump({"subscriptions": []}, f)
    with open(TMP_CEILING, "w", encoding="utf-8") as f:
        json.dump({}, f)
    with open(TMP_DOMAIN_CAP, "w", encoding="utf-8") as f:
        json.dump({}, f)
    with open(TMP_WATCHLIST, "w", encoding="utf-8") as f:
        json.dump({}, f)
    with open(TMP_PREFS, "w", encoding="utf-8") as f:
        json.dump({}, f)
    with open(TMP_PRICE_TIER, "w", encoding="utf-8") as f:
        json.dump({}, f)
    with open(TMP_STOCK, "w", encoding="utf-8") as f:
        json.dump({"products": []}, f)


# ---------- stubs ----------
sent = []
tg_calls = []
channel_posts = []


def fake_send_message(cid, text, reply_markup=None, parse_mode=None):
    sent.append((cid, text, reply_markup))
    return {"ok": True}


def fake_tg_call(method, params=None, timeout=30):
    tg_calls.append((method, params or {}))
    return {"ok": True}


def fake_post_to_channel(text):
    channel_posts.append(text)
    return {"ok": True}


def install_stubs():
    sent.clear()
    tg_calls.clear()
    channel_posts.clear()
    b.send_message = fake_send_message
    b.tg_call = fake_tg_call
    b.track_user = lambda *a, **k: None
    b.log = lambda *a, **k: None
    b.mm_get_account = lambda: {"ok": True, "json": {"data": {
        "balance": 100000, "status": "active", "reseller_id": "R1"}}}
    b.get_products = lambda force=False: [dict(p) for p in CATALOG]
    if hasattr(b, "post_to_channel"):
        delattr(b, "post_to_channel")


def last_sent(cid):
    for c, t, kb in reversed(sent):
        if c == cid:
            return t, kb
    return None, None


def kb_texts(kb):
    out = []
    for row in (kb or {}).get("inline_keyboard") or []:
        for btn in row:
            out.append((btn.get("text"), btn.get("callback_data")))
    return out


def last_edit_text():
    for m, p in reversed(tg_calls):
        if m == "editMessageText":
            return p.get("text"), p.get("reply_markup")
    return None, None


def admin_msg(text):
    return {"chat": {"id": ADMIN},
            "from": {"id": ADMIN, "username": "admin",
                     "first_name": "Admin"},
            "text": text}


def user_msg(cid, text):
    return {"chat": {"id": cid},
            "from": {"id": cid, "username": "u%d" % cid,
                     "first_name": "U"},
            "text": text}


def admin_query(data, mid=10):
    return {"id": "q-admin-%s" % data, "data": data,
            "from": {"id": ADMIN, "username": "admin"},
            "message": {"message_id": mid, "chat": {"id": ADMIN}}}


def user_query(cid, data, mid=77):
    return {"id": "q-%s-%s" % (cid, data), "data": data,
            "from": {"id": cid, "username": "u"},
            "message": {"message_id": mid, "chat": {"id": cid}}}


def submit_and_get_id(cid, text):
    """Alur kirim lengkap sampai pending; balik id testimoni."""
    b.handle_callback(user_query(cid, "testi:new"))
    sent.clear()
    b.handle_message(user_msg(cid, text))
    items = b._load_testimonials().get("items") or []
    return items[-1].get("id") if items else None


def approve_id(tid):
    b.handle_callback(admin_query("testi:approve:%s" % tid))


# ================= A. tombol di Akun Saya =================
reset_files()
install_stubs()
b.handle_callback(user_query(USER1, "account"))
_t, _kb = last_edit_text()
_btns = kb_texts(_kb)
check("A1 menu Akun Saya ada tombol ⭐ Testimoni (callback testimoni), bukan di beranda",
      _t is not None and "👤 Akun Saya" in _t
      and any(txt == "⭐ Testimoni" and cb == "testimoni" for txt, cb in _btns),
      "got %r %r" % (_t, _btns))
_kb = b.main_menu_keyboard(USER1)
_btns = kb_texts(_kb)
check("A1b beranda TIDAK lagi ada tombol Testimoni",
      not any(cb == "testimoni" for _, cb in _btns),
      "got %r" % (_btns,))
check("A2 tombol Ajak Teman tetap ada dan tidak berubah",
      any(txt == "🎁 Ajak Teman" and cb == "referral" for txt, cb in _btns))

# ================= B. layar testimoni kosong =================
reset_files()
install_stubs()
tg_calls.clear()
b.handle_callback(user_query(USER1, "testimoni"))
_t, _kb = last_edit_text()
_btns = kb_texts(_kb)
check("B1 layar kosong: judul + belum ada testimoni + tombol Tulis + Kembali ke Akun Saya",
      _t is not None and "⭐ Testimoni Pembeli" in _t
      and "Belum ada testimoni" in _t
      and any(txt == "✏️ Tulis Testimoni" and cb == "testi:new"
              for txt, cb in _btns)
      and any(txt == "« Kembali" and cb == "account" for txt, cb in _btns),
      "got %r %r" % (_t, _btns))
check("B2 non-admin tidak melihat tombol hapus di layar kosong",
      not any("Hapus" in (txt or "") for txt, _ in _btns))
tg_calls.clear()
b.handle_callback(admin_query("testimoni"))
_t, _kb = last_edit_text()
_btns = kb_texts(_kb)
check("B3 admin di layar kosong juga tidak ada tombol hapus (belum ada item)",
      not any("Hapus" in (txt or "") for txt, _ in _btns))

# ================= C. alur kirim + batas 300 =================
reset_files()
install_stubs()
sent.clear()
b.handle_callback(user_query(USER1, "testi:new"))
check("C1 ketuk Tulis Testimoni: minta ketik, sebut maks 300, state testi_text",
      any(cid == USER1 and "maksimal 300 karakter" in t
          for cid, t, _ in sent)
      and b.get_state(USER1).get("input") == "testi_text")
sent.clear()
b.handle_message(user_msg(USER1, "x" * 301))
check("C2 301 karakter ditolak (minta persingkat), tidak tersimpan, state tetap",
      any(cid == USER1 and "terlalu panjang" in t and "Persingkat" in t
          for cid, t, _ in sent)
      and b._load_testimonials().get("items") == []
      and b.get_state(USER1).get("input") == "testi_text",
      "sent=%r" % (sent,))
sent.clear()
_tid = submit_and_get_id(USER1, "y" * 300)
_items = b._load_testimonials().get("items") or []
check("C3 300 karakter diterima: 1 pending, teks utuh, state bersih",
      len(_items) == 1 and _items[0].get("status") == "pending"
      and _items[0].get("text") == "y" * 300
      and _items[0].get("user_id") == USER1
      and _items[0].get("username") == "u111001"
      and b.get_state(USER1) == {},
      "items=%r state=%r" % (_items, b.get_state(USER1)))
check("C4 pembeli dikabari terkirim + menunggu persetujuan admin",
      any(cid == USER1 and "menunggu persetujuan admin" in t
          for cid, t, _ in sent))
_t, _kb = last_sent(ADMIN)
_btns = kb_texts(_kb)
check("C5 admin terima pesan berisi teks + tombol Terbitkan / Tolak",
      _t is not None and "Testimoni Baru" in _t and "y" * 300 in _t
      and any(txt == "✅ Terbitkan" and cb == "testi:approve:%s" % _tid
              for txt, cb in _btns)
      and any(txt == "❌ Tolak" and cb == "testi:reject:%s" % _tid
              for txt, cb in _btns),
      "got %r %r" % (_t, _btns))

# ================= D. setuju -> tampil + channel =================
reset_files()
install_stubs()
_tid = submit_and_get_id(USER1, "Akun langsung aktif, harga bersahabat.")
sent.clear()
channel_posts.clear()
# helper post_to_channel BELUM ada di modul -> NameError dilewati diam-diam
check("D0 helper post_to_channel memang belum ada di salinan ini",
      not hasattr(b, "post_to_channel"))
approve_id(_tid)
_items = b._load_testimonials().get("items") or []
check("D1 admin setujui: status published + admin dikabari terbit",
      len(_items) == 1 and _items[0].get("status") == "published"
      and _items[0].get("published_at")
      and any(cid == ADMIN and "diterbitkan" in t for cid, t, _ in sent),
      "items=%r sent=%r" % (_items, sent))
check("D2 tanpa helper channel, approve tetap jalan (NameError dilewati)",
      channel_posts == [])
tg_calls.clear()
b.handle_callback(user_query(USER2, "testimoni"))
_t, _kb = last_edit_text()
check("D3 testimoni terbit tampil di layar pengguna lain, username disensor",
      _t is not None and "Akun langsung aktif, harga bersahabat." in _t
      and "@u1***1" in _t and "@u111001" not in _t,
      "got %r" % (_t,))
# helper channel dipasang pun testimoni TIDAK dipost ke channel lagi
# (Sendy 8 Des 2026 19:12 WIB: channel hanya untuk pengumuman
# pemenang giveaway). Approve tetap jalan, tampil di layar saja.
reset_files()
install_stubs()
b.post_to_channel = fake_post_to_channel
_tid2 = submit_and_get_id(USER2, "Pelayanan cepat, akun langsung bisa dipakai.")
channel_posts.clear()
approve_id(_tid2)
check("D4 helper channel ada: testimoni TIDAK dipost ke channel lagi",
      channel_posts == [],
      "posts=%r" % (channel_posts,))
# approve dua kali -> ditolak, status tetap published
sent.clear()
approve_id(_tid2)
check("D5 approve kedua kalinya ditolak (sudah diproses), status tetap published",
      any(cid == ADMIN and "sudah diproses" in t for cid, t, _ in sent)
      and b._load_testimonials()["items"][0].get("status") == "published")

# ================= E. tolak -> tidak tampil =================
reset_files()
install_stubs()
_tid = submit_and_get_id(USER1, "Testimoni yang bakal ditolak admin.")
sent.clear()
b.handle_callback(admin_query("testi:reject:%s" % _tid))
_items = b._load_testimonials().get("items") or []
check("E1 admin tolak: status rejected + admin dikabari",
      len(_items) == 1 and _items[0].get("status") == "rejected"
      and any(cid == ADMIN and "ditolak" in t for cid, t, _ in sent))
tg_calls.clear()
b.handle_callback(user_query(USER2, "testimoni"))
_t, _kb = last_edit_text()
check("E2 testimoni yang ditolak tidak tampil di layar",
      _t is not None and "Testimoni yang bakal ditolak" not in _t)
sent.clear()
b.handle_callback(admin_query("testi:reject:%s" % _tid))
check("E3 tolak kedua kalinya ditolak (sudah diproses)",
      any(cid == ADMIN and "sudah diproses" in t for cid, t, _ in sent))

# ================= F. hanya admin bisa setujui/tolak/hapus =================
reset_files()
install_stubs()
_tid = submit_and_get_id(USER1, "Testimoni pending untuk uji admin-only.")
sent.clear()
b.handle_callback(user_query(USER2, "testi:approve:%s" % _tid))
check("F1 non-admin tekan Terbitkan ditolak, testimoni tetap pending",
      any(cid == USER2 and "Hanya admin" in t for cid, t, _ in sent)
      and b._load_testimonials()["items"][0].get("status") == "pending")
sent.clear()
b.handle_callback(user_query(USER2, "testi:reject:%s" % _tid))
check("F2 non-admin tekan Tolak ditolak, testimoni tetap pending",
      any(cid == USER2 and "Hanya admin" in t for cid, t, _ in sent)
      and b._load_testimonials()["items"][0].get("status") == "pending")
approve_id(_tid)
sent.clear()
b.handle_callback(user_query(USER2, "testi:del:%s" % _tid))
check("F3 non-admin tekan Hapus ditolak, testimoni tetap terbit",
      any(cid == USER2 and "Hanya admin" in t for cid, t, _ in sent)
      and len(b._load_testimonials().get("items") or []) == 1
      and b._load_testimonials()["items"][0].get("status") == "published")
tg_calls.clear()
b.handle_callback(user_query(USER2, "testimoni"))
_t, _kb = last_edit_text()
check("F4 non-admin tidak melihat tombol hapus di layar berisi testimoni",
      not any("Hapus" in (txt or "") for txt, _ in kb_texts(_kb)))
tg_calls.clear()
b.handle_callback(admin_query("testimoni"))
_t, _kb = last_edit_text()
_btns = kb_texts(_kb)
check("F5 admin melihat tombol hapus untuk testimoni terbit",
      any(txt == "🗑 Hapus testimoni 1" and cb == "testi:del:%s" % _tid
          for txt, cb in _btns),
      "got %r" % (_btns,))

# ================= G. hapus oleh admin =================
reset_files()
install_stubs()
_tid1 = submit_and_get_id(USER1, "Testimoni pertama yang akan dihapus.")
approve_id(_tid1)
_tid2 = submit_and_get_id(USER2, "Testimoni kedua yang tetap tampil.")
approve_id(_tid2)
sent.clear()
tg_calls.clear()
b.handle_callback(admin_query("testi:del:%s" % _tid1))
_items = b._load_testimonials().get("items") or []
check("G1 admin hapus: entri hilang, yang lain tetap ada",
      len(_items) == 1 and _items[0].get("id") == _tid2
      and any(cid == ADMIN and "dihapus dari layar" in t
              for cid, t, _ in sent),
      "items=%r" % (_items,))
_t, _kb = last_edit_text()
check("G2 layar testimoni ditampilkan ulang tanpa yang dihapus",
      _t is not None and "Testimoni pertama yang akan dihapus" not in _t
      and "Testimoni kedua yang tetap tampil" in _t,
      "got %r" % (_t,))
sent.clear()
b.handle_callback(admin_query("testi:del:%s" % _tid1))
check("G3 hapus testimoni yang sudah tidak ada diberitahu",
      any(cid == ADMIN and "tidak ditemukan" in t for cid, t, _ in sent))
# hapus testimoni pending ditolak (hanya yang terbit bisa dihapus)
_tid3 = submit_and_get_id(USER3, "Testimoni pending, belum terbit.")
sent.clear()
b.handle_callback(admin_query("testi:del:%s" % _tid3))
check("G4 hapus testimoni pending ditolak, entri tetap pending",
      any(cid == ADMIN and "Hanya testimoni yang sudah terbit" in t
          for cid, t, _ in sent)
      and b._testi_find(_tid3).get("status") == "pending")

# ================= H. layar hanya 5 terbaru =================
reset_files()
install_stubs()
_ids = []
for i in range(6):
    _tid = submit_and_get_id(USER1, "Testimoni nomor %s" % (i + 1))
    approve_id(_tid)
    _ids.append(_tid)
tg_calls.clear()
b.handle_callback(user_query(USER2, "testimoni"))
_t, _kb = last_edit_text()
check("H1 layar tampil 5 terbaru: nomor 2-6 ada, nomor 1 tidak ada",
      _t is not None
      and all("Testimoni nomor %s" % n in _t for n in (2, 3, 4, 5, 6))
      and "Testimoni nomor 1" not in _t,
      "got %r" % (_t,))
check("H2 keenam testimoni tetap tersimpan (hanya tampilan dibatasi 5)",
      len(b._load_testimonials().get("items") or []) == 6)

# ================= J. username disensor di layar publik =================
# Sendy, 8 Des 2026: username jangan tampil utuh di layar testimoni,
# pakai sensor supaya data pengguna tidak bocor. Username utuh tetap
# tersimpan di file dan tetap terlihat di notif admin (C5 tidak berubah).
check("J1 mask panjang: sendycrypto -> se***o",
      b._mask_username("sendycrypto") == "se***o")
check("J2 mask pendek 3 huruf: abc -> a***",
      b._mask_username("abc") == "a***")
check("J3 mask 2 huruf: u1 -> u***",
      b._mask_username("u1") == "u***")
check("J4 mask kosong -> string kosong",
      b._mask_username("") == "" and b._mask_username(None) == "")
reset_files()
install_stubs()
_tid = submit_and_get_id(USER1, "Testimoni sensor, cek layar.")
approve_id(_tid)
tg_calls.clear()
b.handle_callback(user_query(USER2, "testimoni"))
_t, _kb = last_edit_text()
check("J5 layar publik: sensor tampil, username utuh tidak bocor",
      _t is not None and "@u1***1" in _t and "u111001" not in _t,
      "got %r" % (_t,))

# ================= I. file lain tidak berubah =================
reset_files()
install_stubs()
submit_and_get_id(USER1, "Cek file lain tidak ikut berubah.")
check("I1 users.json/orders.json tidak berubah oleh alur testimoni",
      b._load_json(TMP_USERS, {}) == USERS_FIXTURE
      and b._load_json(TMP_ORDERS, []) == [])

# restore module-level file paths + admin id
for _k, _v in _ORIG.items():
    setattr(b, _k, _v)
if hasattr(b, "post_to_channel"):
    delattr(b, "post_to_channel")
reset_files()

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
