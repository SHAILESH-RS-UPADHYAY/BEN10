"""Phone pieces: per-device tokens, the shared runtime configs, and the Telegram ping."""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import devices  # noqa: E402
import notify  # noqa: E402
import runtime  # noqa: E402


def test_device_tokens(tmp_path):
    tok = devices.add(tmp_path, "Pixel")
    assert len(tok) > 30 and tok not in (tmp_path / "devices.json").read_text()  # only the hash is stored
    assert devices.check(tmp_path, tok) == "Pixel"
    assert devices.check(tmp_path, tok + "x") is None
    assert devices.names(tmp_path)["Pixel"]["last_seen"]
    assert devices.remove(tmp_path, "Pixel") and devices.check(tmp_path, tok) is None


def test_runtime_configs(tmp_path):
    p = runtime.write(tmp_path)
    hook = json.loads(p["settings"].read_text())["hooks"]["PreToolUse"][0]["hooks"][0]
    assert json.loads(p["settings"].read_text())["autoMemoryEnabled"] is False  # his coding notes are not hers to read or add to
    assert hook["onFailure"] == "block" and hook["args"][0].endswith("hook.py")
    assert set(json.loads(p["mcp"].read_text())["mcpServers"]) == {"links"}
    assert {"links", "system"} <= set(json.loads(p["mcp_full"].read_text())["mcpServers"])
    assert "Shani" in p["prompt"].read_text(encoding="utf-8")


class _Resp:
    status_code = 200


def test_telegram_ping(monkeypatch):
    sent = {}

    def fake_post(url, json, timeout):
        sent.update(url=url, body=json)
        return _Resp()

    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    assert notify.approval("red", "Bash", "deletes", post=fake_post) is False  # not set up: quietly does nothing
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:abc")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "42")
    monkeypatch.setenv("SHANI_URL", "http://laptop.tail.ts.net:8010")
    assert notify.approval("red", "mcp__windows-mcp__Registry", "registry", post=fake_post) is True
    assert sent["url"].endswith("/sendMessage") and sent["body"]["chat_id"] == "42"
    assert "Laal" in sent["body"]["text"] and "Registry" in sent["body"]["text"] and "ts.net" in sent["body"]["text"]
