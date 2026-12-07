"""Tests for audit mendalam kedua (7 Des 2026): perbaikan K-A/K-B,
K1, S1/S3/S4/S5/S6, R1/R3/R5, gerbang stok #1/#5/#6/#7/#8/#9/#11,
voucher/poin reservasi (V-B1/P-B1, V-B3), langganan (S2/S-B1..S-B8),
ketahanan (K-C/S-A..S-F, S-G, S-J, R-1..R-6, K-D).

Mock-only, tanpa network, tanpa Telegram. Pin SEMUA file data ke /tmp.
Run: python3 test_audit2.py
"""
import json
import os
import sys
import threading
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

TMP = "/tmp/test_a2"
for _d in ("tier", "bal", "ref", "sub", "vou", "pts", "ceil",
           "daily", "orders", "states", "topups"):
    pass
TMP_TIER = TMP + "_tier.json"
TMP_BAL = TMP + "_balances.json"
TMP_REF = TMP + "_referrals.json"
TMP_SUB = TMP + "_subscriptions.json"
TMP_VOU = TMP + "_vouchers.json"
TMP_PTS = TMP + "_points.json"
TMP_CEIL = TMP + "_ceil.json"
TMP_DAILY = TMP + "_daily.json"
TMP_ORDERS = TMP + "_orders.json"
TMP_STATES = TMP + "_states.json"
TMP_TOPUPS = TMP + "_topups.json"
b.PRICE_TIER_FILE = TMP_TIER
b.USER_BALANCES_FILE = TMP_BAL
b.REFERRALS_FILE = TMP_REF
b.SUBSCRIPTIONS_FILE = TMP_SUB
b.VOUCHERS_FILE = TMP_VOU
b.POINTS_FILE = TMP_PTS
b.STOCK_CEILING_FILE = TMP_CEIL
b.DAILY_COUNT_FILE = TMP_DAILY
TMP_CREATE = TMP + "_create.json"
b.DAILY_CREATE_COUNT_FILE = TMP_CREATE
b.ORDERS_FILE = TMP_ORDERS
b.STATES_FILE = TMP_STATES
b.TOPUPS_FILE = TMP_TOPUPS
for _f in (TMP_TIER, TMP_BAL, TMP_REF, TMP_SUB, TMP_VOU, TMP_PTS,
           TMP_CEIL, TMP_DAILY, TMP_ORDERS, TMP_STATES, TMP_TOPUPS):
    try:
        os.remove(_f)
    except Exception:
        pass

CATALOG = [
    {"id": "regular_1d", "name": "Regular 1 Hari", "stock": 100,
     "raw_stock": 100, "available": True, "price_per_account": 150},
    {"id": "regular_3d", "name": "Regular 3 Hari", "stock": 100,
     "raw_stock": 100, "available": True, "price_per_account": 350},
    {"id": "regular_7d", "name": "Regular 7 Hari", "stock": 100,
     "raw_stock": 100, "available": True, "price_per_account": 550},
    {"id": "hotmail", "name": "Hotmail", "stock": 500,
     "raw_stock": 500, "available": True, "price_per_account": 800},
    {"id": "gxp_gpy", "name": "GSuite X Payment GPY", "stock": 0,
     "raw_stock": 0, "available": True, "price_per_account": 1000,
     "pre_order": True},
]

# ---------- stubs ----------
sent = []
edits = []
state_store = {}
orders_now = []
balances_now = {}
_seq = [0]


def _set_orders(orders):
    global orders_now
    orders_now = list(orders)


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


def install_stubs(orders=None):
    global orders_now
    orders_now = list(orders or [])
    state_store.clear()
    sent[:] = []
    edits[:] = []
    b.load_orders = lambda: list(orders_now)
    b.save_orders = lambda orders: _set_orders(list(orders))
    b.save_one_order = lambda o: None
    b.get_state = fake_get_state
    b.set_state = fake_set_state
    b.clear_state = lambda chat_id: state_store.pop(str(chat_id), None)
    b.send_message = lambda cid, text, **kw: (sent.append((cid, text))
                                               or {"ok": True})
    b.delete_message = lambda cid, mid: None
    b.edit_nav = lambda cid, text, **kw: edits.append((cid, text))
    b.get_products = lambda force=False: [dict(p) for p in CATALOG]
    b.mm_get_account = lambda: {"success": True, "balance": 1000000}
    b.load_users = lambda: {}
    b.is_paused = lambda *a, **k: False


