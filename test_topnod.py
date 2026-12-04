"""Tests for Jasa Referral TopNod (Sendy, 4 Des 2026) — DIBUKA UNTUK UMUM
4 Des 2026 16:34 WIB (sebelumnya beta khusus admin + @modularbase).
SISTEM 1-1 + KUNCI + REBUTAN (gantikan antrean 4 Des 2026 15:08 WIB,
kabar satu per satu diganti kabar SEMUA + rebutan 4 Des 2026 17:09 WIB):
hanya 1 order aktif, kunci dipegang dari ketuk Order (entry 10 menit)
sampai selesai/batal/waktu habis, saat slot kebuka SEMUA penunggu
dikabari bareng-bareng dan siapa cepat ketuk Order dia dapat slotnya,
1 kode = 1 order per 24 jam (reset 24 jam setelah selesai), harga
Rp10.000/order (10 referral), maks 5 order/hari, bayar HANYA QRIS
(provider DANA via Karuhun, dompet TIDAK BISA dipakai), TopNod TIDAK
PERNAH masuk order MM. Admin dikabari tiap kunci/buka (17:04 WIB);
jeda/lanjut DIAM TOTAL (17:10 WIB).
Mock-based, no network, no Telegram. Run: python3 test_topnod.py
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

# Referensi asli show_karuhun_qris (install_stubs menggantinya dengan
# fake; test tombol batal QRIS butuh fungsi aslinya).
_real_show_karuhun_qris = b.show_karuhun_qris

PASS = []
FAIL = []


def check(name, cond, extra=""):
    if cond:
        PASS.append(name)
        print("PASS %s" % name)
    else:
        FAIL.append(name)
        print("FAIL %s %s" % (name, extra))


ADMIN = 581445854
BETA = 5310306538  # @modularbase, akun Telegram kedua Sendy (beta tester)
BUYER = 123456789
BUYER2 = 987654321
CODE1 = "TRTN1_ABCDEFGH"
CODE2 = "TRTN1_IJKLMNOP"

orders_store = []
sent = []        # (chat_id, text, reply_markup) via send_message
edits = []       # (chat_id, text, reply_markup) via edit_nav
state_store = {}
credits = []     # (chat_id, amount, reason) via _credit_balance
fulfills = []    # order_id via _queue_fulfill
fades = []       # (chat_id, order_id) via fade_qris
karuhun_bodies = []
show_qris_calls = []
show_qris_result = [True]
check_paid_result = ["unpaid", None]
json_store = {}
_msg_seq = [100]   # message_id palsu berikutnya (naik tiap kirim/edit baru)


def fake_load_orders():
    return orders_store


def fake_save_orders(orders):
    global orders_store
    orders_store = list(orders)


def fake_save_one_order(order):
    for i, o in enumerate(orders_store):
        if o.get("order_id") == order.get("order_id"):
            orders_store[i] = order
            return True
    orders_store.append(order)
    return True


def fake_send_message(chat_id, text, reply_markup=None, parse_mode=None, **kw):
    sent.append((chat_id, text, reply_markup))
    _msg_seq[0] += 1
    return {"ok": True, "result": {"message_id": _msg_seq[0]}}


def fake_edit_nav(chat_id, message, text, reply_markup=None, parse_mode=None,
                  fallback_send=True):
    edits.append((chat_id, text, reply_markup))
    # Telegram asli mengembalikan pesan yang diedit (dengan message_id);
    # tanpa pesan (kirim baru), id-nya baru.
    if message and message.get("message_id"):
        return {"ok": True, "result": {"message_id": message["message_id"]}}
    _msg_seq[0] += 1
    return {"ok": True, "result": {"message_id": _msg_seq[0]}}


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


def fake_clear_state(chat_id):
    state_store.pop(str(chat_id), None)


def fake_credit_balance(chat_id, amount, reason=""):
    credits.append((chat_id, amount, reason))
    return amount


def fake_queue_fulfill(order_id, source):
    fulfills.append((order_id, source))
    return True


def fake_fade_qris(chat_id, order, button_message_id=None):
    fades.append((chat_id, order.get("order_id")))
    return True


def fake_show_karuhun_qris(chat_id, order, orders):
    show_qris_calls.append(order.get("order_id"))
    if show_qris_result[0]:
        order["status"] = "awaiting_karuhun"
        order["karuhun_token"] = "tok-test"
        order["karuhun_amount"] = 10007
        fake_save_one_order(order)
    else:
        order["status"] = "awaiting_payment_choice"
        fake_save_one_order(order)
    return show_qris_result[0]


def fake_karuhun_check_any_paid(order, timeout=10):
    return tuple(check_paid_result)


def fake_karuhun_request(method, path, body, extra_headers=None):
    karuhun_bodies.append(body)
    return {"ok": True, "json": {"data": {"token": "tok", "amount": 10007}}}


def fake_get_karuhun_provider():
    return "shopee:shopee-1"


tg_calls = []    # (method, params) via tg_call
photos = []      # (chat_id, path, caption, reply_markup) via send_photo


def fake_tg_call(method, params=None, timeout=30):
    tg_calls.append((method, params or {}))
    if method == "editMessageMedia":
        return {"ok": True, "result": {"message_id": 5,
                                        "photo": [{"file_id": "fid-new"}]}}
    return {"ok": True, "result": {}}


def fake_load_json(path, default):
    return json_store.get(path, default)


def fake_save_json(path, data):
    json_store[path] = data
    return True


def install_stubs():
    b.ADMIN_CHAT_ID = ADMIN
    b.load_orders = fake_load_orders
    b.save_orders = fake_save_orders
    b.save_one_order = fake_save_one_order
    b.send_message = fake_send_message
    b.edit_nav = fake_edit_nav
    b.get_state = fake_get_state
    b.set_state = fake_set_state
    b.clear_state = fake_clear_state
    b._credit_balance = fake_credit_balance
    b._queue_fulfill = fake_queue_fulfill
    b.fade_qris = fake_fade_qris
    b.show_karuhun_qris = fake_show_karuhun_qris
    b._karuhun_check_any_paid = fake_karuhun_check_any_paid
    b.karuhun_request = fake_karuhun_request
    b.get_karuhun_provider = fake_get_karuhun_provider
    b.tg_call = fake_tg_call
    b._load_json = fake_load_json
    b._save_json = fake_save_json
    b.is_dynamic_enabled = lambda: True
    b.is_manual_qris_paused = lambda: False
    b.get_user_balance = lambda chat_id: 50000
    if hasattr(b, "MANUAL_QRIS_ENABLED"):
        b.MANUAL_QRIS_ENABLED = True
    if hasattr(b, "PAY2328_ENABLED"):
        b.PAY2328_ENABLED = False


def reset():
    global orders_store
    orders_store = []
    sent[:] = []
    edits[:] = []
    state_store.clear()
    credits[:] = []
    fulfills[:] = []
    fades[:] = []
    karuhun_bodies[:] = []
    show_qris_calls[:] = []
    show_qris_result[0] = True
    check_paid_result[:] = ["unpaid", None]
    photos[:] = []
    tg_calls[:] = []
    json_store.clear()
    _msg_seq[0] = 100
    b._tnod_set_paused(False)
    b._tnod_set_closed(False)


def now():
    return int(time.time())


def make_tnod(chat_id=BUYER, code=CODE1, status="tnod_pay_open", **kw):
    o = {
        "order_id": b.new_order_id(), "buyer_chat_id": chat_id,
        "buyer_username": "pembeli", "product": b.TNOD_PRODUCT,
        "product_name": b.TNOD_PRODUCT_NAME, "quantity": b.TNOD_QTY,
        "modal_each": 0, "modal_total": 0,
        "sell_each": b.TNOD_PRICE_EACH, "sell_total": b.TNOD_PRICE_TOTAL,
        "topup_cost": 0, "manual_total": b.TNOD_PRICE_TOTAL,
        "pay_total": b.TNOD_PRICE_TOTAL, "pay_fee": 0,
        "domain": "otomatis", "req_password": "", "tipe": "urut",
        "nama": "TopNod Referral",
        "status": status, "created_at": now(),
        "tnod_pay_until": now() + 600 if status == "tnod_pay_open" else 0,
        "proof_file_id": None, "trx_id": None, "accounts": [],
        "tnod_code": code, "tnod_no": 1, "tnod_progress": 0,
        "karuhun_provider": b.TNOD_PROVIDER,
    }
    o.update(kw)
    orders_store.append(o)
    return o


def make_gsuite(chat_id=BUYER, status="done"):
    o = {
        "order_id": b.new_order_id(), "buyer_chat_id": chat_id,
        "buyer_username": "pembeli", "product": "regular_7d",
        "product_name": "Regular 7 Hari", "quantity": 50,
        "modal_each": 550, "modal_total": 27500,
        "sell_each": 800, "sell_total": 40000,
        "status": status, "created_at": now(),
    }
    orders_store.append(o)
    return o


def test_constants():
    check("harga 10 reff Rp10.000", b.TNOD_PRICE_TOTAL == 10000
          and b.TNOD_QTY == 10 and b.TNOD_PRICE_EACH == 1000)
    check("maks 5 order/hari", b.TNOD_DAILY_MAX == 5)
    check("batas bayar 15 menit", b.TNOD_PAY_WINDOW == 900)
    check("provider TopNod DANA", b.TNOD_PROVIDER == "custom:dana-1")
    check("prefix kode TRTN1_", b.TNOD_CODE_PREFIX == "TRTN1_")
    check("cooldown 24 jam", b.TNOD_CODE_COOLDOWN == 86400)


def _cb(chat_id, data):
    return {"id": "q1", "data": data,
            "from": {"id": chat_id, "username": "tester"},
            "message": {"message_id": 1, "chat": {"id": chat_id}}}


def test_public_access():
    """DIBUKA UNTUK UMUM (Sendy, 4 Des 2026 16:34 WIB): pembeli biasa
    boleh pakai SEMUA gate alur pembeli TopNod; admin + @modularbase
    tetap bisa; panel admin TETAP hanya admin."""
    reset()
    check("pembeli biasa boleh pakai TopNod", b._tnod_can_use(BUYER))
    check("beta tester tetap boleh pakai TopNod", b._tnod_can_use(BETA))
    check("admin tetap boleh pakai TopNod", b._tnod_can_use(ADMIN))
    check("flag buka-untuk-umum aktif", b.TNOD_OPEN_TO_PUBLIC is True)
    _flat = lambda kb: [btn.get("callback_data") for row in
                        (kb.get("inline_keyboard") or []) for btn in row]
    check("menu pembeli biasa ADA tombol TopNod",
          "topnod" in _flat(b.main_menu_keyboard(BUYER)))
    check("menu beta tetap ada tombol TopNod",
          "topnod" in _flat(b.main_menu_keyboard(BETA)))
    # Gate 1 — intro/S&K: pembeli biasa bisa buka.
    reset()
    b.handle_callback(_cb(BUYER, "topnod"))
    check("pembeli biasa bisa buka intro TopNod",
          any("TopNod" in (e[1] or "") for e in edits)
          and not any("Fitur ini belum tersedia." in (s[1] or "")
                      for s in sent))
    # Gate 2 — layar order: topnod_order bisa dibuka.
    reset()
    b.handle_callback(_cb(BUYER, "topnod_order"))
    check("pembeli biasa bisa buka layar order",
          bool(edits)
          and not any("Fitur ini belum tersedia." in (s[1] or "")
                      for s in sent))
    # Gate 3 — buy/input kode: topnod_buy -> ketik kode -> order pay_open.
    reset()
    b.handle_callback(_cb(BUYER, "topnod_buy"))
    check("pembeli biasa bisa masuk input kode",
          (state_store.get(str(BUYER)) or {}).get("input") == "tnod_code")
    b.handle_input_state(BUYER, "pembeli", CODE1)
    check("pembeli biasa bisa buat order pay_open (kunci)",
          len(orders_store) == 1
          and orders_store[0].get("status") == "tnod_pay_open"
          and orders_store[0].get("buyer_chat_id") == BUYER)
    # Gate 4 — status: topnod_status bisa dibuka.
    b.handle_callback(_cb(BUYER, "topnod_status"))
    check("pembeli biasa bisa buka status TopNod",
          any("Order TopNod Saya" in (e[1] or "") for e in edits)
          and not any("Fitur ini belum tersedia." in (s[1] or "")
                      for s in sent))
    # Gate 5 — bayar QRIS: topnod_pay lolos gate (QRIS dibuat, stubbed).
    _oid = orders_store[0]["order_id"]
    b.handle_callback(_cb(BUYER, "topnod_pay:%s" % _oid))
    check("pembeli biasa bisa ketuk Bayar via QRIS (lolos gate)",
          orders_store[0].get("status") == "awaiting_karuhun"
          and not any("Fitur ini belum tersedia." in (s[1] or "")
                      for s in sent))
    # Gate 6 — batal: topnod_cancel lolos gate, order batal.
    b.handle_callback(_cb(BUYER, "topnod_cancel:%s" % _oid))
    check("pembeli biasa bisa batalkan order TopNod",
          orders_store[0].get("status") == "cancelled"
          and not any("Fitur ini belum tersedia." in (s[1] or "")
                      for s in sent))
    # Gate 7 — daftar tunggu: saat terkunci orang lain, pembeli gabung.
    reset()
    make_tnod(chat_id=BUYER2, code=CODE2, status="tnod_pay_open",
              tnod_pay_until=now() + 600)
    b.handle_callback(_cb(BUYER, "tnod_waitlist_join"))
    check("pembeli biasa bisa gabung daftar tunggu",
          len(b._tnod_waitlist()) == 1
          and b._tnod_waitlist()[0].get("chat_id") == BUYER
          and not any("Fitur ini belum tersedia." in (s[1] or "")
                      for s in sent))
    # tnod_intro: pembeli biasa bisa buka (dulu ditolak saat beta).
    reset()
    b.handle_callback(_cb(BUYER, "tnod_intro"))
    check("tnod_intro pembeli biasa bisa buka intro",
          not any("Fitur ini belum tersedia." in (s[1] or "") for s in sent))
    # Panel admin TETAP hanya admin.
    reset()
    b.handle_callback(_cb(BUYER, "topnod_admin"))
    check("pembeli biasa ditolak buka panel admin",
          any("Hanya admin yang bisa membuka panel TopNod." in (s[1] or "")
              for s in sent))
    reset()
    b.handle_callback(_cb(BUYER, "topnod_pause"))
    check("pembeli biasa ditolak jeda TopNod",
          any("Hanya admin yang bisa jeda TopNod." in (s[1] or "")
              for s in sent))
    reset()
    b.handle_callback(_cb(BETA, "topnod_admin"))
    check("beta tester ditolak buka panel admin",
          any("Hanya admin yang bisa membuka panel TopNod." in (s[1] or "")
              for s in sent))
    reset()
    b.handle_callback(_cb(BETA, "topnod_pause"))
    check("beta tester ditolak jeda TopNod",
          any("Hanya admin yang bisa jeda TopNod." in (s[1] or "")
              for s in sent))
    reset()
    a = make_tnod(code=CODE1, status="tnod_paid", tnod_no=1)
    b.handle_callback(_cb(BETA, "topnod_start:%s" % a["order_id"]))
    check("beta tester ditolak mulai kerjakan order",
          a.get("status") == "tnod_paid"
          and any("Hanya admin yang bisa mulai kerjakan" in (s[1] or "")
                  for s in sent))
    reset()
    b.handle_callback(_cb(ADMIN, "topnod_admin"))
    check("admin tetap bisa buka panel admin",
          any("Panel Admin" in (e[1] or "") for e in edits)
          or any("Panel Admin" in (s[1] or "") for s in sent))


def test_menu_topnod_button():
    """Tombol TopNod di menu utama (dibuka untuk umum 4 Des 2026):
    admin + pembeli biasa ada tombolnya; tanpa chat_id tetap tidak ada."""
    kb_admin = b.main_menu_keyboard(ADMIN)
    kb_buyer = b.main_menu_keyboard(BUYER)
    kb_none = b.main_menu_keyboard()
    _flat = lambda kb: [btn.get("callback_data") for row in
                        (kb.get("inline_keyboard") or []) for btn in row]
    check("menu admin ada tombol TopNod", "topnod" in _flat(kb_admin))
    check("menu pembeli ADA tombol TopNod", "topnod" in _flat(kb_buyer))
    check("menu tanpa chat_id TANPA tombol TopNod", "topnod" not in _flat(kb_none))


def test_code_blocked():
    reset()
    make_tnod(status="tnod_pay_open")
    blocked, _ = b._tnod_code_blocked(CODE1, orders_store)
    check("kode order aktif diblokir", blocked)
    blocked2, _ = b._tnod_code_blocked(CODE2, orders_store)
    check("kode lain tidak diblokir", not blocked2)
    reset()
    make_tnod(status="done", tnod_done_at=now() - 3600)
    blocked, why = b._tnod_code_blocked(CODE1, orders_store)
    check("kode selesai <24 jam diblokir", blocked)
    reset()
    make_tnod(status="done", tnod_done_at=now() - 90000)
    blocked, _ = b._tnod_code_blocked(CODE1, orders_store)
    check("kode selesai >24 jam bebas", not blocked)
    reset()
    make_tnod(status="cancelled", tnod_done_at=now() - 100)
    blocked, _ = b._tnod_code_blocked(CODE1, orders_store)
    check("kode order batal tidak diblokir", not blocked)


def test_today_count():
    reset()
    for i in range(3):
        make_tnod(code="TRTN1_CODE%d" % i)
    make_tnod(code="TRTN1_CANCEL", status="cancelled")
    make_tnod(code="TRTN1_REFUND", status="refunded")
    check("slot hari ini hitung 3 (batal/refund tidak dihitung)",
          b._tnod_today_count(orders_store) == 3)


def test_create_order():
    reset()
    o, reason = b._tnod_try_create_order(BUYER, "pembeli", CODE1)
    check("order baru status pay_open (langsung kunci)", o is not None
          and o.get("status") == "tnod_pay_open")
    check("order baru jendela bayar 15 menit",
          int(o.get("tnod_pay_until") or 0) > now())
    check("order baru 10 reff Rp10.000",
          o.get("quantity") == 10 and o.get("sell_total") == 10000)
    check("order baru provider DANA", o.get("karuhun_provider") == "custom:dana-1")
    check("order baru produk topnod", o.get("product") == "topnod")
    check("order baru modal 0", o.get("modal_total") == 0)
    o2 = b._tnod_create_order_locked(BUYER2, "pembeli2", CODE2)
    check("nomor internal naik", o2.get("tnod_no") == o.get("tnod_no") + 1)


def test_lock_and_notify():
    # Kunci aktif begitu order pay_open dibuat; create kedua -> waitlist.
    reset()
    o, _ = b._tnod_try_create_order(BUYER, "pembeli", CODE1)
    check("create pertama jadi pay_open + pegang kunci", o is not None
          and o.get("status") == "tnod_pay_open")
    holder = b._tnod_lock_holder()
    check("kunci aktif: pemegang order pay_open",
          holder and holder.get("kind") == "order")
    o2, reason = b._tnod_try_create_order(BUYER2, "pembeli2", CODE2)
    check("create kedua ditolak kunci, masuk daftar tunggu",
          o2 is None and reason == "locked")
    check("daftar tunggu berisi 1 penunggu",
          len(b._tnod_waitlist()) == 1
          and b._tnod_waitlist()[0].get("chat_id") == BUYER2)
    check("sweep tidak sentuh pay_open dalam jendela",
          b.tnod_sweep_once() == 0)
    # Jendela bayar habis -> batal + SEMUA penunggu dikabari (rebutan).
    o["tnod_pay_until"] = now() - 10
    n = b.tnod_sweep_once()
    check("sweep batalkan 1 order lewat waktu", n == 1
          and o.get("status") == "cancelled")
    check("sweep kabari penunggu: TIDAK ada order otomatis",
          not any(x.get("buyer_chat_id") == BUYER2
                  and x.get("status") == "tnod_pay_open"
                  for x in orders_store))
    check("sweep kabari penunggu: pesan rebutan",
          any(s[0] == BUYER2 and "Slot TopNod sudah terbuka" in (s[1] or "")
              and "Siapa cepat, dia dapat" in (s[1] or "") for s in sent))
    check("sweep kabari penunggu: penunggu tetap di daftar tunggu",
          len(b._tnod_waitlist()) == 1
          and b._tnod_waitlist()[0].get("chat_id") == BUYER2)
    check("sweep kabari admin buka (tidak bayar)",
          any(s[0] == ADMIN and "TERBUKA" in (s[1] or "")
              and "tidak bayar" in (s[1] or "") for s in sent))


def test_lock_blocked_and_pause():
    reset()
    make_tnod(code=CODE1, status="tnod_paid", tnod_no=1)
    holder = b._tnod_lock_holder()
    check("kunci aktif saat ada order dibayar",
          holder and holder.get("kind") == "order")
    check("teks kunci kerja = admin mengerjakan",
          "⏳ Admin sedang mengerjakan orderan lain, harap tunggu ya."
          in b._tnod_lock_text(holder))
    o, reason = b._tnod_try_create_order(BUYER2, "p2", CODE2)
    check("create ditolak selagi kunci aktif", o is None and reason == "locked")
    reset()
    make_tnod(code=CODE1, status="tnod_pay_open", tnod_pay_until=now() + 600)
    holder = b._tnod_lock_holder()
    check("teks kunci bayar = sedang diorder orang lain",
          "⏳ Sedang diorder orang lain, harap tunggu ya."
          in b._tnod_lock_text(holder))
    reset()
    b._tnod_set_paused(True)
    check("status dijeda terbaca", b._tnod_is_paused() is True)
    o, reason = b._tnod_try_create_order(BUYER, "p", CODE1)
    check("create ditolak saat dijeda", o is None and reason == "paused")
    check("notify diam saat dijeda", b._tnod_notify_all_waiters() is None)


def test_atomic_two_creates():
    import threading
    reset()
    results = {}
    barrier = threading.Barrier(2)
    def run(chat_id, code, key):
        barrier.wait(timeout=5)
        results[key] = b._tnod_try_create_order(chat_id, "p", code)
    t1 = threading.Thread(target=run, args=(BUYER, CODE1, "a"))
    t2 = threading.Thread(target=run, args=(BUYER2, CODE2, "b"))
    t1.start()
    t2.start()
    t1.join(timeout=10)
    t2.join(timeout=10)
    created = [v[0] for v in results.values() if v and v[0]]
    check("dua create bersamaan: hanya 1 order aktif", len(created) == 1)
    check("dua create bersamaan: 1 masuk daftar tunggu",
          len(b._tnod_waitlist()) == 1)
    check("dua create bersamaan: total pay_open 1",
          len([o for o in orders_store
               if o.get("status") == "tnod_pay_open"]) == 1)


def test_waitlist_dedupe_and_hold():
    reset()
    check("gabung daftar tunggu pertama kali baru",
          b._tnod_join_waitlist(BUYER2) is True)
    check("ketuk berkali-kali tidak menduplikasi",
          b._tnod_join_waitlist(BUYER2) is False
          and len(b._tnod_waitlist()) == 1)
    check("gabung dengan kode simpan kode",
          b._tnod_join_waitlist(BUYER2, CODE2) is False
          and b._tnod_waitlist()[0].get("code") == CODE2
          and len(b._tnod_waitlist()) == 1)
    # Rebutan (Sendy 4 Des 2026 17:09 WIB): kabar ke SEMUA penunggu
    # sekaligus, TIDAK ada hold, TIDAK ada order otomatis, penunggu
    # tetap menunggu untuk bukaan berikutnya.
    reset()
    b._tnod_join_waitlist(BUYER2)
    b._tnod_join_waitlist(BUYER, CODE1)
    told = b._tnod_notify_all_waiters()
    check("kabar semua: kedua penunggu dikabari",
          told is not None and set(told) == {BUYER, BUYER2})
    check("kabar semua: pesan rebutan ke kedua penunggu",
          any(s[0] == BUYER2 and "Slot TopNod sudah terbuka" in (s[1] or "")
              and "Siapa cepat, dia dapat" in (s[1] or "") for s in sent)
          and any(s[0] == BUYER and "Slot TopNod sudah terbuka" in (s[1] or "")
                  and "Siapa cepat, dia dapat" in (s[1] or "") for s in sent))
    check("kabar semua: penunggu berkode TIDAK dibuatkan order otomatis",
          not any(o.get("status") == "tnod_pay_open" for o in orders_store))
    check("kabar semua: TIDAK ada hold penunggu",
          not hasattr(b, "_tnod_hold"))
    check("kabar semua: penunggu tetap di daftar tunggu",
          len(b._tnod_waitlist()) == 2)
    check("kabar semua: bukan broadcast (pembeli luar tidak dikabari)",
          not any(s[0] == ADMIN for s in sent)
          and len([s for s in sent
                   if "Slot TopNod sudah terbuka" in (s[1] or "")]) == 2)


def test_daily_max_inside_create():
    reset()
    for i in range(5):
        make_tnod(chat_id=1000 + i, code="TRTN1_MAX%02d" % i,
                  status="done", tnod_done_at=now() - 100)
    o, reason = b._tnod_try_create_order(BUYER2, "p2", CODE2)
    check("create ditolak saat slot harian penuh", o is None
          and reason == "daily_max")
    # Slot habis -> semua penunggu dikabari + daftar tunggu dikosongkan.
    b._tnod_join_waitlist(BUYER2, CODE2)
    b._tnod_notify_all_waiters()
    check("slot penuh: penunggu dikabari slot habis",
          any(s[0] == BUYER2 and "sudah habis" in (s[1] or "") for s in sent))
    check("slot penuh: daftar tunggu dikosongkan",
          b._tnod_waitlist() == [])


def test_mark_paid_no_mm():
    reset()
    o = make_tnod(status="awaiting_karuhun", karuhun_amount=10007)
    b._tnod_mark_paid(o)
    check("mark_paid status tnod_paid", o.get("status") == "tnod_paid")
    check("mark_paid TIDAK panggil fulfill MM", fulfills == [])
    check("mark_paid kabari pembeli", any(
        s[0] == BUYER and "Pembayaran TopNod diterima" in (s[1] or "") for s in sent))
    check("mark_paid kabari admin dengan tombol mulai", any(
        s[0] == ADMIN and "Mulai kerjakan" in (s[1] or "") for s in sent))


def test_fulfill_guard():
    reset()
    o = make_tnod(status="awaiting_admin", auto_paid=True)
    ok = b._fulfill_paid_order_inner(o["order_id"], "karuhun")
    check("fulfill TopNod ditolak", ok is False)


def test_pay_with_balance_refused():
    reset()
    o = make_tnod(status="awaiting_payment_choice")
    ok = b.pay_with_balance(BUYER, o["order_id"])
    check("bayar saldo TopNod ditolak", ok is False)
    check("bayar saldo TopNod kasih tahu pembeli", any(
        s[0] == BUYER and "hanya bisa dibayar pakai QRIS" in (s[1] or "") for s in sent))


def test_payment_choice_no_balance():
    reset()
    o = make_tnod(status="awaiting_payment_choice")
    b.show_payment_choice(BUYER, o, orders_store)
    _text = sent[-1][1] if sent else ""
    _kb = sent[-1][2] if sent else {}
    _cbs = [btn.get("callback_data") for row in
            (_kb.get("inline_keyboard") or []) for btn in row]
    check("pilihan bayar TopNod TANPA saldo", "Bayar pakai Saldo" not in _text
          and not any((c or "").startswith("pay:balance:") for c in _cbs))
    reset()
    g = make_gsuite(status="awaiting_payment_choice")
    b.show_payment_choice(BUYER, g, orders_store)
    _text = sent[-1][1] if sent else ""
    check("pilihan bayar GSuite tetap ada saldo", "Bayar pakai Saldo" in _text)


def test_karuhun_provider_override():
    reset()
    o = make_tnod()
    b.karuhun_create_transaction(o)
    check("create Karuhun TopNod pakai provider DANA",
          karuhun_bodies and karuhun_bodies[-1].get("provider") == "custom:dana-1")
    g = make_gsuite(status="awaiting_payment_choice")
    b.karuhun_create_transaction(g)
    check("create Karuhun GSuite tetap ShopeePay",
          karuhun_bodies and karuhun_bodies[-1].get("provider") == "shopee:shopee-1")
    check("provider global tidak berubah",
          b.get_karuhun_provider() == "shopee:shopee-1")


def test_pay_flow():
    reset()
    o = make_tnod(status="tnod_pay_open", tnod_pay_until=now() + 600)
    b._tnod_pay(BUYER, o["order_id"])
    check("pay panggil buat QRIS", show_qris_calls == [o["order_id"]])
    check("pay set provider DANA", o.get("karuhun_provider") == "custom:dana-1")
    check("pay sukses status awaiting_karuhun", o.get("status") == "awaiting_karuhun")
    # Gagal buat QRIS -> kembali ke pay_open, bisa coba lagi.
    reset()
    o = make_tnod(status="tnod_pay_open", tnod_pay_until=now() + 600)
    show_qris_result[0] = False
    b._tnod_pay(BUYER, o["order_id"])
    check("pay gagal kembali ke pay_open", o.get("status") == "tnod_pay_open")
    # Jendela habis -> batal + penunggu dikabari.
    reset()
    a = make_tnod(code=CODE1, status="tnod_pay_open", tnod_pay_until=now() - 5, tnod_no=1)
    b._tnod_join_waitlist(BUYER2, CODE2)
    b._tnod_pay(BUYER, a["order_id"])
    check("pay lewat waktu batalkan order", a.get("status") == "cancelled")
    check("pay lewat waktu kabari penunggu (pesan rebutan)",
          any(s[0] == BUYER2 and "Slot TopNod sudah terbuka" in (s[1] or "")
              for s in sent))
    check("pay lewat waktu: TIDAK ada order otomatis",
          not any(o.get("buyer_chat_id") == BUYER2
                  and o.get("status") == "tnod_pay_open" for o in orders_store))


def test_cancel_flow():
    reset()
    a = make_tnod(code=CODE1, status="tnod_pay_open", tnod_pay_until=now() + 600, tnod_no=1)
    b._tnod_join_waitlist(BUYER2, CODE2)
    b._tnod_cancel(BUYER, a["order_id"])
    check("batal sebelum bayar -> cancelled", a.get("status") == "cancelled")
    check("batal sebelum bayar -> fitur bebas + penunggu dikabari",
          b._tnod_lock_holder() is None
          and any(s[0] == BUYER2 and "Slot TopNod sudah terbuka" in (s[1] or "")
                  for s in sent))
    check("batal sebelum bayar -> TIDAK ada order otomatis",
          not any(o.get("buyer_chat_id") == BUYER2
                  and o.get("status") == "tnod_pay_open" for o in orders_store))
    # Batal saat QRIS sudah dibuat: cek bayar dulu, batalkan order INI.
    reset()
    a = make_tnod(code=CODE1, status="awaiting_karuhun", tnod_no=1,
                  karuhun_amount=10007)
    check_paid_result[:] = ["unpaid", None]
    b._tnod_cancel(BUYER, a["order_id"])
    check("batal QRIS belum bayar -> cancelled", a.get("status") == "cancelled")
    check("batal QRIS pudar QR", fades == [(BUYER, a["order_id"])])
    reset()
    a = make_tnod(code=CODE1, status="awaiting_karuhun", tnod_no=1,
                  karuhun_amount=10007)
    check_paid_result[:] = ["paid", "tx1"]
    b._tnod_cancel(BUYER, a["order_id"])
    check("batal QRIS sudah bayar ditolak", a.get("status") == "awaiting_karuhun")


def test_cancel_spam():
    # Menekan batal pada order yang SUDAH batal: teks benar, sekali saja,
    # tombol basi dinetralkan, tidak ada spam teks lama.
    reset()
    a = make_tnod(code=CODE1, status="tnod_pay_open", tnod_pay_until=now() + 600)
    b._tnod_cancel(BUYER, a["order_id"])
    check("batal pertama -> cancelled", a.get("status") == "cancelled")
    sent[:] = []
    tg_calls[:] = []
    msg = {"message_id": 99}
    b._tnod_cancel(BUYER, a["order_id"], message=msg)
    b._tnod_cancel(BUYER, a["order_id"], message=msg)
    b._tnod_cancel(BUYER, a["order_id"], message=msg)
    check("batal sudah-batal: teks benar sekali saja",
          sum(1 for s in sent if "sudah dibatalkan" in (s[1] or "")) == 1)
    check("batal sudah-batal: teks lama TIDAK muncul",
          not any("sudah tidak bisa dibatalkan" in (s[1] or "") for s in sent))
    check("batal sudah-batal: tombol basi dinetralkan",
          any(m == "editMessageReplyMarkup"
              and (p.get("message_id") == 99)
              and (p.get("reply_markup") or {}).get("inline_keyboard") == []
              for m, p in tg_calls))


def _fake_create_karuhun_ok(order):
    return {"ok": True, "json": {"data": {
        "token": "tok-test", "qris_string": "000201010212",
        "amount": 10007}}}


def _fake_send_photo(chat_id, path, caption=None, reply_markup=None,
                     parse_mode=None, **kw):
    photos.append((chat_id, path, caption, reply_markup))
    return {"ok": True, "result": {"message_id": 77}}


def _cancel_btn(kb):
    return [x for x in _flat_kb(kb or {})
            if (x.get("callback_data") or "").startswith("topnod_cancel:")]


def test_qris_cancel_button():
    # (a) Layar QRIS TopNod membawa tombol Batal (topnod_cancel, merah).
    reset()
    _old_qris = b.show_karuhun_qris
    _old_create = b.karuhun_create_transaction
    _old_qr = b.karuhun_qr_image_local
    _old_photo = b.send_photo
    try:
        b.show_karuhun_qris = _real_show_karuhun_qris
        b.karuhun_create_transaction = _fake_create_karuhun_ok
        b.karuhun_qr_image_local = lambda qr_str, oid: "/tmp/fake-qr.jpg"
        b.send_photo = _fake_send_photo
        o = make_tnod(status="tnod_pay_open", tnod_pay_until=now() + 600)
        ok = b.show_karuhun_qris(BUYER, o, orders_store)
        btn = _cancel_btn(photos[-1][3]) if photos else []
        check("QRIS TopNod ada tombol Batal", ok is True and len(photos) == 1
              and len(btn) == 1 and btn[0].get("text") == "❌ Batalkan"
              and btn[0].get("style") == "danger"
              and btn[0].get("callback_data") == "topnod_cancel:%s" % o["order_id"])
        check("QRIS TopNod status awaiting_karuhun",
              o.get("status") == "awaiting_karuhun")
        # (b) Layar QRIS GSuite tetap TANPA tombol batal.
        photos[:] = []
        g = make_gsuite(status="awaiting_payment_choice")
        ok2 = b.show_karuhun_qris(BUYER, g, orders_store)
        check("QRIS GSuite tanpa tombol batal", ok2 is True and len(photos) == 1
              and photos[-1][3] is None)
    finally:
        b.show_karuhun_qris = _old_qris
        b.karuhun_create_transaction = _old_create
        b.karuhun_qr_image_local = _old_qr
        b.send_photo = _old_photo
    # (c) Label: layar status order hanya "Batalkan", tanpa kata Antrean.
    reset()
    a = make_tnod(status="tnod_pay_open", tnod_pay_until=now() + 600, tnod_no=1)
    b.show_tnod_status(BUYER)
    kb = (edits[-1][2] if edits else {}) or {}
    btn = _cancel_btn(kb)
    check("status order: tombol Batalkan saja", len(btn) == 1
          and btn[0].get("text") == "❌ Batalkan")
    check("status order: tanpa kata Antrean", "Antrean" not in (edits[-1][1] or ""))
    # Pesan rebutan dari _tnod_notify_all_waiters: tanpa tombol, tanpa order.
    reset()
    b._tnod_join_waitlist(BUYER2, CODE2)
    b._tnod_notify_all_waiters()
    check("pesan rebutan: teks kabar semua + rebutan",
          any(s[0] == BUYER2 and "Slot TopNod sudah terbuka" in (s[1] or "")
              and "Siapa cepat, dia dapat" in (s[1] or "") for s in sent))
    check("pesan rebutan: tanpa order otomatis",
          not any(o.get("status") == "tnod_pay_open" for o in orders_store))
    check("pesan rebutan: penunggu tetap di daftar tunggu",
          len(b._tnod_waitlist()) == 1)
    # (d) Batal QRIS belum bayar -> cancelled + penunggu dikabari rebutan.
    reset()
    a = make_tnod(code=CODE1, status="awaiting_karuhun", tnod_no=1, karuhun_amount=10007)
    b._tnod_join_waitlist(BUYER2, CODE2)
    check_paid_result[:] = ["unpaid", None]
    b._tnod_cancel(BUYER, a["order_id"])
    check("batal QRIS belum bayar -> cancelled", a.get("status") == "cancelled")
    check("batal QRIS kabari penunggu (pesan rebutan)",
          any(s[0] == BUYER2 and "Slot TopNod sudah terbuka" in (s[1] or "")
              for s in sent))
    check("batal QRIS: penunggu tetap di daftar tunggu",
          len(b._tnod_waitlist()) == 1)
    check("batal QRIS: TIDAK ada order otomatis",
          not any(o.get("buyer_chat_id") == BUYER2
                  and o.get("status") == "tnod_pay_open" for o in orders_store))
    reset()
    a = make_tnod(code=CODE1, status="awaiting_karuhun", tnod_no=1, karuhun_amount=10007)
    check_paid_result[:] = ["unpaid", None]
    b._tnod_cancel(BUYER, a["order_id"])
    check("batal QRIS daftar tunggu kosong: fitur tetap bebas",
          a.get("status") == "cancelled"
          and not any(o.get("status") == "tnod_pay_open" for o in orders_store)
          and b._tnod_lock_holder() is None)
    # (e) Batal QRIS sudah bayar -> ditolak.
    reset()
    a = make_tnod(code=CODE1, status="awaiting_karuhun", tnod_no=1, karuhun_amount=10007)
    check_paid_result[:] = ["paid", "tx1"]
    b._tnod_cancel(BUYER, a["order_id"])
    check("batal QRIS sudah bayar ditolak", a.get("status") == "awaiting_karuhun")
    # (f) /batal untuk TopNod awaiting_karuhun sampai ke _tnod_cancel.
    reset()
    a = make_tnod(code=CODE1, status="awaiting_karuhun", tnod_no=1, karuhun_amount=10007)
    b._tnod_join_waitlist(BUYER2, CODE2)
    check_paid_result[:] = ["unpaid", None]
    b.handle_message({"chat": {"id": BUYER},
                      "from": {"id": BUYER, "username": "pembeli"},
                      "text": "/batal"})
    check("/batal QRIS TopNod -> cancelled", a.get("status") == "cancelled")
    check("/batal QRIS TopNod kabari penunggu (pesan rebutan)",
          any(s[0] == BUYER2 and "Slot TopNod sudah terbuka" in (s[1] or "")
              for s in sent))
    check("/batal QRIS TopNod: TIDAK ada order otomatis",
          not any(o.get("buyer_chat_id") == BUYER2
                  and o.get("status") == "tnod_pay_open" for o in orders_store))
    check("/batal QRIS TopNod pesan khas TopNod",
          any("Pesanan TopNod" in (s[1] or "") for s in sent))


def test_handle_expired():
    reset()
    a = make_tnod(code=CODE1, status="awaiting_karuhun", tnod_no=1,
                  karuhun_amount=10007)
    b._tnod_join_waitlist(BUYER2, CODE2)
    b._tnod_handle_expired(a)
    check("expired QRIS batalkan order", a.get("status") == "cancelled")
    check("expired QRIS pudar QR", fades == [(BUYER, a["order_id"])])
    check("expired QRIS kabari penunggu (pesan rebutan)",
          any(s[0] == BUYER2 and "Slot TopNod sudah terbuka" in (s[1] or "")
              for s in sent))
    check("expired QRIS: TIDAK ada order otomatis",
          not any(o.get("buyer_chat_id") == BUYER2
                  and o.get("status") == "tnod_pay_open" for o in orders_store))


def test_late_payment_credit():
    reset()
    o = make_tnod(status="cancelled", karuhun_amount=10007)
    ok = b._tnod_credit_late_payment(o, "tx-late")
    check("bayar terlambat dikredit ke dompet", ok is True
          and credits == [(BUYER, 10007, "TopNod %s (bayar terlambat/ganda)" % o["order_id"])])
    check("bayar terlambat kabari pembeli", any(
        s[0] == BUYER and "masuk ke dompet kamu" in (s[1] or "") for s in sent))
    ok2 = b._tnod_credit_late_payment(o, "tx-late")
    check("bayar terlambat idempoten (tidak dobel kredit)",
          ok2 is False and len(credits) == 1)


def test_admin_work_flow():
    reset()
    a = make_tnod(code=CODE1, status="tnod_paid", tnod_no=1)
    b._tnod_join_waitlist(BUYER2, CODE2)
    b._tnod_start(ADMIN, a["order_id"])
    check("admin mulai -> working 0/10", a.get("status") == "tnod_working"
          and a.get("tnod_progress") == 0)
    check("admin mulai kabari pembeli", any(
        s[0] == BUYER and "mulai mengerjakan" in (s[1] or "") for s in sent))
    b._tnod_progress(ADMIN, a["order_id"])
    check("progres +5 jadi 5/10", a.get("tnod_progress") == 5)
    b._tnod_done(ADMIN, a["order_id"])
    check("selesai ditolak kalau progres < 10", a.get("status") == "tnod_working")
    b._tnod_progress(ADMIN, a["order_id"])
    check("progres +5 jadi 10/10", a.get("tnod_progress") == 10)
    b._tnod_done(ADMIN, a["order_id"])
    check("selesai status done + stempel selesai",
          a.get("status") == "done" and int(a.get("tnod_done_at") or 0) > 0)
    check("selesai kabari pembeli", any(
        s[0] == BUYER and "selesai! 10/10" in (s[1] or "") for s in sent))
    check("selesai kabari penunggu (pesan rebutan)",
          any(s[0] == BUYER2 and "Slot TopNod sudah terbuka" in (s[1] or "")
              for s in sent))
    check("selesai kabari admin selesai",
          any(s[0] == ADMIN and "SELESAI" in (s[1] or "")
              and "10/10" in (s[1] or "") for s in sent))


def test_admin_refund():
    reset()
    a = make_tnod(code=CODE1, status="tnod_paid", tnod_no=1, karuhun_amount=10007)
    b._tnod_join_waitlist(BUYER2, CODE2)
    b._tnod_refund_request(ADMIN, a["order_id"])
    check("refund minta konfirmasi", a.get("tnod_refund_pending") is True
          and any("Refund order TopNod" in (e[1] or "") for e in edits))
    b._tnod_refund_confirm(ADMIN, a["order_id"])
    check("refund konfirmasi status refunded",
          a.get("status") == "refunded"
          and a.get("refunded_via") == "admin_manual")
    check("refund kabari pembeli transfer manual", any(
        s[0] == BUYER and "transfer manual" in (s[1] or "") for s in sent))
    check("refund kabari penunggu (pesan rebutan)",
          any(s[0] == BUYER2 and "Slot TopNod sudah terbuka" in (s[1] or "")
              for s in sent))
    check("refund kabari admin buka (refund)",
          any(s[0] == ADMIN and "TERBUKA" in (s[1] or "")
              and "di-refund" in (s[1] or "") for s in sent))
    # Refund tanpa konfirmasi dulu ditolak.
    reset()
    a = make_tnod(code=CODE1, status="tnod_paid", tnod_no=1)
    b._tnod_refund_confirm(ADMIN, a["order_id"])
    check("refund tanpa konfirmasi ditolak", a.get("status") == "tnod_paid")


def test_has_completed_excludes_topnod():
    reset()
    make_tnod(status="done")
    check("order TopNod selesai TIDAK habiskan promo GSuite",
          b.has_completed_order(BUYER) is False)
    make_gsuite(status="done")
    check("order GSuite selesai tetap hitung promo",
          b.has_completed_order(BUYER) is True)


def test_input_code_flow():
    reset()
    state_store[str(ADMIN)] = {"input": "tnod_code"}
    b.handle_input_state(ADMIN, "admin", "TRTN1_XYZABC")
    check("input kode buat order pay_open (langsung kunci)", len(orders_store) == 1
          and orders_store[0].get("status") == "tnod_pay_open")
    check("input kode simpan kode", orders_store[0].get("tnod_code") == "TRTN1_XYZABC")
    reset()
    state_store[str(ADMIN)] = {"input": "tnod_code"}
    b.handle_input_state(ADMIN, "admin", "KODE_SALAH")
    check("input kode tanpa prefix ditolak", orders_store == []
          and any("diawali TRTN1_" in (s[1] or "") for s in sent))
    reset()
    make_tnod(chat_id=ADMIN, code=CODE1, status="tnod_pay_open")
    state_store[str(ADMIN)] = {"input": "tnod_code"}
    b.handle_input_state(ADMIN, "admin", CODE2)
    check("input kode kedua ditolak selagi ada order aktif", len(orders_store) == 1)
    # Input kode saat fitur terkunci orang lain -> daftar tunggu.
    reset()
    make_tnod(chat_id=BUYER2, code=CODE2, status="tnod_pay_open",
              tnod_pay_until=now() + 600)
    state_store[str(ADMIN)] = {"input": "tnod_code"}
    b.handle_input_state(ADMIN, "admin", CODE1)
    check("input kode saat terkunci -> masuk daftar tunggu",
          len(orders_store) == 1
          and orders_store[0].get("buyer_chat_id") == BUYER2
          and len(b._tnod_waitlist()) == 1
          and b._tnod_waitlist()[0].get("chat_id") == ADMIN)


def test_no_queue_text():
    import re
    reset()
    make_tnod(code=CODE1, status="tnod_working", tnod_no=1, tnod_progress=5)
    make_tnod(chat_id=BUYER2, code=CODE2, status="tnod_pay_open",
              tnod_pay_until=now() + 600)
    b.show_tnod_intro(BUYER)
    b.show_tnod_order(BUYER)
    b.show_tnod_status(BUYER)
    b.show_tnod_admin(ADMIN)
    _texts = [e[1] or "" for e in edits]
    check("layar pembeli tanpa judul Antrean TopNod",
          not any("Antrean TopNod" in t for t in _texts))
    check("layar pembeli tanpa daftar Antrean:",
          not any("Antrean:" in t for t in _texts))
    check("layar pembeli tanpa nomor antrean #N",
          not any(re.search(r"#\d", t) for t in _texts))
    check("intro terkunci tampilkan teks tunggu kerja",
          any("⏳ Admin sedang mengerjakan orderan lain, harap tunggu ya." in t
              for t in _texts))
    check("intro terkunci tawarkan daftar tunggu",
          any("daftar tunggu" in t for t in _texts))
    # Skenario kunci tahap bayar: teksnya beda.
    reset()
    make_tnod(chat_id=BUYER2, code=CODE2, status="tnod_pay_open",
              tnod_pay_until=now() + 600)
    b.show_tnod_intro(BUYER)
    check("intro terkunci tahap bayar tampilkan teks tunggu",
          any("⏳ Sedang diorder orang lain, harap tunggu ya." in (e[1] or "")
              for e in edits))
    check("halaman terkunci tanpa S&K",
          not any("Syarat & Ketentuan" in (e[1] or "") for e in edits))


def test_locked_page_separate():
    """Halaman terkunci TopNod (4 Des 2026, kata Sendy): halaman SENDIRI,
    bukan tempelan di bawah S&K; selama terkunci S&K tidak bisa dibuka."""
    # Tahap bayar: intro pengetuk lain -> halaman terkunci saja.
    reset()
    make_tnod(chat_id=BUYER2, code=CODE2, status="tnod_pay_open",
              tnod_pay_until=now() + 600)
    b.show_tnod_intro(BUYER)
    _t = edits[-1][1] if edits else ""
    _kb = edits[-1][2] if edits else {}
    check("halaman terkunci ada judul + emoji",
          "🔒 TopNod x USDC (Spin) 🎡" in _t)
    check("halaman terkunci tahap bayar teks baru",
          "⏳ Sedang diorder orang lain, harap tunggu ya." in _t)
    check("halaman terkunci ada baris daftar tunggu",
          "👆 Ketuk tombol di bawah untuk ikut daftar tunggu. Begitu slot "
          "kebuka, semua penunggu dikabari bareng, siapa cepat dia dapat. 🔔" in _t)
    check("halaman terkunci tanpa S&K",
          "Syarat & Ketentuan" not in _t)
    _join = [x for x in _flat_kb(_kb)
             if x.get("callback_data") == "tnod_waitlist_join"]
    check("halaman terkunci tombol Ikut Daftar Tunggu",
          bool(_join) and _join[0].get("text") == "🎡 Ikut Daftar Tunggu")
    check("halaman terkunci tanpa tombol Jasa Referral",
          not [x for x in _flat_kb(_kb)
               if x.get("callback_data") == "topnod_order"])
    # Tahap admin kerjakan order berbayar: teks kunci beda.
    reset()
    make_tnod(chat_id=BUYER2, code=CODE2, status="tnod_working",
              tnod_progress=5)
    b.show_tnod_intro(BUYER)
    _t = edits[-1][1] if edits else ""
    check("halaman terkunci tahap kerja teks baru",
          "⏳ Admin sedang mengerjakan orderan lain, harap tunggu ya." in _t)
    check("halaman terkunci tahap kerja tanpa S&K",
          "Syarat & Ketentuan" not in _t)
    # Tidak terkunci -> S&K tampil normal.
    reset()
    b.show_tnod_intro(BUYER)
    check("tidak terkunci: S&K tampil normal",
          any("Syarat & Ketentuan" in (e[1] or "") for e in edits))
    # Pemegang kunci sendiri tetap lihat S&K (bukan halaman terkunci).
    reset()
    make_tnod(chat_id=BUYER2, code=CODE2, status="tnod_pay_open",
              tnod_pay_until=now() + 600)
    b.show_tnod_intro(BUYER2)
    check("pemegang kunci sendiri tetap lihat S&K",
          any("Syarat & Ketentuan" in (e[1] or "") for e in edits))
    # Layar order saat terkunci -> halaman terkunci juga (bukan tempelan).
    reset()
    make_tnod(chat_id=BUYER2, code=CODE2, status="tnod_pay_open",
              tnod_pay_until=now() + 600)
    b.show_tnod_order(BUYER)
    _t = edits[-1][1] if edits else ""
    check("layar order terkunci jadi halaman terkunci",
          "🔒 TopNod x USDC (Spin) 🎡" in _t
          and "Syarat & Ketentuan" not in _t)
    check("layar order terkunci tanpa teks order",
          "10 referral = Rp10.000" not in _t)
    # Sudah masuk daftar tunggu -> tanpa tombol gabung lagi.
    reset()
    make_tnod(chat_id=BUYER2, code=CODE2, status="tnod_pay_open",
              tnod_pay_until=now() + 600)
    b._tnod_join_waitlist(BUYER)
    b.show_tnod_intro(BUYER)
    _t = edits[-1][1] if edits else ""
    _kb = edits[-1][2] if edits else {}
    check("penunggu: halaman terkunci tanpa tombol gabung",
          "Kamu sudah masuk daftar tunggu" in _t
          and not [x for x in _flat_kb(_kb)
                   if x.get("callback_data") == "tnod_waitlist_join"])
    check("penunggu: halaman terkunci sebut kabar bareng + rebutan",
          "semua penunggu dikabari bareng, siapa cepat dia dapat" in _t)
    # Jalur callback (tombol menu / Jasa Referral) juga ke halaman terkunci.
    reset()
    make_tnod(chat_id=BUYER2, code=CODE2, status="tnod_pay_open",
              tnod_pay_until=now() + 600)
    b.handle_callback(_cb(BETA, "topnod"))
    check("callback topnod saat terkunci -> halaman terkunci",
          bool(edits) and "🔒 TopNod x USDC (Spin) 🎡" in (edits[-1][1] or "")
          and "Syarat & Ketentuan" not in (edits[-1][1] or ""))
    edits[:] = []
    b.handle_callback(_cb(BETA, "topnod_order"))
    check("callback topnod_order saat terkunci -> halaman terkunci",
          bool(edits) and "🔒 TopNod x USDC (Spin) 🎡" in (edits[-1][1] or "")
          and "Syarat & Ketentuan" not in (edits[-1][1] or ""))


def test_entry_window_10min():
    """Batas 10 menit halaman awal TopNod (Sendy, 4 Des 2026 15:50 WIB):
    ketuk Order langsung pegang kunci (entry), ketuk Order kedua tidak
    kirim prompt kedua, kode dalam window jadi pay_open, lewat 10 menit
    entry lepas + penunggu berikut dikabari."""
    check("batas ketik kode 10 menit", b.TNOD_ENTRY_WINDOW == 600)
    # Ketuk Order -> entry pegang kunci, prompt ketik kode SEKALI.
    reset()
    b.handle_callback(_cb(BETA, "topnod_buy"))
    _entry = b._tnod_entry()
    check("ketuk Order buat entry 10 menit",
          _entry and _entry.get("chat_id") == BETA
          and now() < int(_entry.get("until") or 0) <= now() + 600)
    check("entry pegang kunci",
          (b._tnod_lock_holder() or {}).get("kind") == "entry")
    check("ketuk Order kirim prompt ketik kode sekali",
          len([s for s in sent if "Ketik kode referral" in (s[1] or "")]) == 1
          and (state_store.get(str(BETA)) or {}).get("input") == "tnod_code")
    # Pembeli lain ketuk Order selagi entry aktif -> daftar tunggu.
    b.handle_callback(_cb(ADMIN, "topnod_buy"))
    check("pembeli lain saat entry aktif masuk daftar tunggu",
          len(b._tnod_waitlist()) == 1
          and b._tnod_waitlist()[0].get("chat_id") == ADMIN
          and (b._tnod_entry() or {}).get("chat_id") == BETA)
    check("pembeli lain saat entry aktif lihat halaman terkunci",
          any("🔒 TopNod x USDC (Spin) 🎡" in (e[1] or "") for e in edits))
    # Ketuk Order kedua oleh pemegang entry: TIDAK ada prompt kedua.
    b.handle_callback(_cb(BETA, "topnod_buy"))
    check("ketuk Order kedua tidak kirim prompt kedua",
          len([s for s in sent if "Ketik kode referral" in (s[1] or "")]) == 1)
    check("ketuk Order kedua kirim pengingat singkat sisa waktu",
          any("masih punya waktu" in (s[1] or "") and "menit" in (s[1] or "")
              for s in sent))
    # Pemegang entry tetap lihat S&K / layar order (bukan halaman terkunci).
    edits[:] = []
    b.show_tnod_intro(BETA)
    check("pemegang entry tetap lihat S&K",
          any("Syarat & Ketentuan" in (e[1] or "") for e in edits))
    edits[:] = []
    b.show_tnod_order(BETA)
    check("pemegang entry tetap lihat layar order",
          any("10 referral = Rp10.000" in (e[1] or "") for e in edits))
    # Kode diketik dalam window -> pay_open, entry dikonsumsi.
    b.handle_input_state(BETA, "tester", CODE1)
    check("kode dalam window jadi pay_open",
          len(orders_store) == 1
          and orders_store[0].get("status") == "tnod_pay_open")
    check("entry dikonsumsi setelah order dibuat",
          b._tnod_entry() is None
          and (b._tnod_lock_holder() or {}).get("kind") == "order")
    # Timeout entry: lepas + kabari pembeli + SEMUA penunggu dikabari (rebutan).
    reset()
    b.handle_callback(_cb(BETA, "topnod_buy"))
    b.handle_callback(_cb(ADMIN, "topnod_buy"))
    check("sebelum timeout entry masih ada",
          b._tnod_entry() is not None and len(b._tnod_waitlist()) == 1)
    n = b.tnod_sweep_once(now() + 700)
    check("sweep lepas entry lewat 10 menit",
          n >= 1 and b._tnod_entry() is None)
    check("sweep kabari pembeli entry habis",
          any(s[0] == BETA
              and "Waktu 10 menit untuk ketik kode referral sudah habis" in (s[1] or "")
              for s in sent))
    check("sweep kabari penunggu setelah entry habis (rebutan)",
          any(s[0] == ADMIN and "Slot TopNod sudah terbuka" in (s[1] or "")
              for s in sent))
    check("sweep: penunggu tetap di daftar tunggu",
          len(b._tnod_waitlist()) == 1)
    check("sweep kabari admin buka (tidak ketik kode)",
          any(s[0] == ADMIN and "TERBUKA" in (s[1] or "")
              and "tidak ketik kode" in (s[1] or "") for s in sent))
    # Penunggu yang dikabari ketuk Order: menang rebutan, dapat entry 10 menit.
    sent[:] = []
    b.handle_callback(_cb(ADMIN, "topnod_buy"))
    check("penunggu ketuk Order: dapat entry 10 menit",
          (b._tnod_entry() or {}).get("chat_id") == ADMIN)
    check("penunggu ketuk Order: prompt ketik kode sekali",
          len([s for s in sent if "Ketik kode referral" in (s[1] or "")]) == 1)
    check("penunggu ketuk Order: admin dikabari kunci (entry)",
          any(s[0] == ADMIN and "TERKUNCI" in (s[1] or "")
              and "ketik kode referral" in (s[1] or "") for s in sent))
    # Penunggu ketik kode langsung (tanpa ketuk Order) saat slot bebas:
    # order tetap dibuat, penunggu keluar dari daftar tunggu.
    reset()
    b._tnod_join_waitlist(BETA)
    state_store[str(BETA)] = {"input": "tnod_code"}
    b.handle_input_state(BETA, "tester", CODE1)
    check("penunggu ketik kode langsung jadi pay_open",
          len(orders_store) == 1
          and orders_store[0].get("status") == "tnod_pay_open")
    check("penunggu keluar dari daftar tunggu setelah order dibuat",
          b._tnod_waitlist() == [])


def test_tnod_intro_button():
    """Tombol "🎡 Buka TopNod" (4 Des 2026): callback tnod_intro dulu
    MATI (tidak ada handler di handle_callback); sekarang membuka intro
    seperti "topnod" — gate beta + cek kunci lewat show_tnod_intro."""
    # Penunggu di daftar tunggu ketuk Buka TopNod saat slot bebas -> intro (S&K).
    reset()
    b._tnod_join_waitlist(BETA)
    b.handle_callback(_cb(BETA, "tnod_intro"))
    check("tnod_intro penunggu saat bebas buka intro S&K",
          any("Syarat & Ketentuan" in (e[1] or "") for e in edits)
          and not any("Fitur ini belum tersedia." in (s[1] or "") for s in sent))
    # Pembeli biasa (dibuka untuk umum) -> bisa buka intro.
    reset()
    b.handle_callback(_cb(BUYER, "tnod_intro"))
    check("tnod_intro pembeli biasa bisa buka intro",
          not any("Fitur ini belum tersedia." in (s[1] or "") for s in sent))
    # Kunci dipegang orang lain -> halaman terkunci.
    reset()
    b._tnod_join_waitlist(BETA)
    make_tnod(chat_id=BUYER2, code=CODE2, status="tnod_pay_open",
              tnod_pay_until=now() + 600)
    b.handle_callback(_cb(BETA, "tnod_intro"))
    check("tnod_intro terkunci -> halaman terkunci",
          bool(edits) and "🔒 TopNod x USDC (Spin) 🎡" in (edits[-1][1] or "")
          and "Syarat & Ketentuan" not in (edits[-1][1] or ""))


def test_back_releases_lock():
    """Kembali ke menu melepas kunci seketika (cacat 4 Des 2026, kata
    Sendy): pemegang entry/pay_open kembali ke menu -> kunci lepas +
    penunggu pertama dikabari LANGSUNG (tanpa tunggu sweep 30 detik)."""
    # Tombol Kembali layar order/status pakai callback topnod_back.
    reset()
    b.show_tnod_order(BETA)
    _kb = (edits[-1][2] if edits else {}) or {}
    check("layar order tombol Kembali pakai topnod_back",
          any(x.get("callback_data") == "topnod_back" for x in _flat_kb(_kb))
          and not any(x.get("callback_data") == "topnod"
                      for x in _flat_kb(_kb)))
    reset()
    a = make_tnod(chat_id=BETA, status="tnod_pay_open",
                  tnod_pay_until=now() + 600)
    edits[:] = []
    b.show_tnod_status(BETA)
    _kb = (edits[-1][2] if edits else {}) or {}
    check("layar status tombol Kembali pakai topnod_back",
          any(x.get("callback_data") == "topnod_back" for x in _flat_kb(_kb)))
    # (a) Pemegang entry ketuk Kembali dari layar order.
    reset()
    b.handle_callback(_cb(BETA, "topnod_buy"))       # entry BETA
    b.handle_callback(_cb(ADMIN, "topnod_buy"))      # ADMIN -> waitlist
    check("skenario: entry BETA + penunggu ADMIN",
          b._tnod_entry() is not None and len(b._tnod_waitlist()) == 1)
    sent[:] = []
    edits[:] = []
    b.handle_callback(_cb(BETA, "topnod_back"))
    check("kembali entry: kunci lepas seketika",
          b._tnod_entry() is None)
    check("kembali entry: state ketik kode dibersihkan",
          str(BETA) not in state_store)
    check("kembali entry: penunggu dikabari seketika tanpa sweep",
          any(s[0] == ADMIN and "Slot TopNod sudah terbuka" in (s[1] or "")
              for s in sent))
    check("kembali entry: penunggu tetap di daftar tunggu",
          len(b._tnod_waitlist()) == 1)
    check("kembali entry: intro jadi S&K (slot bebas, tanpa hold)",
          bool(edits) and "Syarat & Ketentuan" in (edits[-1][1] or ""))
    # (b) Pemegang pay_open ketuk Kembali dari layar status.
    reset()
    a = make_tnod(chat_id=BETA, code=CODE1, status="tnod_pay_open",
                  tnod_pay_until=now() + 600)
    b._tnod_join_waitlist(ADMIN)
    sent[:] = []
    b.handle_callback(_cb(BETA, "topnod_back"))
    check("kembali pay_open: order batal",
          a.get("status") == "cancelled")
    check("kembali pay_open: pembeli dikabari batal",
          any(s[0] == BETA and "Order TopNod dibatalkan." in (s[1] or "")
              for s in sent))
    check("kembali pay_open: penunggu dikabari seketika tanpa sweep",
          any(s[0] == ADMIN and "Slot TopNod sudah terbuka" in (s[1] or "")
              for s in sent))
    check("kembali pay_open: penunggu tetap di daftar tunggu",
          len(b._tnod_waitlist()) == 1)
    # (c) /start pemegang entry -> kunci lepas + penunggu dikabari.
    reset()
    _old_start = (b.load_users, b.save_users, b.get_products,
                  b.welcome_text, b.send_menu_photo)
    _users = {}
    try:
        b.load_users = lambda: _users
        b.save_users = lambda u: _users.update(u) or True
        b.get_products = lambda force=False: []
        b.welcome_text = lambda chat_id, username, products: "MENU UTAMA"
        b.send_menu_photo = lambda chat_id, username, products=None: {"ok": True}
        b.handle_callback(_cb(BETA, "topnod_buy"))
        b.handle_callback(_cb(ADMIN, "topnod_buy"))
        sent[:] = []
        b.handle_message({"chat": {"id": BETA},
                          "from": {"id": BETA, "username": "tester",
                                   "first_name": "Tester"},
                          "text": "/start", "message_id": 1})
        check("/start pemegang entry: kunci lepas",
              b._tnod_entry() is None)
        check("/start pemegang entry: penunggu dikabari seketika",
              any(s[0] == ADMIN and "Slot TopNod sudah terbuka" in (s[1] or "")
                  for s in sent))
    finally:
        (b.load_users, b.save_users, b.get_products,
         b.welcome_text, b.send_menu_photo) = _old_start
    # (d) Order berbayar (tnod_paid) kembali -> TIDAK dilepas.
    reset()
    a = make_tnod(chat_id=BETA, code=CODE1, status="tnod_paid")
    b._tnod_join_waitlist(ADMIN)
    sent[:] = []
    b.handle_callback(_cb(BETA, "topnod_back"))
    check("kembali order berbayar: order TIDAK batal",
          a.get("status") == "tnod_paid")
    check("kembali order berbayar: penunggu TIDAK dikabari",
          not any(s[0] == ADMIN and "Slot TopNod sudah terbuka" in (s[1] or "")
                  for s in sent)
          and len(b._tnod_waitlist()) == 1)
    # (e) QRIS sudah muncul (awaiting_karuhun): belum bayar -> batal +
    # kabari penunggu; sudah bayar -> TIDAK batal (fail closed).
    reset()
    a = make_tnod(chat_id=BETA, code=CODE1, status="awaiting_karuhun",
                  karuhun_amount=10007)
    b._tnod_join_waitlist(ADMIN)
    check_paid_result[:] = ["unpaid", None]
    b.handle_callback(_cb(BETA, "topnod_back"))
    check("kembali QRIS belum bayar: order batal",
          a.get("status") == "cancelled")
    check("kembali QRIS belum bayar: QRIS dipudarkan",
          fades == [(BETA, a["order_id"])])
    check("kembali QRIS belum bayar: penunggu dikabari seketika",
          any(s[0] == ADMIN and "Slot TopNod sudah terbuka" in (s[1] or "")
              for s in sent))
    reset()
    a = make_tnod(chat_id=BETA, code=CODE1, status="awaiting_karuhun",
                  karuhun_amount=10007)
    b._tnod_join_waitlist(ADMIN)
    check_paid_result[:] = ["paid", "tx1"]
    b.handle_callback(_cb(BETA, "topnod_back"))
    check("kembali QRIS sudah bayar: order TIDAK batal",
          a.get("status") == "awaiting_karuhun")
    check("kembali QRIS sudah bayar: penunggu TIDAK dikabari",
          not any(s[0] == ADMIN and "Slot TopNod sudah terbuka" in (s[1] or "")
                  for s in sent))
    # (f) Dua penunggu: kunci lepas -> KEDUANYA dikabari bareng (rebutan).
    reset()
    b.handle_callback(_cb(BETA, "topnod_buy"))       # entry BETA
    b.handle_callback(_cb(ADMIN, "topnod_buy"))      # ADMIN -> waitlist
    b.handle_callback(_cb(BUYER2, "topnod_buy"))     # BUYER2 -> waitlist
    check("skenario: entry BETA + 2 penunggu",
          b._tnod_entry() is not None and len(b._tnod_waitlist()) == 2)
    sent[:] = []
    b.handle_callback(_cb(BETA, "topnod_back"))
    check("kembali entry: kunci lepas seketika",
          b._tnod_entry() is None)
    check("kembali entry: kedua penunggu dikabari bareng",
          any(s[0] == ADMIN and "Slot TopNod sudah terbuka" in (s[1] or "")
              for s in sent)
          and any(s[0] == BUYER2 and "Slot TopNod sudah terbuka" in (s[1] or "")
                  for s in sent))
    check("kembali entry: kedua penunggu tetap di daftar tunggu",
          len(b._tnod_waitlist()) == 2)
    # (g) /batal pemegang entry -> kunci lepas, pesan batal sekali.
    reset()
    b.handle_callback(_cb(BETA, "topnod_buy"))
    check("skenario /batal: entry BETA aktif", b._tnod_entry() is not None)
    sent[:] = []
    b.handle_message({"chat": {"id": BETA},
                      "from": {"id": BETA, "username": "tester"},
                      "text": "/batal"})
    check("/batal pemegang entry: kunci lepas",
          b._tnod_entry() is None)
    check("/batal pemegang entry: pesan batal sekali",
          sum(1 for s in sent if s[0] == BETA
              and "Order TopNod dibatalkan." in (s[1] or "")) == 1)
    # (h) Audit Batalkan: penunggu dikabari seketika (pesan, bukan sweep).
    reset()
    a = make_tnod(chat_id=BETA, code=CODE1, status="tnod_pay_open",
                  tnod_pay_until=now() + 600)
    b._tnod_join_waitlist(ADMIN)
    sent[:] = []
    b._tnod_cancel(BETA, a["order_id"])
    check("audit batal: penunggu dikabari seketika (pesan rebutan)",
          any(s[0] == ADMIN and "Slot TopNod sudah terbuka" in (s[1] or "")
              for s in sent))
    # (i) Tombol Kembali ke Menu dari intro saat pegang entry.
    reset()
    _old_menu = (b.get_products, b.welcome_text, b.send_menu_photo)
    try:
        b.get_products = lambda force=False: []
        b.welcome_text = lambda chat_id, username, products: "MENU UTAMA"
        b.send_menu_photo = lambda chat_id, username, products=None: {"ok": True}
        b.handle_callback(_cb(BETA, "topnod_buy"))
        b.handle_callback(_cb(ADMIN, "topnod_buy"))
        sent[:] = []
        b.handle_callback(_cb(BETA, "menu"))
        check("menu dari intro pemegang entry: kunci lepas",
              b._tnod_entry() is None)
        check("menu dari intro pemegang entry: penunggu dikabari seketika",
              any(s[0] == ADMIN and "Slot TopNod sudah terbuka" in (s[1] or "")
                  for s in sent))
    finally:
        (b.get_products, b.welcome_text, b.send_menu_photo) = _old_menu


def test_waitlist_confirm_once():
    """Konfirmasi daftar tunggu hanya sekali (cacat 4 Des 2026): ketuk
    Order saat terkunci lalu tombol Ikut Daftar Tunggu (berkali-kali)
    hanya kirim SATU konfirmasi, teksnya kanonis di semua jalur."""
    reset()
    make_tnod(chat_id=BUYER2, code=CODE2, status="tnod_pay_open",
              tnod_pay_until=now() + 600)
    # (a) Ketuk Order saat terkunci -> gabung + konfirmasi SEKALI.
    b.handle_callback(_cb(BETA, "topnod_buy"))
    check("ketuk Order terkunci: konfirmasi sekali",
          sum(1 for s in sent if (s[1] or "") == b.TNOD_WAITLIST_JOINED_TEXT) == 1)
    # (b) Tombol Ikut Daftar Tunggu (sudah menunggu) -> TANPA konfirmasi lagi.
    b.handle_callback(_cb(BETA, "tnod_waitlist_join"))
    check("tombol gabung kedua: tanpa konfirmasi kedua",
          sum(1 for s in sent if (s[1] or "") == b.TNOD_WAITLIST_JOINED_TEXT) == 1)
    b.handle_callback(_cb(BETA, "tnod_waitlist_join"))
    check("tombol gabung ketiga: tetap sekali",
          sum(1 for s in sent if (s[1] or "") == b.TNOD_WAITLIST_JOINED_TEXT) == 1)
    # (c) Ketuk Order lagi saat terkunci -> TANPA konfirmasi lagi.
    b.handle_callback(_cb(BETA, "topnod_buy"))
    check("ketuk Order lagi: tetap sekali",
          sum(1 for s in sent if (s[1] or "") == b.TNOD_WAITLIST_JOINED_TEXT) == 1)
    check("daftar tunggu tetap satu entri (dedupe)",
          len(b._tnod_waitlist()) == 1)
    # (d) Ketik kode saat terkunci (sudah menunggu) -> TANPA konfirmasi lagi.
    state_store[str(BETA)] = {"input": "tnod_code"}
    b.handle_input_state(BETA, "tester", CODE1)
    check("ketik kode saat sudah menunggu: tanpa konfirmasi lagi",
          sum(1 for s in sent if (s[1] or "") == b.TNOD_WAITLIST_JOINED_TEXT) == 1)
    check("ketik kode saat terkunci: kode tersimpan di entri tunggu",
          (b._tnod_waitlist()[0] or {}).get("code") == CODE1)
    # (e) Pembeli BARU ketik kode saat terkunci -> konfirmasi SEKALI.
    reset()
    make_tnod(chat_id=BUYER2, code=CODE2, status="tnod_pay_open",
              tnod_pay_until=now() + 600)
    state_store[str(ADMIN)] = {"input": "tnod_code"}
    b.handle_input_state(ADMIN, "admin", CODE1)
    check("ketik kode baru saat terkunci: konfirmasi sekali",
          sum(1 for s in sent if (s[1] or "") == b.TNOD_WAITLIST_JOINED_TEXT) == 1)


def _neutralized(mid):
    """True kalau tg_calls berisi editMessageReplyMarkup yang mengosongkan
    keyboard pesan mid (tombol dinetralkan)."""
    return any(m == "editMessageReplyMarkup"
               and (p.get("message_id") == mid)
               and (p.get("reply_markup") or {}).get("inline_keyboard") == []
               for m, p in tg_calls)


def test_stale_buttons_neutralized():
    """Tombol basi di pesan status lama dinetralkan (cacat 4 Des 2026
    16:24): pembeli batalkan order lewat layar QRIS, tapi pesan status
    lama (16:23) masih menampilkan Bayar + Batalkan. Sekarang setiap
    pesan yang membawa tombol bayar/batal dicatat message_id-nya, dan
    semuanya dinetralkan saat order keluar dari pay_open /
    awaiting_karuhun."""
    # (a) Batal dari layar QRIS -> tombol di pesan status lama hilang.
    reset()
    a = make_tnod(code=CODE1, status="tnod_pay_open", tnod_pay_until=now() + 600)
    b.show_tnod_status(BUYER)
    _status_mid = (a.get("tnod_msg_ids") or [None])[0]
    check("status dicatat message_id-nya", bool(_status_mid))
    b._tnod_pay(BUYER, a["order_id"], {"message_id": _status_mid})
    check("pay -> awaiting_karuhun", a.get("status") == "awaiting_karuhun")
    check("pesan status tetap tercatat setelah pay",
          _status_mid in (a.get("tnod_msg_ids") or []))
    tg_calls[:] = []
    check_paid_result[:] = ["unpaid", None]
    b._tnod_cancel(BUYER, a["order_id"], {"message_id": 202})
    check("batal QRIS -> cancelled", a.get("status") == "cancelled")
    check("batal QRIS: tombol status lama hilang",
          _neutralized(_status_mid))
    check("batal QRIS: teks batal tetap benar",
          any("Pesanan TopNod" in (s[1] or "") and "dibatalkan" in (s[1] or "")
              for s in sent))
    # (b) Batal dari layar status -> tombol di pesan status LAIN hilang.
    reset()
    a = make_tnod(code=CODE1, status="tnod_pay_open", tnod_pay_until=now() + 600)
    b.show_tnod_status(BUYER)
    _mid1 = (a.get("tnod_msg_ids") or [None])[0]
    b.show_tnod_status(BUYER, {"message_id": 303})
    _mids = list(a.get("tnod_msg_ids") or [])
    check("dua pesan status tercatat", len(_mids) == 2 and 303 in _mids)
    tg_calls[:] = []
    b._tnod_cancel(BUYER, a["order_id"], {"message_id": _mid1})
    check("batal status -> cancelled", a.get("status") == "cancelled")
    check("batal status: tombol pesan pertama hilang", _neutralized(_mid1))
    check("batal status: tombol pesan kedua hilang", _neutralized(303))
    # (c) Timeout 15 menit lewat sweep -> tombol hilang.
    reset()
    a = make_tnod(code=CODE1, status="tnod_pay_open", tnod_pay_until=now() - 5)
    b.show_tnod_status(BUYER)
    _mid = (a.get("tnod_msg_ids") or [None])[0]
    tg_calls[:] = []
    b.tnod_sweep_once(now=now())
    check("sweep timeout -> cancelled", a.get("status") == "cancelled")
    check("sweep timeout: tombol status hilang", _neutralized(_mid))
    # (d) Ketuk Bayar basi setelah batal -> ditolak + tombol hilang.
    reset()
    a = make_tnod(code=CODE1, status="tnod_pay_open", tnod_pay_until=now() + 600)
    b.show_tnod_status(BUYER)
    _mid = (a.get("tnod_msg_ids") or [None])[0]
    b._tnod_cancel(BUYER, a["order_id"], {"message_id": _mid})
    sent[:] = []
    tg_calls[:] = []
    b._tnod_pay(BUYER, a["order_id"], {"message_id": _mid})
    check("bayar basi: ditolak dengan teks benar",
          any("sudah tidak bisa dibayar" in (s[1] or "") for s in sent))
    check("bayar basi: tombol di pesan itu hilang", _neutralized(_mid))
    # (e) Order terbayar -> tombol status lama hilang.
    reset()
    a = make_tnod(code=CODE1, status="tnod_pay_open", tnod_pay_until=now() + 600,
                  karuhun_amount=10005)
    b.show_tnod_status(BUYER)
    _mid = (a.get("tnod_msg_ids") or [None])[0]
    tg_calls[:] = []
    b._tnod_mark_paid(a)
    check("mark paid -> tnod_paid", a.get("status") == "tnod_paid")
    check("terbayar: tombol status lama hilang", _neutralized(_mid))
    check("terbayar: pembeli tetap dikabari",
          any("Pembayaran TopNod diterima" in (s[1] or "") for s in sent))
    # (f) Kabar semua ke penunggu berkode: pesan rebutan, TANPA order
    # otomatis, penunggu tetap di daftar tunggu (rebutan, 4 Des 2026).
    reset()
    b._tnod_join_waitlist(BUYER, CODE1)
    b._tnod_notify_all_waiters()
    check("kabar semua penunggu berkode: pesan rebutan",
          any(s[0] == BUYER and "Slot TopNod sudah terbuka" in (s[1] or "")
              for s in sent))
    check("kabar semua penunggu berkode: TANPA order otomatis",
          not any(o.get("status") == "tnod_pay_open" for o in orders_store))
    check("kabar semua penunggu berkode: tetap di daftar tunggu",
          len(b._tnod_waitlist()) == 1)


def _set_users_first_name(chat_id, first_name, username=""):
    json_store[b.USERS_FILE] = {
        str(chat_id): {"first_name": first_name, "username": username}}


def test_admin_lock_unlock_notify():
    """Notifikasi kunci/buka ke admin (Sendy, 4 Des 2026 17:04 WIB):
    entry -> kunci; kirim kode -> kunci; batal -> buka; timeout entry/pay
    -> buka (alasan benar); selesai -> selesai; refund -> buka; sapuan
    ganda / tap batal ganda tidak kirim dua kali."""
    _admin_msgs = lambda: [s for s in sent if s[0] == ADMIN]
    # (a) Ketuk Order (entry) -> 1 pesan kunci ke admin, label first_name.
    reset()
    _set_users_first_name(BUYER, "ASINAN", "asinan")
    b.handle_callback(_cb(BUYER, "topnod_buy"))
    check("kunci entry: 1 pesan kunci ke admin",
          len([s for s in _admin_msgs()
               if "TERKUNCI" in (s[1] or "")]) == 1
          and any("🔒 TopNod TERKUNCI — ASINAN lagi ketik kode referral "
                  "(waktu 10 menit)." in (s[1] or "") for s in _admin_msgs()))
    check("kunci entry: flag lock_told di entry",
          (b._tnod_entry() or {}).get("lock_told") is True)
    # (b) Ketuk Order lagi (entry sendiri) -> TIDAK ada kunci kedua.
    b.handle_callback(_cb(BUYER, "topnod_buy"))
    check("kunci entry: ketuk kedua tanpa kunci kedua",
          len([s for s in _admin_msgs()
               if "TERKUNCI" in (s[1] or "")]) == 1)
    # (c) Kirim kode -> pay_open + 1 pesan kunci (bayar).
    b.handle_input_state(BUYER, "pembeli", CODE1)
    check("kunci pay_open: order dibuat",
          len(orders_store) == 1
          and orders_store[0].get("status") == "tnod_pay_open")
    check("kunci pay_open: 1 pesan kunci ke admin",
          any("🔒 TopNod TERKUNCI — ASINAN (kode %s) lagi bayar, QRIS sudah "
              "dibuat (waktu 15 menit)." % CODE1 in (s[1] or "")
              for s in _admin_msgs()))
    check("kunci pay_open: flag tnod_lock_told",
          orders_store[0].get("tnod_lock_told") is True)
    # (d) Batal -> 1 pesan buka; tap batal kedua -> TIDAK ada buka kedua.
    _oid = orders_store[0]["order_id"]
    b._tnod_cancel(BUYER, _oid)
    check("buka batal: 1 pesan buka ke admin",
          any("🔓 TopNod TERBUKA — ASINAN membatalkan order (kode %s). "
              "Slot bebas lagi." % CODE1 in (s[1] or "")
              for s in _admin_msgs()))
    check("buka batal: flag tnod_unlock_told",
          orders_store[0].get("tnod_unlock_told") is True)
    b._tnod_cancel(BUYER, _oid)
    check("buka batal: tap kedua tanpa buka kedua",
          len([s for s in _admin_msgs()
               if "TERBUKA" in (s[1] or "")]) == 1)
    # (e) Timeout entry -> buka (tidak ketik kode); sweep ganda tidak dobel.
    reset()
    _set_users_first_name(BUYER, "ASINAN", "asinan")
    b.handle_callback(_cb(BUYER, "topnod_buy"))
    b.tnod_sweep_once(now() + 700)
    check("buka timeout entry: pesan tidak ketik kode",
          any("🔓 TopNod TERBUKA — waktu ASINAN habis (tidak ketik kode). "
              "Slot bebas lagi." in (s[1] or "") for s in _admin_msgs()))
    b.tnod_sweep_once(now() + 800)
    check("buka timeout entry: sweep ganda tanpa buka kedua",
          len([s for s in _admin_msgs()
               if "TERBUKA" in (s[1] or "")]) == 1)
    # (f) Timeout bayar -> buka (tidak bayar).
    reset()
    _set_users_first_name(BUYER, "ASINAN", "asinan")
    make_tnod(code=CODE1, status="tnod_pay_open", tnod_pay_until=now() - 5)
    b.tnod_sweep_once(now())
    check("buka timeout bayar: pesan tidak bayar",
          any("🔓 TopNod TERBUKA — waktu ASINAN habis (tidak bayar). "
              "Slot bebas lagi." in (s[1] or "") for s in _admin_msgs()))
    # (g) Selesai dikerjakan -> pesan selesai.
    reset()
    _set_users_first_name(BUYER, "ASINAN", "asinan")
    a = make_tnod(code=CODE1, status="tnod_working", tnod_progress=10)
    b._tnod_done(ADMIN, a["order_id"])
    check("selesai: pesan selesai ke admin",
          any("✅ TopNod SELESAI — order ASINAN (kode %s) selesai 10/10. "
              "Slot bebas lagi." % CODE1 in (s[1] or "")
              for s in _admin_msgs()))
    # (h) Refund -> pesan buka (refund).
    reset()
    _set_users_first_name(BUYER, "ASINAN", "asinan")
    a = make_tnod(code=CODE1, status="tnod_paid", tnod_no=1, karuhun_amount=10007)
    b._tnod_refund_request(ADMIN, a["order_id"])
    b._tnod_refund_confirm(ADMIN, a["order_id"])
    check("refund: pesan buka (refund) ke admin",
          any("🔓 TopNod TERBUKA — order ASINAN (kode %s) di-refund. "
              "Slot bebas lagi." % CODE1 in (s[1] or "")
              for s in _admin_msgs()))
    # (i) Unlock idempoten walau dipanggil dua kali langsung.
    reset()
    a = make_tnod(code=CODE1, status="cancelled")
    b._tnod_notify_admin_unlock(a, "batal")
    b._tnod_notify_admin_unlock(a, "batal")
    check("unlock sekali walau dipanggil dua kali",
          len([s for s in _admin_msgs()
               if "TERBUKA" in (s[1] or "")]) == 1)
    # (j) Label fallback: tanpa first_name/username -> chat id.
    # (Langsung via helper, tanpa handle_callback: callback selalu
    # membawa username sehingga fallback chat id tidak terjangkau.)
    reset()
    b._tnod_set_entry(555666777)
    b._tnod_notify_admin_lock_entry(555666777)
    check("label fallback chat id kalau tanpa nama",
          any(s[0] == ADMIN and "555666777" in (s[1] or "")
              and "TERKUNCI" in (s[1] or "") for s in sent))
    # (k) Label fallback @username kalau ada username tapi tanpa first_name.
    reset()
    _set_users_first_name(BUYER, "", "pembeli_x")
    b._tnod_set_entry(BUYER)
    b._tnod_notify_admin_lock_entry(BUYER)
    check("label fallback @username kalau tanpa first_name",
          any(s[0] == ADMIN and "@pembeli_x" in (s[1] or "")
              and "TERKUNCI" in (s[1] or "") for s in sent))


def test_notify_all_waiters_race():
    """Kabar SEMUA penunggu + rebutan (Sendy, 4 Des 2026 17:09 WIB):
    3 penunggu -> ketiganya dapat pesan rebutan; penunggu berkode TIDAK
    dibuatkan order otomatis; TIDAK ada hold; yang kalah tetap di
    waitlist; slot penuh 5/5 -> pesan habis + waitlist kosong; HANYA
    penunggu yang dikabari (bukan broadcast, Sendy 17:15 WIB)."""
    reset()
    b._tnod_join_waitlist(BUYER, CODE1)
    b._tnod_join_waitlist(BUYER2, CODE2)
    b._tnod_join_waitlist(BETA)
    told = b._tnod_notify_all_waiters()
    check("kabar semua: ketiganya dikabari",
          told is not None and set(told) == {BUYER, BUYER2, BETA})
    check("kabar semua: pesan rebutan ke ketiganya",
          all(any(s[0] == c and "Slot TopNod sudah terbuka" in (s[1] or "")
                  and "Siapa cepat, dia dapat" in (s[1] or "") for s in sent)
              for c in (BUYER, BUYER2, BETA)))
    check("kabar semua: penunggu berkode TIDAK dibuatkan order otomatis",
          not any(o.get("status") == "tnod_pay_open" for o in orders_store))
    check("kabar semua: TIDAK ada hold penunggu",
          not hasattr(b, "_tnod_hold"))
    check("kabar semua: ketiganya tetap di daftar tunggu",
          len(b._tnod_waitlist()) == 3)
    check("kabar semua: bukan broadcast (pembeli luar tidak dikabari)",
          not any(s[0] == ADMIN for s in sent)
          and len([s for s in sent
                   if "Slot TopNod sudah terbuka" in (s[1] or "")]) == 3)
    # Slot penuh 5/5 -> pesan habis + waitlist kosong.
    reset()
    for i in range(5):
        make_tnod(chat_id=1000 + i, code="TRTN1_MAX%02d" % i,
                  status="done", tnod_done_at=now() - 100)
    b._tnod_join_waitlist(BUYER, CODE1)
    b._tnod_join_waitlist(BUYER2, CODE2)
    b._tnod_notify_all_waiters()
    check("slot penuh: semua penunggu dikabari slot habis",
          any(s[0] == BUYER and "sudah habis" in (s[1] or "") for s in sent)
          and any(s[0] == BUYER2 and "sudah habis" in (s[1] or "") for s in sent))
    check("slot penuh: daftar tunggu dikosongkan",
          b._tnod_waitlist() == [])
    # Dijeda -> diam.
    reset()
    b._tnod_join_waitlist(BUYER, CODE1)
    b._tnod_set_paused(True)
    check("kabar semua diam saat dijeda",
          b._tnod_notify_all_waiters() is None
          and not any(s[0] == BUYER for s in sent))
    # Kunci masih aktif -> diam.
    reset()
    make_tnod(chat_id=BUYER2, code=CODE2, status="tnod_pay_open",
              tnod_pay_until=now() + 600)
    b._tnod_join_waitlist(BUYER, CODE1)
    check("kabar semua diam saat kunci masih aktif",
          b._tnod_notify_all_waiters() is None
          and not any(s[0] == BUYER for s in sent))
    # Rebutan entry: dua ketuk Order bersamaan -> hanya 1 yang dapat entry.
    reset()
    import threading
    _bar = threading.Barrier(2)

    def _tap(cid):
        _bar.wait(timeout=5)
        b.handle_callback(_cb(cid, "topnod_buy"))

    _t1 = threading.Thread(target=_tap, args=(BUYER,))
    _t2 = threading.Thread(target=_tap, args=(BUYER2,))
    _t1.start()
    _t2.start()
    _t1.join(timeout=10)
    _t2.join(timeout=10)
    check("rebutan ketuk Order: hanya 1 entry",
          b._tnod_entry() is not None)
    check("rebutan ketuk Order: 1 masuk daftar tunggu",
          len(b._tnod_waitlist()) == 1)
    check("rebutan ketuk Order: 1 prompt ketik kode",
          len([s for s in sent if "Ketik kode referral" in (s[1] or "")]) == 1)


def test_silent_pause_resume():
    """Jeda/lanjut DIAM TOTAL (Sendy, 4 Des 2026 17:10 WIB): hanya
    konfirmasi ke admin, NOL pesan ke penunggu/pembeli."""
    reset()
    b._tnod_join_waitlist(BUYER, CODE1)
    b._tnod_join_waitlist(BUYER2, CODE2)
    sent[:] = []
    b._tnod_toggle_pause(ADMIN)
    check("jeda: hanya pesan admin",
          len(sent) == 1 and sent[0][0] == ADMIN
          and "dijeda" in (sent[0][1] or ""))
    check("jeda: nol pesan ke penunggu",
          not any(s[0] in (BUYER, BUYER2) for s in sent))
    sent[:] = []
    b._tnod_toggle_pause(ADMIN)
    check("lanjut: hanya pesan admin",
          len(sent) == 1 and sent[0][0] == ADMIN
          and "dilanjutkan lagi" in (sent[0][1] or ""))
    check("lanjut: nol pesan ke penunggu",
          not any(s[0] in (BUYER, BUYER2) for s in sent))
    check("lanjut: penunggu tetap di daftar tunggu",
          len(b._tnod_waitlist()) == 2)


def test_locked_page_race_text():
    """Halaman terkunci menyebut kabar bareng + rebutan (aturan baru)."""
    reset()
    make_tnod(chat_id=BUYER2, code=CODE2, status="tnod_pay_open",
              tnod_pay_until=now() + 600)
    b.show_tnod_intro(BUYER)
    _t = edits[-1][1] if edits else ""
    check("halaman terkunci: kabar bareng + rebutan",
          "semua penunggu dikabari bareng, siapa cepat dia dapat" in _t)
    check("halaman terkunci: tanpa kata giliran kamu tiba",
          "giliran kamu tiba" not in _t)
    # Sudah masuk daftar tunggu -> baris penunggu juga sebut rebutan.
    reset()
    make_tnod(chat_id=BUYER2, code=CODE2, status="tnod_pay_open",
              tnod_pay_until=now() + 600)
    b._tnod_join_waitlist(BUYER)
    b.show_tnod_intro(BUYER)
    _t = edits[-1][1] if edits else ""
    check("halaman terkunci penunggu: kabar bareng + rebutan",
          "Kamu sudah masuk daftar tunggu" in _t
          and "semua penunggu dikabari bareng, siapa cepat dia dapat" in _t)


def test_paused_ishoma_text():
    """Teks jeda ISHOMA (Sendy, 4 Des 2026 17:41 WIB): semua jalur jeda
    menampilkan "Admin sedang ISHOMA" + emoticon; teks lama "sedang
    dijeda admin" tidak muncul lagi di mana pun."""
    check("konstanta TNOD_PAUSED_TEXT berisi ISHOMA + emoticon",
          "ISHOMA" in b.TNOD_PAUSED_TEXT
          and "🕌" in b.TNOD_PAUSED_TEXT
          and "🍽️" in b.TNOD_PAUSED_TEXT
          and "sedang dijeda admin" not in b.TNOD_PAUSED_TEXT)
    # Layar intro saat dijeda.
    reset()
    b._tnod_toggle_pause(ADMIN)
    b.show_tnod_intro(BUYER)
    _t = edits[-1][1] if edits else ""
    check("intro dijeda tampilkan ISHOMA", "ISHOMA" in _t)
    check("intro dijeda tanpa teks lama",
          "sedang dijeda admin" not in _t)
    # Layar order saat dijeda.
    reset()
    b._tnod_toggle_pause(ADMIN)
    b.show_tnod_order(BUYER)
    _t = edits[-1][1] if edits else ""
    check("layar order dijeda tampilkan ISHOMA", "ISHOMA" in _t)
    check("layar order dijeda tanpa teks lama",
          "sedang dijeda admin" not in _t)
    # Ketuk Order saat dijeda (topnod_buy).
    reset()
    b._tnod_toggle_pause(ADMIN)
    b.handle_callback(_cb(BUYER, "topnod_buy"))
    check("ketuk Order dijeda kirim ISHOMA",
          any("ISHOMA" in (s[1] or "") for s in sent))
    check("ketuk Order dijeda tanpa teks lama",
          not any("sedang dijeda admin" in (s[1] or "") for s in sent))
    # Ketik kode saat dijeda (jalur handle_input_state).
    reset()
    b._tnod_toggle_pause(ADMIN)
    state_store[str(BUYER)] = {"input": "tnod_code"}
    b.handle_input_state(BUYER, "pembeli", CODE1)
    check("ketik kode dijeda kirim ISHOMA",
          any("ISHOMA" in (s[1] or "") for s in sent))
    check("ketik kode dijeda tanpa teks lama",
          not any("sedang dijeda admin" in (s[1] or "") for s in sent))
    # Sapuan akhir: di semua pesan yang terkirim/di-edit selama tes ini,
    # teks lama tidak muncul sama sekali.
    check("tidak ada teks lama di semua pesan tes jeda",
          not any("sedang dijeda admin" in (s[1] or "") for s in sent)
          and not any("sedang dijeda admin" in (e[1] or "") for e in edits))


