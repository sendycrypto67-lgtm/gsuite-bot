"""Tests for Channel Telegram toko (Sendy 7 Des 2026):
channel @bahangarapan_channel, id -1005769320316. Dibedakan dari bot
(Sendy 14:23 + 14:25 WIB): nama "📢 BELI GSUITE PREMIUM CHANNEL", foto
channel_avatar.png (versi polesan foto bot: lingkaran biru + pesawat
kertas putih, latar navy gelap, tulisan putih, ring emas, subtext
"CHANNEL" emas), deskripsi baru. Bot admin dengan
can_change_info=True; nama + foto + deskripsi sudah dipasang manual
via Bot API, plus pesan sambutan sudah dipost dan dipin.

- get_channel_id(): default -1005769320316 kalau prefs.json belum punya
  kunci channel_id; nilai tersimpan selalu menang.
- Alur /admin -> 📢 Set Channel: verifikasi getChat (tanpa pesan tes),
  simpan channel_id, OTOMATIS atur nama (setChatTitle) + foto dari
  channel_avatar.png (setChatPhoto) + deskripsi (setChatDescription).
  Idempotent: dijalankan lagi ke channel yang sama tetap pasang
  nama+foto+deskripsi yang sama sekali lagi.
- Gagal setChatTitle/setChatPhoto/setChatDescription -> admin diberitahu
  jelas soal hak "Change channel info"; channel_id TETAP tersimpan.
- post_to_channel(): promo mingguan + broadcast stok ready kirim teks
  yang sama persis ke channel, sekali per event.

Mock-based, no RDP, no network, no Telegram, no bot live. Semua file
data yang dibaca kode dipin ke fixture /tmp dan dipulihkan di akhir
(pelajaran insiden price_tier.json 6 Des 2026: pin SEMUA file, bukan
cuma satu). Run: python3 test_channel.py
"""
import json
import os
import sys
import urllib.request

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
BLOCKED = 111003
USER3 = 111004

CHANNEL_ID = -1005769320316
CHANNEL_USERNAME = "@bahangarapan_channel"
CHANNEL_TITLE = "📢 BELI GSUITE PREMIUM CHANNEL"
BOT_ID = 777000111

TMP = "/tmp/test_channel"
TMP_AVATAR = TMP + "_avatar.png"
TMP_PREFS = TMP + "_prefs.json"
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
TMP_WATCHLIST = TMP + "_watchlist.json"
TMP_LOG = TMP + "_bot.log"
TMP_STOCK = TMP + "_stock_snapshot.json"

