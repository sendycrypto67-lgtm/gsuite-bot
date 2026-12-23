"""Tes regresi perawatan pagi 23 Des 2026: skenario (i) ceiling/
domain cap basi/raksasa sudut balapan tulis (pembersihan entri basi
dan clear tidak boleh menimpa cap segar yang baru dicatat thread
lain, kalau tidak sapuan PO menghantam supplier lagi seperti loop
kutleas.com 06:33 WIB) dan (j) langganan jatuh tempo saat stok
habis/langka dengan antrean Pre-Order di depannya (langganan ikut
antre di belakang, tidak menyalip, debit tepat sekali).

Mock-only: tanpa Telegram asli, tanpa getUpdates, tanpa order
supplier, tanpa bot kedua. Semua file data di-pin ke /tmp.
Run: python3 test_maintenance_dec23_morning.py
"""
import json
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

TMP = "/tmp/test_maintenance_dec23_morning"
os.makedirs(TMP, exist_ok=True)
for _name in list(vars(b)):
    if _name.endswith("_FILE") and isinstance(getattr(b, _name), str):
        setattr(b, _name, os.path.join(TMP, _name.lower() + ".json"))
        for _suffix in ("", ".bak", ".bak.1", ".bak.2"):
            if os.path.exists(getattr(b, _name) + _suffix):
                os.remove(getattr(b, _name) + _suffix)
b.ADMIN_CHAT_ID = 999
NOW = int(time.time())
PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print("%s %s %s" % ("PASS" if cond else "FAIL", name,
                        "" if cond else extra))


def write(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)


def write_ceiling(data):
    write(b.STOCK_CEILING_FILE, data)
    b._STOCK_CEILING_CACHE.update(at=0, data={})


def write_caps(data):
    write(b.DOMAIN_CAP_FILE, data)
    b._DOMAIN_CAP_CACHE.update(at=0, data={})


sent = []
b.send_message = lambda cid, text, **kw: sent.append((cid, text)) or {
    "ok": True, "result": {"message_id": len(sent)}}
b.send_document = lambda *a, **kw: {"ok": True, "result": {}}
queued = []
b._queue_fulfill = lambda oid, src: queued.append(oid) or True
mm_created = []
b.mm_create_order = lambda *a, **kw: mm_created.append(a) or {
    "ok": False, "json": {"error": {"code": "out_of_stock",
                                    "message": "stok habis"}}}
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": 1000000}}}
_real_sleep = time.sleep
time.sleep = lambda s: None

PROD7 = {"id": "regular_7d", "name": "GSuite Regular 7 Hari",
         "stock": 0, "raw_stock": 0, "price_per_account": 550,
         "available": True}
CATALOG = [dict(PROD7)]
b.get_products = lambda force=False: [dict(p) for p in CATALOG]

# ---- (i1) cap raksasa segar tidak memblokir stok cukup ----
write_ceiling({"regular_1d:urut": {"n": 999999, "at": NOW},
               "regular_1d:acak": {"n": 999999, "at": NOW}})
write_caps({"regular_1d:kutleas.com": {"n": 999999, "at": NOW}})
_p1 = {"id": "regular_1d", "stock": 881, "raw_stock": 881,
       "price_per_account": 150, "available": True}
check("I1 ceiling raksasa: stok efektif tetap katalog 881",
      b.effective_stock(_p1, balance=1000000) == 881,
      b.effective_stock(_p1, balance=1000000))
check("I1 domain cap raksasa tidak memblokir qty 10",
      not b._domain_cap_blocks("regular_1d", "kutleas.com", 10))

# ---- (i2) ceiling 0 basi >12 jam tidak menahan antrean ----
write_ceiling({"regular_1d:urut": {"n": 0, "at": NOW - 13 * 3600},
               "regular_1d:acak": {"n": 0, "at": NOW - 13 * 3600}})
