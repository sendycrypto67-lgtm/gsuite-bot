"""Giveaway mingguan bot GSuite @Bahangarapan_bot.

JADWAL: undian tiap hari Minggu jam 19:00 WIB. Undian pertama:
Minggu, 13 Desember 2026 19:00 WIB. Skrip ini TIDAK membuat cron;
cron dibuat terpisah oleh koordinator (jalankan skrip ini tiap Minggu
19:00 WIB).

ATURAN:
- Peserta: pembeli dengan minimal 1 order SELESAI (status "done")
  dalam 7 hari terakhir sebelum jam undian. SATU entri per pembeli,
  berapa pun jumlah order selesainya.
- Dikecualikan: admin (581445854 dan 5310306538), akun bot
  @Bahangarapan_bot (8498473221), order tes
  GSB-TEST-1 (diabaikan saat hitung peserta), dan pemenang minggu
  lalu (dibaca dari giveaways.json).
- Hadiah: 10 akun Regular 1 Hari gratis. Order dibuat di MM
  (regular_1d x10, tipe otomatis/acak), lalu akun dikirim ke pemenang
  lewat send_message dengan format yang sama seperti pengiriman akun
  biasa (header + baris email:password per chunk).
- SEBELUM buat akun di MM, saldo reseller dicek via mm_get_account:
  saldo harus cukup untuk modal hadiah (Rp1.500) + cadangan modal
  PO/order yang menunggu (po_committed_modal). Kalau kurang atau
  saldo tidak bisa dicek, undian minggu itu DILEWATI dan admin
  dikabari sekali saja. Tidak ada yang dibuat, tidak ada yang
  dikirim, tidak ada yang rusak.
- Kalau minggu itu tidak ada peserta: diam saja. Tidak ada
  broadcast, tidak ada akun dibuat. Cukup log ke stdout.
- Semua undian dicatat di giveaways.json (pemenang, tanggal, trx,
  akun). TIDAK ada order palsu yang masuk ke orders.json.
- Pemenang diumumkan lewat broadcast ke semua pengguna (pola
  send_referral_broadcast.py: users.json terbaru di-scp dari VPS,
  kirim via Bot API langsung, token dari vm-run/.env, JANGAN
  dicetak) + post_to_channel ke channel toko (helper ada di
  gsuite_bot setelah gabung fitur channel 7 Des 2026).

DRAF TEKS PENGUMUMAN PEMENANG (broadcast + channel, format disetujui
Sendy 8 Des 2026; username pemenang tampil UTUH, bukti undian
dicantumkan supaya tidak dikira settingan):

    🎁 Pemenang Giveaway Mingguan! 🎉

    Selamat untuk @Deynaja627! 🥳
    Dia menang 10 akun GSuite Regular 1 Hari gratis. Akun hadiah
    sudah dikirim lewat chat bot ke pemenang. 📩

    🧾 Bukti Undian:
    🆔 ID Undian: GW-20261208
    👥 Peserta: 60 orang
    🧾 No. Order Hadiah: RS-XXXXXX
    🕖 Waktu Undian: 2026-12-08 19:00 WIB

    Terima kasih untuk semua yang sudah order minggu ini. Undian
    berikutnya Minggu depan jam 19:00 WIB. Makin sering order,
    makin besar kesempatan menang. Semoga beruntung! 🍀

Jalankan: python3 giveaway_weekly.py [--dry-run] [--seed N]
  --dry-run : tampilkan peserta + pemenang terpilih, tanpa kirim
              apa pun dan tanpa buat akun di MM.
  --seed N  : seed RNG supaya undian bisa diulang (untuk tes).
"""
import json
import os
import random
import string
import subprocess
import sys
import time
import urllib.request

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

DRAW_HOUR_WIB = 19
FIRST_DRAW_WIB = "Minggu, 13 Desember 2026 19:00 WIB"
PRIZE_PRODUCT = "regular_1d"
PRIZE_QTY = 10
PRIZE_MODAL = 1500  # 10 akun x Rp150 modal per akun Regular 1 Hari
WINDOW_SECONDS = 7 * 86400
EXCLUDED_CHAT_IDS = {581445854, 5310306538, 8498473221}
TEST_ORDER_ID = "GSB-TEST-1"
VPS = "root@207.180.238.59"
SSH_KEY = "/home/hatch/.ssh/id_ed25519"


# ---------------- data giveaway ----------------
def _load_giveaways():
    return b._load_json(GIVEAWAYS_FILE, {"draws": []})


def _save_giveaways(data):
    b._save_json(GIVEAWAYS_FILE, data)


def previous_winners(data=None):
    """chat_id semua pemenang undian sebelumnya."""
    data = data if data is not None else _load_giveaways()
    out = set()
    for d in data.get("draws") or []:
        w = d.get("winner_chat_id")
        if w is not None:
            try:
                out.add(int(w))
            except Exception:
                pass
    return out