WAITER1 = 759652551
WAITER2 = 967428493


def test_tnod_closed():
    """Penutupan TopNod (Sendy, 4 Des 2026 18:30 WIB, revisi 19:01 WIB):
    tombol menu TETAP ADA, SEMUA orang (pembeli umum maupun penunggu)
    lihat teks "dilarang" yang SAMA — alasan teguran spam & melanggar
    kebijakan Bot Farm — daftar tunggu TIDAK dikosongkan, TIDAK ADA
    pesan proaktif ke penunggu saat tutup dipasang maupun saat jeda
    dibuka, tidak ada order baru lewat jalur apa pun (menu, Order,
    kode, Bayar), banner tertutup (silang merah) terpasang, GSuite
    tidak terganggu, tutup bisa dibuka lagi tanpa deploy."""
    check("teks tutup berisi dilarang",
          "dilarang" in b.TNOD_CLOSED_TEXT
          and "❌" in b.TNOD_CLOSED_TEXT)
    check("teks tutup berisi alasan spam & Bot Farm",
          "spam" in b.TNOD_CLOSED_TEXT
          and "Bot Farm" in b.TNOD_CLOSED_TEXT)
    check("teks tutup TANPA kata ditutup",
          "ditutup" not in b.TNOD_CLOSED_TEXT.lower())
    # Penunggu dan pembeli umum lihat teks yang SAMA saat tertutup.
    reset()
    b._tnod_join_waitlist(WAITER1)
    check("teks tutup penunggu SAMA dengan pembeli umum",
          b._tnod_closed_text(WAITER1) == b._tnod_closed_text(BUYER)
          == b.TNOD_CLOSED_TEXT)
    # Banner tertutup (silang merah) sudah disiapkan.
    _closed_banner = os.path.join(os.path.dirname(b.TNOD_BANNER_FILE),
                                  "topnod_banner_closed.jpg")
    check("file banner tertutup ada", os.path.isfile(_closed_banner))
    check("banner tertutup 2736x912 (rasio 3:1)",
          _jpeg_size(_closed_banner) == (2736, 912))
    check("banner tertutup beda dari banner asli",
          open(_closed_banner, "rb").read()
          != open(b.TNOD_BANNER_FILE, "rb").read())
    # Pembeli umum ketuk tombol menu saat tertutup.
    reset()
    b._tnod_set_closed(True)
    b.handle_callback(_cb(BUYER, "topnod"))
    _t = edits[-1][1] if edits else ""
    check("pembeli umum ketuk TopNod tertutup lihat dilarang",
          "dilarang" in _t)
    check("pembeli umum ketuk TopNod tertutup tanpa kata ditutup",
          "ditutup" not in _t.lower())
    check("pembeli umum ketuk TopNod tertutup tidak ada order",
          orders_store == [])
    check("pembeli umum ketuk TopNod tertutup tanpa pesan proaktif",
          not any(s[0] == BUYER for s in sent))
    # Penunggu ketuk tombol menu saat tertutup.
    reset()
    b._tnod_join_waitlist(WAITER1)
    b._tnod_join_waitlist(WAITER2)
    b._tnod_set_closed(True)
    b.handle_callback(_cb(WAITER1, "topnod"))
    _t = edits[-1][1] if edits else ""
    check("penunggu ketuk TopNod tertutup lihat dilarang (sama)",
          "dilarang" in _t)
    check("penunggu ketuk TopNod tertutup tanpa kata ditutup",
          "ditutup" not in _t.lower())
    check("penunggu ketuk TopNod tertutup daftar tunggu tetap ada",
          len(b._tnod_waitlist()) == 2)
    check("penunggu ketuk TopNod tertutup tanpa pesan proaktif",
          not any(s[0] == WAITER1 for s in sent))
    # Penunggu ketuk Order saat tertutup.
    reset()
    b._tnod_join_waitlist(WAITER1)
    b._tnod_set_closed(True)
    b.handle_callback(_cb(WAITER1, "topnod_buy"))
    check("penunggu ketuk Order tertutup kirim dilarang (sama)",
          any("dilarang" in (s[1] or "")
              for s in sent if s[0] == WAITER1))
    check("penunggu ketuk Order tertutup tidak ada entry/order",
          b._tnod_entry() is None and orders_store == [])
    check("penunggu ketuk Order tertutup daftar tunggu tetap ada",
          len(b._tnod_waitlist()) == 1)
    # Pembeli umum ketuk Order saat tertutup.
    reset()
    b._tnod_set_closed(True)
    b.handle_callback(_cb(BUYER, "topnod_buy"))
    check("pembeli umum ketuk Order tertutup kirim dilarang",
          any("dilarang" in (s[1] or "")
              for s in sent if s[0] == BUYER))
    check("pembeli umum ketuk Order tertutup tidak ada entry/order",
          b._tnod_entry() is None and orders_store == [])
    # Layar order saat tertutup.
    reset()
    b._tnod_set_closed(True)
    b.handle_callback(_cb(BUYER, "topnod_order"))
    _t = edits[-1][1] if edits else ""
    check("layar order tertutup tampilkan dilarang",
          "dilarang" in _t)
    # Ketik kode saat tertutup (jalur handle_input_state).
    reset()
    b._tnod_set_closed(True)
    state_store[str(BUYER)] = {"input": "tnod_code"}
    b.handle_input_state(BUYER, "pembeli", CODE1)
    check("ketik kode tertutup kirim dilarang",
          any("dilarang" in (s[1] or "") for s in sent))
    check("ketik kode tertutup tidak ada order",
          orders_store == [])
    # _tnod_try_create_order atomik menolak saat tertutup.
    reset()
    b._tnod_set_closed(True)
    _o, _r = b._tnod_try_create_order(BUYER, "pembeli", CODE1)
    check("try_create_order tertutup tolak closed",
          _o is None and _r == "closed")
    check("try_create_order tertutup tidak ada order",
          orders_store == [])
    # Tombol Bayar basi saat tertutup tidak buat QRIS.
    reset()
    _o = make_tnod(chat_id=BUYER, code=CODE1, status="tnod_pay_open")
    b._tnod_set_closed(True)
    b.handle_callback(_cb(BUYER, "topnod_pay:" + _o["order_id"]))
    check("ketuk Bayar tertutup kirim dilarang",
          any("dilarang" in (s[1] or "")
              for s in sent if s[0] == BUYER))
    check("ketuk Bayar tertutup tidak buat QRIS",
          show_qris_calls == [])
    # Memasang tutup TIDAK mengirim apa pun ke penunggu.
    reset()
    b._tnod_join_waitlist(WAITER1)
    b._tnod_join_waitlist(WAITER2)
    b._tnod_set_closed(True)
    check("pasang tutup diam total ke penunggu",
          sent == [])
    check("notify_all_waiters diam saat tertutup",
          b._tnod_notify_all_waiters() is None
          and sent == []
          and len(b._tnod_waitlist()) == 2)
    # Buka jeda saat tertutup: diam total ke penunggu.
    reset()
    b._tnod_join_waitlist(WAITER1)
    b._tnod_set_closed(True)
    b._tnod_set_paused(True)
    b._tnod_toggle_pause(ADMIN)
    check("buka jeda saat tertutup diam ke penunggu",
          not any(s[0] == WAITER1 for s in sent))
    check("buka jeda saat tertutup daftar tunggu tetap ada",
          len(b._tnod_waitlist()) == 1)
    # GSuite tidak terganggu + tombol menu TopNod tetap tampil.
    reset()
    make_gsuite(chat_id=BUYER, status="done")
    b._tnod_set_closed(True)
    _flat = lambda kb: [btn.get("callback_data") for row in
                        (kb.get("inline_keyboard") or []) for btn in row]
    check("GSuite tidak terganggu: order GSuite tetap ada",
          len(orders_store) == 1
          and orders_store[0].get("product") == "regular_7d")
    check("GSuite tidak terganggu: tombol TopNod tetap di menu",
          "topnod" in _flat(b.main_menu_keyboard(BUYER)))
    # Tutup bisa dibuka lagi tanpa deploy.
    reset()
    b._tnod_set_closed(True)
    b._tnod_set_closed(False)
    check("tutup bisa dibuka lagi tanpa deploy",
          b._tnod_is_closed() is False)
    b.handle_callback(_cb(BUYER, "topnod"))
    _t = edits[-1][1] if edits else ""
    check("setelah dibuka lagi intro tampilkan S&K",
          "Syarat" in _t)


