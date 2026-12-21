"""Tests for the combined 5 Dec 2026 deploy package (Sendy, 5 Des 2026):
GXP push (menu top button, order-screen colors, banner + confetti
effect), Hotmail order-screen fix (below minimum = Habis, not green
with a stock number), repeat-failure + stock-anomaly admin alerts.
Mock-based, no network, no Telegram. Run: python3 test_gxp_push.py
"""
import json
import os
import sys
import time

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


CHAT = 999002

CATALOG = [
    {"id": "regular_1d", "name": "Regular 1 Hari", "stock": 3000,
     "raw_stock": 3000, "available": True, "price_per_account": 150},
    {"id": "regular_3d", "name": "Regular 3 Hari", "stock": 1000,
     "raw_stock": 1000, "available": True, "price_per_account": 350},
    {"id": "regular_7d", "name": "Regular 7 Hari", "stock": 600,
     "raw_stock": 600, "available": True, "price_per_account": 550},
    {"id": "hotmail", "name": "Hotmail", "stock": 156,
     "raw_stock": 275, "available": True, "price_per_account": 800},
    {"id": "gxp_gpy", "name": "GSuite X Payment GPY", "stock": 0,
     "raw_stock": 0, "available": True, "price_per_account": 1000,
     "pre_order": True},
]

edits = []
sent = []


def kb_rows(kb):
    return [[(btn.get("text"), btn.get("callback_data"), btn.get("style"))
             for btn in row] for row in kb.get("inline_keyboard", [])]


# ---------- menu utama: dirapikan (Sendy 7 Des 2026 22:00 WIB) ----------
# Tombol GXP DIHAPUS dari beranda (GXP tetap ada di layar Order);
# beranda tinggal 5 tombol: Order, Saldo Saya, Langganan,
# Info, Akun Saya (Ajak Teman dihapus 9 Des 2026; tukar
# Testimoni/Langganan, Sendy 8 Des 2026).
# Tanpa katalog yang dipasok, Pre-Order tidak tampil.
_kb = b.main_menu_keyboard(CHAT)
_rows = kb_rows(_kb)
_flat = [btn for row in _rows for btn in row]
check("menu: TIDAK ada lagi tombol GXP di beranda (pindah ke layar Order)",
      not any(cb == "order_gxp" for _, cb, _ in _flat), repr(_rows))
check("menu: beranda 5 tombol callback (Order, Saldo, Info, Setting Akun, Giveaway)",
      [cb for _, cb, _ in _flat if cb] == ["order", "saldo", "info",
                                     "settings", "giveaway"],
      repr(_rows))
check("menu: tombol TopNod DIHAPUS (Sendy 11 Des 2026 04:07 WIB: jasa ditutup total)",
      not any(text == "🎡 TopNod" for text, _, _ in _flat)
      and _rows[-1] == [("🎁 Giveaway", "giveaway", "primary")],
      repr(_rows))
check("menu: baris pertama Beli hijau",
      _rows[0] == [("⚡ Beli", "order", "success")], repr(_rows[0]))

# ---------- layar Order: GXP satu-satunya hijau, Hotmail biru ----------
def _order_rows(hot_stock):
    prods = [dict(p) for p in CATALOG]
    for p in prods:
        if p["id"] == "hotmail":
            p["stock"] = hot_stock
    return kb_rows(b._order_menu_keyboard(prods))


_rows156 = _order_rows(156)
check("order: Hotmail stok 156 (< min 200) tampil Habis, bukan angka",
      _rows156[1] == [("◇ HOTMAIL/OUTLOOK (Habis)", "order_hotmail", "primary")],
      repr(_rows156[1]))
check("order: Regular dan GXP hijau, gaya sama",
      _rows156[2] == [("◇ GSUITE SPECIAL (SUPPORT PAYMENT)", "order_gxp", "success")]
      and _rows156[0][0][2] == _rows156[2][0][2] == "success"
      and sum(1 for row in _rows156 for btn in row if btn[2] == "success") == 2,
      repr(_rows156))
check("order: GSuite Regular hijau paling atas",
      _rows156[0] == [("◇ GSuite Regular (Paling Laris) 🔥", "order_gsuite", "success")], repr(_rows156[0]))
check("order: Gacha di bawah Special (22 Des 2026)",
      _rows156[3] == [("◇ GSuite Gacha 0,5-10 Hari — Rp320/akun", "order_gacha", "primary")],
      repr(_rows156[3]))