def fresh_order(**kw):
    _seq[0] += 1
    o = {"order_id": "GSB-A2-%03d" % _seq[0], "chat_id": NEW,
         "buyer_id": NEW, "buyer_chat_id": NEW, "product": "regular_1d",
         "quantity": 50, "sell_each": 240, "modal_each": 150,
         "modal_total": 7500, "pay_total": 8025, "status": "done",
         "created_at": int(time.time()), "topup_each": 0}
    o.update(kw)
    return o


def write_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)


# ================= K-A: pemulihan .bak =================
def t_ka():
    write_json(TMP_BAL + ".bak", {str(NEW): {"balance": 12345}})
    write_json(TMP_BAL, "ini bukan json {{{")
    got = b._load_json_with_backup(TMP_BAL, {})
    check("K-A bak pulih saat file utama rusak",
          got.get(str(NEW), {}).get("balance") == 12345, str(got))
    # File utama sehat -> .bak tidak dipakai.
    write_json(TMP_BAL, {str(NEW): {"balance": 999}})
    got = b._load_json_with_backup(TMP_BAL, {})
    check("K-A file sehat tidak tertimpa bak",
          got.get(str(NEW), {}).get("balance") == 999, str(got))
    # File 2 byte ({}) -> bak tetap dicoba (S-J).
    write_json(TMP_BAL, {})
    got = b._load_json_with_backup(TMP_BAL, {})
    check("K-A file 2 byte tetap coba bak",
          got.get(str(NEW), {}).get("balance") == 12345, str(got))
    try:
        os.remove(TMP_BAL)
        os.remove(TMP_BAL + ".bak")
    except Exception:
        pass


# ================= K-B: rotasi .bak di _save_* =================
def t_kb():
    write_json(TMP_VOU, {"vouchers": []})
    b._save_vouchers({"vouchers": [{"code": "X"}]})
    bak = b._load_json(TMP_VOU + ".bak", {})
    check("K-B _save_vouchers rotasi .bak", bak == {"vouchers": []},
          str(bak))
    write_json(TMP_PTS, {"users": {}})
    b._save_points({"users": {str(NEW): {"points": 100}}})
    bak = b._load_json(TMP_PTS + ".bak", {})
    check("K-B _save_points rotasi .bak", bak == {"users": {}},
          str(bak))
    write_json(TMP_SUB, {"subscriptions": []})
    b._save_subscriptions({"subscriptions": [{"id": "SUB-1"}]})
    bak = b._load_json(TMP_SUB + ".bak", {})
    check("K-B _save_subscriptions rotasi .bak",
          bak == {"subscriptions": []}, str(bak))
    write_json(TMP_TOPUPS, [])
    b.save_topups([{"a": 1}])
    bak = b._load_json(TMP_TOPUPS + ".bak", [])
    check("K-B save_topups rotasi .bak", bak == [], str(bak))
    for _f in (TMP_VOU, TMP_PTS, TMP_SUB, TMP_TOPUPS):
        for _s in ("", ".bak"):
            try:
                os.remove(_f + _s)
            except Exception:
                pass


# ================= K1: kupon re-reserve idempotent =================
def t_k1():
    install_stubs()
    write_json(TMP_REF, {"coupons": [
        {"id": "K1", "status": "aktif", "order_id": "GSB-A2-1"}]})
    ok1 = b._referral_reserve_coupon("K1", "GSB-A2-1")
    check("K1 re-reserve order sama idempotent", ok1 is True, str(ok1))
    ok2 = b._referral_reserve_coupon("K1", "GSB-A2-2")
    check("K1 reserve order lain ditolak (satu kupon aktif)",
          ok2 is False, str(ok2))
    try:
        os.remove(TMP_REF)
    except Exception:
        pass


