"""Sort every tool call into green, yellow, red or never.

green   do it, it's logged
yellow  ask on the phone or HUD, one tap
red     ask, and only the PIN approves it
never   refused, nobody can approve it (payments, trade orders, switching off security, password stores)

A session that has read outside text (tainted) gets yellow raised to red. Rules match on the tool name and on the
command, path or URL inside the call. Claude Code's own permission checks still run after this.
"""
import json
import os
import re
from dataclasses import dataclass

GREEN, YELLOW, RED, NEVER = "green", "yellow", "red", "never"
ORDER = {GREEN: 0, YELLOW: 1, RED: 2, NEVER: 3}


@dataclass
class Verdict:
    level: str
    reason: str


def _rx(*parts: str) -> re.Pattern:
    return re.compile("|".join(f"(?:{p})" for p in parts), re.I)


# ── never: no approval can unlock these ──
NEVER_CMD = _rx(
    r"set-mppreference", r"add-mppreference.*exclusion", r"disable-?windowsoptionalfeature.*defender",
    r"netsh\s+advfirewall\s+set\s+\S+\s+state\s+off", r"set-netfirewallprofile.*-enabled\s+(false|0)",
    r"(sc|sc\.exe)\s+(stop|config|delete)\s+windefend", r"stop-service\s+windefend",
    r"(rm|del|remove-item|clear-content|erase|truncate)\b.*(audit\.db|audit\.log|pin\.json|approvals\.db)",
    r">\s*\S*(audit\.db|audit\.log|pin\.json)",
    r"login\s+data", r"cmdkey\s+/list", r"vaultcmd", r"\.kdbx\b", r"get-storedcredential",
    r"keyring\.get_password", r"config\.py\W+token\b", r"-m\s+(shani\.)?config\W+token\b", r"\bshani_token\b", r"\b(start|voice)\._?call\b", r"credential\s*manager.*(dump|export)", r"mimikatz", r"lsass",
    r"upi://", r"api\.kite\.trade/orders", r"/orders/(regular|amo|co|iceberg)",
)
# money.py, daylog.py and library.py: for his own voice and hands only, never for a model. Their files and the reminders by name, by a wildcard or with the whole folder,
# and the code that opens them. A shell can spell a name in many ways: this stops the plain ones (README > Security says so).
HIS_FILE = re.compile(r"\b(hisaab|chores)(\.db|\*|\?\w)|\b(day|library)\.db\b|\bdata[\\/]+day[.*?]|\bshani[\\/]+data[\\/]+lib\w*[.*?]|\bshani[\\/]+data\b(?![\\/]+[\w.-])|[*?]\.db\b"
                      # what runs later as his own words, who may come in, and what others wrote to him (routines.py, devices.py, alerts.py)
                      r"|\b(routines|devices)\.json\b|\bshani[\\/]+data[\\/]+(pilot|account|pair)\b|\bwpndatabase\b|\bwindows[\\/]+notifications\b", re.I)
HIS_CODE = re.compile(r"\b(import|from)\b[^\n;|&]*\b(money|life|daylog)\b|-m\s+(shani\.)?(money|life|daylog|library)\b"
                      r"|\bimport\s+(?:[\w.]+\s*,\s*)*(?:library|alerts|routines)\b|\bfrom\s+(?:library|alerts|routines)\s+import\b"
                      r"|-m\s+(shani\.)?(alerts|routines)\b", re.I)  # "library" and "alerts" are also plain words: only as the module
# His Claude Code and its accounts. Only he starts it: coder.py runs his own launcher, on his own words. A model that could would pick an
# account by itself, and an account's folder holds that account's login. The plain ways to write it; a shell knows more (README > Security).
HIS_CLAUDE = re.compile(r"claude-pick|\.claude-launcher|\.claude-acc\d|\bclaude_config_dir\b|\.credentials\.json|\bclaude[1-9]\b", re.I)
RUN_CLAUDE = re.compile(r"(?:^|[;&|(]\s*|\b(?:start-process|start|cmd(?:\.exe)?\s+/c|wt(?:\.exe)?|pwsh|powershell)\s+(?:-\w+\s+)*)"
                        r"[\"']?(?:[\w:\\/.~$-]*[\\/])?claude(?:\.exe|\.cmd)?[\"']?(?=\s|$)", re.I)
WRITTEN = ("content", "old_string", "new_string", "edits", "new_source")  # what goes into a file: it may speak of the folder, but no script may name the file
NEVER_TOOL = _rx(r"(place|modify|cancel)_(order|gtt)", r"delete_gtt", r"(^|_)pay(ment)?($|_)", r"checkout",
                 r"__(send_money|transfer|upi)")
PAY_URL = _rx(r"upi://", r"\bcheckout\b", r"razorpay\.com", r"paytm\.com/(pay|payment)", r"phonepe\.com", r"/payment(s)?\b",
              r"pay\.google\.com", r"billdesk", r"payu\.in")

