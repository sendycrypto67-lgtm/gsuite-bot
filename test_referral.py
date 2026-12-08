"""Tests for Program Referral Model C (Sendy 7 Des 2026, pilih Model C):
teman baru hemat 10% di order pertama (min qty 20, Regular 1/3/7 +
Hotmail, GXP tidak ikut); pemberi dapat 1 kupon hemat 15% untuk 1 order
berikutnya (min qty 20, berlaku 30 hari) setelah order pertama teman
berstatus done (akun terkirim). Kupon berupa diskon persen, BUKAN
kredit dompet. Tanpa batas keras kupon aktif (hanya kedaluwarsa 30 hari
+ pantauan admin >10 referral dalam 7 hari).

Mock-based, no RDP, no network, no Telegram. Run: python3 test_referral.py
"""
import json
import os
import sys
import time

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


NEW = 111111
OLD = 222222
MOD = 5310306538
FRIEND = 333333
FRIEND2 = 444444
REF = 555555
REF2 = 666666

TMP_TIER = "/tmp/test_referral_tier.json"
TMP_BAL = "/tmp/test_referral_balances.json"
TMP_REF = "/tmp/test_referral.json"
_ORIG_TIER_FILE = b.PRICE_TIER_FILE
_ORIG_BAL_FILE = b.USER_BALANCES_FILE
_ORIG_REF_FILE = b.REFERRALS_FILE
b.PRICE_TIER_FILE = TMP_TIER
b.USER_BALANCES_FILE = TMP_BAL
b.REFERRALS_FILE = TMP_REF

CATALOG = [
    {"id": "regular_1d", "name": "Regular 1 Hari", "stock": 100, "raw_stock": 100,
     "available": True, "price_per_account": 150},
    {"id": "regular_3d", "name": "Regular 3 Hari", "stock": 100, "raw_stock": 100,
     "available": True, "price_per_account": 350},
    {"id": "regular_7d", "name": "Regular 7 Hari", "stock": 100, "raw_stock": 100,
     "available": True, "price_per_account": 550},
    {"id": "hotmail", "name": "Hotmail", "stock": 500, "raw_stock": 500,
     "available": True, "price_per_account": 800},
    {"id": "gxp_gpy", "name": "GSuite X Payment GPY", "stock": 0, "raw_stock": 0,
     "available": True, "price_per_account": 1000, "pre_order": True},
]


def reset_files():
    for p in (TMP_TIER, TMP_BAL, TMP_REF):
        if os.path.exists(p):
            os.remove(p)


def set_tier_file(grandfathered=(), flipped=()):
    b._save_price_tier({"grandfathered": {str(c): True for c in grandfathered},
                        "flipped": {str(c): True for c in flipped}})


def set_balance(cid, amount):
    bals = b._load_balances()
    bals.setdefault("users", {})[str(cid)] = {"balance": amount}
    b._save_json(b.USER_BALANCES_FILE, bals)


def expected_pay(manual):
    if b.KARUHUN_ENABLED and not b.IPAYMU_ENABLED:
        return manual, 0
    return b.ipaymu_gross_up(manual)


# ---------- stubs ----------
sent = []
edits = []
state_store = {}
orders_now = []
_test_seq = [0]


def fake_get_state(chat_id):
    return state_store.get(str(chat_id)) or {}


def fake_set_state(chat_id, input_state=None, draft=None):
    cur = state_store.get(str(chat_id)) or {}
    if input_state is not None:
        cur["input"] = input_state
    if draft is not None:
        cur["draft"] = draft
    if input_state is None and draft is None:
        cur = {}
    state_store[str(chat_id)] = cur


