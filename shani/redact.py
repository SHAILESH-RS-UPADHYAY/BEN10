"""Hide keys, tokens, card-like numbers and his money before text is logged, sent to the phone or shown to Claude.

Adapted from OpenJarvis (security/credential_stripper.py and the secret patterns in security/taint.py),
Copyright the OpenJarvis authors, Apache-2.0. Changed for Shani: more key formats (Anthropic, Google,
Supabase JWTs, Telegram bots, Razorpay), Indian card and Aadhaar-shaped numbers, and one plain function.
See THIRD_PARTY_NOTICES.md.
"""
import re

_PATTERNS = [
    ("anthropic_key", r"sk-ant-[A-Za-z0-9_\-]{20,}"),
    ("openai_key", r"sk-(?:proj-)?[A-Za-z0-9_\-]{20,}"),
    ("google_key", r"AIza[0-9A-Za-z_\-]{35}"),
    ("aws_key", r"AKIA[0-9A-Z]{16}"),
    ("github_token", r"(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36,}"),
    ("github_token", r"github_pat_[A-Za-z0-9_]{40,}"),
    ("slack_token", r"xox[abpr]-[0-9A-Za-z\-]{10,}"),
    ("telegram_bot", r"\b\d{8,10}:[A-Za-z0-9_\-]{35}\b"),
    ("razorpay_key", r"rzp_(?:live|test)_[A-Za-z0-9]{14,}"),
    ("jwt", r"eyJ[A-Za-z0-9_\-]{10,}\.eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"),
    ("private_key", r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----[\s\S]*?-----END (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----"),
    ("bearer", r"(?i)bearer\s+[A-Za-z0-9_\-.=]{20,}"),
    ("secret", r"(?i)\b(?:password|passwd|secret|token|api[_-]?key)\s*[=:]\s*['\"]?[^\s'\"]{8,}"),
    ("card", r"\b(?:\d[ -]?){13,19}\b"),
    ("diary", r"(?i)\bdiary: .*"),  # the same for his day (daylog.py)
    ("alert", r"(?im)^alert: .*"),  # what Windows' notifications say (alerts.py): other people's words to him
    ("money", r"(?i)\bhisaab: .*"),  # money.py starts every line with it, so his money is in no log, no phone message and no tool of Claude's
]
_COMPILED = [(label, re.compile(rx)) for label, rx in _PATTERNS]


def redact(text: str) -> str:
    """Return text with every match replaced by [hidden:<kind>]. Safe on any string, never raises."""
    if not text:
        return text
    for label, rx in _COMPILED:
        text = rx.sub(f"[hidden:{label}]", text)
    return text
