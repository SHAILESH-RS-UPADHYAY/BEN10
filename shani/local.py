"""Local model fallback: when Claude can't answer (usage limit hit, no internet, Claude Code not signed in), a small
model on this laptop answers instead, through Ollama. Free, offline, no tools: it can talk, not act.

    winget install Ollama.Ollama        (once)
    ollama pull qwen3:4b                (once, ~2.5 GB; set SHANI_LOCAL_MODEL to use another)

Say "offline:" or "local se" before a question to use it on purpose. Replies from it start with "(offline)".
"""
import os

import httpx

import hindi

HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
if not HOST.startswith("http"):
    HOST = "http://" + HOST
MODEL = os.environ.get("SHANI_LOCAL_MODEL", "qwen3:4b")
SYSTEM = ("Tum Shani ho, Shailesh ki assistant, abhi offline mode me (laptop ka chhota model). Hinglish me chhota, bolne layak "
          "jawab do. Tum koi kaam nahi kar sakti (na app kholna, na file, na web); agar kaam chahiye to bolo ki Claude wapas "
          "aane pe hoga. Pakka na pata ho to saaf bolo.")
ASK_LOCAL = ("offline:", "local:", "local se", "offline me")


def wants_local(text: str) -> tuple[bool, str]:
    said = hindi.roman(text)  # "ऑफलाइन में ..." too
    for p in ASK_LOCAL:
        if said.startswith(p):
            return True, text.strip()[len(p):].strip(" ,:") if text.strip().lower().startswith(p) else hindi.own(text, len(p), len(said))
    return False, text


def available(get=httpx.get) -> bool:
    try:
        r = get(f"{HOST}/api/tags", timeout=2)
        return r.status_code == 200 and any(m.get("name", "").startswith(MODEL.split(":")[0]) for m in r.json().get("models", []))
    except Exception:
        return False


def ask(text: str, post=httpx.post, timeout: float = 120) -> tuple[str, dict]:
    """(reply, usage). usage has the token counts Ollama reports, for the savings ledger."""
    r = post(f"{HOST}/api/chat", timeout=timeout, json={
        "model": MODEL, "stream": False, "think": False,
        "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": text}]})
    r.raise_for_status()
    d = r.json()
    reply = (d.get("message") or {}).get("content", "").strip()
    return "(offline) " + (reply or "Kuch jawab nahi bana."), {"input": d.get("prompt_eval_count") or 0,
                                                               "output": d.get("eval_count") or 0}
