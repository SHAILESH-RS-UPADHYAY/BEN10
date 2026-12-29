"""The rest of the laptop by one line (pc.py): what he says -> what is done, with no window, file or switch of this laptop touched."""
import os
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import pc  # noqa: E402
import system  # noqa: E402

CASES = [  # (what he says, kind, arg, how)
    ("chrome band karo", "close", "chrome", ""), ("Chrome band kar do", "close", "chrome", ""), ("close vs code", "close", "vs code", ""),
    ("chrome window band karo", "close", "chrome", ""), ("ye window band karo", "close", "", ""), ("close this window", "close", "", ""),
    ("notepad ko zabardasti band karo", "kill", "notepad", ""), ("force close spotify", "kill", "spotify", ""), ("kill chrome", "kill", "chrome", ""),
    ("chrome saamne lao", "front", "chrome", ""), ("switch to notepad", "front", "notepad", ""),
    ("ye window chhoti karo", "size", "", "min"), ("window left karo", "size", "", "left"), ("chrome minimize karo", "size", "chrome", "min"),
    ("chrome ko bada karo", "size", "chrome", "max"), ("window wapas karo", "size", "", "restore"),
    ("neeche scroll karo", "keys", "pagedown", ""), ("scroll up", "keys", "pageup", ""), ("agla tab", "keys", "ctrl+tab", ""),
    ("pichhla tab", "keys", "ctrl+shift+tab", ""), ("naya tab", "keys", "ctrl+t", ""), ("tab band karo", "keys", "ctrl+w", ""),
    ("pichhe jao", "keys", "alt+left", ""), ("refresh karo", "keys", "f5", ""), ("copy karo", "keys", "ctrl+c", ""), ("paste kar do", "keys", "ctrl+v", ""),
    ("undo karo", "keys", "ctrl+z", ""),
    ("type karo hello world", "type", "hello world", ""), ("type karo: Hello, kaise ho?", "type", "Hello, kaise ho?", ""),
    ("type: https://github.com/x?a=1", "type", "https://github.com/x?a=1", ""), ("ye copy karo: Meeting 10:30 pe hai", "copy", "Meeting 10:30 pe hai", ""),
    ("laptop ka haal", "report", "", ""), ("laptop ka haal batao", "report", "", ""), ("system check", "report", "", ""),
    ("mere computer ki health batao", "report", "", ""), ("check my pc", "report", "", ""), ("laptop analyze karo", "report", "", ""),
    ("kitni ram bachi hai", "report", "", ""), ("kaun sabse zyada ram le raha hai", "report", "", ""),
    ("laptop slow kyun hai", "slow", "", ""), ("laptop itna slow kyun chal raha hai", "slow", "", ""), ("startup apps batao", "startup", "", ""),
    ("temp files saaf karo", "clean", "", ""), ("kachra saaf kar do", "clean", "", ""), ("recycle bin khali karo", "bin", "", ""),
    ("laptop band karo", "power", "", "off"), ("shutdown karo", "power", "", "off"), ("restart karo", "power", "", "restart"),
    ("laptop restart kar do", "power", "", "restart"), ("laptop sula do", "power", "", "sleep"), ("sleep karo", "power", "", "sleep"),
    ("sign out karo", "power", "", "signout"), ("shutdown cancel karo", "power", "", "cancel"),
    ("dark mode chalu karo", "dark", "1", ""), ("dark mode band karo", "dark", "0", ""), ("light mode", "dark", "0", ""), ("dark mode", "dark", "1", ""),
    ("mera ip", "ip", "", ""), ("ip address batao", "ip", "", ""),
    # as Chrome's hi-IN recognition writes them
    ("क्रोम बंद करो", "close", "chrome", ""), ("नोटपैड को जबरदस्ती बंद करो", "kill", "notepad", ""), ("क्रोम सामने लाओ", "front", "chrome", ""),
    ("विंडो छोटी करो", "size", "", "min"), ("नीचे स्क्रॉल करो", "keys", "pagedown", ""), ("अगला टैब", "keys", "ctrl+tab", ""),
    ("टाइप करो: नमस्ते दुनिया", "type", "नमस्ते दुनिया", ""), ("लैपटॉप का हाल बताओ", "report", "", ""), ("लैपटॉप स्लो क्यों है", "slow", "", ""),
    ("टेंप फाइल्स साफ करो", "clean", "", ""), ("रीसायकल बिन खाली करो", "bin", "", ""), ("लैपटॉप बंद करो", "power", "", "off"),
    ("लैपटॉप सुला दो", "power", "", "sleep"), ("डार्क मोड चालू करो", "dark", "1", ""),
]
NOT_HERS = [  # other parts of her take these, or they are questions for the brain
    "awaaz band karo", "gaana band karo", "sunna band karo", "mail banana band karo", "vettly ki nigrani band karo", "alarm band karo",
    "type c charger kya hota hai", "typescript me interface kaise banate hain", "copy karo jo maine upar likha hai", "laptop lock karo", "chrome kholo",
    "mujhe batao ki laptop ka haal kaisa hai aur kya mujhe naya laptop lena chahiye ya nahi", "restart ho jao", "volume neeche karo",
    "brightness poori karo", "window", "gym gaya", "aaj 500 kharch kiya", "radar me naye jobs dikhao", "ye kya hai", "band karo", "nifty ka haal",
]


@pytest.mark.parametrize("said,kind,arg,how", CASES)
def test_what_he_says(said, kind, arg, how):
    a = pc.match(said)
    assert a and (a.kind, a.arg, a.how) == (kind, arg, how), said
    assert system.match(said, mine=True, apps={}) is None, said  # server.py asks system.py first: it must leave these alone


