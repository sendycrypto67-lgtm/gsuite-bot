"""Tests mode bahasa Inggris (Sendy 11 Des 2026 20:08 WIB).

Mock-only, tanpa jaringan, tanpa API Telegram asli. Semua file data
di-pin ke /tmp. Jalankan: python3 test_language.py
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b
import giveaway_weekly as gw

PASS = []
FAIL = []


def check(name, cond, extra=""):
    if cond:
        PASS.append(name)
        print("PASS %s" % name)
    else:
        FAIL.append(name)
        print("FAIL %s %s" % (name, extra))


ID_USER = 424242
EN_USER = 434343

TMP_PREFS = "/tmp/test_language_prefs.json"
TMP_BAL = "/tmp/test_language_balances.json"
TMP_USERS = "/tmp/test_language_users.json"
TMP_ORDERS = "/tmp/test_language_orders.json"
TMP_SUB = "/tmp/test_language_subscriptions.json"
TMP_TESTI = "/tmp/test_language_testimonials.json"
for _f in (TMP_PREFS, TMP_BAL, TMP_USERS, TMP_ORDERS, TMP_SUB, TMP_TESTI):
    try:
        os.remove(_f)
    except Exception:
        pass
b.PREFS_FILE = TMP_PREFS
b.USER_BALANCES_FILE = TMP_BAL
b.USERS_FILE = TMP_USERS
b.ORDERS_FILE = TMP_ORDERS
b.SUBSCRIPTIONS_FILE = TMP_SUB
b.TESTIMONIALS_FILE = TMP_TESTI
b._LANG_CACHE.update({"path": None, "mtime": None, "map": {}})

sent = []
edits = []
tg_calls = []


def _cat():
    def p(pid, stock, price):
        return {"id": pid, "stock": stock, "raw_stock": stock,
                "available": True, "price_per_account": price}
    return [p("regular_1d", 1066, 150), p("regular_3d", 457, 350),
            p("regular_7d", 290, 550), p("hotmail", 275, 800),
            {"id": "gxp_gpy", "name": "GSuite X Payment GPY",
             "stock": 160, "raw_stock": 0, "available": True,
             "price_per_account": 1000, "pre_order": True}]


b.get_products = lambda force=False: [dict(p) for p in _cat()]
b.is_paused = lambda pid: False
b.get_user_balance = lambda cid: 0
b.load_users = lambda: {str(ID_USER): {"first_name": "Budi"},
                        str(EN_USER): {"first_name": "John"}}
b.bot_stats = lambda: (0, 0, 0, 0)
b.buyer_stats = lambda cid: (0, 0)
b.track_user = lambda *a, **k: None
b.clear_state = lambda cid: None
b.set_state = lambda cid, input_state=None, draft=None: None
b.get_state = lambda cid: {}
b.delete_message = lambda cid, mid: {"ok": True}


def _fake_tg_call(method, params=None, timeout=30, **kw):
    tg_calls.append((method, params or {}))
    return {"ok": True, "result": {"message_id": 99}}


b.tg_call = _fake_tg_call


def flat(kb):
    return [(btn.get("text"), btn.get("callback_data"))
            for row in (kb or {}).get("inline_keyboard") or []
            for btn in row]


def rows_of(kb):
    return [[(btn.get("text"), btn.get("callback_data")) for btn in row]
            for row in (kb or {}).get("inline_keyboard") or []]


def cb(data, cid):
    b.handle_callback({"id": "q1", "data": data,
                       "message": {"message_id": 5, "chat": {"id": cid}},
                       "from": {"id": cid, "username": "user",
                                "first_name": "User"}})


# ---------- 1. default ID, pilih EN tersimpan + tahan muat ulang ----------
check("L1 default bahasa Indonesia untuk pengguna baru/lama",
      b.user_lang(ID_USER) == "id" and b.user_lang(999999) == "id")
check("L2 channel selalu ID, admin default ID tapi bisa ganti EN (Sendy 11 Des 2026)",
      b.user_lang(-1005769320316) == "id"
      and b.user_lang(b.ADMIN_CHAT_ID or 424242) == "id")
_admin_id = b.ADMIN_CHAT_ID or 424242
b.save_pref(_admin_id, "lang", "en")
b._LANG_CACHE.update({"path": None, "mtime": None, "map": {}})
check("L2b admin pilih EN benar-benar pindah Inggris, tidak mental",
      b.user_lang(_admin_id) == "en")
b.save_pref(_admin_id, "lang", "id")
b._LANG_CACHE.update({"path": None, "mtime": None, "map": {}})
b.save_pref(EN_USER, "lang", "en")
b._LANG_CACHE.update({"path": None, "mtime": None, "map": {}})
check("L3 pilihan EN tersimpan di prefs dan terbaca sesudah cache kosong (tahan restart)",
      b.user_lang(EN_USER) == "en"
      and json.load(open(TMP_PREFS))[str(EN_USER)]["lang"] == "en")
check("L4 prefs lain tidak rusak saat simpan bahasa",
      b.get_prefs(EN_USER).get("domain") == "otomatis")

# ---------- 2. kamus kunci ----------
check("L5 kunci hilang di EN jatuh ke ID, tidak crash, bukan kunci mentah",
      b.t(EN_USER, "menu_order") == "◈ Order")
_saved = b.STRINGS["en"].pop("menu_balance")
try:
    check("L5b kunci EN dihapus -> jatuh ke teks ID",
          b.t(EN_USER, "menu_balance") == "💰 Saldo Saya")
finally:
    b.STRINGS["en"]["menu_balance"] = _saved
_ph = lambda s: sorted(re.findall(r"\{(\w+)\}", s))
check("L6 placeholder ID/EN cocok untuk semua kunci",
      all(_ph(b.STRINGS["id"][k]) == _ph(b.STRINGS["en"].get(k, ""))
          for k in b.STRINGS["id"]),
      repr([k for k in b.STRINGS["id"]
            if _ph(b.STRINGS["id"][k]) != _ph(b.STRINGS["en"].get(k, ""))]))
check("L7 semua kunci ID punya versi EN",
      set(b.STRINGS["id"]) <= set(b.STRINGS["en"]),
      repr(set(b.STRINGS["id"]) - set(b.STRINGS["en"])))

# ---------- 3. beranda + menu dua bahasa ----------
text_id = b.welcome_text(ID_USER, "budi", _cat())
check("L8 beranda ID persis seperti sebelum fitur (Saldo Saya, Regular 1 HARI, Harga)",
      "◈ Saldo Saya:" in text_id and "Regular 1 HARI: <b>1.066</b>" in text_id
      and "✦ Harga" in text_id and "Regular mulai" in text_id, text_id)
text_en = b.welcome_text(EN_USER, "john", _cat())
check("L9 beranda EN: My Balance, Regular 1 DAY, Stock, Prices, /account",
      "Hello John" in text_en and "◈ My Balance:" in text_en
      and "Regular 1 DAY: <b>1.066</b>" in text_en
      and "Regular 3 DAYS" in text_en and "Regular 7 DAYS" in text_en
      and "✦ Stock" in text_en and "✦ Prices" in text_en
      and "Regular from" in text_en and "/account" in text_en
      and "Saldo" not in text_en and "HARI" not in text_en, text_en)
_rows_id = rows_of(b.main_menu_keyboard(ID_USER, products=_cat()))
check("L10 menu ID: baris [Akun Saya | Bahasa / Language]",
      [("👤 Akun Saya", "account"), ("🌐 Bahasa / Language", "language")]
      in _rows_id, repr(_rows_id))
_rows_en = rows_of(b.main_menu_keyboard(EN_USER, products=_cat()))
check("L11 menu EN: My Balance, Subscription, [My Account | Language], Account Settings",
      [("👤 My Account", "account"), ("🌐 Language", "language")] in _rows_en
      and ("💰 My Balance", "saldo") in flat(b.main_menu_keyboard(EN_USER, products=_cat()))
      and ("🔁 Subscription", "sub:list") in flat(b.main_menu_keyboard(EN_USER, products=_cat()))
      and ("⚙️ Account Settings", "settings") in flat(b.main_menu_keyboard(EN_USER, products=_cat())),
      repr(_rows_en))
check("L12 callback lama tidak berubah, hanya tambah language",
      [cb_ for _, cb_ in flat(b.main_menu_keyboard(ID_USER, products=_cat()))]
      == ["order", "preorder_list", "saldo", "sub:list", "info", "account", "language",
          "settings", "giveaway"])

# ---------- 4. layar Bahasa + callback pilih ----------
tg_calls.clear()
cb("language", ID_USER)
_edit = [p for m, p in tg_calls if m == "editMessageText"]
check("L13 layar Bahasa: judul dwibahasa, centang di Indonesia, tombol kembali",
      _edit and "🌐 Pilih Bahasa / Choose Language" in _edit[-1]["text"]
      and ("🇮🇩 Bahasa Indonesia ✅", "lang:id")
      in flat(_edit[-1]["reply_markup"])
      and ("🇬🇧 English", "lang:en") in flat(_edit[-1]["reply_markup"])
      and ("« Kembali", "menu") in flat(_edit[-1]["reply_markup"]),
      repr(_edit[-1] if _edit else tg_calls))
cb("lang:en", ID_USER)
check("L14 callback lang:en menyimpan pilihan",
      b.user_lang(ID_USER) == "en")
cb("lang:id", ID_USER)
check("L15 callback lang:id mengembalikan ke Indonesia",
      b.user_lang(ID_USER) == "id")

# ---------- 5. jaring frasa jalur kirim ----------
check("L16 frasa: layar saldo ID -> EN utuh",
      "Your balance:" in b.translate_text_en("Saldo kamu: Rp0")
      and "Choose a top-up amount below" in b.translate_text_en(
          "Pilih nominal top up di bawah, scan QRIS-nya, saldo masuk\n"
          "otomatis begitu bayar."))
check("L17 email/username/URL/blok kode tidak disentuh",
      b.translate_text_en("akun123@geieml.my.id @Sennn_67 "
                          "https://t.me/bahangarapan_channel")
      == "akun123@geieml.my.id @Sennn_67 https://t.me/bahangarapan_channel"
      and "<pre>79501</pre>" in b.translate_text_en(
          "💰 Total Bayar (Rp):\n<pre>79501</pre>")
      and "Total to Pay" in b.translate_text_en("💰 Total Bayar (Rp):"))
tg_calls.clear()
b.send_message(EN_USER, "💰 Saldo Saya\n\nSaldo kamu: Rp0",
               reply_markup=b.inline_keyboard(
                   [[("« Kembali", "menu", "primary")]]))
_p = [p for m, p in tg_calls if m == "sendMessage"][-1]
check("L18 send_message ke EN: teks + tombol diterjemahkan, callback tetap",
      "My Balance" in _p["text"] and "Your balance:" in _p["text"]
      and flat(_p["reply_markup"]) == [("« Back", "menu")], repr(_p))
tg_calls.clear()
b.send_message(ID_USER, "💰 Saldo Saya\n\nSaldo kamu: Rp0",
               reply_markup=b.inline_keyboard(
                   [[("« Kembali", "menu", "primary")]]))
_p = [p for m, p in tg_calls if m == "sendMessage"][-1]
check("L19 send_message ke ID: persis sama, tidak berubah",
      _p["text"] == "💰 Saldo Saya\n\nSaldo kamu: Rp0"
      and flat(_p["reply_markup"]) == [("« Kembali", "menu")], repr(_p))
if b.ADMIN_CHAT_ID:
    tg_calls.clear()
    b.send_message(b.ADMIN_CHAT_ID, "Saldo kamu: Rp0")
    _p = [p for m, p in tg_calls if m == "sendMessage"][-1]
    check("L20 teks ke admin tidak diterjemahkan",
          _p["text"] == "Saldo kamu: Rp0")

# ---------- 6. layar-layar utama EN tidak menyisakan Indonesia ----------
_ID_WORDS = ["Saldo Saya", "Akun Saya", "Kembali", "Langganan",
             "Riwayat", "Testimoni", "Pengaturan", "Pilih", "Jumlah",
             "Durasi", "Harga", "Bayar", "Habis", "Dijeda", "Pesanan",
             "kamu", "untuk", "dengan", "tidak", "sudah", "belum"]


def screen_en(fn, *args):
    tg_calls.clear()
    fn(EN_USER, *args, message={"message_id": 5,
                                "chat": {"id": EN_USER}})
    texts = []
    for m, p in tg_calls:
        if m in ("editMessageText", "sendMessage"):
            texts.append(p.get("text") or "")
            texts += [t for t, _ in flat(p.get("reply_markup"))]
    return "\n".join(texts)


for _name, _fn, _args in [
        ("saldo", b.show_saldo, ()),
        ("akun", b.show_account, ()),
        ("langganan", b.show_subscriptions, ()),
        ("info", lambda cid, message=None: b.show_info(cid, "john", message=message), ()),
        ("giveaway", b.show_giveaway, ()),
        ("riwayat", b.show_riwayat, ()),
        ("setting", b.show_settings, ()),
        ("order menu", b.show_order_menu, ()),
        ("preorder list", b.show_preorder_list, ()),
        ("testimoni", b.testi_show_list, ()),
]:
    _txt = screen_en(_fn, *_args)
    _left = [w for w in _ID_WORDS if re.search(r"(?<![A-Za-z])%s(?![A-Za-z])" % w, _txt)]
    check("L21 layar EN bersih: %s" % _name, not _left,
          "sisa %r di:\n%s" % (_left, _txt[:600]))

# ---------- 7. broadcast + giveaway EN ----------
check("L22 template broadcast EN ada (ready/habis/pagi/1 hari)",
      len(b.STOCK_READY_TEMPLATES_EN) >= 3
      and len(b.MORNING_TEMPLATES_EN) >= 3
      and "RESTOCKED" in b.RESTOCK_1D_ABUNDANT_TEXT_EN
      and "OUT OF STOCK" in b.STOCK_EMPTY_TEMPLATES_EN[0])
_ann_en = gw.build_announcement_text_en("@john", "GW-TEST", 18,
                                        trx_id="RS-TEST",
                                        draw_date="11 Dec 2026")
check("L23 pengumuman giveaway EN: pemenang, bukti, undian berikut",
      "Daily Giveaway Winner" in _ann_en and "@john" in _ann_en
      and "Draw Proof" in _ann_en and "Participants: 18" in _ann_en
      and "next draw is tomorrow" in _ann_en, _ann_en)
_got = {}
_ok, _fail = gw.broadcast_announcement(
    "teks ID", users={str(ID_USER): {}, str(EN_USER): {}},
    sender=lambda cid, txt: _got.update({cid: txt}) or True,
    en_text="EN text",
    prefs={str(EN_USER): {"lang": "en"}, str(ID_USER): {"lang": "id"}})
check("L24 broadcast giveaway per bahasa penerima",
      _got.get(EN_USER) == "EN text" and _got.get(ID_USER) == "teks ID",
      repr(_got))

print("\nTOTAL PASS %d FAIL %d" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
