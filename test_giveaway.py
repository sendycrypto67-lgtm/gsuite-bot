"""Tests untuk Giveaway Mingguan (Sendy 7 Des 2026): undian tiap
Minggu 19:00 WIB, peserta = pembeli dengan minimal 1 order selesai
dalam 7 hari terakhir, 1 entri per pembeli, hadiah 10 akun Regular
1 Hari gratis.

Mock-based, no network, no Telegram, no MM, no bot live. Semua file
data yang dibaca kode dipin ke fixture /tmp dan dipulihkan di akhir
(pelajaran insiden price_tier.json 6 Des 2026: pin SEMUA file, bukan
cuma satu). Run: python3 test_giveaway.py
"""
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b
import giveaway_weekly as gw

# Simpan fungsi announce_winner ASLI sebelum install_stubs menimpanya
# dengan fake (dipakai tes B5; JANGAN importlib.reload — reload
# mereset pin file fixture gw.GIVEAWAYS_FILE ke path asli).
_REAL_ANNOUNCE_WINNER = gw.announce_winner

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
USER1 = 111001  # 3 order selesai di jendela -> tetap 1 entri
USER2 = 111002  # 1 order selesai di jendela
USER3 = 111003  # order selesai lebih dari 7 hari lalu
USER4 = 111004  # hanya order gagal/batal
USER5 = 111005  # hanya order tes GSB-TEST-1
USER6 = 111006  # order tes + 1 order selesai asli
USER7 = 111007  # pemenang minggu lalu
ADMIN1 = 581445854
ADMIN2 = 5310306538

# Minggu, 13 Des 2026 19:00 WIB (undian pertama)
NOW = 1797163200
SINCE = NOW - 7 * 86400

TMP = "/tmp/test_giveaway"
TMP_GIVEAWAYS = TMP + "_giveaways.json"
TMP_ORDERS = TMP + "_orders.json"
TMP_USERS = TMP + "_users.json"
TMP_PRICE_TIER = TMP + "_price_tier.json"
TMP_BALANCES = TMP + "_balances.json"
TMP_VOUCHERS = TMP + "_vouchers.json"
TMP_POINTS = TMP + "_points.json"
TMP_REFERRALS = TMP + "_referrals.json"
TMP_SUBS = TMP + "_subscriptions.json"
TMP_CEILING = TMP + "_stock_ceiling.json"
TMP_DOMAIN_CAP = TMP + "_domain_caps.json"
TMP_WATCHLIST = TMP + "_stock_watchlist.json"
TMP_LOG = TMP + "_gsuite_bot.log"
TMP_PREFS = TMP + "_prefs.json"
TMP_STATES = TMP + "_states.json"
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
    "ADMIN_CHAT_ID": b.ADMIN_CHAT_ID,
}
b.PRICE_TIER_FILE = TMP_PRICE_TIER
b.USER_BALANCES_FILE = TMP_BALANCES
b.ORDERS_FILE = TMP_ORDERS
b.VOUCHERS_FILE = TMP_VOUCHERS
b.POINTS_FILE = TMP_POINTS
b.REFERRALS_FILE = TMP_REFERRALS
b.SUBSCRIPTIONS_FILE = TMP_SUBS
b.STOCK_CEILING_FILE = TMP_CEILING
b.DOMAIN_CAP_FILE = TMP_DOMAIN_CAP
b.STOCK_WATCHLIST_FILE = TMP_WATCHLIST
b.LOG_FILE = TMP_LOG
b.PREFS_FILE = TMP_PREFS
b.STATES_FILE = TMP_STATES
b.USERS_FILE = TMP_USERS
b.STOCK_FILE = TMP_STOCK
b.ADMIN_CHAT_ID = ADMIN
gw.GIVEAWAYS_FILE = TMP_GIVEAWAYS


def done_order(cid, oid, created, extra=None):
    o = {"order_id": oid, "buyer_chat_id": cid, "status": "done",
         "product": "regular_1d", "quantity": 10,
         "created_at": created, "modal_total": 0}
    if extra:
        o.update(extra)
    return o


