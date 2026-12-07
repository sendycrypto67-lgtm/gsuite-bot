"""Tests for admin profit summary / Keuntungan Bersih (Sendy, 6 Des 2026).
Mock-based, no network, no Telegram. Run: python3 test_profit_summary.py

Spec (approved Sendy 6 Des 2026 21:32 WIB "Ya, hitung dari order saja"):
- Admin panel button "📈 Keuntungan Bersih" (callback admin_profit,
  admin-only) shows cumulative net profit from completed orders only:
  total paid by buyers minus total modal to supplier, since the first
  completed order until now. The number is computed live from
  orders.json, so it grows on its own when new orders complete.
- Breakdown per product, total accounts sold, and the buyers' unspent
  wallet balance (a deposit, NOT profit) are shown separately.
- Cancelled / failed / refunded / pre-order orders are NOT counted.
- MM topup fees, Karuhun subscription, and VPS are NOT in this count
  (paid outside the bot); the screen says so in plain words.
"""
import calendar
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

# Audit mendalam kedua 7 Des 2026: pin file data ke /tmp supaya
# tes tidak pernah membaca/menulis data live (PRICE_TIER_FILE
# dibaca fungsi asli, REFERRALS_FILE ditulis kupon_aktif saat
# menemukan kupon kedaluwarsa).
_PIN_TIER = "/tmp/test_profit_summary_tier.json"
_PIN_REF = "/tmp/test_profit_summary_referrals.json"
for _pf in (_PIN_TIER, _PIN_REF):
    try:
        os.remove(_pf)
    except Exception:
        pass
b.PRICE_TIER_FILE = _PIN_TIER
b.REFERRALS_FILE = _PIN_REF

_ORIGINALS = {n: getattr(b, n) for n in ['send_message', 'load_orders',
                                         '_load_balances', 'mm_get_account',
                                         'get_products', 'load_users',
                                         'load_paused', 'get_karuhun_provider',
                                         'is_paused'] if hasattr(b, n)}

PASS = []
FAIL = []


def check(name, cond, extra=""):
    if cond:
        PASS.append(name)
        print("PASS %s" % name)
    else:
        FAIL.append(name)
        print("FAIL %s %s" % (name, extra))


ADMIN = 581445854

sent = []


def _capture(chat_id, text, reply_markup=None, **kw):
    sent.append((chat_id, text, reply_markup))


def reset_run():
    sent.clear()


def epoch(y, mo, d, h=0, mi=0):
    return calendar.timegm((y, mo, d, h, mi, 0, 0, 0, 0))


FIRST = epoch(2026, 11, 30, 9, 24)  # 30 Nov 2026 16:24 WIB

ORDERS = [
    {"order_id": "O1", "status": "done", "product": "regular_1d",
     "quantity": 20, "pay_total": 4210, "manual_total": 4210,
     "modal_total": 3000, "created_at": FIRST},
    {"order_id": "O2", "status": "done", "product": "regular_1d",
     "quantity": 10, "pay_total": 2400, "manual_total": 2400,
     "modal_total": 1500, "created_at": epoch(2026, 12, 1, 10)},
    {"order_id": "O3", "status": "done", "product": "regular_3d",
     "quantity": 50, "pay_total": 28000, "manual_total": 28000,
     "modal_total": 17500, "created_at": epoch(2026, 12, 2, 10)},
    {"order_id": "O4", "status": "done", "product": "gxp_gpy",
     "quantity": 20, "pay_total": 27000, "manual_total": 27000,
     "modal_total": 20000, "created_at": epoch(2026, 12, 3, 10)},
    {"order_id": "O5", "status": "done", "product": "topnod",
     "quantity": 1, "pay_total": 10000, "manual_total": 10000,
     "modal_total": 0, "created_at": epoch(2026, 12, 4, 10)},
    # pay_total 0 -> fallback manual_total; created_at as string.
    {"order_id": "O6", "status": "done", "product": "regular_1d",
     "quantity": 10, "pay_total": 0, "manual_total": 5600,
     "modal_total": 3500, "created_at": str(epoch(2026, 12, 5, 10))},
    {"order_id": "O7", "status": "refunded", "product": "regular_1d",
     "quantity": 10, "pay_total": 2105, "manual_total": 2105,
     "modal_total": 1500, "created_at": epoch(2026, 12, 1, 11)},
    {"order_id": "O8", "status": "cancelled", "product": "regular_1d",
     "quantity": 20, "pay_total": 0, "manual_total": 0,
     "modal_total": 0, "created_at": epoch(2026, 12, 1, 12)},
    {"order_id": "O9", "status": "preorder_waiting", "product": "gxp_gpy",
     "quantity": 50, "pay_total": 28000, "manual_total": 28000,
     "modal_total": 50000, "created_at": epoch(2026, 12, 6, 10)},
]

b.send_message = _capture
b.load_orders = lambda: ORDERS
b._load_balances = lambda: {"users": {"111": {"balance": 5000},
                                      "222": {"balance": 0},
                                      "333": {"balance": 43741}}}

# ================= A. summary math =================
s = b.profit_summary()
check("A1: hanya 6 order selesai yang dihitung", s["n_done"] == 6,
      repr(s["n_done"]))