def install_stubs(orders):
    global orders_now
    orders_now = list(orders)
    state_store.clear()
    sent.clear()
    edits.clear()
    b.load_orders = lambda: list(orders_now)
    b.get_products = lambda force=False: [dict(p) for p in CATALOG]
    b.get_prefs = lambda chat_id: {}
    b.get_state = fake_get_state
    b.set_state = fake_set_state
    b.clear_state = lambda chat_id: state_store.pop(str(chat_id), None)
    b.is_paused = lambda product_id: False
    b.send_message = lambda cid, text, reply_markup=None, parse_mode=None: (
        sent.append((cid, text)) or {"ok": True})
    b.edit_nav = lambda cid, message, text, reply_markup=None, parse_mode=None, **kw: (
        edits.append((cid, text, reply_markup)) or {"ok": True})
    b.tg_call = lambda method, body=None: {"ok": True}
    b.track_user = lambda *a, **k: None
    b.send_document = lambda *a, **k: {"ok": True}
    b.mm_get_account = lambda: {"ok": False,
                                "json": {"error": {"code": 401, "message": "x"}}}


def fake_save_orders(orders):
    global orders_now
    orders_now = list(orders)


def fake_new_order_id():
    _test_seq[0] += 1
    return "GSB-RF-%04d" % _test_seq[0]


def setup_create(orders):
    install_stubs(orders)
    b.mm_get_account = lambda: {"ok": True,
                                "json": {"data": {"balance": 1000000}}}
    b.save_orders = fake_save_orders
    b.new_order_id = fake_new_order_id


def created_order(chat_id):
    for o in orders_now:
        if o.get("buyer_chat_id") == chat_id and o.get("status") == "awaiting_payment_choice":
            return o
    return None


def orders_with(*statuses, who=OLD):
    return [{"order_id": "GSB-R%d" % i, "status": s, "buyer_chat_id": who}
            for i, s in enumerate(statuses)]


def register_friend(friend=FRIEND, referrer=REF):
    """Buat kode untuk referrer, daftarkan friend pakai kode itu."""
    code = b.buat_kode_referral(referrer)
    ok = b.catat_referral(friend, code)
    return code, ok


def issue_coupon(referrer=REF, friend=FRIEND):
    """Terbitkan kupon langsung (lewat hook done), tanpa deliver."""
    order = {"order_id": "GSB-DONE-1", "buyer_chat_id": friend,
             "status": "done", "product": "regular_1d", "quantity": 20}
    b._referral_on_order_delivered(order)
    return order


# ================= A. kode referral =================
reset_files()
install_stubs([])
code_ref = b.buat_kode_referral(REF)
check("A1 kode 6 karakter dari alfabet aman (tanpa 0/O/1/I)",
      len(code_ref) == 6
      and all(ch in b.REFERRAL_CODE_ALPHABET for ch in code_ref),
      "got %r" % code_ref)
check("A2 kode stabil: panggil lagi dapat kode yang sama",
      b.buat_kode_referral(REF) == code_ref)
code_ref2 = b.buat_kode_referral(REF2)
check("A3 dua pengguna dapat kode berbeda",
      code_ref2 != code_ref and len(code_ref2) == 6)

# ================= B. catat referral =================
reset_files()
install_stubs([])
code, ok = register_friend()
check("B1 /start pakai kode valid tercatat (pending)",
      ok is True
      and b._referral_record_for_new_user(FRIEND) is not None
      and b._referral_record_for_new_user(FRIEND).get("status") == "pending"
      and b._referral_record_for_new_user(FRIEND).get("pemberi") == REF)

reset_files()
install_stubs([])
check("B2 kode sendiri diabaikan (tidak tercatat)",
      b.catat_referral(REF, b.buat_kode_referral(REF)) is False
      and b._referral_record_for_new_user(REF) is None)
check("B3 kode asal-asalan diabaikan",
      b.catat_referral(FRIEND, "XXXXXX") is False
      and b._referral_record_for_new_user(FRIEND) is None)

reset_files()
install_stubs([])
code1, _ = register_friend(FRIEND, REF)
code2 = b.buat_kode_referral(REF2)
check("B4 satu pengguna baru hanya satu kode (kode pertama menang)",
      b.catat_referral(FRIEND, code2) is False
      and b._referral_record_for_new_user(FRIEND).get("kode") == code1)

