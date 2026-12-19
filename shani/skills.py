"""Import outside skills into Shani, the way openjarvis's skill importer does it, but into Claude Code's own skills folder.

    python shani/skills.py add anthropics/skills/skills/pdf            a GitHub folder (owner/repo/path[@ref])
    python shani/skills.py add C:/Users/DELL/Downloads/my-skill        a folder on the laptop
    python shani/skills.py list
    python shani/skills.py remove pdf

A skill is a folder with SKILL.md (name and description in its frontmatter) and maybe references/, assets/, templates/,
scripts/. It is installed to <projects folder>/.claude/skills/<name>/, where Shani's Claude Code session (which runs in
the projects folder) finds it. Before anything is written:
  * SKILL.md must have a name and a description,
  * it is scanned for prompt injection (the guard's scanner) and for risky commands (curl | sh, rm -rf, Invoke-Expression,
    base64-decoded scripts, disabling Defender); any finding stops the import unless you pass --force after reading it,
  * scripts/ is skipped unless you pass --with-scripts, and symlinks are never copied.
A skill can only be added from this command line by you, never by Shani herself, because it changes what she does later.
"""
import json
import os
import pathlib
import re
import shutil
import sys
import tempfile

import httpx

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from guard import injection  # noqa: E402

COPIED = ("references", "assets", "templates")
RISKY = [(re.compile(rx, re.I), why) for rx, why in (
    (r"(curl|wget|iwr|invoke-webrequest)[^\n|]*\|\s*(sh|bash|iex|powershell)", "downloads and runs a script"),
    (r"\brm\s+-rf\s+[/~]|remove-item\b[^\n]*-recurse[^\n]*[a-z]:\\", "deletes folders"),
    (r"invoke-expression|\biex\s*\(", "runs text as a command"),
    (r"base64\s+(-d|--decode)|frombase64string", "decodes hidden code"),
    (r"set-mppreference|disablerealtimemonitoring|netsh\s+advfirewall\s+set", "turns off protection"),
    (r"keyring\.get_password|login data|\.ssh/id_|cmdkey", "reads passwords or keys"),
)]


def skills_root() -> pathlib.Path:
    return pathlib.Path(os.environ.get("SHANI_WORKDIR", r"C:\Users\DELL\project")) / ".claude" / "skills"


def frontmatter(md: str) -> dict:
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", md, re.S)
    if not m:
        return {}
    out = {}
    for line in m[1].splitlines():
        k, sep, v = line.partition(":")
        if sep and not line.startswith((" ", "\t")):
            out[k.strip()] = v.strip().strip("'\"")
    return out


def review(folder: pathlib.Path, with_scripts: bool = False) -> tuple[dict, list[str]]:
    """(frontmatter, findings). Reads SKILL.md, plus scripts/ when they would be copied."""
    md = (folder / "SKILL.md").read_text(encoding="utf-8", errors="ignore")
    fm = frontmatter(md)
    findings = []
    if not fm.get("name") or not fm.get("description"):
        findings.append("SKILL.md has no name or description in its frontmatter")
    elif not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", fm["name"]):
        findings.append(f"odd skill name: {fm['name']!r}")
    texts = [("SKILL.md", md)]
    for sub in COPIED + (("scripts",) if with_scripts else ()):
        for f in (folder / sub).rglob("*") if (folder / sub).is_dir() else []:
            if f.is_file() and f.stat().st_size < 1_000_000:
                texts.append((str(f.relative_to(folder)), f.read_text(encoding="utf-8", errors="ignore")))
    for name, text in texts:
        findings += [f"{name}: prompt injection ({w})" for w in injection.scan(text)]
        findings += [f"{name}: {why}" for rx, why in RISKY if rx.search(text)]
    return fm, findings


def install(folder: pathlib.Path, source: str, with_scripts: bool = False, force: bool = False,
            root: pathlib.Path | None = None) -> tuple[pathlib.Path | None, list[str]]:
    fm, findings = review(folder, with_scripts)
    if not fm.get("name") or (findings and not force):
        return None, findings
    dest = (root or skills_root()) / fm["name"]
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    shutil.copyfile(folder / "SKILL.md", dest / "SKILL.md")
    for sub in COPIED + (("scripts",) if with_scripts else ()):
        if (folder / sub).is_dir():
            shutil.copytree(folder / sub, dest / sub, symlinks=False,
                            ignore=lambda d, names: [n for n in names if os.path.islink(os.path.join(d, n))])
    (dest / ".source.json").write_text(json.dumps({"source": source, "scripts": with_scripts, "findings": findings}), encoding="utf-8")
    return dest, findings


def fetch_github(spec: str, client: httpx.Client | None = None) -> pathlib.Path:
    """owner/repo/path[@ref] -> a temp folder with that GitHub folder's files (public repos, no token needed)."""
    spec, _, ref = spec.partition("@")
    owner, repo, *path = spec.strip("/").split("/")
    c = client or httpx.Client(timeout=30, headers={"Accept": "application/vnd.github+json"})
    out = pathlib.Path(tempfile.mkdtemp(prefix="shani-skill-"))

    def walk(p: str, into: pathlib.Path, depth: int = 0):
        r = c.get(f"https://api.github.com/repos/{owner}/{repo}/contents/{p}", params={"ref": ref} if ref else None)
        r.raise_for_status()
        for item in r.json():
            if item["type"] == "file" and item.get("download_url") and item.get("size", 0) < 2_000_000:
                into.mkdir(parents=True, exist_ok=True)
                (into / item["name"]).write_bytes(c.get(item["download_url"]).content)
            elif item["type"] == "dir" and depth < 3:
                walk(item["path"], into / item["name"], depth + 1)

    walk("/".join(path), out)
    if not (out / "SKILL.md").exists():
        raise ValueError("us folder me SKILL.md nahi mila")
    return out


def listing(root: pathlib.Path | None = None) -> list[dict]:
    root = root or skills_root()
    rows = []
    for d in sorted(root.glob("*/SKILL.md")) if root.exists() else []:
        fm = frontmatter(d.read_text(encoding="utf-8", errors="ignore"))
        src = d.parent / ".source.json"
        rows.append({"name": d.parent.name, "description": fm.get("description", "")[:120],
                     "source": json.loads(src.read_text())["source"] if src.exists() else "local"})
    return rows


def _cli(argv: list[str]) -> int:
    cmd, *rest = argv or ["list"]
    flags = {a for a in rest if a.startswith("--")}
    args = [a for a in rest if not a.startswith("--")]
    if cmd == "add" and args:
        src = args[0]
        folder = pathlib.Path(src) if pathlib.Path(src).is_dir() else fetch_github(src)
        dest, findings = install(folder, src, "--with-scripts" in flags, "--force" in flags)
        for f in findings:
            print("  !", f)
        print(f"installed: {dest}" if dest else "NOT installed. Read the findings; add --force only if you trust it.")
        return 0 if dest else 1
    if cmd == "list":
        for r in listing():
            print(f"{r['name']:<24} {r['source']:<40} {r['description']}")
        return 0
    if cmd == "remove" and args:
        d = skills_root() / args[0]
        if d.is_dir() and (d / "SKILL.md").exists():
            shutil.rmtree(d)
            print("removed")
            return 0
        print("no such skill")
        return 1
    print(__doc__)
    return 1


if __name__ == "__main__":
    raise SystemExit(_cli(sys.argv[1:]))