def _photo_cache():
    json_store[b._PHOTO_FILE_ID_CACHE] = {
        "banner.jpg": "fid-banner", "topnod_banner.jpg": "fid-tnod"}


def _flat_kb(kb):
    return [btn for row in (kb.get("inline_keyboard") or []) for btn in row]


def _jpeg_size(path):
    """Dimensi JPEG tanpa PIL (VPS tidak punya PIL): baca marker SOF."""
    with open(path, "rb") as f:
        data = f.read()
    if data[:2] != b"\xff\xd8":
        return None
    i = 2
    while i < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            h = int.from_bytes(data[i + 5:i + 7], "big")
            w = int.from_bytes(data[i + 7:i + 9], "big")
            return (w, h)
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        size = int.from_bytes(data[i + 2:i + 4], "big")
        i += 2 + size
    return None


def test_tnod_banner_asset():
    check("konstanta TNOD_BANNER_FILE", bool(b.TNOD_BANNER_FILE))
    check("file banner TopNod ada", os.path.isfile(b.TNOD_BANNER_FILE))
    check("banner TopNod 2736x912 (rasio 3:1)",
          _jpeg_size(b.TNOD_BANNER_FILE) == (2736, 912))


def test_menu_topnod_button_danger():
    kb = b.main_menu_keyboard(ADMIN)
    btn = [x for x in _flat_kb(kb) if x.get("callback_data") == "topnod"]
    check("tombol TopNod menu merah (danger)",
          bool(btn) and btn[0].get("style") == "danger")


