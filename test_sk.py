"""S&K carousel: syarat MM poin 2 (larangan spam/penipuan) harus ada
di halaman Tips & Disclaimer, sesuai kata Sendy 3 Des 2026."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import gsuite_bot as bot


def test_sk_has_five_pages():
    assert len(bot.SK_PAGES) == 5


def test_sk_page5_bans_spam_fraud():
    title, body = bot.SK_PAGES[4]
    assert title == "Tips & Disclaimer"
    assert "penipuan" in body
    assert "spam" in body
    assert "pelanggaran lain" in body


def test_sk_page5_states_sanction():
    _, body = bot.SK_PAGES[4]
    assert "dibekukan" in body
    assert "tanpa ganti rugi" in body


def test_sk_page5_keeps_disclaimer():
    _, body = bot.SK_PAGES[4]
    assert "Dengan membeli = setuju dengan S&K ini." in body
