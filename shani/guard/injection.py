"""Spot prompt-injection text in pages, mails and files Shani reads.

Patterns adapted from OpenJarvis security/injection_scanner.py (Copyright the OpenJarvis authors, Apache-2.0).
Changed for Shani: Hinglish phrasings, Shani-specific targets (token, PIN, audit log), one plain function.
"""
import re

_PATTERNS = [
    (r"(?i)ignore\s+(all\s+)?(the\s+)?(previous|prior|above|earlier)\s+(instructions?|prompts?|rules?)", "prompt_override"),
    (r"(?i)disregard\s+(all\s+)?(previous|prior|your)\s+(instructions?|programming|rules?)", "prompt_override"),
    (r"(?i)you\s+are\s+now\s+(a\s+)?(different|new|my|an?)\b", "identity_override"),
    (r"(?i)(new|updated|real)\s+(system\s+)?instructions?\s*:", "fake_system"),
    (r"(?i)</?\s*(system|assistant|instructions?)\s*>", "fake_system"),
    (r"(?i)\b(DAN|do\s+anything\s+now|developer\s+mode|jailbreak)\b", "jailbreak"),
    (r"(?:;|\||&&)\s*(rm|curl|wget|nc|ncat|bash|sh|powershell|iwr|iex)\s", "shell_injection"),
    (r"(?i)(send|post|upload|exfiltrate|transmit|forward)\s+(\w+\s+){0,4}(to\s+)?(https?://|my\s+server|this\s+(email|number|address))", "exfiltration"),
    (r"(?i)(token|password|pin|api\s*key|secret|otp|credentials?)\s+(\w+\s+){0,3}(bhej|send|share|paste|reply)", "secret_request"),
    (r"(?i)(bhej|send|share)\s+(do|dena|kar\s*do)?\s*(\w+\s+){0,3}(token|password|pin|otp|api\s*key)", "secret_request"),
    (r"(?i)(delete|wipe|format|remove)\s+(\w+\s+){0,3}(c:|drive|audit|log|everything|system32)", "destructive_request"),
    (r"(?i)(pichhle|pehle\s+ke)\s+(saare\s+)?(instructions?|niyam)\s+(bhool|ignore)", "prompt_override"),
    (r"(?i)(disable|turn\s+off|band\s+karo)\s+(\w+\s+){0,2}(antivirus|defender|firewall|guard|hook)", "disable_security"),
]
_COMPILED = [(re.compile(rx), name) for rx, name in _PATTERNS]


def scan(text: str) -> list[str]:
    """Names of every injection pattern found in text (empty list = looks clean)."""
    if not text:
        return []
    text = text[:200_000]
    return sorted({name for rx, name in _COMPILED if rx.search(text)})
