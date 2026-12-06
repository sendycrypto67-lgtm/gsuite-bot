"""Tests for the price-increase broadcast script (Sendy 6 Dec 2026
~20:10 WIB): the broadcast must NOT be sent to users still on old
prices (tier old / grandfathered). Mock-based, no network, no
Telegram, nothing is ever sent. Run: python3 test_price_increase_broadcast.py
"""
import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

_spec = importlib.util.spec_from_file_location(
    "price_broadcast",
    os.path.join(os.path.dirname(os.path.abspath(__file__)),
                 "send_price_increase_broadcast.py"))
mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mod)

PASS = []
FAIL = []


def check(name, cond, extra=""):
    if cond:
        PASS.append(name)
        print("PASS %s" % name)
    else:
        FAIL.append(name)
        print("FAIL %s %s" % (name, extra))


# ---------- exact text (Sendy ~20:09 WIB, no nominal prices) ----------
check("B1 teks broadcast persis (tanpa nominal harga)",
      mod.TEXT == ("🙏 Halo semuanya, mohon maaf sebelumnya dari bot kami.\n"
                   "\n"
                   "Mulai hari ini ada kenaikan harga GSuite, karena biaya "
                   "perawatan server dan biaya operasional bot kami yang terus "
                   "berjalan. Kenaikan ini supaya pelayanan kami ke depannya "
                   "semakin lancar tanpa hambatan.\n"
                   "\n"
                   "Terima kasih atas pengertian dan dukungan kalian semua. "
                   "Ketik /start untuk lihat harga terbaru 👇"))
check("B2 teks tidak menyebut nominal harga apa pun",
      "Rp" not in mod.TEXT and "200" not in mod.TEXT
      and "240" not in mod.TEXT)

# ---------- recipient split ----------
_tiers = {"111": "new", "222": "old", "333": "new", "444": "old"}


def _tier_of(cid):
    return _tiers[str(cid)]


rec, exc = mod.split_recipients(["111", "222", "333", "444"], _tier_of)
check("B3 penerima = hanya tier new",
      rec == ["111", "333"], "got %s" % rec)
check("B4 dikecualikan = tier old + alasan",
      exc == [("222", "tier old (grandfathered, saldo >= 200)"),
              ("444", "tier old (grandfathered, saldo >= 200)")],
      "got %s" % exc)
rec, exc = mod.split_recipients([], _tier_of)
check("B5 daftar kosong -> penerima dan dikecualikan kosong",
      rec == [] and exc == [])
rec, exc = mod.split_recipients(["111", "333"], _tier_of)
check("B6 semua tier new -> tidak ada yang dikecualikan",
      rec == ["111", "333"] and exc == [])

# ---------- split uses the same tier rule as the bot ----------
TMP_TIER = "/tmp/test_price_bc_tier.json"
TMP_BAL = "/tmp/test_price_bc_balances.json"
for p in (TMP_TIER, TMP_BAL):
    if os.path.exists(p):
        os.remove(p)
_ORIG_TIER, _ORIG_BAL = b.PRICE_TIER_FILE, b.USER_BALANCES_FILE
b.PRICE_TIER_FILE = TMP_TIER
b.USER_BALANCES_FILE = TMP_BAL
b._save_price_tier({"grandfathered": {"222": True, "444": True},
                    "flipped": {}})
bals = b._load_balances()
bals.setdefault("users", {})["222"] = {"balance": 500}
bals.setdefault("users", {})["444"] = {"balance": 100}
b._save_json(b.USER_BALANCES_FILE, bals)
rec, exc = mod.split_recipients(
    ["111", "222", "333", "444"],
    lambda cid: b._price_tier_no_flip(int(cid)))
check("B7 aturan tier bot: 222 old (saldo 500) dikecualikan, "
      "444 new (saldo 100) ikut, 111/333 new ikut",
      rec == ["111", "333", "444"] and len(exc) == 1
      and exc[0][0] == "222", "got rec=%s exc=%s" % (rec, exc))
b.PRICE_TIER_FILE = _ORIG_TIER
b.USER_BALANCES_FILE = _ORIG_BAL
for p in (TMP_TIER, TMP_BAL):
    if os.path.exists(p):
        os.remove(p)

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
