"""The live session: streams words, keeps the session id, resumes after a restart, and can be stopped."""
import json
import pathlib
import sys
import time

import pytest

SHANI = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SHANI))

import brain  # noqa: E402
from brain import Brain  # noqa: E402

FAKE = [sys.executable, str(SHANI / "tests" / "fakes" / "fake_claude.py")]


def test_streams_and_answers(tmp_path):
    b = Brain(FAKE, str(tmp_path), tmp_path / "s.json")
    events = list(b.ask("volume badhao"))
    deltas = [e["text"] for e in events if e["type"] == "delta"]
    assert "".join(deltas).strip() == "you said volume badhao"
    assert events[-1] == {"type": "done", "text": "you said volume badhao", "cost": 0.0, "error": None}
    assert b.ask_text("dusra sawaal") == ("you said dusra sawaal", None)  # same process, second turn
    b.close()


def test_session_survives_restart(tmp_path):
    state = tmp_path / "s.json"
    b = Brain(FAKE, str(tmp_path), state)
    b.ask_text("hi")
    assert json.loads(state.read_text())["session_id"] == "sess-new"
    b.close()
    b2 = Brain(FAKE, str(tmp_path), state)
    b2.ask_text("again")
    assert "--resume" in b2.proc.args and "sess-new" in b2.proc.args
    b2.reset()
    assert not state.exists()


def test_a_lost_conversation_does_not_silence_her(tmp_path):
    state = tmp_path / "s.json"
    b = Brain(FAKE, str(tmp_path), state)
    b._save_sid("gone")
    assert b.ask_text("hi") == ("you said hi", None) and json.loads(state.read_text())["session_id"] == "sess-new"
    b.close()


def test_started_another_way_she_begins_a_new_conversation(tmp_path):
    """Claude Code keeps the system prompt a conversation began with: resumed, the old model's long prompt would be back."""
    state = tmp_path / "s.json"
    state.write_text(json.dumps({"session_id": "from-before", "used": time.time()}))  # written before she kept how she was started
    first = Brain(FAKE, str(tmp_path), state)
    assert not first.expired(time.time() + 99 * 3600)  # not hers: nothing to end
    first.ask_text("hi")
    assert "--resume" not in first.proc.args
    first.close()
    other = Brain([*FAKE, "--model", "haiku"], str(tmp_path), state)
    other.ask_text("again")
    assert "--resume" not in other.proc.args
    other.close()
    same = Brain([*FAKE, "--model", "haiku"], str(tmp_path), state)
    same.ask_text("once more")
    assert "--resume" in same.proc.args and same.expired(time.time() + 99 * 3600)
    same.close()


def test_why_claude_did_not_start_is_in_the_log(tmp_path):
    b = Brain([*FAKE, "--blocked"], str(tmp_path), tmp_path / "s.json", log_file=tmp_path / "brain.log")
    try:
        assert b.ask_text("hi") == ("", "stopped")
    except OSError:  # it had ended before the question reached it
        pass
    b.proc.wait(5)
    time.sleep(.2)
    assert "BLOCKED" in (tmp_path / "brain.log").read_text()


def test_timeout_stops_the_turn(tmp_path):
    b = Brain(FAKE, str(tmp_path), tmp_path / "s.json")
    t = time.monotonic()
    text, err = b.ask_text("hang", timeout=1)
    assert err == "timeout" and time.monotonic() - t < 10
    b.close()


def test_warm_starts_the_session_before_the_question(tmp_path):
    b = Brain(FAKE, str(tmp_path), tmp_path / "s.json")
    b.warm()
    first = b.proc
    b.warm()  # running already
    assert b.proc is first and first.poll() is None
    assert b.ask_text("hi") == ("you said hi", None) and b.proc is first
    b.close()


def test_one_question_has_no_tool_but_the_search(tmp_path, monkeypatch):
    ran = []

    class Done:
        stdout, stderr = '{"structured_output": {"ok": true}}', ""
    monkeypatch.setattr(brain.config, "DATA", tmp_path)
    monkeypatch.setattr(brain.subprocess, "run", lambda cmd, **k: ran.append((cmd, k)) or Done)
    assert brain.think("s", "a page with orders in it", {}) == brain.think("s", "q", {}, web=True) == {"ok": True}
    for (cmd, k), tools in zip(ran, ("", "WebSearch"), strict=True):
        assert cmd[cmd.index("--tools") + 1] == tools and {"--safe-mode", "--strict-mcp-config", "--no-chrome", "--no-session-persistence"} <= set(cmd)
        assert not [x for x in cmd if "page" in x] and k["input"]  # what is in the question doesn't stand in the process list
    Done.stdout, Done.stderr = "", "Please run /login"
    with pytest.raises(RuntimeError, match="login"):
        brain.think("s", "q", {})
