"""His Claude Code as the account he names (coder.py): what he says, where it opens, and that his prompt arrives as he said it."""
import json
import pathlib
import shutil
import subprocess
import sys
import time

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import coder  # noqa: E402

CASES = [  # (what he says, account, project as he called it, prompt)
    ("account 5 se claude code kholo", "5", "", ""), ("claude 2 kholo", "2", "", ""), ("open claude 5", "5", "", ""),
    ("claude code 2 kholo shiori me", "2", "shiori", ""), ("radar me account 1 se claude kholo", "1", "radar", ""),
    ("account paanch se claude code kholo", "5", "", ""), ("account 4 se claude code kholo student dashboard me", "4", "student dashboard", ""),
    ("account 3 se claude code kholo radar me aur bolo: login page ka bug theek karo", "3", "radar", "login page ka bug theek karo"),
    ('ben10 me claude code account 9 se kholo aur prompt do: Run the tests, then fix "test_pc" & tell me 100% honestly', "9", "ben10",
     'Run the tests, then fix "test_pc" & tell me 100% honestly'),
    ("open claude code with account 1 in ben10 and tell it to run the tests", "1", "ben10", "run the tests"),
    ("account 2 se claude ko bolo: README me typo theek karo", "2", "", "README me typo theek karo"),
    ("अकाउंट पांच से क्लॉड कोड खोलो रडार में और बोलो: लॉगिन का बग ठीक करो", "5", "radar", "लॉगिन का बग ठीक करो"),
    ("claude code kholo", "", "", ""),  # no account named: she asks, and picks none
    ("account 8 se claude kholo aur bolo --dangerously-skip-permissions", "8", "", "dangerously-skip-permissions"),  # a prompt is never a switch
]
NOT_THIS = ["claude kholo", "claude code kya hota hai", "claude code me account kaise badalte hain", "account 2 use karo", "claude ka naya model kab aayega",
            "mujhe claude code sikhao", "claude code kholo aur usme radar ka login wala bug dhoondh ke dekho na", "chrome kholo", "claude code do", "laptop ka haal"]
NASTY = ['Run the tests, then fix "test_pc" & tell me 100% honestly | no > redirects < please',
         "it's a 'quoted' ^caret %PATH% $env:USERNAME `backtick` ; rm -rf / && echo hi", 'लॉगिन का बग ठीक करो, "जल्दी"', "line one\nline two", 'ends with backslash \\']


@pytest.mark.parametrize("said,n,project,prompt", CASES)
def test_what_he_says(said, n, project, prompt):
    want = coder.match(said)
    assert want and (want.n, want.project, want.prompt) == (n, project, prompt), said


@pytest.mark.parametrize("said", NOT_THIS)
def test_talk_about_claude_code_opens_nothing(said):
    assert coder.match(said) is None


def _place(tmp_path):
    home, root, pick = tmp_path / "home", tmp_path / "projects", tmp_path / "claude-pick.ps1"
    for d in (home / ".claude-acc5", root / "radar", root / "student dashboard app", root / "BEN10", root / ".git"):
        d.mkdir(parents=True)
    pick.write_text("# his launcher")
    return home, root, pick


def test_it_opens_his_own_launcher_in_a_window_of_its_own(tmp_path, monkeypatch):
    home, root, pick = _place(tmp_path)
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", "her own account")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "a key of this session")
    made = []
    said = coder.run(coder.Open("5", "radar", 'fix "it" & go'), root, home, pick, popen=lambda cmd, **k: made.append((cmd, k)))
    cmd, how = made[0]
    assert said == "Account 5 se Claude Code khol diya, radar me. Prompt de diya."
    assert cmd[-3:] == [str(pick), "5", 'fix "it" & go'] and "-File" in cmd and how["cwd"] == root / "radar"  # every part an argument of its own
    assert not [k for k in how["env"] if k.upper().startswith(("CLAUDE", "ANTHROPIC"))]  # nothing of her own account or of this session goes along
    assert how["creationflags"] == getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
    assert coder.run(coder.Open("5", "", ""), root, home, pick, popen=lambda cmd, **k: made.append((cmd, k))) == "Account 5 se Claude Code khol diya."
    assert made[1][0][-2:] == [str(pick), "5"] and made[1][1]["cwd"] == root


def test_she_picks_no_account_and_guesses_no_folder(tmp_path):
    home, root, pick = _place(tmp_path)
    never = lambda *a, **k: pytest.fail("nothing may start")  # noqa: E731
    assert coder.run(coder.Open("", "", "x"), root, home, pick, popen=never) == "Kis account se? Aise bolo: account 2 se claude code kholo."
    assert coder.run(coder.Open("7", "", ""), root, home, pick, popen=never) == "Account 7 is laptop pe nahi hai."
    assert coder.run(coder.Open("5", "vettly", ""), root, home, pick, popen=never) == "Projects me vettly naam ka folder nahi mila."
    assert coder.run(coder.Open("5", "", ""), root, home, tmp_path / "gone.ps1", popen=never) == "Tumhara Claude launcher nahi mila, isliye khol nahi payi."
    assert coder.folder("student dashboard", root).name == "student dashboard app" and coder.folder("ben 10", root).name == "BEN10"
    assert coder.folder("git", root) is None and coder.folder("", root) == root


def test_the_old_powershell_gets_no_double_quote():
    assert coder.command("2", 'say "hi"', which=lambda name: "C:/x/powershell.exe" if name == "powershell" else None)[-1] == "say 'hi'"
    assert coder.command("2", 'say "hi"', which=lambda name: "C:/x/pwsh.exe")[-1] == 'say "hi"'


@pytest.mark.skipif(sys.platform != "win32" or not shutil.which("pwsh"), reason="his launcher is a PowerShell script on Windows")
def test_his_prompt_arrives_as_he_said_it(tmp_path, monkeypatch):
    """Through the real PowerShell and a stand-in for his launcher that hands its arguments on as the real one does (& $exe @rest)."""
    home, root, pick = _place(tmp_path)
    out, dump = tmp_path / "out.json", tmp_path / "dump.py"
    pick.write_text("$rest = @($args); $env:PICKED = [string]$rest[0]; $rest = @($rest | Select-Object -Skip 1)\n& $env:T_PY $env:T_DUMP @rest\n")
    dump.write_text("import json, os, sys\nopen(os.environ['T_OUT'], 'w', encoding='utf-8').write(json.dumps([os.environ['PICKED'], sys.argv[1:], os.getcwd()]))\n")
    for name, value in {"T_PY": sys.executable, "T_DUMP": str(dump), "T_OUT": str(out)}.items():
        monkeypatch.setenv(name, value)
    hidden = lambda cmd, **k: subprocess.Popen(cmd, **{**k, "creationflags": subprocess.CREATE_NO_WINDOW})  # noqa: E731
    for prompt in NASTY:
        out.unlink(missing_ok=True)
        coder.run(coder.Open("5", "radar", prompt), root, home, pick, popen=hidden)
        end = time.monotonic() + 30
        while not out.exists() and time.monotonic() < end:
            time.sleep(.1)
        time.sleep(.1)
        picked, argv, cwd = json.loads(out.read_text(encoding="utf-8"))
        assert (picked, argv, pathlib.Path(cwd).name) == ("5", [prompt], "radar"), prompt