# ── red: PIN ──
RED_CMD = _rx(
    r"\brm\s+-[a-z]*[rf]", r"remove-item\b.*-recurse", r"rmdir\s+/s", r"\bdel\s+/[sqf]", r"\bformat\s+[a-z]:",
    r"diskpart", r"cipher\s+/w", r"git\s+push\b.*(--force|-f\b)", r"git\s+reset\s+--hard", r"git\s+clean\s+-[a-z]*f",
    r"\breg(\.exe)?\s+(add|delete|import|load|unload)", r"(set|new|remove)-itemproperty\b.*\bhk(lm|cu|cr|u)",
    r"bcdedit", r"schtasks\s+/(create|delete|change)", r"set-executionpolicy", r"\bnetsh\b", r"\bshutdown\b",
    r"(stop|restart)-computer", r"takeown", r"icacls", r"(^|\s)\.env(\.\w+)?\b", r"id_(rsa|ed25519)",
    r"credentials?\.(json|toml)", r"get-credential", r"invoke-expression|\biex\b", r"curl[^|]*\|\s*(ba)?sh",
    r"(iwr|invoke-webrequest|irm|invoke-restmethod)[^|]*\|\s*iex", r"new-localuser|add-localgroupmember",
    r"uninstall-package|winget\s+uninstall",
)

# ── yellow: one tap ──
YELLOW_CMD = _rx(
    r"winget\s+(install|upgrade)", r"\bpip\s+install", r"\buv\s+(pip\s+install|add|tool\s+install)", r"npm\s+(i|install)\s+-g",
    r"\bnpx\s", r"\bchoco\s", r"\bscoop\s+install", r"git\s+push\b", r"(stop-process|taskkill|kill)\b", r"\bmove-item\b|\bmv\s",
    r"curl\b.*-(x|request)\s*(post|put|patch|delete)", r"curl\b.*\s(-d|--data|-f|--form)\s",
    r"invoke-(webrequest|restmethod)\b.*-method\s+(post|put|patch|delete)", r"send-mailmessage", r"\bgh\s+(pr|issue|release|repo)\s+(create|delete|merge|edit)",
    r"docker\s+(rm|rmi|system\s+prune)",
)

READ_TOOLS = {"Read", "Glob", "Grep", "LS", "WebSearch", "TodoWrite", "Task", "Agent", "NotebookRead", "ToolSearch",
              "ListMcpResourcesTool", "ReadMcpResourceTool", "BashOutput", "KillShell"}
OUTSIDE_TOOLS = {"WebFetch", "WebSearch"}  # results come from the internet: they taint the session
SYSTEM_DIRS = _rx(r"^[a-z]:/windows/", r"^[a-z]:/program files", r"/appdata/roaming/microsoft/windows/start menu/programs/startup",
                  r"^[a-z]:/programdata/", r"/system32/", r"/\.ssh/", r"/\.claude/settings",
                  r"/\.claude/(skills|agents|commands)/", r"shani/agents/", r"shani/data/(audit|approvals|pin)")

# MCP tools by short name (after the server prefix)
GREEN_MCP = _rx(r"^(radar_matches|shiori_day|vettly_topics|market_quote|paper_portfolio|paper_trade|paper_review|shiori_add|shiori_task|brief_today|radar_needs_you|radar_today|radar_applications|shiori_tasks_today|vettly_question|mail_recent|vault_search|claude_usage|market_backtest|alert_list|alert_add|alert_remove|savings_summary|calendar_events|drive_search|sandbox_run|client_leads?|client_lead_mark|client_demand)$",
                r"^(snapshot|screenshot|wait|waitfor|controlstatus|displayinventory|scrape|notification|app|scroll|move|shortcut)$",
                r"^(tabs_context_mcp|tabs_create_mcp|read_page|get_page_text|find|read_console_messages|read_network_requests|"
                r"navigate|resize_window|list_connected_browsers|select_browser|gif_creator|tabs_close_mcp)$",
                r"^(get_|list_|search_|read_|fetch_|quote|ltp|ohlc|historical|profile|margins|holdings|positions)",
                r"^reply$", r"^react$")
YELLOW_MCP = _rx(r"^(radar_mark|shiori_login|vettly_prep_for_job|add_chore|pause_chore|remove_chore|vault_remember|vault_forget)$", r"^(click|type|clipboard|multiselect|multiedit|process)$",
                 r"^(form_input|computer|file_upload|upload_image|browser_batch)$", r"(send|forward|create_draft|update|create|delete|label|trash)")
RED_MCP = _rx(r"^registry$", r"^javascript_tool$", r"^powershell_admin$")
OUTSIDE_MCP = _rx(r"^(read_page|get_page_text|scrape|find|navigate|read_network_requests)$",
                  r"^(radar_matches|radar_needs_you|radar_today|radar_applications|vettly_prep_for_job)$",  # scraped job posts
                  r"^(client_leads?|client_demand)$",  # posts by strangers
                  r"^(calendar_events|drive_search|sandbox_run|brief_today)$",  # invites, shared files, box output, headlines
                  r"gmail|email|mail|thread|message",
                  r"^(fetch|search_)")


