"""Cek harga modal supplier harian (Sendy 16 Des 2026)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b
b.PRICE_CHECK_STATE_FILE = "/tmp/test_price_check_state.json"
b.PAUSED_FILE = "/tmp/test_price_check_paused.json"
for f in (b.PRICE_CHECK_STATE_FILE, b.PAUSED_FILE):
    try: os.remove(f)
    except OSError: pass
sent = []
b.send_message = lambda cid, text, **kw: sent.append((cid, text))
PASS = []
def check(name, cond):
    PASS.append(cond); print(("PASS " if cond else "FAIL ") + name)
def prod(pid, modal):
    return {"id": pid, "name": pid, "price_per_account": modal,
            "stock": 100, "available": True}
# harga sama -> diam
check("harga sama diam", b.check_supplier_prices([prod("gxp_gpy", 1500)]) == [] and not sent)
# naik tapi masih untung -> alert sekali, tidak jeda
ch = b.check_supplier_prices([prod("gxp_gpy", 1600)])
check("modal naik terdeteksi", len(ch) == 1 and ch[0]["old_modal"] == 1500 and ch[0]["new_modal"] == 1600)
check("alert admin terkirim", len(sent) == 1 and "BERUBAH" in sent[0][1])
check("tidak dijeda saat masih untung", not b.is_paused("gxp_gpy"))
check("alert tidak berulang", b.check_supplier_prices([prod("gxp_gpy", 1600)]) == [] and len(sent) == 1)
# naik sampai rugi sesudah diskon -> jeda
ch = b.check_supplier_prices([prod("regular_1d", 220)])
check("modal rugi terdeteksi", len(ch) == 1 and ch[0]["paused"] is True)
check("produk rugi dijeda", b.is_paused("regular_1d"))
# kembali normal -> state bersih
check("harga normal lagi diam", b.check_supplier_prices([prod("gxp_gpy", 1500)]) == [])
print("PASS %d FAIL %d" % (sum(PASS), len(PASS) - sum(PASS)))
sys.exit(0 if all(PASS) else 1)