BASE_ORDERS = [
    done_order(USER1, "GSB-A1", NOW - 86400),
    done_order(USER1, "GSB-A2", NOW - 2 * 86400),
    done_order(USER1, "GSB-A3", NOW - 3 * 86400),
    done_order(USER2, "GSB-B1", NOW - 6 * 86400),
    done_order(USER3, "GSB-C1", NOW - 8 * 86400),
    {"order_id": "GSB-D1", "buyer_chat_id": USER4, "status": "failed",
     "product": "regular_1d", "quantity": 10, "created_at": NOW - 86400,
     "modal_total": 0},
    {"order_id": "GSB-TEST-1", "buyer_chat_id": USER5, "status": "done",
     "product": "regular_1d", "quantity": 10, "created_at": NOW - 86400,
     "modal_total": 0},
    {"order_id": "GSB-TEST-1", "buyer_chat_id": USER6, "status": "done",
     "product": "regular_1d", "quantity": 10, "created_at": NOW - 86400,
     "modal_total": 0},
    done_order(USER6, "GSB-F1", NOW - 86400),
    done_order(USER7, "GSB-G1", NOW - 86400),
    done_order(ADMIN1, "GSB-H1", NOW - 86400),
    done_order(ADMIN2, "GSB-H2", NOW - 86400),
]

USERS_FIXTURE = {
    str(USER1): {"username": "u1", "first_name": "U1"},
    str(USER2): {"username": "u2", "first_name": "U2"},
    str(USER7): {"username": "u7", "first_name": "U7"},
}

GIVEAWAYS_WITH_LAST_WINNER = {
    "draws": [{"draw_id": "GW-20261206", "date": "2026-12-06 19:00 WIB",
               "participants": 5, "winner_chat_id": USER7,
               "trx_id": "TRX-LAMA", "product": "regular_1d",
               "quantity": 10, "prize_modal": 1500,
               "status": "done", "accounts": []}],
}

# ---------- state stub ----------
ORDERS_FIXTURE = []
BALANCE = [100000]
MM_OK = [True]
MM_RESULT = [None]
sent = []
mm_calls = []
announce_calls = []


def fake_mm_create_order(product, quantity, idempotency_key,
                         domain=None, password=None,
                         email_style="berurut", preorder=False):
    mm_calls.append({"product": product, "quantity": quantity,
                     "key": idempotency_key, "password": password,
                     "email_style": email_style})
    if MM_RESULT[0] is not None:
        return MM_RESULT[0]
    accounts = ["hadiah%02d@example.com" % i for i in range(1, 11)]
    return {"ok": True, "json": {"data": {
        "trx_id": "TRX-GIVEAWAY-1", "status": "done",
        "accounts": accounts}}}


def fake_mm_get_account():
    if not MM_OK[0]:
        return {"ok": False, "error": {"message": "timeout"}}
    return {"ok": True, "json": {"data": {"balance": BALANCE[0]}}}


def fake_send_message(cid, text, reply_markup=None, parse_mode=None):
    sent.append((cid, text))
    return {"ok": True}


def fake_announce(text):
    announce_calls.append(text)
    return 3, 0


def install_stubs():
    sent.clear()
    mm_calls.clear()
    announce_calls.clear()
    b.load_orders = lambda: [dict(o) for o in ORDERS_FIXTURE]
    # run_giveaway ambil orders lewat fetch_orders_fresh (scp VPS);
    # di tes, stub ke fixture yang sama seperti b.load_orders.
    gw.fetch_orders_fresh = lambda: ([dict(o) for o in ORDERS_FIXTURE],
                                     "stub")
    b.mm_get_account = fake_mm_get_account
    b.mm_create_order = fake_mm_create_order
    b.send_message = fake_send_message
    b.log = lambda *a, **k: None
    gw.announce_winner = fake_announce


