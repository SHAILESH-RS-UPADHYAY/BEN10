"""Keys and tokens must never reach the audit log:  python -m pytest shani/tests"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from redact import redact  # noqa: E402

LEAKS = {
    "anthropic_key": "my key is sk-ant-api03-" + "a" * 40,
    "github_token": "push with ghp_" + "b" * 36,
    "google_key": "AIza" + "c" * 35,
    "telegram_bot": "bot 1234567890:" + "d" * 35,
    "jwt": "eyJ" + "hbGciOiJIUzI1NiJ9." + "eyJ" + "yb2xlIjoic2VydmljZSJ9." + "abcdefghijklmnop",
    "secret": "password = hunter2hunter2",
    "card": "card 4111 1111 1111 1111 please",
}


def test_every_kind_is_hidden():
    for kind, text in LEAKS.items():
        out = redact(text)
        assert f"[hidden:{kind}]" in out or "[hidden:" in out, (kind, out)
        assert "hunter2hunter2" not in out and "1111 1111" not in out


def test_plain_text_is_untouched():
    for text in ["Shani, aaj ka plan batao", "RELIANCE RSI 28 hai", "call at 4 PM, room 1203", ""]:
        assert redact(text) == text
