"""What Shani knows about Shailesh's work: his resume, his portfolio and his public GitHub, read into the vault.

    python shani/about.py       read them again now (the "about" chore does it every Sunday)

Each source is replaced as a whole, so what he takes out of the resume is gone here too. What he told her himself stays.
The top of the resume (phone, mail, city) is not read, and no model is asked.
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import vault  # noqa: E402

RESUME = pathlib.Path(os.environ.get("SHANI_RESUME") or pathlib.Path.home() / "OneDrive/Attachments/Desktop/resume/main/shailesh_upadhyay_resume.txt")
PORTFOLIO = pathlib.Path(os.environ.get("SHANI_WORKDIR", r"C:\Users\DELL\project")) / "shailesh-upadhyay" / "src" / "data.ts"
REPOS = "https://api.github.com/users/SHAILESH-RS-UPADHYAY/repos?per_page=100&sort=pushed"


def resume(text: str) -> list[str]:
    """One fact per line of the plain text resume, each with the job or project it belongs to."""
    out, section = [], ""
    for block in re.split(r"\n\s*\n", text.replace("\r\n", "\n")):
        lines = block.strip().splitlines()
        if lines and lines[0].isupper():
            section = lines.pop(0).capitalize()
        if not section or not lines:  # above the first section are his name, phone and mail
            continue
        points = [x[2:] for x in lines if x.startswith("- ")]
        heads = [x.replace(" | ", ", ") for x in lines if not x.startswith("- ")]
        if points:
            name = (lines[1] if section == "Experience" else lines[0]).split(" | ")[0]
            out += [f"{section}: " + "; ".join(heads), *(f"{name}: {x}" for x in points)]
        else:
            out += [f"{section}: {x}" for x in heads]
    return out


def portfolio(d: dict) -> list[str]:
    """The jobs and all the projects on his site. The resume has room for four."""
    out = []
    for job in d.get("experience", []):
        for part in re.split(r"(?:^|\n)→ ", "\n".join(job.get("lines", [])))[1:]:
            out.append(f"{job['org']}: " + "; ".join(x.strip() for x in part.splitlines() if not x.startswith("#")))
    for p in d.get("products", []):
        links = ", ".join(x["href"] for x in p.get("links", []))
        out.append(f"Project {p['name']} ({p['kind']}, {p.get('status', '')}): {p['text']} Stack: {', '.join(p.get('stack', []))}. {links}")
    return out


def github(rows: list[dict]) -> list[str]:
    return [f"GitHub repo {r['name']} ({r['language'] or 'no code'}): {r['description'] or 'no description'}" for r in rows if not r["fork"]]


def _portfolio_file() -> dict:
    """data.ts as plain data. Node runs TypeScript files by itself since version 23.6."""
    js = "import(process.argv[1]).then(m => console.log(JSON.stringify(m)))"
    return json.loads(subprocess.run([shutil.which("node") or "node", "--input-type=module", "-e", js, PORTFOLIO.as_uri()], capture_output=True,
                                     text=True, encoding="utf-8", timeout=60, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout)


def _repos() -> list[dict]:
    import httpx

    return httpx.get(REPOS, timeout=20).raise_for_status().json()


def refresh(path: pathlib.Path | None = None, sources: dict | None = None) -> str:
    """Read every source again. One that fails, or is suddenly empty, keeps its old facts."""
    done = []
    for name, read in (sources or {"resume": lambda: resume(RESUME.read_text(encoding="utf-8")), "portfolio": lambda: portfolio(_portfolio_file()),
                                   "github": lambda: github(_repos())}).items():
        try:
            facts = [" ".join(x.split())[:1000] for x in read()]
        except Exception as e:  # file moved, no network, node missing
            done.append(f"{name} nahi mila ({type(e).__name__})")
            continue
        if facts:
            vault.replace(name, facts, path=path)
        done.append(f"{name} {len(facts)}")
    return "Tumhare baare me padha: " + ", ".join(done) + "."


if __name__ == "__main__":
    print(refresh())