def reset_files(orders=None, giveaways=None, users=None):
    for p in (TMP_GIVEAWAYS, TMP_ORDERS, TMP_USERS, TMP_PRICE_TIER,
              TMP_BALANCES, TMP_VOUCHERS, TMP_POINTS, TMP_REFERRALS,
              TMP_SUBS, TMP_CEILING, TMP_DOMAIN_CAP, TMP_WATCHLIST,
              TMP_LOG, TMP_PREFS, TMP_STATES, TMP_STOCK,
              TMP_GIVEAWAYS + ".bak", TMP_ORDERS + ".bak"):
        if os.path.exists(p):
            os.remove(p)
    with open(TMP_ORDERS, "w", encoding="utf-8") as f:
        json.dump(orders if orders is not None else [], f)
    with open(TMP_GIVEAWAYS, "w", encoding="utf-8") as f:
        json.dump(giveaways if giveaways is not None
                  else {"draws": []}, f)
    with open(TMP_USERS, "w", encoding="utf-8") as f:
        json.dump(users if users is not None else {}, f)
    for p, default in ((TMP_PRICE_TIER, {}), (TMP_BALANCES, {}),
                       (TMP_VOUCHERS, {"vouchers": []}),
                       (TMP_POINTS, {}),
                       (TMP_REFERRALS, {"codes": {}, "user_codes": {},
                                        "referrals": [], "coupons": []}),
                       (TMP_SUBS, {}), (TMP_CEILING, {}),
                       (TMP_DOMAIN_CAP, {}), (TMP_WATCHLIST, {}),
                       (TMP_PREFS, {}), (TMP_STATES, {}),
                       (TMP_STOCK, {})):
        with open(p, "w", encoding="utf-8") as f:
            json.dump(default, f)
    ORDERS_FIXTURE.clear()
    ORDERS_FIXTURE.extend([dict(o) for o in
                           (orders if orders is not None else [])])
    BALANCE[0] = 100000
    MM_OK[0] = True
    MM_RESULT[0] = None


def load_giveaways():
    with open(TMP_GIVEAWAYS, encoding="utf-8") as f:
        return json.load(f)


def load_orders_file():
    with open(TMP_ORDERS, encoding="utf-8") as f:
        return json.load(f)


def admin_texts():
    return [t for c, t in sent if c == ADMIN]


# ================= A. peserta adil =================
reset_files(orders=BASE_ORDERS, giveaways=GIVEAWAYS_WITH_LAST_WINNER)
install_stubs()
peserta = gw.eligible_participants(b.load_orders(), NOW)
check("A1 pembeli 3 order selesai tetap 1 entri",
      peserta.count(USER1) == 1, "got %r" % (peserta,))
check("A2 peserta = USER1, USER2, USER6 saja",
      peserta == [USER1, USER2, USER6], "got %r" % (peserta,))
check("A3 order selesai > 7 hari lalu tidak ikut",
      USER3 not in peserta)
check("A4 hanya order gagal/batal tidak ikut",
      USER4 not in peserta)
check("A5 pemenang minggu lalu tidak ikut",
      USER7 not in peserta)
check("A6 admin 581445854 tidak ikut",
      ADMIN1 not in peserta)
check("A7 admin 5310306538 tidak ikut",
      ADMIN2 not in peserta)
check("A8 hanya order tes GSB-TEST-1 tidak ikut",
      USER5 not in peserta)
check("A9 order tes diabaikan, order asli tetap dihitung",
      USER6 in peserta)
reset_files(orders=[done_order(USER2, "GSB-EDGE1", SINCE),
                    done_order(USER2, "GSB-EDGE2", SINCE - 1),
                    done_order(USER1, "GSB-EDGE3", NOW)],
            giveaways={"draws": []})
install_stubs()
peserta = gw.eligible_participants(b.load_orders(), NOW)
check("A10 batas jendela: tepat 7 hari lalu ikut, 1 detik lewat tidak",
      peserta == [USER1, USER2], "got %r" % (peserta,))

# ================= B. pilih pemenang =================
reset_files(orders=BASE_ORDERS, giveaways=GIVEAWAYS_WITH_LAST_WINNER)
install_stubs()
w1 = gw.pilih_pemenang([USER1, USER2, USER6], random.Random(42))
w2 = gw.pilih_pemenang([USER1, USER2, USER6], random.Random(42))
check("B1 seed sama -> pemenang sama (bisa diuji)",
      w1 == w2 and w1 in (USER1, USER2, USER6), "got %r %r" % (w1, w2))
check("B2 urutan input tidak ubah hasil seed yang sama",
      gw.pilih_pemenang([USER6, USER2, USER1], random.Random(42)) == w1)
try:
    gw.pilih_pemenang([], random.Random(1))
    _empty_raises = False
except ValueError:
    _empty_raises = True