_rows275 = _order_rows(275)
check("order: Hotmail stok 275 (>= min 200) tampil angka, tetap biru",
      _rows275[1] == [("◇ HOTMAIL/OUTLOOK (stok 275)", "order_hotmail", "primary")],
      repr(_rows275[1]))
check("order: efek confetti yang dipakai = id yang dites live 5 Des",
      b.ORDER_BANNER_EFFECT_ID == "5046509860389126442")
check("order: file banner = order_banner.jpg",
      b.ORDER_BANNER_FILE == "order_banner.jpg"
      and os.path.isfile(os.path.join(os.path.dirname(
          os.path.abspath(b.__file__)), "order_banner.jpg")))

# ---------- layar Order dengan banner ----------
_real_send_photo_cached = b.send_photo_cached
deleted = []
photo_calls = []
order_fallback = []
b.get_products = lambda force=False: [dict(p) for p in CATALOG]
b.delete_message = lambda cid, mid: deleted.append(mid) or {"ok": True}
b.send_photo_cached = lambda cid, path, caption=None, reply_markup=None, **kw: (
    photo_calls.append((cid, os.path.basename(path), caption, kw.get("message_effect_id"),
                        reply_markup)) or {"ok": True, "result": {"message_id": 77}})
b.show_order_menu = lambda cid, message=None: order_fallback.append(cid) or {"ok": True}

deleted.clear(); photo_calls.clear(); order_fallback.clear()
b.show_order_menu_with_banner(CHAT, message={"message_id": 55})
check("banner: pesan menu lama dihapus dulu",
      deleted == [55], repr(deleted))
check("banner: foto order_banner.jpg dikirim dengan efek confetti",
      len(photo_calls) == 1 and photo_calls[0][1] == "order_banner.jpg"
      and photo_calls[0][3] == "5046509860389126442", repr(photo_calls))
check("banner: caption Order + daftar harga lengkap + keyboard layar Order ikut",
      photo_calls[0][2].startswith("◈ Order")
      and "◇ Regular 1 Hari: <b>Rp240</b>" in photo_calls[0][2]
      and "GSuite Special (Support Payment)" in photo_calls[0][2]
      and photo_calls[0][4] is not None, repr(photo_calls))
check("banner: sukses -> tidak fallback ke teks",
      order_fallback == [])

# Kirim banner gagal -> fallback layar Order teks.
b.send_photo_cached = lambda cid, path, caption=None, reply_markup=None, **kw: {
    "ok": False, "description": "file tidak ada"}
deleted.clear(); photo_calls.clear(); order_fallback.clear()
b.show_order_menu_with_banner(CHAT, message={"message_id": 56})
check("banner: gagal kirim -> fallback layar Order teks",
      order_fallback == [CHAT], repr(order_fallback))

# ---------- send_photo_cached meneruskan message_effect_id ----------
b.send_photo_cached = _real_send_photo_cached
_tg_calls = []
_orig_cache = b._PHOTO_FILE_ID_CACHE
_tmp_cache = "/tmp/test_gxp_push_photo_ids.json"
with open(_tmp_cache, "w") as _f:
    json.dump({"test.jpg": "FILEID123"}, _f)
b._PHOTO_FILE_ID_CACHE = _tmp_cache
b.tg_call = lambda method, body=None: _tg_calls.append(body) or {
    "ok": True, "result": {"message_id": 1}}
b.send_photo_cached(CHAT, "/tmp/test.jpg",
                    message_effect_id="5046509860389126442")
check("effect: file_id path meneruskan message_effect_id ke Telegram",
      len(_tg_calls) == 1
      and _tg_calls[0].get("message_effect_id") == "5046509860389126442"
      and _tg_calls[0].get("photo") == "FILEID123", repr(_tg_calls))
# Efek tidak valid -> coba lagi tanpa efek.
_tg_calls.clear()
_calls = {"n": 0}


def _tg_flaky(method, body=None):
    _tg_calls.append(dict(body or {}))
    _calls["n"] += 1
    if _calls["n"] == 1:
        return {"ok": False, "description": "Bad Request: message effect not found"}
    return {"ok": True, "result": {"message_id": 2}}


b.tg_call = _tg_flaky
b.send_photo_cached(CHAT, "/tmp/test.jpg",
                    message_effect_id="5066970843586925436")
check("effect: efek tidak valid -> retry tanpa efek",
      len(_tg_calls) == 2
      and _tg_calls[0].get("message_effect_id") == "5066970843586925436"
      and "message_effect_id" not in _tg_calls[1], repr(_tg_calls))
b._PHOTO_FILE_ID_CACHE = _orig_cache
if os.path.exists(_tmp_cache):
    os.remove(_tmp_cache)

