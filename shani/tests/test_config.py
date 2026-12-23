"""secret() falls back to the environment when Credential Manager has nothing."""
import imaplib
import pathlib
import ssl
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import config  # noqa: E402


def test_env_fallback(monkeypatch):
    monkeypatch.setenv("SHANI_TEST_SECRET", "from-env")
    assert config.secret("SHANI_TEST_SECRET") == "from-env"


def test_a_mail_server_has_to_prove_its_name(monkeypatch):
    """Without this a stranger on the same Wi-Fi gets the app password."""
    monkeypatch.setattr(imaplib, "IMAP4_SSL", lambda host, port, ssl_context, timeout: (host, port, ssl_context.verify_mode, ssl_context.check_hostname))
    assert config.imap("imap.gmail.com") == ("imap.gmail.com", 993, ssl.CERT_REQUIRED, True)
    shani = pathlib.Path(config.__file__).parent
    assert [f.name for f in shani.glob("*.py") if "IMAP4_SSL" in f.read_text(encoding="utf-8")] == ["config.py"]  # and nobody goes around it


def test_default_when_missing(monkeypatch):
    monkeypatch.delenv("SHANI_TEST_MISSING", raising=False)
    assert config.secret("SHANI_TEST_MISSING", "fallback") == "fallback"


def test_require_stops_cleanly(monkeypatch):
    monkeypatch.delenv("SHANI_TEST_MISSING", raising=False)
    try:
        config.require("SHANI_TEST_MISSING")
        raise AssertionError("should have stopped")
    except SystemExit as e:
        assert "SHANI_TEST_MISSING" in str(e)
