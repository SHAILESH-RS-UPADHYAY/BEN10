"""One token per phone, so a lost phone can be cut off without changing anything else.

    python shani/devices.py add "Pixel"     prints a new token once; type it into the Shani app's ⚙ panel
    python shani/devices.py list
    python shani/devices.py remove Pixel

Only a SHA-256 of each token is stored (shani/data/devices.json, gitignored). Tokens are 32 random bytes, so a plain
hash is enough; there's nothing short to guess.
"""
import datetime
import hashlib
import hmac
import json
import pathlib
import secrets
import sys


def _file(data: pathlib.Path) -> pathlib.Path:
    return data / "devices.json"


def _load(data: pathlib.Path) -> dict:
    try:
        return json.loads(_file(data).read_text())
    except (OSError, ValueError):
        return {}


def _save(data: pathlib.Path, devs: dict) -> None:
    data.mkdir(parents=True, exist_ok=True)
    tmp = _file(data).with_suffix(".tmp")
    tmp.write_text(json.dumps(devs, indent=1))
    tmp.replace(_file(data))


def _h(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def add(data: pathlib.Path, name: str) -> str:
    devs = _load(data)
    if name in devs:
        raise ValueError(f"{name} already paired; remove it first")
    token = secrets.token_urlsafe(32)
    devs[name] = {"hash": _h(token), "added": datetime.date.today().isoformat(), "last_seen": None}
    _save(data, devs)
    return token


def remove(data: pathlib.Path, name: str) -> bool:
    devs = _load(data)
    if devs.pop(name, None) is None:
        return False
    _save(data, devs)
    return True


def check(data: pathlib.Path, token: str) -> str | None:
    """Name of the device this token belongs to, or None."""
    h = _h(token)
    devs = _load(data)
    for name, d in devs.items():
        if hmac.compare_digest(d["hash"], h):
            today = datetime.date.today().isoformat()
            if d.get("last_seen") != today:
                d["last_seen"] = today
                _save(data, devs)
            return name
    return None


def names(data: pathlib.Path) -> dict:
    return {n: {k: v for k, v in d.items() if k != "hash"} for n, d in _load(data).items()}


if __name__ == "__main__":
    here = pathlib.Path(__file__).resolve().parent / "data"
    cmd, *rest = sys.argv[1:] or ["list"]
    if cmd == "add" and rest:
        print(f"Token for {rest[0]} (shown once, type it into the app):\n{add(here, rest[0])}")
    elif cmd == "remove" and rest:
        print("removed" if remove(here, rest[0]) else "no such device")
    else:
        print(json.dumps(names(here), indent=1) or "no phones paired yet")