check("B3 daftar kosong -> ValueError", _empty_raises)
# B4/B5 (gabungan 7 Des 2026): fitur channel sudah gabung, jadi
# post_to_channel ADA di modul. announce_winner yang asli harus
# memanggilnya sekali (fungsi asli disimpan di _REAL_ANNOUNCE_WINNER
# sebelum install_stubs menimpanya dengan fake).
check("B4 post_to_channel tersedia setelah gabung channel",
      gw.post_to_channel is not None)
_channel_calls = []
_real_broadcast = gw.broadcast_announcement
_real_post = gw.post_to_channel
gw.broadcast_announcement = lambda text, users=None, sender=None: (3, 0)
gw.post_to_channel = lambda text: _channel_calls.append(text)
_REAL_ANNOUNCE_WINNER("teks umumkan")
check("B5 announce_winner posting sekali ke channel",
      _channel_calls == ["teks umumkan"],
      "got %r" % (_channel_calls,))
gw.broadcast_announcement = _real_broadcast
gw.post_to_channel = _real_post
# B6: peserta diambil dari fetch_orders_fresh (scp VPS), BUKAN dari
# load_orders() lokal yang sudah basi. Buktikan: load_orders kosong,
# fetch kembalikan BASE_ORDERS -> peserta tetap ketemu.
_fetch_calls = []
gw.fetch_orders_fresh = lambda: (_fetch_calls.append(1) or
                                 ([dict(o) for o in BASE_ORDERS], "vps"))
ORDERS_FIXTURE.clear()
res = gw.run_giveaway(now=NOW, rng=random.Random(7), dry_run=True)
check("B6 peserta dari fetch_orders_fresh, bukan load_orders lokal",
      res.get("status") == "dry_run"
      and res.get("participants") == [USER1, USER2, USER6]
      and len(_fetch_calls) == 1,
      "got %r calls=%d" % (res, len(_fetch_calls)))

# ================= C. saldo kurang =================
reset_files(orders=BASE_ORDERS, giveaways=GIVEAWAYS_WITH_LAST_WINNER,
            users=USERS_FIXTURE)
install_stubs()
BALANCE[0] = 1000
res = gw.run_giveaway(now=NOW, rng=random.Random(7))
check("C1 saldo Rp1000 < modal Rp1500 -> undian dilewati",
      res.get("status") == "skipped_low_balance", "got %r" % (res,))
check("C2 saldo kurang -> mm_create_order TIDAK terpanggil",
      mm_calls == [])
check("C3 saldo kurang -> admin dikabari tepat sekali",
      len(admin_texts()) == 1
      and "dilewati" in admin_texts()[0]
      and "Rp1.500" in admin_texts()[0],
      "got %r" % (admin_texts(),))
check("C4 saldo kurang -> tidak ada pesan ke pembeli",
      all(c == ADMIN for c, _ in sent))
check("C5 saldo kurang -> tidak ada undian baru tercatat",
      load_giveaways() == GIVEAWAYS_WITH_LAST_WINNER)
check("C6 saldo kurang -> orders.json tidak berubah",
      load_orders_file() == BASE_ORDERS)

reset_files(orders=BASE_ORDERS + [
    {"order_id": "GSB-PO1", "buyer_chat_id": USER2,
     "status": "preorder_waiting", "po_regular": True,
     "product": "regular_1d", "quantity": 10,
     "created_at": NOW - 86400, "modal_total": 500}],
    giveaways=GIVEAWAYS_WITH_LAST_WINNER, users=USERS_FIXTURE)
install_stubs()
BALANCE[0] = 1600
res = gw.run_giveaway(now=NOW, rng=random.Random(7))
check("C7 saldo 1600 tapi cadangan PO 500 -> bebas 1100, dilewati",
      res.get("status") == "skipped_low_balance"
      and res.get("free") == 1100 and res.get("reserve") == 500,
      "got %r" % (res,))
check("C8 cadangan ikut dihitung -> mm_create_order TIDAK terpanggil",
      mm_calls == [])
check("C9 cadangan ikut dihitung -> admin dikabari tepat sekali",
      len(admin_texts()) == 1)

reset_files(orders=BASE_ORDERS, giveaways=GIVEAWAYS_WITH_LAST_WINNER,
            users=USERS_FIXTURE)