_ORIG = {
    "PRICE_TIER_FILE": b.PRICE_TIER_FILE,
    "USER_BALANCES_FILE": b.USER_BALANCES_FILE,
    "ORDERS_FILE": b.ORDERS_FILE,
    "VOUCHERS_FILE": b.VOUCHERS_FILE,
    "POINTS_FILE": b.POINTS_FILE,
    "REFERRALS_FILE": b.REFERRALS_FILE,
    "SUBSCRIPTIONS_FILE": b.SUBSCRIPTIONS_FILE,
    "STOCK_CEILING_FILE": b.STOCK_CEILING_FILE,
    "DOMAIN_CAP_FILE": b.DOMAIN_CAP_FILE,
    "STOCK_WATCHLIST_FILE": b.STOCK_WATCHLIST_FILE,
    "LOG_FILE": b.LOG_FILE,
    "PREFS_FILE": b.PREFS_FILE,
    "STATES_FILE": b.STATES_FILE,
    "USERS_FILE": b.USERS_FILE,
    "STOCK_FILE": b.STOCK_FILE,
    "VOTES_FILE": b.VOTES_FILE,
    "PAUSED_FILE": b.PAUSED_FILE,
    "KARUHUN_PROVIDER_FILE": b.KARUHUN_PROVIDER_FILE,
    "CHANNEL_AVATAR_FILE": b.CHANNEL_AVATAR_FILE,
    "ADMIN_CHAT_ID": b.ADMIN_CHAT_ID,
}
b.PRICE_TIER_FILE = TMP_PRICE_TIER
b.USER_BALANCES_FILE = TMP_BALANCES
b.ORDERS_FILE = TMP_ORDERS
b.VOUCHERS_FILE = TMP_VOUCHERS
b.POINTS_FILE = TMP_POINTS
b.REFERRALS_FILE = TMP_REF
b.SUBSCRIPTIONS_FILE = TMP_SUBS
b.STOCK_CEILING_FILE = TMP_CEILING
b.DOMAIN_CAP_FILE = TMP_DOMAIN_CAP
b.STOCK_WATCHLIST_FILE = TMP_WATCHLIST
b.LOG_FILE = TMP_LOG
b.PREFS_FILE = TMP_PREFS
b.STATES_FILE = TMP_STATES
b.USERS_FILE = TMP_USERS
b.STOCK_FILE = TMP_STOCK
b.VOTES_FILE = TMP_VOTES
b.PAUSED_FILE = TMP_PAUSED
b.KARUHUN_PROVIDER_FILE = TMP_KARUHUN
b.CHANNEL_AVATAR_FILE = TMP_AVATAR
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
    str(BLOCKED): {"username": "blokir", "first_name": "Blokir"},
    str(USER3): {"username": "u3", "first_name": "U3"},
}

PREFS_FIXTURE = {
    "1053381039": {"workspace": "regular_1d", "domain": "otomatis",
                   "password": "", "tipe": "otomatis"},
}

FLAGS = {"photo": False, "desc": False, "title": False}


def reset_files():
    for p in (TMP_PREFS, TMP_STATES, TMP_USERS, TMP_ORDERS, TMP_PAUSED,
              TMP_REF, TMP_KARUHUN, TMP_VOTES, TMP_PRICE_TIER,
              TMP_BALANCES, TMP_VOUCHERS, TMP_POINTS, TMP_SUBS,
              TMP_CEILING, TMP_DOMAIN_CAP, TMP_WATCHLIST, TMP_LOG,
              TMP_STOCK, TMP_AVATAR,
              TMP_PREFS + ".bak", TMP_STATES + ".bak",
              TMP_USERS + ".bak", TMP_ORDERS + ".bak"):
        if os.path.exists(p):
            os.remove(p)
    _w(TMP_PREFS, PREFS_FIXTURE)
    _w(TMP_STATES, {})
    _w(TMP_USERS, USERS_FIXTURE)
    _w(TMP_ORDERS, [])
    _w(TMP_PAUSED, {})
    _w(TMP_REF, {"codes": {}, "user_codes": {}, "referrals": [],
                 "coupons": []})
    _w(TMP_KARUHUN, {})
    _w(TMP_VOTES, {"polls": []})
    _w(TMP_PRICE_TIER, {})
    _w(TMP_BALANCES, {})
    _w(TMP_VOUCHERS, {})
    _w(TMP_POINTS, {})
    _w(TMP_SUBS, {})
    _w(TMP_CEILING, {})
    _w(TMP_DOMAIN_CAP, {})
    _w(TMP_WATCHLIST, {})
    _w(TMP_STOCK, {})
    with open(TMP_AVATAR, "wb") as f:
        f.write(b"FAKEPNG")
    FLAGS["photo"] = False
    FLAGS["desc"] = False
    FLAGS["title"] = False


def _w(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)


# ---------- stubs ----------
sent = []
tg_calls = []
multipart_calls = []
urlopen_calls = []


def fake_send_message(cid, text, reply_markup=None, parse_mode=None):
    sent.append((cid, text, reply_markup))
    if cid == BLOCKED:
        return {"ok": False, "error_code": 403,
                "description": "Forbidden: bot was blocked by the user"}
    return {"ok": True}


