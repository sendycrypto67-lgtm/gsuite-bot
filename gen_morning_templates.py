"""Generate morning_templates.py from morning_templates_365.md.

The .md file is the source of truth (365 morning greetings, one per
day; 1-30 are the original 30 approved by Sendy 3 Des 2026, copied
verbatim; 31-365 are new ones in the same style, approved 4 Des 2026).
This script parses the numbered list and writes one Python list.
Run after editing the .md:

    python3 gen_morning_templates.py

Checks: exactly 365 templates, numbered 1-365 in order, each contains
"bot kami" (any case), no exact duplicates, and the new ones (31-365)
contain no banned words: stok, habis, ready, restock, harga (as a
standalone word — "berharga" is fine), nominal, diskon, supplier,
ditahan, promo, weekday names, or an "Rp" price. The old 30 are
grandfathered as approved (one of them says "harga lebih hemat" as a
percentage, one says "akun GSuite kamu mau habis").
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MD_PATH = os.path.join(HERE, "morning_templates_365.md")
PY_PATH = os.path.join(HERE, "morning_templates.py")

BANNED = re.compile(
    r"stok|habis|ready|restock|\bharga\b|nominal|diskon|supplier|"
    r"ditahan|promo|Senin|Selasa|Rabu|Kamis|Jumat|Sabtu|Minggu|"
    r"\bRp\b|Rp\d",
    re.IGNORECASE)


def parse_templates(text):
    """Return the template texts in order from the numbered list."""
    out = []
    for line in text.splitlines():
        m = re.match(r"^(\d+)\. (?:\[[^\]]+\] )?(.*)$", line)
        if m:
            out.append((int(m.group(1)), m.group(2)))
    return out


def main():
    with open(MD_PATH, encoding="utf-8") as f:
        text = f.read()
    numbered = parse_templates(text)
    if len(numbered) != 365:
        print("FAIL: found %d templates, expected 365" % len(numbered))
        sys.exit(1)
    if [n for n, _ in numbered] != list(range(1, 366)):
        print("FAIL: template numbers are not 1-365 in order")
        sys.exit(1)
    templates = [t for _, t in numbered]
    for i, tpl in enumerate(templates, 1):
        if "bot kami" not in tpl.lower():
            print("FAIL: template #%d has no 'bot kami'" % i)
            sys.exit(1)
    if len(set(templates)) != len(templates):
        print("FAIL: duplicate templates found")
        sys.exit(1)
    for i, tpl in enumerate(templates, 1):
        if i <= 30:
            continue  # old 30 are grandfathered as approved
        bad = BANNED.search(tpl)
        if bad:
            print("FAIL: template #%d contains banned text %r"
                  % (i, bad.group(0)))
            sys.exit(1)
    with open(PY_PATH, "w", encoding="utf-8") as f:
        f.write('"""Template sapaan pagi (365, rotasi 1-365).\n\n'
                'Dibuat OTOMATIS dari morning_templates_365.md oleh\n'
                'gen_morning_templates.py — jangan edit manual, edit .md-nya\n'
                'lalu jalankan generator. Nomor 1-30 adalah 30 template\n'
                'lama (disetujui Sendy 3 Des 2026), nomor 31-365 baru\n'
                '(disetujui Sendy 4 Des 2026). Semua ada kata "bot kami",\n'
                'tanpa kata stok, ajakan beli halus, natural.\n'
                '"""\n\n\nMORNING_TEMPLATES = [\n')
        for tpl in templates:
            f.write("    %r,\n" % tpl)
        f.write("]\n")
    print("OK: morning_templates.py written (365 templates)")


if __name__ == "__main__":
    main()
