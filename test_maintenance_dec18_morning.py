"""Tes regresi perawatan pagi 18 Des 2026: skenario (c) saldo
reseller pas-pasan (modal PO tidak terhitung dua kali, order tidak
menghitung modalnya sendiri, kunci cadangan dompet berlaku di SEMUA
jalur bayar non-dompet termasuk QRIS Manual/crypto yang dormant) dan
(d) domain terkunci kering di depan antrean tidak memblokir PO
otomatis di belakangnya dan tidak menghantam supplier tiap sapuan.

Mock-only: tanpa Telegram asli, tanpa getUpdates, tanpa order
supplier, tanpa bot kedua. Semua file data di-pin ke /tmp.
Run: python3 test_maintenance_dec18_morning.py
"""
import copy
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

TMP = "/tmp/test_maintenance_dec18_morning"
os.makedirs(TMP, exist_ok=True)
for _name in list(vars(b)):
    if _name.endswith("_FILE") and isinstance(getattr(b, _name), str):
        setattr(b, _name, os.path.join(TMP, _name.lower() + ".json"))
        if os.path.exists(getattr(b, _name)):
            os.remove(getattr(b, _name))
b.WALLET_RESERVE_LOCK_FLAG = os.path.join(TMP, "wallet_reserve_lock.flag")
if os.path.exists(b.WALLET_RESERVE_LOCK_FLAG):
    os.remove(b.WALLET_RESERVE_LOCK_FLAG)
b.ADMIN_CHAT_ID = 999
NOW = int(time.time())
PASS, FAIL = [], []
LIMIT = "kamu melebihi batas pembelian, tolong kurangi jumlah orderan, ya"
CHAT = 111222333


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print("%s %s %s" % ("PASS" if cond else "FAIL", name,
                        "" if cond else extra))


sent = []
b.send_message = lambda cid, text, **kw: sent.append((cid, text)) or {
    "ok": True, "result": {"message_id": len(sent)}}
b.delete_message = lambda *a, **kw: {"ok": True}
b.send_photo = lambda *a, **kw: {"ok": True, "result": {"message_id": 1}}
_ORIG_PO_COMMITTED = b.po_committed_modal
_ORIG_SAVE_ORDERS = b.save_orders
_ORIG_SAVE_ONE = b.save_one_order


def write_orders(orders):
    with open(b.ORDERS_FILE, "w") as f:
        json.dump(orders, f)


def order(oid, qty=10, created=NOW - 10000, status="preorder_waiting",
          tipe="otomatis", domain="otomatis", **kw):
    o = {"order_id": oid, "buyer_chat_id": CHAT,
         "buyer_username": "u" + oid, "product": "regular_1d",
         "product_name": "GSuite Regular 1 Hari", "quantity": qty,
         "modal_total": 150 * qty, "status": status,
         "po_regular": True, "is_po": True, "domain": domain,
         "tipe": tipe, "tipe_selected": tipe,
         "created_at": created, "auto_paid": True,
         "paid_source": "karuhun", "manual_total": 240 * qty,
         "pay_total": 240 * qty}
    o.update(kw)
    return o


# ---- (c1) modal PO: order sendiri tidak dihitung, PO sesudah order
# tidak mengalahkan order, QRIS belum bayar yang kedaluwarsa tidak
# lagi memesan modal ----
mine = order("MINE", qty=10, created=NOW - 5000)
older_po = order("OLDER", qty=10, created=NOW - 9000)
newer_po = order("NEWER", qty=20, created=NOW - 1000)
qris_live = order("QRISLIVE", qty=10, created=NOW - 8000,
                  status="awaiting_karuhun", po_regular=False,
                  karuhun_expires_at_server=NOW + 600)
qris_dead = order("QRISDEAD", qty=50, created=NOW - 8000,
                  status="awaiting_karuhun", po_regular=False,
                  karuhun_expires_at_server=NOW - 10000)
all_orders = [mine, older_po, newer_po, qris_live, qris_dead]
check("C1 modal terkomitmen total tanpa dobel (1500+1500+3000+1500)",
      b.po_committed_modal(orders=all_orders) == 7500,
      repr(b.po_committed_modal(orders=all_orders)))
check("C1 order tidak menghitung modalnya sendiri",
      b.po_committed_modal(exclude_order_id="MINE",
                           orders=all_orders) == 6000,
      repr(b.po_committed_modal(exclude_order_id="MINE",
                                orders=all_orders)))
check("C1 hanya PO/QRIS yang lebih dulu dari order yang mengalahkan",
      b.po_committed_modal(exclude_order_id="MINE",
                           before_created_at=mine["created_at"],
                           orders=all_orders) == 3000,
      repr(b.po_committed_modal(exclude_order_id="MINE",
                                before_created_at=mine["created_at"],
                                orders=all_orders)))

# ---- (c2) kunci cadangan dompet: QRIS Manual (dormant) dan crypto
# tidak boleh jadi celah memakai cadangan dompet ----
# Dompet dua pengguna 1350 -> cadangan modal 1890 + buffer 1500 = 3390.
b._save_json(b.USER_BALANCES_FILE,
             {"users": {str(CHAT): {"balance": 1350},
                        "444555666": {"balance": 1350}},
              "debits": {}, "credited_txids": [], "credits": {}})