_p2 = {"id": "regular_1d", "stock": 500, "raw_stock": 500,
       "price_per_account": 150, "available": True}
check("I2 ceiling 0 basi 13 jam: stok efektif 500",
      b.effective_stock(_p2, balance=1000000) == 500,
      b.effective_stock(_p2, balance=1000000))

# ---- (i3) balapan: pembersihan basi vs record cap segar ----
write_ceiling({"regular_1d:urut": {"n": 0, "at": NOW - 13 * 3600}})
_real_learned = b._learned_cap_value
_entered = threading.Event()
_release = threading.Event()
_paused = [False]


def _learned_pause(entry, ttl):
    if not _paused[0]:
        _paused[0] = True
        _entered.set()
        _release.wait(5)
    return _real_learned(entry, ttl)


b._learned_cap_value = _learned_pause
_getter = threading.Thread(
    target=lambda: b.get_stock_ceiling("regular_1d"), daemon=True)
_getter.start()
_entered.wait(5)
_recorder = threading.Thread(
    target=lambda: b.record_stock_ceiling("regular_1d", 0, tipe="acak"),
    daemon=True)
_recorder.start()
time.sleep(0.3)  # beri recorder kesempatan jalan (atau tertahan lock)
_release.set()
_getter.join(5)
_recorder.join(5)
b._learned_cap_value = _real_learned
check("I3 cap segar acak selamat dari pembersihan basi bersamaan",
      b.get_stock_ceiling("regular_1d", tipe="acak") == 0,
      repr(b.load_stock_ceiling()))

# ---- (i4) balapan: clear domain cap vs record domain lain ----
write_caps({"regular_1d:lama.com": {"n": 0, "at": NOW}})
_real_save_caps = b._save_domain_caps
_entered2 = threading.Event()
_release2 = threading.Event()
_paused2 = [False]


def _save_caps_pause(data):
    if not _paused2[0]:
        _paused2[0] = True
        _entered2.set()
        _release2.wait(5)
    return _real_save_caps(data)


b._save_domain_caps = _save_caps_pause
_clearer = threading.Thread(
    target=lambda: b.clear_domain_cap("regular_1d", "lama.com"),
    daemon=True)
_clearer.start()
_entered2.wait(5)
_recorder2 = threading.Thread(
    target=lambda: b.record_domain_cap("regular_1d", "baru.com", 0),
    daemon=True)
_recorder2.start()
time.sleep(0.3)
_release2.set()
_clearer.join(5)
_recorder2.join(5)
b._save_domain_caps = _real_save_caps
check("I4 cap domain segar selamat dari clear bersamaan",
      b.get_domain_cap("regular_1d", "baru.com") == 0
      and b.get_domain_cap("regular_1d", "lama.com") is None,
      repr(b.load_domain_caps()))

# ---- (i5) balapan: clear ceiling vs record ceiling lain ----
write_ceiling({"regular_1d:urut": {"n": 0, "at": NOW}})
_real_save_ceil = b._save_stock_ceiling
_entered3 = threading.Event()
_release3 = threading.Event()
_paused3 = [False]


def _save_ceil_pause(data):
    if not _paused3[0]:
        _paused3[0] = True
        _entered3.set()
        _release3.wait(5)
    return _real_save_ceil(data)


b._save_stock_ceiling = _save_ceil_pause
_clearer3 = threading.Thread(
    target=lambda: b.clear_stock_ceiling("regular_1d", tipe="urut"),
    daemon=True)
_clearer3.start()
_entered3.wait(5)
_recorder3 = threading.Thread(
    target=lambda: b.record_stock_ceiling("regular_3d", 0, tipe="acak"),
    daemon=True)
_recorder3.start()
time.sleep(0.3)
_release3.set()
_clearer3.join(5)
_recorder3.join(5)
b._save_stock_ceiling = _real_save_ceil
check("I5 cap segar produk lain selamat dari clear bersamaan",
      b.get_stock_ceiling("regular_3d", tipe="acak") == 0
      and b.get_stock_ceiling("regular_1d", tipe="urut") is None,
      repr(b.load_stock_ceiling()))