install_stubs()
MM_OK[0] = False
res = gw.run_giveaway(now=NOW, rng=random.Random(7))
check("C10 saldo tidak bisa dicek -> dilewati (fail-closed)",
      res.get("status") == "skipped_balance_unknown",
      "got %r" % (res,))
check("C11 saldo tidak bisa dicek -> mm_create_order TIDAK terpanggil",
      mm_calls == [])
check("C12 saldo tidak bisa dicek -> admin dikabari tepat sekali",
      len(admin_texts()) == 1)

# ================= D. tidak ada peserta =================
reset_files(orders=[], giveaways={"draws": []})
install_stubs()
res = gw.run_giveaway(now=NOW, rng=random.Random(7))
check("D1 tidak ada peserta -> status no_participants",
      res.get("status") == "no_participants", "got %r" % (res,))
check("D2 tidak ada peserta -> tidak ada kirim apa pun",
      sent == [])
check("D3 tidak ada peserta -> tidak ada buat akun MM",
      mm_calls == [])
check("D4 tidak ada peserta -> giveaways.json tetap kosong",
      load_giveaways() == {"draws": []})
reset_files(orders=[done_order(USER3, "GSB-OLD", NOW - 8 * 86400)],
            giveaways={"draws": []})
install_stubs()
res = gw.run_giveaway(now=NOW, rng=random.Random(7))
check("D5 peserta hanya di luar jendela -> tetap diam",
      res.get("status") == "no_participants" and sent == []
      and mm_calls == [])

# ================= E. dry-run =================
reset_files(orders=BASE_ORDERS, giveaways=GIVEAWAYS_WITH_LAST_WINNER,
            users=USERS_FIXTURE)
install_stubs()
res = gw.run_giveaway(now=NOW, rng=random.Random(7), dry_run=True)
check("E1 dry-run -> status dry_run + pemenang dari peserta",
      res.get("status") == "dry_run"
      and res.get("winner_chat_id") in (USER1, USER2, USER6),
      "got %r" % (res,))
check("E2 dry-run -> peserta lengkap dilaporkan",
      res.get("participants") == [USER1, USER2, USER6])
check("E3 dry-run -> tidak kirim, tidak buat akun, tidak catat",
      sent == [] and mm_calls == []
      and load_giveaways() == GIVEAWAYS_WITH_LAST_WINNER)

# ================= F. alur penuh (stub) =================
reset_files(orders=BASE_ORDERS, giveaways=GIVEAWAYS_WITH_LAST_WINNER,
            users=USERS_FIXTURE)
install_stubs()
res = gw.run_giveaway(now=NOW, rng=random.Random(7))
check("F1 alur penuh -> status done",
      res.get("status") == "done", "got %r" % (res,))
check("F2 order MM: regular_1d x10, tipe acak, kunci GIVEAWAY-GW-20261213",
      len(mm_calls) == 1
      and mm_calls[0]["product"] == "regular_1d"
      and mm_calls[0]["quantity"] == 10
      and mm_calls[0]["email_style"] == "acak"
      and mm_calls[0]["key"] == "GIVEAWAY-GW-20261213",
      "got %r" % (mm_calls,))
_winner = res.get("winner_chat_id")
_dms = [t for c, t in sent if c == _winner]
check("F3 pemenang dapat DM: header hadiah + akun + penutup",
      len(_dms) == 3
      and "Selamat! Kamu Menang Giveaway Mingguan" in _dms[0]
      and "10 akun GSuite Regular 1 Hari GRATIS" in _dms[0]
      and "hadiah01@example.com" in _dms[1]
      and "hadiah10@example.com" in _dms[1]
      and "Simpan baik-baik" in _dms[2],
      "got %r" % (_dms,))
check("F4 baris akun format email:password",
      all(":" in line for line in _dms[1].split("\n"))
      and len(_dms[1].split("\n")) == 10)
_draws = load_giveaways().get("draws") or []
check("F5 giveaways.json: 1 undian baru (lama tetap ada) + trx + akun",
      len(_draws) == 2
      and _draws[0].get("draw_id") == "GW-20261206"
      and _draws[1].get("draw_id") == "GW-20261213"
      and _draws[1].get("winner_chat_id") == _winner
      and _draws[1].get("trx_id") == "TRX-GIVEAWAY-1"
      and len(_draws[1].get("accounts") or []) == 10
      and _draws[1].get("participants") == 3,
      "got %r" % (_draws,))
