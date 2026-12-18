"""Shani brain: voice HUD + Claude Code as the brain + laptop screen for phone.
Run:  python shani/server.py   (needs SHANI_TOKEN env var)

Power depends on the channel. Requests from this laptop or over Tailscale (encrypted) manage the whole laptop
in Claude Code's auto mode, whose classifier still blocks destructive actions. Plain Wi-Fi/LAN requests, whose
token could be sniffed, only get Shani's own tools. Never expose this with `tailscale funnel`.
"""
import datetime, io, ipaddress, json, os, pathlib, secrets, shutil, subprocess, sys, time
import psutil
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel
from PIL import ImageGrab

import links  # Shani's own tools; the HUD's market ticker reuses its Yahoo chart call
from redact import redact  # keys and tokens never reach the audit log

HERE = pathlib.Path(__file__).parent
WORKDIR = os.environ.get("SHANI_WORKDIR", r"C:\Users\DELL\project")  # sees all projects
TOKEN = os.environ.get("SHANI_TOKEN") or exit("Set SHANI_TOKEN first")
DATA = HERE / "data"  # runtime files only (gitignored): audit log, MCP config, the built APK
DATA.mkdir(exist_ok=True)
LOG = DATA / "audit.log"
MCP = DATA / "mcp.json"  # written here so it always points at this Python and this folder
MCP.write_text(json.dumps({"mcpServers": {"links": {"command": sys.executable, "args": [str(HERE / "links.py")]}}}))
TRUSTED = [ipaddress.ip_network(n) for n in ("127.0.0.0/8", "::1/128", "100.64.0.0/10")]  # this laptop, Tailscale
RUNNING = {}  # pid -> Popen of every request still working, so /stop can end them

SYSTEM = (
    "Tum Shani ho (Ben10), Shailesh ke personal JARVIS. Hinglish me chhota, bolne layak jawab do "
    "(markdown/code blocks nahi, kyunki jawab bola jayega). Paisa lagana, delete, email/message bhejna "
    "jaise irreversible kaam KABHI bina explicit 'haan confirm' ke mat karna - pehle pooch lo. "
    "Radar (jobs), Shiori (diary, tasks) aur Vettly (interview prep, lessons) ke liye links tools use karo. "
    "Share market: abhi sirf paper trading hai (virtual paisa); analysis me data ke saath risk bhi batao, guarantee kabhi nahi. "
    "Ye Windows laptop hai: system ke kaam (apps, files, settings) PowerShell se karo aur baad me ek line me batao kya kiya."
)

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["https://localhost"],  # the phone app's own origin
                   allow_methods=["*"], allow_headers=["*"])


def auth(tok):
    if not tok or not secrets.compare_digest(tok, TOKEN):
        raise HTTPException(401, "bad token")


def trusted(request):  # this laptop or Tailscale: see the module docstring
    return any(ipaddress.ip_address(request.client.host) in n for n in TRUSTED)


def kill(p):  # the whole tree: claude.cmd starts node, which starts the MCP servers
    subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)


class Ask(BaseModel):
    text: str
    new: bool = False  # new=True starts a fresh conversation


NO_CACHE = {"Cache-Control": "no-cache"}  # browsers must re-check, or an updated UI shows the old copy


@app.get("/")
def hud():
    return FileResponse(HERE / "web" / "hud.html", headers=NO_CACHE)


@app.get("/templates")
def templates():
    return FileResponse(HERE / "web" / "templates.html", headers=NO_CACHE)


@app.post("/ask")
def ask(q: Ask, request: Request, x_token: str = Header(None)):
    auth(x_token)
    full = trusted(request)
    cmd = [shutil.which("claude"), "-p", "--append-system-prompt", SYSTEM]
    if not q.new:
        cmd.append("-c")  # remembers the conversation
    if full:
        cmd += ["--permission-mode", "auto"]
    else:  # allow-lists, not the user's settings: no shell, no files, none of the user's other MCP servers
        cmd += ["--tools", "WebSearch", "--strict-mcp-config"]
    # Radar/Shiori/Vettly/market tools + web search for news; last, because the flag is variadic
    cmd += ["--mcp-config", str(MCP), "--allowedTools", "mcp__links", "WebSearch"]
    # User text goes via stdin, never the command line (claude is a .cmd -> cmd.exe would parse it).
    p = subprocess.Popen(cmd, cwd=WORKDIR, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         text=True, encoding="utf-8")
    RUNNING[p.pid] = p
    try:
        out, err = p.communicate(q.text, timeout=900)
        if p.pid in RUNNING:
            reply = (out or err).strip() or "Kuch jawab nahi aaya."
        else:
            reply = "Theek hai, kaam rok diya."
    except subprocess.TimeoutExpired:
        kill(p)
        p.communicate()
        reply = "Bahut time lag gaya, kaam rok diya."
    RUNNING.pop(p.pid, None)
    mode = "full" if full else "limited"
    with LOG.open("a", encoding="utf-8") as f:
        f.write(f"{datetime.datetime.now():%F %T} | {mode} {request.client.host} | {redact(q.text)!r} -> {redact(reply[:300])!r}\n")
    return {"reply": reply, "mode": mode}


@app.post("/stop")
def stop(x_token: str = Header(None)):
    auth(x_token)
    for pid in list(RUNNING):
        if p := RUNNING.pop(pid, None):
            kill(p)
    return {"stopped": True}


NIFTY = {"at": 0.0, "data": None}  # the ticker is fetched at most once a minute


@app.get("/stats")
def stats(request: Request, x_token: str = Header(None)):
    """Live telemetry for the HUD panels."""
    auth(x_token)
    if time.time() - NIFTY["at"] > 60:
        NIFTY["at"] = time.time()
        try:
            m = links.chart("^NSEI")[0]
            NIFTY["data"] = {"price": m["regularMarketPrice"], "change_pct": round(m.get("regularMarketChangePercent") or 0, 2)}
        except Exception:
            pass  # keep the last value; tried again in a minute
    b, d = psutil.sensors_battery(), psutil.disk_usage(os.path.splitdrive(WORKDIR)[0] + "\\")
    return {"cpu": psutil.cpu_percent(), "ram": psutil.virtual_memory().percent,
            "battery": b and round(b.percent), "plugged": b and b.power_plugged,
            "disk_free_gb": round(d.free / 1e9), "disk_total_gb": round(d.total / 1e9),
            "uptime_h": round((time.time() - psutil.boot_time()) / 3600, 1),
            "nifty": NIFTY["data"], "mode": "full" if trusted(request) else "limited"}


@app.get("/screen")
def screen(x_token: str = Header(None)):
    auth(x_token)
    buf = io.BytesIO()
    img = ImageGrab.grab(all_screens=True)
    img.thumbnail((1600, 1600))
    img.save(buf, "JPEG", quality=60)
    return Response(buf.getvalue(), media_type="image/jpeg")


@app.get("/shani.apk")
def apk():  # holds no secrets (the token is typed in on the phone), so it needs no token to download
    f = DATA / "shani.apk"
    if not f.exists():
        raise HTTPException(404, "APK abhi bana nahi")
    return FileResponse(f, media_type="application/vnd.android.package-archive", filename="shani.apk")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("SHANI_PORT", 8010)))