reset_files()
install_stubs(orders_with("done", who=FRIEND))
check("B5 pengguna yang sudah pernah order done tidak bisa pakai kode",
      b.catat_referral(FRIEND, b.buat_kode_referral(REF)) is False
      and b._referral_record_for_new_user(FRIEND) is None)

# ================= C. diskon teman baru 10% =================
reset_files()
install_stubs([])
register_friend()
check("C1 teman baru qty 20 tier baru: 1d 220 / 3d 500 / 7d 780",
      b.sell_price_for_user("regular_1d", 20, FRIEND) == 220
      and b.sell_price_for_user("regular_3d", 20, FRIEND) == 500
      and b.sell_price_for_user("regular_7d", 20, FRIEND) == 780)
check("C2 teman baru Hotmail 200 tier baru: reseller 1120 menang atas teman 1140",
      b.sell_price_for_user("hotmail", 200, FRIEND) == 1120)
check("C3 teman baru qty 10: promo 10 pcs 230, BUKAN diskon referral 220",
      b.sell_price_for_user("regular_1d", 10, FRIEND) == 230)
check("C4 GXP tidak ikut referral teman baru",
      b.referral_friend_applies("gxp_gpy", 20, FRIEND) is False)

reset_files()
install_stubs([])
check("C5 tanpa kode referral: pengguna baru qty 20 tetap normal 240",
      b.sell_price_for_user("regular_1d", 20, NEW) == 240)

reset_files()
set_tier_file(grandfathered=(FRIEND,))
set_balance(FRIEND, 500)
install_stubs([])
register_friend()
check("C6 teman baru tier lama qty 20: 1d 180 / 3d 420 / 7d 720",
      b.sell_price_for_user("regular_1d", 20, FRIEND) == 180
      and b.sell_price_for_user("regular_3d", 20, FRIEND) == 420
      and b.sell_price_for_user("regular_7d", 20, FRIEND) == 720)
check("C7 teman baru tier lama Hotmail 200: reseller 920 menang atas teman 950",
      b.sell_price_for_user("hotmail", 200, FRIEND) == 920)

# C8: jendela 30 hari — referral dibuat 31 hari lalu, diskon habis.
reset_files()
install_stubs([])
code, _ = register_friend()
data = b._load_referrals()
for r in data["referrals"]:
    r["dibuat"] = int(time.time()) - 31 * 86400
b._save_referrals(data)
check("C8 referral >30 hari: diskon teman baru tidak berlaku lagi",
      b.referral_friend_applies("regular_1d", 20, FRIEND) is False
      and b.sell_price_for_user("regular_1d", 20, FRIEND) == 240)

# C9: diskon teman baru tetap bisa dipakai setelah order pertama qty 10
# selesai (promo 10 pcs), selama 30 hari. Urutan yang benar: daftar
# pakai kode DULU (belum ada order done), baru order qty 10 selesai.
reset_files()
install_stubs([])
register_friend()
orders_now.append({"order_id": "GSB-Q10", "status": "done",
                   "buyer_chat_id": FRIEND, "quantity": 10,
                   "product": "regular_1d"})
check("C9 setelah order pertama qty 10 done: diskon referral qty 20 masih bisa",
      b.referral_friend_applies("regular_1d", 20, FRIEND) is True
      and b.sell_price_for_user("regular_1d", 20, FRIEND) == 220)

# C10: setelah order qty 20 pakai diskon referral selesai, diskon habis
# (order berikutnya pakai Promo Setia, harga sama tapi baris beda).
# Urutan yang benar: daftar pakai kode dulu, baru order selesai.
reset_files()
install_stubs([])
register_friend()
orders_now.append({"order_id": "GSB-Q20", "status": "done",
                   "buyer_chat_id": FRIEND, "quantity": 20,
                   "product": "regular_1d", "referral_friend_discount": True})
text, _pid = b.gsuite_summary_text(FRIEND, 20, "1", "urut")
check("C10 setelah order qty 20 diskon referral done: diskon referral habis",
      b.referral_friend_applies("regular_1d", 20, FRIEND) is False
      and b.sell_price_for_user("regular_1d", 20, FRIEND) == 220
      and b.REPEAT_LINE in text and b.REFERRAL_FRIEND_LINE not in text,
      "got %r" % text)