def test_order_button_danger():
    reset()
    b.show_tnod_order(ADMIN)
    kb = (edits[0][2] if edits else {}) or {}
    btn = [x for x in _flat_kb(kb) if x.get("callback_data") == "topnod_buy"]
    check("tombol Order 10 Reff merah (danger)",
          bool(btn) and btn[0].get("style") == "danger")


def test_intro_swaps_photo_to_topnod():
    reset()
    _photo_cache()
    old_tg = b.tg_call
    b.tg_call = fake_tg_call
    try:
        tg_calls[:] = []
        edits[:] = []
        msg = {"message_id": 5,
               "photo": [{"file_id": "fid-small"}, {"file_id": "fid-banner"}]}
        b.show_tnod_intro(ADMIN, message=msg)
    finally:
        b.tg_call = old_tg
    media = [c for c in tg_calls if c[0] == "editMessageMedia"]
    check("intro ganti foto ke banner TopNod",
          len(media) == 1 and media[0][1]["media"]["media"] == "fid-tnod")
    check("intro caption S&K ikut terkirim",
          bool(media) and "Syarat & Ketentuan" in
          (media[0][1].get("media") or {}).get("caption", ""))
    btn = [x for x in _flat_kb(
        (media[0][1].get("reply_markup") or {}) if media else {})
        if x.get("callback_data") == "topnod_order"]
    check("tombol Jasa Referral merah (danger)",
          bool(btn) and btn[0].get("style") == "danger")
    check("intro tidak edit caption saja", len(edits) == 0)