check("F6 pengumuman dipanggil sekali dengan teks pemenang",
      len(announce_calls) == 1
      and "Pemenang Giveaway Mingguan" in announce_calls[0]
      and "10 akun" in announce_calls[0],
      "got %r" % (announce_calls,))
check("F7 orders.json TIDAK dimasuki order palsu",
      load_orders_file() == BASE_ORDERS)
reset_files(orders=BASE_ORDERS, giveaways={"draws": []},
            users=USERS_FIXTURE)
install_stubs()
BALANCE[0] = 1500
res = gw.run_giveaway(now=NOW, rng=random.Random(7))
check("F9 saldo bebas tepat Rp1500 (batas) -> jalan, order dibuat",
      res.get("status") == "done" and len(mm_calls) == 1,
      "got %r %r" % (res, mm_calls))
res2 = gw.run_giveaway(now=NOW, rng=random.Random(7))
check("F10 undian kedua di minggu sama -> already_drawn, order tidak dobel",
      res2.get("status") == "already_drawn" and len(mm_calls) == 1,
      "got %r %r" % (res2, mm_calls))

# ================= G. order MM gagal / pending =================
reset_files(orders=BASE_ORDERS, giveaways={"draws": []},
            users=USERS_FIXTURE)
install_stubs()
MM_RESULT[0] = {"ok": False,
                "error": {"code": "saldo_kurang",
                          "message": "saldo tidak cukup"}}
res = gw.run_giveaway(now=NOW, rng=random.Random(7))
check("G1 order MM gagal -> status failed, tercatat",
      res.get("status") == "failed"
      and load_giveaways()["draws"][0].get("status") == "failed",
      "got %r" % (res,))
check("G2 order MM gagal -> pemenang TIDAK dikirimi akun",
      all(c == ADMIN for c, _ in sent))
check("G3 order MM gagal -> admin dikabari sekali",
      len(admin_texts()) == 1)
reset_files(orders=BASE_ORDERS, giveaways={"draws": []},
            users=USERS_FIXTURE)
install_stubs()
MM_RESULT[0] = {"ok": True, "json": {"data": {
    "trx_id": "TRX-PENDING", "status": "processing",
    "accounts": []}}}
res = gw.run_giveaway(now=NOW, rng=random.Random(7))
check("G4 order MM masih diproses -> pending_delivery, trx tercatat",
      res.get("status") == "pending_delivery"
      and res.get("trx_id") == "TRX-PENDING",
      "got %r" % (res,))
check("G5 order MM pending -> pemenang TIDAK dikirimi akun",
      all(c == ADMIN for c, _ in sent))
check("G6 order MM pending -> admin dikabari sekali",
      len(admin_texts()) == 1)

# ================= H. broadcast helper + teks =================
sent_b = []


def fake_sender(cid, txt):
    sent_b.append((cid, txt))
    return True


ok, fail = gw.broadcast_announcement(
    "TEKS UJI", users={"111001": {}, "111002": {}},
    sender=fake_sender)
check("H1 broadcast helper: kirim ke semua pengguna via sender injeksi",
      (ok, fail) == (2, 0) and len(sent_b) == 2
      and all(t == "TEKS UJI" for _, t in sent_b),
      "got %r %r" % ((ok, fail), sent_b))
txt = gw.build_announcement_text("@u1", "GW-20261213", 3)
check("H2 teks pengumuman: nama, 10 akun, Minggu 19:00 WIB",
      "@u1" in txt and "10 akun" in txt and "19:00 WIB" in txt
      and "Pemenang Giveaway Mingguan" in txt,
      "got %r" % (txt,))
_user_texts = [txt,
               gw.build_winner_dm_texts("GW-20261213",
                                        ["a@b.com:pw"])[0],
               "⚠️ Giveaway GW-20261213 dilewati: saldo reseller"]
check("H3 teks pengguna: tanpa kata 'aku', tanpa em-dash",
      all(" aku " not in (" " + t + " ") and "—" not in t
          for t in _user_texts),
      "got %r" % (_user_texts,))

# restore module-level file paths + admin id
for _k, _v in _ORIG.items():
    setattr(b, _k, _v)
reset_files()

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