# ================= D. kupon pemberi 15% =================
reset_files()
install_stubs(orders_with("done", who=REF))
register_friend()
issue_coupon()
check("D1 kupon 15% tier baru: 1d 200 / 3d 480 / 7d 740",
      b.sell_price_for_user("regular_1d", 20, REF) == 200
      and b.sell_price_for_user("regular_3d", 20, REF) == 480
      and b.sell_price_for_user("regular_7d", 20, REF) == 740)
check("D2 kupon 15% tier baru Hotmail 200: 1080",
      b.sell_price_for_user("hotmail", 200, REF) == 1080)
check("D3 kupon 15% TIDAK ditumpuk Promo Setia (harga kupon, bukan 10%+15%)",
      b.sell_price_for_user("regular_1d", 20, REF) == 200)
check("D4 kupon min qty 20: qty 10 tetap normal 240",
      b.sell_price_for_user("regular_1d", 10, REF) == 240)
check("D5 GXP tidak ikut kupon referral",
      b.referral_coupon_applies("gxp_gpy", 20, REF) is False)

reset_files()
set_tier_file(grandfathered=(REF,))
set_balance(REF, 500)
install_stubs(orders_with("done", who=REF))
register_friend()
issue_coupon()
check("D6 kupon 15% tier lama: 1d 170 / 3d 400 / 7d 680",
      b.sell_price_for_user("regular_1d", 20, REF) == 170
      and b.sell_price_for_user("regular_3d", 20, REF) == 400
      and b.sell_price_for_user("regular_7d", 20, REF) == 680)
check("D7 kupon 15% tier lama Hotmail 200: 890",
      b.sell_price_for_user("hotmail", 200, REF) == 890)
check("D8 helper kupon 15% kedua tier cocok tabel rancangan",
      b.referral_coupon_price("regular_1d", "new") == 200
      and b.referral_coupon_price("hotmail", "new") == 1080
      and b.referral_coupon_price("regular_1d", "old") == 170
      and b.referral_coupon_price("hotmail", "old") == 890)

# ================= E. kupon HANYA terbit setelah done =================
reset_files()
install_stubs([])
register_friend()
check("E1 sebelum order teman selesai: pemberi BELUM punya kupon",
      b.kupon_aktif(REF) is None)
check("E2 order teman dibuat (belum done) tidak menerbitkan kupon",
      b.kupon_aktif(REF) is None)
order_done = issue_coupon()
check("E3 setelah order pertama teman done: kupon terbit + pemberi dikabari",
      b.kupon_aktif(REF) is not None
      and any(cid == REF and txt == b.REFERRAL_COUPON_ISSUED_TEXT
              for cid, txt in sent))
n_coupons = len(b._load_referrals()["coupons"])
b._referral_on_order_delivered(order_done)
check("E4 hook done idempotent: dipanggil 2x tetap 1 kupon",
      len(b._load_referrals()["coupons"]) == n_coupons == 1)

# ================= F. full create: teman + pemberi =================
reset_files()
setup_create([])
register_friend()
state_store[str(FRIEND)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                      "dur": "1", "tipe": "urut"}}
b.create_order_and_show_qris(FRIEND, "temanbaru")
o = created_order(FRIEND)
check("F1 create teman baru qty 20: 220/4400 + flag referral_friend_discount",
      o is not None and o.get("sell_each") == 220
      and o.get("sell_total") == 4400 and o.get("manual_total") == 4400
      and o.get("referral_friend_discount") is True
      and o.get("coupon_id") is None, "got %s" % (o or None))

reset_files()
setup_create(orders_with("done", who=REF))
register_friend()
issue_coupon()
state_store[str(REF)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "dur": "1", "tipe": "urut"}}
b.create_order_and_show_qris(REF, "pemberi")
o = created_order(REF)
check("F2 create pemberi qty 20: 200/4000 + coupon_id tercatat + kupon direservasi",
      o is not None and o.get("sell_each") == 200
      and o.get("sell_total") == 4000 and o.get("manual_total") == 4000
      and o.get("coupon_id")
      and b._load_referrals()["coupons"][0].get("order_id") == o.get("order_id"),
      "got %s" % (o or None))
