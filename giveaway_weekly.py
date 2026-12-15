"""Giveaway harian bot GSuite @Bahangarapan_bot.

JADWAL: undian tiap hari jam 20:00 WIB. Jendela peserta: undian
pertama harian (9 Des 2026 20:00 WIB) dihitung dari 8 Des 2026
19:00 WIB s.d. jam undian; sesudahnya dari jam undian kemarin
s.d. jam undian hari ini (20:00 ke 20:00). Skrip ini TIDAK membuat
cron; cron dibuat terpisah oleh koordinator (jalankan skrip ini
tiap hari 20:00 WIB; retry tiap 30 menit pakai --retry-pending).

ATURAN:
- Peserta: pembeli dengan minimal 1 order SELESAI (status "done")
  dalam jendela undian. SATU entri per pembeli, berapa pun jumlah
  order selesainya.
- Dikecualikan: admin (581445854 dan 5310306538), akun bot
  @Bahangarapan_bot (8498473221), order tes GSB-TEST-1
  (diabaikan saat hitung peserta), dan pemenang undian KEMARIN
  saja (supaya tidak menang beruntun; pemenang lusa boleh ikut
  lagi).
- Hadiah: 10 akun Regular 1 Hari gratis. Order dibuat di MM
  (regular_1d x10, tipe otomatis/acak), lalu akun dikirim ke
  pemenang lewat send_message dengan format yang sama seperti
  pengiriman akun biasa (header + baris email:password per chunk).
- SEBELUM buat akun di MM, saldo reseller dicek via mm_get_account:
  saldo harus cukup untuk modal hadiah (Rp1.500) + cadangan modal
  PO/order yang menunggu (po_committed_modal). Kalau kurang atau
  saldo tidak bisa dicek, undian hari itu DILEWATI dan admin
  dikabari sekali saja. Tidak ada yang dibuat, tidak ada yang
  dikirim, tidak ada yang rusak.
- Kalau stok hadiah HABIS saat buat order (out_of_stock /
  product_unavailable): undian dicatat status pending_stock,
  pemenang BELUM diumumkan, admin dikabari sekali. Retry otomatis
  tiap 30 menit (--retry-pending) mencoba lagi begitu stok ada,
  sampai hadiah terkirim dan pemenang diumumkan. Hadiah tidak
  boleh hilang begitu saja.
- Gagal lain (bukan stok): status failed, admin dikabari sekali,
  kirim manual kalau perlu.
- Kalau hari itu tidak ada peserta: diam saja. Tidak ada
  broadcast, tidak ada akun dibuat. Cukup log ke stdout.
- Semua undian dicatat di giveaways.json (pemenang, tanggal, trx,
  akun, jendela). TIDAK ada order palsu yang masuk ke orders.json.
- Pemenang diumumkan lewat broadcast ke semua pengguna (pola
  send_referral_broadcast.py: users.json terbaru di-scp dari VPS,
  kirim via Bot API langsung, token dari vm-run/.env, JANGAN
  dicetak) + post_to_channel ke channel toko (helper ada di
  gsuite_bot setelah gabung fitur channel 7 Des 2026).
  Pengumuman HANYA setelah hadiah terkirim.

DRAF TEKS PENGUMUMAN PEMENANG (broadcast + channel, format disetujui
Sendy 8 Des 2026; username pemenang tampil UTUH, bukti undian
dicantumkan supaya tidak dikira settingan; judul dan jadwal diubah
ke harian atas persetujuan Sendy 9 Des 2026):

    🎁 Pemenang Giveaway Harian! 🎉

    Selamat untuk @Deynaja627! 🥳
    Dia menang 10 akun GSuite Regular 1 Hari gratis. Akun hadiah
    sudah dikirim lewat chat bot ke pemenang. 📩

    🧾 Bukti Undian:
    🆔 ID Undian: GW-20261208
    👥 Peserta: 60 orang
    🧾 No. Order Hadiah: RS-XXXXXX
    🕖 Waktu Undian: 2026-12-08 20:00 WIB

    Terima kasih untuk semua yang sudah order hari ini. Undian
    berikutnya besok jam 20:00 WIB. Makin sering order,
    makin besar kesempatan menang. Semoga beruntung! 🍀

Jalankan: python3 giveaway_weekly.py [--dry-run] [--seed N]
  [--retry-pending]
  --dry-run : tampilkan peserta + pemenang terpilih, tanpa kirim
              apa pun dan tanpa buat akun di MM.
  --seed N  : seed RNG supaya undian bisa diulang (untuk tes).
  --retry-pending : coba lagi hadiah yang tertunda karena stok
              habis (status pending_stock); diam kalau tidak ada.
"""
import json
import os
import random
import string
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

# post_to_channel ada di gsuite_bot (fitur channel, gabung 7 Des 2026).
# Kalau import gagal (modul lama), pengumuman channel dilewati diam-diam.
try:
    from gsuite_bot import post_to_channel
except ImportError:
    post_to_channel = None

BASE_DIR = b.BASE_DIR
GIVEAWAYS_FILE = os.path.join(BASE_DIR, "giveaways.json")

DRAW_HOUR_WIB = 20
FIRST_DRAW_WIB = "Rabu, 9 Desember 2026 20:00 WIB"
PRIZE_PRODUCT = "regular_1d"
PRIZE_QTY = 10
PRIZE_MODAL = 1500  # 10 akun x Rp150 modal per akun Regular 1 Hari
# Jendela undian pertama harian: 8 Des 2026 19:00 WIB (tepat setelah
# undian pembuka GW-20261208 jam 18:57) s.d. jam undian.
_WIB = timezone(timedelta(hours=7))
FIRST_WINDOW_START = int(
    datetime(2026, 12, 8, 19, 0, tzinfo=_WIB).timestamp())