# ---------------- peserta ----------------
def eligible_participants(orders, now=None):
    """chat_id peserta yang berhak ikut undian, terurut.

    Syarat: minimal 1 order status "done" dengan created_at dalam
    7 hari terakhir (now - 7 hari s.d. now). Satu entri per pembeli.
    Dikecualikan: admin, akun bot, order tes GSB-TEST-1, dan pemenang minggu
    lalu. TIDAK ada cek kedua via has_completed_order: cek itu baca
    ulang orders.json lokal (basi di folder skrip), dan loop ini
    sendiri sudah membuktikan pembeli punya order done dalam jendela.
    """
    now = int(now if now is not None else time.time())
    since = now - WINDOW_SECONDS
    last_winners = previous_winners()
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
        if cid in EXCLUDED_CHAT_IDS or cid in last_winners:
            continue
        created = o.get("created_at") or 0
        try:
            created = int(created)
        except Exception:
            continue
        if created < since or created > now:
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
def reseller_free_balance():
    """(saldo, cadangan, saldo_bebas).

    saldo dari mm_get_account, cadangan dari po_committed_modal
    (modal PO + order berbayar yang menunggu). saldo None kalau
    saldo tidak bisa dicek (fail-closed: pemanggil harus lewati
    undian). Cadangan Rp0 kalau po_committed_modal tidak ada.
    """
    reserve = 0
    try:
        reserve = int(b.po_committed_modal())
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
    header = ("🎁 Selamat! Kamu Menang Giveaway Mingguan!\n"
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
    name = winner_name or "pemenang minggu ini"
    lines = [
        "🎁 Pemenang Giveaway Mingguan! 🎉",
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
        "Terima kasih untuk semua yang sudah order minggu ini. "
        "Undian berikutnya Minggu depan jam 19:00 WIB. Makin sering "
        "order, makin besar kesempatan menang. Semoga beruntung! 🍀",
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
    tmp = "/tmp/orders_fresh_giveaway.json"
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
    tmp = "/tmp/users_fresh_giveaway_broadcast.json"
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


def broadcast_announcement(text, users=None, sender=None):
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
    ok = fail = 0
    for cid in list(users.keys()):
        try:
            if sender(int(cid), text):
                ok += 1
            else:
                fail += 1
        except Exception:
            fail += 1
        time.sleep(0.05)
    return ok, fail


def announce_winner(text):
    """Umumkan pemenang: broadcast ke semua pengguna + post ke
    channel kalau helper-nya tersedia. Balik (ok, gagal)."""
    ok, fail = broadcast_announcement(text)
    if post_to_channel is not None:
        try:
            post_to_channel(text)
        except Exception as e:
            print("post_to_channel gagal: %s" % e)
    return ok, fail


# ---------------- alur utama ----------------
def run_giveaway(now=None, rng=None, dry_run=False):
    """Jalankan satu undian mingguan. Balik dict hasil.

    Status: "done" (pemenang dipilih + hadiah dibuat + akun
    terkirim), "no_participants", "skipped_low_balance",
    "skipped_balance_unknown", "already_drawn",
    "prize_failed" (order MM gagal), "pending_delivery"
    (order MM masih diproses / akun belum lengkap).
    """
    now = int(now if now is not None else time.time())
    draw_id = "GW-" + b.wib_str("%Y%m%d", now)
    draw_date = b.wib_str("%Y-%m-%d %H:%M WIB", now)
    data = _load_giveaways()
    if any(d.get("draw_id") == draw_id for d in data.get("draws") or []):
        print("Undian %s sudah dilakukan, lewati (tidak buat order "
              "kedua)." % draw_id)
        return {"status": "already_drawn", "draw_id": draw_id}
    orders, _src = fetch_orders_fresh()
    peserta = eligible_participants(orders, now)
    print("Undian %s (%s): %d peserta" % (draw_id, draw_date,
                                           len(peserta)))
    if not peserta:
        print("Tidak ada peserta minggu ini, undian dilewati diam-diam.")
        return {"status": "no_participants", "draw_id": draw_id,
                "participants": []}
    winner = pilih_pemenang(peserta, rng)
    print("Pemenang terpilih: %s (dari %d peserta)"
          % (winner, len(peserta)))
    if dry_run:
        print("DRY-RUN: tidak kirim apa pun, tidak buat akun di MM.")
        return {"status": "dry_run", "draw_id": draw_id,
                "participants": peserta, "winner_chat_id": winner}
    balance, reserve, free = reseller_free_balance()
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
               "hadiah %s. Hadiah tidak dibuat, undian minggu ini "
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
    res = b.mm_create_order(PRIZE_PRODUCT, PRIZE_QTY, key,
                            email_style="acak", password=password)
    res_data = (res.get("json") or {}).get("data") or {}
    trx = res_data.get("trx_id")
    mstatus = res_data.get("status")
    accounts = res_data.get("accounts") or []
    record = {"draw_id": draw_id, "date": draw_date,
              "participants": len(peserta),
              "winner_chat_id": winner, "trx_id": trx,
              "product": PRIZE_PRODUCT, "quantity": PRIZE_QTY,
              "prize_modal": PRIZE_MODAL}
    if not res.get("ok"):
        record["status"] = "failed"
        record["error"] = str((res.get("error") or {}).get("message")
                              or res)[:200]
        data["draws"].append(record)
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
        data["draws"].append(record)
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
    sent = deliver_prize(winner, accounts, draw_id, password)
    record["status"] = "done" if sent else "delivery_failed"
    record["accounts"] = [b.format_account_line(a, password)
                          for a in accounts]
    record["accounts_sent"] = len(accounts)
    data["draws"].append(record)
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
    name = _winner_display_name(winner)
    text = build_announcement_text(name, draw_id, len(peserta),
                                   trx_id=trx, draw_date=draw_date)
    ok, fail = announce_winner(text)
    print("Pengumuman terkirim ke %d pengguna, gagal %d" % (ok, fail))
    return dict(record, participants=peserta,
                announce_ok=ok, announce_fail=fail)


def main():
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