# ---------- show_hotmail_intro di bawah minimum ----------
edits.clear()
b.edit_nav = lambda cid, message, text, reply_markup=None, parse_mode=None, **kw: (
    edits.append((cid, text, reply_markup)) or {"ok": True})
b.get_products = lambda force=False: [dict(p) for p in CATALOG]  # hotmail 156
b.show_hotmail_intro(CHAT)
_hot_text = edits[-1][1] if edits else ""
_hot_kb = kb_rows(edits[-1][2]) if edits else []
check("hotmail intro: stok 156 tampil Habis",
      "❌ Habis" in _hot_text, repr(_hot_text))
check("hotmail intro: di bawah min hanya tombol Kembali",
      _hot_kb == [[("« Kembali", "order", "primary")]], repr(_hot_kb))
check("hotmail intro: tidak ada tombol jumlah 200",
      "ohq:200" not in json.dumps(edits[-1][2], ensure_ascii=False))

# ---------- alert pembeli gagal 2x ----------
_now = int(time.time())
_tmp_alerts = "/tmp/test_gxp_push_repeat.json"
if os.path.exists(_tmp_alerts):
    os.remove(_tmp_alerts)
b._REPEAT_FAIL_ALERT_FILE = _tmp_alerts
b.ADMIN_CHAT_ID = 581445854
sent.clear()
b.send_message = lambda cid, text, **kw: sent.append((cid, text)) or {"ok": True}


def _orders_with(n_fail):
    orders = []
    for i in range(n_fail):
        orders.append({"order_id": "GSB-FAIL-%d" % i, "buyer_chat_id": 111,
                       "buyer_username": "gagalduakali",
                       "status": "refunded", "created_at": _now - 3600})
    orders.append({"order_id": "GSB-OK-1", "buyer_chat_id": 111,
                   "status": "done", "created_at": _now - 3600})
    return orders


b.load_orders = lambda: _orders_with(1)
b._maybe_alert_repeat_failure({"order_id": "GSB-FAIL-0", "buyer_chat_id": 111,
                               "buyer_username": "gagalduakali"})
check("repeat: gagal 1x -> tidak ada alert",
      sent == [], repr(sent))
b.load_orders = lambda: _orders_with(2)
b._maybe_alert_repeat_failure({"order_id": "GSB-FAIL-1", "buyer_chat_id": 111,
                               "buyer_username": "gagalduakali"})
check("repeat: gagal 2x dalam 24 jam -> alert ke admin",
      len(sent) == 1 and sent[0][0] == 581445854
      and "gagalduakali" in sent[0][1] and "2x" in sent[0][1], repr(sent))
b._maybe_alert_repeat_failure({"order_id": "GSB-FAIL-1", "buyer_chat_id": 111,
                               "buyer_username": "gagalduakali"})
check("repeat: alert kedua di hari yang sama ditekan (throttle)",
      len(sent) == 1, repr(sent))
if os.path.exists(_tmp_alerts):
    os.remove(_tmp_alerts)

# ---------- anomali stok ke admin: DIMATIKAN (Sendy 6 Des 2026 03:30 WIB) ----------
# Notifikasi anomali dimatikan — Pengaman Maintenance ala bot MM sudah
# menjaga. Fungsi tetap ada tapi langsung kembali tanpa kirim apa pun.
_tmp_ceiling = "/tmp/test_gxp_push_ceiling.json"
if os.path.exists(_tmp_ceiling):
    os.remove(_tmp_ceiling)
b.STOCK_CEILING_FILE = _tmp_ceiling
b._STOCK_CEILING_CACHE["at"] = 0
b._STOCK_CEILING_CACHE["data"] = {}
sent.clear()
b.load_balance_snapshot = lambda: 100000  # cukup untuk min 10 (100000//150)
b._STOCK_ANOMALY_ALERT_AT.clear()
_prod = {"id": "regular_1d", "name": "Regular 1 Hari", "stock": 0,
         "raw_stock": 500, "available": True, "price_per_account": 150}
b.record_stock_ceiling("regular_1d", 0)
b._check_stock_anomaly([_prod])
check("anomali dimatikan: tampil Habis padahal raw 500 + saldo cukup -> TIDAK ada alert",
      sent == [], repr(sent))
b._check_stock_anomaly([_prod])
check("anomali dimatikan: panggil dua kali -> tetap tidak ada alert",
      sent == [], repr(sent))
if os.path.exists(_tmp_ceiling):
    os.remove(_tmp_ceiling)

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
