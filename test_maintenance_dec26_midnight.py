"""Tes regresi perawatan tengah malam 26 Des 2026: skenario (i)
ceiling/domain cap basi dan (j) langganan jatuh tempo saat stok
habis dengan antrean Pre-Order di depannya.

Sudut baru run ini (beda dari 23 Des pagi dan 25 Des g/h):
- (i) satu tipe terkunci 0, tipe lain tanpa batas: menu dan stok
  efektif tipe bebas tidak ikut terkunci.
- (i) katalog naik ribuan tidak menghapus ceiling segar (aturan
  Sendy 5 Des 2026), ceiling tetap menahan sampai kedaluwarsa.
- (i) domain cap basi >12 jam dibersihkan dari file (cap segar
  domain lain tetap), kunci domain dinormalisasi spasi/kapital.
- (i) ceiling basi produk yang hilang dari katalog ikut dibersihkan
  saat ceiling produk lain dibaca (entri live regular_3d:urut umur
  70 jam tidak pernah dibersihkan karena produknya absen).
- (j) bentuk katalog ASLI supplier: stok 0 = available False.
  Langganan Regular jatuh tempo harus jadi Pre-Order di belakang
  antrean (debit sekali), bukan dilewati satu siklus penuh.
- (j) produk langganan hilang dari katalog (Regular 3/7 Hari absen
  sejak 23 Des): langganan tetap jadi Pre-Order di belakang antrean,
  bukan skip; produk dijeda / saldo kurang tetap skip tanpa debit.
- (j) tombol Pre-Order pembeli saat stok 0 available False tetap
  membuat order PO; order biasa (bukan PO) tetap tertahan.

Mock-only: tanpa Telegram asli, tanpa getUpdates, tanpa order
supplier, tanpa bot kedua. Semua file data di-pin ke /tmp.
Run: python3 test_maintenance_dec26_midnight.py
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

TMP = "/tmp/test_maintenance_dec26_midnight"
os.makedirs(TMP, exist_ok=True)
for _name in list(vars(b)):
    if _name.endswith("_FILE") and isinstance(getattr(b, _name), str):
        setattr(b, _name, os.path.join(TMP, _name.lower() + ".json"))
        for _suffix in ("", ".bak", ".bak.1", ".bak.2"):
            if os.path.exists(getattr(b, _name) + _suffix):
                os.remove(getattr(b, _name) + _suffix)
if hasattr(b, "WALLET_RESERVE_LOCK_FLAG"):
    b.WALLET_RESERVE_LOCK_FLAG = os.path.join(
        TMP, "wallet_reserve_lock.flag")
    if os.path.exists(b.WALLET_RESERVE_LOCK_FLAG):
        os.remove(b.WALLET_RESERVE_LOCK_FLAG)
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
    for _suffix in (".bak", ".bak.1", ".bak.2"):
        if os.path.exists(path + _suffix):
            os.remove(path + _suffix)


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
b.delete_message = lambda *a, **kw: {"ok": True}
b.edit_message = lambda *a, **kw: {"ok": True}
queued = []
b._queue_fulfill = lambda oid, src: queued.append(oid) or True
mm_created = []
b.mm_create_order = lambda *a, **kw: mm_created.append(a) or {
    "ok": False, "json": {"error": {"code": "out_of_stock",
                                    "message": "stok habis"}}}
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": 1000000}}}
b.maybe_notify_loyalty_tier_up = lambda order: None
b._check_wallet_reserve_warn = lambda: None
b.check_supplier_prices = lambda products=None: []
_real_sleep = time.sleep
time.sleep = lambda s: None

# Bentuk katalog asli 25-26 Des: stok 0 -> available False,
# Regular 3/7 Hari tidak tampil sama sekali.
PROD1_OUT = {"id": "regular_1d", "name": "GSuite Regular 1 Hari",
             "stock": 0, "raw_stock": 0, "price_per_account": 150,
             "available": False, "min_quantity": 10}
CATALOG = [dict(PROD1_OUT)]
b.get_products = lambda force=False: [dict(p) for p in CATALOG]

# ---- (i1) satu tipe terkunci, tipe lain bebas ----
write_ceiling({"regular_1d:urut": {"n": 0, "at": NOW}})
write_caps({})
_prod = dict(PROD1_OUT, stock=500, raw_stock=500, available=True)
check("I1 menu tidak terkunci satu tipe",
      b.get_stock_ceiling("regular_1d") is None)
check("I1 stok efektif acak tetap katalog, urut 0",
      b.effective_stock(_prod, 1000000, "acak") == 500
      and b.effective_stock(_prod, 1000000, "urut") == 0,
      repr((b.effective_stock(_prod, 1000000, "acak"),
            b.effective_stock(_prod, 1000000, "urut"))))

# ---- (i2) katalog naik tidak menghapus ceiling segar ----
write_ceiling({"regular_1d:urut": {"n": 0, "at": NOW, "base": 10},
               "regular_1d:acak": {"n": 5, "at": NOW, "base": 10}})
_prod_big = dict(PROD1_OUT, stock=5000, raw_stock=5000, available=True)
check("I2 katalog naik ribuan: ceiling segar tetap berlaku",
      b.get_stock_ceiling("regular_1d", catalog_stock=5000) == 5
      and b.effective_stock(_prod_big, 1000000, "acak") == 5
      and "regular_1d:acak" in b.load_stock_ceiling())

# ---- (i3) domain cap basi dibersihkan, segar dipertahankan ----
write_caps({"regular_1d:kutleas.com": {"n": 0, "at": NOW - 28 * 3600},
            "regular_1d:galrut.com": {"n": 3, "at": NOW}})
check("I3 domain cap basi tidak memblokir",
      not b._domain_cap_blocks("regular_1d", "kutleas.com", 10)
      and b._domain_cap_blocks("regular_1d", "galrut.com", 10))
_caps_after = b.load_domain_caps()
check("I3 domain cap basi dibersihkan dari file, segar tetap",
      "regular_1d:kutleas.com" not in _caps_after
      and "regular_1d:galrut.com" in _caps_after,
      repr(_caps_after))

# ---- (i4) kunci domain dinormalisasi ----
write_caps({})
b.record_domain_cap("regular_1d", " KutLeas.COM ", 0)
check("I4 domain cap spasi/kapital tetap memblokir domain sama",
      b._domain_cap_blocks("regular_1d", "kutleas.com", 10)
      and b.get_domain_cap("regular_1d", "KUTLEAS.com") == 0,
      repr(b.load_domain_caps()))
b.clear_domain_cap("regular_1d", " kutleas.com")
check("I4 clear domain cap ternormalisasi",
      b.get_domain_cap("regular_1d", "kutleas.com") is None)

# ---- (i5) ceiling basi produk absen ikut dibersihkan ----
write_ceiling({"regular_3d:urut": {"n": 0, "at": NOW - 70 * 3600,
                                   "base": 578},
               "regular_1d:acak": {"n": 7, "at": NOW}})
_ = b.get_stock_ceiling("regular_1d", "acak")
_ceil_after = b.load_stock_ceiling()
check("I5 ceiling basi produk absen dibersihkan, segar tetap",
      "regular_3d:urut" not in _ceil_after
      and _ceil_after.get("regular_1d:acak", {}).get("n") == 7,
      repr(_ceil_after))

# ---- (j) langganan jatuh tempo, stok habis, PO di depan ----
def reset_j(catalog, orders, pid="regular_1d", balance=100000,
            paused=None, interval=1):
    CATALOG[:] = [dict(p) for p in catalog]
    write(b.ORDERS_FILE, orders)
    write(b.USERS_FILE, {"111": {"username": "buyer1"}})
    write(b.STATES_FILE, {})
    write(b.PAUSED_FILE, paused or {})
    write_ceiling({})
    write_caps({})
    write(b.USER_BALANCES_FILE,
          {"users": {"111": {"balance": balance, "updated_at": NOW}},
           "credits": {}, "debits": {}, "credited_txids": []})
    write(b.SUBSCRIPTIONS_FILE, {"subscriptions": [{
        "id": "SUB-TEST", "pemilik": 111, "product": pid,
        "quantity": 10, "tipe": "otomatis", "interval_days": interval,
        "next_due": NOW - 60, "status": "aktif",
        "dibuat": NOW - interval * 86400,
        "terakhir": None, "last_order_id": None}]})
    sent.clear()
    queued.clear()
    mm_created.clear()
    b._SUB_SKIP_NOTIFIED.clear()


def po_ahead(pid, total, modal):
    return {"order_id": "GSB-PO-AHEAD", "buyer_chat_id": 222,
            "product": pid, "quantity": 10, "tipe": "otomatis",
            "domain": "otomatis", "status": "preorder_waiting",
            "po_regular": True, "auto_paid": True,
            "manual_total": total, "modal_total": modal,
            "created_at": NOW - 3600}


# J1 katalog asli stok 0 available False: jadi PO, bukan skip siklus
reset_j([PROD1_OUT], [po_ahead("regular_1d", 2400, 1500)])
paid = b.subscription_sweep_once(NOW)
_orders = b.load_orders()
_sub_order = [o for o in _orders if o.get("order_id") != "GSB-PO-AHEAD"]
_sub = b._load_subscriptions()["subscriptions"][0]
check("J1 stok 0 available False: langganan jadi PO di belakang antrean",
      paid == 1 and len(_sub_order) == 1
      and _sub_order[0].get("status") == "preorder_waiting"
      and _sub_order[0].get("created_at", 0) > NOW - 3600
      and b.get_user_balance(111) == 100000 - 2400
      and _sub.get("last_order_id") == _sub_order[0].get("order_id")
      and not mm_created and not queued,
      repr((paid, _sub_order, b.get_user_balance(111), _sub)))

# J2 produk langganan absen dari katalog: tetap PO di belakang antrean
reset_j([PROD1_OUT], [po_ahead("regular_7d", 8800, 5500)],
        pid="regular_7d", interval=7)
paid = b.subscription_sweep_once(NOW)
_orders = b.load_orders()
_sub_order = [o for o in _orders if o.get("order_id") != "GSB-PO-AHEAD"]
check("J2 Regular 7 Hari absen katalog: langganan jadi PO, debit sekali",
      paid == 1 and len(_sub_order) == 1
      and _sub_order[0].get("product") == "regular_7d"
      and _sub_order[0].get("status") == "preorder_waiting"
      and b.get_user_balance(111) == 100000 - 8800
      and not mm_created and not queued,
      repr((paid, _sub_order, b.get_user_balance(111))))

# J3 produk dijeda: tetap skip tanpa debit/order
reset_j([PROD1_OUT], [], paused={"regular_1d": True})
paid = b.subscription_sweep_once(NOW)
check("J3 produk dijeda: skip tanpa debit/order",
      paid == 0 and b.load_orders() == []
      and b.get_user_balance(111) == 100000,
      repr((paid, b.load_orders(), b.get_user_balance(111))))

# J4 saldo kurang saat stok habis: skip tanpa order nyangkut
reset_j([PROD1_OUT], [], balance=100)
paid = b.subscription_sweep_once(NOW)
check("J4 saldo kurang: skip tanpa order/debit",
      paid == 0 and b.load_orders() == []
      and b.get_user_balance(111) == 100,
      repr((paid, b.load_orders(), b.get_user_balance(111))))

# J5 tombol PO pembeli stok 0 available False: order PO dibuat;
# order biasa tetap tertahan (tidak bisa bayar stok kosong)
reset_j([PROD1_OUT], [])
b.set_state(111, draft={"product": "regular_1d", "quantity": 10,
                        "dur": "1", "tipe": "otomatis"})
_created = b.create_order_and_show_qris(111, "buyer1", is_po=True,
                                        show_payment=False)
check("J5 Pre-Order pembeli stok 0 available False: order PO dibuat",
      bool(_created)
      and _created.get("status") == "awaiting_payment_choice"
      and bool(_created.get("is_po")),
      repr(_created))
reset_j([PROD1_OUT], [])
b.set_state(111, draft={"product": "regular_1d", "quantity": 10,
                        "dur": "1", "tipe": "otomatis"})
_created2 = b.create_order_and_show_qris(111, "buyer1", is_po=False,
                                         show_payment=False)
check("J5 order biasa stok 0 tetap tertahan, tidak ada order",
      not _created2 and b.load_orders() == [],
      repr((_created2, b.load_orders())))

print("PASS %d, FAIL %d" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