check("F3 kupon yang sedang dipakai order lain tidak bisa dipakai order kedua",
      b.kupon_aktif(REF) is None)

# ================= G. kupon kembali bisa dipakai kalau order gagal =================
# Lanjut dari F2: order pemberi (kupon direservasi) -> refunded.
o["status"] = "refunded"
check("G1 order kupon gagal/refund: kupon dilepas, bisa dipakai lagi",
      b.kupon_aktif(REF) is not None
      and b._load_referrals()["coupons"][0].get("failed_uses") == 1)
# Pakai lagi di order kedua, lalu order kedua juga gagal -> kupon hangus.
state_store[str(REF)] = {"draft": {"product": "regular_1d", "quantity": 20,
                                   "dur": "1", "tipe": "urut"}}
b.create_order_and_show_qris(REF, "pemberi")
o2 = created_order(REF)
check("G2 percobaan ulang kupon: order kedua dapat harga kupon 200",
      o2 is not None and o2.get("sell_each") == 200
      and o2.get("coupon_id"), "got %s" % (o2 or None))
o2["status"] = "cancelled"
check("G3 pemakai kedua juga gagal: kupon kedaluwarsa (satu kali percobaan ulang)",
      b.kupon_aktif(REF) is None
      and b._load_referrals()["coupons"][0].get("status") == "kedaluwarsa")

# ================= H. refund setelah done mencabut kupon =================
reset_files()
install_stubs([])
register_friend()
order_done = issue_coupon()
check("H1 kupon terbit setelah done",
      b.kupon_aktif(REF) is not None)
b._referral_on_order_refunded(order_done)
data = b._load_referrals()
check("H2 refund setelah done: referral batal + kupon belum dipakai dicabut",
      data["referrals"][0].get("status") == "batal"
      and data["coupons"][0].get("status") == "dicabut"
      and b.kupon_aktif(REF) is None)

# H3: kupon sudah dipakai lalu order di-refund: tidak ditarik paksa.
reset_files()
install_stubs([])
register_friend()
order_done = issue_coupon()
data = b._load_referrals()
data["coupons"][0]["status"] = "dipakai"
b._save_referrals(data)
b._referral_on_order_refunded(order_done)
data = b._load_referrals()
check("H3 refund setelah kupon dipakai: referral batal, kupon tetap dipakai",
      data["referrals"][0].get("status") == "batal"
      and data["coupons"][0].get("status") == "dipakai")

# ================= I. ringkasan order =================
reset_files()
install_stubs([])
register_friend()
text, _pid = b.gsuite_summary_text(FRIEND, 20, "1", "urut")
check("I1 ringkasan teman baru qty 20: baris referral teman + Rp220",
      b.REFERRAL_FRIEND_LINE in text and "Harga Satuan: Rp220" in text
      and b.REPEAT_LINE not in text, "got %r" % text)

reset_files()
install_stubs(orders_with("done", who=REF))
register_friend()
issue_coupon()
text, _pid = b.gsuite_summary_text(REF, 20, "1", "urut")
check("I2 ringkasan pemberi qty 20: baris kupon + Rp200, BUKAN baris Promo Setia",
      b.REFERRAL_COUPON_LINE in text and "Harga Satuan: Rp200" in text
      and b.REPEAT_LINE not in text, "got %r" % text)

reset_files()
install_stubs([])
text, _pid = b.gsuite_summary_text(NEW, 20, "1", "urut")
check("I3 ringkasan pengguna baru tanpa referral: tidak ada baris referral",
      b.REFERRAL_FRIEND_LINE not in text
      and b.REFERRAL_COUPON_LINE not in text
      and "Harga Satuan: Rp240" in text, "got %r" % text)