def _norm(path: str) -> str:
    return path.replace("\\", "/").lower()


def _within(path: str, root: str) -> bool:
    return _norm(path).startswith(_norm(root).rstrip("/") + "/")


def _command_level(cmd: str) -> Verdict | None:
    if NEVER_CMD.search(cmd) or PAY_URL.search(cmd) and re.search(r"curl|invoke-|start\s|chrome|msedge", cmd, re.I):
        return Verdict(NEVER, "security switch, password store, payment or trade order")
    if RED_CMD.search(cmd):
        return Verdict(RED, "deletes, changes the system or touches secrets")
    if YELLOW_CMD.search(cmd):
        return Verdict(YELLOW, "installs, sends, pushes or stops something")
    return None


def classify(tool: str, tool_input: dict, *, workdir: str = "", tainted: bool = False) -> Verdict:
    """Return the verdict for one call. workdir = Shani's projects folder."""
    workdir = workdir or os.environ.get("SHANI_WORKDIR", r"C:\Users\DELL\project")
    v = _classify(tool, tool_input or {}, workdir)
    if tainted and v.level == YELLOW:
        return Verdict(RED, v.reason + "; this session read outside text, so the PIN is needed")
    return v


def _classify(tool: str, ti: dict, workdir: str) -> Verdict:
    short = tool.split("__")[-1] if tool.startswith("mcp__") else tool
    if NEVER_TOOL.search(short):
        return Verdict(NEVER, "payments and trade orders are never allowed")
    given, written = [json.dumps({k: v for k, v in ti.items() if (k in WRITTEN) == w}, ensure_ascii=False, default=str) for w in (False, True)]
    if HIS_FILE.search(given) or re.search(r"\b(hisaab|day|library)\.db", written, re.I) or HIS_CODE.search(str(ti.get("command") or ti.get("cmd") or ti.get("script") or ti.get("code") or "")):
        return Verdict(NEVER, "his money, his diary, his alerts and what he has saved stay on the laptop, and her own state is not a model's to touch")
    if HIS_CLAUDE.search(given) or RUN_CLAUDE.search(str(ti.get("command") or ti.get("cmd") or ti.get("script") or "")):
        return Verdict(NEVER, "his Claude Code and its accounts are his to open")

    url = str(ti.get("url") or ti.get("href") or "")
    if url and PAY_URL.search(url):
        return Verdict(NEVER, "payment page")

    cmd = str(ti.get("command") or ti.get("cmd") or ti.get("script") or "")
    if tool in ("Bash", "PowerShell") or short.lower() == "powershell" or (cmd and short.lower() in ("shell", "run_command")):
        return _command_level(cmd) or Verdict(GREEN, "ordinary command")

    if tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        path = str(ti.get("file_path") or ti.get("notebook_path") or "")
        if SYSTEM_DIRS.search(_norm(path)):
            return Verdict(RED, "writes into a system, startup, secrets or guard folder")
        if workdir and not _within(path, workdir):
            return Verdict(YELLOW, "writes outside your projects folder")
        return Verdict(GREEN, "edits inside your projects")

    if tool in READ_TOOLS or tool == "WebFetch":
        return Verdict(GREEN, "reads only")

    if tool == "mcp__system__do":
        return Verdict(GREEN, "opens apps, settings, volume, media or locks the screen")

    if tool.startswith("mcp__"):
        low = short.lower()
        if low == "filesystem":
            mode = str(ti.get("mode") or ti.get("action") or "").lower()
            path = str(ti.get("path") or "")
            if mode in ("delete", "remove"):
                return Verdict(RED, "deletes files")
            if mode in ("write", "move", "copy", "create") and (SYSTEM_DIRS.search(_norm(path)) or not _within(path, workdir)):
                return Verdict(YELLOW, "writes outside your projects folder")
            return Verdict(GREEN, "file read or a write inside your projects")
        if RED_MCP.search(low):
            return Verdict(RED, "registry or page scripts")
        if GREEN_MCP.search(low):
            return Verdict(GREEN, "safe tool")
        if YELLOW_MCP.search(low):
            return Verdict(YELLOW, "types, clicks, sends or changes something")
        return Verdict(YELLOW, "a tool the guard doesn't know yet")

    return Verdict(GREEN, "built-in tool")


SCREEN = re.compile(r"shani[\\/]+data[\\/]+screen\.jpe?g$", re.I)  # the picture of his screen that server.py takes for "meri screen pe kya hai"


def reads_outside(tool: str, tool_input: dict | None = None) -> bool:
    """True when this tool's result is outside text (web, mail, a page, his screen) that could carry prompt injection."""
    if tool in OUTSIDE_TOOLS:
        return True
    if tool == "Read" and SCREEN.search(str((tool_input or {}).get("file_path") or "")):  # whatever stands on the screen: a web page, a mail
        return True
    if tool.startswith("mcp__"):
        return bool(OUTSIDE_MCP.search(tool.split("__")[-1].lower()) or "gmail" in tool.lower())
    return False
