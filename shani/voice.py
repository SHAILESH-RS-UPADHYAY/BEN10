"""Talk to Shani on the laptop without opening anything: say "Hey Jarvis" (the wake word), then your command.

    python shani/voice.py            listen in the background (Ctrl+C to quit)
    python shani/voice.py --test     say one command right away, no wake word (to try the mic and voices)

Everything here runs on the laptop and is free:
  wake word   openWakeWord, its ready-made "hey jarvis" model (code Apache-2.0; the ready models are for personal,
              non-commercial use). A "hey shani" model can be trained later and set with SHANI_WAKE_MODEL=path.onnx.
  speech in   faster-whisper (MIT), the "small" model on the CPU by default (SHANI_WHISPER=medium for better Hinglish).
  speech out  Edge's neural voices through edge-tts (needs internet; SHANI_VOICE, default hi-IN-SwaraNeural),
              and Windows' own voice (speak.py) when that fails or you're offline.

It sends what you said to Shani's server on this laptop (/ask/stream) and speaks each sentence as soon as it arrives.
Install once (about 500 MB with the whisper model, downloaded on first use):
    pip install openwakeword faster-whisper sounddevice numpy edge-tts
"""
import json
import os
import pathlib
import re
import sys
import tempfile
import time
from collections.abc import Iterable, Iterator

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import config  # noqa: E402
import hindi  # noqa: E402
import speak  # noqa: E402

RATE = 16000
CHUNK = 1280  # 80 ms, what openWakeWord expects
WAKE_THRESHOLD = float(os.environ.get("SHANI_WAKE_THRESHOLD", 0.5))
SILENCE_S, MAX_S = 1.0, 15.0
HINT = "Hinglish: Hindi aur English mix. Shani, Chrome kholo, volume, Radar, Shiori, Vettly, brief sunao, interview mail."
STOP = re.compile(r"^((hey )?shani )?(stop|ruk jao?|ruko|chup|bas)( karo| ho jao)?$")


# ── pure parts (tested without a mic) ──

def rms(frame) -> float:
    import numpy as np

    f = np.asarray(frame, dtype=np.float32)
    return float(np.sqrt(np.mean(np.square(f)))) if f.size else 0.0


def record_until_silence(frames: Iterable, threshold: float, chunk_s: float = CHUNK / RATE,
                         silence_s: float = SILENCE_S, max_s: float = MAX_S) -> list:
    """Take frames until `silence_s` of quiet after some speech, or `max_s` in all. Quiet before speech doesn't stop it
    for the first 3 seconds (you may take a breath after the wake word)."""
    out, quiet, heard, t = [], 0.0, False, 0.0
    for f in frames:
        out.append(f)
        t += chunk_s
        loud = rms(f) >= threshold
        heard |= loud
        quiet = 0.0 if loud else quiet + chunk_s
        if (heard and quiet >= silence_s) or (not heard and t >= 3.0) or t >= max_s:
            break
    return out


def sentences(stream: Iterable[str]) -> Iterator[str]:
    """Text pieces in, whole sentences out, so speech can start before the reply is finished."""
    buf = ""
    for piece in stream:
        buf += piece
        while m := re.search(r"[.!?।]+[\"')\]]?\s+", buf):
            yield buf[: m.end()].strip(" ")  # a line break stays, handle() needs it
            buf = buf[m.end():]
    if buf.strip():
        yield buf.strip()


def ask_stream(text: str, client=None, url: str = "", token: str = "") -> Iterator[str]:
    """Shani's reply as it streams from the server (server-sent events), piece by piece."""
    import httpx

    url = url or f"http://127.0.0.1:{config.PORT}/ask/stream"
    token = token or config.require("SHANI_TOKEN")
    client = client or httpx.Client(timeout=None)
    with client.stream("POST", url, json={"text": text}, headers={"X-Token": token}) as r:
        if r.status_code == 409:
            yield "Ek kaam pehle se chal raha hai."
            return
        r.raise_for_status()
        streamed = ""
        for line in r.iter_lines():
            if not line.startswith("data: "):
                continue
            ev = json.loads(line[6:])
            if ev.get("type") == "delta":
                streamed += ev["text"]
                yield ev["text"]
            elif ev.get("type") == "done":
                final = ev.get("text") or ""
                if final.startswith(streamed):
                    yield final[len(streamed):]
                elif not streamed:
                    yield final


