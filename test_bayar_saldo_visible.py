"""Tests for the always-visible "Bayar pakai Saldo" payment screen
(Sendy, 6 Des 2026 03:27 WIB, "Ya, pasang"). Mock-based, no network,
no Telegram. Run: python3 test_bayar_saldo_visible.py

Spec (preview_bayar_saldo_cukup.png / preview_bayar_saldo_kurang.png):
- Bagian saldo SELALU tampil di layar Pilih Cara Bayar.
- Saldo cukup (saldo >= tagihan = manual_total): teks saldo + tombol
  hijau "Bayar pakai Saldo — RpX" PALING ATAS, di atas QRIS Otomatis;
  blok saldo di teks juga SEBELUM blok QRIS.
- Saldo kurang (termasuk Rp0): teks saldo + kekurangan
  ("Saldo kurang RpX untuk bayar pakai saldo. Top up dulu, atau
  bayar QRIS.") + tombol biru "Top Up Saldo" (callback "saldo",
  layar Saldo Saya yang sudah ada); tombol Bayar pakai Saldo TIDAK ada.
- Yang lain TIDAK berubah: baris QRIS/Manual/Crypto/Batalkan, blok
  PRE-ORDER, harga/tagihan, logika pay_with_balance.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

# Audit mendalam kedua 7 Des 2026: pin file data ke /tmp supaya
# tes tidak pernah membaca/menulis data live (REFERRALS_FILE ditulis
# kupon_aktif saat menemukan kupon kedaluwarsa; PRICE_TIER_FILE
# dihapus 9 Des 2026 bersama mesin tier).
_PIN_REF = "/tmp/test_bayar_saldo_visible_referrals.json"
for _pf in (_PIN_REF,):
    try:
        os.remove(_pf)
    except Exception:
        pass
b.REFERRALS_FILE = _PIN_REF
b.KARUHUN_PROVIDER_FILE = "/tmp/test_bayar_saldo_provider.json"
b.set_karuhun_provider("shopee:panamun")

PASS = []
FAIL = []


def check(name, cond, extra=""):
    if cond:
        PASS.append(name)
        print("PASS %s" % name)
    else:
        FAIL.append(name)
        print("FAIL %s %s" % (name, extra))


# ---------- stubs ----------
sent = []
_bal = {"v": 0}
_dyn = {"v": True}


def fake_send(chat_id, text, reply_markup=None, parse_mode=None):
    sent.append({"chat_id": chat_id, "text": text,
                 "reply_markup": reply_markup})
    return {"ok": True, "result": {"message_id": len(sent)}}


b.send_message = fake_send
b.save_orders = lambda orders: None
b.get_user_balance = lambda chat_id: _bal["v"]
b.is_dynamic_enabled = lambda: _dyn["v"]
b.is_manual_qris_paused = lambda: False


def make_order(is_po=False):
    o = {"order_id": "GSB-TEST-1", "buyer_chat_id": 111,
         "product": "regular_1d", "product_name": "Regular 1 Hari",
         "quantity": 10, "pay_total": 2400, "manual_total": 2400,
         "sell_total": 2400, "status": "awaiting_payment_choice"}
    if is_po:
        o["is_po"] = True
    return o


def show(balance, is_po=False, manual=False, crypto=False, dynamic=True):
    _bal["v"] = balance
    _dyn["v"] = dynamic
    b.MANUAL_QRIS_ENABLED = manual
    b.PAY2328_ENABLED = crypto
    sent.clear()
    o = make_order(is_po=is_po)
    b.show_payment_choice(111, o, [o])
    return sent[-1]["text"], sent[-1]["reply_markup"]


def buttons(kb):
    out = []
    for row in (kb or {}).get("inline_keyboard") or []:
        for btn in row:
            out.append((btn.get("text"), btn.get("callback_data"),
                        btn.get("style")))
    return out


# ---------- A. saldo cukup ----------
text, kb = show(5000)
btns = buttons(kb)
check("A1 cukup: teks saldo + tombol saldo tampil",
      "💰 Saldo kamu: Rp5.000" in text
      and "💰 Bayar pakai Saldo — Rp2.400 (langsung diproses, tanpa QRIS)" in text,
      text)
check("A2 cukup: blok saldo SEBELUM blok QRIS di teks",
      text.index("💰 Saldo kamu") < text.index("QRIS 1"), text)
check("A3 cukup: tombol saldo hijau PALING ATAS sebelum QRIS",
      btns[0] == ("💰 Bayar pakai Saldo — Rp2.400", "pay:balance:GSB-TEST-1", "success")
      and btns[1][0].startswith("✦ QRIS 1"),
      repr(btns))
check("A4 cukup: tidak ada tombol Top Up Saldo",
      not any(t == "💰 Top Up Saldo" for t, _, _ in btns), repr(btns))
check("A5 cukup: teks persis seperti preview",
      text == ("✦ Pilih Cara Bayar\n"
               "\n"
               "Pesanan: GSB-TEST-1\n"
               "Produk: Regular 1 Hari - 10 akun\n"
               "\n"
               "💰 Saldo kamu: Rp5.000\n"
               "💰 Bayar pakai Saldo — Rp2.400 (langsung diproses, tanpa QRIS)\n"
               "\n"
               "<s>✦ QRIS 1 — Rp2.400 (dijeda)\n"
               "Saat ini dijeda, belum bisa dipakai.</s>\n"
               "\n"
               "✦ QRIS 2 — Rp2.400\n"
               "Bayar sekali, akun langsung dibuat otomatis setelah bayar, tanpa kirim bukti."),
      repr(text))

# ---------- B. saldo kurang ----------
text, kb = show(1000)
btns = buttons(kb)
check("B1 kurang: teks saldo + kekurangan tampil",
      "💰 Saldo kamu: Rp1.000" in text
      and "Saldo kurang Rp1.400 untuk bayar pakai saldo. Top up dulu, atau bayar QRIS." in text,
      text)
check("B2 kurang: blok saldo SEBELUM blok QRIS di teks",
      text.index("💰 Saldo kamu") < text.index("QRIS 1"), text)
check("B3 kurang: tombol Bayar pakai Saldo TIDAK ada",
      not any(cb == "pay:balance:GSB-TEST-1" for _, cb, _ in btns),
      repr(btns))
check("B4 kurang: tombol Top Up Saldo biru, callback saldo",
      ("💰 Top Up Saldo", "saldo", "primary") in btns, repr(btns))
check("B5 kurang: urutan tombol QRIS dulu, baru Top Up, lalu Batalkan",
      [t for t, _, _ in btns] == ["💰 Top Up Saldo",
                                  "✦ QRIS 1 — Rp2.400 (dijeda)",
                                  "✦ QRIS 2 — Rp2.400", "❌ Batalkan"],
      repr(btns))
check("B6 kurang: teks persis seperti preview",
      text == ("✦ Pilih Cara Bayar\n"
               "\n"
               "Pesanan: GSB-TEST-1\n"
               "Produk: Regular 1 Hari - 10 akun\n"
               "\n"
               "💰 Saldo kamu: Rp1.000\n"
               "Saldo kurang Rp1.400 untuk bayar pakai saldo. Top up dulu, atau bayar QRIS.\n"
               "\n"
               "<s>✦ QRIS 1 — Rp2.400 (dijeda)\n"
               "Saat ini dijeda, belum bisa dipakai.</s>\n"
               "\n"
               "✦ QRIS 2 — Rp2.400\n"
               "Bayar sekali, akun langsung dibuat otomatis setelah bayar, tanpa kirim bukti."),
      repr(text))

# ---------- C. saldo Rp0 ----------
text, kb = show(0)
btns = buttons(kb)
check("C1 Rp0: teks saldo Rp0 + kekurangan penuh tampil",
      "💰 Saldo kamu: Rp0" in text
      and "Saldo kurang Rp2.400 untuk bayar pakai saldo. Top up dulu, atau bayar QRIS." in text,
      text)
check("C2 Rp0: tombol Top Up ada, tombol Bayar pakai Saldo tidak ada",
      ("💰 Top Up Saldo", "saldo", "primary") in btns
      and not any(cb == "pay:balance:GSB-TEST-1" for _, cb, _ in btns),
      repr(btns))

# ---------- D. order PO ----------
text, kb = show(5000, is_po=True)
btns = buttons(kb)
check("D1 PO cukup: blok PRE-ORDER tetap ada + tombol saldo paling atas",
      "PRE-ORDER: akun belum ada, bot antrekan dulu." in text
      and btns[0][0].startswith("💰 Bayar pakai Saldo"), repr((text, btns)))
text, kb = show(1000, is_po=True)
btns = buttons(kb)
check("D2 PO kurang: blok PRE-ORDER tetap ada + tombol Top Up ada",
      "PRE-ORDER: akun belum ada, bot antrekan dulu." in text
      and ("💰 Top Up Saldo", "saldo", "primary") in btns,
      repr((text, btns)))

# ---------- E. baris lain tidak berubah ----------
text, kb = show(5000, manual=True)
btns = buttons(kb)
check("E1 cukup + Manual nyala: baris Manual tetap ada setelah QRIS",
      ("◈ QRIS Manual — Rp2.400", "pay:manual:GSB-TEST-1", "primary") in btns
      and [t for t, _, _ in btns].index("◈ QRIS Manual — Rp2.400") == 3,
      repr(btns))
check("E2 cukup + Manual nyala: teks Manual tetap ada",
      "◈ QRIS Manual — Rp2.400" in text and "Lebih murah" in text, text)
text, kb = show(1000, manual=True, crypto=True)
btns = buttons(kb)
check("E3 kurang + Manual + Crypto: semua baris tetap ada, urutan QRIS, Top Up, Manual, Crypto, Batalkan",
      [t for t, _, _ in btns] == ["💰 Top Up Saldo",
                                  "✦ QRIS 1 — Rp2.400 (dijeda)",
                                  "✦ QRIS 2 — Rp2.400",
                                  "◈ QRIS Manual — Rp2.400",
                                  "🪙 Crypto USDT/USDC",
                                  "❌ Batalkan"],
      repr(btns))
check("E4 kurang + Crypto: teks Crypto tetap ada",
      "🪙 Crypto — USDT / USDC" in text, text)
text, kb = show(5000, dynamic=False)
btns = buttons(kb)
check("E5 cukup + QRIS dijeda: tombol saldo tetap paling atas, QRIS (dijeda) biru di bawahnya",
      btns[0] == ("💰 Bayar pakai Saldo — Rp2.400", "pay:balance:GSB-TEST-1", "success")
      and btns[1] == ("✦ QRIS 1 — Rp2.400 (dijeda)", "pay:qris1_paused:GSB-TEST-1", None)
      and btns[2] == ("✦ QRIS 2 — Rp2.400 (dijeda)", "pay:qris2_paused:GSB-TEST-1", None),
      repr(btns))
check("E6 cukup: Batalkan tetap terakhir dan merah",
      btns[-1] == ("❌ Batalkan", "batalkan", "danger"), repr(btns))

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
