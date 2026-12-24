"""Tes regresi perawatan pagi 24 Des 2026: skenario (c) saldo
reseller pas-pasan dan (d) domain terkunci kering di depan antrean.

Sudut baru run ini:
- (c) saldo pas persis untuk N PO: PO ke-N+1 tidak ikut terantre,
  modal PO sendiri tidak dihitung melawan dirinya, modal PO yang
  sudah diklaim tidak terhitung dua kali.
- (c) reservasi modal QRIS belum bayar yang kedaluwarsanya korup
  (milidetik / masa depan jauh) tidak boleh mengunci saldo selamanya.
- (c) modal_total / quantity korup raksasa di satu PO tidak boleh
  mengunci seluruh saldo reseller untuk semua pembeli.
- (d) PO domain kering di kepala + PO Otomatis di belakangnya:
  sapuan berulang 20x tidak mengantrekan PO kering, PO Otomatis
  terantre sekali, tawaran pindah Otomatis maks sekali.
- (d) cap domain n cukup untuk qty tidak memblokir; cap produk lain
  tidak memblokir; cap bertanggal masa depan dianggap tidak ada.
- (d) retest PO kedua tipe terkunci: sesudah gagal dan kembali
  antre, sapuan berulang dalam jeda 5 menit tidak mengklaim lagi
  (tidak menghantam supplier tiap putaran).

Mock-only: tanpa Telegram asli, tanpa getUpdates, tanpa order
supplier, tanpa bot kedua. Semua file data di-pin ke /tmp.
Run: python3 test_maintenance_dec24_morning.py
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

TMP = "/tmp/test_maintenance_dec24_morning"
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
BALANCE = [10000000]
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": BALANCE[0]}}}
b.refresh_balance_snapshot = lambda: None
b._check_wallet_reserve_warn = lambda: None
b.check_supplier_prices = lambda products=None: []
b._check_stock_anomaly = lambda products: None

PROD = {"id": "regular_1d", "name": "GSuite Regular 1 Hari",
        "price_per_account": 150, "stock": 612, "raw_stock": 612,
        "available": True, "min_quantity": 10}
b.get_products = lambda force=False: [dict(PROD)]
queued = []
b._queue_fulfill = lambda oid, src: queued.append(oid) or True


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


def write_ceiling(data):
    write(b.STOCK_CEILING_FILE, data)
    b._STOCK_CEILING_CACHE.update(at=0, data={})


def reset(orders, balance=10000000):
    write(b.ORDERS_FILE, orders)
    write_caps({})
    write_ceiling({})
    BALANCE[0] = balance
    queued.clear()
    sent.clear()


# ---- (c1) saldo pas persis 1 PO: modal sendiri tidak melawan diri
reset([po("C1-ONLY")], balance=1500)
b.po_regular_resume_once()
check("C1 saldo pas 1 PO tetap terantre", queued == ["C1-ONLY"],
      repr(queued))

# ---- (c2) saldo pas 2 dari 3 PO: PO ketiga tetap antre, tidak
# terantre melebihi saldo, admin dikabari sekali soal saldo ----
reset([po("C2-A", created=NOW - 3000), po("C2-B", created=NOW - 2000),
       po("C2-C", created=NOW - 1000)], balance=3000)
b.po_regular_resume_once()
check("C2 saldo pas 2 PO: hanya 2 terantre FIFO",
      queued == ["C2-A", "C2-B"], repr(queued))
_o = b.find_order(b.load_orders(), "C2-C")
check("C2 PO ketiga tetap preorder_waiting",
      _o.get("status") == "preorder_waiting", repr(_o.get("status")))
_admin = [t for cid, t in sent if cid == 999]
b.po_regular_resume_once()
_admin2 = [t for cid, t in sent if cid == 999]
check("C2 alert saldo admin tidak spam tiap sapuan",
      len(_admin2) <= len(_admin) + 0, repr((len(_admin), len(_admin2))))

# ---- (c3) committed modal: PO terklaim + PO antre dihitung sekali
# masing-masing; exclude diri sendiri bekerja ----
_orders = [po("C3-CLAIM", status="awaiting_admin"),
           po("C3-WAIT", created=NOW - 9000)]
check("C3 committed = 2 modal PO, bukan dobel",
      b.po_committed_modal(orders=_orders) == 3000,
      repr(b.po_committed_modal(orders=_orders)))
check("C3 exclude diri sendiri",
      b.po_committed_modal(exclude_order_id="C3-WAIT",
                           orders=_orders) == 1500,
      repr(b.po_committed_modal(exclude_order_id="C3-WAIT",
                                orders=_orders)))

# ---- (c4) reservasi QRIS belum bayar: kedaluwarsa wajar dihitung,
# kedaluwarsa lewat tidak, kedaluwarsa korup milidetik/masa depan
# jauh tidak mengunci saldo selamanya ----
def qris_order(oid, exp):
    o = po(oid, status="awaiting_karuhun", created=NOW - 600)
    o.update({"po_regular": False, "is_po": False, "auto_paid": False,
              "karuhun_expires_at_server": exp})
    return o


check("C4 reservasi QRIS aktif dihitung",
      b.po_committed_modal(orders=[qris_order("C4-A", NOW + 600)])
      == 1500)
check("C4 reservasi QRIS kedaluwarsa tidak dihitung",
      b.po_committed_modal(orders=[qris_order("C4-B", NOW - 3600)])
      == 0)
_old = qris_order("C4-C", (NOW + 600) * 1000)
_old["created_at"] = NOW - 7200
check("C4 reservasi QRIS lama exp milidetik tidak mengunci selamanya",
      b.po_committed_modal(orders=[_old]) == 0,
      repr(b.po_committed_modal(orders=[_old])))
_old = qris_order("C4-D", NOW + 365 * 86400)
_old["created_at"] = NOW - 7200
check("C4 reservasi QRIS lama exp masa depan jauh tidak mengunci",
      b.po_committed_modal(orders=[_old]) == 0,
      repr(b.po_committed_modal(orders=[_old])))
check("C4 reservasi QRIS baru exp korup tetap dicadangkan wajar",
      b.po_committed_modal(
          orders=[qris_order("C4-E", (NOW + 600) * 1000)]) == 1500)

# ---- (c5) modal_total / quantity korup raksasa satu PO tidak
# mengunci seluruh saldo ----
_o = po("C5-BIGMODAL")
_o["modal_total"] = 10 ** 12
_c = b.po_committed_modal(orders=[_o])
check("C5 modal_total raksasa korup dibatasi wajar",
      0 < _c <= 10 * 2000, repr(_c))
_o = po("C5-BIGQTY")
_o["quantity"] = 10 ** 9
_o["modal_total"] = 0
_c = b.po_committed_modal(orders=[_o])
check("C5 quantity raksasa korup dibatasi wajar",
      0 < _c <= 500 * 2000, repr(_c))

# ---- (d1) PO domain kering di kepala, PO Otomatis di belakang:
# 20 sapuan, PO kering tidak pernah terantre, Otomatis sekali,
# tawaran pindah maks sekali ke pembeli kering ----
reset([po("D1-DRY", domain="kutleas.com", created=NOW - 20000,
          chat=4001),
       po("D1-AUTO", created=NOW - 10000, chat=4002)])
write_caps({"regular_1d:kutleas.com": {"n": 0, "at": NOW - 60}})
for _ in range(20):
    b.po_regular_resume_once()
check("D1 PO Otomatis di belakang PO kering terantre sekali",
      queued == ["D1-AUTO"], repr(queued))
_o = b.find_order(b.load_orders(), "D1-DRY")
check("D1 PO kering tetap antre sesudah 20 sapuan",
      _o.get("status") == "preorder_waiting", repr(_o.get("status")))
_offers = [t for cid, t in sent if cid == 4001]
check("D1 tawaran pindah Otomatis maks sekali", len(_offers) <= 1,
      repr(len(_offers)))

# ---- (d2) cap n cukup / cap produk lain / cap masa depan ----
reset([po("D2-ENOUGH", domain="kutleas.com")])
write_caps({"regular_1d:kutleas.com": {"n": 10, "at": NOW - 60}})
b.po_regular_resume_once()
check("D2 cap n=10 untuk qty 10 tidak memblokir",
      queued == ["D2-ENOUGH"], repr(queued))

reset([po("D2-OTHER", domain="kutleas.com")])
write_caps({"regular_3d:kutleas.com": {"n": 0, "at": NOW - 60}})
b.po_regular_resume_once()
check("D2 cap produk lain tidak memblokir",
      queued == ["D2-OTHER"], repr(queued))

reset([po("D2-FUTURE", domain="kutleas.com")])
write_caps({"regular_1d:kutleas.com": {"n": 0, "at": NOW + 86400}})
b.po_regular_resume_once()
check("D2 cap masa depan dianggap tidak ada",
      queued == ["D2-FUTURE"], repr(queued))

# ---- (d3) retest kedua tipe terkunci: klaim sekali, gagal kembali
# antre, sapuan berulang dalam jeda tidak mengklaim lagi ----
reset([po("D3-RETEST")])
write_ceiling({
    "regular_1d:urut": {"n": 0, "at": NOW - 3600, "base": 100},
    "regular_1d:acak": {"n": 0, "at": NOW - 3600, "base": 100},
})
b.po_regular_resume_once()
check("D3 retest terantre sekali saat katalog naik dari base",
      queued == ["D3-RETEST"], repr(queued))
_o = b.find_order(b.load_orders(), "D3-RETEST")
check("D3 po_retest_at tercatat saat klaim",
      bool(_o.get("po_retest_at")), repr(_o.get("po_retest_at")))
# Fulfill gagal stok: kembali antre seperti jalur _po_back_to_waiting.
_orders = b.load_orders()
for _x in _orders:
    if _x.get("order_id") == "D3-RETEST":
        _x["status"] = "preorder_waiting"
        _x["po_retest"] = False
write(b.ORDERS_FILE, _orders)
queued.clear()
for _ in range(10):
    b.po_regular_resume_once()
check("D3 sapuan berulang dalam jeda retest tidak mengklaim lagi",
      queued == [], repr(queued))

print("PASS %d, FAIL %d" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
