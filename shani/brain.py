"""Shani's brain: one Claude Code session that stays running, instead of a new `claude -p` for every question.

It talks to Claude Code's stream-json mode (`--input-format stream-json --output-format stream-json`): each question is
one JSON line on stdin, and the answer streams back as events, so Shani can start speaking before the reply is finished.
The session id is saved, so after a restart the conversation picks up where it was (`--resume`).

Runs on your Claude plan's login, so there's no separate API bill.
"""
import json
import os
import pathlib
import queue
import secrets
import shutil
import subprocess
import threading
import time
import zlib
from collections.abc import Iterator

import config

STREAM_FLAGS = ["--input-format", "stream-json", "--output-format", "stream-json", "--verbose", "--include-partial-messages"]


def claude_exe() -> str:
    """claude.exe first, also where its installer puts it: his launcher, claude.cmd, would pick an account itself."""
    path = os.pathsep.join([os.environ.get("PATH", ""), str(pathlib.Path.home() / ".local/bin")])
    return shutil.which("claude.exe", path=path) or shutil.which("claude") or "claude"


def think(system: str, question: str, schema: dict, web: bool = False, model: str = "", timeout: float = 420) -> dict:
    """One question to a Claude that has no files, no tools (web: only the search) and nothing of his but what stands in the
    question. The answer in the shape of schema; RuntimeError when he isn't signed in there or has reached a limit."""
    cmd = [claude_exe(), "-p", "--safe-mode", "--no-session-persistence", "--output-format", "json", "--system-prompt", system, "--json-schema", json.dumps(schema),
           "--strict-mcp-config", "--no-chrome", "--tools", "WebSearch" if web else "", *(["--allowedTools", "WebSearch"] if web else []), *(["--model", model] if model else [])]
    r = subprocess.run(cmd, input=question, capture_output=True, text=True, encoding="utf-8", timeout=timeout, cwd=config.DATA, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    try:
        out = json.loads(r.stdout)
    except ValueError:
        out = {"result": r.stderr or r.stdout}
    if not isinstance(out.get("structured_output"), dict):
        raise RuntimeError(f"Claude: {str(out.get('result'))[:200]}")
    return out["structured_output"]


class Brain:
    def __init__(self, base_cmd: list[str], cwd: str, state_file: pathlib.Path, kill=None, log_file: pathlib.Path | None = None,
                 idle_reset_h: float | None = None):
        self.base_cmd, self.cwd, self.state_file = base_cmd, cwd, state_file
        self.kill = kill or (lambda p: p.kill())
        self.log_file = log_file
        self.proc: subprocess.Popen | None = None
        self.events: queue.Queue = queue.Queue()
        self.lock = threading.Lock()  # one question at a time
        self.busy = False
        self.resuming = False  # started on an earlier conversation, and Claude has not said yet that it has it
        self.made = zlib.crc32("\0".join(base_cmd).encode())  # how she is started: model, prompt, tools
        # After this many idle hours the next question starts a fresh conversation (openjarvis's session expiry):
        # a day-old context only costs tokens. SHANI_SESSION_IDLE_H, default 8; 0 keeps it forever.
        self.idle_reset_h = idle_reset_h if idle_reset_h is not None else float(os.environ.get("SHANI_SESSION_IDLE_H", 8))

    # ── session id kept across restarts ──
    def _state(self) -> dict:
        """The conversation so far, if she was started the same way then. Claude Code keeps the system prompt a conversation began
        with, so after a change of model, prompt or tools the old one would come back with it."""
        try:
            st = json.loads(self.state_file.read_text())
        except (OSError, ValueError):
            return {}
        return st if st.get("made") == self.made else {}

    def _sid(self) -> str:
        return self._state().get("session_id", "")

    def _save_sid(self, sid: str) -> None:
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        self.state_file.write_text(json.dumps({"session_id": sid, "used": time.time(), "made": self.made}))

    def expired(self, now: float | None = None) -> bool:
        st = self._state()
        return bool(self.idle_reset_h and st.get("used") and (now or time.time()) - st["used"] > self.idle_reset_h * 3600)

    # ── process ──
    def _alive(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def _start(self) -> None:
        cmd = self.base_cmd + STREAM_FLAGS
        self.resuming = bool(sid := self._sid())
        if sid:
            cmd += ["--resume", sid]
        err = open(self.log_file, "a", encoding="utf-8") if self.log_file else subprocess.DEVNULL  # noqa: SIM115
        self.proc = subprocess.Popen(cmd, cwd=self.cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err,
                                     text=True, encoding="utf-8", bufsize=1)
        self.events = queue.Queue()
        threading.Thread(target=self._read, args=(self.proc, self.events), daemon=True).start()

    def _read(self, proc: subprocess.Popen, out: queue.Queue) -> None:
        for line in proc.stdout:
            line = line.strip()
            if not line:
                continue
            try:
                out.put(json.loads(line))
            except ValueError:  # plain words instead of an event: mostly why it won't start
                if self.log_file:
                    with self.log_file.open("a", encoding="utf-8") as log:
                        log.write(line + "\n")
        out.put({"type": "_exit"})

    def _send(self, obj: dict) -> None:
        self.proc.stdin.write(json.dumps(obj, ensure_ascii=False) + "\n")
        self.proc.stdin.flush()

    # ── public ──
    def warm(self) -> None:
        """Start the session now, so the question that is about to come doesn't wait for it. Costs no tokens."""
        if self.lock.acquire(blocking=False):  # taken: it is running already
            try:
                if self.expired():
                    self.reset()
                if not self._alive():
                    self._start()
            finally:
                self.lock.release()

    def ask(self, text: str, timeout: float = 900) -> Iterator[dict]:
        """Yield {"type": "delta", "text"} while the answer streams, then {"type": "done", "text", "cost", "error"}."""
        with self.lock:
            self.busy = True
            try:
                if self.expired():
                    self.reset()
                if not self._alive():
                    self._start()
                question = {"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": text}]}}
                deadline = time.monotonic() + timeout
                self._send(question)
                for ev in self._collect(deadline):
                    if ev.get("error") and self.resuming:  # the earlier conversation is gone: begin a new one with this question
                        break
                    yield ev
                else:
                    return
                self.reset()
                self._start()
                self._send(question)
                yield from self._collect(deadline)
            finally:
                self.busy = False

    def _collect(self, deadline: float) -> Iterator[dict]:
        parts: list[str] = []
        while True:
            left = deadline - time.monotonic()
            if left <= 0:
                self.stop()
                yield {"type": "done", "text": "".join(parts), "error": "timeout", "cost": None}
                return
            try:
                ev = self.events.get(timeout=min(left, 1.0))
            except queue.Empty:
                continue
            kind = ev.get("type")
            if kind == "system" and ev.get("subtype") == "init" and ev.get("session_id"):
                self.resuming = False
                self._save_sid(ev["session_id"])
            elif kind == "stream_event" and ev.get("parent_tool_use_id") is None:
                delta = (ev.get("event") or {}).get("delta") or {}
                if delta.get("type") == "text_delta" and delta.get("text"):
                    parts.append(delta["text"])
                    yield {"type": "delta", "text": delta["text"]}
            elif kind == "result":
                if ev.get("session_id") and not self.resuming:
                    self._save_sid(ev["session_id"])
                final = ev.get("result") if isinstance(ev.get("result"), str) else "".join(parts)
                yield {"type": "done", "text": final or "".join(parts), "cost": ev.get("total_cost_usd"),
                       "error": "error" if ev.get("is_error") else None}
                return
            elif kind == "_exit":
                yield {"type": "done", "text": "".join(parts), "error": "stopped", "cost": None}
                return

    def ask_text(self, text: str, timeout: float = 900) -> tuple[str, str | None]:
        done = {}
        for ev in self.ask(text, timeout):
            if ev["type"] == "done":
                done = ev
        return done.get("text", ""), done.get("error")

    def stop(self, grace: float = 3.0) -> None:
        """Ask Claude Code to stop the current turn; if it doesn't within `grace` seconds, end the whole process tree."""
        self.resuming = False  # he stopped it himself: no second try
        if not self._alive():
            return
        try:
            self._send({"type": "control_request", "request_id": secrets.token_hex(4), "request": {"subtype": "interrupt"}})
        except OSError:
            pass
        end = time.monotonic() + grace
        while self.busy and time.monotonic() < end:
            time.sleep(0.1)
        if self.busy and self._alive():
            self.kill(self.proc)

    def reset(self) -> None:
        """Start a fresh conversation next time."""
        self.close()
        self.state_file.unlink(missing_ok=True)

    def close(self) -> None:
        if self._alive():
            try:
                self.proc.stdin.close()
                self.proc.wait(timeout=5)
            except (OSError, subprocess.TimeoutExpired):
                self.kill(self.proc)
        self.proc = None