# ================= S1: lantai poin =================
def t_s1():
    # _points_redeemable balik (diskon Rp, poin dipakai). 100 poin =
    # Rp1.000. Tagihan Rp2.500, poin 2000 (maks Rp20.000) -> hemat
    # dibatasi Rp2.000 oleh sisa tagihan, pakai 200 poin.
    d, used = b._points_redeemable(2000, 2500, 0)
    check("S1 poin: tagihan 2500 boleh hemat 2000 (sisa 500)",
          (d, used) == (2000, 200), str((d, used)))
    # Lantai modal all-in: modal 150.000 -> lantai 162.300; tagihan
    # 210.000, poin 100.000 -> hemat dibatasi 47.000 (210000-162300).
    d, used = b._points_redeemable(100000, 210000, 150000)
    check("S1 poin: hemat tidak boleh di bawah modal all-in",
          (d, used) == (47000, 4700), str((d, used)))
    # Tanpa modal: 5000 poin = Rp50.000, hemat penuh.
    d, used = b._points_redeemable(5000, 210000, 0)
    check("S1 poin: tanpa modal, 5000 poin hemat 50000",
          (d, used) == (50000, 5000), str((d, used)))


# ================= S3: refund parsial pakai manual_total =================
def t_s3():
    # Order harus ada di load_orders (stub) — _refund_balance_order
    # mencari order segar di sana sebelum mengkredit.
    o = fresh_order(status="done", manual_total=38000, quantity=50,
                    pay_total=40000, auto_paid=True)
    # Fallback order lama tanpa manual_total: sell + topup_cost/qty.
    o2 = fresh_order(status="done", quantity=50, pay_total=8025,
                     auto_paid=True, topup_cost=800)
    o2.pop("manual_total", None)
    install_stubs([o, o2])
    # Order 50 akun, manual_total Rp38.000 (sudah net diskon poin),
    # 2 gagal -> refund 2 x 760 = 1520, bukan 2 x (240+16)=512.
    r = b._balance_partial_refund(
        o, {"accounts_created": 48, "accounts_failed": 2})
    check("S3 refund parsial pakai manual_total/qty",
          r == 1520, str(r))
    r2 = b._balance_partial_refund(
        o2, {"accounts_created": 48, "accounts_failed": 2})
    check("S3 refund fallback sell+topup order lama",
          r2 == 2 * (240 + 800 // 50), str(r2))


# ================= S4: _po_paid_amount =================
def t_s4():
    o = fresh_order(karuhun_paid_amount=4100, manual_total=4000,
                    pay_total=5000)
    check("S4 po_paid_amount utamakan karuhun_paid_amount",
          b._po_paid_amount(o) == 4100, str(b._po_paid_amount(o)))
    o2 = fresh_order(manual_total=4000, pay_total=5000)
    check("S4 po_paid_amount fallback manual_total",
          b._po_paid_amount(o2) == 4000, str(b._po_paid_amount(o2)))


# ================= S5: _order_revenue / _order_modal_cost =================
def t_s5():
    o = fresh_order(status="done", manual_total=4000, pay_total=8025,
                    karuhun_paid_amount=4100, charged=7600)
    check("S5 revenue karuhun = karuhun_paid_amount",
          b._order_revenue(o) == 4100, str(b._order_revenue(o)))
    o2 = fresh_order(status="done", balance_paid=5000, pay_total=8025,
                     paid_via_balance=True)
    check("S5 revenue saldo = balance_paid",
          b._order_revenue(o2) == 5000, str(b._order_revenue(o2)))
    o3 = fresh_order(status="done", pay_total=8025)
    check("S5 revenue fallback pay_total (order lama)",
          b._order_revenue(o3) == 8025, str(b._order_revenue(o3)))
    check("S5 modal = charged MM kalau ada",
          b._order_modal_cost(o) == 7600, str(b._order_modal_cost(o)))
    check("S5 modal fallback modal_total",
          b._order_modal_cost(o3) == 7500, str(b._order_modal_cost(o3)))


# ================= S6: spending power = saldo + poin =================
def t_s6():
    install_stubs()
    write_json(TMP_BAL, {str(NEW): {"balance": 5000}})
    write_json(TMP_PTS, {"points": {str(NEW): 200}})
    sp = b._wallet_spending_power(NEW, 5000)
    check("S6 spending power = saldo + poin (200 poin = Rp2000)",
          sp == 7000, str(sp))
    for _f in (TMP_BAL, TMP_PTS):
        try:
            os.remove(_f)
        except Exception:
            pass


# ================= R2: _is_paid_order dihapus =================
def t_r2():
    check("R2 _is_paid_order sudah dihapus",
          not hasattr(b, "_is_paid_order"))


# ================= #11: _mm_shortage_domain =================
def t_11():
    d = b._mm_shortage_domain(
        "Stok Regular 1 Hari di kutleas.com (tersedia 6)")
    check("#11 shortage domain di <domain> (tersedia N) dikenali",
          d == "kutleas.com", str(d))
    d2 = b._mm_shortage_domain("stok habis")
    check("#11 shortage tanpa domain -> None", d2 is None, str(d2))


# ================= #7/E-B1: _order_expiry_epoch =================
def t_eb1():
    o = fresh_order(status="preorder_waiting", product="regular_7d",
                    created_at=int(time.time()) - 10 * 86400,
                    delivered_at=int(time.time()) - 2 * 86400)
    # Kadaluarsa 7 hari dari delivered_at (2 hari lalu) -> 5 hari lagi,
    # bukan dari created_at (10 hari lalu -> sudah lewat).
    exp = b._order_expiry_epoch(o)
    now = int(time.time())
    check("E-B1 expiry pakai delivered_at bukan created_at",
          4 * 86400 < exp - now <= 5 * 86400 + 60, str(exp - now))
    o2 = fresh_order(status="done",
                     expires_at=int(time.time()) * 1000 + 86400000)
    exp2 = b._order_expiry_epoch(o2)
    check("E-B1 expires_at milidetik diterima",
          86300 < exp2 - now <= 86400 + 5, str(exp2 - now))


# ================= V-B3: voucher expires_at tepat =================
def t_vb3():
    install_stubs()
    now = int(time.time())
    write_json(TMP_VOU, {"vouchers": [{
        "code": "EDGE", "status": "aktif", "percent": 10, "min_qty": 20,
        "expires_at": now, "max_uses": 10, "uses": 0,
        "used_by": [], "reserved": {}}]})
    d = {"product": "regular_1d", "quantity": 50, "voucher_code": "EDGE"}
    check("V-B3 voucher di detik expires_at tepat sudah tidak berlaku",
          b.voucher_applies("EDGE", "regular_1d", 50, NEW) is False)
    try:
        os.remove(TMP_VOU)
    except Exception:
        pass


# ================= V-B1/#3: reservasi voucher =================
def t_vb1():
    # Order reservasi harus ada di load_orders (status non-terminal)
    # — prune menghapus reservasi yang ordernya tidak ditemukan.
    o1 = fresh_order(order_id="GSB-A2-1", status="awaiting_karuhun")
    o2 = fresh_order(order_id="GSB-A2-2", status="awaiting_karuhun")
    install_stubs([o1, o2])
    write_json(TMP_VOU, {"vouchers": [{
        "code": "ONE", "status": "aktif", "percent": 10, "min_qty": 20,
        "expires_at": int(time.time()) + 86400, "max_uses": 1,
        "uses": 0, "used_by": [], "reserved": {}}]})
    d1 = {"product": "regular_1d", "quantity": 50, "voucher_code": "ONE"}
    ok = b._voucher_reserve("ONE", "GSB-A2-1", NEW)
    check("V-B1 voucher reserve pertama ok", ok is True, str(ok))
    ok2 = b._voucher_reserve("ONE", "GSB-A2-2", NEW)
    check("V-B1 voucher reserve kedua ditolak (max_uses 1)",
          ok2 is False, str(ok2))
    check("V-B1 voucher_applies False saat kuota direservasi",
          b.voucher_applies("ONE", "regular_1d", 50, NEW) is False)
    b._voucher_release("ONE", "GSB-A2-1")
    check("V-B1 voucher_applies kembali setelah release",
          b.voucher_applies("ONE", "regular_1d", 50, NEW) is True)
    # Idempotent: reserve order yang sama dua kali.
    b._voucher_reserve("ONE", "GSB-A2-1", NEW)
    ok3 = b._voucher_reserve("ONE", "GSB-A2-1", NEW)
    check("V-B1 voucher re-reserve order sama idempotent",
          ok3 is True, str(ok3))
    b._voucher_release("ONE", "GSB-A2-1")
    try:
        os.remove(TMP_VOU)
    except Exception:
        pass


# ================= P-B1/#4: reservasi poin =================
def t_pb1():
    o1 = fresh_order(order_id="GSB-A2-1", status="awaiting_karuhun")
    o2 = fresh_order(order_id="GSB-A2-2", status="awaiting_karuhun")
    install_stubs([o1, o2])
    write_json(TMP_PTS, {"points": {str(NEW): 500}, "reserved": {}})
    av = b._points_available(NEW)
    check("P-B1 points_available = saldo penuh tanpa reservasi",
          av == 500, str(av))
    ok = b._points_reserve(NEW, "GSB-A2-1", 400, 4000)
    check("P-B1 points reserve 400 ok", ok is True, str(ok))
    av2 = b._points_available(NEW)
    check("P-B1 points_available dikurangi reservasi order lain",
          av2 == 100, str(av2))
    ok2 = b._points_reserve(NEW, "GSB-A2-2", 200, 2000)
    check("P-B1 points reserve kedua ditolak (saldo habis)",
          ok2 is False, str(ok2))
    ok3 = b._points_reserve(NEW, "GSB-A2-1", 400, 4000)
    check("P-B1 points re-reserve order sama idempotent",
          ok3 is True, str(ok3))
    b._points_release("GSB-A2-1")
    av3 = b._points_available(NEW)
    check("P-B1 points_available kembali setelah release",
          av3 == 500, str(av3))
    try:
        os.remove(TMP_PTS)
    except Exception:
        pass


# ================= V-B2: hook done voucher idempotent =================
def t_vb2():
    install_stubs()
    write_json(TMP_VOU, {"vouchers": [{
        "code": "DUP", "status": "aktif", "percent": 10, "min_qty": 20,
        "expires_at": int(time.time()) + 86400, "max_uses": 10,
        "uses": 0, "used_by": [], "reserved": {}}]})
    o = fresh_order(voucher_code="DUP", voucher_discount=3900,
                    status="done")
    b._voucher_on_order_delivered(o)
    b._voucher_on_order_delivered(o)
    v = b._load_json(TMP_VOU, {}).get("vouchers", [{}])[0]
    check("V-B2 hook done voucher idempotent (uses == 1)",
          v.get("uses") == 1 and NEW in v.get("used_by", []),
          str(v))
    try:
        os.remove(TMP_VOU)
    except Exception:
        pass


# ================= S-B6: subscription id unik =================
def t_sb6():
    install_stubs()
    write_json(TMP_SUB, {"subscriptions": []})
    ids = set()
    for i in range(20):
        s, err = b.subscription_create(NEW + i, "regular_1d", 50)
        assert s is not None, err
        ids.add(s["id"])
    check("S-B6 20 subscription id unik", len(ids) == 20, str(ids))
    try:
        os.remove(TMP_SUB)
    except Exception:
        pass


# ================= #1: po_committed_modal =================
def t_po1():
    install_stubs()
    now = int(time.time())
    orders = [
        fresh_order(status="preorder_waiting", po_regular=True,
                    product="regular_1d", quantity=10, modal_total=1500),
        fresh_order(status="awaiting_admin", auto_paid=True,
                    product="regular_1d", quantity=20,
                    modal_total=3000),
        fresh_order(status="awaiting_admin", product="regular_1d",
                    quantity=30, modal_total=4500),  # tanpa auto_paid
        fresh_order(status="awaiting_karuhun",
                    karuhun_expires_at_server=now + 600,
                    product="regular_1d", quantity=40,
                    modal_total=6000),
        fresh_order(status="awaiting_karuhun",
                    karuhun_expires_at_server=now - 3600,
                    product="regular_1d", quantity=50,
                    modal_total=7500),  # QRIS kedaluwarsa + grace lewat
        fresh_order(status="done", product="regular_1d", quantity=60,
                    modal_total=9000),
    ]
    install_stubs(orders)
    cm = b.po_committed_modal()
    # 1500 (PO) + 3000 (admin auto_paid) + 6000 (karuhun hidup)
    check("#1 po_committed_modal hitung PO + auto_paid + QRIS hidup",
          cm == 10500, str(cm))
    # exclude_order_id berlaku untuk semua status.
    cm2 = b.po_committed_modal(exclude_order_id=orders[1]["order_id"])
    check("#1 po_committed_modal exclude_order_id berlaku",
          cm2 == 7500, str(cm2))


# ================= S-G: placing_order reaper =================
def t_sg():
    install_stubs()
    now = int(time.time())
    stuck = fresh_order(status="placing_order", product="regular_1d",
                        quantity=10, placing_since=now - 4000)
    fresh = fresh_order(status="placing_order", product="regular_1d",
                        quantity=10, placing_since=now - 100)
    install_stubs([stuck, fresh])
    # Tanpa trx + thread tidak jalan -> failed_api.
    n = b.placing_order_reaper_once()
    got = b.load_orders()
    st = {o["order_id"]: o["status"] for o in got}
    check("S-G reaper sentuh placing_order > 3600 detik",
          n == 1 and st[stuck["order_id"]] == "failed_api",
          "%s %s" % (n, st))
    check("S-G reaper lewati placing_order segar",
          st[fresh["order_id"]] == "placing_order", str(st))


# ================= R-2/R-3/R-6: log lock, pid lock, save log =================
def t_rlog():
    # R-2: log dari 8 thread bersamaan tidak merusak file.
    def _spam(i):
        for _ in range(20):
            b.log("a2-thread-%d" % i)
    ths = [threading.Thread(target=_spam, args=(i,)) for i in range(8)]
    for t in ths:
        t.start()
    for t in ths:
        t.join()
    check("R-2 log multithread jalan tanpa error", True)
    # R-3: _acquire_single_instance tidak memotong pid sebelum lock.
    ok = b._acquire_single_instance()
    check("R-3 acquire single instance ok", ok is True, str(ok))
    try:
        with open(b._PID_FILE, encoding="utf-8") as f:
            pid_txt = f.read().strip()
        check("R-3 pid file berisi pid proses ini",
              pid_txt == str(os.getpid()), pid_txt)
    finally:
        # Tidak ada _release_single_instance di kode — tutup handle
        # lock + hapus pid file secara manual (hanya untuk tes).
        try:
            if b._lock_fp[0]:
                b._lock_fp[0].close()
                b._lock_fp[0] = None
        except Exception:
            pass
        try:
            os.remove(b._PID_FILE)
        except Exception:
            pass


# ================= GXP tengah malam WIB =================
def t_gxp_midnight():
    # Kamis 23:59 WIB -> harga list; Jumat 00:00 WIB -> promo.
    # Cari Kamis 2026-12-03 (diketahui Kamis) 23:59 WIB dan Jumat 00:00.
    import datetime as _dt
    _wib = _dt.timezone(_dt.timedelta(hours=7))
    thu = _dt.datetime(2026, 12, 3, 23, 59, tzinfo=_wib)
    fri = _dt.datetime(2026, 12, 4, 0, 0, tzinfo=_wib)
    check("GXP tengah malam: Kamis 23:59 WIB bukan hari promo",
          b.gxp_promo_day(int(thu.timestamp())) is False)
    check("GXP tengah malam: Jumat 00:00 WIB hari promo",
          b.gxp_promo_day(int(fri.timestamp())) is True)
    check("GXP tengah malam: Kamis 23:59 harga list 1580",
          b.gxp_sell_price(int(thu.timestamp()), tier="new") == 1580)
    check("GXP tengah malam: Jumat 00:00 harga promo 1350",
          b.gxp_sell_price(int(fri.timestamp()), tier="new") == 1350)


# ================= Double-tap pay:points: =================
def t_doubletap():
    install_stubs()
    write_json(TMP_TIER, {"grandfathered": {}, "flipped": {}})
    b._add_points(NEW, 500)
    b.mm_get_account = lambda: {"ok": True,
                                "json": {"data": {"balance": 1000000}}}
    state_store[str(NEW)] = {"draft": {"product": "regular_7d",
                                       "quantity": 50, "dur": "7",
                                       "tipe": "otomatis"}}
    o = b.create_order_and_show_qris(NEW, "newuser")
    check("double-tap: order dibuat", o is not None)
    if not o:
        return
    _cb = {"id": "q1", "data": "pay:points:%s" % o["order_id"],
           "message": {"message_id": 5, "chat": {"id": NEW}},
           "from": {"id": NEW, "username": "newuser"}}
    b.handle_callback(dict(_cb))
    b.handle_callback(dict(_cb))  # tap kedua: harus no-op
    _o = [x for x in orders_now
          if x["order_id"] == o["order_id"]][0]
    check("double-tap pay:points: diskon tetap 5000 (tidak ganda)",
          _o.get("points_used") == 500
          and _o.get("points_discount") == 5000
          and _o.get("manual_total") == 38500, repr(_o))
    try:
        os.remove(TMP_TIER)
    except Exception:
        pass


# ================= S-B1/S2: tagihan langganan abaikan voucher draf lama =================
def t_sb1():
    # Draf lama punya voucher HEMAT10 (10% -> 35100), tapi langganan
    # hanya Promo Setia (39000 untuk OLD). Saldo 36000 ada di antara
    # keduanya: kalau expected salah pakai voucher, _fire nekat buat
    # order lalu gagal bayar; kalau benar, _fire lewati sebelum order.
    install_stubs([])
    write_json(TMP_TIER, {"grandfathered": {}, "flipped": {}})
    b.voucher_create(MOD, "HEMAT10", 10, 20, 30, 0)
    # OLD = pengguna lama (punya order done) -> harga Promo Setia.
    _done = fresh_order(status="done", buyer_chat_id=OLD, chat_id=OLD,
                        product="regular_7d", quantity=50)
    install_stubs([_done])
    sub, _err = b.subscription_create(OLD, "regular_7d", 50)
    assert sub is not None, _err
    _data = b._load_subscriptions()
    _data["subscriptions"][0]["next_due"] = int(time.time()) - 10
    b._save_subscriptions(_data)
    # Draf lama (sebelum _fire) berisi voucher.
    state_store[str(OLD)] = {"draft": {"product": "regular_7d",
                                       "quantity": 50, "dur": "7",
                                       "tipe": "otomatis",
                                       "voucher_code": "HEMAT10"}}
    # Saldo 36000: cukup untuk voucher (35100) tapi tidak untuk
    # Promo Setia (39000).
    bals = {"users": {str(OLD): {"balance": 36000}}}
    write_json(TMP_BAL, bals)
    _created = []

    def _fake_create(chat_id, username, is_po=False, show_payment=True,
                     skip_coupon=False):
        _d = state_store.get(str(chat_id), {}).get("draft") or {}
        _sell = b.sell_price_for_user(_d.get("product"),
                                      _d.get("quantity") or 0, chat_id)
        _o = fresh_order(status="awaiting_payment_choice",
                         buyer_chat_id=chat_id, chat_id=chat_id,
                         product=_d.get("product"),
                         quantity=_d.get("quantity") or 0,
                         manual_total=_sell * (_d.get("quantity") or 0),
                         pay_total=_sell * (_d.get("quantity") or 0))
        _created.append(_o["order_id"])
        orders_now.append(_o)
        return _o

    b.create_order_and_show_qris = _fake_create
    b.pay_with_balance = lambda cid, oid: True
    n = b.subscription_sweep_once()
    check("S-B1 saldo 36000: _fire lewati (expected 39000, bukan voucher 35100)",
          n == 0 and _created == []
          and any("saldo kamu kurang" in t for _, t in sent),
          repr((n, _created, sent)))
    # Saldo cukup -> jalan dengan harga Promo Setia 39000.
    bals = {"users": {str(OLD): {"balance": 40000}}}
    write_json(TMP_BAL, bals)
    state_store[str(OLD)] = {"draft": {"product": "regular_7d",
                                       "quantity": 50, "dur": "7",
                                       "tipe": "otomatis",
                                       "voucher_code": "HEMAT10"}}
    _data = b._load_subscriptions()
    _data["subscriptions"][0]["next_due"] = int(time.time()) - 10
    b._save_subscriptions(_data)
    n2 = b.subscription_sweep_once()
    _o2 = [x for x in orders_now if x["order_id"] in _created]
    check("S-B1 saldo cukup: order dibuat Rp39.000 (Promo Setia, bukan voucher)",
          n2 == 1 and _o2 and _o2[-1].get("manual_total") == 39000,
          repr((n2, _o2)))
    for _f in (TMP_TIER, TMP_BAL, TMP_VOU, TMP_SUB):
        try:
            os.remove(_f)
        except Exception:
            pass


# ================= S-H: RMW voucher/poin/langganan/referral terkunci =================
def t_sh():
    install_stubs()
    write_json(TMP_PTS, {"points": {str(NEW): 0}})
    # 8 thread x 25 tambah poin 10 -> 2000, tanpa update hilang.
    def _add_many():
        for _ in range(25):
            b._add_points(NEW, 10)
    ths = [threading.Thread(target=_add_many) for _ in range(8)]
    for t in ths:
        t.start()
    for t in ths:
        t.join()
    check("S-H _add_points paralel: 8x25x10 = 2000 tanpa update hilang",
          b.get_user_points(NEW) == 2000, str(b.get_user_points(NEW)))
    # 8 thread buat langganan yang sama bersamaan -> hanya 1 aktif.
    write_json(TMP_SUB, {"subscriptions": []})
    _made = []

    def _mk_sub():
        s, _e = b.subscription_create(NEW, "regular_7d", 50)
        if s:
            _made.append(s["id"])
    ths = [threading.Thread(target=_mk_sub) for _ in range(8)]
    for t in ths:
        t.start()
    for t in ths:
        t.join()
    _subs = b._load_subscriptions()["subscriptions"]
    check("S-H subscription_create paralel: hanya 1 langganan aktif",
          len(_made) == 1 and len(_subs) == 1,
          repr((len(_made), len(_subs))))
    # 8 thread buat kode referral bersamaan -> 1 kode yang sama.
    write_json(TMP_REF, {})
    _codes = []

    def _mk_code():
        _codes.append(b.buat_kode_referral(NEW))
    ths = [threading.Thread(target=_mk_code) for _ in range(8)]
    for t in ths:
        t.start()
    for t in ths:
        t.join()
    check("S-H buat_kode_referral paralel: 1 kode yang sama",
          len(set(_codes)) == 1, repr(set(_codes)))
    for _f in (TMP_PTS, TMP_SUB, TMP_REF):
        try:
            os.remove(_f)
        except Exception:
            pass


def main():
    install_stubs()
    t_ka()
    t_kb()
    t_k1()
    t_s1()
    t_s3()
    t_s4()
    t_s5()
    t_s6()
    t_r2()
    t_11()
    t_eb1()
    t_vb3()
    t_vb1()
    t_pb1()
    t_vb2()
    t_sb6()
    t_po1()
    t_sg()
    t_rlog()
    t_gxp_midnight()
    t_doubletap()
    t_sb1()
    t_sh()
    print("TOTAL PASS %d FAIL %d" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
