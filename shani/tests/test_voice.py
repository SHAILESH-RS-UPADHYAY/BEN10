"""Voice loop pieces without a mic: when recording stops, sentence splitting, the streaming reply, stop words."""
import json
import pathlib
import shutil
import subprocess
import sys

import httpx
import numpy as np
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import voice  # noqa: E402

LOUD, QUIET = np.full(1280, 3000, dtype=np.int16), np.zeros(1280, dtype=np.int16)


def test_record_stops_after_silence():
    frames = [QUIET] * 5 + [LOUD] * 20 + [QUIET] * 30 + [LOUD] * 10
    got = voice.record_until_silence(iter(frames), threshold=1000)
    assert len(got) == 5 + 20 + 13  # 1 s of quiet = 12.5 frames of 80 ms


def test_record_gives_up_without_speech_and_caps_length():
    assert len(voice.record_until_silence(iter([QUIET] * 100), 1000)) == 38  # 3 s
    assert len(voice.record_until_silence(iter([LOUD] * 1000), 1000)) == 188  # 15 s cap


def test_sentences():
    parts = ["Haan, Chrome", " khul gaya. Volume", " 40% kar diya! Aur", " kuch?"]
    assert list(voice.sentences(parts)) == ["Haan, Chrome khul gaya.", "Volume 40% kar diya!", "Aur kuch?"]


def _client(events, status=200):
    body = "".join(f"data: {json.dumps(e)}\n\n" for e in events)
    return httpx.Client(transport=httpx.MockTransport(lambda req: httpx.Response(status, text=body)))


def test_ask_stream_yields_deltas_then_the_rest():
    c = _client([{"type": "delta", "text": "Ho "}, {"type": "delta", "text": "gaya."}, {"type": "done", "text": "Ho gaya. Aur kuch?"}])
    assert "".join(voice.ask_stream("x", client=c, url="http://s/ask/stream", token="t")) == "Ho gaya. Aur kuch?"
    c = _client([{"type": "done", "text": "Turant jawab."}])  # fast path: no deltas
    assert list(voice.ask_stream("x", client=c, url="http://s/ask/stream", token="t")) == ["Turant jawab."]
    c = _client([], status=409)
    assert "pehle se" in next(voice.ask_stream("x", client=c, url="http://s/ask/stream", token="t"))


def test_handle_speaks_sentences_and_ignores_stop():
    said = []
    voice.handle("chrome kholo", reply_stream=lambda t: iter(["Chrome khul ", "gaya. Bas."]), talk=said.append)
    assert said == ["Chrome khul gaya.", "Bas."]
    said.clear()
    voice.handle("ruko", reply_stream=lambda t: iter(["should not"]), talk=said.append)
    assert said == [] and voice.handle("", talk=said.append) == ""


def test_job_mail_is_read_by_the_laptop_to_the_end_of_that_line():
    out, local = [], []
    voice.handle("brief sunao", reply_stream=lambda t: iter(["Aaj Budhvaar.\nJob mail: 2 naye. Acme ka ", "interview kal 3 baje.\nMarket 9:15 pe."]),
                 talk=out.append, talk_private=local.append)
    assert out == ["Aaj Budhvaar.", "Market 9:15 pe."] and local == ["Job mail: 2 naye.", "Acme ka interview kal 3 baje."]
    hud = (pathlib.Path(__file__).resolve().parents[1] / "web" / "hud.html").read_text(encoding="utf-8")
    assert f"const PRIVATE = /{voice.speak.PRIVATE.pattern}/i;" in hud  # one rule in two places: keep them the same


def test_neural_voice_joins_audio_and_falls_back(monkeypatch):
    import asyncio
    import types

    import speak

    seen = {}

    class Fake:
        def __init__(self, text, voice):
            seen.update(text=text, voice=voice)

        async def stream(self):
            for c in ({"type": "audio", "data": b"ab"}, {"type": "SentenceBoundary"}, {"type": "audio", "data": b"cd"}):
                yield c

    monkeypatch.setitem(sys.modules, "edge_tts", types.SimpleNamespace(Communicate=Fake))
    assert asyncio.run(speak.neural("Ho gaya.")) == b"abcd" and seen == {"text": "Ho gaya.", "voice": speak.VOICE}
    seen.clear()
    import mailcheck

    fake = mailcheck.Check("fake lagta hai", ["paise maang raha hai"], sender="HR <hr@x.example>")
    for line in ("Kal se 2 job mail aaye. pakka: Acme.", "3 interview mails aaye, Acme se", mailcheck.say_line(fake), mailcheck.say_line(mailcheck.Check("pakka", company="Acme"))):
        with pytest.raises(PermissionError):  # job mail never goes to Microsoft
            asyncio.run(speak.neural(line))
    assert not seen

    said = []
    monkeypatch.setattr(speak, "say", lambda t, **k: said.append(t))
    monkeypatch.setitem(sys.modules, "edge_tts", None)  # not installed: Windows' own voice
    voice.say("Namaste")
    assert said == ["Namaste"]


def test_hud_hears_her_name_in_both_scripts():
    """Chrome listens in hi-IN and writes शनि; \\b in a JavaScript regex never matches next to a Hindi letter."""
    node = shutil.which("node") or pytest.skip("node is not installed")
    hud = (pathlib.Path(__file__).resolve().parents[1] / "web" / "hud.html").read_text(encoding="utf-8")
    rules = [x for x in hud.splitlines() if x.startswith(("const HEY", "const NAME", "const CALLED", "const WAKE", "const STOP"))]
    assert len(rules) == 5
    said = {"Shani, Chrome kholo": "Chrome kholo", "हे शनि क्रोम खोलो": "क्रोम खोलो", "hey sunny volume 40%": "volume 40%", "शनि": "",
            "शनिवार को छुट्टी है": None, "कहानी सुनाओ": None, "Mumbai sunny rahega kya": None, "आज मौसम सनी है": None}
    js = "\n".join(rules) + """
const [said, stops] = JSON.parse(require("fs").readFileSync(0, "utf8"));
console.log(JSON.stringify([said.map(s => WAKE.test(s) ? s.replace(WAKE, "").replace(/^[\\s,]+/, "") : null), stops.map(s => STOP.test(s))]))"""
    stops = ["ruko", "शनि रुक जाओ", "बस", "बस स्टैंड कहाँ है"]
    out = subprocess.run([node, "-e", js], input=json.dumps([list(said), stops]), capture_output=True, text=True, encoding="utf-8", check=True)
    assert json.loads(out.stdout) == [list(said.values()), [True, True, True, False]]