def fake_tg_call(method, params=None, timeout=30):
    tg_calls.append((method, params or {}))
    if method == "getChat":
        if (params or {}).get("chat_id") == "@tidakada":
            return {"ok": False, "error_code": 400,
                    "description": "Bad Request: chat not found"}
        return {"ok": True, "result": {
            "id": CHANNEL_ID, "title": CHANNEL_TITLE,
            "username": "bahangarapan_channel", "type": "channel"}}
    if method == "getMe":
        return {"ok": True, "result": {"id": BOT_ID,
                                        "username": "Bahangarapan_bot"}}
    if method == "getUserProfilePhotos":
        return {"ok": True, "result": {
            "total_count": 1,
            "photos": [[{"file_id": "small"},
                        {"file_id": "big123"}]]}}
    if method == "getFile":
        return {"ok": True, "result": {"file_id": "big123",
                                        "file_path": "photos/file_1.jpg"}}
    if method == "setChatTitle":
        if FLAGS["title"]:
            return {"ok": False, "error_code": 400,
                    "description": "Bad Request: not enough rights to "
                    "change chat title"}
        return {"ok": True}
    if method == "setChatDescription":
        if FLAGS["desc"]:
            return {"ok": False, "error_code": 400,
                    "description": "Bad Request: not enough rights to "
                    "change chat description"}
        return {"ok": True}
    return {"ok": True}


def fake_send_multipart(method, chat_id, field, filename, data_bytes,
                        ctype, caption=None, reply_markup=None,
                        parse_mode=None, message_effect_id=None):
    multipart_calls.append((method, chat_id, field, filename, data_bytes,
                            ctype))
    if method == "setChatPhoto" and FLAGS["photo"]:
        return {"ok": False, "error_code": 400,
                "description": "Bad Request: not enough rights to "
                "change chat photo"}
    return {"ok": True}


class _FakeResp(object):
    def __init__(self, data):
        self._data = data

    def read(self):
        return self._data

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def fake_urlopen(req, timeout=30):
    # URL mengandung token bot; simpan hanya untuk cek pola, jangan
    # pernah dicetak.
    url = req.full_url if hasattr(req, "full_url") else str(req)
    urlopen_calls.append(url)
    return _FakeResp(b"FAKEJPEG")


_ORIG_URLOPEN = urllib.request.urlopen


def install_stubs():
    sent.clear()
    tg_calls.clear()
    multipart_calls.clear()
    urlopen_calls.clear()
    b.send_message = fake_send_message
    b.tg_call = fake_tg_call
    b._send_multipart = fake_send_multipart
    urllib.request.urlopen = fake_urlopen
    b.track_user = lambda *a, **k: None
    b.log = lambda *a, **k: None
    b.mm_get_account = lambda: {"ok": True, "json": {"data": {
        "balance": 100000, "status": "active", "reseller_id": "R1"}}}
    b.get_products = lambda force=False: [dict(p) for p in CATALOG]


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


def tg_methods(name):
    return [p for m, p in tg_calls if m == name]


def set_channel_flow():
    """Alur admin lengkap sampai selesai: tombol + ketik username."""
    b.handle_callback(admin_query("channel:set"))
    b.handle_message(admin_msg(CHANNEL_USERNAME))


# ================= A. default channel_id =================
reset_files()
install_stubs()
check("A1 prefs tanpa channel_id -> default -1005769320316",
      b.get_channel_id() == CHANNEL_ID,
      "got %r" % (b.get_channel_id(),))
check("A2 konstanta DEFAULT_CHANNEL_ID == -1005769320316",
      b.DEFAULT_CHANNEL_ID == -1005769320316)
_w(TMP_PREFS, dict(PREFS_FIXTURE, channel_id="-100111222333"))
check("A3 channel_id tersimpan (string) menang atas default",
      b.get_channel_id() == "-100111222333")
