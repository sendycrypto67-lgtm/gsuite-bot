"""Tes pantauan broadcast SATU KALI "Pre-Order selesai semua"
(Sendy memilih versi 1, 13 Des 2026 16:07 WIB). Mock-only: tanpa
jaringan, tanpa Telegram asli, tanpa getUpdates.
Run: python3 test_preorder_done_broadcast.py

Spec:
- Terkirim otomatis pada putaran sync stok begitu (1) tidak ada lagi
  order preorder_waiting (Regular maupun GSuite Special) DAN
  (2) stok Regular ready menurut kriteria broadcast restock umum
  (1/3/7 Hari semuanya bisa dibeli efektif; Hotmail bukan syarat).
- Masih ada PO, atau PO kosong tapi stok belum ready: tidak kirim.
- PO baru masuk sebelum stok ready: syarat gugur lagi.
- Sesudah terkirim satu kali, state persisten mematikan pantauan
  permanen (restart/state dimuat ulang tidak mengulang).
- Tidak dobel dengan broadcast restock umum / khusus 1 Hari pada
  putaran yang sama, dan pending restock tidak mengirim kabar kedua
  pada putaran berikut.
- Teks persis versi 1 yang disetujui; pengguna EN menerima varian
  Inggris lewat broadcast_message.
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

PASS = []
FAIL = []


def check(name, cond, extra=""):
    if cond:
        PASS.append(name)
        print("PASS %s" % name)
    else:
        FAIL.append(name)
        print("FAIL %s %s" % (name, extra))


# --- pin semua file data ke /tmp ---
_PIN_PD = "/tmp/test_preorder_done_state.json"
_PIN_RB = "/tmp/test_preorder_done_restock_state.json"
b.PREORDER_DONE_BROADCAST_STATE_FILE = _PIN_PD
b.RESTOCK_BROADCAST_STATE_FILE = _PIN_RB
b.REFERRALS_FILE = "/tmp/test_preorder_done_referrals.json"

# --- stub jalur sync + broadcast (sinkron, tercatat) ---
b.enqueue_broadcast = lambda label, fn=None, job=None: fn() or True
b.refresh_balance_snapshot = lambda: 200000
b._check_stock_anomaly = lambda products: None
b._check_wallet_reserve_warn = lambda: None
b.watchlist_notify_ready = lambda pid, name: None
b.send_message = lambda cid, text, **kw: {"ok": True}

orders_now = []
b.load_orders = lambda: [dict(o) for o in orders_now]

broadcasts = []       # (text, en_text) dari broadcast_message
_REAL_BROADCAST_MESSAGE = b.broadcast_message
ready_calls = []
one_d_calls = []
b.broadcast_message = lambda text, reply_markup=None, en_text=None: (
    broadcasts.append((text, en_text)) or (1, 0))
b.broadcast_stock_ready = lambda products, ready_names=None: (
    ready_calls.append(list(ready_names or [])) or (1, 0))
b.broadcast_restock_1d = lambda: one_d_calls.append(1) or (1, 0)

NAMES = {"regular_1d": "GSuite Regular 1 Hari",
         "regular_3d": "GSuite Regular 3 Hari",
         "regular_7d": "GSuite Regular 7 Hari",
         "hotmail": "Hotmail/Outlook"}
_products_now = {}
_store = {}


def prod(pid, eff):
    return {"id": pid, "name": NAMES[pid], "stock": eff,
            "raw_stock": eff, "available": True, "min_quantity": 10}


def set_products(eff_map):
    _products_now.clear()
    for pid in NAMES:
        _products_now[pid] = prod(pid, eff_map.get(pid, 0))


def set_prev(eff_map):
    _store.clear()
    for pid in NAMES:
        eff = eff_map.get(pid, 0)
        _store[pid] = {"stock": eff,
                       "eff_stock": eff if eff >= 10 else 0,
                       "available": True, "name": NAMES[pid]}


b.get_products = lambda force=False: [dict(p) for p in _products_now.values()]
b.load_stock_snapshot = lambda: dict(_store)
b.save_stock_snapshot = lambda s: (_store.clear(), _store.update(s))

READY = {"regular_1d": 300, "regular_3d": 100, "regular_7d": 100,
         "hotmail": 0}   # Hotmail kosong bukan syarat
# Ready tapi sisa stok di bawah ambang 14 Des 2026 (1 Hari < 300):
# broadcast khusus ditahan, pantauan tetap terpasang.
BUYABLE_THIN = {"regular_1d": 100, "regular_3d": 100, "regular_7d": 100,
                "hotmail": 0}
THIN = {"regular_1d": 13, "regular_3d": 5, "regular_7d": 12,
        "hotmail": 275}
PO = [{"order_id": "PO-1", "status": "preorder_waiting",
       "product": "regular_1d"},
      {"order_id": "PO-2", "status": "preorder_waiting",
       "product": "gxp_gpy"}]
DONE = [{"order_id": "OK-1", "status": "done", "product": "regular_1d"}]

EXPECTED_ID = ("🎉 Pre-Order sudah selesai semua, stok Regular kembali ready ✨\n\n"
               "Terima kasih sudah sabar menunggu. Sekarang sudah bisa order "
               "langsung seperti biasa, mumpung stok lagi segar 🚀🍀")


def reset(armed=True, first_sync=False):
    broadcasts.clear()
    ready_calls.clear()
    one_d_calls.clear()
    orders_now.clear()
    for f in (_PIN_PD, _PIN_RB):
        try:
            os.remove(f)
        except Exception:
            pass
    if not armed:
        b._save_json(_PIN_PD, {"armed": False, "sent": True,
                               "sent_at": int(time.time())})
    b._FIRST_SYNC = first_sync
    b._LAST_RESTOCK_BROADCAST_AT[0] = 0
    b._LAST_RESTOCK_1D_BROADCAST_AT[0] = 0
    b._PENDING_RESTOCK_BROADCAST[0] = False
    b._PENDING_RESTOCK_1D[0] = False


# 1. Keadaan saat dipasang: masih ada PO + stok tipis (first sync
#    sesudah deploy) -> tidak terkirim.
reset(first_sync=True)
orders_now.extend(PO)
set_prev(THIN)
set_products(THIN)
b.sync_stock_once()
check("pasang: PO ada + stok tipis, first sync tidak kirim",
      broadcasts == [] and ready_calls == [] and one_d_calls == [],
      repr((broadcasts, ready_calls, one_d_calls)))

# 2. Stok ready tapi masih ada PO (Regular + Special) -> tidak kirim
#    broadcast khusus. (Prev sudah ready, jadi tidak ada transisi
#    restock yang memicu broadcast umum di skenario ini.)
reset()
orders_now.extend(PO)
set_prev(READY)
set_products(READY)
b.sync_stock_once()
check("PO masih ada + stok ready: tidak kirim",
      broadcasts == [], repr(broadcasts))

# 3. PO kosong tapi stok belum ready (3 Hari di bawah minimum) ->
#    tidak kirim. Lalu PO baru masuk, stok jadi ready -> tetap
#    tertahan. PO selesai lagi -> terkirim satu kali teks persis.
reset()
orders_now.extend(DONE)
set_prev(THIN)
set_products(THIN)
b.sync_stock_once()
check("PO kosong + stok belum ready: tidak kirim",
      broadcasts == [], repr(broadcasts))
orders_now.extend(PO[:1])          # PO baru sebelum stok ready
set_prev(THIN)
set_products(READY)
b.sync_stock_once()
check("PO baru masuk sebelum ready: tertahan walau stok ready",
      broadcasts == [], repr(broadcasts))
orders_now.clear()
orders_now.extend(DONE)
set_prev(READY)
set_products(READY)                # Hotmail 0 tetap boleh
b.sync_stock_once()
check("PO kosong + stok ready: terkirim satu kali",
      len(broadcasts) == 1, repr(broadcasts))
check("teks persis versi 1 yang disetujui",
      broadcasts and broadcasts[0][0] == EXPECTED_ID,
      repr(broadcasts[0][0] if broadcasts else None))
check("varian Inggris ikut dikirim ke broadcast_message",
      broadcasts and broadcasts[0][1]
      and "All Pre-Orders are done" in broadcasts[0][1]
      and "Regular stock is back" in broadcasts[0][1],
      repr(broadcasts[0][1] if broadcasts else None))
st = json.load(open(_PIN_PD, encoding="utf-8"))
check("state persisten: sent tercatat, armed mati",
      st.get("sent") is True and st.get("armed") is False, repr(st))

# 4. Restart / state dimuat ulang: putaran berikut stok ready + PO
#    kosong -> tidak kirim lagi (satu kali saja, permanen).
b._FIRST_SYNC = True
set_prev(READY)
set_products(READY)
b.sync_stock_once()
b._FIRST_SYNC = False
set_prev(READY)
set_products(READY)
b.sync_stock_once()
check("sesudah terkirim + restart: tidak kirim lagi",
      len(broadcasts) == 1, repr(broadcasts))

# 5. Anti-dobel: transisi restock + pending umum + PO kosong pada
#    putaran yang sama -> hanya broadcast khusus; broadcast umum dan
#    khusus 1 Hari tidak jalan, pending dibersihkan, timer umum
#    ditandai, dan putaran berikut tidak mengirim kabar ready kedua.
reset()
orders_now.extend(DONE)
b._PENDING_RESTOCK_BROADCAST[0] = True
b._PENDING_RESTOCK_1D[0] = True
set_prev({"regular_1d": 0, "regular_3d": 0, "regular_7d": 0,
          "hotmail": 0})
set_products(READY)
_before = time.time()
b.sync_stock_once()
check("anti-dobel: broadcast khusus terkirim satu kali",
      len(broadcasts) == 1 and broadcasts[0][0] == EXPECTED_ID,
      repr(broadcasts))
check("anti-dobel: broadcast umum tidak ikut jalan",
      ready_calls == [], repr(ready_calls))
check("anti-dobel: broadcast khusus 1 Hari tidak ikut jalan",
      one_d_calls == [], repr(one_d_calls))
check("anti-dobel: pending umum + 1 Hari dibersihkan",
      b._PENDING_RESTOCK_BROADCAST[0] is False
      and b._PENDING_RESTOCK_1D[0] is False)
check("anti-dobel: timer debounce umum ditandai sekarang",
      b._LAST_RESTOCK_BROADCAST_AT[0] >= _before)
set_prev(READY)
set_products(READY)
b.sync_stock_once()
check("anti-dobel: putaran berikut tidak ada kabar ready kedua",
      len(broadcasts) == 1 and ready_calls == [] and one_d_calls == [],
      repr((broadcasts, ready_calls, one_d_calls)))

# 5B. Syarat sisa stok (Sendy 14 Des 2026): PO kosong + stok ready
#     tapi 1 Hari hanya 100 (< 300) -> broadcast ditahan dan state
#     belum sent; begitu sisa stok mencapai 300/100/100 -> terkirim.
reset()
orders_now.extend(DONE)
set_prev(BUYABLE_THIN)
set_products(BUYABLE_THIN)
b.sync_stock_once()
check("sisa stok tipis: broadcast ditahan",
      broadcasts == [], repr(broadcasts))
check("sisa stok tipis: pantauan tetap terpasang",
      b._preorder_done_broadcast_armed() is True)
set_prev(BUYABLE_THIN)
set_products(READY)
b.sync_stock_once()
check("sisa stok mencapai ambang: broadcast terkirim",
      len(broadcasts) == 1 and broadcasts[0][0] == EXPECTED_ID,
      repr(broadcasts))

# 6. State sudah sent sejak awal (pantauan mati) -> syarat terpenuhi
#    pun tidak kirim broadcast khusus.
reset(armed=False)
orders_now.extend(DONE)
set_prev(READY)
set_products(READY)
b.sync_stock_once()
check("state sent: pantauan mati permanen",
      broadcasts == [], repr(broadcasts))

# 7. Pengguna EN menerima varian Inggris, pengguna ID teks persis,
#    lewat broadcast_message asli (load_users/user_lang/send_message
#    di-stub; tidak ada Telegram asli).
_sent = {}
b.broadcast_message = _REAL_BROADCAST_MESSAGE
b.load_users = lambda: {"111": {}, "222": {}}
b.user_lang = lambda cid: "en" if cid == 222 else "id"
b.send_message = lambda cid, text, **kw: _sent.update({cid: text}) or {"ok": True}
_ok, _fail = b.broadcast_preorder_done()
check("pengguna ID menerima teks persis versi 1",
      _sent.get(111) == EXPECTED_ID, repr(_sent.get(111)))
check("pengguna EN menerima varian Inggris",
      "All Pre-Orders are done" in (_sent.get(222) or "")
      and "Regular stock is back" in (_sent.get(222) or ""),
      repr(_sent.get(222)))
check("broadcast_preorder_done melaporkan ok/gagal",
      (_ok, _fail) == (2, 0), repr((_ok, _fail)))

print("PASS %d FAIL %d" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
