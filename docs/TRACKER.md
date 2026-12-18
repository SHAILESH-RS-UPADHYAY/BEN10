# Shani tracker

Ye file batati hai ki Shani pe kya kaam ho chuka hai, kis commit me, aur aage kya karna hai. Kaam Claude Duet (claude.ai) me shuru hua. Agar laptop pe Claude Code se aage badhana ho, use pehle ye file, phir `CLAUDE.md` aur `docs/SHANI_PLAN.md` padhwao, aur bolo "Phase N se aage badho".

**Abhi kahan:** Phase 0 aur 1 ho gaye. Agla: Phase 2 (Tez dimaag, chalu session).

## Shailesh ke niyam (har phase me)

- Commit author `Shailesh Upadhyay <shaileshrsupadhyay@gmail.com>`. Claude ya koi AI author/co-author nahi.
- Seedha `main` pe, har phase ek saaf commit, phir push. Subject simple, body 2-3 line.
- Har phase se pehle research, aur us phase ke skills/MCPs (plan ka section 6).
- Pehle se install cheezein pehle. Laptop pe naya install sirf poochke.
- Free ya sabse sasta tareeka. Har phase me kharcha likha jayega.
- Koi asli trade order nahi, koi payment nahi, Claude accounts ka auto-switch nahi, company data alag.

## Phases ka haal

| Phase | Kya | Haal | Commit |
|---|---|---|---|
| 0 | Neev saaf (foundation) | ho gaya | b919e9f |
| 1 | Safety core | ho gaya | dekho neeche |
| 2 | Tez dimaag (chalu session) | agla | |
| 3 | Poora laptop (Windows-MCP + Chrome) | | |
| 4 | Phone se poora laptop | | |
| 5 | Background me apne aap kaam | | |
| 6 | Radar, Shiori, Vettly ke links | | |
| 7 | Interview mail verify + personal data vault | | |
| 8 | Claude usage tracker | | |
| 9 | Awaaz (wake word) | | |
| 10 | Trading (analysis, signals, alerts) | | |

## Log

### Phase 0: Neev saaf (19 Dec 2026)

Research: ruff aur pytest ke config, gitleaks pre-commit aur GitHub Action, Trail of Bits aur Anthropic ke security skills, Claude Code Channels, Remote Control, statusline aur OpenTelemetry docs, Windows-MCP, Kite MCP. Saar `docs/SHANI_PLAN.md` ke section 3 aur 6 me.

Kiya:
- `docs/SHANI_PLAN.md`: poora plan, 11 phases, 4 bade goals ke order me, har phase me toolbox aur kharcha.
- `README.md` naya, `CLAUDE.md` (Claude Code ke liye repo ke niyam), `THIRD_PARTY_NOTICES.md` (openjarvis Apache-2.0).
- `pyproject.toml` (ruff, pytest), `requirements-dev.txt`, `.pre-commit-config.yaml` (ruff + gitleaks).
- `shani/config.py`: settings ek jagah, `secret()` pehle Windows Credential Manager (optional `keyring`) phir env var.
- `shani/redact.py`: keys, tokens, card numbers audit log me jaane se pehle chhupana (openjarvis se adapt). `server.py` ab audit log me isi se likhta hai.
- Tests pytest pe: `test_market.py` function me, naye `test_redact.py` aur `test_config.py`. 6 tests pass.
- CI (`tests.yml`): ruff + pytest + gitleaks secret scan.
- Do chhote bug fix `links.py` me (ruff ne pakde): exception chaining aur `zip(strict=False)`.

Kharcha: ₹0.

Laptop pe karna (jab pull karo): `pip install -r requirements-dev.txt`, phir `pre-commit install`. `keyring` chahiye to `pip install keyring` (optional, isse secrets Credential Manager me jate hain).

Baaki: kuch nahi.
Atka: kuch nahi.

Note: "kuch bhi kholo" (volume, apps, settings) seedha command se, Phase 3 me jod diya (Shailesh ka 19 Dec ka kehna).

### Phase 1: Safety core (19 Dec 2026)

Research: Claude Code hooks docs (PreToolUse/PostToolUse JSON, exit 2, `"onFailure": "block"` v2.1.295+), openjarvis ke
security files (injection scanner, audit hash chain, approval store, loop guard, taint), prompt injection pe papers jo ROADMAP me hain.

Kiya:
- `shani/guard/`: `hook.py` (Claude Code hook), `rules.py` (hara/peela/laal/kabhi nahi), `injection.py` (Hinglish bhi),
  `state.py` (session taint + loop guard), `audit.py` (SQLite hash chain, secrets chhupe), `approvals.py` (queue + scrypt PIN, 5 galat = 15 min lock).
- `server.py`: har `claude -p` ke saath `--settings data/settings.json` (hook, fail closed), naye routes `GET /approvals`,
  `POST /approvals/{id}`, `GET /audit`. Approval sirf laptop ya Tailscale se. System prompt me niyam.
- HUD (`hud.html`): approval dialog, har 3 sec check; laal pe PIN box. Design wahi, sirf ek dialog joda (APK bhi CI se naya banega).
- Taint: web page, mail, Chrome page padhne ke baad us session ke peele kaam laal (PIN) ho jaate hain.
- Tests: `test_guard.py` (rules, scan, audit tamper, PIN, lockout, loop, hook end-to-end) aur `test_redteam.py`
  (`docs/REDTEAM.md` ki list). 42 tests pass.
- Per-device tokens Phase 4 me shift kiye (plan update).

Kharcha: ₹0 (sirf Python stdlib: sqlite3, hashlib.scrypt).

Laptop pe karna (pull ke baad): `python shani/guard/approvals.py set-pin` (6-12 digit PIN). Claude Code v2.1.295+ chahiye (`claude --version`).

Baaki: Telegram pe approval notification Phase 4 me.
Atka: kuch nahi.