_w(TMP_PREFS, dict(PREFS_FIXTURE, channel_id=-100444555666))
check("A4 channel_id tersimpan (int) menang atas default",
      b.get_channel_id() == -100444555666)
reset_files()
install_stubs()
tg_calls.clear()
res = b.post_to_channel("halo channel")
_ch = tg_methods("sendMessage")
check("A5 post_to_channel tanpa kunci tersimpan -> kirim sekali ke default",
      res.get("ok") is True and len(_ch) == 1
      and _ch[0].get("chat_id") == CHANNEL_ID
      and _ch[0].get("text") == "halo channel",
      "calls=%r" % (tg_calls,))
tg_calls.clear()
_w(TMP_PREFS, dict(PREFS_FIXTURE, channel_id=-100444555666))
res = b.post_to_channel("halo channel lain")
_ch = tg_methods("sendMessage")
check("A6 post_to_channel pakai channel_id tersimpan, bukan default",
      res.get("ok") is True and len(_ch) == 1
      and _ch[0].get("chat_id") == -100444555666)
reset_files()
install_stubs()
b.set_channel_id(CHANNEL_ID)
_prefs = b.load_prefs()
check("A7 channel_id tersimpan sebagai kunci TOP-LEVEL prefs.json",
      _prefs.get("channel_id") == CHANNEL_ID
      and "channel_id" not in b.get_prefs(USER1)
      and _prefs.get("1053381039", {}).get("workspace") == "regular_1d",
      "prefs=%r" % (_prefs,))
check("A8 deskripsi channel = teks persis yang diminta Sendy",
      b.CHANNEL_DESCRIPTION == (
          "Channel info resmi BELI GSUITE PREMIUM — tempat pengumuman promo, "
          "stok ready, giveaway, dan testimoni. Ini bukan bot order. Order "
          "akun tetap lewat @Bahangarapan_bot.")
      and b.CHANNEL_TITLE == "📢 BELI GSUITE PREMIUM CHANNEL")

# ================= B. panel admin =================
reset_files()
install_stubs()
sent.clear()
b.show_admin_panel(ADMIN)
_t, _kb = last_sent(ADMIN)
_btns = kb_texts(_kb)
check("B1 panel /admin ada tombol 📢 Set Channel (channel:set)",
      _t is not None and "Panel Admin" in _t
      and any(txt == "📢 Set Channel" and cb == "channel:set"
              for txt, cb in _btns),
      "got %r" % (_btns,))
check("B2 panel /admin menampilkan channel toko default",
      _t is not None and "Channel toko: -1005769320316" in _t,
      "got %r" % (_t,))
sent.clear()
b.handle_callback(user_query(USER1, "channel:set"))
check("B3 non-admin tombol Set Channel ditolak",
      any(cid == USER1 and t == "Hanya admin yang bisa atur channel."
          for cid, t, _ in sent)
      and b.get_state(USER1).get("input") is None)

# ================= C. alur Set Channel (happy path) =================
reset_files()
install_stubs()
sent.clear()
b.handle_callback(admin_query("channel:set"))
_t, _ = last_sent(ADMIN)
check("C1 tombol Set Channel -> minta @username, state channel_input",
      _t is not None and "Ketik @username channel" in _t
      and "Channel saat ini: -1005769320316" in _t
      and b.get_state(ADMIN).get("input") == "channel_input",
      "got %r" % (_t,))
tg_calls.clear()
multipart_calls.clear()
urlopen_calls.clear()
sent.clear()
b.handle_message(admin_msg(CHANNEL_USERNAME))
_t, _ = last_sent(ADMIN)
check("C2 getChat dipanggil dengan username yang diketik, tanpa pesan tes",
      tg_methods("getChat") == [{"chat_id": CHANNEL_USERNAME}]
      and not any(c == CHANNEL_ID and "tes" in (t or "").lower()
                  for c, t, _ in sent),
      "calls=%r" % (tg_calls,))
