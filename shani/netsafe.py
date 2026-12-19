"""Small safety pieces from openjarvis's security folder, Shani-sized.

  allowed()      a per-client rate limit (token bucket), so a leaked phone token can't hammer the brain or the PIN
  public_url()   refuses a URL that points inside the laptop or the home network (SSRF), for addresses Shani
                 fetches on your behalf, like the calendar's iCal link or a news feed
"""
import hashlib
import ipaddress
import socket
import threading
import time
from urllib.parse import urlparse

_buckets: dict[str, tuple[float, float]] = {}
_lock = threading.Lock()


def key_for(host: str, token: str | None) -> str:
    """Who is asking, without keeping the token itself in memory."""
    return f"{host}|{hashlib.sha256((token or '').encode()).hexdigest()[:12]}"


def allowed(key: str, rate: float = 20, per: float = 60, now: float | None = None) -> bool:
    """At most `rate` requests per `per` seconds for this key, with bursts up to `rate`."""
    now = now or time.monotonic()
    with _lock:
        tokens, last = _buckets.get(key, (rate, now))
        tokens = min(rate, tokens + (now - last) * rate / per)
        ok = tokens >= 1
        _buckets[key] = (tokens - 1 if ok else tokens, now)
        return ok


def public_url(url: str, resolve=socket.getaddrinfo) -> bool:
    """True only for http(s) URLs whose host resolves to public addresses."""
    p = urlparse(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        return False
    try:
        infos = resolve(p.hostname, p.port or (443 if p.scheme == "https" else 80))
    except OSError:
        return False
    for info in infos:
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        if not ip.is_global or ip.is_multicast:  # private, loopback, link-local, Tailscale/CGNAT, reserved
            return False
    return bool(infos)
