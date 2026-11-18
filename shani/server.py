"""Shani brain: voice HUD + Claude Code as the brain + laptop screen for phone.
Run:  python shani/server.py   (needs SHANI_TOKEN env var)
"""
import io, json, os, secrets, shutil, subprocess, sys, datetime, pathlib
from fastapi import FastAPI, HTTPException, Header
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel
from PIL import ImageGrab

HERE = pathlib.Path(__file__).parent
WORKDIR = os.environ.get("SHANI_WORKDIR", r"C:\Users\DELL\project")  # sees all projects
TOKEN = os.environ.get("SHANI_TOKEN") or exit("Set SHANI_TOKEN first")
LOG = HERE / "audit.log"
MCP = HERE / "mcp.json"  # written here so it always points at this Python and this folder
MCP.write_text(json.dumps({"mcpServers": {"links": {"command": sys.executable, "args": [str(HERE / "links.py")]}}}))

SYSTEM = (
    "Tum Shani ho (Ben10), Shailesh ke personal JARVIS. Hinglish me chhota, bolne layak jawab do "
    "(markdown/code blocks nahi, kyunki jawab bola jayega). Paisa lagana, delete, email/message bhejna "
    "jaise irreversible kaam KABHI bina explicit 'haan confirm' ke mat karna - pehle pooch lo. "
    "Radar (jobs), Shiori (diary, tasks) aur Vettly (interview prep, lessons) ke liye links tools use karo. "
    "Share market: abhi sirf paper trading hai (virtual paisa); analysis me data ke saath risk bhi batao, guarantee kabhi nahi."
)

app = FastAPI()


def auth(tok):
    if not tok or not secrets.compare_digest(tok, TOKEN):
        raise HTTPException(401, "bad token")


class Ask(BaseModel):
    text: str
    new: bool = False  # new=True starts a fresh conversation


@app.get("/")
def hud():
    return FileResponse(HERE / "hud.html")


@app.post("/ask")
def ask(q: Ask, x_token: str = Header(None)):
    auth(x_token)
    cmd = [shutil.which("claude"), "-p", "--append-system-prompt", SYSTEM]
    if not q.new:
        cmd.append("-c")  # remembers the conversation
    # Radar/Shiori/Vettly/market tools + web search for news; last, because the flag is variadic
    cmd += ["--mcp-config", str(MCP), "--allowedTools", "mcp__links", "WebSearch"]
    # Tool permissions come from your normal Claude Code settings; unapproved tools just get denied.
    # User text goes via stdin, never the command line (claude is a .cmd -> cmd.exe would parse it).
    try:
        r = subprocess.run(cmd, input=q.text, cwd=WORKDIR, capture_output=True, text=True,
                           encoding="utf-8", timeout=600)
        reply = (r.stdout or r.stderr).strip() or "Kuch jawab nahi aaya."
    except subprocess.TimeoutExpired:
        reply = "Bahut time lag gaya, kaam ruk gaya."
    with LOG.open("a", encoding="utf-8") as f:
        f.write(f"{datetime.datetime.now():%F %T} | {q.text!r} -> {reply[:300]!r}\n")
    return {"reply": reply}


@app.get("/screen")
def screen(token: str = ""):
    auth(token)
    buf = io.BytesIO()
    img = ImageGrab.grab(all_screens=True)
    img.thumbnail((1600, 1600))
    img.save(buf, "JPEG", quality=60)
    return Response(buf.getvalue(), media_type="image/jpeg")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("SHANI_PORT", 8010)))
