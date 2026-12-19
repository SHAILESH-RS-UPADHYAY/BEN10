"""Rate limit, SSRF check, traces."""
import datetime as dt
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import netsafe  # noqa: E402
import traces  # noqa: E402


def test_rate_limit():
    k = netsafe.key_for("100.64.0.2", "tok")
    assert "tok" not in k
    t = 1000.0
    assert all(netsafe.allowed(k, rate=5, per=60, now=t) for _ in range(5))
    assert not netsafe.allowed(k, rate=5, per=60, now=t)
    assert netsafe.allowed(k, rate=5, per=60, now=t + 13)  # one token back after 12 s
    assert netsafe.allowed(netsafe.key_for("100.64.0.3", "tok"), rate=5, per=60, now=t)  # another client


def test_public_url():
    fake = lambda ip: (lambda host, port: [(2, 1, 6, "", (ip, port))])  # noqa: E731
    assert netsafe.public_url("https://calendar.google.com/x.ics", resolve=fake("142.250.1.1"))
    for ip in ("127.0.0.1", "192.168.1.5", "10.0.0.2", "169.254.169.254", "::1", "100.64.0.1"):
        assert not netsafe.public_url("https://evil.example/", resolve=fake(ip)), ip
    assert not netsafe.public_url("file:///etc/passwd", resolve=fake("1.1.1.1"))
    assert not netsafe.public_url("https://x.example/", resolve=lambda h, p: (_ for _ in ()).throw(OSError()))


def test_traces(tmp_path):
    day = dt.datetime(2026, 12, 19, 12).timestamp()
    for ms in (10, 20, 30):
        traces.record(tmp_path, "fast", ms, now=day)
    traces.record(tmp_path, "brain-full", 4000, cost=0.02, now=day)
    traces.record(tmp_path, "brain-full", 9000, cost=0.03, ok=False, now=day)
    s = traces.summary(tmp_path, dt.date(2026, 12, 19))
    assert s["requests"] == 5 and s["by"]["fast"]["median_ms"] == 20
    assert s["by"]["brain-full"] == {"count": 2, "median_ms": 9000, "p90_ms": 9000, "cost_usd": 0.05, "failed": 1}
