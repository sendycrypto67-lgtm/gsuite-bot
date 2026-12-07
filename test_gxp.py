"""Tests for GSuite X Payment GPY pre-order sales (Sendy, 3 Des 2026;
harga baru Sendy 5 Des 2026: list Rp1.500/akun, promo Rp1.350
Jumat-Minggu, modal Rp1.000). Quantities 20/50/100/200/500, status
"preorder_waiting" (BUKAN failed_api) while the MM admin has not sent
the accounts yet. Mock-based, no RDP, no network, no Telegram.
Run: python3 test_gxp.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b
# Audit mendalam 7 Des 2026, area 5: pin file data ke /tmp supaya
# tes tidak pernah menyentuh file data asli di folder repo.
b.PRICE_TIER_FILE = "/tmp/test_gxp_tier.json"
b.USER_BALANCES_FILE = "/tmp/test_gxp_balances.json"
b.REFERRALS_FILE = "/tmp/test_gxp_referrals.json"

PASS = []
FAIL = []

_real_find_order = b.find_order
_REAL_NAMES = ("mm_create_order", "deliver_accounts", "_poll_mm_order_once",
               "_refund_balance_order_terminal", "mm_request", "load_orders",
               "get_products", "get_prefs", "get_state", "set_state",
               "clear_state", "is_paused", "send_message", "edit_nav",
               "send_menu_photo", "tg_call", "track_user", "bot_stats",
               "buyer_stats", "get_user_balance", "save_one_order", "load_users")
_REAL = {n: getattr(b, n) for n in _REAL_NAMES if hasattr(b, n)}
# Gerbang bayar asli (G27-G29 men-stub-nya; blok insiden 8 Des 2026
# butuh gerbang asli supaya regresi ketahuan).
_REAL_PAID = b._is_wallet_paid_order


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
    {"id": "hotmail", "name": "Hotmail", "stock": 275,
     "raw_stock": 275, "available": True, "price_per_account": 800},
    {"id": "gxp_gpy", "name": "GSuite X Payment GPY (Pre-Order)",
     "stock": None, "raw_stock": None, "available": True,
     "pre_order": True, "price_per_account": 1000},
    {"id": "gxp_psc", "name": "GSuite X Payment PSC",
     "stock": 0, "raw_stock": 0, "available": False,
     "price_per_account": 1000},
]

sent = []    # (chat_id, text) via send_message
edits = []   # (chat_id, text, reply_markup) via edit_nav
menus = []   # chat_id via send_menu_photo
state_store = {}
saved_orders = []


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


def install_stubs():
    # Kembalikan fungsi asli bot (file tes lain bisa men-stub-nya;
    # tiap grup tes lalu men-stub sendiri yang dibutuhkannya).
    for _n, _v in _REAL.items():
        setattr(b, _n, _v)
    b.find_order = _real_find_order
    state_store.clear()
    sent.clear()
    edits.clear()
    menus.clear()
    saved_orders.clear()
    b.load_orders = lambda: []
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
    b.send_menu_photo = lambda cid, username, products=None: (
        menus.append(cid) or {"ok": True})
    b.tg_call = lambda method, body=None: {"ok": True}
    b.track_user = lambda *a, **k: None
    b.bot_stats = lambda: (0, 0, 0, 0)
    b.buyer_stats = lambda cid: (0, 0)
    b.get_user_balance = lambda cid: 0
    b.save_one_order = lambda o: saved_orders.append(o["order_id"])
    b.load_users = lambda: {str(CHAT): {"first_name": "Tester"}}


def last_edit_text():
    return edits[-1][1] if edits else ""


def last_edit_kb():
    return json.dumps(edits[-1][2], ensure_ascii=False) if edits else ""


def draft():
    return (state_store.get(str(CHAT)) or {}).get("draft") or {}


def buyer_texts():
    return [t for cid, t in sent if cid == CHAT]


# ---------- harga + jumlah (Sendy 5 Des 2026; list baru Rp1.580 6 Des 2026) ----------
check("G1 harga list GXP Rp1.580/akun (lama Rp1.500), promo Rp1.350",
      b.SELL_PRICE_PER_ACCOUNT.get("gxp_gpy") == 1580
      and b.GXP_LIST_PRICE == 1580 and b.GXP_LIST_PRICE_OLD == 1500
      and b.GXP_PROMO_PRICE == 1350)
check("G2 jumlah GXP 20/50/100/200/500, min 20",
      b.GXP_QUANTITIES == [20, 50, 100, 200, 500]
      and b.MIN_GXP_QTY == 20 and b.DEFAULT_GXP_QTY == 20)
check("G3 gxp_psc TIDAK dijual (tidak ada harga jual)",
      "gxp_psc" not in b.SELL_PRICE_PER_ACCOUNT)

# ---------- harga promo Jumat-Minggu (Sendy 5 Des 2026) ----------
# 2026-12-05 = Sabtu (promo), 2026-12-07 = Senin (list). Epoch di
# 05:00 UTC = 12:00 WIB supaya hari WIB-nya pasti.
import calendar as _cal
_SAT = _cal.timegm((2026, 12, 5, 5, 0, 0, 0, 0, 0))  # Sabtu
_MON = _cal.timegm((2026, 12, 7, 5, 0, 0, 0, 0, 0))  # Senin
check("GXP promo: Sabtu 5 Des 2026 -> Rp1.350",
      b.gxp_sell_price(_SAT) == 1350)
check("GXP promo: Senin 7 Des 2026 -> Rp1.580",
      b.gxp_sell_price(_MON) == 1580)
check("GXP promo: Jumat 4 Des promo, Minggu 6 Des promo",
      b.gxp_promo_day(_SAT - 86400) is True
      and b.gxp_promo_day(_SAT + 86400) is True)
check("GXP promo: Kamis 3 Des bukan promo",
      b.gxp_promo_day(_MON - 4 * 86400) is False)
check("GXP promo: baris harga hari promo = list dicoret + promo + satu ⭐ di awal",
      "<s>Rp1.580</s>" in b.gxp_price_line(_SAT)
      and "Rp1.350" in b.gxp_price_line(_SAT)
      and "(hemat 15%)" in b.gxp_price_line(_SAT)
      and b.gxp_price_line(_SAT).startswith("◈ 🏷 ⭐ ")
      and b.gxp_price_line(_SAT).count("⭐") == 1)
check("GXP promo: baris harga hari biasa = list polos + satu ⭐ di awal",
      b.gxp_price_line(_MON) ==
      "◈ 🏷 ⭐ GSuite X Payment GPY: <b>Rp1.580</b> (Pre-Order)")
check("GXP promo: sell_price_for_user GXP ikut hari WIB",
      b.sell_price_for_user("gxp_gpy", 20, CHAT) == b.gxp_sell_price())

# ---------- format akun email|password ----------
check("G4 format_account_line tidak merusak email|password",
      b.format_account_line("a@mail.com|pass123", "lain") == "a@mail.com|pass123")
check("G5 format_account_line tidak merusak email:password",
      b.format_account_line("a@mail.com:pass123", "lain") == "a@mail.com:pass123")
check("G6 format_account_line email polos tetap dapat :password",
      b.format_account_line("a@mail.com", "pass123") == "a@mail.com:pass123")

# ---------- effective_stock pre-order ----------
_gxp = dict([p for p in CATALOG if p["id"] == "gxp_gpy"][0])
check("G7 effective_stock GXP stok null + saldo Rp116.500 = 116",
      b.effective_stock(_gxp, 116500) == 116)
check("G8 effective_stock GXP saldo Rp500 = 0 (saldo membatasi)",
      b.effective_stock(_gxp, 500) == 0)
check("G9 effective_stock GXP saldo belum diketahui = 0",
      b.effective_stock(_gxp, None) == 0)
_reg = dict([p for p in CATALOG if p["id"] == "regular_1d"][0])
check("G10 effective_stock Regular tetap min(stok, saldo//modal)",
      b.effective_stock(_reg, 116500) == 776
      and b.effective_stock(_reg, None) == 3000)

# ---------- label status ----------
check("G11 STATUS_LABEL + HISTORY_STATUS kenal preorder_waiting",
      "preorder_waiting" in b.STATUS_LABEL
      and "preorder_waiting" in b.HISTORY_STATUS)

# ---------- layar GXP (harga ikut hari WIB) ----------
install_stubs()
_today_price = b.rp(b.gxp_sell_price())
b.show_gxp_intro(CHAT)
check("G12 intro GXP: pre-order, harga hari ini %s, min 20" % _today_price,
      "PRE-ORDER" in last_edit_text()
      and _today_price in last_edit_text()
      and "Minimal order: 20 akun" in last_edit_text(), last_edit_text()[:300])
check("G13 intro GXP: tombol jumlah 20/50/100/200/500",
      all(("ogq:%s" % q) in last_edit_kb() for q in (20, 50, 100, 200, 500)))

install_stubs()
b.show_gxp_order(CHAT, qty=50)
_today_total = b.rp(b.gxp_sell_price() * 50)
check("G14 ringkasan GXP 50 pcs: harga %s, total %s" % (_today_price, _today_total),
      "GSuite X Payment GPY (Pre-Order)" in last_edit_text()
      and ("Harga Satuan: %s" % _today_price) in last_edit_text()
      and ("Total Produk: %s" % _today_total) in last_edit_text(), last_edit_text()[:400])
check("G15 ringkasan GXP: peringatan pre-order (bukan 1-4 menit)",
      "bukan 1-4 menit" in last_edit_text()
      and "uang balik penuh ke dompet" in last_edit_text())
check("G16 ringkasan GXP: tombol 50 terpilih + draft gxp_gpy",
      "✓ 50pcs" in last_edit_kb()
      and draft().get("product") == "gxp_gpy"
      and draft().get("quantity") == 50, str(draft()))

# ---------- menu order + sambutan ----------
install_stubs()
b.show_order_menu(CHAT)
check("G17 menu order ada tombol GSUITE X PAYMENT GPY",
      "order_gxp" in last_edit_kb())

install_stubs()
b.load_balance_snapshot = lambda: 116500
_text = b.welcome_text(CHAT, "tester", [dict(p) for p in CATALOG])
check("G18 sambutan: SATU baris harga ringkas memuat GXP %s" % _today_price,
      "GXP" in _text and _today_price in _text
      and "◈ Regular 1 Hari: <b>" not in _text, _text[:600])
_order_lines = "\n".join(b.order_price_lines(CHAT))
check("G18b layar Order: baris harga GXP lengkap %s + Pre-Order" % _today_price,
      "GSuite X Payment GPY" in _order_lines and _today_price in _order_lines
      and "Pre-Order" in _order_lines, _order_lines[:600])
check("G19 sambutan: caption masih di bawah batas Telegram 1024",
      len(_text) <= 1024, "len=%d" % len(_text))

# ---------- ulangi order ----------
check("G20 _reorder_params GXP 20 akun bisa diulang",
      b._reorder_params(CHAT, {"buyer_chat_id": CHAT, "product": "gxp_gpy",
                               "quantity": 20, "tipe": "urut"}) == {
          "product": "gxp_gpy", "quantity": 20, "dur": None, "tipe": "urut"})
check("G21 _reorder_params GXP di bawah min 20 ditolak",
      b._reorder_params(CHAT, {"buyer_chat_id": CHAT, "product": "gxp_gpy",
                               "quantity": 10}) is None)

# ---------- mm_create_order pre-order: balik langsung, tanpa poll ----------
install_stubs()
_poll_calls = []
b._poll_mm_order_once = lambda trx: _poll_calls.append(trx) or (_ for _ in ()).throw(
    AssertionError("poll tidak boleh dipanggil untuk pre-order"))
b.mm_request = lambda m, p, body=None, timeout=30: {
    "status": 202,
    "json": {"data": {"status": "processing", "pre_order": "waiting",
                      "trx_id": "RS-TEST-PO-1"}}}
_res = b.mm_create_order("gxp_gpy", 20, "GSB-TEST-PO-1", preorder=True)
check("G22 mm_create_order pre-order 202 balik sukses processing + trx",
      _res.get("ok") is True
      and (_res.get("json") or {}).get("data", {}).get("status") == "processing"
      and (_res.get("json") or {}).get("data", {}).get("trx_id") == "RS-TEST-PO-1",
      str(_res))
check("G23 mm_create_order pre-order TIDAK poll 5 menit",
      _poll_calls == [], str(_poll_calls))

# non-pre-order 202 tetap poll seperti dulu
install_stubs()
_poll_calls = []
b._poll_mm_order_once = lambda trx: (_poll_calls.append(trx), ("done", {
    "status": "success", "trx_id": trx,
    "accounts": ["a@mail.com:pass"], "accounts_created": 1}))[1]
b.mm_request = lambda m, p, body=None, timeout=30: {
    "status": 202,
    "json": {"data": {"status": "processing", "trx_id": "RS-TEST-REG-1"}}}
_res = b.mm_create_order("regular_1d", 10, "GSB-TEST-REG-1")
check("G24 mm_create_order regular 202 tetap poll sampai done",
      _res.get("ok") is True
      and (_res.get("json") or {}).get("data", {}).get("status") == "success"
      and _poll_calls == ["RS-TEST-REG-1"], str(_res))

# ---------- _set_preorder_waiting ----------
install_stubs()
_po = {"order_id": "GSB-TEST-PO-2", "buyer_chat_id": CHAT,
       "product": "gxp_gpy", "quantity": 20, "status": "placing_order"}
b._set_preorder_waiting(_po, "RS-TEST-PO-2")
check("G25 _set_preorder_waiting: status preorder_waiting + trx tersimpan",
      _po.get("status") == "preorder_waiting"
      and _po.get("trx_id") == "RS-TEST-PO-2")
check("G26 _set_preorder_waiting: pembeli dikabari pre-order, BUKAN gagal",
      any("Pre-Order" in t for t in buyer_texts())
      and not any("gagal diproses supplier" in t for t in buyer_texts()),
      str(buyer_texts()))

# ---------- sapuan preorder ----------
def _po_order():
    return {"order_id": "GSB-TEST-PO-3", "buyer_chat_id": CHAT,
            "product": "gxp_gpy", "quantity": 20, "status": "preorder_waiting",
            "trx_id": "RS-TEST-PO-3", "karuhun_amount": 30500,
            "sell_total": 29100, "pay_total": 30500}

install_stubs()
_po = _po_order()
b.load_orders = lambda: [_po]
b.find_order = lambda orders, oid: _po
b._is_wallet_paid_order = lambda o: True
b._poll_mm_order_once = lambda trx: ("processing", {"status": "processing"})
_credits = []
b._refund_balance_order_terminal = lambda o, r: _credits.append(r) or True
check("G27 sapuan preorder processing: TIDAK kredit, tetap menunggu",
      b._resolve_preorder_waiting(_po) is False
      and _po.get("status") == "preorder_waiting"
      and _credits == [], str(_credits))

install_stubs()
_po = _po_order()
b.load_orders = lambda: [_po]
b.find_order = lambda orders, oid: _po
b._is_wallet_paid_order = lambda o: True
b._poll_mm_order_once = lambda trx: ("failed", {
    "status": "failed", "error": {"code": "po_cancelled"}})
_credits = []
b._refund_balance_order_terminal = lambda o, r: _credits.append(r) or True
check("G28 sapuan preorder po_cancelled: kredit dompet penuh sekali",
      b._resolve_preorder_waiting(_po) is True
      and len(_credits) == 1
      and "po_cancelled" in _credits[0], str(_credits))

install_stubs()
_po = _po_order()
b.load_orders = lambda: [_po]
b.find_order = lambda orders, oid: _po
b._is_wallet_paid_order = lambda o: True
b._poll_mm_order_once = lambda trx: ("done", {
    "status": "success", "trx_id": trx,
    "accounts": ["a@mail.com|pass1", "b@mail.com|pass2"],
    "accounts_created": 2})
_settled = []
b._settle_mm_success = lambda o, d: _settled.append(d) or True
check("G29 sapuan preorder done: kirim akun via _settle_mm_success",
      b._resolve_preorder_waiting(_po) is True and len(_settled) == 1)

# ---------- deliver_accounts: file email|password utuh ----------
install_stubs()
_captured = []
def _cap_send_doc(cid, fpath, caption=None):
    with open(fpath, encoding="utf-8") as f:
        _captured.append(f.read())
    return {"ok": True}
b.send_document = _cap_send_doc
_do = {"order_id": "GSB-TEST-PO-4", "buyer_chat_id": CHAT,
       "product": "gxp_gpy", "product_name": "GSuite X Payment GPY (Pre-Order)",
       "quantity": 2, "accounts": ["a@mail.com|pass1", "b@mail.com|pass2"],
       "accounts_created": 2, "password": "pass1",
       "created_at": 0, "status": "done"}
check("G30 deliver_accounts GXP: header durasi 1 hari, file email|password utuh",
      b.deliver_accounts(_do) is True
      and any("1 hari" in t for _, t in sent)
      and _captured
      and _captured[0] == "a@mail.com|pass1\nb@mail.com|pass2",
      str(_captured))

# ---------- fulfill end-to-end (stub): 202 pre-order -> preorder_waiting ----------
install_stubs()
_fo = {"order_id": "GSB-TEST-PO-5", "buyer_chat_id": CHAT,
       "buyer_username": "tester", "product": "gxp_gpy",
       "product_name": "GSuite X Payment GPY (Pre-Order)",
       "quantity": 20, "modal_total": 20000, "karuhun_amount": 30500,
       "status": "awaiting_admin", "tipe": "urut"}
b.load_orders = lambda: [_fo]
b.find_order = _real_find_order  # kembalikan: blok G27-G29 men-stub ini
b.MM_API_KEY = "test-key"
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": 200000}}}
b.next_daily_order_no = lambda: 7
b.fade_qris = lambda cid, o: None
b._record_mm_create = lambda o, k: None
b.mm_create_order = lambda *a, **k: {"ok": True, "json": {"data": {
    "status": "processing", "pre_order": "waiting",
    "trx_id": "RS-TEST-PO-5", "product": "gxp_gpy"}}}
b._poll_mm_order_once = lambda trx: (_ for _ in ()).throw(
    AssertionError("fulfill pre-order tidak boleh poll"))
b.fulfill_paid_order(_fo["order_id"], "balance")
check("G31 fulfill GXP 202: status preorder_waiting (BUKAN failed_api)",
      _fo.get("status") == "preorder_waiting"
      and _fo.get("trx_id") == "RS-TEST-PO-5", str(_fo.get("status")))
check("G32 fulfill GXP: pembeli TIDAK dijanjikan 1-4 menit / gagal",
      not any("tunggu 1-4 menit" in t for t in buyer_texts())
      and not any("gagal diproses supplier" in t for t in buyer_texts()),
      str(buyer_texts()))

# ---------- G33/G34: pesan refund PO batal ----------
install_stubs()
_ro = {"order_id": "GSB-TEST-PO-6", "buyer_chat_id": CHAT, "buyer_username": "tester",
       "product": "gxp_gpy", "quantity": 20, "karuhun_amount": 30500,
       "manual_total": 30500, "status": "preorder_waiting"}
b.load_orders = lambda: [_ro]
b.find_order = lambda orders, oid: _ro
b._refund_balance_order = lambda o, amount, reason: True
b._refund_balance_order_terminal(_ro, "pre-order dibatalkan supplier (po_cancelled)")
check("G33 refund PO batal: pesan pre-order dibatalkan, BUKAN stok habis",
      any("pre-order GSuite X Payment kamu dibatalkan" in t for t in buyer_texts())
      and not any("stok supplier lagi habis" in t for t in buyer_texts()),
      str(buyer_texts()))
install_stubs()
_ro2 = dict(_ro, order_id="GSB-TEST-PO-7", product="regular_1d")
b.load_orders = lambda: [_ro2]
b.find_order = lambda orders, oid: _ro2
b._refund_balance_order = lambda o, amount, reason: True
b._refund_balance_order_terminal(_ro2, "http_502")
check("G34 refund biasa: pesan stok habis tetap seperti yang disetujui",
      any("stok supplier lagi habis" in t for t in buyer_texts()),
      str(buyer_texts()))

# ---------- Insiden 8 Des 2026: order GXP bayar Karuhun tidak tersapu ----------
# Akar: karuhun_poll_once tidak pernah menandai auto_paid, dan gerbang
# ketat F6 (_is_wallet_paid_order) hanya kenal paid_via_balance /
# balance_paid / auto_paid. Akibatnya sapuan preorder melewatkan order
# preorder_waiting bayar Karuhun diam-diam 40+ menit padahal MM sudah
# success 20 akun. Perbaikan: karuhun_paid_amount > 0 ikut jadi bukti
# bayar, karuhun poll menandai auto_paid, dan lewatan dicatat di log.
install_stubs()
b._is_wallet_paid_order = _REAL_PAID
check("G35 gerbang bayar: Karuhun terbayar (karuhun_paid_amount>0, tanpa auto_paid) = terbayar",
      b._is_wallet_paid_order({"order_id": "X", "manual_total": 31400,
                               "karuhun_paid_amount": 31401}) is True)
check("G36 gerbang bayar: belum bayar (manual_total>0 saja) = belum terbayar (F6 tetap)",
      b._is_wallet_paid_order({"order_id": "X", "manual_total": 31400}) is False)
check("G37 gerbang bayar: auto_paid lama tetap terbayar",
      b._is_wallet_paid_order({"order_id": "X", "auto_paid": True}) is True)

# Sapuan preorder dengan gerbang ASLI (tanpa mock): MM done -> kirim akun.
install_stubs()
b._is_wallet_paid_order = _REAL_PAID
_po = {"order_id": "GSB-TEST-PO-8", "buyer_chat_id": CHAT,
       "product": "gxp_gpy", "quantity": 20, "status": "preorder_waiting",
       "trx_id": "RS-TEST-PO-8", "karuhun_amount": 31401,
       "karuhun_paid_amount": 31401, "manual_total": 31400,
       "sell_total": 30000, "pay_total": 31400}
b.load_orders = lambda: [_po]
b.find_order = lambda orders, oid: _po
b._poll_mm_order_once = lambda trx: ("done", {
    "status": "success", "trx_id": trx,
    "accounts": ["a@mail.com|pass1", "b@mail.com|pass2"],
    "accounts_created": 2})
_settled = []
b._settle_mm_success = lambda o, d: _settled.append(d) or True
check("G38 sapuan preorder bayar Karuhun (gerbang asli): MM done -> kirim akun",
      b._resolve_preorder_waiting(_po) is True and len(_settled) == 1,
      str(_settled))

# Order preorder yang benar-benar belum bayar: tetap menunggu, tanpa settle/kredit.
install_stubs()
b._is_wallet_paid_order = _REAL_PAID
_po = {"order_id": "GSB-TEST-PO-9", "buyer_chat_id": CHAT,
       "product": "gxp_gpy", "quantity": 20, "status": "preorder_waiting",
       "trx_id": "RS-TEST-PO-9", "manual_total": 31400}
b.load_orders = lambda: [_po]
b.find_order = lambda orders, oid: _po
b._poll_mm_order_once = lambda trx: (_ for _ in ()).throw(
    AssertionError("order belum bayar tidak boleh di-poll"))
_credits = []
b._refund_balance_order_terminal = lambda o, r: _credits.append(r) or True
_settled = []
b._settle_mm_success = lambda o, d: _settled.append(d) or True
check("G39 sapuan preorder belum bayar: tetap menunggu, tanpa settle/kredit",
      b._resolve_preorder_waiting(_po) is False
      and _po.get("status") == "preorder_waiting"
      and _settled == [] and _credits == [])

# karuhun poll: pembayaran terdeteksi -> auto_paid ditandai sebelum antre.
install_stubs()
import time as _time_mod
_po = {"order_id": "GSB-TEST-PO-10", "buyer_chat_id": CHAT,
       "status": "awaiting_karuhun", "karuhun_amount": 31401,
       "created_at": int(_time_mod.time()) - 60,
       "karuhun_expired_at": int(_time_mod.time()) + 600}
b.load_orders = lambda: [_po]
b.find_order = lambda orders, oid: _po
_orig_check_paid = b._karuhun_check_any_paid
_orig_queue = b._queue_fulfill
_queued = []
b._karuhun_check_any_paid = lambda o: ("paid", "TX-TEST-10", 31401)
b._queue_fulfill = lambda oid, src: _queued.append((oid, src))
b.save_one_order = lambda o: saved_orders.append(dict(o))
b.karuhun_poll_once()
b._karuhun_check_any_paid = _orig_check_paid
b._queue_fulfill = _orig_queue
check("G40 karuhun poll terbayar: auto_paid ditandai + antre fulfill",
      _po.get("auto_paid") is True
      and _po.get("paid_source") == "karuhun"
      and _po.get("karuhun_paid_amount") == 31401
      and _queued == [("GSB-TEST-PO-10", "karuhun")],
      str(_queued))

# Pulihkan fungsi asli bot untuk file tes berikutnya.
for _n, _v in _REAL.items():
    setattr(b, _n, _v)
b.find_order = _real_find_order

print("---")
print("PASS %d FAIL %d" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