check("C3 channel_id tersimpan == -1005769320316, state bersih",
      b.load_prefs().get("channel_id") == CHANNEL_ID
      and b.get_state(ADMIN) == {},
      "prefs=%r state=%r" % (b.load_prefs(), b.get_state(ADMIN)))
check("C4 setChatTitle dipanggil sekali dengan nama baru channel",
      tg_methods("setChatTitle") == [{"chat_id": CHANNEL_ID,
                                      "title": "📢 BELI GSUITE PREMIUM CHANNEL"}],
      "calls=%r" % (tg_calls,))
check("C5 foto channel dibaca dari channel_avatar.png, tanpa foto profil bot",
      tg_methods("getMe") == []
      and tg_methods("getUserProfilePhotos") == []
      and tg_methods("getFile") == []
      and urlopen_calls == [],
      "calls=%r urlopen=%d" % (tg_calls, len(urlopen_calls)))
check("C6 setChatPhoto dipanggil sekali ke channel, pakai channel_avatar.png",
      multipart_calls == [("setChatPhoto", CHANNEL_ID, "photo",
                           "channel_avatar.png", b"FAKEPNG", "image/png")],
      "calls=%r" % (multipart_calls,))
_desc = tg_methods("setChatDescription")
check("C7 setChatDescription dipanggil sekali dengan teks persis",
      len(_desc) == 1 and _desc[0].get("chat_id") == CHANNEL_ID
      and _desc[0].get("description") == b.CHANNEL_DESCRIPTION,
      "calls=%r" % (_desc,))
check("C8 konfirmasi admin sebut nama + foto dan deskripsi berhasil",
      _t is not None and CHANNEL_TITLE in _t
      and CHANNEL_USERNAME in _t
      and "Nama channel: berhasil diatur jadi 📢 BELI GSUITE PREMIUM CHANNEL." in _t
      and "Foto channel: berhasil diatur dari channel_avatar.png." in _t
      and "Deskripsi channel: berhasil diatur." in _t,
      "got %r" % (_t,))
# Idempotent: jalankan lagi ke channel yang sama.
tg_calls.clear()
multipart_calls.clear()
urlopen_calls.clear()
sent.clear()
set_channel_flow()
_t, _ = last_sent(ADMIN)
check("C9 Set Channel ulang ke channel sama: nama+foto+deskripsi dipasang lagi sekali, tetap ok",
      len(tg_methods("setChatTitle")) == 1
      and len(multipart_calls) == 1
      and multipart_calls[0][0] == "setChatPhoto"
      and len(tg_methods("setChatDescription")) == 1
      and b.load_prefs().get("channel_id") == CHANNEL_ID
      and _t is not None and "berhasil diatur" in _t,
      "multipart=%r desc=%r title=%r" % (multipart_calls,
                                          tg_methods("setChatDescription"),
                                          tg_methods("setChatTitle")))

# ================= D. getChat gagal =================
reset_files()
install_stubs()
b.handle_callback(admin_query("channel:set"))
tg_calls.clear()
multipart_calls.clear()
sent.clear()
b.handle_message(admin_msg("@tidakada"))
_t, _ = last_sent(ADMIN)
check("D1 getChat gagal -> admin diberitahu channel tidak ditemukan",
      _t is not None and "tidak ditemukan" in _t
      and "@tidakada" in _t,
      "got %r" % (_t,))
check("D2 getChat gagal -> channel_id TIDAK disimpan, state tetap menunggu",
      "channel_id" not in b.load_prefs()
      and b.get_state(ADMIN).get("input") == "channel_input")
check("D3 getChat gagal -> nama/foto/deskripsi TIDAK dipanggil",
      multipart_calls == [] and tg_methods("setChatDescription") == []
      and tg_methods("setChatTitle") == [])

