"""Say something out loud on the laptop, in the background, with Windows' own voice (System.Speech). Free, offline.
play() plays a sound file (voice.py uses it for Edge's neural voices).

The text or file path goes in through an environment variable, never into the command line, so nothing in a mail
subject can turn into a PowerShell command. On other systems, or if it fails, it quietly does nothing.
"""
import os
import subprocess
import sys

SAY = ("Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
       "$v = $s.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Culture.Name -like 'en-IN*' } | Select-Object -First 1; "
       "if ($v) { $s.SelectVoice($v.VoiceInfo.Name) }; $s.Rate = 0; $s.Speak($env:SHANI_SAY)")
PLAY = ("Add-Type -AssemblyName PresentationCore; $p = New-Object System.Windows.Media.MediaPlayer; "
        "$p.Open([uri]$env:SHANI_FILE); $p.Play(); $n = 0; "
        "while (-not $p.NaturalDuration.HasTimeSpan -and $n -lt 100) { Start-Sleep -Milliseconds 50; $n++ }; "
        "if ($p.NaturalDuration.HasTimeSpan) { Start-Sleep -Milliseconds ([int]$p.NaturalDuration.TimeSpan.TotalMilliseconds + 150) }; "
        "$p.Close()")


def _ps(script: str, env: dict, wait: bool, run) -> bool:
    if sys.platform != "win32":
        return False
    cmd = ["powershell", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-Command", script]
    opts = dict(env={**os.environ, **env}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    try:
        (run or (subprocess.run if wait else subprocess.Popen))(cmd, **opts)
        return True
    except OSError:
        return False


def say(text: str, run=None, wait: bool = False) -> bool:
    return bool(text.strip()) and _ps(SAY, {"SHANI_SAY": text[:600]}, wait, run)


def play(path, run=None, wait: bool = False) -> bool:
    return _ps(PLAY, {"SHANI_FILE": str(path)}, wait, run)
