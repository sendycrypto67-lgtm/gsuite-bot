"""Tes regresi perawatan tengah malam 20 Des 2026: skenario (c) saldo
reseller pas-pasan sudut baru (pelepasan sebagian kunci cadangan
dompet yang baru ada 19 Des 2026, batas persis saldo bebas, dan data
korup satu order/saldo tidak boleh meng-nol-kan seluruh cadangan)
dan (d) domain terkunci kering sudut baru (batas persis cap, cap basi
>12 jam, dan cadangan modal PO kering tetap dilindungi saat saldo
pas-pasan untuk PO otomatis di belakangnya).

Mock-only: tanpa Telegram asli, tanpa getUpdates, tanpa order
supplier, tanpa bot kedua. Semua file data di-pin ke /tmp.
Run: python3 test_maintenance_dec20_midnight.py
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

TMP = "/tmp/test_maintenance_dec20_midnight"
os.makedirs(TMP, exist_ok=True)
for _name in list(vars(b)):
    if _name.endswith("_FILE") and isinstance(getattr(b, _name), str):
        setattr(b, _name, os.path.join(TMP, _name.lower() + ".json"))
        for _suffix in ("", ".bak"):
            if os.path.exists(getattr(b, _name) + _suffix):
                os.remove(getattr(b, _name) + _suffix)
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


def set_balances(users):
    b._save_json(b.USER_BALANCES_FILE,
                 {"users": users, "debits": {},
                  "credited_txids": [], "credits": {}})


# ---- (c1) pelepasan sebagian kunci cadangan (19 Des 2026) ----
# Dompet dua pengguna 1350 -> cadangan modal 1890 + buffer 1500 = 3390.
set_balances({str(CHAT): {"balance": 1350},
              "444555666": {"balance": 1350}})
for content, want, label in (
        ("lock\n", 3390, "isi bukan angka = kunci penuh"),
        ("1000", 2390, "lepas sebagian 1000"),
        (" 500\n", 2890, "lepas sebagian dengan spasi"),
        ("999999", 1500, "lepas raksasa berhenti di buffer giveaway"),
        ("-500", 3390, "lepas negatif diabaikan"),
        ("", 3390, "isi kosong = kunci penuh")):
    with open(b.WALLET_RESERVE_LOCK_FLAG, "w") as f:
        f.write(content)
    check("C1 %s -> %d" % (label, want),
          b._wallet_reserve_lock_modal() == want,
          repr(b._wallet_reserve_lock_modal()))

# ---- (c2) batas persis: saldo bebas == modal lolos, kurang Rp1 tolak;
# modal_total hilang jatuh ke qty x modal katalog ----
with open(b.WALLET_RESERVE_LOCK_FLAG, "w") as f:
    f.write("lock\n")
write_orders([order("DONE0", status="done", po_regular=False)])
o = order("BOUND", status="awaiting_payment_choice", po_regular=False)
b.mm_get_account = lambda: {"ok": True, "json": {"data": {
    "balance": 3390 + 1500}}}
sent.clear()
check("C2 saldo bebas persis modal lolos",
      b._wallet_reserve_lock_blocked(CHAT, o) is False
      and not any(t == LIMIT for _, t in sent), repr(sent))
b.mm_get_account = lambda: {"ok": True, "json": {"data": {
    "balance": 3390 + 1499}}}
sent.clear()
check("C2 saldo bebas kurang Rp1 ditolak pesan batas",
      b._wallet_reserve_lock_blocked(CHAT, o) is True
      and any(t == LIMIT for _, t in sent), repr(sent))
o2 = order("NOMODAL", status="awaiting_payment_choice",
           po_regular=False, modal_total=None)
b.mm_get_account = lambda: {"ok": True, "json": {"data": {
    "balance": 3390 + 1499}}}
sent.clear()
check("C2 modal_total hilang tetap dihitung qty x modal",
      b._wallet_reserve_lock_blocked(CHAT, o2) is True, repr(sent))
b.mm_get_account = lambda: {"ok": False}
sent.clear()
check("C2 saldo live tidak terbaca = fail-closed",
      b._wallet_reserve_lock_blocked(CHAT, o) is True, repr(sent))
os.remove(b.WALLET_RESERVE_LOCK_FLAG)

# ---- (c3) data korup tidak meng-nol-kan cadangan ----
bad = order("BAD", created=NOW - 9000, modal_total="abc")
nomodal = order("NOMODALPO", created=NOW - 8000, modal_total=None)
good = order("GOOD", created=NOW - 7000)
check("C3 modal_total korup jatuh ke qty x modal, cadangan utuh",
      b.po_committed_modal(orders=[bad, good]) == 3000,
      repr(b.po_committed_modal(orders=[bad, good])))
check("C3 PO modal_total hilang dicadangkan qty x modal katalog",
      b.po_committed_modal(orders=[nomodal, good]) == 3000,
      repr(b.po_committed_modal(orders=[nomodal, good])))
set_balances({str(CHAT): {"balance": 1350},
              "111": {"balance": "abc"},
              "222": 5000,
              "333": {"balance": None},
              "444": {"balance": "1350"}})
with open(b.WALLET_RESERVE_LOCK_FLAG, "w") as f:
    f.write("lock\n")
try:
    lock_modal = b._wallet_reserve_lock_modal()
    lock_err = ""
except Exception as e:  # noqa: BLE001
    lock_modal, lock_err = None, repr(e)
# Yang terbaca: 1350 + 5000 (angka polos, dihitung fail-safe supaya
# cadangan tidak kurang) + 1350 (string angka); "abc"/None diabaikan.
# Cadangan modal 945 + 3500 + 945 = 5390, + buffer 1500 = 6890.
check("C3 saldo korup tidak crash, saldo terbaca tetap dikunci",
      lock_modal == 6890, repr((lock_modal, lock_err)))
write_orders([order("DONE0", status="done", po_regular=False)])
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": 100000}}}
try:
    summary = b.wallet_reserve_summary()
    sum_err = ""
except Exception as e:  # noqa: BLE001
    summary, sum_err = {}, repr(e)
check("C3 ringkasan cadangan tidak crash karena saldo korup",
      summary.get("total") == 7700 and summary.get("required") == 5390,
      repr((summary, sum_err)))
os.remove(b.WALLET_RESERVE_LOCK_FLAG)
set_balances({})

# ---- (d1) batas persis domain cap + cap basi ----
b._STOCK_CEILING_CACHE.update({"at": 0, "data": {}})
b._DOMAIN_CAP_CACHE.update({"at": 0, "data": {}})
with open(b.STOCK_CEILING_FILE, "w") as f:
    json.dump({}, f)
with open(b.DOMAIN_CAP_FILE, "w") as f:
    json.dump({"regular_1d:kutleas.com": {"n": 5, "at": NOW - 60},
               "regular_1d:galrut.com": {"n": 5,
                                         "at": NOW - 12 * 3600 - 60}},
              f)
check("D1 qty persis cap tidak diblokir",
      b._domain_cap_blocks("regular_1d", "kutleas.com", 5) is False)
check("D1 qty cap+1 diblokir",
      b._domain_cap_blocks("regular_1d", "kutleas.com", 6) is True)
check("D1 domain huruf besar tetap kena cap",
      b._domain_cap_blocks("regular_1d", "KUTLEAS.COM", 6) is True)
check("D1 produk lain domain sama tidak ikut diblokir",
      b._domain_cap_blocks("regular_3d", "kutleas.com", 6) is False)
check("D1 domain otomatis tidak diblokir cap",
      b._domain_cap_blocks("regular_1d", "otomatis", 500) is False)
check("D1 cap basi >12 jam tidak lagi memblokir",
      b._domain_cap_blocks("regular_1d", "galrut.com", 50) is False)

# ---- (d2) saldo pas-pasan: cadangan PO kering dilindungi, PO
# otomatis di belakang hanya jalan kalau saldonya benar-benar cukup
# sesudah cadangan itu ----
prod = {"id": "regular_1d", "name": "GSuite Regular 1 Hari",
        "price_per_account": 150, "stock": 1000, "raw_stock": 1000,
        "available": True, "pre_order": False}
b.get_products = lambda force=False: [dict(prod)]
queued = []
create_calls = []
b._queue_fulfill = lambda oid, src: queued.append(oid) or True
b.mm_create_order = lambda *a, **kw: create_calls.append(a) or {"ok": False}
with open(b.DOMAIN_CAP_FILE, "w") as f:
    json.dump({"regular_1d:kutleas.com": {"n": 2, "at": NOW - 60}}, f)
b._DOMAIN_CAP_CACHE.update({"at": 0, "data": {}})


def sweep(balance):
    dry = order("DRY", created=NOW - 20000, domain="kutleas.com",
                tipe="urut", domain_offer_at=NOW - 60,
                domain_offer_auto_ready=True)
    auto = order("AUTO", created=NOW - 10000)
    write_orders([dry, auto])
    queued.clear()
    create_calls.clear()
    b.mm_get_account = lambda: {"ok": True, "json": {"data": {
        "balance": balance}}}
    sent.clear()
    b.po_regular_resume_once()
    return list(queued)


check("D2 saldo persis cadangan kering + modal otomatis: otomatis jalan",
      sweep(3000) == ["AUTO"], repr(queued))
check("D2 saldo kurang Rp1: otomatis menunggu, cadangan kering utuh",
      sweep(2999) == [], repr(queued))
check("D2 PO kering tidak pernah dibuatkan order supplier langsung",
      create_calls == [], repr(create_calls))

# Cap kering kedaluwarsa: PO domain itu sendiri kembali dilayani.
with open(b.DOMAIN_CAP_FILE, "w") as f:
    json.dump({"regular_1d:kutleas.com": {"n": 2,
                                          "at": NOW - 12 * 3600 - 60}}, f)
b._DOMAIN_CAP_CACHE.update({"at": 0, "data": {}})
check("D2 cap kering basi: PO domain itu dilayani lagi",
      "DRY" in sweep(100000), repr(queued))

print("PASS %d, FAIL %d" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