# ================= E. setChatPhoto gagal =================
reset_files()
install_stubs()
FLAGS["photo"] = True
set_channel_flow()
_t, _ = last_sent(ADMIN)
check("E1 setChatPhoto gagal -> admin diberitahu soal hak Change channel info",
      _t is not None and "Change channel info" in _t,
      "got %r" % (_t,))
check("E2 setChatPhoto gagal -> channel_id TETAP tersimpan",
      b.load_prefs().get("channel_id") == CHANNEL_ID)
check("E3 setChatPhoto gagal -> nama+deskripsi tetap dicoba, foto dilaporkan belum berhasil",
      len(tg_methods("setChatTitle")) == 1
      and len(tg_methods("setChatDescription")) == 1
      and _t is not None
      and "Foto channel: belum berhasil diatur." in _t
      and "Deskripsi channel: berhasil diatur." in _t,
      "got %r" % (_t,))

# ================= F. setChatDescription gagal =================
reset_files()
install_stubs()
FLAGS["desc"] = True
set_channel_flow()
_t, _ = last_sent(ADMIN)
check("F1 setChatDescription gagal -> admin diberitahu soal hak Change channel info",
      _t is not None and "Change channel info" in _t,
      "got %r" % (_t,))
check("F2 setChatDescription gagal -> channel_id TETAP tersimpan, nama+foto tetap berhasil",
      b.load_prefs().get("channel_id") == CHANNEL_ID
      and _t is not None
      and "Nama channel: berhasil diatur" in _t
      and "Foto channel: berhasil diatur" in _t
      and "Deskripsi channel: belum berhasil diatur." in _t,
      "got %r" % (_t,))

# ================= F2b. setChatTitle gagal =================
reset_files()
install_stubs()
FLAGS["title"] = True
set_channel_flow()
_t, _ = last_sent(ADMIN)
check("F3 setChatTitle gagal -> admin diberitahu soal hak Change channel info",
      _t is not None and "Change channel info" in _t,
      "got %r" % (_t,))
check("F4 setChatTitle gagal -> channel_id TETAP tersimpan, foto+deskripsi tetap berhasil",
      b.load_prefs().get("channel_id") == CHANNEL_ID
      and _t is not None
      and "Nama channel: belum berhasil diatur." in _t
      and "Foto channel: berhasil diatur" in _t
      and "Deskripsi channel: berhasil diatur." in _t,
      "got %r" % (_t,))

# ================= G. broadcast stok ready =================
reset_files()
install_stubs()
_expected = b.format_stock_ready_broadcast([], ["GSuite Regular"])
sent.clear()
tg_calls.clear()
ok, fail = b.broadcast_stock_ready([], ["GSuite Regular"])
_user_texts = [(c, t) for c, t, _ in sent if c in (USER1, USER2, USER3)]
_ch = tg_methods("sendMessage")
check("G1 broadcast stok ready: teks sama ke pengguna (3 ok, 1 blokir gagal)",
      ok == 3 and fail == 1
      and len(_user_texts) == 3
      and all(t == _expected for _, t in _user_texts)
      and "STOK GSUITE READY" in _expected,
      "ok=%s fail=%s" % (ok, fail))
check("G2 broadcast stok ready: teks yang sama persis dikirim sekali ke channel",
      len(_ch) == 1 and _ch[0].get("chat_id") == CHANNEL_ID
      and _ch[0].get("text") == _expected,
      "calls=%r" % (_ch,))

# ================= H. batal =================
reset_files()
install_stubs()
b.handle_callback(admin_query("channel:set"))
sent.clear()
b.handle_message(admin_msg("batal"))
check("H1 ketik batal -> set channel dibatalkan, state bersih",
      any(cid == ADMIN and "dibatalkan" in t for cid, t, _ in sent)
      and b.get_state(ADMIN) == {})

# restore module-level file paths + admin id + urlopen
for _k, _v in _ORIG.items():
    setattr(b, _k, _v)
urllib.request.urlopen = _ORIG_URLOPEN
reset_files()

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
