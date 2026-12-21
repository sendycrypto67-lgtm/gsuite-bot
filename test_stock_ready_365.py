import gsuite_bot as b
ok=fail=0
def check(name,cond):
    global ok,fail
    if cond: ok+=1
    else: fail+=1; print("FAIL",name)
check("1d 365 unik",len(b.STOCK_READY_1D_TEMPLATES)==365 and len(set(b.STOCK_READY_1D_TEMPLATES))==365)
check("137 365 unik",len(b.STOCK_READY_137_TEMPLATES)==365 and len(set(b.STOCK_READY_137_TEMPLATES))==365)
check("1d sebut 1 Hari",all("1 Hari" in t for t in b.STOCK_READY_1D_TEMPLATES))
check("137 sebut 1, 3, dan 7",all("1, 3, dan 7 Hari" in t or "1 Hari, 3 Hari, dan 7 Hari" in t for t in b.STOCK_READY_137_TEMPLATES))
check("tanpa emot love",all("❤" not in t and "💕" not in t for t in b.STOCK_READY_1D_TEMPLATES+b.STOCK_READY_137_TEMPLATES))
check("rotasi 1d dari daftar",b.restock_1d_abundant_text() in b.STOCK_READY_1D_TEMPLATES)
t=b.format_stock_ready_broadcast([],["GSuite Regular","GSuite Regular 3 Hari","GSuite Regular 7 Hari"])
check("umum pakai daftar 137",t in b.STOCK_READY_137_TEMPLATES)
print("PASS %d FAIL %d"%(ok,fail))
raise SystemExit(1 if fail else 0)