# ================= J. layar Ajak Teman + /start ref_ =================
reset_files()
install_stubs([])
b.show_referral_screen(REF, message={"message_id": 5, "chat": {"id": REF}})
check("J1 layar Ajak Teman: teks persis rancangan + kode + link",
      edits and "🎁 Ajak Teman, Dapat Hadiah" in edits[-1][1]
      and ("Kode kamu: %s" % b.buat_kode_referral(REF)) in edits[-1][1]
      and ("https://t.me/Bahangarapan_bot?start=ref_%s"
           % b.buat_kode_referral(REF)) in edits[-1][1],
      "got %r" % (edits[-1][1] if edits else None))
_kb = edits[-1][2] if edits else {}
_btns = [btn for row in (_kb.get("inline_keyboard") or []) for btn in row]
check("J2 tombol Salin Kode: copy_text berisi kode referral",
      any(btn.get("text") == "📋 Salin Kode"
          and (btn.get("copy_text") or {}).get("text") == b.buat_kode_referral(REF)
          for btn in _btns),
      "got %r" % _btns)

reset_files()
install_stubs([])
_show_menu_calls = []
b.show_menu = lambda cid, username, message=None, force=False: _show_menu_calls.append(cid)
code_ref = b.buat_kode_referral(REF)
b.handle_message({"chat": {"id": FRIEND},
                  "from": {"username": "teman", "first_name": "Teman"},
                  "text": "/start ref_%s" % code_ref.lower()})
check("J3 /start ref_kode: referral tercatat + menu tampil",
      b._referral_record_for_new_user(FRIEND) is not None
      and b._referral_record_for_new_user(FRIEND).get("kode") == code_ref
      and _show_menu_calls == [FRIEND])

# ================= K. deliver_accounts: hook end-to-end =================
reset_files()
install_stubs([])
register_friend()
order = {"order_id": "GSB-DEL-1", "buyer_chat_id": FRIEND,
         "buyer_username": "temanbaru", "product": "regular_1d",
         "product_name": "Regular 1 Hari", "quantity": 20,
         "accounts": ["a1@x.com:pass1"], "accounts_created": 1,
         "trx_id": "TRX-1", "status": "done",
         "domain_final": "x.com", "password": "pass1",
         "created_at": int(time.time()), "expires_at": None,
         "nama": "Gsuite (Default)", "tipe": "urut"}
orders_now.append(order)
ok = b.deliver_accounts(order)
check("K1 deliver_accounts berhasil + kupon terbit ke pemberi",
      ok is True and b.kupon_aktif(REF) is not None
      and any(cid == REF and txt == b.REFERRAL_COUPON_ISSUED_TEXT
              for cid, txt in sent))
check("K2 pesan terkirim ke pembeli ada baris ajak teman",
      any(cid == FRIEND and b.REFERRAL_DELIVERY_LINE in txt
          for cid, txt in sent))

# ================= L. panel admin =================
reset_files()
install_stubs([])
check("L1 panel admin tanpa referral: 'Referral 7 hari: 0 berhasil'",
      b._referral_admin_line() == "\nReferral 7 hari: 0 berhasil")
data = {"codes": {}, "user_codes": {},
        "referrals": [{"pengguna_baru": 1000 + i, "kode": "AAAAAA",
                       "pemberi": REF, "status": "done",
                       "dibuat": int(time.time()),
                       "selesai": int(time.time()), "order_id": "GSB-X%d" % i}
                      for i in range(11)],
        "coupons": []}
b._save_referrals(data)
check("L2 panel admin >10 referral/7 hari: ada peringatan tinjau manual",
      "11 berhasil" in b._referral_admin_line()
      and "tinjau manual" in b._referral_admin_line(),
      "got %r" % b._referral_admin_line())

# restore module-level file paths (test files run in separate
# subprocesses, but keep the module clean anyway)
b.PRICE_TIER_FILE = _ORIG_TIER_FILE
b.USER_BALANCES_FILE = _ORIG_BAL_FILE
b.REFERRALS_FILE = _ORIG_REF_FILE
reset_files()

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
