"""Tes audit perawatan pagi 19 Des 2026: skenario (a) restock besar
hilang semenit dengan antrean PO panjang dan (b) pembeli baru /
broadcast tidak menyalip antrean PO berbayar. Sudut baru dibanding
18 Des tengah malam: kapasitas+FIFO+kecepatan sapuan 40 PO, stok
hilang di tengah fulfill PO terklaim, PO kepala lebih besar dari
stok, sapuan ulang tidak dobel, isolasi antar produk (kasus live
PO 3 Hari vs pembeli 1 Hari), dan PO selesai tidak lagi menahan.

Mock-only: tanpa Telegram asli, tanpa getUpdates, tanpa order
supplier, tanpa bot kedua. Semua file data di-pin ke /tmp.
Run: python3 test_maintenance_dec19_morning.py
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

TMP = "/tmp/test_maintenance_dec19_morning"
os.makedirs(TMP, exist_ok=True)
for _name in list(vars(b)):
    if _name.endswith("_FILE") and isinstance(getattr(b, _name), str):
        setattr(b, _name, os.path.join(TMP, _name.lower() + ".json"))
        for _suffix in ("", ".bak", ".bak.1", ".bak.2"):
            if os.path.exists(getattr(b, _name) + _suffix):
                os.remove(getattr(b, _name) + _suffix)
b.WALLET_RESERVE_LOCK_FLAG = os.path.join(TMP, "wallet_reserve_lock.flag")
if os.path.exists(b.WALLET_RESERVE_LOCK_FLAG):
    os.remove(b.WALLET_RESERVE_LOCK_FLAG)
b.ADMIN_CHAT_ID = 999
NOW = int(time.time())
PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print("%s %s %s" % ("PASS" if cond else "FAIL", name,
                        "" if cond else extra))


sent = []
b.send_message = lambda cid, text, **kw: sent.append((cid, text)) or {
    "ok": True, "result": {"message_id": len(sent)}}
b.send_document = lambda *a, **kw: {"ok": True, "result": {"message_id": 1}}
b.delete_message = lambda *a, **kw: {"ok": True}
b.fade_qris = lambda *a, **kw: None
b.maybe_notify_loyalty_tier_up = lambda *a, **kw: None
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": 10000000}}}


def write_orders(orders):
    with open(b.ORDERS_FILE, "w") as f:
        json.dump(orders, f)
    for _suffix in (".bak", ".bak.1", ".bak.2"):
        if os.path.exists(b.ORDERS_FILE + _suffix):
            os.remove(b.ORDERS_FILE + _suffix)


def write_balances(users):
    b._save_json(b.USER_BALANCES_FILE,
                 {"users": users, "debits": {},
                  "credited_txids": [], "credits": {}})


def po(oid, qty=50, created=NOW - 10000, status="preorder_waiting",
       tipe="otomatis", domain="otomatis", product="regular_1d",
       chat=1000):
    modal = {"regular_1d": 150, "regular_3d": 350,
             "regular_7d": 550}[product]
    return {"order_id": oid, "buyer_chat_id": chat,
            "buyer_username": "u" + oid, "product": product,
            "product_name": product, "quantity": qty,
            "modal_total": modal * qty, "manual_total": 240 * qty,
            "pay_total": 240 * qty, "status": status,
            "po_regular": True, "is_po": True, "domain": domain,
            "tipe": tipe, "tipe_selected": tipe,
            "created_at": created, "auto_paid": True,
            "paid_source": "karuhun", "new_order_notified": True,
            "processing_message_id": 1, "req_password": "Pass1234",
            "nama": "Gsuite (Default)"}


def run_sweep(orders, ceilings, catalog, product="regular_1d",
              price=150):
    b._STOCK_CEILING_CACHE.update({"at": 0, "data": {}})
    b._DOMAIN_CAP_CACHE.update({"at": 0, "data": {}})
    write_orders(orders)
    with open(b.STOCK_CEILING_FILE, "w") as f:
        json.dump(ceilings, f)
    with open(b.DOMAIN_CAP_FILE, "w") as f:
        json.dump({}, f)
    prod = {"id": product, "name": product,
            "price_per_account": price, "stock": catalog,
            "raw_stock": catalog, "available": True}
    b.get_products = lambda force=False: [dict(prod)]
    queued = []

    def fake_q(oid, source):
        o = b.find_order(b.load_orders(), oid)
        queued.append((oid, o.get("tipe")))
        return True

    b._queue_fulfill = fake_q
    t0 = time.time()
    b.po_regular_resume_once()
    return queued, time.time() - t0


CEIL_300 = {"regular_1d:urut": {"n": 300, "at": NOW - 60, "base": 600},
            "regular_1d:acak": {"n": 300, "at": NOW - 60, "base": 600}}

# ---- (a1) 40 PO x50, restock 600 (300+300): tepat 12 terantre
# FIFO dalam satu putaran cepat, 28 sisanya tetap menunggu ----
orders = [po("A1-%02d" % i, created=NOW - 10000 + i, chat=2000 + i)
          for i in range(40)]
queued, elapsed = run_sweep(orders, CEIL_300, 600)
check("A1 40 PO restock 600: tepat 12 terantre",
      len(queued) == 12, "queued=%r" % (queued,))
check("A1 urutan antre FIFO 12 PO pertama",
      [q[0] for q in queued] == ["A1-%02d" % i for i in range(12)],
      "queued=%r" % (queued,))
check("A1 sapuan 40 PO selesai < 5 detik",
      elapsed < 5, "elapsed=%.2f" % elapsed)
final = {o["order_id"]: o for o in b.load_orders()}
check("A1 28 PO sisanya tetap preorder_waiting (tidak terklaim)",
      sum(1 for o in final.values()
          if o["status"] == "preorder_waiting") == 28,
      repr({k: v["status"] for k, v in list(final.items())[:5]}))

# ---- (a2) sapuan ulang pada restock yang sama tidak mengantrekan
# dobel PO yang sudah terklaim ----
queued2, _ = run_sweep(b.load_orders(), CEIL_300, 600)
check("A2 sapuan kedua tidak dobel (komitmen terklaim dihitung)",
      queued2 == [], "queued2=%r" % (queued2,))

# ---- (a3) stok hilang di tengah fulfill: PO terklaim create
# out_of_stock -> kembali antre, tanpa kredit dompet, urutan
# antrean tidak hilang (created_at tetap) ----
write_balances({str(3000): {"balance": 0}})
claimed = po("A3-PO", qty=10, created=NOW - 5000,
             status="awaiting_admin", tipe="acak", chat=3000)
write_orders([claimed])
b.get_products = lambda force=False: [{
    "id": "regular_1d", "name": "regular_1d",
    "price_per_account": 150, "stock": 0, "raw_stock": 0,
    "available": True}]
b.mm_create_order = lambda *a, **k: {
    "ok": False, "json": {"error": {
        "code": "out_of_stock",
        "message": "stok regular 1 hari tidak cukup (tersedia 0)"}}}
b._fulfill_paid_order_inner("A3-PO", "po_sweep")
o = b.find_order(b.load_orders(), "A3-PO")
check("A3 PO terklaim stok hilang: kembali antre tanpa kredit",
      o["status"] == "preorder_waiting"
      and b.get_user_balance(3000) == 0
      and o["created_at"] == NOW - 5000,
      repr((o["status"], b.get_user_balance(3000))))

# ---- (a4) PO kepala 300, stok hanya 100, PO kecil 10 di belakang:
# stok tidak boleh menganggur selamanya, tapi modal kepala tetap
# dicadangkan (skip-ahead audit 7 Des) ----
orders = [po("A4-BIG", qty=300, created=NOW - 10000, chat=4000),
          po("A4-SMALL", qty=10, created=NOW - 9000, chat=4001)]
ceil100 = {"regular_1d:urut": {"n": 100, "at": NOW - 60, "base": 100},
           "regular_1d:acak": {"n": 0, "at": NOW - 60, "base": 100}}
queued, _ = run_sweep(orders, ceil100, 100)
check("A4 kepala 300 stok 100: PO kecil di belakang tetap jalan",
      [q[0] for q in queued] == ["A4-SMALL"], "queued=%r" % (queued,))

# ---- (b1) isolasi produk (kasus live): PO otomatis 3 Hari menahan
# broadcast + pembeli baru 3 Hari, TIDAK menahan 1/7 Hari ----
write_orders([po("B1-3D", qty=10, product="regular_3d",
                 tipe="urut", chat=5000)])
check("B1 PO 3 Hari menahan broadcast produknya saja",
      b._po_broadcast_blocking_pids() == {"regular_3d"},
      repr(b._po_broadcast_blocking_pids()))
check("B1 PO 3 Hari tidak menahan pembeli baru 1/7 Hari",
      b._po_ahead_pids() == {"regular_3d"},
      repr(b._po_ahead_pids()))

# ---- (b2) PO terklaim yang sedang antre fulfill tetap menahan;
# PO selesai / terkredit tidak menahan lagi ----
write_orders([po("B2-CLAIM", status="awaiting_admin", chat=5001)])
b.load_orders()  # pastikan file terbaca
o = b.find_order(b.load_orders(), "B2-CLAIM")
o["fulfill_queued"] = True
write_orders([o])
check("B2 PO terklaim+antre fulfill tetap menahan broadcast",
      b._po_broadcast_blocking_pids() == {"regular_1d"}
      and b._po_ahead_pids() == {"regular_1d"})
write_orders([po("B2-DONE", status="done", chat=5002),
              po("B2-CREDIT", status="preorder_waiting", chat=5003)])
orders = b.load_orders()
orders[1]["wallet_credited"] = True
write_orders(orders)
check("B2 PO done/terkredit tidak menahan broadcast/pembeli",
      b._po_broadcast_blocking_pids() == set()
      and b._po_ahead_pids() == set(),
      repr((b._po_broadcast_blocking_pids(), b._po_ahead_pids())))

# ---- (b3) broadcast pagi tertahan PO 3 Hari saja (any-product),
# rotasi tidak maju; sesudah PO selesai broadcast boleh jalan ----
with open(b.MORNING_STATE_FILE, "w") as f:
    json.dump({"next_index": 5, "last_sent_date": "2026-12-18"}, f)
write_orders([po("B3-3D", qty=10, product="regular_3d",
                 tipe="urut", chat=5004)])
res = b.send_morning_broadcast(now=NOW)
state = json.load(open(b.MORNING_STATE_FILE))
check("B3 broadcast pagi tertahan PO otomatis produk apa pun",
      res is None and state.get("next_index") == 5
      and state.get("last_sent_date") == "2026-12-18",
      "res=%r state=%r" % (res, state))

print("PASS %d, FAIL %d" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
