"""Tests for the fixed credit messages and the Order Lagi button
(Sendy, 4 Des 2026). Mock-based, no network, no Telegram.
Run: python3 test_credit_reorder.py

Spec:
- rp() already includes the "Rp" prefix, so credit messages must NOT
  say "Rp%s" with an rp() argument ("RpRp2.006" bug, seen live 4 Des
  2026 00:24-00:31 WIB on buyer + admin messages, full + partial).
- The full-credit buyer message tells the buyer HOW to reuse the
  credit ("order seperti biasa, lalu pilih Bayar pakai Saldo di layar
  bayar") and carries a "Order Lagi" button (callback reorder:<id>).
- handle_reorder rebuilds the same product + quantity as a new order
  (via create_order_and_show_qris, so all gates + promo rules apply)
  and refuses orders that are not refunded or not the buyer's.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b
# Audit mendalam 7 Des 2026, area 5: pin file data ke /tmp supaya
# tes tidak pernah menyentuh file data asli di folder repo.
b.PRICE_TIER_FILE = "/tmp/test_credit_reorder_tier.json"
b.USER_BALANCES_FILE = "/tmp/test_credit_reorder_balances.json"
b.REFERRALS_FILE = "/tmp/test_credit_reorder_referrals.json"

PASS = []
FAIL = []


def check(name, cond, extra=""):
    if cond:
        PASS.append(name)
        print("PASS %s" % name)
    else:
        FAIL.append(name)
        print("FAIL %s %s" % (name, extra))


# ---------- _refund_balance_order_terminal message text ----------
sent = []


def fake_send(chat_id, text, reply_markup=None, parse_mode=None):
    sent.append({"chat_id": chat_id, "text": text,
                 "reply_markup": reply_markup})
    return {"ok": True, "result": {"message_id": 1}}


_orig_send = b.send_message
_orig_refund = b._refund_balance_order
_orig_balance = b.get_user_balance
_orig_load = b.load_orders
_orig_save_one = b.save_one_order

b.send_message = fake_send
b._refund_balance_order = lambda order, amount, reason: True
b.get_user_balance = lambda chat_id: 2006
b.save_one_order = lambda order: None

ORDER_QRIS = {"order_id": "GSB-TEST-001", "buyer_chat_id": 111,
              "buyer_username": "Plotarun", "product": "regular_1d",
              "karuhun_amount": 2006, "manual_total": 2005}


def run_terminal(order, reason):
    sent.clear()
    b.load_orders = lambda: [dict(order)]
    return b._refund_balance_order_terminal(dict(order), reason)


# 1. QRIS-paid full credit (the @Plotarun case).
ok = run_terminal(ORDER_QRIS,
                  "out_of_stock Stok Regular 1 Hari tidak cukup (tersedia 9).")
buyer = sent[0]
admin = sent[1]
check("credit: terminal returns True", ok is True)
check("credit: buyer text has Rp2.006 once, no RpRp",
      "Rp2.006" in buyer["text"] and "RpRp" not in buyer["text"],
      repr(buyer["text"]))
check("credit: buyer text explains how to reuse the balance",
      "Bayar pakai Saldo" in buyer["text"] and "layar bayar" in buyer["text"],
      repr(buyer["text"]))
check("credit: buyer message carries Order Lagi button",
      buyer["reply_markup"] is not None
      and any(item.get("callback_data") == "reorder:GSB-TEST-001"
              for row in buyer["reply_markup"]["inline_keyboard"]
              for item in row)
      and any(item.get("text") == "🛒 Order Lagi"
              for row in buyer["reply_markup"]["inline_keyboard"]
              for item in row),
      repr(buyer["reply_markup"]))
check("credit: admin text has Rp2.006 once, no RpRp",
      "Rp2.006" in admin["text"] and "RpRp" not in admin["text"],
      repr(admin["text"]))

# 2. Balance-paid full credit.
ORDER_BAL = {"order_id": "GSB-TEST-002", "buyer_chat_id": 222,
             "buyer_username": "damsmarlong", "product": "regular_1d",
             "paid_via_balance": True, "balance_paid": 4210,
             "manual_total": 4210}
b.get_user_balance = lambda chat_id: 4211
ok = run_terminal(ORDER_BAL, "out_of_stock (tersedia 9).")
buyer = sent[0]
check("credit: balance-paid buyer text has Rp4.210, no RpRp",
      "Rp4.210" in buyer["text"] and "RpRp" not in buyer["text"],
      repr(buyer["text"]))
check("credit: balance-paid buyer text says money is back in saldo",
      "sudah kembali ke saldo kamu" in buyer["text"], repr(buyer["text"]))
check("credit: balance-paid message also has Order Lagi button",
      buyer["reply_markup"] is not None
      and any(item.get("callback_data") == "reorder:GSB-TEST-002"
              for row in buyer["reply_markup"]["inline_keyboard"]
              for item in row),
      repr(buyer["reply_markup"]))

# 3. Pre-order cancelled by supplier (different wording, same fixes).
ORDER_PO = {"order_id": "GSB-TEST-003", "buyer_chat_id": 333,
            "buyer_username": "Kyc404", "product": "gxp_gpy",
            "karuhun_amount": 29100, "manual_total": 29100}
b.get_user_balance = lambda chat_id: 29100
ok = run_terminal(ORDER_PO, "pre-order dibatalkan admin supplier")
buyer = sent[0]
check("credit: po-cancel text mentions dibatalkan, no RpRp",
      "dibatalkan" in buyer["text"] and "RpRp" not in buyer["text"]
      and "Rp29.100" in buyer["text"], repr(buyer["text"]))

b.send_message = _orig_send
b._refund_balance_order = _orig_refund
b.get_user_balance = _orig_balance
b.load_orders = _orig_load
b.save_one_order = _orig_save_one

# ---------- handle_reorder ----------
calls = {"create": [], "draft": None, "sent": []}


def fake_create(chat_id, username):
    calls["create"].append((chat_id, username))


def fake_set_state(chat_id, input_state=None, draft=None):
    if draft is not None:
        calls["draft"] = draft


b.create_order_and_show_qris = fake_create
b.set_state = fake_set_state
b.send_message = lambda chat_id, text, reply_markup=None, parse_mode=None: \
    calls["sent"].append(text) or {"ok": True}

OLD = {"order_id": "GSB-OLD-001", "buyer_chat_id": 111,
       "buyer_username": "Plotarun", "product": "regular_1d",
       "quantity": 10, "tipe": "acak", "status": "refunded"}


def run_reorder(chat_id, order_id, orders):
    calls["create"] = []
    calls["draft"] = None
    calls["sent"] = []
    b.load_orders = lambda: [dict(o) for o in orders]
    b.handle_reorder(chat_id, "Plotarun", order_id)


run_reorder(111, "GSB-OLD-001", [OLD])
check("reorder: refunded order builds same product + qty draft",
      calls["draft"] == {"product": "regular_1d", "quantity": 10,
                         "dur": "1", "tipe": "acak"},
      repr(calls["draft"]))
check("reorder: refunded order calls create_order_and_show_qris",
      calls["create"] == [(111, "Plotarun")], repr(calls["create"]))

run_reorder(111, "GSB-OLD-001", [dict(OLD, status="done")])
check("reorder: done order is refused, no create call",
      calls["create"] == []
      and any("tidak bisa diorder lagi" in t for t in calls["sent"]),
      repr(calls["sent"]))

run_reorder(111, "GSB-OLD-001", [])
check("reorder: missing order is refused, no create call",
      calls["create"] == []
      and any("tidak ditemukan" in t for t in calls["sent"]),
      repr(calls["sent"]))

run_reorder(999, "GSB-OLD-001", [OLD])
check("reorder: another buyer's order is refused, no create call",
      calls["create"] == []
      and any("tidak ditemukan" in t for t in calls["sent"]),
      repr(calls["sent"]))

run_reorder(111, "GSB-OLD-001",
            [dict(OLD, product="gxp_gpy", quantity=20, tipe="urut")])
check("reorder: GXP draft keeps product + qty, dur empty",
      calls["draft"] == {"product": "gxp_gpy", "quantity": 20,
                         "dur": "", "tipe": "urut"}
      and calls["create"] == [(111, "Plotarun")],
      repr(calls["draft"]))

b.load_orders = _orig_load

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