EXCLUDED_CHAT_IDS = {581445854, 5310306538, 8498473221}
TEST_ORDER_ID = "GSB-TEST-1"
VPS = "root@207.180.238.59"
SSH_KEY = "/home/hatch/.ssh/id_ed25519"


# ---------------- data giveaway ----------------
def _load_giveaways():
    return b._load_json(GIVEAWAYS_FILE, {"draws": []})


def _save_giveaways(data):
    b._save_json(GIVEAWAYS_FILE, data)


# Lock antar-proses (audit mendalam 15 Des 2026): undian cron,
# retry cron, dan jalan manual tidak boleh bersamaan — dulu tidak
# ada lock sama sekali, dua proses bisa sama-sama lolos cek
# already_drawn, membuat order hadiah, mengirim DM, dan mengumumkan
# dua kali, plus lost-update giveaways.json. Flock non-blocking di
# file sebelah giveaways.json; yang kalah lock melewati putaran ini.
import threading as _threading
_GIVEAWAY_LOCK_STATE = _threading.local()


class _GiveawayLock:
    """Context manager flock giveaway. acquired=False kalau proses/
    thread lain sedang memegangnya. Reentrant untuk thread yang sama
    (run_giveaway/retry_pending tidak saling memanggil, tapi aman)."""

    def __enter__(self):
        if getattr(_GIVEAWAY_LOCK_STATE, "depth", 0):
            _GIVEAWAY_LOCK_STATE.depth += 1
            self.acquired = True
            self._fp = None
            return self
        self._fp = None
        self.acquired = False
        try:
            fp = open(GIVEAWAYS_FILE + ".lock", "a+", encoding="utf-8")
            try:
                import fcntl
                fcntl.flock(fp, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except ImportError:
                import msvcrt
                fp.seek(0)
                msvcrt.locking(fp.fileno(), msvcrt.LK_NBLCK, 1)
            self._fp = fp
            self.acquired = True
            _GIVEAWAY_LOCK_STATE.depth = 1
            _GIVEAWAY_LOCK_STATE.fp = fp
        except Exception:
            try:
                fp.close()
            except Exception:
                pass
            self.acquired = False
        return self

    def __exit__(self, *exc):
        depth = getattr(_GIVEAWAY_LOCK_STATE, "depth", 0)
        if depth > 1:
            _GIVEAWAY_LOCK_STATE.depth = depth - 1
            return False
        _GIVEAWAY_LOCK_STATE.depth = 0
        fp = getattr(_GIVEAWAY_LOCK_STATE, "fp", None) or self._fp
        _GIVEAWAY_LOCK_STATE.fp = None
        if fp:
            try:
                fp.close()  # menutup file melepas flock
            except Exception:
                pass
        return False


def last_winner(data=None):
    """chat_id pemenang undian TERAKHIR saja (atau None).

    Hanya pemenang kemarin yang dikecualikan dari undian hari ini,
    supaya tidak menang beruntun. Pemenang lusa boleh ikut lagi.
    """
    data = data if data is not None else _load_giveaways()
    draws = data.get("draws") or []
    if not draws:
        return None
    w = (draws[-1] or {}).get("winner_chat_id")
    if w is None:
        return None
    try:
        return int(w)
    except Exception:
        return None


def current_window(now, data=None):
    """(window_start, window_end) epoch untuk undian jam `now`.

    Undian pertama harian: mulai FIRST_WINDOW_START (8 Des 2026
    19:00 WIB). Sesudahnya: mulai dari window_end undian terakhir
    yang tercatat, jadi jendela bersambung 20:00 ke 20:00 tanpa
    celah dan tanpa tumpang tindih. window_end = jam undian (now).
    """
    data = data if data is not None else _load_giveaways()
    draws = data.get("draws") or []
    if draws:
        last_end = (draws[-1] or {}).get("window_end")
        if last_end:
            try:
                return int(last_end), int(now)
            except Exception:
                pass
    return FIRST_WINDOW_START, int(now)


# ---------------- peserta ----------------
def eligible_participants(orders, window_start, window_end,
                          last_winner_id=None):
    """chat_id peserta yang berhak ikut undian, terurut.

    Syarat: minimal 1 order status "done" dengan created_at dalam
    jendela [window_start, window_end]. Satu entri per pembeli.
    Dikecualikan: admin, akun bot, order tes GSB-TEST-1, dan
    pemenang undian kemarin (last_winner_id). TIDAK ada cek kedua
    via has_completed_order: cek itu baca ulang orders.json lokal
    (basi di folder skrip), dan loop ini sendiri sudah membuktikan
    pembeli punya order done dalam jendela.
    """
    out = set()
    for o in orders or []:
        if o.get("status") != "done":
            continue
        if o.get("order_id") == TEST_ORDER_ID:
            continue
        cid = o.get("buyer_chat_id")
        if cid is None:
            continue
        try:
            cid = int(cid)
        except Exception:
            continue
        if cid in EXCLUDED_CHAT_IDS:
            continue
        if last_winner_id is not None and cid == last_winner_id:
            continue
        created = o.get("created_at") or 0
        try:
            created = int(created)
        except Exception:
            continue
        if created < window_start or created > window_end:
            continue
        out.add(cid)
    return sorted(out)


def pilih_pemenang(peserta, rng=None):
    """Pilih satu pemenang secara acak dari daftar peserta.

    rng opsional (mis. random.Random(seed)) supaya undian bisa diuji
    dan diulang; tanpa rng dipakai random.Random() baru. Daftar
    diurutkan dulu supaya hasil dengan seed yang sama stabil.
    ValueError kalau daftar peserta kosong.
    """
    peserta = sorted(peserta)
    if not peserta:
        raise ValueError("tidak ada peserta")
    if rng is None:
        rng = random.Random()
    return rng.choice(peserta)


# ---------------- saldo ----------------
def _prize_po_ahead(orders):
    """True kalau masih ada PO berbayar produk hadiah yang belum
    terpenuhi dan bisa memakai stok umum, TERMASUK yang sudah
    diklaim sapuan. PO domain terkunci yang domainnya kering tidak
    menahan hadiah (anomali 15 Des 2026, sama seperti broadcast):
    cap domain dibaca segar dari VPS karena giveaway jalan di VM."""
    if not any(o.get("status") == "preorder_waiting"
               and o.get("domain") not in (None, "", "otomatis")
               for o in (orders or [])):
        return PRIZE_PRODUCT in b._po_broadcast_blocking_pids(orders)
    tmp = "/tmp/domain_caps_fresh_giveaway_%s.json" % os.getpid()
    r = subprocess.run(
        ["scp", "-i", SSH_KEY, "-o", "IdentitiesOnly=yes",
         "-o", "ConnectTimeout=15",
         "-o", "UserKnownHostsFile=/home/hatch/.ssh/known_hosts",
         "-P", "20200", VPS + ":/root/gsuite-bot/domain_caps.json", tmp],
        capture_output=True, text=True, timeout=60)
    if r.returncode == 0:
        b.DOMAIN_CAP_FILE = tmp
        b._DOMAIN_CAP_CACHE["at"] = 0
    return PRIZE_PRODUCT in b._po_broadcast_blocking_pids(orders)


def reseller_free_balance(orders=None):
    """(saldo, cadangan, saldo_bebas).

    saldo dari mm_get_account, cadangan dari po_committed_modal
    (modal PO + order berbayar yang menunggu) dihitung dari orders
    fresh VPS yang diberikan pemanggil — giveaway jalan di VM dan
    orders lokalnya basi, cadangan dari lokal selalu Rp0 (perawatan
    15 Des 2026). saldo None kalau saldo tidak bisa dicek
    (fail-closed: pemanggil harus lewati undian).
    """
    reserve = 0
    try:
        reserve = int(b.po_committed_modal(orders=orders))
    except Exception:
        reserve = 0
    acc = b.mm_get_account()
    if not acc.get("ok"):
        return None, reserve, None
    bal = (((acc.get("json") or {}).get("data") or {}).get("balance")
           or 0)
    try:
        bal = int(bal)
    except Exception:
        return None, reserve, None
    return bal, reserve, max(0, bal - reserve)


# ---------------- teks ----------------
def build_winner_dm_texts(draw_id, account_lines):
    """Pesan DM ke pemenang: header, chunk akun, penutup. Format
    mengikuti deliver_accounts (header + baris email:password,
    chunk 10 baris) tapi tanpa file, supaya tidak ada file
    kredensial yang tertulis di disk."""
    header = ("🎁 Selamat! Kamu Menang Giveaway Harian!\n"
              "\n"
              "Kamu dapat %d akun GSuite Regular 1 Hari GRATIS.\n"
              "ID undian: %s\n"
              "Akun aktif 1 hari sejak dibuat." % (PRIZE_QTY, draw_id))
    chunks = ["\n".join(account_lines[i:i + 10])
              for i in range(0, len(account_lines), 10)]
    closing = ("Akun di atas aktif 1 hari. Simpan baik-baik, "
               "jangan disebar.\n"
               "\n"
               "Cara pakai: login dengan email & password di atas. "
               "Gmail tidak bisa kirim/terima email.")
    return [header] + chunks + [closing]


def build_announcement_text(winner_name, draw_id, participant_count,
                            trx_id=None, draw_date=None):
    """Draf teks pengumuman pemenang untuk broadcast + channel.

    Username pemenang tampil UTUH (perintah Sendy 8 Des 2026
    19:03 WIB, membatalkan aturan sensor sebelumnya) supaya semua
    tahu siapa yang menang. Bukti undian dicantumkan supaya tidak
    dikira settingan: ID undian, jumlah peserta, nomor order hadiah
    (trx), dan waktu undian. Kalimat orang ketiga ("Dia menang"),
    jangan "kamu menang", supaya tidak terbaca semua orang menang.
    """
    name = winner_name or "pemenang hari ini"
    lines = [
        "🎁 Pemenang Giveaway Harian! 🎉",
        "",
        "Selamat untuk %s! 🥳" % name,
        "Dia menang %d akun GSuite Regular 1 Hari gratis. "
        "Akun hadiah sudah dikirim lewat chat bot ke pemenang. 📩" % PRIZE_QTY,
        "",
        "🧾 Bukti Undian:",
        "🆔 ID Undian: %s" % draw_id,
        "👥 Peserta: %d orang" % participant_count,
    ]
    if trx_id:
        lines.append("🧾 No. Order Hadiah: %s" % trx_id)
    if draw_date:
        lines.append("🕖 Waktu Undian: %s" % draw_date)
    lines += [
        "",
        "Terima kasih untuk semua yang sudah order hari ini. "
        "Undian berikutnya besok jam 20:00 WIB. Makin sering "
        "order, makin besar kesempatan menang. Semoga beruntung! 🍀",
    ]
    return "\n".join(lines)


def build_announcement_text_en(winner_name, draw_id, participant_count,
                               trx_id=None, draw_date=None):
    """Versi Inggris pengumuman pemenang (mode bahasa EN, 11 Des
    2026). Isi dan bukti sama persis dengan versi Indonesia;
    aturan undian tidak berubah sama sekali."""
    name = winner_name or "today's winner"
    lines = [
        "🎁 Daily Giveaway Winner! 🎉",
        "",
        "Congratulations to %s! 🥳" % name,
        "They won %d free GSuite Regular 1 Day accounts. "
        "The prize accounts have been sent to the winner via bot chat. 📩" % PRIZE_QTY,
        "",
        "🧾 Draw Proof:",
        "🆔 Draw ID: %s" % draw_id,
        "👥 Participants: %d people" % participant_count,
    ]
    if trx_id:
        lines.append("🧾 Prize Order No.: %s" % trx_id)
    if draw_date:
        lines.append("🕖 Draw Time: %s" % draw_date)
    lines += [
        "",
        "Thank you to everyone who ordered today. "
        "The next draw is tomorrow at 20:00 WIB. The more often you "
        "order, the bigger your chance to win. Good luck! 🍀",
    ]
    return "\n".join(lines)


# ---------------- kirim hadiah ----------------
def deliver_prize(winner_chat_id, accounts, draw_id, password):
    """Kirim akun hadiah ke pemenang via send_message. Balik True
    kalau minimal satu pesan akun berhasil terkirim."""
    lines = [b.format_account_line(a, password) for a in accounts]
    texts = build_winner_dm_texts(draw_id, lines)
    ok_any = False
    for t in texts:
        try:
            r = b.send_message(winner_chat_id, t)
        except Exception:
            r = {"ok": False}
        if r.get("ok"):
            ok_any = True
    return ok_any


def _winner_display_name(winner_chat_id):
    """Nama tampil pemenang: username dulu, lalu first_name.

    Sumbernya users.json FRESH dari VPS (sama seperti broadcast),
    BUKAN USERS_FILE lokal yang basi. File lokal itu penyebab
    pengumuman GW-20261208 tanpa nama: pemenang tidak ada di file
    lokal, jadi nama balik None. Kalau tetap tidak ketemu, coba
    getChat via Bot API; terakhir, pakai ID chat tersensor supaya
    pengumuman tidak pernah tanpa identitas lagi.
    """
    users = {}
    try:
        users, _src = fetch_users_fresh()
    except Exception:
        users = {}
    u = users.get(str(winner_chat_id)) or {}
    if u.get("username"):
        return "@" + u["username"]
    if u.get("first_name"):
        return u["first_name"]
    try:
        token = _load_bot_token()
        if token:
            data = json.dumps({"chat_id": int(winner_chat_id)}).encode()
            req = urllib.request.Request(
                "https://api.telegram.org/bot%s/getChat" % token,
                data=data, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                r = json.loads(resp.read()).get("result") or {}
            if r.get("username"):
                return "@" + r["username"]
            if r.get("first_name"):
                return r["first_name"]
    except Exception:
        pass
    cid = str(winner_chat_id)
    if len(cid) > 7:
        return "ID %s***%s" % (cid[:4], cid[-3:])
    return None


# ---------------- broadcast + channel ----------------
def _load_bot_token():
    env_path = os.path.join(BASE_DIR, "vm-run", ".env")
    try:
        with open(env_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                if k.strip() == "BOT_TOKEN":
                    return v.strip().strip('"').strip("'")
    except Exception:
        pass
    return ""


def fetch_orders_fresh():
    """orders.json terbaru dari VPS via scp; fallback ke cadangan
    backup monitor, terakhir ke load_orders() lokal. Balik (orders,
    sumber). PENTING: orders.json lokal di folder ini sudah basi
    (tinggal 1 order dari zaman bot di VM), jadi JANGAN pernah pakai
    load_orders() langsung untuk hitung peserta."""
    tmp = "/tmp/orders_fresh_giveaway_%s.json" % os.getpid()
    r = subprocess.run(
        ["scp", "-i", SSH_KEY, "-o", "IdentitiesOnly=yes",
         "-o", "ConnectTimeout=15",
         "-o", "UserKnownHostsFile=/home/hatch/.ssh/known_hosts",
         "-P", "20200", VPS + ":/root/gsuite-bot/orders.json", tmp],
        capture_output=True, text=True, timeout=60)
    if r.returncode == 0:
        with open(tmp, encoding="utf-8") as f:
            return json.load(f), "vps"
    fb = os.path.join(BASE_DIR, "backups", "vps", "orders.json")
    try:
        with open(fb, encoding="utf-8") as f:
            return json.load(f), "backup-monitor"
    except Exception:
        return b.load_orders(), "local"


def fetch_users_fresh():
    """users.json terbaru dari VPS via scp; fallback ke cadangan
    backup monitor. Balik (users_dict, sumber)."""
    tmp = "/tmp/users_fresh_giveaway_broadcast_%s.json" % os.getpid()
    r = subprocess.run(
        ["scp", "-i", SSH_KEY, "-o", "IdentitiesOnly=yes",
         "-o", "ConnectTimeout=15",
         "-o", "UserKnownHostsFile=/home/hatch/.ssh/known_hosts",
         "-P", "20200", VPS + ":/root/gsuite-bot/users.json", tmp],
        capture_output=True, text=True, timeout=60)
    if r.returncode == 0:
        with open(tmp, encoding="utf-8") as f:
            return json.load(f), "vps"
    fb = os.path.join(BASE_DIR, "backups", "vps", "users.json")
    with open(fb, encoding="utf-8") as f:
        return json.load(f), "backup-monitor"


def fetch_prefs_fresh():
    """prefs.json terbaru dari VPS via scp (untuk bahasa penerima
    pengumuman, mode EN 11 Des 2026); fallback ke prefs lokal.
    Balik dict prefs ({} kalau gagal semua = semua Indonesia)."""
    tmp = "/tmp/prefs_fresh_giveaway_%s.json" % os.getpid()
    try:
        r = subprocess.run(
            ["scp", "-i", SSH_KEY, "-o", "IdentitiesOnly=yes",
             "-o", "ConnectTimeout=15",
             "-o", "UserKnownHostsFile=/home/hatch/.ssh/known_hosts",
             "-P", "20200", VPS + ":/root/gsuite-bot/prefs.json", tmp],
            capture_output=True, text=True, timeout=60)
        if r.returncode == 0:
            with open(tmp, encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    try:
        return b.load_prefs() or {}
    except Exception:
        return {}


def broadcast_announcement(text, users=None, sender=None, en_text=None,
                           prefs=None):
    """Kirim pengumuman ke semua pengguna via Bot API langsung
    (tanpa polling, jadi tidak bentrok dengan bot VPS).
    users/sender bisa di-inject untuk tes. Balik (ok, gagal)."""
    if users is None:
        users, _src = fetch_users_fresh()
    if sender is None:
        token = _load_bot_token()
        if not token:
            print("BOT_TOKEN tidak ada di vm-run/.env, broadcast batal")
            return 0, len(users)

        def _real_sender(cid, txt):
            data = json.dumps({"chat_id": int(cid),
                               "text": txt}).encode()
            req = urllib.request.Request(
                "https://api.telegram.org/bot%s/sendMessage" % token,
                data=data, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.loads(resp.read()).get("ok")
        sender = _real_sender
    if en_text and prefs is None:
        prefs = fetch_prefs_fresh()
    ok = fail = 0
    for cid in list(users.keys()):
        try:
            _lang = ((prefs or {}).get(str(cid)) or {}).get("lang")
            _text = en_text if (en_text and _lang == "en") else text
            if sender(int(cid), _text):
                ok += 1
            else:
                fail += 1
        except Exception:
            fail += 1
        time.sleep(0.05)
    return ok, fail


def announce_winner(text, en_text=None):
    """Umumkan pemenang: broadcast ke semua pengguna (per bahasa
    penerima kalau en_text dikasih) + post ke channel kalau
    helper-nya tersedia. Channel tetap bahasa Indonesia.
    Balik (ok, gagal)."""
    if en_text:
        ok, fail = broadcast_announcement(text, en_text=en_text)
    else:
        ok, fail = broadcast_announcement(text)
    if post_to_channel is not None:
        try:
            post_to_channel(text)
        except Exception as e:
            print("post_to_channel gagal: %s" % e)
    return ok, fail


def _mm_error(res):
    """(code, message) dari hasil mm_create_order yang gagal.

    Penolakan 4xx dari MM balik apa adanya dari mm_request:
    {"ok": False, "status": 409, "json": {"success": False,
    "error": {"code": ..., "message": ...}}}, sedangkan kegagalan
    internal (still_processing) berbentuk {"ok": False, "error":
    {...}}. Keduanya wajib dibaca: 12 Des 2026 out_of_stock 409
    tidak dikenali karena hanya res["error"] yang dibaca, undian
    tercatat failed dan retry pending tidak pernah jalan.
    """
    err = res.get("error")
    if not isinstance(err, dict) or not err:
        err = ((res.get("json") or {}).get("error") or {})
    if isinstance(err, str):
        return "", err
    if not isinstance(err, dict):
        return "", ""
    return err.get("code") or "", err.get("message") or ""


# ---------------- alur utama ----------------
def run_giveaway(now=None, rng=None, dry_run=False):
    """Undian harian di bawah lock antar-proses (15 Des 2026)."""
    with _GiveawayLock() as _lock:
        if not _lock.acquired:
            print("Giveaway lain sedang jalan, undian dilewati.")
            return {"status": "locked"}
        return _run_giveaway_inner(now=now, rng=rng, dry_run=dry_run)


def _run_giveaway_inner(now=None, rng=None, dry_run=False):
    """Jalankan satu undian harian. Balik dict hasil.

    Status: "done" (pemenang dipilih + hadiah dibuat + akun
    terkirim), "no_participants", "skipped_low_balance",
    "skipped_balance_unknown", "already_drawn",
    "prize_failed" (order MM gagal bukan karena stok),
    "pending_stock" (stok hadiah habis, hadiah tertunda dan akan
    dicoba lagi otomatis oleh --retry-pending),
    "pending_delivery" (order MM masih diproses / akun belum
    lengkap).
    """
    now = int(now if now is not None else time.time())
    draw_id = "GW-" + b.wib_str("%Y%m%d", now)
    draw_date = b.wib_str("%Y-%m-%d %H:%M WIB", now)
    data = _load_giveaways()
    if any(d.get("draw_id") == draw_id for d in data.get("draws") or []):
        print("Undian %s sudah dilakukan, lewati (tidak buat order "
              "kedua)." % draw_id)
        return {"status": "already_drawn", "draw_id": draw_id}
    window_start, window_end = current_window(now, data)
    orders, _src = fetch_orders_fresh()
    peserta = eligible_participants(orders, window_start, window_end,
                                    last_winner(data))
    print("Undian %s (%s): %d peserta" % (draw_id, draw_date,
                                           len(peserta)))
    if not peserta:
        print("Tidak ada peserta hari ini, undian dilewati diam-diam.")
        return {"status": "no_participants", "draw_id": draw_id,
                "participants": []}
    winner = pilih_pemenang(peserta, rng)
    print("Pemenang terpilih: %s (dari %d peserta)"
          % (winner, len(peserta)))
    if dry_run:
        print("DRY-RUN: tidak kirim apa pun, tidak buat akun di MM.")
        return {"status": "dry_run", "draw_id": draw_id,
                "participants": peserta, "winner_chat_id": winner}
    # Antrean Pre-Order berbayar didahulukan (14 Des 2026, diperluas
    # 15 Des 2026 ke PO yang sudah diklaim sapuan): hadiah tidak
    # mengambil stok/saldo selama antrean Regular 1 Hari belum
    # terpenuhi. Dicek SEBELUM saldo supaya pemenang tetap tercatat
    # tertunda walau saldo sedang pas-pasan, bukan undian dilewati
    # dan pemenang hilang.
    if _prize_po_ahead(orders):
        record = {"draw_id": draw_id, "date": draw_date,
                  "participants": len(peserta),
                  "winner_chat_id": winner, "trx_id": None,
                  "window_start": window_start, "window_end": window_end,
                  "product": PRIZE_PRODUCT, "quantity": PRIZE_QTY,
                  "prize_modal": PRIZE_MODAL, "status": "pending_stock",
                  "error": "antrean Pre-Order didahulukan",
                  "stock_notified": True}
        data["draws"].append(record)
        _save_giveaways(data)
        msg = ("⏳ Giveaway %s: hadiah TERTUNDA, antrean Pre-Order "
               "pembeli didahulukan. Retry otomatis jalan begitu "
               "antrean kosong." % draw_id)
        print(msg)
        if b.ADMIN_CHAT_ID:
            b.send_message(b.ADMIN_CHAT_ID, msg)
        return {"status": "pending_stock", "draw_id": draw_id,
                "participants": peserta, "winner_chat_id": winner}
    balance, reserve, free = reseller_free_balance(orders)
    if free is None:
        msg = ("⚠️ Giveaway %s dilewati: saldo supplier tidak bisa "
               "dicek, jadi hadiah tidak dibuat. Cek saldo MM lalu "
               "jalankan undian manual kalau perlu." % draw_id)
        print(msg)
        if b.ADMIN_CHAT_ID:
            b.send_message(b.ADMIN_CHAT_ID, msg)
        return {"status": "skipped_balance_unknown", "draw_id": draw_id,
                "participants": peserta, "winner_chat_id": winner}
    if free < PRIZE_MODAL:
        msg = ("⚠️ Giveaway %s dilewati: saldo reseller %s "
               "(bebas %s setelah cadangan %s) kurang dari modal "
               "hadiah %s. Hadiah tidak dibuat, undian hari ini "
               "dilewati." % (draw_id, b.rp(balance), b.rp(free),
                              b.rp(reserve), b.rp(PRIZE_MODAL)))
        print(msg)
        if b.ADMIN_CHAT_ID:
            b.send_message(b.ADMIN_CHAT_ID, msg)
        return {"status": "skipped_low_balance", "draw_id": draw_id,
                "participants": peserta, "winner_chat_id": winner,
                "balance": balance, "reserve": reserve, "free": free}
    password = "Giveaway" + "".join(random.choice(string.digits)
                                     for _ in range(4))
    key = "GIVEAWAY-%s" % draw_id
    # Klaim persisten SEBELUM order hadiah dibuat (15 Des 2026):
    # crash sesudah ini meninggalkan record prize_creating yang
    # dilanjutkan retry, bukan undian ulang dengan pemenang baru.
    record = {"draw_id": draw_id, "date": draw_date,
              "participants": len(peserta),
              "winner_chat_id": winner, "trx_id": None,
              "window_start": window_start, "window_end": window_end,
              "product": PRIZE_PRODUCT, "quantity": PRIZE_QTY,
              "prize_modal": PRIZE_MODAL, "status": "prize_creating",
              "password": password, "idempotency_key": key,
              "claimed_at": int(time.time())}
    data["draws"].append(record)
    _save_giveaways(data)
    res = b.mm_create_order(PRIZE_PRODUCT, PRIZE_QTY, key,
                            email_style="acak", password=password)
    res_data = (res.get("json") or {}).get("data") or {}
    trx = res_data.get("trx_id")
    mstatus = res_data.get("status")
    accounts = res_data.get("accounts") or []
    record["trx_id"] = trx
    if not res.get("ok"):
        ecode, emsg = _mm_error(res)
        if b._is_mm_out_of_stock(ecode, emsg):
            # Stok hadiah habis: hadiah TERTUNDA, bukan gagal.
            # Pemenang belum diumumkan; retry otomatis tiap 30 menit
            # (--retry-pending) akan coba lagi begitu stok ada.
            record["status"] = "pending_stock"
            record["error"] = str(emsg or ecode)[:200]
            record["stock_notified"] = True
            _save_giveaways(data)
            msg = ("⏳ Giveaway %s: stok hadiah habis, hadiah untuk "
                   "pemenang %s TERTUNDA (bukan gagal). Bot akan coba "
                   "lagi otomatis begitu stok ada, sampai hadiah "
                   "terkirim. Tidak perlu kirim manual." % (
                       draw_id, winner))
            print(msg)
            if b.ADMIN_CHAT_ID:
                b.send_message(b.ADMIN_CHAT_ID, msg)
            return dict(record, participants=peserta)
        record["status"] = "failed"
        record["error"] = str(emsg or res)[:200]
        _save_giveaways(data)
        msg = ("⚠️ Giveaway %s gagal: order hadiah ke supplier "
               "gagal (%s). Pemenang %s belum dapat akun. Cek dan "
               "kirim manual kalau perlu." % (
                   draw_id, record["error"], winner))
        print(msg)
        if b.ADMIN_CHAT_ID:
            b.send_message(b.ADMIN_CHAT_ID, msg)
        return dict(record, participants=peserta)
    if mstatus not in ("done", "success", "partial") or not accounts:
        record["status"] = "pending_delivery"
        record["mm_status"] = mstatus
        _save_giveaways(data)
        msg = ("⚠️ Giveaway %s: order hadiah sudah dibuat (trx %s, "
               "status %s) tapi akun belum lengkap. Pemenang %s "
               "belum dapat akun. Cek trx dan kirim manual kalau "
               "perlu." % (draw_id, trx, mstatus, winner))
        print(msg)
        if b.ADMIN_CHAT_ID:
            b.send_message(b.ADMIN_CHAT_ID, msg)
        return dict(record, participants=peserta)
    if len(accounts) < PRIZE_QTY:
        print("Peringatan: akun hadiah hanya %d dari %d, tetap "
              "dikirim apa adanya." % (len(accounts), PRIZE_QTY))
    record["accounts"] = [b.format_account_line(a, password)
                          for a in accounts]
    record["accounts_sent"] = len(accounts)
    record["status"] = "prize_created"
    _save_giveaways(data)
    sent = deliver_prize(winner, accounts, draw_id, password)
    record["status"] = "delivered_unannounced" if sent else "delivery_failed"
    if sent:
        record["delivered_at"] = int(time.time())
    _save_giveaways(data)
    if not sent:
        msg = ("⚠️ Giveaway %s: akun hadiah sudah dibuat (trx %s) "
               "tapi GAGAL terkirim ke pemenang %s. Akun tersimpan "
               "di giveaways.json, kirim manual." % (
                   draw_id, trx, winner))
        print(msg)
        if b.ADMIN_CHAT_ID:
            b.send_message(b.ADMIN_CHAT_ID, msg)
        return dict(record, participants=peserta)
    ok, fail = _deliver_and_announce(record)
    record["announced_at"] = int(time.time())
    record["status"] = "done"
    _save_giveaways(data)
    print("Pengumuman terkirim ke %d pengguna, gagal %d" % (ok, fail))
    return dict(record, participants=peserta,
                announce_ok=ok, announce_fail=fail)


def _deliver_and_announce(record):
    """Kirim DM hadiah ke pemenang + umumkan ke semua pengguna dan
    channel. Dipakai run_giveaway dan retry_pending. Balik
    (ok, gagal) dari announce_winner; DM sudah terkirim saat
    dipanggil (pemenang hanya diumumkan setelah hadiah terkirim).
    """
    winner = record.get("winner_chat_id")
    _name = _winner_display_name(winner)
    text = build_announcement_text(
        _name, record.get("draw_id"),
        record.get("participants") or 0,
        trx_id=record.get("trx_id"), draw_date=record.get("date"))
    en_text = build_announcement_text_en(
        _name, record.get("draw_id"),
        record.get("participants") or 0,
        trx_id=record.get("trx_id"), draw_date=record.get("date"))
    return announce_winner(text, en_text=en_text)


def retry_pending(now=None):
    """Retry hadiah tertunda di bawah lock antar-proses (15 Des 2026)."""
    with _GiveawayLock() as _lock:
        if not _lock.acquired:
            print("Giveaway lain sedang jalan, retry dilewati.")
            return [{"status": "locked"}]
        return _retry_pending_inner(now=now)


def _retry_pending_inner(now=None):
    """Coba lagi hadiah yang tertunda. Dipanggil cron tiap 30 menit.
    Status yang dilanjutkan (15 Des 2026): pending_stock dan
    prize_creating (klaim crash) membuat order hadiah, prize_created
    dan delivery_failed mengirim akun yang sudah tersimpan,
    delivered_unannounced hanya mengumumkan. Tiap transisi disimpan
    segera, bukan di akhir putaran. Balik list hasil per undian.
    """
    now = int(now if now is not None else time.time())
    data = _load_giveaways()
    results = []
    changed = False
    for rec in data.get("draws") or []:
        if rec.get("status") not in ("pending_stock", "prize_creating",
                                     "prize_created",
                                     "delivered_unannounced",
                                     "delivery_failed"):
            continue
        draw_id = rec.get("draw_id")
        winner = rec.get("winner_chat_id")
        # Hadiah sudah terkirim, pengumuman terputus crash: umumkan
        # saja, jangan kirim DM hadiah lagi.
        if rec.get("status") == "delivered_unannounced":
            ok, fail = _deliver_and_announce(rec)
            rec["announced_at"] = int(time.time())
            rec["status"] = "done"
            _save_giveaways(data)
            results.append(dict(rec, participants=[],
                                announce_ok=ok, announce_fail=fail))
            continue
        # Akun sudah dibuat dan tersimpan: kirim dari simpanan,
        # jangan buat order hadiah kedua.
        if rec.get("status") in ("prize_created", "delivery_failed") \
                and rec.get("accounts"):
            sent = deliver_prize(winner, rec["accounts"], draw_id,
                                 rec.get("password") or "")
            if not sent:
                rec["status"] = "delivery_failed"
                _save_giveaways(data)
                results.append({"draw_id": draw_id,
                                "status": "still_pending",
                                "reason": "kirim_gagal"})
                continue
            rec["delivered_at"] = int(time.time())
            rec["status"] = "delivered_unannounced"
            _save_giveaways(data)
            ok, fail = _deliver_and_announce(rec)
            rec["announced_at"] = int(time.time())
            rec["status"] = "done"
            _save_giveaways(data)
            results.append(dict(rec, participants=[],
                                announce_ok=ok, announce_fail=fail))
            continue
        _fresh_orders = fetch_orders_fresh()[0]
        if _prize_po_ahead(_fresh_orders):
            results.append({"draw_id": draw_id,
                            "status": "still_pending",
                            "reason": "antrean_preorder"})
            continue
        balance, reserve, free = reseller_free_balance(_fresh_orders)
        if free is None or free < PRIZE_MODAL:
            # Saldo belum cukup: diam, coba lagi siklus berikut.
            # Kabari admin sekali saja (flag di record).
            if free is not None and not rec.get("low_balance_notified"):
                msg = ("⚠️ Giveaway %s masih tertunda: saldo reseller "
                       "%s (bebas %s) kurang dari modal hadiah %s. "
                       "Retry otomatis tetap jalan begitu saldo cukup."
                       % (draw_id, b.rp(balance), b.rp(free),
                          b.rp(PRIZE_MODAL)))
                print(msg)
                if b.ADMIN_CHAT_ID:
                    b.send_message(b.ADMIN_CHAT_ID, msg)
                rec["low_balance_notified"] = True
                changed = True
            results.append({"draw_id": draw_id,
                            "status": "still_pending",
                            "reason": "saldo"})
            continue
        password = "Giveaway" + "".join(random.choice(string.digits)
                                         for _ in range(4))
        key = "GIVEAWAY-%s" % draw_id
        # Klaim persisten sebelum create; password klaim lama dipakai
        # ulang supaya akun dari dedupe supplier tetap cocok.
        if rec.get("password"):
            password = rec["password"]
        rec["status"] = "prize_creating"
        rec["password"] = password
        rec["idempotency_key"] = key
        rec["claimed_at"] = int(time.time())
        _save_giveaways(data)
        res = b.mm_create_order(PRIZE_PRODUCT, PRIZE_QTY, key,
                                email_style="acak", password=password)
        res_data = (res.get("json") or {}).get("data") or {}
        trx = res_data.get("trx_id")
        mstatus = res_data.get("status")
        accounts = res_data.get("accounts") or []
        if not res.get("ok"):
            ecode, emsg = _mm_error(res)
            if b._is_mm_out_of_stock(ecode, emsg):
                # Stok masih habis: tetap tertunda, diam.
                rec["status"] = "pending_stock"
                _save_giveaways(data)
                results.append({"draw_id": draw_id,
                                "status": "still_pending",
                                "reason": "stok"})
                continue
            rec["status"] = "failed"
            rec["error"] = str(emsg or res)[:200]
            changed = True
            msg = ("⚠️ Giveaway %s gagal di retry: order hadiah ke "
                   "supplier gagal (%s). Pemenang %s belum dapat "
                   "akun. Cek dan kirim manual kalau perlu." % (
                       draw_id, rec["error"], winner))
            print(msg)
            if b.ADMIN_CHAT_ID:
                b.send_message(b.ADMIN_CHAT_ID, msg)
            results.append(dict(rec))
            continue
        if mstatus not in ("done", "success", "partial") or not accounts:
            # Order terbuat tapi akun belum lengkap: biarkan status
            # pending_delivery, admin sudah dikabari saat undian.
            rec["status"] = "pending_delivery"
            rec["trx_id"] = trx
            rec["mm_status"] = mstatus
            changed = True
            results.append({"draw_id": draw_id,
                            "status": "still_pending",
                            "reason": "diproses"})
            continue
        if len(accounts) < PRIZE_QTY:
            print("Peringatan: akun hadiah hanya %d dari %d, tetap "
                  "dikirim apa adanya." % (len(accounts), PRIZE_QTY))
        rec["trx_id"] = trx
        rec["accounts"] = [b.format_account_line(a, password)
                           for a in accounts]
        rec["accounts_sent"] = len(accounts)
        rec["status"] = "prize_created"
        _save_giveaways(data)
        sent = deliver_prize(winner, accounts, draw_id, password)
        if not sent:
            rec["status"] = "delivery_failed"
            _save_giveaways(data)
            msg = ("⚠️ Giveaway %s: akun hadiah sudah dibuat (trx %s) "
                   "tapi GAGAL terkirim ke pemenang %s. Akun "
                   "tersimpan di giveaways.json, kirim manual." % (
                       draw_id, trx, winner))
            print(msg)
            if b.ADMIN_CHAT_ID:
                b.send_message(b.ADMIN_CHAT_ID, msg)
            results.append(dict(rec))
            continue
        rec["delivered_at"] = int(time.time())
        rec["status"] = "delivered_unannounced"
        _save_giveaways(data)
        ok, fail = _deliver_and_announce(rec)
        rec["announced_at"] = int(time.time())
        rec["status"] = "done"
        _save_giveaways(data)
        print("Giveaway %s terkirim lewat retry ke pemenang %s; "
              "pengumuman ke %d pengguna, gagal %d"
              % (draw_id, winner, ok, fail))
        results.append(dict(rec, participants=[],
                            announce_ok=ok, announce_fail=fail))
    if changed:
        _save_giveaways(data)
    return results


def main():
    if "--retry-pending" in sys.argv:
        results = retry_pending()
        print(json.dumps(results, ensure_ascii=False))
        return 0
    dry_run = "--dry-run" in sys.argv
    seed = None
    if "--seed" in sys.argv:
        try:
            seed = int(sys.argv[sys.argv.index("--seed") + 1])
        except Exception:
            print("--seed butuh angka")
            return 1
    rng = random.Random(seed) if seed is not None else None
    result = run_giveaway(rng=rng, dry_run=dry_run)
    print(json.dumps({k: v for k, v in result.items()
                      if k != "accounts"}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
