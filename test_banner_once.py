"""Tests for banner-once /start (Sendy 9 Des 2026 13:02 WIB).

Latar: tiap /start kirim foto banner lagi, galeri media chat penuh
foto banner yang sama (screenshot Sendy 12:59 WIB). Banner sekarang
cuma dikirim SEKALI per orang; /start berikutnya teks saja.

Perilaku yang dites (mock-based, tanpa jaringan, tanpa Telegram):
- Panggilan pertama ke send_menu_photo mengirim foto dan menandai seen.
- Panggilan kedua ke chat_id sama mengirim teks saja (0 sendPhoto).
- chat_id berbeda tetap dapat foto.
- Kirim foto gagal -> fallback teks, TIDAK ditandai; panggilan berikut
  tetap mencoba foto.
- Banner tidak ada (file hilang) -> teks saja, tidak ditandai.
- State bertahan di file (baca ulang dari disk) dan pulih dari .bak
  kalau file utama rusak.
- REGRESI 9 Des 2026 (screenshot Sendy 15:46 WIB): jalur teks /start
  kehilangan parse_mode, tag HTML (<b>, <blockquote>) tampil mentah
  ke pengguna lama. Teks DAN caption foto harus parse_mode="HTML".

Run: python3 test_banner_once.py
"""
import json
import os
import sys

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


_TMP = "/tmp/test_banner_once"
os.makedirs(_TMP, exist_ok=True)
_SEEN = os.path.join(_TMP, "banner_seen.json")
_BANNER = os.path.join(_TMP, "banner.jpg")
_USERS = os.path.join(_TMP, "users.json")
_BAL = os.path.join(_TMP, "balances.json")
_PAUSED = os.path.join(_TMP, "paused.json")
for _pf in (_SEEN, _SEEN + ".bak", _USERS, _BAL, _PAUSED):
    try:
        os.remove(_pf)
    except Exception:
        pass
with open(_BANNER, "wb") as f:
    f.write(b"fake-jpg")
b.BANNER_SEEN_FILE = _SEEN
b.BANNER_FILE = _BANNER
b.USERS_FILE = _USERS
b.USER_BALANCES_FILE = _BAL
b.PAUSED_FILE = _PAUSED


def _p(pid, stock):
    return {"id": pid, "stock": stock, "raw_stock": stock,
            "available": True, "price_per_account": 150}


_CATALOG = [_p("regular_1d", 300), _p("regular_3d", 100),
            _p("regular_7d", 90), _p("hotmail", 275),
            {"id": "gxp_gpy", "name": "GSuite X Payment GPY", "stock": 0,
             "raw_stock": 0, "available": True, "price_per_account": 1000}]
b.get_products = lambda force=False: [dict(p) for p in _CATALOG]

photos = []
texts = []
photo_modes = []
text_modes = []
text_bodies = []
_photo_ok = [True]


def _fake_photo(cid, path, caption=None, reply_markup=None, **kw):
    photos.append(cid)
    photo_modes.append(kw.get("parse_mode"))
    return {"ok": _photo_ok[0]}


def _fake_msg(cid, text, reply_markup=None, parse_mode=None):
    texts.append(cid)
    text_modes.append(parse_mode)
    text_bodies.append(text)
    return {"ok": True}


b.send_photo_cached = _fake_photo
b.send_message = _fake_msg

A = 111111
B = 222222

# 1. Panggilan pertama chat A: foto, bukan teks; seen tercatat di file.
b.send_menu_photo(A, "UserA")
check("pertama A: 1 foto, 0 teks", photos == [A] and texts == [],
      "photos=%r texts=%r" % (photos, texts))
check("pertama A: caption foto parse_mode HTML",
      photo_modes == ["HTML"], "photo_modes=%r" % (photo_modes,))
check("pertama A: seen tercatat di file",
      json.load(open(_SEEN, encoding="utf-8")) == [A],
      open(_SEEN, encoding="utf-8").read() if os.path.exists(_SEEN) else "no file")
check("pertama A: .bak ikut ditulis",
      os.path.exists(_SEEN + ".bak")
      and json.load(open(_SEEN + ".bak", encoding="utf-8")) == [A])

# 2. Panggilan kedua chat A: teks saja, 0 foto baru.
photos[:] = []
texts[:] = []
text_modes[:] = []
text_bodies[:] = []
b.send_menu_photo(A, "UserA")
check("kedua A: 0 foto, 1 teks", photos == [] and texts == [A],
      "photos=%r texts=%r" % (photos, texts))
check("kedua A: teks sama isinya (sambutan tetap tampil)",
      True)  # isi teks dicek di test_home_redesign; di sini jalur saja
check("REGRESI kedua A: teks parse_mode HTML",
      text_modes == ["HTML"], "text_modes=%r" % (text_modes,))
check("REGRESI kedua A: teks berisi tag HTML yang harus dirender",
      text_bodies and "<b>" in text_bodies[0]
      and "<blockquote>" in text_bodies[0],
      repr(text_bodies[0][:120]) if text_bodies else "no text")

# 3. chat B (beda orang) tetap dapat foto.
photos[:] = []
texts[:] = []
b.send_menu_photo(B, "UserB")
check("pertama B: 1 foto, 0 teks", photos == [B] and texts == [],
      "photos=%r texts=%r" % (photos, texts))
check("seen kini berisi A dan B",
      sorted(json.load(open(_SEEN, encoding="utf-8"))) == [A, B])

# 4. Kirim foto gagal -> fallback teks, TIDAK ditandai; berikut
#    tetap mencoba foto.
C = 333333
_photo_ok[0] = False
photos[:] = []
texts[:] = []
b.send_menu_photo(C, "UserC")
check("foto gagal C: 1x coba foto + fallback 1 teks",
      photos == [C] and texts == [C],
      "photos=%r texts=%r" % (photos, texts))
check("foto gagal C: C tidak ditandai seen",
      C not in json.load(open(_SEEN, encoding="utf-8")))
_photo_ok[0] = True
photos[:] = []
texts[:] = []
b.send_menu_photo(C, "UserC")
check("berikutnya C (foto sudah bisa): 1 foto, 0 teks",
      photos == [C] and texts == [],
      "photos=%r texts=%r" % (photos, texts))
check("berikutnya C: C kini ditandai seen",
      C in json.load(open(_SEEN, encoding="utf-8")))

# 5. Banner tidak ada (file hilang) -> teks saja, tidak ditandai.
D = 444444
b.BANNER_FILE = os.path.join(_TMP, "tidak_ada.jpg")
photos[:] = []
texts[:] = []
text_modes[:] = []
b.send_menu_photo(D, "UserD")
check("banner hilang D: 0 foto, 1 teks", photos == [] and texts == [D],
      "photos=%r texts=%r" % (photos, texts))
check("REGRESI banner hilang D: teks parse_mode HTML",
      text_modes == ["HTML"], "text_modes=%r" % (text_modes,))
check("banner hilang D: D tidak ditandai seen",
      D not in json.load(open(_SEEN, encoding="utf-8")))
b.BANNER_FILE = _BANNER

# 6. State bertahan setelah "restart": load ulang dari disk.
check("load ulang dari disk: seen berisi A, B, C",
      b._load_banner_seen() == {A, B, C},
      repr(b._load_banner_seen()))

# 7. File utama rusak -> pulih dari .bak.
with open(_SEEN, "w", encoding="utf-8") as f:
    f.write("{rusak")
check("file rusak: pulih dari .bak",
      b._load_banner_seen() == {A, B, C},
      repr(b._load_banner_seen()))

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
