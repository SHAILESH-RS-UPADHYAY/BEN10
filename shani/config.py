"""Shani's settings in one place, and the one way to read a secret.

Secrets live in Windows Credential Manager (DPAPI, tied to your Windows login) under the service name
"shani". keys.py asks for one, tries it and saves it; doctor.py says which are missing:

    python shani/keys.py gmail | hunter | telegram | calendar

If the optional `keyring` package isn't installed, or the secret isn't there, an environment variable with
the same name is used instead. Nothing secret is ever written into this repo.

    python shani/config.py token     copies the HUD token, without showing it
"""
import os
import pathlib

HERE = pathlib.Path(__file__).parent
DATA = HERE / "data"  # runtime files only, gitignored
WORKDIR = pathlib.Path(os.environ.get("SHANI_WORKDIR", r"C:\Users\DELL\project"))
PORT = int(os.environ.get("SHANI_PORT", 8010))
SERVICE = "shani"


def secret(name: str, default: str | None = None) -> str | None:
    """Credential Manager first, then the environment, then default."""
    try:
        import keyring  # optional: pip install keyring

        value = keyring.get_password(SERVICE, name)
        if value:
            return value
    except Exception:  # no keyring, no backend, or a locked store: fall back quietly
        pass
    return os.environ.get(name, default)


def require(name: str) -> str:
    value = secret(name)
    if not value:
        raise SystemExit(f"Set {name} first: Credential Manager (service 'shani') or an environment variable")
    return value


def imap(host: str, port: int = 993):
    """A mailbox on a server that can prove its name. imaplib alone takes any certificate, also that of somebody on the same Wi-Fi."""
    import imaplib
    import ssl

    return imaplib.IMAP4_SSL(host, port, ssl_context=ssl.create_default_context(), timeout=60)


if __name__ == "__main__":
    import subprocess
    import sys

    if sys.argv[1:] != ["token"]:
        raise SystemExit("python shani/config.py token")
    subprocess.run(["clip"], input=require("SHANI_TOKEN"), text=True, check=True)
    print("Token copy ho gaya. HUD ke TOKEN box me Ctrl+V karo.")
