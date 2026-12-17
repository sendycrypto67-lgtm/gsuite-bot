"""Tes regresi perawatan tengah malam 18 Des 2026: skenario
(a) restock besar hilang semenit dengan antrean PO panjang, dan
(b) pembeli baru/broadcast ready/broadcast pagi/kabar daftar tunggu
tidak menyalip antrean PO berbayar termasuk yang sudah diklaim
sapuan. Giveaway dikecualikan: sejak 16 Des 2026 malam Sendy
memerintahkan hadiah giveaway didahulukan dari antrean PO.

Mock-only: tanpa Telegram asli, tanpa getUpdates, tanpa order
supplier, tanpa bot kedua. Semua file data di-pin ke /tmp.
Run: python3 test_maintenance_dec18_midnight.py
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

TMP = "/tmp/test_maintenance_dec18_midnight"
os.makedirs(TMP, exist_ok=True)
for _name in ("ORDERS_FILE", "USERS_FILE", "STATES_FILE",
              "USER_BALANCES_FILE", "STOCK_CEILING_FILE",
              "DOMAIN_CAP_FILE", "MORNING_STATE_FILE",
              "STOCK_WATCHLIST_FILE", "RESTOCK_BROADCAST_STATE_FILE",
              "BROADCAST_QUEUE_FILE", "BROADCAST_PENDING_FILE",
              "PAUSED_FILE", "PREFS_FILE"):
    if hasattr(b, _name):
        setattr(b, _name, os.path.join(TMP, _name.lower() + ".json"))
if hasattr(b, "PRICE_TIER_FILE"):
    b.PRICE_TIER_FILE = os.path.join(TMP, "price_tier.json")
b.ADMIN_CHAT_ID = 999
NOW = int(time.time())
PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print("%s %s %s" % ("PASS" if cond else "FAIL", name,
                        "" if cond else extra))


def write_orders(orders):
    with open(b.ORDERS_FILE, "w") as f:
        json.dump(orders, f)


def po(oid, qty=50, created=NOW - 10000, status="preorder_waiting",
       tipe="otomatis", domain="otomatis"):
    return {"order_id": oid, "buyer_chat_id": 1000 + len(oid),
            "buyer_username": "u" + oid, "product": "regular_1d",
            "product_name": "GSuite Regular 1 Hari", "quantity": qty,
            "modal_total": 150 * qty, "status": status,
            "po_regular": True, "is_po": True, "domain": domain,
            "tipe": tipe, "tipe_selected": tipe,
            "created_at": created, "auto_paid": True,
            "paid_source": "karuhun"}


sent = []
b.send_message = lambda cid, text, **kw: sent.append((cid, text)) or {"ok": True}
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": 10000000}}}


def reset_caches():
    b._STOCK_CEILING_CACHE.update({"at": 0, "data": {}})
    b._DOMAIN_CAP_CACHE.update({"at": 0, "data": {}})


def run_sweep(orders, ceilings, catalog):
    reset_caches()
    write_orders(orders)
    with open(b.STOCK_CEILING_FILE, "w") as f:
        json.dump(ceilings, f)
    with open(b.DOMAIN_CAP_FILE, "w") as f:
        json.dump({}, f)
    prod = {"id": "regular_1d", "name": "GSuite Regular 1 Hari",
            "price_per_account": 150, "stock": catalog,
            "raw_stock": catalog, "available": True}
    b.get_products = lambda force=False: [dict(prod)]
    queued = []

    def fake_q(oid, source):
        o = b.find_order(b.load_orders(), oid)
        queued.append((oid, o.get("tipe")))
        return True

    b._queue_fulfill = fake_q
    b.po_regular_resume_once()
    return queued


# ---- (a1) restock 600 terbagi urut 300 + acak 300 (batas belajar
# membuktikan keduanya), 12 PO x 50: SEMUA harus terantre dalam
# satu putaran, bukan hanya sisi urut ----
orders = [po("PO%02d" % i, created=NOW - 10000 + i) for i in range(12)]
ceil = {"regular_1d:urut": {"n": 300, "at": NOW - 60, "base": 600},
        "regular_1d:acak": {"n": 300, "at": NOW - 60, "base": 600}}
queued = run_sweep(orders, ceil, 600)
check("A1 restock terbagi dua tipe: 12/12 PO terantre satu putaran",
      len(queued) == 12, "queued=%r" % (queued,))
check("A1 kedua tipe dipakai (urut dan acak)",
      {t for _, t in queued} == {"urut", "acak"},
      "queued=%r" % (queued,))

# ---- (a2) tanpa batas belajar, katalog 600: total terantre tidak
# boleh melebihi katalog (jangan antrekan 600 urut + 600 acak) ----
orders = [po("PX%02d" % i, created=NOW - 10000 + i) for i in range(16)]
queued = run_sweep(orders, {}, 600)
check("A2 tanpa batas: total terantre <= katalog 600 (12 PO x 50)",
      len(queued) == 12, "queued=%r" % (queued,))

# ---- (a3) PO yang sudah diklaim sapuan (awaiting_admin urut 300)
# mengurangi sisi urut saja, PO berikutnya pindah ke acak ----
orders = [po("CLAIMED", qty=300, created=NOW - 20000,
             status="awaiting_admin", tipe="urut")]
orders += [po("PY%02d" % i, created=NOW - 10000 + i) for i in range(6)]
queued = run_sweep(orders, ceil, 600)
check("A3 klaim urut 300: 6 PO berikutnya terantre lewat acak",
      len(queued) == 6 and all(t == "acak" for _, t in queued),
      "queued=%r" % (queued,))

# ---- (b1) PO sudah diklaim sapuan tetap menahan broadcast ----
for st in ("preorder_waiting", "awaiting_admin", "placing_order"):
    write_orders([po("B1", status=st)])
    check("B1 PO %s menahan broadcast ready/pagi" % st,
          b._po_broadcast_blocking_pids() == {"regular_1d"})
    check("B1 PO %s menahan pembeli baru (po_ahead)" % st,
          b._po_ahead_pids() == {"regular_1d"})

# ---- (b2) PO domain kering tidak menahan broadcast, tapi PO
# otomatis di belakangnya tetap menahan ----
dry = po("B2DRY", qty=10, domain="kutleas.com")
reset_caches()
with open(b.DOMAIN_CAP_FILE, "w") as f:
    json.dump({"regular_1d:kutleas.com": {"n": 2, "at": NOW - 60}}, f)
write_orders([dry])
check("B2 PO domain kering saja: broadcast tidak tertahan",
      b._po_broadcast_blocking_pids() == set(),
      repr(b._po_broadcast_blocking_pids()))
write_orders([dry, po("B2AUTO", qty=10, created=NOW - 9000)])
check("B2 PO otomatis di belakang domain kering tetap menahan",
      b._po_broadcast_blocking_pids() == {"regular_1d"})

# ---- (b3) broadcast pagi tertahan selama PO otomatis menunggu,
# rotasi tidak maju ----
with open(b.MORNING_STATE_FILE, "w") as f:
    json.dump({"next_index": 3, "last_sent_date": "2026-12-17"}, f)
write_orders([po("B3", status="awaiting_admin")])
res = b.send_morning_broadcast(now=NOW)
state = json.load(open(b.MORNING_STATE_FILE))
check("B3 broadcast pagi tertahan antrean PO, rotasi tidak maju",
      res is None and state.get("next_index") == 3
      and state.get("last_sent_date") == "2026-12-17",
      "res=%r state=%r" % (res, state))

print("PASS %d, FAIL %d" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
