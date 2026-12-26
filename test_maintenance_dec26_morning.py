"""Tes regresi perawatan pagi 26 Des 2026: skenario (a) restock besar
hilang semenit dengan antrean Pre-Order panjang, dan (b) pembeli baru /
broadcast tidak menyalip antrean PO berbayar.

Sudut baru run ini (beda dari 26 Des 00:00 i/j):
- (a) campuran live pagi ini: 5 PO domain spesifik kering + 6 PO
  Otomatis (110 akun), restock katalog 150: semua PO Otomatis harus
  terantre dalam SATU putaran sapuan, domain kering dilewati.
- (a) satu kandidat PO melempar exception di tengah sapuan (peringatan
  domain kering gagal kirim): kandidat sesudahnya tetap harus terantre
  putaran yang sama, restock tidak menunggu putaran berikutnya.
- (a) saldo pas sebagian: PO belakang tidak mencuri modal PO depan.
- (b) PO yang sudah diklaim sapuan (awaiting_admin/placing_order)
  tetap menahan order baru dan broadcast pagi/ready.
- (b) job broadcast "preorder-done" yang sudah terantre tapi antrean
  PO terbentuk lagi sebelum worker jalan: kabar "order langsung"
  tidak boleh terkirim menyalip PO baru, dan pantauan satu kali itu
  harus dipasang lagi (bukan hangus), kecuali job sudah terkirim
  sebagian (lanjutkan, jangan kirim ulang ke yang sudah dapat).

Mock-only: tanpa Telegram asli, tanpa getUpdates, tanpa order
supplier, tanpa bot kedua. Semua file data di-pin ke /tmp.
Run: python3 test_maintenance_dec26_morning.py
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

TMP = "/tmp/test_maintenance_dec26_morning"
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


sent = []
send_raises_for = set()


def fake_send(cid, text, **kw):
    if cid in send_raises_for:
        raise RuntimeError("telegram putus sesaat")
    sent.append((cid, text))
    return {"ok": True, "result": {"message_id": len(sent)}}


b.send_message = fake_send
b.send_document = lambda *a, **kw: {"ok": True, "result": {}}
b.delete_message = lambda *a, **kw: {"ok": True}
b.edit_message = lambda *a, **kw: {"ok": True}
queued = []
b._queue_fulfill = lambda oid, src: queued.append((oid, src)) or True
b.mm_create_order = lambda *a, **kw: {
    "ok": False, "json": {"error": {"code": "out_of_stock",
                                    "message": "stok habis"}}}
BALANCE = [1000000]
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": BALANCE[0]}}}
b.maybe_notify_loyalty_tier_up = lambda order: None
b._check_wallet_reserve_warn = lambda: None
b.check_supplier_prices = lambda products=None: []
time.sleep = lambda s: None

PROD1 = {"id": "regular_1d", "name": "GSuite Regular 1 Hari",
         "stock": 150, "raw_stock": 150, "price_per_account": 150,
         "available": True, "min_quantity": 10}
CATALOG = [dict(PROD1)]
b.get_products = lambda force=False: [dict(p) for p in CATALOG]


def po(oid, created, qty=10, domain="otomatis", tipe="otomatis",
       status="preorder_waiting", buyer=111):
    return {"order_id": oid, "buyer_chat_id": buyer,
            "product": "regular_1d", "quantity": qty, "tipe": tipe,
            "tipe_selected": tipe, "domain": domain, "status": status,
            "po_regular": True, "is_po": True, "auto_paid": True,
            "paid_source": "karuhun", "manual_total": qty * 240,
            "modal_total": qty * 150, "created_at": created}


def reset(orders, balance=1000000, caps=None, catalog=None):
    CATALOG[:] = [dict(p) for p in (catalog or [PROD1])]
    BALANCE[0] = balance
    write(b.ORDERS_FILE, orders)
    write(b.USERS_FILE, {"111": {"username": "buyer1"}})
    write(b.STATES_FILE, {})
    write(b.PAUSED_FILE, {})
    write(b.STOCK_CEILING_FILE, {})
    b._STOCK_CEILING_CACHE.update(at=0, data={})
    write(b.DOMAIN_CAP_FILE, caps or {})
    b._DOMAIN_CAP_CACHE.update(at=0, data={})
    write(b.BROADCAST_QUEUE_FILE, [])
    sent.clear()
    queued.clear()
    send_raises_for.clear()


# ---- A1 campuran live: 5 domain kering + 6 otomatis, restock 150 ----
_orders = []
_caps = {}
for _i, _dom in enumerate(["kutleas.com", "priceinuk.com",
                           "cirlangka.com", "xabree.com",
                           "bajiladeh.com"]):
    _orders.append(po("GSB-PO-DOM%d" % _i, NOW - 10000 + _i * 100,
                      domain=_dom, buyer=200 + _i))
    _caps["regular_1d:" + _dom] = {"n": 0, "at": NOW - 3600}
_orders.append(po("GSB-PO-AUTO-BIG", NOW - 9000, qty=50, buyer=300))
for _i in range(5):
    _orders.append(po("GSB-PO-AUTO%d" % _i, NOW - 8000 + _i * 100,
                      buyer=310 + _i))
reset(_orders, balance=173450, caps=_caps)
b.po_regular_resume_once()
_qids = [q[0] for q in queued]
check("A1 semua 6 PO Otomatis terantre satu putaran, domain kering dilewati",
      _qids == ["GSB-PO-AUTO-BIG"] + ["GSB-PO-AUTO%d" % i
                                      for i in range(5)],
      repr(_qids))
_after = {o["order_id"]: o for o in b.load_orders()}
check("A1 PO domain kering tetap menunggu, tidak ikut terantre",
      all(_after["GSB-PO-DOM%d" % i]["status"] == "preorder_waiting"
          for i in range(5)),
      repr([_after["GSB-PO-DOM%d" % i]["status"] for i in range(5)]))

# ---- A2 exception satu kandidat tidak menghentikan sapuan ----
_orders = [po("GSB-PO-DRY", NOW - 9000, domain="kutleas.com",
              buyer=401),
           po("GSB-PO-AUTO-A", NOW - 8000, buyer=402),
           po("GSB-PO-AUTO-B", NOW - 7000, buyer=403)]
reset(_orders, caps={"regular_1d:kutleas.com": {"n": 0, "at": NOW - 60}})
send_raises_for.add(401)  # peringatan domain kering gagal kirim
_err = None
try:
    b.po_regular_resume_once()
except Exception as e:  # noqa: BLE001
    _err = e
check("A2 exception peringatan domain tidak menghentikan sapuan",
      _err is None
      and [q[0] for q in queued] == ["GSB-PO-AUTO-A", "GSB-PO-AUTO-B"],
      repr((_err, queued)))

# ---- A3 saldo pas sebagian: belakang tidak mencuri modal depan ----
_orders = [po("GSB-PO-BIG", NOW - 9000, qty=50, buyer=501),
           po("GSB-PO-SMALL", NOW - 8000, qty=10, buyer=502)]
reset(_orders, balance=6000)  # modal BIG 7500, SMALL 1500
b.po_regular_resume_once()
check("A3 saldo kurang untuk PO depan: PO belakang tidak menyalip modal",
      queued == [], repr(queued))
reset([po("GSB-PO-1", NOW - 9000, buyer=503),
       po("GSB-PO-2", NOW - 8000, buyer=504),
       po("GSB-PO-3", NOW - 7000, buyer=505)], balance=3000)
b.po_regular_resume_once()
check("A3 saldo cukup 2 dari 3 PO: dua terdepan terantre FIFO",
      [q[0] for q in queued] == ["GSB-PO-1", "GSB-PO-2"], repr(queued))

# ---- B1 PO terklaim sapuan tetap menahan pembeli baru + broadcast ----
for _st in ("awaiting_admin", "placing_order"):
    reset([po("GSB-PO-CLAIMED", NOW - 9000, status=_st)])
    check("B1 PO %s tetap menahan anti-nyalip + broadcast" % _st,
          "regular_1d" in b._po_ahead_pids()
          and "regular_1d" in b._po_broadcast_blocking_pids())
    write(b.MORNING_STATE_FILE,
          {"next_index": 0, "last_sent_date": "2000-01-01"})
    _res = b.send_morning_broadcast(now=NOW)
    check("B1 broadcast pagi tertahan PO %s" % _st,
          _res is None and not sent, repr((_res, sent)))

# ---- B2 job preorder-done terantre, PO terbentuk lagi sebelum jalan --
reset([po("GSB-PO-NEW", NOW - 60, buyer=601)])
write(b.PREORDER_DONE_BROADCAST_STATE_FILE,
      {"armed": False, "sent": True, "sent_at": NOW - 300})
_job = {"id": "BC-TEST1", "label": "preorder-done",
        "kind": "preorder-done",
        "payload": {"text": b.PREORDER_DONE_BROADCAST_TEXT,
                    "en_text": b.PREORDER_DONE_BROADCAST_TEXT_EN},
        "dedupe_key": "preorder-done", "status": "queued",
        "created_at": NOW - 120, "attempts": 0, "sent_to": []}
write(b.BROADCAST_QUEUE_FILE, [_job])
_broadcasts = []
_real_broadcast_message = b.broadcast_message
b.broadcast_message = lambda *a, **kw: _broadcasts.append(a) or (1, 0)
try:
    b._run_broadcast_job("BC-TEST1")
finally:
    b.broadcast_message = _real_broadcast_message
check("B2 kabar preorder-selesai tidak terkirim saat PO baru antre",
      _broadcasts == [], repr(_broadcasts))
check("B2 pantauan preorder-selesai dipasang lagi, job dibuang",
      b._preorder_done_broadcast_armed()
      and b._load_broadcast_queue() == [],
      repr((b._preorder_done_broadcast_armed(),
            b._load_broadcast_queue())))

# B2b job sudah terkirim sebagian: lanjutkan, jangan pasang ulang
reset([po("GSB-PO-NEW2", NOW - 60, buyer=602)])
write(b.PREORDER_DONE_BROADCAST_STATE_FILE,
      {"armed": False, "sent": True, "sent_at": NOW - 300})
_job2 = dict(_job, id="BC-TEST2", sent_to=["111"])
write(b.BROADCAST_QUEUE_FILE, [_job2])
_broadcasts.clear()
b.broadcast_message = lambda *a, **kw: _broadcasts.append(a) or (1, 0)
try:
    b._run_broadcast_job("BC-TEST2")
finally:
    b.broadcast_message = _real_broadcast_message
check("B2 job preorder-done terkirim sebagian tetap dilanjutkan",
      len(_broadcasts) == 1
      and not b._preorder_done_broadcast_armed(),
      repr((_broadcasts, b._preorder_done_broadcast_armed())))

# B2c job preorder-done basi >1 jam tanpa PO: jangan kirim kabar basi,
# pantauan dipasang lagi supaya kabar benar bisa terkirim nanti
reset([])
write(b.PREORDER_DONE_BROADCAST_STATE_FILE,
      {"armed": False, "sent": True, "sent_at": NOW - 7200})
_job3 = dict(_job, id="BC-TEST3", created_at=NOW - 7200)
write(b.BROADCAST_QUEUE_FILE, [_job3])
_broadcasts.clear()
b.broadcast_message = lambda *a, **kw: _broadcasts.append(a) or (1, 0)
try:
    b._run_broadcast_job("BC-TEST3")
finally:
    b.broadcast_message = _real_broadcast_message
check("B2 job preorder-done basi tidak terkirim, pantauan dipasang lagi",
      _broadcasts == [] and b._preorder_done_broadcast_armed()
      and b._load_broadcast_queue() == [],
      repr((_broadcasts, b._preorder_done_broadcast_armed())))

print("%d passed, %d failed" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
