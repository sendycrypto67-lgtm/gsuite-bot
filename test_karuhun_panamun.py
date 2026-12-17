"""QRIS 1 Bahan Garapan dijeda, QRIS 2 Panamun aktif (Sendy, 17 Des 2026).
Mock-only: no network, no Telegram, no second bot instance.
Run: python3 test_karuhun_panamun.py
"""
import os
import sys
import tempfile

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


_tmp = tempfile.mkdtemp(prefix="panamun_test_")
b.KARUHUN_PROVIDER_FILE = os.path.join(_tmp, "karuhun_provider.json")
b.MANUAL_QRIS_ENABLED = False
b.PAY2328_ENABLED = False
b.is_dynamic_enabled = lambda: True
b.get_user_balance = lambda chat_id: 0
b.save_orders = lambda orders: None

check("choices include panamun", "shopee:panamun" in b.KARUHUN_PROVIDER_CHOICES)
check("choices keep bahan garapan", "shopee:shopee-1" in b.KARUHUN_PROVIDER_CHOICES)
check("name panamun", b.KARUHUN_PROVIDER_NAMES.get("shopee:panamun") == "ShopeePay Panamun")
check("set panamun", b.set_karuhun_provider("shopee:panamun") is True)
check("get panamun", b.get_karuhun_provider() == "shopee:panamun")


def payment_screen():
    sent = []
    b.send_message = lambda chat_id, text, reply_markup=None, parse_mode=None, **kw: (
        sent.append((text, reply_markup)) or {"ok": True, "result": {"message_id": 1}})
    order = {"order_id": "GSB-TEST-PANAMUN", "product_name": "GSuite Regular 1 Hari",
             "quantity": 50, "pay_total": 12000, "manual_total": 12000}
    b.show_payment_choice(111, order, [order])
    text, kb = sent[0]
    buttons = [btn for row in kb["inline_keyboard"] for btn in row]
    return text, buttons


text, buttons = payment_screen()
check("panamun active: QRIS 1 dijeda memudar",
      "<s>✦ QRIS 1" in text and "QRIS 1 — Rp12.000 (dijeda)" in text, text)
check("panamun active: QRIS 2 aktif",
      "✦ QRIS 2 — Rp12.000\n" in text and "QRIS 2 — Rp12.000 (dijeda)" not in text, text)
_q1 = [x for x in buttons if "QRIS 1" in x["text"]]
_q2 = [x for x in buttons if "QRIS 2" in x["text"]]
check("QRIS 1 button paused callback, no colour style",
      len(_q1) == 1 and _q1[0].get("callback_data", "").startswith("pay:qris1_paused:")
      and "style" not in _q1[0], str(buttons))
check("QRIS 2 button active green",
      len(_q2) == 1 and _q2[0].get("callback_data", "").startswith("pay:auto:")
      and _q2[0].get("style") == "success", str(buttons))

check("set bahan garapan back", b.set_karuhun_provider("shopee:shopee-1") is True)
text, buttons = payment_screen()
check("bahan garapan active: QRIS 1 aktif, QRIS 2 dijeda memudar",
      "✦ QRIS 1 — Rp12.000\n" in text and "<s>✦ QRIS 2" in text
      and "QRIS 2 — Rp12.000 (dijeda)" in text, text)

# Create transaction pins the active provider onto the order.
b.set_karuhun_provider("shopee:panamun")
captured = {}
b.karuhun_request = lambda method, path, body=None, timeout=30, extra_headers=None: (
    captured.update({"method": method, "path": path, "body": body})
    or {"ok": True, "json": {"data": {}}})
order = {"order_id": "GSB-TEST-PANAMUN", "manual_total": 12000}
b.karuhun_create_transaction(order)
check("create body provider panamun",
      (captured.get("body") or {}).get("provider") == "shopee:panamun", str(captured))
check("order pinned panamun", order.get("karuhun_provider") == "shopee:panamun")

order2 = {"order_id": "GSB-TEST-PANAMUN-2", "manual_total": 12000,
          "karuhun_provider": "gopay:aneh"}
b.karuhun_create_transaction(order2)
check("unknown pinned provider falls back to active panamun",
      order2.get("karuhun_provider") == "shopee:panamun"
      and (captured.get("body") or {}).get("provider") == "shopee:panamun")

print("%d passed, %d failed" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
