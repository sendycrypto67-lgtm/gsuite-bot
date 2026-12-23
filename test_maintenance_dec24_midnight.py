"""Tes regresi perawatan tengah malam 24 Des 2026: skenario (a)
restock besar antrean PO panjang dan (b) anti-nyalip, sudut baru
produk hilang dari katalog supplier (live 23 Des 2026 sejak ~08:00
WIB Regular 3/7 Hari tidak tampil di katalog) dan PO domain kering
di depan antrean.

Bug yang dibuktikan:
- (a) Produk yang hilang dari katalog lalu kembali tidak terhitung
  transisi restock (snapshot sebelumnya tidak punya entri produk),
  sehingga kabar daftar tunggu dan sapuan kredit restock terlewat.
- (b) PO domain spesifik yang terbukti kering (cap segar) tetap
  memaksa SEMUA pembeli baru produk itu jadi Pre-Order (live 23 Des:
  3 PO domain kering, stok 1 Hari 612, semua order baru is_po=True),
  padahal PO itu tidak bisa memakai stok umum, sudah ditawari pindah
  Otomatis, dan aturan tercatatnya dilewati agar tidak menahan lain.
  Gerbang saldo reseller sebelum QRIS ikut terlewati untuk pembeli
  baru itu. PO Otomatis dan PO yang sudah diklaim sapuan tetap
  menahan pembeli baru (anti-nyalip tidak dilemahkan).

Mock-only: tanpa Telegram asli, tanpa getUpdates, tanpa order
supplier, tanpa bot kedua. Semua file data di-pin ke /tmp.
Run: python3 test_maintenance_dec24_midnight.py
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

TMP = "/tmp/test_maintenance_dec24_midnight"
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
    for _suffix in (".bak", ".bak.1", ".bak.2"):
        if os.path.exists(path + _suffix):
            os.remove(path + _suffix)


sent = []
b.send_message = lambda cid, text, **kw: sent.append((cid, text)) or {
    "ok": True, "result": {"message_id": len(sent)}}
b.send_document = lambda *a, **kw: {"ok": True, "result": {}}
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": 10000000}}}
b.refresh_balance_snapshot = lambda: None
b._check_wallet_reserve_warn = lambda: None
b.check_supplier_prices = lambda products=None: []
b._check_stock_anomaly = lambda products: None
_real_queue_fulfill = b._queue_fulfill


def po(oid, qty=10, created=NOW - 10000, status="preorder_waiting",
       domain="otomatis", product="regular_1d", chat=1000):
    return {"order_id": oid, "buyer_chat_id": chat,
            "buyer_username": "u" + oid, "product": product,
            "product_name": product, "quantity": qty,
            "modal_total": 150 * qty, "manual_total": 240 * qty,
            "pay_total": 240 * qty, "status": status,
            "po_regular": True, "is_po": True, "domain": domain,
            "tipe": "otomatis", "tipe_selected": "otomatis",
            "created_at": created, "auto_paid": True,
            "paid_source": "karuhun", "new_order_notified": True,
            "processing_message_id": 1, "req_password": "Pass1234",
            "nama": "Gsuite (Default)"}


def write_caps(caps):
    write(b.DOMAIN_CAP_FILE, caps)
    b._DOMAIN_CAP_CACHE.update(at=0, data={})


# ---- (b1) PO domain kering saja: pembeli baru tidak dipaksa PO ----
write(b.ORDERS_FILE, [po("B1-DRY", domain="kutleas.com")])
write_caps({"regular_1d:kutleas.com": {"n": 0, "at": NOW - 60}})
check("B1 PO domain kering tidak menahan pembeli baru",
      b._po_ahead_pids() == set(), repr(b._po_ahead_pids()))
check("B1 PO domain kering tidak menahan broadcast (konsisten)",
      b._po_broadcast_blocking_pids() == set(),
      repr(b._po_broadcast_blocking_pids()))

# ---- (b2) PO Otomatis tetap menahan; PO kering terklaim tetap ----
write(b.ORDERS_FILE, [po("B2-AUTO")])
write_caps({})
check("B2 PO Otomatis tetap menahan pembeli baru",
      b._po_ahead_pids() == {"regular_1d"}, repr(b._po_ahead_pids()))
write(b.ORDERS_FILE, [po("B2-CLAIM", domain="kutleas.com",
                         status="awaiting_admin")])
write_caps({"regular_1d:kutleas.com": {"n": 0, "at": NOW - 60}})
check("B2 PO kering yang sudah diklaim tetap menahan",
      b._po_ahead_pids() == {"regular_1d"}, repr(b._po_ahead_pids()))

# ---- (b3) cap kering basi >12 jam: PO itu bisa memakai stok lagi,
# anti-nyalip berlaku lagi ----
write(b.ORDERS_FILE, [po("B3-STALE", domain="kutleas.com")])
write_caps({"regular_1d:kutleas.com": {"n": 0, "at": NOW - 13 * 3600}})
check("B3 cap basi: PO domain itu menahan pembeli baru lagi",
      b._po_ahead_pids() == {"regular_1d"}, repr(b._po_ahead_pids()))

# ---- (b4) order langsung berbayar di belakang PO kering saja tidak
# diubah jadi PO saat bayar; di belakang PO Otomatis tetap antre ----
def direct_order(oid):
    o = po(oid, status="awaiting_admin", chat=2000)
    o.update({"po_regular": False, "is_po": False})
    return o


b._queue_fulfill = _real_queue_fulfill
write(b.ORDERS_FILE, [po("B4-DRY", domain="kutleas.com"),
                      direct_order("B4-NEW")])
write_caps({"regular_1d:kutleas.com": {"n": 0, "at": NOW - 60}})
_q_before = b._FULFILL_QUEUE.qsize()
_ok = b._queue_fulfill("B4-NEW", "karuhun")
_o = b.find_order(b.load_orders(), "B4-NEW")
check("B4 order baru belakang PO kering langsung antre fulfill",
      _ok and not _o.get("is_po")
      and b._FULFILL_QUEUE.qsize() == _q_before + 1,
      repr((_ok, _o.get("is_po"), _o.get("status"))))
while not b._FULFILL_QUEUE.empty():
    b._FULFILL_QUEUE.get_nowait()
    b._FULFILL_QUEUE.task_done()

write(b.ORDERS_FILE, [po("B4-AUTO"), direct_order("B4-NEW2")])
write_caps({})
_ok = b._queue_fulfill("B4-NEW2", "karuhun")
_o = b.find_order(b.load_orders(), "B4-NEW2")
check("B4 order baru belakang PO Otomatis tetap ikut antre PO",
      _o.get("is_po") and _o.get("status") == "preorder_waiting",
      repr((_ok, _o.get("is_po"), _o.get("status"))))

# ---- (a1) antrean PO panjang + PO kering di kepala: restock besar
# mengantrekan semua PO Otomatis sekaligus, PO kering dilewati ----
orders = [po("A1-DRY", domain="kutleas.com", created=NOW - 20000)]
orders += [po("A1-%02d" % i, created=NOW - 10000 + i, chat=3000 + i)
           for i in range(30)]
write(b.ORDERS_FILE, orders)
write(b.STOCK_CEILING_FILE, {})
b._STOCK_CEILING_CACHE.update(at=0, data={})
write_caps({"regular_1d:kutleas.com": {"n": 0, "at": NOW - 60}})
_prod = {"id": "regular_1d", "name": "regular_1d",
         "price_per_account": 150, "stock": 612, "raw_stock": 612,
         "available": True}
b.get_products = lambda force=False: [dict(_prod)]
queued = []
b._queue_fulfill = lambda oid, src: queued.append(oid) or True
_t0 = time.time()
b.po_regular_resume_once()
check("A1 30 PO Otomatis terantre sekaligus, PO kering dilewati",
      queued == ["A1-%02d" % i for i in range(30)],
      "queued=%r" % (queued,))
check("A1 sapuan antrean panjang < 5 detik",
      time.time() - _t0 < 5, "%.2fs" % (time.time() - _t0))

# ---- (a2) produk hilang dari katalog lalu kembali: transisi
# restock harus terdeteksi (daftar tunggu + sapuan kredit) ----
write(b.ORDERS_FILE, [])
write_caps({})
write(b.STOCK_FILE, {
    "regular_1d": {"stock": 612, "eff_stock": 612,
                   "available": True, "name": "GSuite Regular 1 Hari"}})
write(b.PREORDER_DONE_BROADCAST_STATE_FILE,
      {"armed": False, "sent": True})
_catalog = [
    {"id": "regular_1d", "name": "GSuite Regular 1 Hari",
     "price_per_account": 150, "stock": 612, "raw_stock": 612,
     "available": True, "min_quantity": 10},
    {"id": "regular_3d", "name": "GSuite Regular 3 Hari",
     "price_per_account": 350, "stock": 200, "raw_stock": 200,
     "available": True, "min_quantity": 10},
    {"id": "regular_7d", "name": "GSuite Regular 7 Hari",
     "price_per_account": 550, "stock": 200, "raw_stock": 200,
     "available": True, "min_quantity": 10},
]
b.get_products = lambda force=False: [dict(p) for p in _catalog]
watchlist = []
b.watchlist_notify_ready = lambda pid, name: watchlist.append(pid)
dispatched = []
b._dispatch_restock_credit = lambda pids: dispatched.append(list(pids))
b.enqueue_broadcast = lambda label, fn=None, job=None: True
b._FIRST_SYNC = False
# Debounce broadcast umum baru saja jalan: kabar umum ditahan,
# tapi daftar tunggu/sapuan kredit tidak boleh ikut hilang.
b._LAST_RESTOCK_BROADCAST_AT[0] = time.time()
b._LAST_RESTOCK_1D_BROADCAST_AT[0] = time.time()
b._PENDING_RESTOCK_BROADCAST[0] = True
b._PENDING_RESTOCK_1D[0] = False
b.sync_stock_once()
check("A2 produk kembali dari hilang: daftar tunggu dikabari",
      sorted(watchlist) == ["regular_3d", "regular_7d"],
      repr(watchlist))
check("A2 produk kembali dari hilang: sapuan kredit jalan",
      dispatched and sorted(dispatched[0]) == ["regular_3d",
                                               "regular_7d"],
      repr(dispatched))

# ---- (a3) produk yang sudah ready terus tidak memicu ulang ----
watchlist.clear()
dispatched.clear()
b.sync_stock_once()
check("A3 sync berikut tanpa transisi tidak mengabari ulang",
      watchlist == [] and dispatched == [],
      repr((watchlist, dispatched)))

print("PASS %d, FAIL %d" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
