"""Generate stock_templates.py from stock_templates_365.md.

The .md file is the source of truth (365 habis + 365 ready templates,
one per day, written and approved with Sendy). This script parses the
fenced code blocks under each "## Habis (365)" / "## Ready (365)"
section and writes two Python lists. Run after editing the .md:

    python3 gen_stock_templates.py

Checks: exactly 365 templates per set, each with exactly one
{produk} placeholder, no digits, no "Rp", no "supplier"/"MM"/"harga",
no "tahan"/"ditahan" (Sendy's wording ban).
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MD_PATH = os.path.join(HERE, "stock_templates_365.md")
PY_PATH = os.path.join(HERE, "stock_templates.py")

BANNED = re.compile(r"\d|Rp|supplier|\bMM\b|harga|tahan", re.IGNORECASE)


def parse_templates(text):
    """Return (habis, ready) lists of template strings from the .md."""
    out = {"habis": [], "ready": []}
    current = None
    in_fence = False
    block = []
    for line in text.splitlines():
        if line.startswith("## Habis"):
            current = "habis"
            continue
        if line.startswith("## Ready"):
            current = "ready"
            continue
        if current is None:
            continue
        if line.strip() == "```":
            if in_fence:
                out[current].append("\n".join(block).strip("\n"))
                block = []
                in_fence = False
            else:
                in_fence = True
            continue
        if in_fence:
            block.append(line)
    return out["habis"], out["ready"]


def main():
    with open(MD_PATH, encoding="utf-8") as f:
        text = f.read()
    habis, ready = parse_templates(text)
    for name, lst in (("habis", habis), ("ready", ready)):
        if len(lst) != 365:
            print("FAIL: %s has %d templates, expected 365" % (name, len(lst)))
            sys.exit(1)
        for i, tpl in enumerate(lst, 1):
            if tpl.count("{produk}") != 1:
                print("FAIL: %s #%d has %d {produk} placeholders"
                      % (name, i, tpl.count("{produk}")))
                sys.exit(1)
            bad = BANNED.search(tpl)
            if bad:
                print("FAIL: %s #%d contains banned text %r"
                      % (name, i, bad.group(0)))
                sys.exit(1)
        if len(set(lst)) != len(lst):
            print("FAIL: %s has duplicate templates" % name)
            sys.exit(1)
    with open(PY_PATH, "w", encoding="utf-8") as f:
        f.write('"""Template notifikasi stok (365 habis + 365 ready).\n\n'
                'Dibuat OTOMATIS dari stock_templates_365.md oleh\n'
                'gen_stock_templates.py — jangan edit manual, edit .md-nya\n'
                'lalu jalankan generator. Satu template dipakai per hari\n'
                '(hari ke-n dalam setahun, WIB), placeholder {produk} diisi\n'
                'bot dengan nama produk. Disetujui Sendy 4 Des 2026.\n'
                '"""\n\n\n')
        for name, lst in (("STOCK_EMPTY_TEMPLATES", habis),
                          ("STOCK_READY_TEMPLATES", ready)):
            f.write("%s = [\n" % name)
            for tpl in lst:
                f.write("    %r,\n" % tpl)
            f.write("]\n\n\n")
    print("OK: stock_templates.py written (365 habis + 365 ready)")


if __name__ == "__main__":
    main()
