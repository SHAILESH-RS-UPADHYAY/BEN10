"""secret() falls back to the environment when Credential Manager has nothing."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import config  # noqa: E402


def test_env_fallback(monkeypatch):
    monkeypatch.setenv("SHANI_TEST_SECRET", "from-env")
    assert config.secret("SHANI_TEST_SECRET") == "from-env"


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
