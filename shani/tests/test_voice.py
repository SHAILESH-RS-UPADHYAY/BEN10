"""Voice loop pieces without a mic: when recording stops, sentence splitting, the streaming reply, stop words."""
import json
import pathlib
import sys

import httpx
import numpy as np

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
