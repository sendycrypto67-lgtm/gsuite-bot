"""Tests for wallet reserve / saldo wajib (Sendy, 4 Des 2026 01:45 WIB).
Mock-based, no RDP, no network, no Telegram. Run: python3 test_wallet_reserve.py

Spec (approved Sendy 4 Des 2026 01:47 WIB "Setuju, pasang"; per-tier
6 Des 2026, harga baru):
- Admin panel button "💰 Cadangan Dompet" (callback admin_wallet,
  admin-only) shows: users with wallet balance, total wallet, required
  reseller reserve (= jumlah ekuivalen modal terburuk tiap pengguna,
  flat untuk semua pengguna: Hotmail 800/1143 = 70,0% (sejak 12 Des
  2026 harga bayar terendah = list dikurangi Diskon Setia Sultan 10%:
  1270 x 90% = 1143); dibulatkan ke
  atas per pengguna), live reseller balance,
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
# Mesin tier dihapus 9 Des 2026: cadangan dihitung dari harga list
# flat (worst pair Hotmail 800/1143, Diskon Setia Sultan 10%) untuk semua pengguna.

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


# ============ A. reserve math (flat, Diskon Setia 12 Des 2026) ============
# Worst pair untuk semua pengguna: Hotmail 800/1143 = 70,0%
# (harga bayar terendah sesudah Diskon Setia Sultan 10%).
check("A1: saldo 0 -> ekuivalen 0", b._wallet_modal_equivalent(0, "new") == 0)
check("A2: 1350 -> 945 (Hotmail 800/1143, ceil)",
      b._wallet_modal_equivalent(1350, "new") == 945)
check("A3: 1351 -> 946 (dibulatkan ke atas)",
      b._wallet_modal_equivalent(1351, "new") == 946)
check("A4: worst pair baru = Hotmail (800, 1143)",
      b._wallet_worst_modal_paid_pair("new") == (800, 1143))
check("A5: worst pair lama = Hotmail juga (flat, tier diabaikan)",
      b._wallet_worst_modal_paid_pair("old") == (800, 1143))
check("A6: lama 1106 -> 775 (Hotmail 800/1143, ceil)",
      b._wallet_modal_equivalent(1106, "old") == 775)
check("A7: baru 4212 -> 2949 (ceil 4212*800/1143)",
      b._wallet_modal_equivalent(4212, "new") == 2949)
check("A8: lama 4212 -> 2949 (flat, sama seperti baru)",
      b._wallet_modal_equivalent(4212, "old") == 2949)
check("A9: entries 1350+1350 -> 1890 (945 + 945)",
      b._wallet_reserve_required_entries([(CHAT_A, 1350), (CHAT_B, 1350)]) == 1890)
check("A10: paid per akun terendah (Diskon Setia Sultan 10%): GXP 2160; Hotmail 1143",
      b._paid_price_per_account("gxp_gpy", "new") == 2160
      and b._paid_price_per_account("gxp_gpy", "old") == 2160
      and b._paid_price_per_account("hotmail", "new") == 1143
      and b._paid_price_per_account("hotmail", "old") == 1143)

# ================= B. summary =================
reset_run()
seed_wallet({CHAT_A: 4212, CHAT_B: 4211, CHAT_C: 3785, CHAT_D: 2006})
set_mm(83000)
s = b.wallet_reserve_summary()
check("B1: summary 4 pengguna, total 14214, wajib 9952 (Diskon Setia Sultan 10%)",
      s["n_users"] == 4 and s["total"] == 14214 and s["required"] == 9952,
      repr(s))
check("B2: reseller 83000 -> cukup, kurang 0",
      s["sufficient"] is True and s["shortfall"] == 0
      and s["reseller"] == 83000, repr(s))
set_mm(5000)
s = b.wallet_reserve_summary()
check("B3: reseller 5000 -> kurang 4952",
      s["sufficient"] is False and s["shortfall"] == 4952, repr(s))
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
      and "Saldo wajib reseller: Rp9.952" in _text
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
check("C5: layar saat kurang tampil 🚨🚨 KURANG Rp4.952",
      len(sent) == 1 and "🚨🚨 KURANG Rp4.952" in sent[0][1],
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
# Daftar panjang dipaginasi 20 per halaman (Sendy, 13 Des 2026).
reset_run()
seed_wallet({1000000 + i: 100 + i for i in range(150)})
set_mm(83000)
b.show_wallet_reserve(ADMIN)
check("C8: 150 pengguna -> 1 pesan halaman pertama saja",
      len(sent) == 1 and "Halaman 1 dari 8" in sent[0][1],
      repr(len(sent)))
check("C9: halaman pertama berisi tepat 20 pengguna (nomor 1-20)",
      "20. chat" in sent[0][1] and "21. chat" not in sent[0][1],
      repr(sent[0][1][-300:]))

# ================= F. pagination 20/halaman =================
edited = []


def _edit(chat_id, message_id, text, reply_markup=None, parse_mode=None):
    edited.append((chat_id, message_id, text, reply_markup))
    return {"ok": True}


_orig_edit = b.edit_message
b.edit_message = _edit
b.load_users = lambda: {}


def _btns_of(kb):
    return [(btn.get("text"), btn.get("callback_data"))
            for row in (kb or {}).get("inline_keyboard") or []
            for btn in row]


def _seed_n(n):
    # Saldo menurun mengikuti nomor urut: pengguna i saldo (n-i+1)*1000,
    # jadi nomor urut i = chat 2000000+i-1.
    seed_wallet({2000000 + i: (n - i) * 1000 for i in range(n)})
    set_mm(10000000)


for _n, _pages in [(0, 1), (20, 1), (21, 2), (22, 2), (41, 3)]:
    reset_run()
    edited.clear()
    _seed_n(_n)
    b.show_wallet_reserve(ADMIN)
    _btns = _btns_of(sent[0][2])
    _nav = [x for x in _btns if x[1] and x[1].startswith("admin_wallet:")]
    check("F%d: %d pengguna -> 1 pesan, navigasi %s" % (_n, _n, _pages),
          len(sent) == 1
          and (_nav == [("⏭️ Halaman Berikutnya", "admin_wallet:2")]
               if _pages > 1 else _nav == [])
          and ("← Kembali ke Panel Admin", "admin_panel") in _btns,
          repr(_btns))
    if _pages > 1:
        check("F%d-indikator: Halaman 1 dari %d tampil" % (_n, _pages),
              ("Halaman 1 dari %d" % _pages) in sent[0][1], repr(sent[0][1][:200]))

# 22 pengguna: halaman 2 berisi nomor 21-22, ringkasan tetap tampil,
# hanya tombol Sebelumnya, dan mengedit pesan yang sama.
reset_run()
edited.clear()
_seed_n(22)
b.show_wallet_reserve(ADMIN, page=2, message_id=777)
check("F22-p2: pindah halaman mengedit pesan yang sama, bukan pesan baru",
      len(sent) == 0 and len(edited) == 1 and edited[0][1] == 777,
      repr((len(sent), len(edited))))
_t2 = edited[0][2]
check("F22-p2-isi: nomor 21-22 lanjut, ringkasan tampil, indikator benar",
      "21. chat 2000020" in _t2 and "22. chat 2000021" in _t2
      and "20. chat" not in _t2
      and "Pengguna bersaldo: 22 orang" in _t2
      and "Total saldo dompet:" in _t2
      and "Saldo wajib reseller:" in _t2
      and "Halaman 2 dari 2" in _t2, repr(_t2))
_btns2 = _btns_of(edited[0][3])
check("F22-p2-tombol: halaman terakhir hanya Sebelumnya + Kembali",
      ("⏮️ Halaman Sebelumnya", "admin_wallet:1") in _btns2
      and not any(x[1] == "admin_wallet:3" for x in _btns2)
      and ("← Kembali ke Panel Admin", "admin_panel") in _btns2,
      repr(_btns2))

# 41 pengguna: halaman tengah punya kedua tombol.
reset_run()
edited.clear()
_seed_n(41)
b.show_wallet_reserve(ADMIN, page=2, message_id=778)
_btnsm = _btns_of(edited[0][3])
check("F41-tengah: halaman 2 dari 3, nomor 21-40, dua tombol navigasi",
      "Halaman 2 dari 3" in edited[0][2]
      and "21. chat 2000020" in edited[0][2]
      and "40. chat 2000039" in edited[0][2]
      and "41. chat" not in edited[0][2]
      and ("⏮️ Halaman Sebelumnya", "admin_wallet:1") in _btnsm
      and ("⏭️ Halaman Berikutnya", "admin_wallet:3") in _btnsm,
      repr(_btnsm))
reset_run()
edited.clear()
b.show_wallet_reserve(ADMIN, page=3, message_id=779)
check("F41-akhir: halaman 3 berisi nomor 41 saja",
      "41. chat 2000040" in edited[0][2]
      and "40. chat" not in edited[0][2], repr(edited[0][2][-200:]))

# Halaman di luar rentang dijepit ke halaman valid terdekat.
for _bad, _expect in [(99, "Halaman 2 dari 2"), (0, "Halaman 1 dari 2"),
                      (-5, "Halaman 1 dari 2")]:
    reset_run()
    edited.clear()
    _seed_n(22)
    b.show_wallet_reserve(ADMIN, page=_bad, message_id=780)
    check("F-jepit %s: dijepit ke %s" % (_bad, _expect),
          _expect in edited[0][2], repr(edited[0][2][:200]))

# Callback: admin bisa pindah halaman, non-admin ditolak.
_orig_track = b.track_user
_orig_answer = b._answer_callback_once
b.track_user = lambda *a, **k: None
b._answer_callback_once = lambda *a, **k: None
reset_run()
edited.clear()
_seed_n(22)
b.handle_callback({"id": "q1", "data": "admin_wallet:2",
                   "from": {"id": ADMIN, "username": "Sennn_67"},
                   "message": {"message_id": 781,
                               "chat": {"id": ADMIN}}})
check("F-callback-admin: admin_wallet:2 mengedit ke halaman 2",
      len(edited) == 1 and "Halaman 2 dari 2" in edited[0][2],
      repr(edited))
reset_run()
edited.clear()
b.handle_callback({"id": "q2", "data": "admin_wallet:2",
                   "from": {"id": 999999, "username": "oranglain"},
                   "message": {"message_id": 782,
                               "chat": {"id": 999999}}})
check("F-callback-nonadmin: non-admin ditolak, tidak ada edit",
      len(edited) == 0 and len(sent) == 1
      and "Hanya admin" in sent[0][1], repr((edited, sent)))
b.track_user = _orig_track
b._answer_callback_once = _orig_answer
b.edit_message = _orig_edit
b.load_users = lambda: dict(USERS)

# ================= D. warning (throttle 1 jam) =================
reset_run()
seed_wallet({CHAT_A: 4212, CHAT_B: 4211, CHAT_C: 3785, CHAT_D: 2006})
b.load_balance_snapshot = lambda: 5000
b._check_wallet_reserve_warn()
check("D1: saldo kurang -> peringatan terkirim dengan emoji mencolok",
      len(sent) == 1 and sent[0][0] == ADMIN
      and "🚨🚨 SALDO WAJIB KURANG!" in sent[0][1]
      and "KURANG Rp4.952" in sent[0][1], repr(sent))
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
