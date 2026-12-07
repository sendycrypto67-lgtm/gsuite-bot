"""Tests for Promo Kilat / voucher scope "all" (Sendy 7 Des 2026):
KILAT15 15%, min 20 akun, berlaku 3 jam, scope all (semua pengguna,
lama maupun baru). Voucher lama tetap scope "new" (hanya pengguna
baru), cap persen 15% tetap dijepit.

Mock-based, no RDP, no network, no Telegram, no bot live. Semua file
data yang dibaca kode dipin ke fixture /tmp dan dipulihkan di akhir
(pelajaran insiden price_tier.json 6 Des 2026: pin SEMUA file, bukan
cuma satu). Run: python3 test_flash_sale.py
"""
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b
import flash_sale as fs

PASS = []
FAIL = []


def check(name, ok, extra=""):
    if ok:
        PASS.append(name)
        print("PASS %s" % name)
    else:
        FAIL.append(name)
        print("FAIL %s %s" % (name, extra))


NEW = 111111
OLD = 222222
ADMIN = 581445854

TMP = "/tmp/test_flash_sale"
_FILES = {
    "PRICE_TIER_FILE": TMP + "_price_tier.json",
    "USER_BALANCES_FILE": TMP + "_balances.json",
    "ORDERS_FILE": TMP + "_orders.json",
    "VOUCHERS_FILE": TMP + "_vouchers.json",
    "POINTS_FILE": TMP + "_points.json",
    "REFERRALS_FILE": TMP + "_referrals.json",
    "SUBSCRIPTIONS_FILE": TMP + "_subscriptions.json",
    "STOCK_CEILING_FILE": TMP + "_ceiling.json",
    "DOMAIN_CAP_FILE": TMP + "_domain_caps.json",
    "STOCK_WATCHLIST_FILE": TMP + "_watchlist.json",
    "LOG_FILE": TMP + "_bot.log",
    "PREFS_FILE": TMP + "_prefs.json",
    "STATES_FILE": TMP + "_states.json",
    "USERS_FILE": TMP + "_users.json",
    "STOCK_FILE": TMP + "_stock.json",
}
_ORIG = {k: getattr(b, k) for k in _FILES}
for _k, _v in _FILES.items():
    setattr(b, _k, _v)


def done_order(cid, pid="regular_7d", qty=50):
    return {"order_id": "GSB-DONE-%s" % cid, "buyer_chat_id": cid,
            "product": pid, "product_name": pid, "quantity": qty,
            "status": "done", "pay_total": 39000, "manual_total": 39000,
            "modal_total": 27500, "created_at": int(time.time())}


def reset_files():
    for p in list(_FILES.values()):
        for suf in ("", ".bak"):
            if os.path.exists(p + suf):
                os.remove(p + suf)
    with open(_FILES["ORDERS_FILE"], "w", encoding="utf-8") as f:
        json.dump([done_order(OLD)], f)


def install_stubs():
    b.send_message = lambda *a, **k: {"ok": True}
    b.tg_call = lambda *a, **k: {"ok": True}
    b.track_user = lambda *a, **k: None
    b.log = lambda *a, **k: None


def set_expires(code, expires_at):
    data = b._load_vouchers()
    for v in data.get("vouchers") or []:
        if str(v.get("code") or "").upper() == code:
            v["expires_at"] = int(expires_at)
    b._save_vouchers(data)


# ================= A. scope default "new": perilaku lama =================
reset_files()
install_stubs()
v, note = b.voucher_create(ADMIN, "HEMAT10", 10, 20, 30, 0)
check("A1 voucher tanpa scope tersimpan scope=new (default)",
      v is not None and v.get("scope") == "new", repr(v))
check("A2 scope new: pengguna baru berlaku",
      b.voucher_applies("HEMAT10", "regular_1d", 20, NEW))
check("A3 scope new: pengguna lama (sudah done) tetap ditolak",
      not b.voucher_applies("HEMAT10", "regular_1d", 20, OLD))

# ================= B. scope "all": KILAT15 terima lama + baru =================
reset_files()
install_stubs()
v, note = b.voucher_create(ADMIN, "KILAT15", 15, 20, 1, 0, scope="all")
check("B1 KILAT15 scope all tersimpan (15%, min 20)",
      v is not None and v.get("scope") == "all" and v.get("pct") == 15
      and v.get("min_qty") == 20, repr(v))
check("B2 scope all: pengguna lama berlaku",
      b.voucher_applies("KILAT15", "regular_1d", 20, OLD))
check("B3 scope all: pengguna baru berlaku",
      b.voucher_applies("KILAT15", "regular_1d", 20, NEW))
check("B4 scope all: qty di bawah min tetap ditolak",
      not b.voucher_applies("KILAT15", "regular_1d", 10, OLD))
check("B5 scope all: GXP tetap tidak ikut voucher",
      not b.voucher_applies("KILAT15", "gxp_gpy", 20, OLD))
check("B6 scope all: kode tidak ada tetap ditolak",
      not b.voucher_applies("TIDAKADA", "regular_1d", 20, OLD))

# ================= C. scope all: cek lain tetap berlaku =================
reset_files()
install_stubs()
b.voucher_create(ADMIN, "KILAT15", 15, 20, 1, 0, scope="all")
data = b._load_vouchers()
data["vouchers"][0]["used_by"] = [OLD]
b._save_vouchers(data)
check("C1 scope all: sudah pernah pakai tetap ditolak",
      not b.voucher_applies("KILAT15", "regular_1d", 20, OLD)
      and b.voucher_applies("KILAT15", "regular_1d", 20, NEW))