def test_intro_keeps_photo_when_already_topnod():
    reset()
    _photo_cache()
    old_tg = b.tg_call
    b.tg_call = fake_tg_call
    try:
        tg_calls[:] = []
        edits[:] = []
        msg = {"message_id": 5, "photo": [{"file_id": "fid-tnod"}]}
        b.show_tnod_intro(ADMIN, message=msg)
    finally:
        b.tg_call = old_tg
    check("intro foto sudah TopNod: tanpa editMessageMedia",
          not [c for c in tg_calls if c[0] == "editMessageMedia"])
    check("intro foto sudah TopNod: edit caption saja", len(edits) == 1)


def test_menu_swaps_photo_back_to_gsuite():
    reset()
    _photo_cache()
    old_tg = b.tg_call
    old_products = b.get_products
    old_welcome = b.welcome_text
    b.tg_call = fake_tg_call
    b.get_products = lambda force=False: []
    b.welcome_text = lambda chat_id, username, products: "MENU UTAMA"
    try:
        tg_calls[:] = []
        edits[:] = []
        msg = {"message_id": 5, "photo": [{"file_id": "fid-tnod"}]}
        b.show_menu(ADMIN, "admin", message=msg)
    finally:
        b.tg_call = old_tg
        b.get_products = old_products
        b.welcome_text = old_welcome
    media = [c for c in tg_calls if c[0] == "editMessageMedia"]
    check("menu kembalikan foto ke banner GSuite",
          len(media) == 1 and media[0][1]["media"]["media"] == "fid-banner")
    check("menu caption ikut terkirim",
          bool(media) and media[0][1]["media"].get("caption") == "MENU UTAMA")
    check("menu tidak edit caption saja", len(edits) == 0)


