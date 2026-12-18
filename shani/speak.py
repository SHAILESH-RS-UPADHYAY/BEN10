"""Say something out loud on the laptop, in the background, with Windows' own voice (System.Speech). Free, offline.

The text goes in through an environment variable, never into the command line, so nothing in a mail subject can turn
into a PowerShell command. On other systems, or if speech fails, it quietly does nothing.
"""
import os
import subprocess
import sys

SCRIPT = ("Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
          "$v = $s.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Culture.Name -like 'en-IN*' } | Select-Object -First 1; "
          "if ($v) { $s.SelectVoice($v.VoiceInfo.Name) }; $s.Rate = 0; $s.Speak($env:SHANI_SAY)")


def say(text: str, run=subprocess.Popen) -> bool:
    if sys.platform != "win32" or not text.strip():
        return False
    try:
        run(["powershell", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-Command", SCRIPT],
            env={**os.environ, "SHANI_SAY": text[:600]}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return True
    except OSError:
        return False
