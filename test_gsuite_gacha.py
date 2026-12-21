"""GSuite Gacha (Sendy, 22 Des 2026): produk undian 0,5-10 hari.
Mock-only: tidak ada bot kedua, tidak ada getUpdates, tidak ada
order supplier asli. Semua file data di-pin ke /tmp."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsuite_bot as b

for _name in ("ORDERS_FILE", "USERS_FILE", "PREFS_FILE", "STATES_FILE",
              "USER_BALANCES_FILE", "PAUSED_FILE",
              "PRICE_CHECK_STATE_FILE", "STOCK_CEILING_FILE",
              "DOMAIN_CAP_FILE", "LOYALTY_TIERS_FILE", "BALANCE_FILE",
              "STOCK_FILE", "PRODUCTS_CACHE_FILE"):
    setattr(b, _name, "/tmp/test_gacha_%s.json" % _name.lower())
    for _f in (getattr(b, _name), getattr(b, _name) + ".bak"):
        try: os.remove(_f)
        except OSError: pass
b._STOCK_CEILING_CACHE.update({"at": 0, "data": {}})

sent, edited = [], []
b.send_message = lambda cid, text, **kw: sent.append((cid, text, kw)) or {"ok": True, "result": {"message_id": 1}}
b.edit_nav = lambda cid, msg, text, kb=None, **kw: edited.append((cid, text, kb)) or {"ok": True}

PASS = []
def check(name, cond):
    PASS.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name)

G = b.GACHA_PRODUCT_ID
check("id supplier", G == "gsuitemmp_12jam_10hari")
check("harga jual 320", b.SELL_PRICE_PER_ACCOUNT[G] == 320)
check("modal 200", b.MODAL_PER_ACCOUNT[G] == 200)
check("qty pilihan", b.GACHA_QUANTITIES == [20, 50, 100, 200]
      and b.MIN_GACHA_QTY == 20)
check("ikut cek harga modal", G in b.PRICE_CHECK_PRODUCTS)
check("ikut tier loyalitas", G in b.LOYALTY_PRODUCTS)
check("tanpa Pre-Order/Langganan/watchlist",
      G not in b.PO_REGULAR_PRODUCTS
      and G not in b.SUBSCRIPTION_PRODUCTS
      and G not in b.WATCHLIST_PRODUCT_NAMES)
check("broadcast ready tidak berubah",
      b._BROADCAST_READY_PRODUCTS == ("regular_1d", "regular_3d", "regular_7d"))

def prod(stock, avail=True):
    return {"id": G, "name": "GsuiteMMP 0,5–10 Hari (BETA)",
            "price_per_account": 200, "stock": stock,
            "raw_stock": stock, "available": avail, "min_quantity": 20}

# stok efektif dibatasi saldo/modal
check("stok efektif dibatasi saldo", b.effective_stock(prod(238), 4000) == 20)
check("stok efektif katalog lebih kecil", b.effective_stock(prod(30), 10**9) == 30)
check("resolve tipe selalu acak tanpa pindah",
      b._resolve_tipe(prod(238), 20, "otomatis", 10**9, strict=True) == ("acak", None))
check("resolve tipe habis", b._resolve_tipe(prod(10), 20, "acak", 10**9) == (None, None))

# halaman produk persis preview + peringatan
b.get_products = lambda force=False: [prod(238)]
page = b.gacha_page_text(111)
for frag in ("🎲 GSuite Gacha 0,5-10 Hari (BETA)", "Harga: Rp320/akun",
             "Stok: 238 akun", "Umurnya undian, bisa setengah hari",
             "⚠️ Baca dulu sebelum beli:", "Umur akun tidak bisa dipilih",
             "Domain dan password acak", "Tanpa garansi",
             "Tidak bisa diperpanjang", "Jangan simpan file penting",
             "Butuh umur pasti? Pilih GSuite Regular 1, 3, atau 7 Hari."):
    check("halaman: %s" % frag[:32], frag in page)
b.show_gacha_intro(111)
_kb = json.dumps(edited[-1][2])
check("tombol qty 20/50/100/200",
      all(("ogcq:%d" % q) in _kb for q in (20, 50, 100, 200)))
check("tanpa tombol PO di halaman", "po_bayar" not in _kb
      and "Pre-Order" not in edited[-1][1])

# stok habis: Habis + hanya Kembali
b.get_products = lambda force=False: [prod(10)]
check("halaman habis", "Stok: ❌ Habis" in b.gacha_page_text(111))
b.show_gacha_intro(111)
check("habis tanpa qty/bayar", "ogcq:" not in json.dumps(edited[-1][2])
      and "bayar" not in json.dumps(edited[-1][2]))
b.show_gacha_order(111, qty=20)
check("ringkasan habis tanpa tombol Bayar",
      '"bayar"' not in json.dumps(edited[-1][2]))

# beranda harga + stok
def full_products(gstock):
    ps = []
    for pid, st, modal in (("regular_1d", 1299, 150), ("regular_3d", 557, 350),
                           ("regular_7d", 354, 550), (G, gstock, 200),
                           ("hotmail", 0, 800), ("gxp_gpy", 100, 1500)):
        ps.append({"id": pid, "name": pid, "stock": st, "raw_stock": st,
                   "available": True, "price_per_account": modal,
                   "min_quantity": 10})
    return ps
b.save_orders([])
home = b.welcome_text(111, "tester", full_products(238))
check("beranda harga gacha persis",
      "◇ GSuite Gacha 0,5-10 Hari — Rp320/akun (umur undian, tanpa garansi)" in home)
check("beranda stok gacha persis", "◇ Gacha 0,5-10 Hari: 238 akun" in home)
check("beranda urutan stok Regular Hotmail Special Gacha",
      home.index("Regular 7 HARI") < home.index("◇ Hotmail:")
      < home.index("◇ GSuite Special:") < home.index("◇ Gacha"))
home_out = b.welcome_text(111, "tester", full_products(5))
check("beranda gacha habis di bawah min",
      "◇ Gacha 0,5-10 Hari: ❌ Habis" in home_out)
prices = "\n".join(b.order_price_lines(111))
check("harga menu order urutan Regular Hotmail Special Gacha",
      prices.index("Regular 7 Hari") < prices.index("Hotmail/Outlook")
      < prices.index("GSuite Special") < prices.index("GSuite Gacha"))
kb = json.dumps(b._order_menu_keyboard(full_products(238), 111), ensure_ascii=False)
check("tombol menu order gacha",
      "◇ GSuite Gacha 0,5-10 Hari — Rp320/akun" in kb and "order_gacha" in kb)
_rows = [[(btn["text"], btn["callback_data"], btn.get("style"))
          for btn in row]
         for row in b._order_menu_keyboard(full_products(238), 111)["inline_keyboard"]]
check("menu order urutan persis preview 22 Des 2026",
      _rows == [[("◇ GSuite Regular (Paling Laris) 🔥", "order_gsuite", "success")],
                [("◇ HOTMAIL/OUTLOOK (Habis)", "order_hotmail", "primary")],
                [("◇ GSUITE SPECIAL (SUPPORT PAYMENT)", "order_gxp", "success")],
                [("◇ GSuite Gacha 0,5-10 Hari — Rp320/akun", "order_gacha", "primary")],
                [("◇ Pre-Order", "preorder_list", "primary")],
                [("◇ Langganan", "sub:list", "primary")],
                [("« Kembali", "menu", "primary")]])
check("menu order tanda unik tanpa emoji rame",
      all(row[0][0].startswith("◇ ") for row in _rows[:-1])
      and not any(e in row[0][0] for row in _rows
                  for e in ("⚡", "📧", "💳", "🎲", "⏳", "🔁", "❌"))
      and [row[0][0] for row in _rows if "🔥" in row[0][0]]
          == ["◇ GSuite Regular (Paling Laris) 🔥"])

# diskon tier: 3 order selesai (termasuk gacha) -> Perunggu 3%
orders = [{"order_id": "GSB-T%d" % i, "buyer_chat_id": 111,
           "status": "done", "product": G, "sell_total": 6400,
           "quantity": 20, "accounts_created": 20} for i in range(3)]
check("order gacha selesai dihitung tier",
      b.loyalty_completed_count(111, orders) == 3)
check("diskon tier gacha 3%", b.loyalty_discount_pct(111, orders) == 3)
b.save_orders(orders)
b.get_products = lambda force=False: [prod(238)]
summ = b.gacha_summary_text(111, 20)
check("ringkasan total sesudah diskon", "Rp6.208" in summ and "Rp6.400" in summ)
check("ringkasan format email:password", "Format: email:password" in summ)
stats = b.bot_stats()
check("statistik ikut menghitung gacha", stats[0] == 3 and stats[2] == 60)

# konversi format kirim
check("konversi pipa ke titik dua",
      b.format_account_line("a@mail.com|pass123", "", G) == "a@mail.com:pass123")
check("format lain tidak berubah",
      b.format_account_line("a@mail.com|pass123", "", "gxp_gpy") == "a@mail.com|pass123")

# qty invalid ditolak di gerbang buat order
b.set_state(222, draft={"product": G, "quantity": 30, "tipe": "acak"})
b.get_products = lambda force=True: [prod(238)]
sent.clear()
check("qty 30 ditolak", b.create_order_and_show_qris(222, "tester") is None
      and any("20/50/100/200" in t for _, t, _ in sent))
check("reorder qty valid", b._reorder_params(
    111, {"buyer_chat_id": 111, "product": G, "quantity": 50})["quantity"] == 50)
check("reorder qty invalid ditolak", b._reorder_params(
    111, {"buyer_chat_id": 111, "product": G, "quantity": 30}) is None)

# gagal terminal sesudah bayar -> kredit dompet
order = {"order_id": "GSB-GACHA-FAIL", "buyer_chat_id": 333,
         "buyer_username": "tester", "product": G,
         "product_name": "🎲 GSuite Gacha 0,5-10 Hari (BETA)",
         "quantity": 20, "status": "failed_api", "manual_total": 6400,
         "paid_source": "karuhun", "auto_paid": True, "karuhun_amount": 6400,
         "sell_total": 6400}
b.save_orders([order])
check("gagal terminal kredit dompet",
      b._refund_balance_order_terminal(dict(order), "stok habis") is True
      and b.get_user_balance(333) == 6400
      and b.find_order(b.load_orders(), "GSB-GACHA-FAIL")["status"] == "refunded")

# cek modal: naik sampai rugi di tier tertinggi -> jeda
check("modal gacha rugi dijeda",
      b.check_supplier_prices([prod(238) | {"price_per_account": 300}])[0]["paused"] is True
      and b.is_paused(G))

print("PASS %d FAIL %d" % (sum(PASS), len(PASS) - sum(PASS)))
sys.exit(0 if all(PASS) else 1)