check("A2: total dibayar Rp77.210", s["revenue"] == 77210,
      repr(s["revenue"]))
check("A3: total modal Rp45.500", s["modal"] == 45500, repr(s["modal"]))
check("A4: untung bersih Rp31.710", s["profit"] == 31710,
      repr(s["profit"]))
check("A5: akun terjual 111", s["qty"] == 111, repr(s["qty"]))
check("A6: order pertama 30 Nov 2026", s["first_at"] == FIRST,
      repr(s["first_at"]))
check("A7: saldo dompet titipan Rp48.741, tidak masuk untung",
      s["wallet_total"] == 48741, repr(s["wallet_total"]))
pp = s["per_product"]
check("A8: 1 Hari 3 order, untung Rp4.210",
      pp.get("regular_1d") == {"n": 3, "revenue": 12210, "modal": 8000},
      repr(pp.get("regular_1d")))
check("A9: 3 Hari 1 order, untung Rp10.500",
      pp.get("regular_3d") == {"n": 1, "revenue": 28000, "modal": 17500},
      repr(pp.get("regular_3d")))
check("A10: GXP 1 order, untung Rp7.000",
      pp.get("gxp_gpy") == {"n": 1, "revenue": 27000, "modal": 20000},
      repr(pp.get("gxp_gpy")))
check("A11: TopNod 1 order modal 0, untung Rp10.000",
      pp.get("topnod") == {"n": 1, "revenue": 10000, "modal": 0},
      repr(pp.get("topnod")))

# ================= B. screen text =================
reset_run()
b.show_profit_summary(ADMIN)
check("B1: satu pesan terkirim ke admin", len(sent) == 1, repr(len(sent)))
txt = sent[0][1]
check("B2: judul Keuntungan Bersih", "Keuntungan Bersih" in txt, txt[:80])
check("B3: sejak 30 Nov 2026", "Sejak 30 Nov 2026" in txt, txt[:120])
check("B4: order selesai 6", "Order selesai: 6" in txt, txt[:200])
check("B5: total dibayar Rp77.210",
      "Total dibayar pembeli: %s" % b.rp(77210) in txt, txt[:400])
check("B6: total modal Rp45.500",
      "Total modal ke supplier: %s" % b.rp(45500) in txt, txt[:400])
check("B7: untung bersih Rp31.710",
      "Keuntungan bersih: %s" % b.rp(31710) in txt, txt[:400])
check("B8: rincian 3 Hari untung Rp10.500",
      "Regular 3 Hari — 1 order, untung %s" % b.rp(10500) in txt, txt)
check("B9: rincian TopNod ditutup tetap tampil",
      "TopNod (jasa referral, sudah ditutup) — 1 order, untung %s"
      % b.rp(10000) in txt, txt)
check("B10: saldo dompet titipan tampil, bukan untung",
      "Saldo dompet pembeli yang belum dibelanjakan: %s" % b.rp(48741)
      in txt and "uang titipan, bukan untung" in txt, txt)
check("B11: catatan biaya luar bot tampil",
      "Biaya topup MM, langganan Karuhun, dan VPS tidak masuk "
      "hitungan ini." in txt, txt)
_kb = sent[0][2] or {}
_btns = [(btn.get("text"), btn.get("callback_data"))
         for row in _kb.get("inline_keyboard") or [] for btn in row]
check("B12: tombol kembali ke panel admin",
      ("← Kembali ke Panel Admin", "admin_panel") in _btns, repr(_btns))

# ================= C. no completed orders =================
b.load_orders = lambda: []
reset_run()
b.show_profit_summary(ADMIN)
check("C1: belum ada order selesai", len(sent) == 1
      and "Belum ada order selesai." in sent[0][1], repr(sent))
_kb = sent[0][2] or {}
_btns = [(btn.get("text"), btn.get("callback_data"))
         for row in _kb.get("inline_keyboard") or [] for btn in row]
check("C2: tombol kembali tetap ada saat kosong",
      ("← Kembali ke Panel Admin", "admin_panel") in _btns, repr(_btns))
b.load_orders = lambda: ORDERS

# ================= D. panel button =================
reset_run()
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": 56000,
                                              "status": "active"}}}
b.get_products = lambda force=False: []
b.load_orders = lambda: []
b.load_users = lambda: {}
b.load_paused = lambda: {}
b.get_karuhun_provider = lambda: "shopee:shopee-1"
b.is_paused = lambda pid: False
b.show_admin_panel(ADMIN)
_kb = sent[0][2] or {}
_btns = [(btn.get("text"), btn.get("callback_data"))
         for row in _kb.get("inline_keyboard") or [] for btn in row]
check("D1: tombol 📈 Keuntungan Bersih ada di panel admin",
      ("📈 Keuntungan Bersih", "admin_profit") in _btns, repr(_btns))

print()
print("PASS %s, FAIL %s" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED: %s" % FAIL)
    sys.exit(1)

# Pulihkan fungsi asli bot untuk file tes berikutnya.
for _n, _v in _ORIGINALS.items():
    setattr(b, _n, _v)
