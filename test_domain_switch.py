"""Tests for the per-domain stock cap + domain-switch offer
(Sendy, 7 Des 2026 12:24 WIB).
Mock-based, no network, no Telegram, no RDP.
Run: python3 test_domain_switch.py

Incident (7 Des 2026 12:15 WIB, order -009, haranasX): Regular 1 Hari
x50 dibayar Rp9.526 lalu gagal di supplier dan jadi Pre-Order.
Error MM: "Stok Regular 1 Hari di galrut.com tidak cukup (tersedia 5)."
Lima menit kemudian kaelhub22 order PERSIS sama (1 Hari x50,
Rp9.525) BERHASIL — karena domainnya otomatis, supplier pilihkan
geieml.my.id yang stoknya cukup. Jadi masalahnya ada di DUA sisi:
- Stok supplier terpecah per domain: total katalog 645 terlihat
  melimpah, tapi satu domain bisa kering (galrut.com cuma 5).
- Bot tidak menghindar dari domain yang kering: sapuan PO mencoba
  domain yang sama tiap menit, dan gerbang bayar tidak tahu domain
  pilihan pembeli sudah terbukti kering.

Catatan: angka stock_by_email_style (acak 20) TIDAK bisa dipakai
sebagai patokan — setelah kaelhub22 beli 50 akun acak, angkanya tetap
20. Jadi perbaikan ini TIDAK memakai angka itu (percobaan pertama
yang memakainya dibatalkan sebelum deploy).

Fix:
- note_mm_out_of_stock: error yang menyebut satu domain dicatat
  sebagai batas DOMAIN itu (domain_caps.json, TTL 12 jam), bukan
  batas tipe (aturan 6 Des 2026 18:28 WIB tetap berlaku).
- _domain_cap_blocks: gerbang bayar menahan order yang mengunci
  domain yang sudah terbukti kering untuk jumlah itu (diperlakukan
  seperti stok habis: popup + layar Habis + Pre-Order). Pembeli
  domain otomatis tidak kena.
- _maybe_offer_domain_switch: PO yang macet karena domain kering
  ditawari pindah ke Otomatis SATU kali (tombol Ganti / Tetap tunggu).
  Kalau mau, sapuan berikut buatkan akun dari domain lain; kalau
  tetap ngotot, PO tetap antre seperti biasa (Sendy 12:24 WIB).
- clear_domain_cap: order berhasil di satu domain menghapus batas
  domain itu.

Perubahan 7 Des 2026 13:03 WIB (order -012, Sendy: "Aku muak"):
cap domain berlaku untuk SEMUA tipe di domain itu, bukan per tipe.
Bukti: galrut.com gagal acak (order -009, 12:29) dan urut (order
-012, 13:01) dengan angka SAMA "tersedia 5" — jadi 'tersedia N' dari
MM adalah stok DOMAIN itu. Dulu kuncinya per tipe, jadi cap acak
tidak menahan order urut di domain yang sama dan pembeli kedua
tetap bayar Rp4.401 lalu gagal dan jadi PO (akhirnya done juga
25 akun dari tells.my.id setelah terima tawaran pindah domain,
tapi pembeli sempat gagal dulu — itulah yang membuat Sendy muak).
Sekarang satu cap menahan semua tipe di domain itu.
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

# Pin semua file data ke /tmp supaya tes tidak pernah menyentuh data asli.
b.USER_BALANCES_FILE = "/tmp/test_domain_switch_balances.json"
b.REFERRALS_FILE = "/tmp/test_domain_switch_referrals.json"
b.SUBSCRIPTIONS_FILE = "/tmp/test_domain_switch_subs.json"
b.VOUCHERS_FILE = "/tmp/test_domain_switch_vouchers.json"
b.POINTS_FILE = "/tmp/test_domain_switch_points.json"
b.DAILY_COUNT_FILE = "/tmp/test_domain_switch_daily.json"
b.DAILY_CREATE_COUNT_FILE = "/tmp/test_domain_switch_daily_create.json"
b.STOCK_CEILING_FILE = "/tmp/test_domain_switch_ceiling.json"
b.DOMAIN_CAP_FILE = "/tmp/test_domain_switch_domain_caps.json"
b.ORDERS_FILE = "/tmp/test_domain_switch_orders.json"
b.USERS_FILE = "/tmp/test_domain_switch_users.json"
b.BALANCE_FILE = "/tmp/test_domain_switch_balance.json"
b.STOCK_FILE = "/tmp/test_domain_switch_stock.json"
b.PREFS_FILE = "/tmp/test_domain_switch_prefs.json"
b.STATES_FILE = "/tmp/test_domain_switch_states.json"
for _f in (b.STOCK_CEILING_FILE, b.DOMAIN_CAP_FILE, b.ORDERS_FILE,
           b.USERS_FILE, b.BALANCE_FILE, b.STOCK_FILE, b.PREFS_FILE,
           b.STATES_FILE, b.USER_BALANCES_FILE,
           b.REFERRALS_FILE):
    try:
        os.remove(_f)
    except OSError:
        pass

# Mock Telegram: tidak ada HTTP sungguhan.
_SENT = []
_EDITED = []
b.tg_call = lambda method, body=None, **kw: _SENT.append((method, body)) or {"ok": True, "result": {"message_id": 1}}
_ORIG_SEND = b.send_message


def _mock_send(chat_id, text, **kw):
    _SENT.append(("sendMessage", {"chat_id": chat_id, "text": text,
                                  "reply_markup": kw.get("reply_markup")}))
    return {"ok": True, "result": {"message_id": 1}}


def _mock_edit(chat_id, message_id, text, **kw):
    _EDITED.append((chat_id, message_id, text))
    return {"ok": True}


b.send_message = _mock_send
b.edit_message = _mock_edit

PASS = []
FAIL = []


def check(name, cond, extra=""):
    if cond:
        PASS.append(name)
        print("PASS %s" % name)
    else:
        FAIL.append(name)
        print("FAIL %s %s" % (name, extra))


def _fresh_caps():
    b._DOMAIN_CAP_CACHE["at"] = 0
    b._DOMAIN_CAP_CACHE["data"] = {}
    try:
        os.remove(b.DOMAIN_CAP_FILE)
    except OSError:
        pass


def _fresh_ceiling():
    b._STOCK_CEILING_CACHE["at"] = 0
    b._STOCK_CEILING_CACHE["data"] = {}
    try:
        os.remove(b.STOCK_CEILING_FILE)
    except OSError:
        pass


BUYER = 8680316527
ORDER = {
    "order_id": "GSB-20261207-121457-089A_00E1-009",
    "buyer_chat_id": BUYER,
    "buyer_username": "haranasX",
    "product": "regular_1d",
    "product_name": "GSuite Regular 1 Hari",
    "quantity": 50,
    "tipe": "acak",
    "tipe_selected": "urut",
    "domain": "galrut.com",
    "status": "preorder_waiting",
    "po_regular": True,
    "pay_total": 9525,
}


def _save_order(order):
    b._save_json(b.ORDERS_FILE, [dict(order)])


# --- 1. Domain cap: record / get / clear / TTL ---
_fresh_caps()
b.record_domain_cap("regular_1d", "galrut.com", 5)
check("cap tercatat 5", b.get_domain_cap("regular_1d", "galrut.com") == 5)
check("cap domain lain None",
      b.get_domain_cap("regular_1d", "geieml.my.id") is None)
check("cap berlaku untuk SEMUA tipe di domain itu (bukan per tipe)",
      b.get_domain_cap("regular_1d", "galrut.com") == 5)
check("cap produk lain None",
      b.get_domain_cap("regular_3d", "galrut.com") is None)
b.clear_domain_cap("regular_1d", "galrut.com")
check("cap terhapus setelah clear",
      b.get_domain_cap("regular_1d", "galrut.com") is None)

_fresh_caps()
b.record_domain_cap("regular_1d", "galrut.com", 5)
_caps = b.load_domain_caps()
_caps["regular_1d:galrut.com"]["at"] = int(time.time()) - 13 * 3600
b._save_domain_caps(_caps)
check("cap basi 13 jam -> None",
      b.get_domain_cap("regular_1d", "galrut.com") is None)

# --- 2. note_mm_out_of_stock: error domain -> cap domain, BUKAN ceiling ---
_fresh_caps()
_fresh_ceiling()
b.note_mm_out_of_stock(
    "regular_1d", "out_of_stock",
    "out_of_stock Stok Regular 1 Hari di galrut.com tidak cukup (tersedia 5).",
    "acak", 645)
check("error domain: cap domain 5",
      b.get_domain_cap("regular_1d", "galrut.com") == 5)
check("error domain: TIDAK ada batas tipe",
      b.get_stock_ceiling("regular_1d", "acak") is None)

_fresh_caps()
_fresh_ceiling()
b.note_mm_out_of_stock(
    "regular_1d", "out_of_stock",
    "out_of_stock Stok Regular 1 Hari tidak cukup (tersedia 6).",
    "acak", 11)
check("error umum: batas tipe 6",
      b.get_stock_ceiling("regular_1d", "acak") == 6)
check("error umum: TIDAK ada cap domain",
      b.get_domain_cap("regular_1d", "galrut.com") is None)

# --- 3. _domain_cap_blocks ---
_fresh_caps()
b.record_domain_cap("regular_1d", "galrut.com", 5)
check("blokir: qty 50 > cap 5",
      b._domain_cap_blocks("regular_1d", "galrut.com", 50) is True)
check("lolos: qty 5 == cap 5",
      b._domain_cap_blocks("regular_1d", "galrut.com", 5) is False)
check("blokir: qty 6 > cap 5",
      b._domain_cap_blocks("regular_1d", "galrut.com", 6) is True)
check("lolos: domain otomatis tidak kena",
      b._domain_cap_blocks("regular_1d", "otomatis", 50) is False)
check("lolos: domain lain tidak kena",
      b._domain_cap_blocks("regular_1d", "geieml.my.id", 50) is False)
check("lolos: domain tanpa cap tidak kena",
      b._domain_cap_blocks("regular_1d", "kutleas.com", 50) is False)
check("lolos: Hotmail bukan Regular",
      b._domain_cap_blocks("hotmail", "galrut.com", 500) is False)

# --- 4. Tawaran pindah domain ---
_fresh_caps()
_save_order(ORDER)
_SENT.clear()
ok = b._maybe_offer_domain_switch(
    dict(ORDER), "out_of_stock",
    "out_of_stock Stok Regular 1 Hari di galrut.com tidak cukup (tersedia 5).")
check("tawaran terkirim", ok is True)
check("satu pesan tawaran", len(_SENT) == 1, str(len(_SENT)))
_text = _SENT[0][1]["text"]
check("teks sebut domain + jumlah + tersedia",
      "galrut.com" in _text and "50" in _text and "5" in _text, _text[:120])
_kb = _SENT[0][1]["reply_markup"]
_flat = [item for row in _kb["inline_keyboard"] for item in row]
check("dua tombol: auto + tetap",
      any("po_domain:auto:" in i.get("callback_data", "") for i in _flat)
      and any("po_domain:keep:" in i.get("callback_data", "") for i in _flat))
_saved = b.find_order(b.load_orders(), ORDER["order_id"])
check("flag domain_offer_sent", _saved.get("domain_offer_sent") is True)
_SENT.clear()
ok2 = b._maybe_offer_domain_switch(
    dict(ORDER), "out_of_stock",
    "out_of_stock Stok Regular 1 Hari di galrut.com tidak cukup (tersedia 5).")
check("tawaran kedua tidak dikirim (satu kali saja)", ok2 is False and not _SENT)

# Error domain lain -> tidak ada tawaran.
_save_order(ORDER)
_SENT.clear()
ok3 = b._maybe_offer_domain_switch(
    dict(ORDER), "out_of_stock",
    "out_of_stock Stok Regular 1 Hari di kutleas.com tidak cukup (tersedia 2).")
check("error domain lain: tidak ada tawaran", ok3 is False and not _SENT)

# Domain otomatis -> tidak ada tawaran.
_auto = dict(ORDER)
_auto["domain"] = "otomatis"
_save_order(_auto)
_SENT.clear()
ok4 = b._maybe_offer_domain_switch(
    _auto, "out_of_stock",
    "out_of_stock Stok Regular 1 Hari tidak cukup (tersedia 6).")
check("domain otomatis: tidak ada tawaran", ok4 is False and not _SENT)

# Order sudah done -> tidak ada tawaran.
_done = dict(ORDER)
_done["status"] = "done"
_save_order(_done)
_SENT.clear()
ok5 = b._maybe_offer_domain_switch(
    _done, "out_of_stock",
    "out_of_stock Stok Regular 1 Hari di galrut.com tidak cukup (tersedia 5).")
check("order done: tidak ada tawaran", ok5 is False and not _SENT)

# --- 5. Callback: terima pindah ke Otomatis ---
_save_order(ORDER)
_SENT.clear()
_EDITED.clear()
_query = {"id": "q1", "data": "po_domain:auto:%s" % ORDER["order_id"],
          "from": {"id": BUYER, "username": "haranasX", "first_name": "haranas"},
          "message": {"message_id": 99, "chat": {"id": BUYER}}}
b.handle_callback(_query)
_saved = b.find_order(b.load_orders(), ORDER["order_id"])
check("tombol auto: domain jadi otomatis",
      _saved.get("domain") == "otomatis", str(_saved.get("domain")))
check("tombol auto: domain asli disimpan",
      _saved.get("domain_original") == "galrut.com")
check("tombol auto: flag domain_switched",
      _saved.get("domain_switched") is True)
check("tombol auto: pesan diedit (tombol hilang)",
      len(_EDITED) == 1 and "Otomatis" in _EDITED[0][2], str(_EDITED))

# Bukan pembeli -> tidak berubah.
_other = dict(ORDER)
_other["domain"] = "galrut.com"
_save_order(_other)
_EDITED.clear()
_query2 = {"id": "q2", "data": "po_domain:auto:%s" % ORDER["order_id"],
           "from": {"id": 12345, "username": "oranglain", "first_name": "X"},
           "message": {"message_id": 99, "chat": {"id": 12345}}}
b.handle_callback(_query2)
_saved = b.find_order(b.load_orders(), ORDER["order_id"])
check("bukan pembeli: domain tidak berubah",
      _saved.get("domain") == "galrut.com")
check("bukan pembeli: tidak ada edit", len(_EDITED) == 0)

# --- 6. Callback: tetap tunggu ---
_save_order(ORDER)
_SENT.clear()
_EDITED.clear()
_query3 = {"id": "q3", "data": "po_domain:keep:%s" % ORDER["order_id"],
           "from": {"id": BUYER, "username": "haranasX", "first_name": "haranas"},
           "message": {"message_id": 99, "chat": {"id": BUYER}}}
b.handle_callback(_query3)
_saved = b.find_order(b.load_orders(), ORDER["order_id"])
check("tombol tetap: domain tidak berubah",
      _saved.get("domain") == "galrut.com")
check("tombol tetap: flag declined",
      _saved.get("domain_offer_declined") is True)
check("tombol tetap: pesan diedit",
      len(_EDITED) == 1 and "tetap" in _EDITED[0][2].lower(), str(_EDITED))
_SENT.clear()
ok6 = b._maybe_offer_domain_switch(
    dict(ORDER), "out_of_stock",
    "out_of_stock Stok Regular 1 Hari di galrut.com tidak cukup (tersedia 5).")
check("setelah tolak: tidak ditawari lagi", ok6 is False and not _SENT)

# --- 7. Regresi order -012 (7 Des 2026 13:01 WIB) ---
# Cap yang dipelajari dari gagal ACAK di galrut.com HARUS menahan
# order URUT di domain yang sama. Dulu kuncinya per tipe, jadi
# pembeli kedua (urut x20, Rp4.401) tetap bayar lalu gagal.
_fresh_caps()
_fresh_ceiling()
b.note_mm_out_of_stock(
    "regular_1d", "out_of_stock",
    "out_of_stock Stok Regular 1 Hari di galrut.com tidak cukup (tersedia 5).",
    "acak", 645)
check("regresi -012: cap 5 tercatat dari gagal acak",
      b.get_domain_cap("regular_1d", "galrut.com") == 5)
check("regresi -012: order urut x20 di galrut.com DITAHAN",
      b._domain_cap_blocks("regular_1d", "galrut.com", 20) is True)
check("regresi -012: order urut x5 di galrut.com lolos (qty == cap)",
      b._domain_cap_blocks("regular_1d", "galrut.com", 5) is False)
check("regresi -012: order urut x20 domain otomatis lolos",
      b._domain_cap_blocks("regular_1d", "otomatis", 20) is False)
b.clear_domain_cap("regular_1d", "galrut.com")
check("regresi -012: sukses di domain itu hapus cap",
      b.get_domain_cap("regular_1d", "galrut.com") is None)

# --- 8. Arahkan ke otomatis saat stok umum cukup (15 Des 2026) ---
_fresh_caps()
b.record_domain_cap("regular_1d", "priceinuk.com", 1)
_prod = {"id": "regular_1d", "stock": 3000, "raw_stock": 3000,
         "available": True, "price_per_account": 150,
         "min_quantity": 10,
         "stock_by_email_style": {"acak": 3000, "berurut": 0}}
check("domain kering + stok umum cukup -> arahkan otomatis",
      b._domain_auto_available(_prod, "priceinuk.com", 50, 100000)
      is True)
check("domain kering + saldo/stok umum kurang -> tidak arahkan",
      b._domain_auto_available(_prod, "priceinuk.com", 50, 1000)
      is False)
check("domain otomatis tidak diarahkan",
      b._domain_auto_available(_prod, "otomatis", 50, 100000) is False)
check("teks arahan menyebut domain dan stok otomatis ready",
      "priceinuk.com" in b._domain_auto_text("priceinuk.com", 50)
      and "otomatis" in b._domain_auto_text("priceinuk.com", 50))

# --- 9. Peringatan otomatis saat restock (16 Des 2026 malam) ---
_fresh_caps()
b.record_domain_cap("regular_1d", "priceinuk.com", 1)
_po = dict(ORDER)
_po.update({"domain": "priceinuk.com", "quantity": 50,
            "domain_offer_at": int(time.time()) - 90000,
            "domain_offer_auto_ready": False})
_save_order(_po)
_SENT.clear()
check("restock stok otomatis -> peringatan PO terkirim",
      b._maybe_warn_po_domain_restock(_po, _prod, 100000) is True
      and len(_SENT) == 1
      and "melimpah" in _SENT[0][1]["text"]
      and "po_domain:auto:" in str(_SENT[0][1]["reply_markup"]))
_SENT.clear()
check("stok otomatis tetap ready -> tidak spam peringatan",
      b._maybe_warn_po_domain_restock(
          b.find_order(b.load_orders(), _po["order_id"]), _prod, 100000)
      is False and not _SENT)
check("stok otomatis habis lagi -> transisi restock direset",
      b._maybe_warn_po_domain_restock(
          b.find_order(b.load_orders(), _po["order_id"]), _prod, 1000)
      is False
      and b.find_order(b.load_orders(), _po["order_id"])
      .get("domain_offer_auto_ready") is False)
_SENT.clear()
# Lewati jeda anti-dobel 1 jam untuk membuktikan restock berikutnya.
_saved = b.find_order(b.load_orders(), _po["order_id"])
_saved["domain_offer_at"] = int(time.time()) - 7200
b.save_one_order(_saved)
check("restock berikutnya -> peringatan terkirim lagi",
      b._maybe_warn_po_domain_restock(_saved, _prod, 100000) is True
      and len(_SENT) == 1)

# --- 10. Domain tidak tersedia tanpa nama domain (20 Des 2026) ---
check("domain tidak tersedia dikenali stok domain habis",
      b._is_mm_out_of_stock(
          "validation_error",
          "Domain tidak tersedia untuk Regular 1 Hari. Lihat GET /domains.")
      is True)
_fresh_ceiling()
b.note_mm_out_of_stock(
    "regular_1d", "validation_error",
    "Domain tidak tersedia untuk Regular 1 Hari. Lihat GET /domains.",
    "acak", 4156)
check("domain tidak tersedia tidak mengunci batas tipe",
      b.get_stock_ceiling("regular_1d", "acak") is None)
# 23 Des 2026 06:33 WIB: cap domain kedaluwarsa, sapuan PO mencoba
# lagi dan gagal validation_error, tapi tidak ada cap baru sehingga
# order yang sama diantrekan tiap ~7 detik tanpa henti. Error ini
# wajib mencatat cap 0 untuk domain order itu supaya sapuan
# melewatinya sampai cap kedaluwarsa lagi.
_fresh_caps()
b.note_mm_out_of_stock(
    "regular_1d", "validation_error",
    "Domain tidak tersedia untuk Regular 1 Hari. Lihat GET /domains.",
    "urut", 881, domain="kutleas.com")
check("domain tidak tersedia mencatat cap domain order itu",
      b.get_domain_cap("regular_1d", "kutleas.com") == 0
      and b._domain_cap_blocks("regular_1d", "kutleas.com", 10) is True
      and b.get_stock_ceiling("regular_1d", "urut") is None)
b.note_mm_out_of_stock(
    "regular_1d", "validation_error",
    "Domain tidak tersedia untuk Regular 1 Hari. Lihat GET /domains.",
    "urut", 881, domain="otomatis")
check("domain otomatis tidak dicatat cap-nya",
      b.get_domain_cap("regular_1d", "otomatis") is None)
_po2 = dict(ORDER)
_po2.update({"domain": "glymel.my.id", "quantity": 10})
_save_order(_po2)
_SENT.clear()
check("domain tidak tersedia -> tawaran pindah Otomatis terkirim",
      b._maybe_offer_domain_switch(
          dict(_po2), "validation_error",
          "Domain tidak tersedia untuk Regular 1 Hari. Lihat GET /domains.")
      is True and len(_SENT) == 1
      and "glymel.my.id" in _SENT[0][1]["text"])

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