def test_menu_keeps_gsuite_photo():
    reset()
    _photo_cache()
    old_tg = b.tg_call
    old_products = b.get_products
    old_welcome = b.welcome_text
    b.tg_call = fake_tg_call
    b.get_products = lambda force=False: []
    b.welcome_text = lambda chat_id, username, products: "MENU UTAMA"
    try:
        tg_calls[:] = []
        edits[:] = []
        msg = {"message_id": 5, "photo": [{"file_id": "fid-banner"}]}
        b.show_menu(ADMIN, "admin", message=msg)
    finally:
        b.tg_call = old_tg
        b.get_products = old_products
        b.welcome_text = old_welcome
    check("menu foto sudah GSuite: tanpa editMessageMedia",
          not [c for c in tg_calls if c[0] == "editMessageMedia"])
    check("menu foto sudah GSuite: edit caption saja", len(edits) == 1)


def main():
    install_stubs()
    test_constants()
    test_menu_topnod_button()
    test_public_access()
    test_code_blocked()
    test_today_count()
    test_create_order()
    test_lock_and_notify()
    test_lock_blocked_and_pause()
    test_atomic_two_creates()
    test_waitlist_dedupe_and_hold()
    test_daily_max_inside_create()
    test_mark_paid_no_mm()
    test_fulfill_guard()
    test_pay_with_balance_refused()
    test_payment_choice_no_balance()
    test_karuhun_provider_override()
    test_pay_flow()
    test_cancel_flow()
    test_cancel_spam()
    test_qris_cancel_button()
    test_handle_expired()
    test_late_payment_credit()
    test_admin_work_flow()
    test_admin_refund()
    test_has_completed_excludes_topnod()
    test_input_code_flow()
    test_no_queue_text()
    test_locked_page_separate()
    test_entry_window_10min()
    test_tnod_intro_button()
    test_back_releases_lock()
    test_waitlist_confirm_once()
    test_stale_buttons_neutralized()
    test_admin_lock_unlock_notify()
    test_notify_all_waiters_race()
    test_silent_pause_resume()
    test_locked_page_race_text()
    test_paused_ishoma_text()
    test_tnod_closed()
    test_tnod_banner_asset()
    test_menu_topnod_button_danger()
    test_order_button_danger()
    test_intro_swaps_photo_to_topnod()
    test_intro_keeps_photo_when_already_topnod()
    test_menu_swaps_photo_back_to_gsuite()
    test_menu_keeps_gsuite_photo()
    print("%d passed, %d failed" % (len(PASS), len(FAIL)))
    if FAIL:
        print("FAILED: %s" % ", ".join(FAIL))
        sys.exit(1)


if __name__ == "__main__":
    main()