reset_files()
install_stubs()
b.voucher_create(ADMIN, "KILAT15", 15, 20, 1, 1, scope="all")
data = b._load_vouchers()
data["vouchers"][0]["uses"] = 1
b._save_vouchers(data)
check("C2 scope all: kuota maks tercapai tetap ditolak",
      not b.voucher_applies("KILAT15", "regular_1d", 20, OLD))
reset_files()
install_stubs()
v2, _n2 = b.voucher_create(ADMIN, "KILAT15", 15, 20, 1, 0, scope="all")
check("C3 duplikat KILAT15 ditolak (idempotent, tidak ada dobel)",
      b.voucher_create(ADMIN, "KILAT15", 15, 20, 1, 0,
                       scope="all")[0] is None
      and len(b._load_vouchers().get("vouchers") or []) == 1)

# ================= D. voucher 3 jam mati sesudah kedaluwarsa =================
reset_files()
install_stubs()
v, _n = b.voucher_create(ADMIN, "KILAT15", 15, 20, 1, 0, scope="all")
_expires = int(v["dibuat"]) + 3 * 3600
set_expires("KILAT15", _expires)
check("D1 KILAT15 dipendekkan ke 3 jam (bukan 1 hari)",
      b._voucher_by_code("KILAT15")["expires_at"] == _expires)
_orig_time = time.time
try:
    time.time = lambda: _expires - 60
    _before = (b.voucher_applies("KILAT15", "regular_1d", 20, OLD)
               and b.voucher_applies("KILAT15", "regular_1d", 20, NEW))
    time.time = lambda: _expires + 1
    _after = (not b.voucher_applies("KILAT15", "regular_1d", 20, OLD)
              and not b.voucher_applies("KILAT15", "regular_1d", 20, NEW))
finally:
    time.time = _orig_time
check("D2 1 menit sebelum habis: lama + baru masih berlaku", _before)
check("D3 1 detik sesudah 3 jam: lama + baru mati", _after)
check("D4 time.time dipulihkan sesudah mock",
      time.time is _orig_time)

# ================= E. cap 15% tetap dijepit =================
reset_files()
install_stubs()
v, note = b.voucher_create(ADMIN, "KILAT15", 50, 20, 1, 0, scope="all")
check("E1 persen 50% scope all dijepit ke 15%",
      v is not None and v.get("pct") == 15 and "15%" in note, note)
v, note = b.voucher_create(ADMIN, "KILAT99", 99, 20, 1, 0)
check("E2 persen 99% scope default dijepit ke 15% + scope new",
      v is not None and v.get("pct") == 15 and v.get("scope") == "new")
v, note = b.voucher_create(ADMIN, "ANEH", 10, 20, 1, 0, scope="semua")
check("E3 scope tidak dikenal jatuh ke new (aman)",
      v is not None and v.get("scope") == "new", repr(v))

# ================= F. voucher lama tanpa field scope = "new" =================
reset_files()
install_stubs()
data = {"vouchers": [{"code": "LAMA10", "pct": 10, "min_qty": 20,
                      "expires_at": int(time.time()) + 86400,
                      "max_uses": 0, "uses": 0, "used_by": [],
                      "status": "aktif", "dibuat": int(time.time()),
                      "dibuat_oleh": ADMIN}]}
b._save_vouchers(data)
check("F1 voucher lama tanpa scope: pengguna baru berlaku",
      b.voucher_applies("LAMA10", "regular_1d", 20, NEW))
check("F2 voucher lama tanpa scope: pengguna lama ditolak (= new)",
      not b.voucher_applies("LAMA10", "regular_1d", 20, OLD))

# ================= G. teks + konstanta flash_sale.py =================
check("G1 flash_sale: kode/persen/min/durasi/scope sesuai tugas",
      fs.CODE == "KILAT15" and fs.PCT == 15 and fs.MIN_QTY == 20
      and fs.DURATION_SECONDS == 3 * 3600 and fs.SCOPE == "all")
check("G2 teks broadcast sebut KILAT15 + hemat 15%",
      "KILAT15" in fs.TEXT and "15%" in fs.TEXT)
check("G3 teks tanpa kata aku (batas kata), tanpa em-dash, tanpa minimal",
      "aku" not in re.findall(r"[A-Za-z]+", fs.TEXT.lower())
      and "\u2014" not in fs.TEXT and "minimal" not in fs.TEXT.lower())
check("G4 teks tanpa nominal harga (tanpa Rp / angka rupiah)",
      "Rp" not in fs.TEXT and "rupiah" not in fs.TEXT.lower())
check("G5 teks sebut cuma 3 jam + pengguna lama juga bisa",
      "3 jam" in fs.TEXT and "sudah pernah order juga bisa pakai" in fs.TEXT)
check("G6 docstring skrip tulis jadwal 12 Des 2026 + tiap tgl 25",
      "12 Des 2026" in (fs.__doc__ or "")
      and "tanggal 25" in (fs.__doc__ or ""))

# restore module-level file paths
for _k, _v in _ORIG.items():
    setattr(b, _k, _v)
reset_files()

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