@pytest.mark.parametrize("said", NOT_HERS)
def test_what_is_not_for_this_part(said):
    assert pc.match(said) is None


def test_she_asks_before_what_cannot_be_undone(monkeypatch):
    monkeypatch.setattr(pc, "_old_temp", lambda *a: (0, 0, []))
    monkeypatch.setattr(pc, "_bin", lambda: (0, 0))
    asked = {said: pc.question(pc.match(said)) for said in ("chrome band karo", "laptop ka haal", "shutdown cancel karo", "temp files saaf karo",
                                                             "recycle bin khali karo", "agla tab", "type karo x", "kill chrome", "laptop band karo",
                                                             "restart karo", "laptop sula do", "sign out karo")}
    assert [said for said, ask in asked.items() if ask] == ["kill chrome", "laptop band karo", "restart karo", "laptop sula do", "sign out karo"]
    assert all(ask.endswith("?") or "?" in ask for ask in asked.values() if ask)  # the listener then waits for his yes or no
    monkeypatch.setattr(pc, "_old_temp", lambda *a: (12, 3_400_000, []))
    monkeypatch.setattr(pc, "_bin", lambda: (4, 9))
    assert pc.question(pc.Act("clean")) == "Temp folder me 12 purani files hain, 3 MB. Hata dun?"
    assert pc.question(pc.Act("bin")) == "Recycle bin me 4 cheezein hain. Hamesha ke liye hata dun?"


def test_yes_and_no():
    for said in ("haan", "haan kar do", "ji", "yes", "ok", "theek hai", "kar do", "bilkul", "haan ji"):
        assert pc.YES.match(said) and not pc.NO.match(said), said
    for said in ("nahi", "nahi rehne do", "mat karo", "no", "cancel", "ruko"):
        assert pc.NO.match(said) and not pc.YES.match(said), said
    for said in ("haan par pehle save kar lo", "kya hoga", "chrome kholo", "haan nahi", "nahi haan kar do", ""):
        assert not pc.YES.match(said), said


def test_which_windows_a_name_means():
    wins = [pc.Win(1, "Inbox - Gmail - Google Chrome", "chrome", 10), pc.Win(2, "notes.txt - Notepad", "notepad", 11),
            pc.Win(3, "pc.py - ben10 - Visual Studio Code", "code", 12), pc.Win(4, "Calculator", "applicationframehost", 13),
            pc.Win(5, "Downloads - File Explorer", "explorer", 14), pc.Win(6, "Windows PowerShell", "windowsterminal", 15),
            pc.Win(7, "YouTube - Brave", "brave", 16), pc.Win(8, "Settings", "applicationframehost", 13)]
    hit = lambda said: [w.hwnd for w in pc.named(said, wins)]  # noqa: E731
    assert hit("chrome") == [1] and hit("notepad") == [2] and hit("vs code") == hit("code") == [3] and hit("calculator") == hit("calc") == [4]
    assert hit("file explorer") == hit("explorer") == [5] and hit("terminal") == [6] and hit("settings") == [8]
    assert hit("gmail") == hit("youtube") == hit("inbox") == []  # a page in a browser is no program: its whole window would go
    assert hit("spotify") == hit("ab") == []
    assert [w.label for w in wins[:4]] == ["chrome", "notepad", "visual studio code", "calculator"]


def test_only_old_plain_files_of_the_temp_folder_go(tmp_path):
    now = 2_000_000_000.0
    temp, outside = tmp_path / "Temp", tmp_path / "Documents"
    (temp / "deep").mkdir(parents=True)
    outside.mkdir()
    old, new, deep, mine = temp / "old.log", temp / "new.log", temp / "deep" / "x.tmp", outside / "resume.pdf"
    for f, age in ((old, 3), (new, .5), (deep, 30), (mine, 400)):
        f.write_bytes(b"x" * 1000)
        os.utime(f, (now - age * 86400, now - age * 86400))
    try:
        (temp / "link").symlink_to(outside, target_is_directory=True)
    except OSError:  # Windows without the right to make links
        pass
    n, size, files = pc._old_temp(temp, now)
    assert (n, size) == (2, 2000) and sorted(f.name for f in files) == ["old.log", "x.tmp"]
    assert pc.clean(temp, now) == "2 files hata di, 0 MB khula."
    assert not old.exists() and not deep.exists() and new.exists() and mine.exists()
    assert pc.clean(temp, now) == "Temp folder me hatane layak kuch purana nahi hai."
    assert pc._old_temp(tmp_path / "nahi hai", now) == (0, 0, []) and pc._old_temp(pathlib.Path(""), now) == (0, 0, [])


def test_the_temp_folder_is_only_ever_a_temp_folder(monkeypatch, tmp_path):
    monkeypatch.setenv("TEMP", str(tmp_path / "Documents"))
    assert pc._temp() == pathlib.Path("")
    monkeypatch.setenv("TEMP", str(tmp_path / "Temp"))
    assert pc._temp() == tmp_path / "Temp"


def test_how_the_laptop_is_doing_reads_as_a_sentence():
    said = pc.report()
    assert said.startswith(("CPU ", "RAM ", "C ")) or "CPU " in said
    assert "Sabse zyada RAM: " in said and "ghante se chalu hai." in said and "None" not in said
    assert "CPU" in pc.report(slow=True)


def test_his_words_are_typed_as_he_wrote_them():
    assert pc.match("type karo: Dear Sir, kal 10:30 pe?  Thanks.").arg == "Dear Sir, kal 10:30 pe?  Thanks."
    assert pc.match("ye type karo: " + "x" * 900).arg == "x" * 900 and pc.match("type karo: " + "x" * 1300) is None
    assert pc.match("type karo hello").private and pc.match("ye copy karo: abc").private and not pc.match("chrome band karo").private
