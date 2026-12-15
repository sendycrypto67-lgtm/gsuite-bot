"""Tests for Voting permanen (Sendy 7 Des 2026): admin buat voting
A/B/C lewat /vote atau /admin, preview, kirim ke semua pengguna,
pengguna vote satu orang satu suara (bisa pindah pilihan), hasil +
persen di /admin, tutup voting.

Mock-based, no RDP, no network, no Telegram, no bot live. Semua file
data yang dibaca kode dipin ke fixture /tmp dan dipulihkan di akhir
(pelajaran insiden price_tier.json 6 Des 2026: pin SEMUA file, bukan
cuma satu). Run: python3 test_vote.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

# Broadcast massal sekarang antre di thread latar (12 Des 2026); di tes
# ini antrean dijalankan sinkron supaya asersi lama tetap memeriksa
# hasil akhir yang sama. Perilaku antrean aslinya dites di
# test_broadcast_background.py.
b.enqueue_broadcast = lambda label, fn=None, job=None: fn() or True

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

TMP = "/tmp/test_vote"
TMP_VOTES = TMP + "_votes.json"
TMP_STATES = TMP + "_states.json"
TMP_USERS = TMP + "_users.json"
TMP_ORDERS = TMP + "_orders.json"
TMP_PAUSED = TMP + "_paused.json"
TMP_KARUHUN = TMP + "_karuhun.json"

_ORIG = {
    "VOTES_FILE": b.VOTES_FILE,
    "STATES_FILE": b.STATES_FILE,
    "USERS_FILE": b.USERS_FILE,
    "ORDERS_FILE": b.ORDERS_FILE,
    "PAUSED_FILE": b.PAUSED_FILE,
    "KARUHUN_PROVIDER_FILE": b.KARUHUN_PROVIDER_FILE,
    "ADMIN_CHAT_ID": b.ADMIN_CHAT_ID,
}
b.VOTES_FILE = TMP_VOTES
b.STATES_FILE = TMP_STATES
b.USERS_FILE = TMP_USERS
b.ORDERS_FILE = TMP_ORDERS
b.PAUSED_FILE = TMP_PAUSED
b.KARUHUN_PROVIDER_FILE = TMP_KARUHUN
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


def reset_files():
    for p in (TMP_VOTES, TMP_STATES, TMP_USERS, TMP_ORDERS, TMP_PAUSED,
              TMP_KARUHUN, TMP_VOTES + ".bak", TMP_STATES + ".bak",
              TMP_USERS + ".bak"):
        if os.path.exists(p):
            os.remove(p)
    with open(TMP_USERS, "w", encoding="utf-8") as f:
        json.dump(USERS_FIXTURE, f)
    with open(TMP_ORDERS, "w", encoding="utf-8") as f:
        json.dump([], f)
    with open(TMP_PAUSED, "w", encoding="utf-8") as f:
        json.dump({}, f)
    with open(TMP_KARUHUN, "w", encoding="utf-8") as f:
        json.dump({}, f)


# ---------- stubs ----------
sent = []
tg_calls = []


def fake_send_message(cid, text, reply_markup=None, parse_mode=None, **kw):
    sent.append((cid, text, reply_markup))
    if cid == BLOCKED:
        return {"ok": False, "error_code": 403,
                "description": "Forbidden: bot was blocked by the user"}
    return {"ok": True}


def fake_tg_call(method, params=None, timeout=30):
    tg_calls.append((method, params or {}))
    return {"ok": True}


def install_stubs():
    sent.clear()
    tg_calls.clear()
    b.send_message = fake_send_message
    b.tg_call = fake_tg_call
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


def build_draft_to_preview():
    """Alur admin sampai preview (pertanyaan + 2 pilihan + Selesai)."""
    b.handle_message(admin_msg("/vote"))
    b.handle_message(admin_msg("Apa yang paling kamu mau dari toko ini?"))
    b.handle_message(admin_msg("Harga lebih murah"))
    b.handle_message(admin_msg("Stok selalu ready"))
    sent.clear()
    tg_calls.clear()
    b.handle_callback(admin_query("vote:opt:done"))


def poll_id():
    data = b._load_votes()
    return (data.get("polls") or [{}])[-1].get("poll_id")


# ================= A. admin-only =================
reset_files()
install_stubs()
b.handle_message(user_msg(USER1, "/vote"))
check("A1 non-admin /vote ditolak",
      any(cid == USER1 and t == "Perintah ini hanya untuk admin."
          for cid, t, _ in sent)
      and b.get_state(USER1).get("input") is None)
sent.clear()
b.handle_callback(user_query(USER1, "vote:new"))
check("A2 non-admin tombol Buat Voting ditolak",
      any(cid == USER1 and t == "Hanya admin yang bisa buat voting."
          for cid, t, _ in sent))
sent.clear()
b.handle_callback(user_query(USER1, "vote:results"))
check("A3 non-admin tombol Hasil Voting ditolak",
      any(cid == USER1 and t == "Hanya admin yang bisa lihat hasil voting."
          for cid, t, _ in sent))
sent.clear()
b.handle_message(admin_msg("/vote"))
check("A4 admin /vote minta pertanyaan + state vote_question",
      any(cid == ADMIN and "Ketik pertanyaan votingnya" in t
          for cid, t, _ in sent)
      and b.get_state(ADMIN).get("input") == "vote_question")

# ================= B. alur buat voting =================
reset_files()
install_stubs()
b.handle_message(admin_msg("/vote"))
b.handle_message(admin_msg("Hi"))
check("B1 pertanyaan terlalu pendek ditolak, tetap minta pertanyaan",
      any(cid == ADMIN and "terlalu pendek" in t for cid, t, _ in sent)
      and b.get_state(ADMIN).get("input") == "vote_question")
sent.clear()
b.handle_message(admin_msg("Apa yang paling kamu mau dari toko ini?"))
check("B2 pertanyaan disimpan, minta pilihan A, state vote_option",
      b.get_state(ADMIN).get("input") == "vote_option"
      and b.get_state(ADMIN).get("draft", {}).get("question")
      == "Apa yang paling kamu mau dari toko ini?"
      and any(cid == ADMIN and "Ketik pilihan A" in t
              for cid, t, _ in sent))
sent.clear()
b.handle_message(admin_msg("Harga lebih murah"))
check("B3 pilihan pertama disimpan, minta pilihan B",
      b.get_state(ADMIN).get("draft", {}).get("options")
      == ["Harga lebih murah"]
      and any(cid == ADMIN and "Ketik pilihan B" in t
              for cid, t, _ in sent))
sent.clear()
b.handle_message(admin_msg("harga LEBIH murah"))
check("B4 pilihan duplikat (beda huruf besar/kecil) ditolak",
      b.get_state(ADMIN).get("draft", {}).get("options")
      == ["Harga lebih murah"]
      and any(cid == ADMIN and "sudah ada" in t for cid, t, _ in sent))
sent.clear()
b.handle_message(admin_msg("Stok selalu ready"))
_t, _kb = last_sent(ADMIN)
check("B5 pilihan kedua disimpan, tombol Selesai muncul",
      b.get_state(ADMIN).get("draft", {}).get("options")
      == ["Harga lebih murah", "Stok selalu ready"]
      and any(txt == "✅ Selesai" and cb == "vote:opt:done"
              for txt, cb in kb_texts(_kb)))
sent.clear()
tg_calls.clear()
b.handle_callback(admin_query("vote:opt:done"))
_t, _kb = last_sent(ADMIN)
_btns = kb_texts(_kb)
check("B6 preview persis tampilan pengguna: pertanyaan + tombol A/B + Kirim/Ubah/Batal",
      _t is not None and "Preview voting" in _t
      and "Apa yang paling kamu mau dari toko ini?" in _t
      and any(txt == "A. Harga lebih murah" for txt, _ in _btns)
      and any(txt == "B. Stok selalu ready" for txt, _ in _btns)
      and any(txt == "📣 Kirim ke Semua Pengguna" and cb == "vote:send"
              for txt, cb in _btns)
      and any(txt == "✏️ Ubah" and cb == "vote:edit" for txt, cb in _btns)
      and any(txt == "❌ Batal" and cb == "vote:cancel" for txt, cb in _btns)
      and b.get_state(ADMIN).get("input") is None,
      "got %r %r" % (_t, _btns))
sent.clear()
b.handle_callback(admin_query("vote:preview:0"))
check("B7 ketuk tombol vote di preview tidak dihitung",
      any(cid == ADMIN and "tidak dihitung" in t for cid, t, _ in sent)
      and b._load_votes().get("polls") == [])

# ================= C. kirim broadcast =================
reset_files()
install_stubs()
build_draft_to_preview()
sent.clear()
tg_calls.clear()
b.handle_callback(admin_query("vote:send"))
_pid = poll_id()
_data = b._load_votes()
check("C1 voting tersimpan: status open, 2 pilihan, 0 suara",
      len(_data.get("polls") or []) == 1
      and _data["polls"][0].get("status") == "open"
      and _data["polls"][0].get("question")
      == "Apa yang paling kamu mau dari toko ini?"
      and _data["polls"][0].get("options")
      == ["Harga lebih murah", "Stok selalu ready"]
      and _data["polls"][0].get("votes") == {}
      and _pid and _pid.startswith("VOTE-"))
_user_texts = [(c, t, kb) for c, t, kb in sent if c in (USER1, USER2, USER3)]
check("C2 broadcast terkirim ke 3 pengguna (blokir gagal 1), teks = tampilan voting",
      len(_user_texts) == 3
      and all("🗳 Voting" in t and "Apa yang paling kamu mau" in t
              for _, t, _ in _user_texts)
      and any(cid == ADMIN and "terkirim ke 3 pengguna, gagal 1" in t
              for cid, t, _ in sent),
      "sent=%r" % (sent,))
_cb = [cb for _, _, kb in _user_texts for _, cb in kb_texts(kb)]
check("C3 tombol pengguna callback vote:<poll_id>:<idx>, panjang < 64",
      ("vote:%s:0" % _pid) in _cb and ("vote:%s:1" % _pid) in _cb
      and all(len(c or "") < 64 for c in _cb))
check("C4 state admin bersih setelah kirim",
      b.get_state(ADMIN) == {})
check("C5 file users.json/orders.json tidak berubah oleh voting",
      b._load_json(TMP_USERS, {}) == USERS_FIXTURE
      and b._load_json(TMP_ORDERS, []) == [])
sent.clear()
b.handle_message(admin_msg("/vote"))
check("C6 /vote baru saat masih aktif ditolak + hasil ditampilkan",
      any(cid == ADMIN and "Masih ada voting yang dibuka" in t
          for cid, t, _ in sent)
      and any(cid == ADMIN and "📊 Hasil Voting" in t
              for cid, t, _ in sent))

# ================= D. voting pengguna =================
reset_files()
install_stubs()
build_draft_to_preview()
b.handle_callback(admin_query("vote:send"))
_pid = poll_id()
tg_calls.clear()
b.handle_callback(user_query(USER1, "vote:%s:0" % _pid))
_edits = [p for m, p in tg_calls if m == "editMessageText"]
check("D1 user vote A: 1 suara, pesan diedit tampil pilihan + jumlah live",
      b._load_votes()["polls"][0]["votes"] == {str(USER1): 0}
      and _edits and "✅ Pilihan kamu: A. Harga lebih murah" in _edits[-1].get("text", "")
      and "A. Harga lebih murah — 1 suara (100%)" in _edits[-1].get("text", ""),
      "edits=%r" % (_edits,))
tg_calls.clear()
b.handle_callback(user_query(USER1, "vote:%s:1" % _pid))
_edits = [p for m, p in tg_calls if m == "editMessageText"]
check("D2 user pindah ke B: tetap 1 suara, A 0 / B 1",
      b._load_votes()["polls"][0]["votes"] == {str(USER1): 1}
      and _edits and "✅ Pilihan kamu: B. Stok selalu ready" in _edits[-1].get("text", "")
      and "A. Harga lebih murah — 0 suara (0%)" in _edits[-1].get("text", "")
      and "B. Stok selalu ready — 1 suara (100%)" in _edits[-1].get("text", ""))
b.handle_callback(user_query(USER2, "vote:%s:1" % _pid))
check("D3 user kedua vote B: total 2 pemilih, B 2 suara (100%)",
      b._load_votes()["polls"][0]["votes"]
      == {str(USER1): 1, str(USER2): 1}
      and b._vote_counts(b._load_votes()["polls"][0]) == [0, 2])
sent.clear()
b.handle_callback(user_query(USER1, "vote:%s:9" % _pid))
check("D4 idx tidak valid ditolak, suara tidak berubah",
      any(cid == USER1 and t == "Pilihan tidak valid."
          for cid, t, _ in sent)
      and b._load_votes()["polls"][0]["votes"]
      == {str(USER1): 1, str(USER2): 1})
sent.clear()
b.handle_callback(user_query(USER1, "vote:VOTE-TIDAKADA:0"))
check("D5 poll tidak ditemukan diberitahu",
      any(cid == USER1 and t == "Voting tidak ditemukan."
          for cid, t, _ in sent))

# ================= E. hasil voting =================
reset_files()
install_stubs()
build_draft_to_preview()
b.handle_callback(admin_query("vote:send"))
_pid = poll_id()
b.handle_callback(user_query(USER1, "vote:%s:1" % _pid))
b.handle_callback(user_query(USER2, "vote:%s:1" % _pid))
b.handle_callback(user_query(USER3, "vote:%s:0" % _pid))
sent.clear()
b.show_vote_results(ADMIN)
_t, _kb = last_sent(ADMIN)
check("E1 hasil admin: pertanyaan, tiap pilihan jumlah + persen, total 3",
      _t is not None and "📊 Hasil Voting" in _t
      and "Status: Dibuka" in _t and "Total pemilih: 3" in _t
      and "A. Harga lebih murah — 1 suara (33%)" in _t
      and "B. Stok selalu ready — 2 suara (66%)" in _t
      and any(txt == "🔒 Tutup Voting" and cb == "vote:close"
              for txt, cb in kb_texts(_kb)),
      "got %r" % (_t,))
tg_calls.clear()
b.handle_callback(admin_query("vote:results"))
check("E2 tombol Hasil Voting dari panel mengedit pesan (editMessageText)",
      any(m == "editMessageText" and "📊 Hasil Voting" in (p.get("text") or "")
          for m, p in tg_calls))

# ================= F. tutup voting =================
reset_files()
install_stubs()
build_draft_to_preview()
b.handle_callback(admin_query("vote:send"))
_pid = poll_id()
b.handle_callback(user_query(USER1, "vote:%s:0" % _pid))
sent.clear()
tg_calls.clear()
b.handle_callback(admin_query("vote:close"))
_poll = b._load_votes()["polls"][0]
check("F1 tutup voting: status closed + admin dikabari + hasil tampil",
      _poll.get("status") == "closed" and _poll.get("closed_at")
      and any(cid == ADMIN and "🔒 Voting ditutup" in t
              for cid, t, _ in sent)
      and any(cid == ADMIN and "Status: Ditutup" in t
              for cid, t, _ in sent))
_votes_before = dict(_poll.get("votes") or {})
tg_calls.clear()
sent.clear()
b.handle_callback(user_query(USER3, "vote:%s:1" % _pid))
_edits = [p for m, p in tg_calls if m == "editMessageText"]
check("F2 vote setelah ditutup tidak dihitung, pengguna lihat hasil akhir",
      b._load_votes()["polls"][0]["votes"] == _votes_before
      and _edits and "🔒 Voting sudah ditutup." in _edits[-1].get("text", "")
      and "Hasil akhir" in _edits[-1].get("text", ""))
sent.clear()
b.handle_message(admin_msg("/vote"))
check("F3 setelah ditutup, /vote baru bisa mulai lagi",
      any(cid == ADMIN and "Ketik pertanyaan votingnya" in t
          for cid, t, _ in sent)
      and b.get_state(ADMIN).get("input") == "vote_question")

# ================= G. batal / ubah =================
reset_files()
install_stubs()
b.handle_message(admin_msg("/vote"))
b.handle_message(admin_msg("Pertanyaan batal?"))
b.handle_message(admin_msg("Pilihan A"))
sent.clear()
b.handle_callback(admin_query("vote:opt:cancel"))
check("G1 batal saat isi pilihan: draf bersih, tidak ada poll",
      any(cid == ADMIN and "dibatalkan" in t for cid, t, _ in sent)
      and b.get_state(ADMIN) == {}
      and b._load_votes().get("polls") == [])
reset_files()
install_stubs()
build_draft_to_preview()
sent.clear()
b.handle_callback(admin_query("vote:cancel"))
check("G2 batal di preview: tidak dikirim, draf bersih, tidak ada poll",
      any(cid == ADMIN and "tidak dikirim" in t for cid, t, _ in sent)
      and b.get_state(ADMIN) == {}
      and b._load_votes().get("polls") == [])
reset_files()
install_stubs()
build_draft_to_preview()
sent.clear()
b.handle_callback(admin_query("vote:edit"))
check("G3 Ubah di preview: kembali minta pilihan, draf utuh",
      any(cid == ADMIN and "Ketik pilihan C" in t for cid, t, _ in sent)
      and b.get_state(ADMIN).get("input") == "vote_option"
      and b.get_state(ADMIN).get("draft", {}).get("options")
      == ["Harga lebih murah", "Stok selalu ready"])

# ================= H. minimal pilihan =================
reset_files()
install_stubs()
b.handle_message(admin_msg("/vote"))
b.handle_message(admin_msg("Pertanyaan min?"))
b.handle_message(admin_msg("Cuma satu"))
sent.clear()
b.handle_callback(admin_query("vote:opt:done"))
check("H1 Selesai dengan 1 pilihan ditolak, tetap minta pilihan",
      any(cid == ADMIN and "Minimal 2 pilihan dulu" in t
          for cid, t, _ in sent)
      and b.get_state(ADMIN).get("input") == "vote_option")

# ================= I. panel admin =================
reset_files()
install_stubs()
sent.clear()
b.show_admin_panel(ADMIN)
_t, _kb = last_sent(ADMIN)
_btns = kb_texts(_kb)
check("I1 panel /admin ada tombol Buat Voting + Hasil Voting",
      _t is not None and "Panel Admin" in _t
      and any(txt == "🗳 Buat Voting" and cb == "vote:new"
              for txt, cb in _btns)
      and any(txt == "📊 Hasil Voting" and cb == "vote:results"
              for txt, cb in _btns),
      "got %r" % (_btns,))

# restore module-level file paths + admin id
for _k, _v in _ORIG.items():
    setattr(b, _k, _v)
reset_files()

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