open(b.WALLET_RESERVE_LOCK_FLAG, "w").write("lock\n")
check("C2 kunci cadangan aktif 3390",
      b._wallet_reserve_lock_modal() == 3390,
      repr(b._wallet_reserve_lock_modal()))
# Saldo live 5000, PO terkomitmen (selain order ini) 1500, kunci 3390
# -> bebas 110 < modal order 1500. Semua jalur non-dompet wajib tolak.
b.po_committed_modal = lambda **kw: 1500
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": 5000}}}
prod = {"id": "regular_1d", "name": "GSuite Regular 1 Hari",
        "price_per_account": 150, "stock": 1000, "raw_stock": 1000,
        "available": True, "pre_order": False}
b.get_products = lambda force=False: [dict(prod)]

for label, is_po in (("non-PO", False), ("PO", True)):
    sent.clear()
    o = order("STATIC-" + label, status="awaiting_payment_choice",
              is_po=is_po, po_regular=is_po)
    orders = [o]
    b.save_orders = lambda oo: None
    b.save_one_order = lambda oo: None
    b.show_static_qris(CHAT, o, orders)
    check("C2 QRIS Manual %s diblokir kunci cadangan" % label,
          o["status"] == "awaiting_payment_choice"
          and any(t == LIMIT for _, t in sent),
          repr((o["status"], sent)))

for label, is_po in (("non-PO", False), ("PO", True)):
    sent.clear()
    o = order("CRYPTO-" + label, status="awaiting_payment_choice",
              is_po=is_po, po_regular=is_po)
    result = b._crypto_stock_gate(CHAT, o, [o])
    check("C2 crypto %s diblokir kunci cadangan" % label,
          result is False and o["status"] == "awaiting_payment_choice"
          and any(t == LIMIT for _, t in sent),
          repr((result, o["status"], sent)))

# Saldo cukup di atas cadangan: gerbang kunci lolos (jalur lanjut ke
# gerbang stok lama, bukan ditolak pesan batas).
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": 10000}}}
sent.clear()
o = order("CRYPTO-OK", status="awaiting_payment_choice",
          is_po=False, po_regular=False)
result = b._crypto_stock_gate(CHAT, o, [o])
check("C2 crypto lolos kalau saldo bebas cukup",
      result is True and not any(t == LIMIT for _, t in sent),
      repr((result, sent)))

# Flag lepas: gerbang kunci tidak jalan sama sekali.
os.remove(b.WALLET_RESERVE_LOCK_FLAG)
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": 5000}}}
sent.clear()
o = order("CRYPTO-OFF", status="awaiting_payment_choice",
          is_po=True, po_regular=True)
result = b._crypto_stock_gate(CHAT, o, [o])
check("C2 flag lepas crypto PO jalan seperti biasa",
      result is True and not any(t == LIMIT for _, t in sent),
      repr((result, sent)))

# ---- (d) PO domain kering di depan: PO otomatis di belakang tetap
# terantre, PO kering tidak dibuatkan order supplier, sapuan ulang
# tidak menghantam supplier ----
b.po_committed_modal = _ORIG_PO_COMMITTED
b.save_orders = _ORIG_SAVE_ORDERS
b.save_one_order = _ORIG_SAVE_ONE
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": 10000000}}}
b._STOCK_CEILING_CACHE.update({"at": 0, "data": {}})
b._DOMAIN_CAP_CACHE.update({"at": 0, "data": {}})
with open(b.STOCK_CEILING_FILE, "w") as f:
    json.dump({}, f)
with open(b.DOMAIN_CAP_FILE, "w") as f:
    json.dump({"regular_1d:kutleas.com": {"n": 2, "at": NOW - 60}}, f)
dry = order("DRY", qty=10, created=NOW - 20000, domain="kutleas.com",
            tipe="urut", domain_offer_at=NOW - 60,
            domain_offer_auto_ready=True)
auto = order("AUTO", qty=10, created=NOW - 10000)
write_orders([dry, auto])
queued = []
create_calls = []
b._queue_fulfill = lambda oid, src: queued.append(oid) or True
b.mm_create_order = lambda *a, **kw: create_calls.append(a) or {"ok": False}
b.get_products = lambda force=False: [dict(prod, stock=1754,
                                           raw_stock=1754)]
sent.clear()
b.po_regular_resume_once()
check("D1 PO otomatis di belakang domain kering terantre",
      queued == ["AUTO"], repr(queued))
check("D1 PO domain kering tidak diantrekan/dibuatkan order",
      create_calls == []
      and b.find_order(b.load_orders(), "DRY")["status"]
      == "preorder_waiting",
      repr(create_calls))
check("D1 peringatan domain tidak spam (baru 1 menit lalu)",
      not any("kutleas" in t for _, t in sent), repr(sent))
queued.clear()
b.po_regular_resume_once()
b.po_regular_resume_once()
check("D2 sapuan ulang tidak menghantam supplier untuk domain kering",
      create_calls == [] and queued == [],
      repr((create_calls, queued)))

print("PASS %d, FAIL %d" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
