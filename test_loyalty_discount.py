"""Tests Diskon Setia bertingkat (Sendy 12 Des 2026 18:44 WIB).

Aturan yang disetujui: 3 order selesai berbayar -> diskon 3%,
10 order -> 5%, order lama ikut dihitung. Diskon di total order,
berlaku Regular/Hotmail/GSuite Special/Pre-Order/Langganan, top up
saldo tidak didiskon, modal + gerbang saldo reseller tidak berubah.

Mock-only, tanpa jaringan, tanpa API Telegram asli. SEMUA file data
yang disentuh jalur tes di-pin ke /tmp (pelajaran kebocoran tes:
orders, balances, prefs, states, subscriptions, topups, users,
daily count, products cache, stock ceiling, domain caps, paused,
flags, banner seen, testimonials, watchlist, votes, price tier).
Jalankan: python3 test_loyalty_discount.py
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


# ---------- pin semua file data ke /tmp ----------
_PIN_ATTRS = [
    "ORDERS_FILE", "USER_BALANCES_FILE", "PREFS_FILE", "STATES_FILE",
    "SUBSCRIPTIONS_FILE", "TOPUPS_FILE", "USERS_FILE",
    "DAILY_COUNT_FILE", "DAILY_CREATE_COUNT_FILE", "PRODUCTS_CACHE_FILE",
    "STOCK_CEILING_FILE", "DOMAIN_CAP_FILE", "PAUSED_FILE", "FLAGS_FILE",
    "BANNER_SEEN_FILE", "TESTIMONIALS_FILE", "STOCK_WATCHLIST_FILE",
    "VOTES_FILE", "STOCK_FILE", "BALANCE_FILE", "LOW_BALANCE_FILE",
    "KARUHUN_PROVIDER_FILE", "PERIOD_REPORT_FILE", "OFFSET_FILE",
    "HEARTBEAT_FILE", "MORNING_STATE_FILE", "BROADCAST_PENDING_FILE",
    "RESTOCK_BROADCAST_STATE_FILE", "KARUHUN_RECONCILE_FILE",
    "_REPEAT_FAIL_ALERT_FILE", "LOYALTY_TIERS_FILE",
]
for _attr in _PIN_ATTRS:
    if hasattr(b, _attr):
        _path = "/tmp/test_loyalty_%s.json" % _attr.lower()
        for _f in (_path, _path + ".bak", _path + ".bak.1"):
            try:
                os.remove(_f)
            except Exception:
                pass
        setattr(b, _attr, _path)
# price_tier.json sudah dihapus dari kode 9 Des 2026; kalau suatu saat
# kembali, tetap di-pin supaya tidak bocor.
if hasattr(b, "PRICE_TIER_FILE"):
    b.PRICE_TIER_FILE = "/tmp/test_loyalty_price_tier.json"
b._LANG_CACHE.update({"path": None, "mtime": None, "map": {}})

USER2 = 710002   # 2 order selesai
USER3 = 710003   # 3 order selesai -> 3%
USER9 = 710009   # 9 order selesai -> Perak 3,5%
USER10 = 710010  # 10 order selesai -> 5%
EN_USER = 710020

CATALOG = [
    {"id": "regular_1d", "name": "Regular 1 Hari", "stock": 5000,
     "raw_stock": 5000, "available": True, "price_per_account": 150},
    {"id": "regular_3d", "name": "Regular 3 Hari", "stock": 5000,
     "raw_stock": 5000, "available": True, "price_per_account": 350},
    {"id": "regular_7d", "name": "Regular 7 Hari", "stock": 5000,
     "raw_stock": 5000, "available": True, "price_per_account": 550},
    {"id": "hotmail", "name": "Hotmail/Outlook", "stock": 5000,
     "raw_stock": 5000, "available": True, "price_per_account": 800},
    {"id": "gxp_gpy", "name": "GSuite Special (Support Payment)",
     "stock": 500, "raw_stock": 0, "available": True,
     "price_per_account": 1000, "pre_order": True},
    {"id": "youtube_b_35d", "name": "YouTube B", "stock": 0,
     "raw_stock": 0, "available": False, "price_per_account": 2000},
]

sent = []
edits = []
karuhun_bodies = []
queued = []


def _send(chat_id, text, reply_markup=None, parse_mode=None):
    sent.append((chat_id, text, reply_markup, parse_mode))
    return {"ok": True, "result": {"message_id": len(sent)}}


def _edit(chat_id, message, text, reply_markup=None, parse_mode=None, **kw):
    edits.append((chat_id, text, reply_markup, parse_mode))
    return {"ok": True, "result": {"message_id": 5}}


def _karuhun_request(method, path, body=None, extra_headers=None):
    karuhun_bodies.append((method, path, dict(body or {})))
    amt = int((body or {}).get("amount") or 0)
    return {"ok": True, "json": {"data": {
        "token": "tok-test", "amount": amt + 37,
        "qris_string": "000201010212", "payment_link": "https://example.invalid/pay",
        "expires_in_seconds": 900}}}


b.send_message = _send
b.edit_nav = _edit
b.send_photo = lambda *a, **k: {"ok": True, "result": {"message_id": 7}}
b.delete_message = lambda *a, **k: {"ok": True}
b.tg_call = lambda method, params=None, timeout=30: {"ok": True, "result": {}}
b.get_products = lambda force=False: [dict(p) for p in CATALOG]
b.is_paused = lambda pid: False
b.mm_get_account = lambda: {"ok": True, "json": {"data": {"balance": 10000000}}}
b.karuhun_request = _karuhun_request
b.get_karuhun_provider = lambda: "shopee:shopee-1"
b.karuhun_qr_image_local = lambda qr, oid: None
b._queue_fulfill = lambda order_id, source=None: queued.append(order_id) or True
# Kondisi live: Karuhun aktif, iPaymu + QRIS manual mati.
b.KARUHUN_ENABLED = True
b.IPAYMU_ENABLED = False
b.MANUAL_QRIS_ENABLED = False
b.track_user = lambda *a, **k: None
b.load_users = lambda: {}


def done_order(chat, i, product="regular_1d", total=2400, status="done", **kw):
    o = {"order_id": "GSB-OLD-%s-%d" % (chat, i), "buyer_chat_id": chat,
         "buyer_username": "u%s" % chat, "product": product,
         "product_name": product, "quantity": 10, "status": status,
         "sell_each": 240, "sell_total": total, "manual_total": total,
         "pay_total": total, "modal_total": 1500,
         "created_at": int(time.time()) - 86400 * (i + 1), "accounts": []}
    o.update(kw)
    return o


def seed_orders(orders):
    b._save_json(b.ORDERS_FILE, orders)


def seed_balance(chat, amount):
    data = {"users": {str(chat): {"balance": amount,
                                  "updated_at": int(time.time())}},
            "debits": {}, "credited_txids": []}
    b._save_json(b.USER_BALANCES_FILE, data)


def base_orders():
    orders = []
    orders += [done_order(USER2, i) for i in range(2)]
    orders += [done_order(USER3, i) for i in range(3)]
    orders += [done_order(USER9, i) for i in range(9)]
    orders += [done_order(USER10, i) for i in range(10)]
    return orders


# ---------- 1. batas level 2/3/9/10 ----------
seed_orders(base_orders())
check("D1 2 order selesai -> 0%", b.loyalty_discount_pct(USER2) == 0)
check("D2 3 order selesai -> 3%", b.loyalty_discount_pct(USER3) == 3)
check("D3 9 order selesai -> Perak 3,5%", b.loyalty_discount_pct(USER9) == 3.5)
check("D4 10 order selesai -> 5%", b.loyalty_discount_pct(USER10) == 5)
check("D5 pengguna baru -> 0%", b.loyalty_discount_pct(799999) == 0)

# ---------- 2. yang tidak dihitung ----------
_mixed = [done_order(USER3, 100), done_order(USER3, 101),
          done_order(USER3, 102, status="cancelled"),
          done_order(USER3, 103, status="refunded"),
          done_order(USER3, 104, status="expired_karuhun"),
          done_order(USER3, 105, total=0, sell_total=0, pay_total=0),
          done_order(USER3, 106, is_giveaway=True),
          done_order(USER3, 107, product="topnod"),
          done_order(USER3, 108, product="youtube_b_35d"),
          {"order_id": "GSB-TEST-1", "buyer_chat_id": USER3,
           "product": "regular_1d", "status": "done", "manual_total": 2400},
          done_order(799998, 109)]
seed_orders(_mixed)
check("D6 batal/refund/expired/giveaway/topnod/youtube/tes/orang lain tidak dihitung",
      b.loyalty_completed_count(USER3) == 2
      and b.loyalty_discount_pct(USER3) == 0,
      "count=%s" % b.loyalty_completed_count(USER3))
# Produk yang dihitung: hotmail + gxp juga.
seed_orders([done_order(USER3, 200, product="hotmail", total=254000),
             done_order(USER3, 201, product="gxp_gpy", total=31800),
             done_order(USER3, 202, product="regular_7d", total=8800)])
check("D7 hotmail + GSuite Special + regular ikut dihitung",
      b.loyalty_completed_count(USER3) == 3
      and b.loyalty_discount_pct(USER3) == 3)

# ---------- 3. contoh harga preview persis ----------
seed_orders(base_orders())
for _base, _e3, _e5 in ((2400, 2328, 2280), (12000, 11640, 11400),
                        (8800, 8536, 8360), (48000, 46560, 45600)):
    check("D8 contoh preview %d -> %d (3%%) / %d (5%%)" % (_base, _e3, _e5),
          b.loyalty_discounted_total(USER3, _base) == _e3
          and b.loyalty_discounted_total(USER10, _base) == _e5
          and b.loyalty_discounted_total(USER2, _base) == _base)
check("D9 teks coret persis preview",
      b.loyalty_total_text(USER3, 2400)
      == "<s>Rp2.400</s> <b>Rp2.328</b> (🥉 Perunggu · Diskon Setia 3%)"
      and b.loyalty_total_text(USER10, 2400)
      == "<s>Rp2.400</s> <b>Rp2.280</b> (🥇 Emas · Diskon Setia 5%)"
      and b.loyalty_total_text(USER2, 2400) == "Rp2.400")

# ---------- 4. status Akun Saya ----------
check("D10 status Pemula: belum aktif, 2/3 menuju Perunggu",
      b.loyalty_status_line(USER2)
      == "🏅 Tier Kamu: 🌱 Pemula\nDiskon belum aktif\n"
         "Progres: 2/3 order menuju 🥉 Perunggu (diskon 3%)\n"
         + "█" * 13 + "░" * 7)
check("D11 status Perak 3,5%: 9/10 menuju Emas",
      b.loyalty_status_line(USER9)
      == "🏅 Tier Kamu: 🥈 Perak\nDiskon aktif: 3,5% di semua order\n"
         "Progres: 9/10 order menuju 🥇 Emas (diskon 5%)\n"
         + "█" * 18 + "░" * 2)
check("D12 status Emas 5%: 10/25 menuju Berlian",
      b.loyalty_status_line(USER10)
      == "🏅 Tier Kamu: 🥇 Emas\nDiskon aktif: 5% di semua order\n"
         "Progres: 10/25 order menuju 💎 Berlian (diskon 6%)\n"
         + "█" * 8 + "░" * 12)
edits.clear()
b.show_account(USER9)
check("D13 layar Akun Saya memuat baris status, tombol tidak berubah",
      "🏅 Tier Kamu: 🥈 Perak" in edits[-1][1]
      and [btn.get("callback_data") for row in edits[-1][2]["inline_keyboard"] for btn in row]
      == ["riwayat", "testimoni", "stock", "menu"],
      repr(edits[-1]))

# ---------- 5. ringkasan order + tombol Bayar ----------
edits.clear()
b.show_gsuite_order(USER3, qty=10, dur="1", tipe="urut")
_btns = [btn for row in edits[-1][2]["inline_keyboard"] for btn in row]
check("D14 ringkasan Regular coret + tombol Bayar total diskon",
      "✦ Total Produk: <s>Rp2.400</s> <b>Rp2.328</b> (🥉 Perunggu · Diskon Setia 3%)"
      in edits[-1][1]
      and any(t == "✦ Bayar • Rp2.328" for t, _ in
              [(x.get("text"), x.get("callback_data")) for x in _btns]),
      repr(edits[-1][1][-300:]))
check("D15 ringkasan Hotmail coret (200 x 1270 -> 3%)",
      "<s>Rp254.000</s> <b>Rp246.380</b> (🥉 Perunggu · Diskon Setia 3%)"
      in b.hotmail_summary_text(USER3, 200))
check("D16 ringkasan GSuite Special coret (20 x 2400 -> 5%)",
      "<s>Rp48.000</s> <b>Rp45.600</b> (🥇 Emas · Diskon Setia 5%)"
      in b.gxp_summary_text(USER10, 20))
check("D16b jumlah manual 13 akun: 3120 -> 3026 (3%)",
      "<s>Rp3.120</s> <b>Rp3.026</b> (🥉 Perunggu · Diskon Setia 3%)"
      in b.gsuite_summary_text(USER3, 13, "1", "urut")[0])
check("D17 ringkasan tanpa diskon tidak ada coret/label",
      "Diskon Setia" not in b.gsuite_summary_text(USER2, 10, "1", "urut")[0]
      and "Total Produk: Rp2.400" in b.gsuite_summary_text(USER2, 10, "1", "urut")[0])

# ---------- 6. buat order: total dibekukan + layar bayar + QRIS ----------
seed_orders(base_orders())
seed_balance(USER3, 100000)
b.set_state(USER3, draft={"product": "regular_1d", "quantity": 10,
                          "dur": "1", "tipe": "urut"})
sent.clear()
_order = b.create_order_and_show_qris(USER3, "user3")
check("D18 order dibuat: base 2400, sell/manual/pay 2328, pct 3, modal tetap 1500",
      _order and _order.get("base_total") == 2400
      and _order.get("sell_total") == 2328
      and _order.get("manual_total") == 2328
      and _order.get("pay_total") == 2328
      and _order.get("loyalty_discount_pct") == 3
      and _order.get("loyalty_discount_amount") == 72
      and _order.get("modal_total") == 1500,
      repr(_order))
check("D19 layar pilih bayar: baris total coret + tombol saldo/QRIS 2328",
      any("✦ Total Produk: <s>Rp2.400</s> <b>Rp2.328</b> (🥉 Perunggu · Diskon Setia 3%)" in t
          for _, t, _, _ in sent)
      and any("Bayar pakai Saldo — Rp2.328" in t for _, t, _, _ in sent)
      and any("QRIS 2 — Rp2.328" in t or "QRIS 1 — Rp2.328" in t for _, t, _, _ in sent),
      repr([t for _, t, _, _ in sent]))
karuhun_bodies.clear()
sent.clear()
_orders_now = b.load_orders()
_fresh = b.find_order(_orders_now, _order["order_id"])
_ok = b.show_karuhun_qris(USER3, _fresh, _orders_now)
check("D20 QRIS Karuhun: amount diminta 2328, Total Bayar 2328+kode unik 37=2365",
      _ok is True
      and karuhun_bodies and karuhun_bodies[-1][2].get("amount") == 2328
      and _fresh.get("karuhun_amount") == 2365
      and any("<pre>2365</pre>" in t for _, t, _, _ in sent),
      repr((karuhun_bodies, _fresh.get("karuhun_amount"))))

# ---------- 7. bayar pakai saldo memotong harga diskon ----------
seed_orders(base_orders())
seed_balance(USER10, 5000)
b.set_state(USER10, draft={"product": "regular_7d", "quantity": 10,
                           "dur": "7", "tipe": "urut"})
_order10 = b.create_order_and_show_qris(USER10, "user10")
check("D21 order 5%: 8800 -> 8360 dibekukan",
      _order10 and _order10.get("manual_total") == 8360
      and _order10.get("loyalty_discount_pct") == 5, repr(_order10))
# Saldo 5000 kurang untuk 8360; naikkan ke pas 8360 supaya terbukti
# yang dipotong harga diskon, bukan harga list 8800.
seed_balance(USER10, 8360)
queued.clear()
_paid = b.pay_with_balance(USER10, _order10["order_id"])
check("D22 bayar saldo: terpotong 8360 persis, saldo habis, order antre",
      _paid is True and b.get_user_balance(USER10) == 0
      and queued == [_order10["order_id"]],
      "paid=%s bal=%s queued=%s" % (_paid, b.get_user_balance(USER10), queued))

# ---------- 8. Pre-Order ikut diskon ----------
seed_orders(base_orders())
seed_balance(USER3, 0)
b.set_state(USER3, draft={"product": "regular_1d", "quantity": 50,
                          "dur": "1", "tipe": "urut"})
_po = b.create_order_and_show_qris(USER3, "user3", is_po=True)
check("D23 Pre-Order 50 akun: 12000 -> 11640",
      _po and _po.get("manual_total") == 11640
      and _po.get("loyalty_discount_pct") == 3, repr(_po))

# ---------- 9. langganan: konfirmasi + jatuh tempo ----------
seed_orders(base_orders())
_prod = [p for p in CATALOG if p["id"] == "regular_1d"][0]
check("D24 tagihan langganan per siklus sesudah diskon (50 x 240 -> 11640)",
      b._subscription_expected_charge(USER3, "regular_1d", 50, _prod) == 11640)
edits.clear()
b.show_subscription_confirm(USER3, "regular_1d", 50)
check("D25 konfirmasi langganan coret + label",
      "Harga per siklus: <s>Rp12.000</s> <b>Rp11.640</b> (🥉 Perunggu · Diskon Setia 3%)"
      in edits[-1][1] and edits[-1][3] == "HTML", repr(edits[-1][1]))
seed_balance(USER3, 11640)
_sub = {"id": "SUB-TEST01", "pemilik": USER3, "product": "regular_1d",
        "quantity": 50, "tipe": "urut", "interval_days": 1,
        "next_due": int(time.time()) - 10, "status": "aktif",
        "dibuat": int(time.time()) - 86400, "terakhir": None,
        "last_order_id": None}
queued.clear()
_fired = b._subscription_fire(_sub, int(time.time()))
_sub_order = b.find_order(b.load_orders(), _sub.get("last_order_id") or "")
check("D26 langganan jatuh tempo: order 11640, saldo terpotong 11640",
      _fired is True and _sub_order
      and _sub_order.get("manual_total") == 11640
      and _sub_order.get("loyalty_discount_pct") == 3
      and b.get_user_balance(USER3) == 0,
      "fired=%s order=%s bal=%s" % (_fired, _sub_order, b.get_user_balance(USER3)))

# ---------- 10. top up TIDAK didiskon ----------
seed_orders(base_orders())
b._save_json(b.TOPUPS_FILE, [])
karuhun_bodies.clear()
sent.clear()
_top_ok = b.create_topup(USER10, "user10", 10000)
_topups = b.load_topups()
check("D27 top up pengguna 5%: nominal tetap 10000, QRIS diminta 10000",
      _top_ok is True and _topups and _topups[-1].get("amount") == 10000
      and karuhun_bodies and karuhun_bodies[-1][2].get("amount") == 10000,
      repr((_topups, karuhun_bodies)))

# ---------- 11. gerbang modal tidak berubah oleh diskon ----------
seed_orders(base_orders())
seed_balance(USER10, 0)
b.set_state(USER10, draft={"product": "regular_1d", "quantity": 10,
                           "dur": "1", "tipe": "urut"})
# Saldo reseller 1400: di bawah modal 1500, di atas? harga diskon
# 2280 juga di atasnya. Pakai saldo 2000: cukup untuk modal 1500
# tapi kurang dari harga diskon 2280 -> order HARUS tetap bisa
# dibuat (gerbang modal, bukan harga jual).
b.mm_get_account = lambda: {"ok": True, "json": {"data": {"balance": 2000}}}
_gate = b.create_order_and_show_qris(USER10, "user10")
check("D28 gerbang modal: saldo reseller 2000 >= modal 1500 -> order jalan walau < harga diskon 2280",
      _gate is not None and _gate.get("manual_total") == 2280, repr(_gate))
seed_orders(base_orders())
b.set_state(USER10, draft={"product": "regular_1d", "quantity": 10,
                           "dur": "1", "tipe": "urut"})
b.mm_get_account = lambda: {"ok": True, "json": {"data": {"balance": 1400}}}
sent.clear()
_gate2 = b.create_order_and_show_qris(USER10, "user10")
check("D29 gerbang modal: saldo reseller 1400 < modal 1500 -> diblokir, pesan batas pembelian",
      _gate2 is None
      and any("melebihi batas pembelian" in t for _, t, _, _ in sent),
      repr(sent))
b.mm_get_account = lambda: {"ok": True, "json": {"data": {"balance": 10000000}}}

# ---------- 12. upsell ikut diskon ----------
seed_orders(base_orders())
_up = b.upsell_7d_after_delivery_text(USER3)
check("D30 upsell 7 Hari pengguna 3%: 880->854, 1680->1630, hemat 776",
      "Rp854" in _up and "Rp1.630" in _up and "hemat Rp776" in _up, _up)
check("D31 upsell tanpa chat_id tetap angka list lama",
      "Rp880" in b.upsell_7d_after_delivery_text()
      and "hemat Rp800" in b.upsell_7d_after_delivery_text())

# ---------- 13. cadangan dompet kasus terburuk 5% ----------
check("D32 cadangan dompet Sultan 10%: worst pair Hotmail (800, 1143)",
      b._wallet_worst_modal_paid_pair("new") == (800, 1143)
      and b._paid_price_per_account("hotmail", "new") == 1143
      and b._paid_price_per_account("gxp_gpy", "new") == 2160)

# ---------- 14. EN tidak bocor untuk teks baru ----------
seed_orders([done_order(EN_USER, i) for i in range(9)])
b.save_pref(EN_USER, "lang", "en")
b._LANG_CACHE.update({"path": None, "mtime": None, "map": {}})
_en_status, _ = b._outgoing(EN_USER, b.loyalty_status_line(EN_USER))
_en_total, _ = b._outgoing(EN_USER, "✦ Total Produk: "
                           + b.loyalty_total_text(EN_USER, 2400))
check("D33 EN status Silver 3.5%, tanpa Bahasa Indonesia",
      _en_status.startswith("🏅 Your Tier: 🥈 Silver")
      and "Active discount: 3.5% on all orders" in _en_status
      and "Progress: 9/10 orders to 🥇 Gold (5% discount)" in _en_status
      and "Diskon" not in _en_status, _en_status)
check("D34 EN total: Silver Loyalty Discount 3.5%, tanpa Diskon Setia",
      "🥈 Silver · Loyalty Discount 3.5%" in _en_total
      and "Diskon" not in _en_total, _en_total)
seed_orders([done_order(EN_USER, i) for i in range(2)])
_en_status2, _ = b._outgoing(EN_USER, b.loyalty_status_line(EN_USER))
check("D35 EN Beginner: belum aktif, menuju Bronze",
      _en_status2.startswith("🏅 Your Tier: 🌱 Beginner")
      and "Discount not active yet" in _en_status2
      and "2/3 orders to 🥉 Bronze (3% discount)" in _en_status2,
      _en_status2)
seed_orders([done_order(EN_USER, i) for i in range(10)])
_en_status3, _ = b._outgoing(EN_USER, b.loyalty_status_line(EN_USER))
check("D36 EN Gold menuju Diamond",
      _en_status3.startswith("🏅 Your Tier: 🥇 Gold")
      and "10/25 orders to 💎 Diamond (6% discount)" in _en_status3,
      _en_status3)
# ID tetap Indonesia persis (no-op).
_id_text, _ = b._outgoing(USER3, b.loyalty_status_line(USER3))
seed_orders(base_orders())
_id_text, _ = b._outgoing(USER3, b.loyalty_status_line(USER3))
check("D37 ID tidak berubah oleh jalur EN",
      _id_text.startswith("🏅 Tier Kamu: 🥉 Perunggu")
      and "3/6 order menuju 🥈 Perak (diskon 3,5%)" in _id_text, _id_text)

print()
print("PASS %s, FAIL %s" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED: %s" % FAIL)
    sys.exit(1)
