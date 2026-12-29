"""Say something out loud on the laptop, in the background, with Windows' own voice (System.Speech). Free, offline.
play() plays a sound file. neural() makes one with Microsoft's natural Hindi voice (edge-tts: free, no key, needs
internet; the text goes to Microsoft). voice.py and the HUD use it.

The text or file path goes in through an environment variable, never into the command line, so nothing in a mail
subject can turn into a PowerShell command. On other systems, or if it fails, it quietly does nothing.
"""
import os
import re
import subprocess
import sys

# Swara reads Roman Hinglish as clearly as Devanagari; the en-US multilingual voices don't (docs/VOICE.md has the test).
VOICE = os.environ.get("SHANI_VOICE", "hi-IN-SwaraNeural")
INTERVIEWER = "Interviewer: "  # practice.py begins its questions with it: they come in an Indian English voice
# Job mail, his money (money.py) and his day (daylog.py) stay on the laptop: from these words to the end of that line only Windows' own voice reads. Same rule in hud.html.
PRIVATE = re.compile(r"\b(job|interview)[\s-]*mails?\b|\b(hisaab|diary):|^\s*(library|alert):", re.I | re.M)  # "library:" only where a line starts: Claude says the word too

SAY = ("Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
       "$v = $s.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Culture.Name -like 'en-IN*' } | Select-Object -First 1; "
       "if ($v) { $s.SelectVoice($v.VoiceInfo.Name) }; $s.Rate = 0; $s.Speak($env:SHANI_SAY)")
PLAY = ("Add-Type -AssemblyName PresentationCore; $p = New-Object System.Windows.Media.MediaPlayer; "
        "$p.Open([uri]$env:SHANI_FILE); $p.Play(); $n = 0; "
        "while (-not $p.NaturalDuration.HasTimeSpan -and $n -lt 100) { Start-Sleep -Milliseconds 50; $n++ }; "
        "if ($p.NaturalDuration.HasTimeSpan) { Start-Sleep -Milliseconds ([int]$p.NaturalDuration.TimeSpan.TotalMilliseconds + 150) }; "
        "$p.Close()")


def plain(text: str) -> str:
    """What to say of a written reply: no markdown signs, and "link" instead of a web address."""
    text = text.removeprefix(INTERVIEWER)
    text = re.sub(r"https?://\S+", "link", re.sub(r"\[([^\]]+)\]\([^)\s]*\)", r"\1", text))
    return re.sub(r"^\s*(#+|[-*])\s+|[*_`|]+", " ", text, flags=re.M).strip()


def _ps(script: str, env: dict, wait: bool, run, stop=None) -> bool:
    """stop is a threading.Event that cuts it short."""
    if sys.platform != "win32":
        return False
    cmd = ["powershell", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-Command", script]
    opts = dict(env={**os.environ, **env}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    try:
        p = (run or (subprocess.run if wait and not stop else subprocess.Popen))(cmd, **opts)
        while wait and stop and p.poll() is None:
            if stop.wait(.05):
                p.kill()
        return True
    except OSError:
        return False


def say(text: str, run=None, wait: bool = False, stop=None) -> bool:
    return bool(text.strip()) and _ps(SAY, {"SHANI_SAY": plain(text)[:600]}, wait, run, stop)


async def pieces(text: str):
    """The text as mp3, piece by piece as it comes in. Raises for a private line, offline, or without edge-tts, so the
    caller can fall back."""
    if PRIVATE.search(text):
        raise PermissionError("this line stays on the laptop")
    import edge_tts

    for again in (True, False):  # Microsoft now and then closes the line before the first sound; the second try gets it
        begun = False
        try:
            async for c in edge_tts.Communicate(plain(text), "en-IN-PrabhatNeural" if text.startswith(INTERVIEWER) else VOICE).stream():
                if c["type"] == "audio":
                    begun = True
                    yield c["data"]
            return
        except Exception:
            if begun or not again:
                raise


async def neural(text: str) -> bytes:
    """The whole text as one mp3."""
    return b"".join([p async for p in pieces(text)])


def play(path, run=None, wait: bool = False, stop=None) -> bool:
    return _ps(PLAY, {"SHANI_FILE": str(path)}, wait, run, stop)