# ── the parts that need the laptop ──

class Voice:
    def __init__(self):
        import numpy as np
        import sounddevice as sd
        from faster_whisper import WhisperModel
        from openwakeword.model import Model

        self.np, self.sd = np, sd
        wake = os.environ.get("SHANI_WAKE_MODEL")
        if not wake:
            from openwakeword.utils import download_models

            download_models()  # once; the ready-made models
        self.key = "" if wake else "jarvis"  # which score counts; all ready models load, only this one wakes Shani
        for kw in ({"wakeword_models": [wake or "hey_jarvis"], "inference_framework": "onnx"},
                   {"wakeword_models": [wake or "hey_jarvis"]}, {}):
            try:
                self.wake = Model(**kw)
                break
            except Exception:  # older or newer openWakeWord: try the next way to load it
                continue
        else:
            raise RuntimeError("openWakeWord model load nahi hua")
        self.stt = WhisperModel(os.environ.get("SHANI_WHISPER", "small"), device="cpu", compute_type="int8")
        self.threshold = None

    def frames(self) -> Iterator:
        with self.sd.InputStream(samplerate=RATE, channels=1, dtype="int16", blocksize=CHUNK) as mic:
            while True:
                data, _ = mic.read(CHUNK)
                yield data[:, 0].copy()

    def calibrate(self, frames: Iterator, seconds: float = 1.5) -> float:
        quiet = [rms(next(frames)) for _ in range(int(seconds * RATE / CHUNK))]
        self.threshold = max(500.0, 3 * (sum(quiet) / len(quiet)))
        return self.threshold

    def hear(self, frames: Iterator) -> str:
        audio = record_until_silence(frames, self.threshold)
        pcm = self.np.concatenate(audio).astype(self.np.float32) / 32768.0
        segs, _ = self.stt.transcribe(pcm, beam_size=1, vad_filter=True, initial_prompt=HINT)
        return " ".join(s.text.strip() for s in segs).strip()

    def wait_for_wake(self, frames: Iterator) -> None:
        for f in frames:
            scores = self.wake.predict(f)
            if max((v for k, v in scores.items() if self.key in k), default=0) >= WAKE_THRESHOLD:
                self.wake.reset()
                return


def say(text: str) -> None:
    """Edge neural voice when online, Windows' own voice otherwise. Blocks until spoken."""
    try:
        import asyncio

        f = pathlib.Path(tempfile.gettempdir()) / f"shani-say-{os.getpid()}.mp3"
        f.write_bytes(asyncio.run(speak.neural(text)))
        speak.play(f, wait=True)
    except Exception:
        speak.say(text, wait=True)


def beep() -> None:
    try:
        import winsound

        winsound.Beep(880, 120)
    except Exception:
        pass


def handle(text: str, reply_stream=ask_stream, talk=say, talk_private=lambda t: speak.say(t, wait=True)) -> str:
    if not text:
        return ""
    if STOP.match(hindi.roman(text)):
        return text
    private = False
    for line in sentences(reply_stream(text)):
        private = private or bool(speak.PRIVATE.search(line))  # and so is the rest of that line
        (talk_private if private else talk)(line.strip())
        private = private and not line.endswith("\n")
    return text


def main(argv: list[str]) -> int:
    try:
        v = Voice()
    except ImportError as e:
        print(f"Missing package ({e.name}). Install: pip install openwakeword faster-whisper sounddevice numpy edge-tts")
        return 1
    frames = v.frames()
    print("Calibrating mic, stay quiet a second...")
    print(f"Ready (noise floor {v.calibrate(frames):.0f}). Say 'Hey Jarvis', then your command.")
    once = "--test" in argv
    while True:
        if not once:
            v.wait_for_wake(frames)
        beep()
        text = v.hear(frames)
        print("you:", text)
        try:
            handle(text)
        except Exception as e:  # server down, no token: say it instead of dying
            speak.say(f"Server se baat nahi hui: {e}", wait=True)
        if once:
            return 0
        time.sleep(0.3)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
