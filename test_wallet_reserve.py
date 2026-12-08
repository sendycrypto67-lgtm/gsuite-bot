"""Tests for wallet reserve / saldo wajib (Sendy, 4 Des 2026 01:45 WIB).
Mock-based, no RDP, no network, no Telegram. Run: python3 test_wallet_reserve.py

Spec (approved Sendy 4 Des 2026 01:47 WIB "Setuju, pasang"; per-tier
6 Des 2026, harga baru):
- Admin panel button "💰 Cadangan Dompet" (callback admin_wallet,
  admin-only) shows: users with wallet balance, total wallet, required
  reseller reserve (= jumlah ekuivalen modal terburuk tiap pengguna,
  per tier: baru 1 Hari kupon 150/200 = 75,0%; lama Hotmail kupon
  800/946 = 84,6%; dibulatkan ke atas per pengguna), live reseller balance,
  status cukup/kurang, and the full user list largest first.
- Warn admin when reseller balance < required reserve, with striking
  emojis, throttled to 1x/hour (checked in the stock sync, every 3 min).
- The feature only reads data; it never touches the order/pay flow.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

_ORIGINALS = {n: getattr(b, n) for n in ['send_message', 'USER_BALANCES_FILE',
                                         'PRICE_TIER_FILE',
                                         'load_users', 'mm_get_account',
                                         'load_balance_snapshot',
                                         'ADMIN_CHAT_ID', 'get_products',
                                         'load_orders', 'load_paused',
                                         'get_karuhun_provider',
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
CHAT_A = 8680316527   # haranasX
CHAT_B = 8220303422   # damsmarlong
CHAT_C = 8801447525   # bananayumy
CHAT_D = 5762351332   # Plotarun

TMP_BAL = "/tmp/test_wallet_reserve_balances.json"
if os.path.exists(TMP_BAL):
    os.remove(TMP_BAL)
b.USER_BALANCES_FILE = TMP_BAL
# Pin the price-tier file too: the reserve math resolves each user's
# tier from price_tier.json, and the real snapshot (written at deploy,
# 6 Dec 2026) grandfathers 3 of the 4 fixture chat ids, which would
# silently change the expected reserve. Fixture users are new tier.
TMP_TIER = "/tmp/test_wallet_reserve_price_tier.json"
if os.path.exists(TMP_TIER):
    os.remove(TMP_TIER)
b.PRICE_TIER_FILE = TMP_TIER
b._save_json(TMP_TIER, {"grandfathered": {}, "flipped": {}})

sent = []  # (chat_id, text, reply_markup)


def _send(chat_id, text, reply_markup=None, parse_mode=None):
    sent.append((chat_id, text, reply_markup))
    return {"ok": True, "result": {"message_id": len(sent)}}


b.send_message = _send
b.ADMIN_CHAT_ID = ADMIN

USERS = {
    str(CHAT_A): {"first_name": "haranasX", "username": "haranasX"},
    str(CHAT_B): {"first_name": "damsmarlong", "username": "damsmarlong"},
    str(CHAT_C): {"first_name": "bananayumy", "username": "bananayumy"},
    str(CHAT_D): {"first_name": "Plotarun", "username": "Plotarun"},
}
b.load_users = lambda: dict(USERS)


def seed_wallet(entries):
    """entries: {chat_id: balance}. Writes balances.json directly."""
    b._save_json(TMP_BAL, {"users": {str(k): {"balance": v,
                                              "updated_at": 1796320000}
                                     for k, v in entries.items()},
                           "debits": {}, "credited_txids": []})


def set_mm(balance, ok=True):
    b.mm_get_account = lambda: {"ok": ok,
                                "json": {"data": {"balance": balance}}}


def reset_run():
    sent.clear()
    b._LAST_WALLET_RESERVE_WARN_AT[0] = 0


# ================= A. reserve math (per-tier, Sendy 6 Des 2026) =================
check("A1: saldo 0 -> ekuivalen 0", b._wallet_modal_equivalent(0, "new") == 0)
check("A2: baru 1350 -> 1013 (1 Hari kupon 150/200)",
      b._wallet_modal_equivalent(1350, "new") == 1013)
check("A3: baru 1351 -> 1014 (dibulatkan ke atas)",
      b._wallet_modal_equivalent(1351, "new") == 1014)
check("A4: worst pair baru = 1 Hari kupon (150, 200)",
      b._wallet_worst_modal_paid_pair("new") == (150, 200))
check("A5: worst pair lama = Hotmail kupon (800, 946)",
      b._wallet_worst_modal_paid_pair("old") == (800, 946))
check("A6: lama 1106 -> 936 (Hotmail kupon 800/946)",
      b._wallet_modal_equivalent(1106, "old") == 936)
check("A7: baru 4212 -> 3159 (ceil 4212*150/200)",
      b._wallet_modal_equivalent(4212, "new") == 3159)
check("A8: lama 4212 -> 3562 (ceil 4212*800/946)",
      b._wallet_modal_equivalent(4212, "old") == 3562)
check("A9: entries baru 1350+1350 -> 2026",
      b._wallet_reserve_required_entries([(CHAT_A, 1350), (CHAT_B, 1350)]) == 2026)
check("A10: paid per akun baru: GXP promo 1350; lama: GXP 1350 + 7% modal; "
      "Hotmail kupon baru 1080 / lama 946",
      b._paid_price_per_account("gxp_gpy", "new") == 1350
      and b._paid_price_per_account("gxp_gpy", "old") == 1420
      and b._paid_price_per_account("hotmail", "new") == 1080
      and b._paid_price_per_account("hotmail", "old") == 946)

# ================= B. summary =================
reset_run()
seed_wallet({CHAT_A: 4212, CHAT_B: 4211, CHAT_C: 3785, CHAT_D: 2006})
set_mm(83000)
s = b.wallet_reserve_summary()
check("B1: summary 4 pengguna, total 14214, wajib 10662 (per-tier)",
      s["n_users"] == 4 and s["total"] == 14214 and s["required"] == 10662,
      repr(s))
check("B2: reseller 83000 -> cukup, kurang 0",
      s["sufficient"] is True and s["shortfall"] == 0
      and s["reseller"] == 83000, repr(s))
set_mm(5000)
s = b.wallet_reserve_summary()
check("B3: reseller 5000 -> kurang 5662",
      s["sufficient"] is False and s["shortfall"] == 5662, repr(s))
# Fallback snapshot kalau API MM gagal.
b.mm_get_account = lambda: {"ok": False, "json": {}}
b.load_balance_snapshot = lambda: 83000
s = b.wallet_reserve_summary()
check("B4: API MM gagal -> pakai snapshot 83000",
      s["reseller"] == 83000 and s["sufficient"] is True, repr(s))
b.mm_get_account = lambda: {"ok": False, "json": {}}
b.load_balance_snapshot = lambda: None
s = b.wallet_reserve_summary()
check("B5: saldo tidak bisa dicek -> reseller None, tidak dinilai kurang",
      s["reseller"] is None and s["sufficient"] is True, repr(s))
set_mm(83000)

# ================= C. screen =================
reset_run()
seed_wallet({CHAT_A: 4212, CHAT_B: 4211, CHAT_C: 3785, CHAT_D: 2006})
set_mm(83000)
b.show_wallet_reserve(ADMIN)
check("C1: layar tampil 1 pesan saat daftar pendek", len(sent) == 1,
      repr(len(sent)))
_text = sent[0][1]
check("C2: layar berisi total, wajib, reseller, status cukup",
      "Total saldo dompet: Rp14.214" in _text
      and "Saldo wajib reseller: Rp10.662" in _text
      and "Saldo reseller sekarang: Rp83.000" in _text
      and "✅ CUKUP" in _text, repr(_text))
check("C3: daftar diurutkan dari saldo terbesar",
      _text.index("@haranasX") < _text.index("@damsmarlong")
      < _text.index("@bananayumy") < _text.index("@Plotarun"),
      repr(_text))
_kb = sent[0][2] or {}
_btns = [(btn.get("text"), btn.get("callback_data"))
         for row in _kb.get("inline_keyboard") or [] for btn in row]
check("C4: tombol kembali ke panel admin ada",
      ("← Kembali ke Panel Admin", "admin_panel") in _btns, repr(_btns))
# Kurang.
reset_run()
set_mm(5000)
b.show_wallet_reserve(ADMIN)
check("C5: layar saat kurang tampil 🚨🚨 KURANG Rp5.662",
      len(sent) == 1 and "🚨🚨 KURANG Rp5.662" in sent[0][1],
      repr(sent))
# Kosong.
reset_run()
seed_wallet({})
set_mm(83000)
b.show_wallet_reserve(ADMIN)
check("C6: tidak ada pengguna bersaldo -> pesan kosong yang jelas",
      len(sent) == 1 and "Belum ada pengguna yang punya saldo dompet" in sent[0][1]
      and "Total saldo dompet: Rp0" in sent[0][1], repr(sent))
# Nama fallback: tanpa username pakai first_name, tanpa itu pakai chat id.
reset_run()
seed_wallet({111: 5000, 222: 3000})
b.load_users = lambda: {"111": {"first_name": "Budi"},
                        "222": {}}
set_mm(83000)
b.show_wallet_reserve(ADMIN)
_text = sent[0][1]
check("C7: label fallback first_name lalu chat id",
      "Budi" in _text and "chat 222" in _text, repr(_text))
b.load_users = lambda: dict(USERS)
# Daftar panjang dipecah jadi beberapa pesan.
reset_run()
seed_wallet({1000000 + i: 100 + i for i in range(150)})
set_mm(83000)
b.show_wallet_reserve(ADMIN)
check("C8: 150 pengguna -> pesan dipecah (>1 pesan)",
      len(sent) > 1, repr(len(sent)))
check("C9: tiap pesan pecahan di bawah batas Telegram",
      all(len(t) <= 3500 for _, t, _ in sent),
      repr([len(t) for _, t, _ in sent]))

# ================= D. warning (throttle 1 jam) =================
reset_run()
seed_wallet({CHAT_A: 4212, CHAT_B: 4211, CHAT_C: 3785, CHAT_D: 2006})
b.load_balance_snapshot = lambda: 5000
b._check_wallet_reserve_warn()
check("D1: saldo kurang -> peringatan terkirim dengan emoji mencolok",
      len(sent) == 1 and sent[0][0] == ADMIN
      and "🚨🚨 SALDO WAJIB KURANG!" in sent[0][1]
      and "KURANG Rp5.662" in sent[0][1], repr(sent))
b._check_wallet_reserve_warn()
check("D2: peringatan kedua dalam 1 jam ditahan (throttle)",
      len(sent) == 1, repr(len(sent)))
b._LAST_WALLET_RESERVE_WARN_AT[0] = time.time() - 3601
b._check_wallet_reserve_warn()
check("D3: setelah 1 jam peringatan terkirim lagi", len(sent) == 2,
      repr(len(sent)))
b.load_balance_snapshot = lambda: 83000
b._LAST_WALLET_RESERVE_WARN_AT[0] = 0
b._check_wallet_reserve_warn()
check("D4: saldo cukup -> tidak ada peringatan", len(sent) == 2,
      repr(len(sent)))
seed_wallet({})
b.load_balance_snapshot = lambda: 0
b._check_wallet_reserve_warn()
check("D5: tidak ada dompet -> tidak ada peringatan", len(sent) == 2,
      repr(len(sent)))

# ================= E. panel button =================
reset_run()
b.mm_get_account = lambda: {"ok": True,
                            "json": {"data": {"balance": 83000,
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
check("E1: tombol 💰 Cadangan Dompet ada di panel admin",
      ("💰 Cadangan Dompet", "admin_wallet") in _btns, repr(_btns))

# ================= F. bonus topup menaikkan cadangan (Sendy, 9 Des 2026) =================
# Bonus masuk saldo dompet -> kewajiban cadangan naik ~75% (tier baru,
# 150/200) sampai ~85% (tier lama, 800/946) dari bonus. Topup 200rb
# (+bonus 10rb = saldo 210rb) wajibnya 157.500 vs 150.000 tanpa bonus.
reset_run()
b.load_orders = lambda: []
check("F1: cadangan tier baru 210rb = 157500, 200rb = 150000",
      b._wallet_modal_equivalent(210000, "new") == 157500
      and b._wallet_modal_equivalent(200000, "new") == 150000)
check("F2: selisih cadangan 7500 = 75% dari bonus 10000",
      b._wallet_modal_equivalent(210000, "new")
      - b._wallet_modal_equivalent(200000, "new") == 7500)
check("F3: cadangan tier lama 535rb = 452432, 500rb = 422833",
      b._wallet_modal_equivalent(535000, "old") == 452432
      and b._wallet_modal_equivalent(500000, "old") == 422833)
_d = (b._wallet_modal_equivalent(535000, "old")
      - b._wallet_modal_equivalent(500000, "old"))
check("F4: selisih cadangan lama 29599 ~ 84,6% dari bonus 35000",
      29000 <= _d <= 30000, repr(_d))
reset_run()
seed_wallet({CHAT_A: 210000})
set_mm(1000000)
s = b.wallet_reserve_summary()
check("F5: summary saldo 210rb (topup 200rb+bonus) -> wajib 157500",
      s["total"] == 210000 and s["required"] == 157500, repr(s))

print()
print("PASS %s, FAIL %s" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED: %s" % FAIL)
    sys.exit(1)

# Pulihkan fungsi asli bot untuk file tes berikutnya.
for _n, _v in _ORIGINALS.items():
    setattr(b, _n, _v)
if os.path.exists(TMP_BAL):
    os.remove(TMP_BAL)
if os.path.exists(TMP_TIER):
    os.remove(TMP_TIER)