# ---- (j) langganan jatuh tempo, stok habis/langka, PO di depan ----
def reset_j(stock7, orders, balance=100000):
    CATALOG[:] = [dict(PROD7, stock=stock7, raw_stock=stock7)]
    write(b.ORDERS_FILE, orders)
    write(b.USERS_FILE, {"111": {"username": "buyer1"}})
    write(b.STATES_FILE, {})
    write(b.PAUSED_FILE, {})
    write_ceiling({})
    write_caps({})
    write(b.USER_BALANCES_FILE,
          {"users": {"111": {"balance": balance, "updated_at": NOW}},
           "credits": {}, "debits": {}, "credited_txids": []})
    write(b.SUBSCRIPTIONS_FILE, {"subscriptions": [{
        "id": "SUB-TEST", "pemilik": 111, "product": "regular_7d",
        "quantity": 10, "tipe": "otomatis", "interval_days": 7,
        "next_due": NOW - 60, "status": "aktif", "dibuat": NOW - 7 * 86400,
        "terakhir": None, "last_order_id": None}]})
    sent.clear()
    queued.clear()
    mm_created.clear()
    b._SUB_SKIP_NOTIFIED.clear()


PO_AHEAD = {"order_id": "GSB-PO-AHEAD", "buyer_chat_id": 222,
            "product": "regular_7d", "quantity": 10, "tipe": "otomatis",
            "domain": "otomatis", "status": "preorder_waiting",
            "po_regular": True, "auto_paid": True,
            "manual_total": 8800, "modal_total": 5500,
            "created_at": NOW - 3600}

# J1 stok habis total: langganan jadi PO di belakang antrean
reset_j(0, [dict(PO_AHEAD)])
paid = b.subscription_sweep_once(NOW)
_orders = b.load_orders()
_sub_order = [o for o in _orders if o.get("order_id") != "GSB-PO-AHEAD"]
_sub = b._load_subscriptions()["subscriptions"][0]
check("J1 stok habis: langganan bayar 1x jadi PO di belakang antrean",
      paid == 1 and len(_sub_order) == 1
      and _sub_order[0].get("status") == "preorder_waiting"
      and _sub_order[0].get("created_at", 0) > PO_AHEAD["created_at"]
      and b.get_user_balance(111) == 100000 - 8800
      and _sub["next_due"] > NOW and not mm_created and not queued,
      repr((_sub_order, b.get_user_balance(111), _sub, mm_created)))

# J2 stok langka cukup untuk satu: PO lama dulu, langganan tidak menyalip
reset_j(10, [dict(PO_AHEAD)])
paid = b.subscription_sweep_once(NOW)
_orders = b.load_orders()
_sub_order = [o for o in _orders if o.get("order_id") != "GSB-PO-AHEAD"]
check("J2 stok cukup satu: langganan antre, tidak menyalip PO lama",
      paid == 1 and len(_sub_order) == 1
      and _sub_order[0].get("status") == "preorder_waiting"
      and not mm_created and not queued,
      repr((_sub_order, mm_created, queued)))

# J3 siklus sebelumnya masih PO: tidak debit lagi
reset_j(0, [dict(PO_AHEAD, order_id="GSB-PREV", buyer_chat_id=111)])
_data = b._load_subscriptions()
_data["subscriptions"][0]["last_order_id"] = "GSB-PREV"
b._save_subscriptions(_data)
paid = b.subscription_sweep_once(NOW)
check("J3 siklus lalu masih PO: lewati tanpa debit/order baru",
      paid == 0 and len(b.load_orders()) == 1
      and b.get_user_balance(111) == 100000,
      repr((paid, b.load_orders(), b.get_user_balance(111))))

print("PASS %d, FAIL %d" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
