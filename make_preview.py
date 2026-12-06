"""Gambar preview layar Order bot (tiruan tampilan Telegram gelap) untuk
menunjukkan baris peringatan tipe baru persis seperti yang akan dilihat
pembeli. Kata URUT dan RANDOM miring (font Oblique) dan pakai tanda petik.
"""
from PIL import Image, ImageDraw, ImageFont

W = 864
REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
OBL = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf"

def font(path, size):
    return ImageFont.truetype(path, size)

f_title = font(BOLD, 52)
f_head = font(BOLD, 28)
f_sub = font(REG, 20)
f_body = font(REG, 26)
f_body_b = font(BOLD, 26)
f_ital = font(OBL, 26)
f_btn = font(BOLD, 25)
f_time = font(REG, 19)

BG = (14, 22, 33)
BUBBLE = (24, 37, 51)
BANNER_BG = (215, 215, 215)
NAVY = (27, 42, 82)
WHITE = (255, 255, 255)
GRAY = (127, 145, 164)
GREEN = (49, 162, 76)
BLUE = (43, 82, 120)

img = Image.new("RGB", (W, 1240), BG)
d = ImageDraw.Draw(img)

# Header
d.ellipse([22, 22, 78, 78], fill=BLUE)
d.text((50, 50), "B", font=f_head, fill=WHITE, anchor="mm")
d.text((92, 30), "BELI GSUITE PREMIUM", font=f_head, fill=WHITE)
d.text((92, 62), "bot", font=f_sub, fill=GRAY)

# Banner PILIH PRODUK
d.rounded_rectangle([20, 104, W - 20, 294], radius=14, fill=BANNER_BG)
d.ellipse([90, 142, 220, 272], fill=NAVY)
# paper plane polygon
d.polygon([(128, 237), (128, 172), (190, 207)], fill=WHITE)
d.polygon([(128, 237), (160, 218), (190, 207)], fill=(200, 210, 225))
d.text((250, 199), "PILIH PRODUK", font=f_title, fill=(0, 0, 0), anchor="lm")

# Bubble
bx0, bx1 = 20, W - 20
lines = [
    ("Ringkasan Pesanan", f_body, WHITE),
    ("Paket: Regular", f_body, WHITE),
    ("Jumlah: 10 pcs", f_body, WHITE),
    ("Bonus: otomatis (tertera di struk)", f_body, WHITE),
    ("Durasi: 1 hari", f_body, WHITE),
    ("Tipe: Urut", f_body, WHITE),
    ("Domain: Otomatis", f_body, WHITE),
    ("Password: Acak (otomatis)", f_body, WHITE),
    ("", f_body, WHITE),
    ("Harga Satuan: Rp230", f_body, WHITE),
    ("Total Produk: Rp2.300", f_body, WHITE),
    ("Akun Regular aktif 1 hari. Tekan Bayar untuk", f_body, WHITE),
    ("membuat QRIS.", f_body, WHITE),
    ("Fee payment akan ditampilkan di langkah", f_ital, WHITE),
    ("berikutnya.", f_ital, WHITE),
    ("10 pcs/1 hari PROMO khusus pengguna baru,", f_body, WHITE),
    ("hanya bisa dibeli 1 kali!", f_body, WHITE),
]
y = 330
lh = 36
for text, ft, col in lines:
    if text:
        d.text((bx0 + 20, y), text, font=ft, fill=col)
    y += lh
y += 6

# Warning line, mixed fonts, wrapped. '"URUT"' and '"RANDOM"' oblique.
warn_words = [
    ("\u26a0", f_body), ("Stok", f_body), ('"URUT"', f_ital),
    ("kurang", f_body), ("untuk", f_body), ("10", f_body),
    ("akun,", f_body), ("coba", f_body), ("tipe", f_body),
    ('"RANDOM"', f_ital), ("(stok", f_body), ("22", f_body),
    ("akun).", f_body), ("Sama", f_body), ("bagusnya", f_body),
]
max_x = bx1 - 20
x = bx0 + 20
for word, ft in warn_words:
    w = d.textlength(word, font=ft)
    space = d.textlength(" ", font=f_body)
    # Dua spasi setelah "URUT" (Sendy 5 Des 12:37), biar tidak terlalu rapat.
    if word == '"URUT"':
        space = space * 2
    if x + w > max_x and x > bx0 + 20:
        y += lh
        x = bx0 + 20
    d.text((x, y), word, font=ft, fill=WHITE)
    x += w + space
y += lh + 14
d.text((bx1 - 20, y), "diedit 12:30", font=f_time, fill=GRAY, anchor="ra")
y += 34
bubble_h = y - 310
d.rounded_rectangle([bx0, 310, bx1, 310 + bubble_h], radius=14, outline=BUBBLE, width=1)
# redraw bubble bg behind text: simplest is to have drawn on bg already; outline only.
# Buttons
by = 310 + bubble_h + 16
bw = (W - 40 - 20) // 3
for i, (label, col) in enumerate([("\u2713 10 PROMO", GREEN), ("20pcs", BLUE), ("50pcs", BLUE)]):
    x0 = 20 + i * (bw + 10)
    d.rounded_rectangle([x0, by, x0 + bw, by + 62], radius=12, fill=col)
    d.text((x0 + bw // 2, by + 31), label, font=f_btn, fill=WHITE, anchor="mm")

img = img.crop((0, 0, W, by + 78))
img.save("/home/hatch/workspace/gsuite-bot-rebuild/preview_tipe_warning.png")
print("saved", img.size)
