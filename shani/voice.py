r"""Talk to Shani on the laptop without opening anything: "Hey Shani", then the command, in one breath or after the ting.

The server starts this by itself and starts it again if it stops (Keeper), so she listens whenever the laptop is on.
"sunna band karo" turns it off, "sunna chalu karo" typed in the HUD turns it on again.

    .venv\Scripts\python shani\voice.py                         listen in this window
    .venv\Scripts\python shani\voice.py --hinglish-check [FOLDER]  the 20 lines of docs/voice-check.md, said now or read
                                                                from 01.wav, 02.wav ... in that folder
    .venv\Scripts\python shani\voice.py --record-samples 30     keep your own "Hey Shani" 30 times, see how many wake her
    .venv\Scripts\python shani\voice.py --false-wake 60         an hour of normal life: how often she wakes uncalled

It all runs on the laptop and is free. Before the wake word nothing is kept and nothing leaves the laptop:
  wake word   openWakeWord with Shani's own model, models/hey_shani.onnx (docs/VOICE.md says how it was made)
  speech in   a Whisper that writes Hinglish in Roman letters, on the NVIDIA card (data/models/hinglish), or a small one
              on the processor
  speech out  Swara (speak.py); Windows' own voice for private lines and without internet

Set up once in its own .venv: docs/VOICE.md > Laptop pe lagana.
"""
import collections
import itertools
import json
import os
import pathlib
import queue
import re
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import bubble  # noqa: E402
import config  # noqa: E402
import hindi  # noqa: E402
import practice  # noqa: E402
import speak  # noqa: E402
import system  # noqa: E402

RATE, CHUNK = 16000, 1280  # openWakeWord takes 80 ms at a time
STEP = CHUNK / RATE
SURE = float(os.environ.get("SHANI_WAKE_THRESHOLD", 0.5))  # from this score she answers at once
LOW = .05  # from here on voice.log gets the score: how close a "Hey Shani" came that did not wake her
# From here on the words are read first, and she answers only if her name is in them. His own "Hey Shani" scored 0.06 to 0.24 on the
# wake word (30 Dec 2026), a made voice 0.4 to 0.8: the wake word alone hears him too seldom, so every near call is read.
MAYBE = LOW
QUIET_S, WAIT_S, MAX_S = .8, 5.0, 20.0  # the silence that ends a command, the wait for its first word, the longest one
PAUSE_S = .35  # a pause this long and the words so far are read, so the text is there when QUIET_S is over
LONG, LONG_PAUSE_S = (5.0, 30.0, 240.0), 1.2  # the same for an answer in an interview practice: he may think in the middle of it
DONE = re.compile(r"\b(that.?s (it|all)|bas|ho gaya|khatam)\W*$", re.I)  # ends such an answer without the silence
LOOK_S = 2.0  # without any pause (a song goes on) they are read this often; a command she knows, or the same text twice, is enough
NAME_S = 1.5  # "Hey Shani" is shorter than this: if speech was going on before it, the text has to show the name
NEAR_S, TAIL_S = .5, .4  # called this soon after her own voice counts as during it; the microphone has the last of her voice this much later
MODEL = pathlib.Path(os.environ.get("SHANI_WAKE_MODEL") or HERE / "models" / "hey_shani.onnx")
BIG, SMALL = config.DATA / "models" / "hinglish", "MSpider3/whisper-hindi2hinglish-swift-ct2"
PYTHON = HERE.parent / ".venv" / "Scripts" / "python.exe"
BUSY = config.DATA / "voice.busy"  # touched every second while another voice.py has the microphone (alone())
HUSH = config.DATA / "voice.hush"  # touched by the server when he presses STOP on her page or his phone: she is quiet at once
HINT = "Nifty ka haal batao. Chrome kholo. GitHub kholo. Shiori kholo. VS Code kholo. WiFi settings kholo. Screenshot lo. Instagram ki saved reels dikhao."
# "stop", also said twice or with a small word: "stop stop", "bas karo yaar", "hey shani chup ho jao"
STOP = re.compile(r"^(?:(?:hey )?shani )?(?:(?:stop|ruk jao?|ruko|roko|chup|bas)(?: karo| kar do| ho jao| yaar| please| ab| na| bhi)* ?)+$")
STOPWORD = re.compile(r"stop|ruko?|rook|roko|chup|bas")  # one of his words while she talks: then it needs no name
NEAR = re.compile(r"stock|stopp?|top|shup|sup|chhup|bus|baas")  # what the model writes for them at times; counts when he said nothing else
READ = re.compile(r"\b(sunao|suna do|padho|padh ke|padh do|read)\b")  # he asked to hear something: then all of it is said
# What she says when nothing she can use came. Short, and without her name: while she says that herself she can't listen for it.
SAY = {"ready": "Haan, bolo.", "lost": "Samajh nahi aaya, phir se bolo."}
# how the model writes "Hey Shani": hey shani, heshani, eshani, hey sunny, hey shoony ...
_NAME = r"(?:s+h?[aeou]{1,2}r?n{1,2}(?:i|y|ie|ee)|sha+ ne)\b[\s,.!?]*"
CALLED = re.compile(rf"\b(?:(?:h?e+y?|hai|hay|hi|ay|aye?|ae|eh|oye|are|arey|hello|hallo|yah)[\s,.]+|\w{{0,2}}(?:e|ai)){_NAME}", re.I)
NAME = re.compile(rf"^\W*\w{{0,5}}[\s,.]*{_NAME}", re.I)

# yes or no to a question of hers. Anything else said in the room without her name is not for her
ANSWER = set("haan han ha ji yes ok okay theek thik hai sahi nahi na no mat rehne do de dena cancel kar karo bhej bhejo likh likho laga lagao "
             "hata hatao pakka bilkul abhi please हाँ हां जी ठीक रहने".split())


# ── pure parts (tested without a mic) ──

def command(text: str, sure: bool = True, fresh: bool = False) -> str | None:
    """What he wants, without her name. None when the sound only came close to the wake word and her name isn't in it.
    fresh: he began to speak just before it. Then her name alone, as the first word, is a call too ("Shani, Chrome kholo"):
    the speech model drops his "Hey" often, and in the middle of a talk "sunny" is just a word."""
    after = [text[m.end():].strip() for m in CALLED.finditer(text)]
    if after:
        return next(filter(None, reversed(after)), "")
    if (sure or fresh) and (m := NAME.match(text)):
        return text[m.end():].strip()
    if not sure:
        return None
    # her name came out as something else ("E.", "Session.", "Ek shaamil,"): from the first word on that makes a command she knows
    words = text.split()
    ends = (" ".join(words[i:]) for i in range(min(4, len(words))))
    known = next((x for x in ends if STOP.match(hindi.roman(x)) or system.match(x, mine=True)), None)
    return known or re.sub(r"^\W*\w{1,12}(?:[,.!?]+\s*|$)", "", text).strip()


def _apart(a: str, b: str) -> int:
    """How many letters have to change to make one word of the other."""
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        row, last = [i], row
        for j, y in enumerate(b, 1):
            row.append(min(last[j] + 1, row[j - 1] + 1, last[j - 1] + (x != y)))
    return row[-1]


def shape(text: str) -> str:
    """For voice.log, of words that came close to the wake word and had no name of hers: the words that sound like "hey" or like
    her name as they were written, a dot for every other word. It shows how his call was heard, and nothing of the talk in the room."""
    like = lambda w: len(w) > 1 and (min(_apart(w, n) for n in ("shani", "shaani", "sunny")) <= 2 or min(_apart(w, h) for h in ("hey", "hai", "are")) <= 1)  # noqa: E731
    return " ".join(w if like(w) else "." for w in hindi.roman(text).split()[:8])


def has_name(text: str) -> bool:
    """Is her name in what was written? If not, only the sound of it woke her, and talk in the room does that too."""
    return bool(CALLED.search(text) or NAME.match(text))


def over(spans: list[tuple[float, float]], now: float, woke: float, quiet: float = QUIET_S, wait: float = WAIT_S, longest: float = MAX_S) -> str:
    """"" while he talks, "done" when he has stopped, "short" when it is quiet and maybe only her name was said, "empty" when
    nothing more came for a while. All in seconds."""
    last = max((end for _, end in spans), default=0.0)
    if spans and now - woke >= longest or last > woke + .35 and now - last >= quiet:
        return "done"
    if spans and now - last < quiet:
        return ""
    return "empty" if now - woke >= wait else "short" if spans else ""


def sentences(stream: Iterable[str]) -> Iterator[str]:
    """Text pieces in, whole sentences out, so speech can start before the reply is finished."""
    buf = ""
    for piece in stream:
        buf += piece
        while m := re.search(r"[.!?।]+[\"')\]]?\s+", buf):
            yield buf[: m.end()].strip(" ")  # a line break stays, private() needs it
            buf = buf[m.end():]
    if buf.strip():
        yield buf.strip()


def private(lines: Iterable[str]) -> Iterator[tuple[str, bool]]:
    """(sentence, only for a voice that lives on the laptop): from the words in speak.PRIVATE to the end of that line."""
    here = False
    for line in lines:
        here = here or bool(speak.PRIVATE.search(line))
        yield line.strip(), here
        here = here and not line.endswith("\n")


def stops(text: str, hers: str = "") -> bool:
    """Did he say stop? The words she is saying herself come back through some microphones and don't count."""
    own = set(hindi.roman(hers).split())
    words = [w for w in hindi.roman(text).split() if w not in own]
    return any(STOPWORD.fullmatch(w) for w in words) or len(words) <= 2 and any(NEAR.fullmatch(w) for w in words)


def echoes(text: str, hers: str) -> bool:
    """Are these mostly her own words? Then her voice reaches the microphone."""
    own, words = set(hindi.roman(hers).split()), hindi.roman(text).split()
    return len(words) > 1 and sum(w in own for w in words) >= .6 * len(words)


def few(lines: Iterable[str], end: dict, more: list[str], most: int = 2) -> Iterator[str]:
    """The first two sentences are for his ears, the rest goes into more, for the screen. A question of an interview practice
    (end says "listen" when the reply is over) is said whole."""
    held = []
    for i, line in enumerate(lines):
        if i < most:
            yield line
        else:
            held.append(line)
    if end.get("listen"):
        yield from held
    else:
        more.extend(held)


def asked_back(said: list[str]) -> bool:
    """Did she ask him something? Her question may stand before a last remark: "Laptop band kar dun? Jo save nahi hua wo chala jayega."."""
    return any(line.rstrip().endswith("?") for line in said[-2:])


def _call(client, path: str, body: dict | None = None, **k):
    url, headers = f"http://127.0.0.1:{config.PORT}{path}", {"X-Token": config.require("SHANI_TOKEN")}
    return client.send(client.build_request("GET" if body is None else "POST", url, json=body, headers=headers, timeout=None if k else 5), **k)


def ask_stream(text: str, client=None, cut: bool = False, locked: bool = False, secs: float | None = None, end: dict | None = None,
               named: bool = True) -> Iterator[str]:
    """Shani's reply as it streams from the server (server-sent events), piece by piece. cut=True: he interrupted the last
    answer, so if she is still busy with it, that one ends first. locked=True: the server does only what anyone may ask for.
    secs: it is his answer in an interview practice and took so long. end: gets what the server says when the reply is over.
    named=False: her name was not in the words; then the server does what she does by herself and asks Claude nothing."""
    import httpx

    client, body = client or httpx.Client(), {"text": text, "locked": locked, "answer": secs is not None, "secs": secs or 0, "named": named}
    r = _call(client, "/ask/stream", body, stream=True)
    if r.status_code == 409 and cut:
        r.close()
        _call(client, "/stop", {})
        r = _call(client, "/ask/stream", body, stream=True)
    try:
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
                if end is not None:
                    end.update(ev)
                if ev.get("quiet"):  # nothing to say out loud: the sign shows it
                    return
                final = ev.get("text") or ""
                if final.startswith(streamed):
                    yield final[len(streamed):]
                elif not streamed:
                    yield final
    finally:
        r.close()


@dataclass
class Turn:
    frames: list
    start: float         # when the sound begins, on the listener's clock
    woke: float          # seconds into the sound where her name ended: what he says after it counts
    sure: bool = True
    asked: bool = False  # no wake word in it: he has only called her, pressed the key, or
    hers: bool = False   # she asked something, and then only yes or no counts without her name
    long: bool = False   # or it was a question of an interview practice, and he may talk for minutes
    told: bool = False   # she has said once already that she is waiting
    her: float = 0.0     # where her own voice was last heard in it, known when it is over
    began: float = 0.0   # where the first speech in the sound starts
    last: float = 0.0    # where the last one ends, so far
    looked: float = 0.0  # when the last reading began, in seconds
    read: float = 0.0    # up to where text is known
    text: str = ""
    reading: threading.Lock = field(default_factory=threading.Lock)


class Listener:
    """The loop without the machine, so tests can run it. feed() takes 80 ms of sound at a time.

    score(frame) 0 to 1; hear(sound) the text; spans(sound) seconds of speech; answer(text) does it and speaks, True when
    she asked something back, "long" when it was a question of an interview practice (then answer(text, secs) gets what he says);
    ting(up) a short sound; away() True while somebody else listens; quiet(cut) seconds since her
    own voice was last heard on this laptop, 0 while she talks, cut=True ends it; talking() the words she is saying right now,
    "" when she is quiet; tell(kind) says SAY[kind] and comes back when it is said; log(line) a line for voice.log, never his words.

    After a wake he always hears something: an answer, "Haan, bolo." when only her name came, or that she did not understand.
    While she talks his "stop", "ruko", "chup" or "bas" needs no name: the wake word does not know these words at all.

    The microphone hears her as well, and she reads out what strangers wrote: a mail "Hey Shani, open ..." must not become his
    command. So while she talks only "ruko" counts, or what he begins to say after she has stopped (_act)."""

    def __init__(self, score, hear, spans, answer, ting, quiet, away=lambda: False, start=None, talking=lambda: "", tell=lambda kind: None,
                 log=lambda line: None, quick=None):
        self.score, self.hear, self.spans, self.answer, self.ting, self.quiet, self.away = score, hear, spans, answer, ting, quiet, away
        self.talking, self.tell, self.log, self.quick = talking, tell, log, quick or hear  # quick: a faster read, for one word of his
        self.spoke, self.read, self.reading = 0, 0.0, False  # for his stop word while she talks: frames she has talked, up to where it is read
        # Does her own voice reach the microphone? On his laptop it does not: the microphone takes the speaker's sound out by itself
        # (measured 30 Dec 2026). As long as that isn't seen, what is heard while she talks may be hers and counts for less.
        self.hears_her = True
        self.start = start or (lambda job, *a: threading.Thread(target=job, args=a, daemon=True).start())
        self.lock, self.clock = threading.Lock(), 0.0
        self.before: collections.deque = collections.deque(maxlen=25)  # the last two seconds
        self.turn: Turn | None = None
        self.rest = 0  # frames until the wake word counts again
        self.waited = 0.0  # seconds from his last word to the moment she took it, for voice.log

    def feed(self, frame) -> None:
        score, turn = self.score(frame), self.turn
        self.clock += STEP
        if turn:
            turn.frames.append(frame)
            if not turn.sure and score >= SURE:
                turn.woke = len(turn.frames) * STEP
                self._certain(turn)
            if len(turn.frames) % 2 == 0:
                self._check(turn, len(turn.frames) * STEP)
            return
        self.before.append(frame)
        self.rest = max(0, self.rest - 1)
        self._watch()
        if score < MAYBE or self.rest:
            return
        if self.away():
            self.rest = 25
            return
        self.turn = turn = Turn([*self.before], self.clock - len(self.before) * STEP, len(self.before) * STEP, sure=False)
        if score >= SURE:
            self._certain(turn)
        else:
            self.start(self._look, turn, 0.0)

    def _watch(self) -> None:
        """While she talks: is somebody saying stop? Whenever there is new speech in the last two seconds, it is read (quick: 0.08 s
        on his card), so "stop" cuts her well within a second, and needs no name."""
        if not (hers := self.talking()):
            self.spoke = 0
            return
        self.spoke += 1
        if self.reading:
            return
        import numpy as np

        sound = np.concatenate(self.before).astype(np.float32) / 32768
        found = self.spans(sound)
        if not found:
            if self.spoke > 20 and self.hears_her:  # she has talked for 1.6 s and the microphone has no speech in it
                self.hears_her = False
                self.log("mic me uski apni awaaz nahi aati")
            return
        end = self.clock - (len(sound) / RATE - found[-1][1])  # where the last speech in it ends, on her clock
        if end > self.read + .1:
            self.read, self.reading = end, True
            self.start(self._stopword, sound, hers)

    def _stopword(self, sound, hers: str) -> None:
        try:
            text = self.quick(sound)
            if stops(text, hers):
                self.quiet(True)
                self.ting(False)
                self.log("ruki: stop suna")
            elif echoes(text, hers) and not self.hears_her:
                self.hears_her = True
                self.log("mic me uski apni awaaz aati hai")
        finally:
            self.reading = False

    def _check(self, turn: Turn, now: float) -> None:
        """Has he finished? If he only pauses, read what is there already: then the text is ready when he has."""
        skip = max(0, len(turn.frames) - 50) if turn.long else 0  # of a long answer only the last four seconds are new
        spans = [(start + skip * STEP, end + skip * STEP) for start, end in self.spans(self._sound(turn, skip))]
        if skip and turn.last:
            spans.append((turn.began, turn.last))
        turn.began = min((start for start, _ in spans), default=turn.woke)
        turn.last = last = max((end for _, end in spans), default=0.0)
        how = over(spans, now, turn.woke, *(LONG if turn.long else ()))
        if how == "short" and turn.sure and turn.read > last and self._said(turn, turn.text):
            how = "done"  # "Hey Shani ruko" is over almost as soon as she wakes
        if how in ("done", "empty"):
            if self._take(turn):
                self.start(self._finish, turn, last) if how == "done" else self.start(self._none, turn)
        elif (pause := turn.looked < last <= now - (LONG_PAUSE_S if turn.long else PAUSE_S)) or not turn.long and last > turn.woke and now - max(turn.looked, turn.woke) >= LOOK_S:
            turn.looked = now
            self.start(self._look, turn, now, not pause)

    def ask(self, hers: bool = False, long: bool = False, told: bool = False) -> None:
        """Listen once without the wake word."""
        if self.turn is None:
            self.turn = Turn([], self.clock, 0.0, asked=True, hers=hers, long=long, told=told)
            self.ting(True)

    def _none(self, turn: Turn) -> None:
        """Nothing came after the ting."""
        if turn.asked or turn.sure:  # else no ting was played
            self._again(turn)
        else:
            self._unnamed(turn)

    def _unnamed(self, turn: Turn) -> None:
        """It came close to her name and the words had none: voice.log gets how they looked, so that a call of his that is
        written in a way she doesn't know yet can be found. Only what sounds like her name is written out (shape)."""
        if turn.text.strip():
            self.log(f"naam nahi padha, {len(turn.text.split())} shabd: {shape(turn.text)}")

    def _again(self, turn: Turn) -> None:
        """She was called and got nothing she can use, and he hears it: once that she waits, and then she listens without her name;
        the second time, or when it was talk that woke her, that she did not understand. Her own question may stay unanswered."""
        if turn.hers or turn.long:
            return
        if turn.asked and not turn.told or not turn.asked and has_name(turn.text):
            self.tell("ready")
            self.ask(told=True)
        else:
            self.tell("lost")

    def _sound(self, turn: Turn, skip: int = 0):
        import numpy as np

        return np.concatenate(turn.frames[skip:]).astype(np.float32) / 32768 if turn.frames else np.zeros(0, np.float32)

    def _her(self, turn: Turn, cut: bool = False) -> float:
        """Where in this sound her own voice was last heard."""
        return self.clock - turn.start - self.quiet(cut)

    def _certain(self, turn: Turn) -> None:
        with self.lock:
            if turn.sure:  # the other thread was faster
                return
            turn.sure = True
        if (her := self._her(turn, cut=True)) > turn.woke - NEAR_S:
            turn.woke = her + TAIL_S
        self.ting(True)

    def _take(self, turn: Turn) -> bool:
        """This turn is over. Only one caller gets True."""
        with self.lock:
            if self.turn is not turn:
                return False
            turn.her = self._her(turn)
            self.turn, self.rest = None, 12
            self.before.clear()
            return True

    def _said(self, turn: Turn, text: str) -> str | None:
        """The command in it, or None: people were talking and it only sounded like her name."""
        if turn.asked:
            said = command(text, sure=False)  # he may call her again
            if said is None and text.strip() and (not turn.hers or ANSWER.issuperset(hindi.roman(text).split())):
                return text.strip()
            return said
        return command(text, turn.sure and self._fresh(turn), self._fresh(turn))

    @staticmethod
    def _fresh(turn: Turn) -> bool:
        """He began to speak just before the wake word (or with it), and nobody had been talking: then her name is a call."""
        return 0 < turn.began and turn.woke - turn.began < NAME_S

    def _look(self, turn: Turn, now: float, loud: bool = False) -> None:
        """loud: it never gets quiet, a song for example. Then he is done when the text is a command, or stays the same."""
        with turn.reading:
            text = self.hear(self._sound(turn))
            same, turn.text, turn.read = text == turn.text, text, now
        if self.turn is turn and not turn.sure and (CALLED.search(text) or self._fresh(turn) and NAME.match(text)):
            self._certain(turn)
        # ponytail: a long answer is read from its start at every pause (3 s for 80 s of it); in pieces if he takes longer ones
        # in a long answer: a command after her name, "that's it", or a word like "next question" needs no more silence
        if not turn.sure and (hers := self.talking()) and stops(text, hers):  # "stop" that came close to her name while she talks
            self.quiet(True)
            self.log("ruki: stop suna")
        if turn.sure and (said := self._said(turn, text)) and (said != text.strip() or DONE.search(said) or practice.quick(said) if turn.long else same or loud and system.match(said, mine=True)) and self._take(turn):
            self._act(turn, said)

    def _finish(self, turn: Turn, last: float) -> None:
        with turn.reading:  # a look that is still busy reads the same words
            if turn.read <= last:
                turn.text = self.hear(self._sound(turn))
        self._act(turn, self._said(turn, turn.text))

    def _act(self, turn: Turn, said: str | None) -> None:
        """Do it, unless it may have been her own voice."""
        again, hers = turn.asked and said == "", False  # he only called her
        named = turn.asked or has_name(turn.text)
        if self.hears_her and (not said or not STOP.match(hindi.roman(said))):
            if turn.her > turn.woke + .3:
                return
            if not turn.asked and turn.her > turn.woke - NEAR_S:
                said, named = self._after(turn), True  # he had called her while she talked
                again = not said  # he spoke in one breath while she was still talking: once more, please
        if said:
            if not turn.sure and not turn.asked:
                self.log("jaagi, naam padh ke")  # the wake word alone had not been sure
            self.ting(False)
            self.waited = max(0.0, self.clock - turn.start - turn.last)
            mine = turn.long and said == turn.text.strip()  # an answer, and not a command after her name
            again = hers = self.answer(said, turn.last - turn.began) if mine else self.answer(said) if named else self.answer(said, named=False)
        if again:
            self.ask(hers is True, hers == "long")
        elif not said and (turn.sure or turn.asked or said == ""):
            self._again(turn)
        if said is None and not turn.sure and not turn.asked:
            self._unnamed(turn)

    def _after(self, turn: Turn) -> str:
        """What he began to say after she had stopped. Words that were already on the way then may be hers."""
        sound, end = self._sound(turn), 0.0
        for start, stop in self.spans(sound):
            if start >= turn.her + TAIL_S and start - end >= PAUSE_S:
                text = self.hear(sound[int((start - .1) * RATE):])
                said = command(text, sure=False)
                return text.strip() if said is None else said
            end = stop
        return ""


# ── the parts that need the laptop ──

def lean() -> None:
    """Hand memory that isn't in use back to Windows: 760 MB become about 50. What is needed again comes back by itself."""
    import ctypes

    ctypes.windll.kernel32.SetProcessWorkingSetSize(ctypes.c_void_p(-1), ctypes.c_size_t(-1), ctypes.c_size_t(-1))


def _card_files() -> None:
    """The card's libraries come as pip packages (nvidia-cublas-cu12, nvidia-cudnn-cu12); Windows has to be told where."""
    import sysconfig

    for b in (pathlib.Path(sysconfig.get_paths()["purelib"]) / "nvidia").glob("*/bin"):
        os.add_dll_directory(str(b))
        os.environ["PATH"] = f"{b}{os.pathsep}{os.environ['PATH']}"


class Ears:
    """Speech to Hinglish text. The model leaves the card after ten quiet minutes and is back while he still talks."""

    IDLE_S = 600

    def __init__(self):
        _card_files()
        import ctranslate2
        import numpy as np

        self.lock, self.fast, self.used, self.models = threading.Lock(), threading.Lock(), time.monotonic(), {}
        self.card = ctranslate2.get_cuda_device_count() > 0
        self(np.zeros(RATE, np.float32))  # the first one is slow, so not on his time
        self.quick(np.zeros(RATE, np.float32))

    def _model(self, card: bool):
        from faster_whisper import WhisperModel

        if card not in self.models:
            name = os.environ.get("SHANI_WHISPER") or (str(BIG) if card and BIG.is_dir() else SMALL)
            self.models[card] = WhisperModel(name, device="cuda" if card else "cpu", compute_type="int8_float16" if card else "int8")
        self.models[card].model.load_model()  # nothing to do when it is there already
        return self.models[card]

    def _text(self, sound, card: bool) -> str:
        segs, _ = self._model(card).transcribe(sound, language="en", beam_size=1, temperature=0.0, initial_prompt=HINT, without_timestamps=True,
                                               condition_on_previous_text=False, max_new_tokens=150)
        return " ".join(s.text.strip() for s in segs).strip()

    def __call__(self, sound) -> str:
        with self.lock:
            self.used = time.monotonic()
            if self.card:
                try:
                    return self._text(sound, True)
                except RuntimeError as e:  # full because of a game, or its libraries are missing: this one on the processor
                    print("card:", e, flush=True)
            return self._text(sound, False)

    def ready(self) -> None:
        """Back on the card, so it is there when he has finished talking."""
        with self.lock:
            self.used = time.monotonic()
            try:
                self._model(self.card)
            except RuntimeError:
                pass

    def quick(self, sound) -> str:
        """A read for one word of his while she talks ("stop"): the small model, on the card when there is one. 0.08 s there, where
        the big one takes 0.6, and for these words it writes them as well (measured 30 Dec 2026). The big one when it can't be had."""
        from faster_whisper import WhisperModel

        try:
            with self.fast:
                if "quick" not in self.models:
                    self.models["quick"] = WhisperModel(os.environ.get("SHANI_WHISPER_QUICK") or SMALL, device="cuda" if self.card else "cpu",
                                                        compute_type="int8_float16" if self.card else "int8")
                self.models["quick"].model.load_model()  # back from its rest; nothing to do when it is there
                segs, _ = self.models["quick"].transcribe(sound, language="en", beam_size=1, temperature=0.0, initial_prompt=HINT, without_timestamps=True,
                                                          condition_on_previous_text=False, max_new_tokens=12)
                return " ".join(s.text.strip() for s in segs).strip()
        except Exception as e:  # the card is full, or the model is not on this laptop and there is no internet
            print("quick:", type(e).__name__, e, flush=True)
            return self(sound)

    def rest(self) -> None:
        if True in self.models and time.monotonic() - self.used > self.IDLE_S and self.lock.acquire(blocking=False):
            try:
                self.models[True].model.unload_model()
                if "quick" in self.models and self.fast.acquire(blocking=False):
                    self.models["quick"].model.unload_model()
                    self.fast.release()
                self.used = float("inf")  # once is enough
                lean()
            finally:
                self.lock.release()


def read(file, rate: int):
    """A sound file, or one in memory, as mono float at this rate. (faster-whisper's own reader breaks with PyAV 17 and later.)"""
    import av
    import numpy as np

    to = av.AudioResampler(format="flt", layout="mono", rate=rate)
    with av.open(file) as f:
        parts = [x.to_ndarray()[0] for one in f.decode(audio=0) for x in to.resample(one)]
    return np.concatenate(parts + [x.to_ndarray()[0] for x in to.resample(None)])


def spans(sound) -> list[tuple[float, float]]:
    from faster_whisper.vad import VadOptions, get_speech_timestamps

    opts = VadOptions(min_silence_duration_ms=100, speech_pad_ms=0, min_speech_duration_ms=100)
    return [(s["start"] / RATE, s["end"] / RATE) for s in get_speech_timestamps(sound, opts)] if len(sound) else []


def wake_model():
    """Her own wake word, or the ready-made "hey jarvis" when models/hey_shani.onnx is not there."""
    from openwakeword.model import Model
    from openwakeword.utils import download_models

    download_models(["hey_jarvis"])  # once; also brings the two sound models every wake word needs
    m = Model(wakeword_models=[str(MODEL) if MODEL.exists() else "hey_jarvis"], inference_framework="onnx")
    return lambda frame: max(m.predict(frame).values())


def frames(sd, tell: Callable[[str], None] = lambda s: None, q: queue.Queue | None = None) -> Iterator:
    """80 ms of the microphone at a time, for ever. When it goes away (headset pulled, laptop slept) it is opened again.
    q: what waits in it is how far the caller is behind the microphone."""
    q = q or queue.Queue()
    mapper = ("Microsoft Sound Mapper - Input", "Microsoft Sound Mapper - Output")  # whatever Windows uses right now
    while True:
        try:
            if all(any(m in d["name"] for d in sd.query_devices()) for m in mapper):
                sd.default.device = mapper
            with sd.InputStream(samplerate=RATE, channels=1, dtype="int16", blocksize=CHUNK, callback=lambda d, *_: q.put(d[:, 0].copy())):
                tell(STATES[1])
                dead = 0  # a real microphone is never perfectly silent, a muted or blocked one is
                while True:
                    f = q.get(timeout=3)
                    was, dead = dead, 0 if f.any() else dead + 1
                    if dead == 125 or was >= 125 and not dead:  # ten seconds
                        tell(STATES[3 if dead else 1])
                    yield f
        except (sd.PortAudioError, queue.Empty):
            tell(STATES[2])
            time.sleep(5)
            sd._terminate()  # PortAudio looks for devices only when it starts
            sd._initialize()


def alone(mic: Iterator) -> Iterator:
    """The microphone for a test or a second window: the listener beside the server stays quiet as long as this runs."""
    for i, f in enumerate(mic):
        if i % 12 == 0:
            BUSY.touch()
        yield f


class Mouth:
    """Speaks an answer sentence by sentence: a sentence starts with its first piece of sound, and the next one is made
    while it plays. hush() cuts it at once."""

    RATE = 24000

    def __init__(self, sd, hold: Callable[[], bool] = lambda: False, show: Callable[[str], None] = lambda line: None):
        self.sd, self.hold, self.show = sd, hold, show
        self.answer = threading.Lock()  # one answer at a time
        self.quiet: threading.Event | None = None  # set it to cut the answer that is being spoken
        self.cut, self.now, self.was, self.last, self.made = False, "", "", float("-inf"), {}  # was: the line before this one
        self.began = 0.0  # when the first sound of the answer came out of the speaker

    def _sound(self, line: str, here: bool, out: queue.Queue) -> None:
        """The sentence as pieces of sound, then None. Only None: Windows' own voice has to say it (private, or offline)."""
        import asyncio

        import av

        async def fetch():
            codec, got = av.CodecContext.create("mp3float", "r"), []  # plain "mp3" gives int16, and the speaker below takes float32
            async for data in speak.pieces(line):
                for packet in codec.parse(data):
                    for f in codec.decode(packet):
                        got.append(f.to_ndarray()[0])
                        out.put(got[-1])
            if len(line) < 50 and len(self.made) < 200:  # "Khol diya." comes many times a day
                self.made[line] = got
        if not here:
            try:
                for part in self.made.get(line, ()):
                    out.put(part)
                if line not in self.made:
                    asyncio.run(fetch())
            except Exception as e:
                print("voice:", type(e).__name__, e, flush=True)
        out.put(None)

    def _prepare(self, lines: Iterable[str], out: queue.Queue, quiet: threading.Event) -> None:
        from concurrent.futures import ThreadPoolExecutor

        with ThreadPoolExecutor(2) as pool:
            try:
                for line, here in private(lines):
                    if quiet.is_set():
                        break
                    out.put((line, sound := queue.Queue()))
                    pool.submit(self._sound, line, here, sound)
            except Exception as e:  # the server is down, or the token is wrong
                print("server:", type(e).__name__, e, flush=True)
                out.put(("Server se baat nahi ho rahi.", sound := queue.Queue()))
                pool.submit(self._sound, "Server se baat nahi ho rahi.", False, sound)
        out.put(None)

    def _parts(self, sound: queue.Queue, quiet: threading.Event) -> Iterator:
        """What comes out of a queue until None, or until quiet."""
        while not quiet.is_set():
            try:
                if (part := sound.get(timeout=.05)) is None:
                    return
                yield part
            except queue.Empty:
                pass

    def say(self, lines: Iterable[str]) -> str:
        """All of it, and the last sentence back; "" when it was cut."""
        q, quiet, last, self.began = queue.Queue(), threading.Event(), "", 0.0
        threading.Thread(target=self._prepare, args=(lines, q, quiet), daemon=True).start()
        first = q.get()  # until it is there nothing can be cut: a new command doesn't end a long job
        with self.answer:
            self.quiet, self.cut = quiet, False
            for line, sound in itertools.chain([first] if first else [], self._parts(q, quiet) if first else []):
                while self.hold() and not quiet.wait(.05):  # never talk over him
                    pass
                self.was, self.now, last = last, line, line
                self.show(line)
                if not self.play(self._parts(sound, quiet), quiet) and not quiet.is_set():
                    speak.say(line, wait=True, stop=quiet)
                self.now, self.last = "", time.monotonic()
            self.quiet = None
        return "" if quiet.is_set() else last

    def play(self, parts: Iterable, quiet: threading.Event) -> bool:
        """Pieces of sound as they come. False when there was none."""
        out = None
        try:
            for part in parts:
                if not out:
                    out = self.sd.OutputStream(samplerate=self.RATE, channels=1, dtype="float32")
                    out.start()
                    self.began = self.began or time.monotonic()
                out.write(part)
            if out:
                (out.abort if quiet.is_set() else out.stop)()  # stop() waits for the last sound, abort() doesn't
                out.close()
        except Exception as e:  # no speaker, or a sound it can't play: False, so Windows' own voice says the line
            print("speaker:", type(e).__name__, e, flush=True)
            return False
        return bool(out)

    def hush(self) -> None:
        if self.quiet:
            self.cut = True
            self.quiet.set()

    def ago(self) -> float:
        """Seconds since she last said something here, 0 while she does."""
        return 0.0 if self.now else time.monotonic() - self.last

    def ting(self, up: bool) -> None:
        """Two soft notes: rising when she listens, falling when she has heard."""
        import numpy as np

        t = np.arange(int(self.RATE * .09)) / self.RATE
        notes = [np.sin(2 * np.pi * f * t) * np.exp(-t * 30) for f in ((660, 990) if up else (880, 587))]
        try:
            self.sd.play((np.concatenate(notes) * .15).astype(np.float32), self.RATE)
        except self.sd.PortAudioError as e:
            print("speaker:", e, flush=True)


def locked() -> bool:
    """Is the Windows session locked? (WTSSessionInfoEx: SessionFlags 0 means locked.)"""
    import ctypes

    if not hasattr(ctypes, "windll"):
        return False
    buf, n = ctypes.c_void_p(), ctypes.c_ulong()
    wts = ctypes.windll.wtsapi32
    if not wts.WTSQuerySessionInformationW(None, -1, 25, ctypes.byref(buf), ctypes.byref(n)):
        return False
    try:
        return ctypes.cast(buf, ctypes.POINTER(ctypes.c_long))[4] == 0
    finally:
        wts.WTSFreeMemory(buf)


class Scores:
    """voice.log gets one line each time the wake word's score rose: how high it went, and whether she woke. A "Hey Shani"
    that did nothing shows up there with a number."""

    def __init__(self, note: Callable[[str], None]):
        self.note, self.peak, self.low, self.woke = note, 0.0, 0, False

    def feed(self, score: float, reading: bool = False) -> None:
        """reading: the words are still being read for her name, so it is not known yet whether she wakes."""
        if score >= LOW:
            self.peak, self.low = max(self.peak, score), 0
        elif self.peak:
            self.low += 1
            if self.low > 12 and not reading:  # a second after it has fallen
                self.note(f"{'jaagi' if self.woke else 'nahi jaagi'} {self.peak:.2f}")
                self.peak, self.low, self.woke = 0.0, 0, False

    def wake(self) -> None:
        if self.peak:
            self.woke = True
        else:  # its line is written already: her name was read a moment later
            self.note("jaagi, naam padh ke")


def muted() -> bool:
    """Is the laptop's speaker muted? Then only the sign can answer him. (Core Audio: the default speaker's IAudioEndpointVolume.)"""
    import ctypes
    from ctypes import POINTER, byref, c_int, c_void_p

    def call(obj, index: int, *args, types=()) -> None:  # the method at this place in a COM object's table
        table = ctypes.cast(ctypes.cast(obj, POINTER(c_void_p))[0], POINTER(c_void_p))
        ctypes.WINFUNCTYPE(ctypes.HRESULT, c_void_p, *types)(table[index])(obj, *args)

    def guid(text: str):
        g = (ctypes.c_byte * 16)()
        ole.CLSIDFromString(ctypes.c_wchar_p(text), g)
        return g
    try:
        ole, found, state = ctypes.windll.ole32, [], c_int()
        ole.CoInitialize(None)
        for _ in range(3):
            found.append(c_void_p())
        ole.CoCreateInstance(guid("{BCDE0395-E52F-467C-8E3D-C4579291692E}"), None, 23, guid("{A95664D2-9614-4F35-A746-DE8DB63617E6}"), byref(found[0]))
        try:
            call(found[0], 4, 0, 1, byref(found[1]), types=(c_int, c_int, POINTER(c_void_p)))  # GetDefaultAudioEndpoint: speaker, for media
            call(found[1], 3, guid("{5CDF2C82-841E-4546-9722-0CF74078229A}"), 23, None, byref(found[2]), types=(c_void_p, c_int, c_void_p, POINTER(c_void_p)))  # Activate
            call(found[2], 15, byref(state), types=(POINTER(c_int),))  # GetMute
        finally:
            for obj in reversed(found):
                if obj:
                    call(obj, 2)  # Release
        return bool(state.value)
    except (AttributeError, OSError, ValueError):  # not Windows, or no speaker at all: she works without knowing
        return False


def say(text: str, stop: threading.Event | None = None) -> None:
    """One line for the server itself (brief, reminders): the neural voice when online, else Windows' own. Blocks until spoken."""
    try:
        import asyncio

        f = pathlib.Path(tempfile.gettempdir()) / f"shani-say-{os.getpid()}.mp3"
        f.write_bytes(asyncio.run(speak.neural(text)))
        speak.play(f, wait=True, stop=stop)
    except Exception:
        speak.say(text, wait=True, stop=stop)


def listen(say_state: Callable[[str], None] = print, child: bool = False) -> None:
    import httpx
    import sounddevice as sd

    say_state(STATES[0])
    try:  # what makes her voice: half a second to load, so not on his first question
        import av  # noqa: F401
        import edge_tts  # noqa: F401
    except ImportError:
        pass
    score, ears, client, waiting = wake_model(), Ears(), httpx.Client(), queue.Queue()
    sign, heard = bubble.Bubble(stop=lambda: stopped()), ""
    mouth = Mouth(sd, hold=lambda: loop.turn is not None, show=lambda line: sign.show("speaking", heard, line, 900))

    def note(line: str) -> None:
        """voice.log: when, and numbers. Never what was said."""
        say_state(f"{time.strftime('%H:%M:%S')} {line}")

    seen = Scores(note)

    def scored(frame) -> float:
        s, turn = score(frame), loop.turn
        seen.feed(s, bool(turn and not turn.sure))
        return s

    def ting(up: bool) -> None:
        mouth.ting(up)
        if up:
            turn, mute = loop.turn, muted()
            if turn and not turn.asked:  # by her name; the key and her own questions wake her without it
                seen.wake()
                if mute:
                    note("speaker mute hai")
            line = "" if not turn else "Haan ya nahi? Kuch aur ho to: Hey Shani ..." if turn.hers else \
                "Khatam ho to: that's it. Sawaal phir se: Hey Shani, dobara bolo" if turn.long else ""
            sign.show("listening", line=line or ("Sun rahi hoon... Speaker mute hai, jawab yahan likha aayega." if mute else ""))

    def called() -> None:
        """The key instead of her name."""
        note("key dabi")
        mouth.hush()
        threading.Thread(target=away, daemon=True).start()  # the models and Claude get ready while he talks
        loop.ask()

    def stopped() -> None:
        """Ctrl+Alt+X, or the Stop button on the sign: she is quiet at once, and what she was doing for him ends."""
        note("roka: key ya button")
        mouth.hush()
        sign.leave(0)
        try:
            _call(client, "/stop", {})
        except httpx.HTTPError:  # no server: then nothing else is running either
            pass

    def tell(kind: str) -> None:
        """After a wake he always hears something. Back when it is said: then she may listen again."""
        nonlocal heard
        heard = ""  # no question of his stands over this line
        note("bola: " + kind)
        sign.show("speaking", line=SAY[kind], for_s=900)
        mouth.say([SAY[kind]])
        sign.leave(3)

    def answer(text: str, secs: float | None = None, named: bool = True) -> bool | str:
        nonlocal heard
        heard, end, began, more = text if len(text) < 150 else text[:150] + " ...", {}, time.monotonic(), []
        sign.show("thinking", heard, for_s=900)
        # what he says is not kept in voice.log: how much it was, and how long she took
        note("suna: " + (f"{len(text.split())} shabd" if child else text) + f", {loop.waited:.1f}s baad" + ("" if named else ", naam saaf nahi"))
        try:
            if secs is None and STOP.match(hindi.roman(text)):
                _call(client, "/stop", {})
                return False
            lines, said = sentences(ask_stream(text, client, mouth.cut, locked(), secs, end, named)), []
            if secs is None and not READ.search(hindi.roman(text)):  # two sentences for his ears, the rest for the screen
                lines = few(lines, end, more)
            last = mouth.say(said.append(line) or line for line in lines)
            if end.get("quiet"):  # she was called and her name is not in the words: he hears that she did not get it, and reads why
                sign.show("speaking", heard, end.get("text", ""), 900)
                last = mouth.say([SAY["lost"]])
                more.clear()
            elif mouth.began:
                note(f"jawab {mouth.began - began:.1f}s me shuru, {time.monotonic() - began:.1f}s me poora" + (f", {len(more)} vaakya sirf screen pe" if more else ""))
            if more and last:
                sign.show("speaking", heard, " ".join(more), 900, most=700)
            return "long" if last and end.get("listen") else bool(last) and asked_back(said)
        except Exception as e:  # he called and waits: whatever went wrong, he hears something
            print("answer:", type(e).__name__, e, flush=True)
            mouth.say(["Kuch gadbad ho gayi. Ek baar phir bolo."])
            return False
        finally:
            sign.leave(14 if more else 6 if end.get("quiet") else 3)

    def quiet(cut: bool) -> float:
        ago, late = mouth.ago(), waiting.qsize() * STEP  # the listener has not come to these frames yet
        if cut:
            mouth.hush()
        try:  # the server reads out mails, the brief and reminders, and an open HUD talks too
            other = _call(client, f"/voice?hush={int(cut)}").json()
            return min(ago, other["spoke"], other["page"]) - late
        except httpx.ConnectError:  # no server, so nobody else talks
            return ago - late
        except (httpx.HTTPError, ValueError, KeyError):  # can't tell: better not take it for his voice
            return -late

    def away() -> bool:
        """Somebody else answers: an open HUD, another voice.py, or it was herself saying her name."""
        if re.search(r"sha+ni", mouth.now, re.I) or child and BUSY.exists() and time.time() - BUSY.stat().st_mtime < 5:
            return True
        threading.Thread(target=ears.ready, daemon=True).start()
        try:
            if _call(client, "/voice?wake=1").json().get("hud", False):
                note("khula HUD sun raha hai, isliye yahan chup")  # then "Hey Shani" is the page's to answer
                return True
        except (httpx.HTTPError, ValueError):
            pass
        return False

    loop = Listener(scored, ears, spans, answer, ting, quiet, away, talking=lambda: mouth.now and f"{mouth.was} {mouth.now}", tell=tell, log=note,
                    quick=ears.quick)
    threading.Thread(target=bubble.on_keys, args=({"S": called, "X": stopped},), daemon=True).start()
    lean()
    mic, hushed = frames(sd, say_state, waiting), HUSH.stat().st_mtime if HUSH.exists() else 0.0
    for i, f in enumerate(mic if child else alone(mic)):
        loop.feed(f)
        if i % 3 == 0 and HUSH.exists() and (at := HUSH.stat().st_mtime) != hushed:  # STOP on her page or on his phone
            hushed = at
            note("roka: STOP button")
            mouth.hush()
            sign.leave(0)
        if i % 6 == 0 and (turn := loop.turn) and (turn.sure or turn.asked):
            sign.stay()
        if i % 750 == 0:  # once a minute
            ears.rest()


# ── the server's side ──

STATES = ("model load ho raha hai", "sun rahi hai", "mic nahi mil raha", "mic se bilkul awaaz nahi aa rahi (mute hai, ya Windows ne roka hai)")
REPAIR = r"uv pip install --python .venv\Scripts\python.exe --reinstall -r shani\requirements-voice.txt"  # puts her packages back as they were


def last_state(said: list[str]) -> str:
    return next((x for x in reversed(said) if x in STATES), "")


def why_ended(said: list[str]) -> str:
    """Why a listener that is gone could not listen, in its own last words: "Package nahi hai: sklearn". "" when it doesn't say."""
    last = next((x.strip() for x in reversed(said) if x.strip()), "")
    return last.split(".")[0] if last.startswith("Package nahi hai") else ""


class Keeper:
    """Runs the listener beside the server: hidden, started again when it stops, gone when the server goes (its stdin closes).
    tell(line): a listener that ends again and again is no "Hey Shani" at all, and he would wait for an answer that never comes."""

    def __init__(self, data: pathlib.Path, token: str = "", python: pathlib.Path = PYTHON, popen=subprocess.Popen,
                 tell: Callable[[str], None] = lambda line: None):
        self.off, self.log, self.token, self.python, self.popen, self.tell = data / "voice.off", data / "voice.log", token, python, popen, tell
        self.p, self.since, self.fails, self.wait = None, 0.0, 0, threading.Event()

    def on(self) -> bool:
        return not self.off.exists()

    def turn(self, on: bool) -> None:
        if on:
            self.off.unlink(missing_ok=True)
            self.fails = 0
            self.wait.set()
        else:
            self.off.touch()
            threading.Timer(8, self.end).start()  # after she has said that she stops

    def end(self) -> None:
        if self.p and self.p.poll() is None and not self.on():
            self.p.stdin.close()

    def state(self) -> str:
        if not self.on():
            return "band hai"
        if not self.python.exists():
            return "setup baaki hai"
        if not self.p or self.p.poll() is not None:
            return self.broken() or "chalu ho rahi hai"
        return last_state(self._said()) or "chalu ho rahi hai"

    def _said(self) -> list[str]:
        return self.log.read_text(encoding="utf-8", errors="replace").splitlines() if self.log.exists() else []

    def broken(self) -> str:
        """What is wrong when it has ended twice in a row, "" as long as that may still be a slow start."""
        return f"chal nahi pa rahi ({why_ended(self._said()) or 'wajah voice.log me'})" if self.fails >= 2 else ""

    def check(self) -> None:
        """Start it if it should run and doesn't."""
        if not self.on() or not self.python.exists() or self.p and self.p.poll() is None:
            return
        if self.p:  # it stopped: try again soon if it had been fine for a while, else less and less often
            self.fails = 0 if time.monotonic() - self.since > 600 else self.fails + 1
            if self.fails == 2:  # once: on the screen, without a sound
                self.tell(f"Hey Shani abhi {self.broken()}. Theek karne ka kadam: python shani/doctor.py")
        self.since = time.monotonic()
        with self.log.open("w", encoding="utf-8") as log:
            self.p = self.popen([str(self.python), "-X", "utf8", "-u", str(HERE / "voice.py"), "--child"], stdin=subprocess.PIPE, stdout=log,
                                stderr=subprocess.STDOUT, env={**os.environ, "SHANI_TOKEN": self.token}, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

    def start(self) -> None:
        def loop():
            while True:
                try:
                    self.check()
                except OSError:  # try again later
                    self.fails += 1
                self.wait.wait(min(300, 5 * 2 ** min(self.fails, 6)))
                self.wait.clear()

        threading.Thread(target=loop, name="shani-ears", daemon=True).start()


# ── tests with his own voice ──

def check_lines(doc: pathlib.Path = HERE.parent / "docs" / "voice-check.md") -> list[tuple[str, list[str]]]:
    """[(what to say, the words that must be heard)] from the table in docs/voice-check.md."""
    rows = re.findall(r"^\|\s*\d+\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|", doc.read_text(encoding="utf-8"), re.M)
    return [(say_this, words.split()) for say_this, words in rows]


def heard_right(text: str, words: list[str]) -> bool:
    got = hindi.roman(text).split()
    return all(any(w in got for w in one.split("/")) for one in words)


def _keep(path: pathlib.Path, sound) -> None:
    """int16 sound into a wav file."""
    import wave

    import numpy as np

    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setparams((1, 2, RATE, 0, "NONE", ""))
        w.writeframes(np.asarray(sound, np.int16).tobytes())


def _one(mic: Iterator, mouth: Mouth, longest: float = MAX_S):
    """One line from the microphone, from a ting to the silence after it."""
    import numpy as np

    mouth.ting(True)
    got: list = []
    for f in mic:
        got.append(f)
        sound = np.concatenate(got).astype(np.float32) / 32768
        if len(got) * STEP >= longest or len(got) % 3 == 0 and over(spans(sound), len(got) * STEP, 0.0):
            return sound


def check(folder: str = "") -> int:
    ears, lines, right = Ears(), check_lines(), 0
    if not folder:
        import sounddevice as sd

        mic, mouth = alone(frames(sd)), Mouth(sd)
    for i, (say_this, words) in enumerate(lines, 1):
        if folder:
            text = ears(read(str(pathlib.Path(folder) / f"{i:02}.wav"), RATE))
        else:
            print(f"\n{i}/{len(lines)}  bolo:  {say_this}")
            text = ears(_one(mic, mouth))
        ok = heard_right(command(text) or "", words)
        right += ok
        print("  ok   " if ok else "  GALAT", text)
    print(f"\n{right} of {len(lines)} sahi (chahiye {round(len(lines) * .9)})")
    return 0 if right >= round(len(lines) * .9) else 1


def record_samples(n: int) -> int:
    import numpy as np
    import sounddevice as sd

    score, mic, mouth, woke = wake_model(), alone(frames(sd)), Mouth(sd), 0
    for i in range(1, n + 1):
        print(f"{i}/{n}  ting ke baad bolo: Hey Shani", end="  ", flush=True)
        for _ in range(20):
            score(next(mic))  # forget the last one
        mouth.ting(True)
        got = [next(mic) for _ in range(32)]
        best = max(score(f) for f in got)
        woke += best >= SURE
        _keep(config.DATA / "wake" / f"{time.strftime('%m%d-%H%M')}-{i:02}.wav", np.concatenate(got))
        print(f"{'jaagi' if best >= SURE else 'shak me, naam padh ke jaagti' if best >= MAYBE else 'NAHI jaagi'} ({best:.2f})")
    print(f"\n{woke} of {n} pe turant jaagi. Awaazein yahan hain: {config.DATA / 'wake'}")
    return 0


def false_wake(minutes: float) -> int:
    import numpy as np
    import sounddevice as sd

    score, last, n, near, rest = wake_model(), collections.deque(maxlen=38), 0, 0, 0
    for i, f in enumerate(alone(frames(sd))):
        last.append(f)
        s, rest = score(f), max(0, rest - 1)
        if s >= MAYBE and not rest:
            n, near, rest = n + (s >= SURE), near + (s < SURE), 25
            _keep(config.DATA / "wake" / f"false-{time.strftime('%m%d-%H%M%S')}.wav", np.concatenate(last))
            print(f"{time.strftime('%H:%M:%S')}  {s:.2f}", flush=True)
        if (i + 1) * STEP >= minutes * 60:
            break
    print(f"{minutes:g} minute me {n} baar galat jaagi, {near} baar shak hua ({n * 60 / minutes:.1f} per ghanta, chahiye 1 se kam)")
    return 0 if n * 60 / minutes <= 1 else 1


def end_with_server() -> None:
    """Our stdin is a pipe that closes when the server ends. Only look at it: a thread that waits in a read stops Windows from
    loading any other library, so the models would never come up."""
    import _winapi
    import msvcrt

    pipe = msvcrt.get_osfhandle(0)
    while True:
        try:
            _winapi.PeekNamedPipe(pipe, 0)
        except OSError:
            os._exit(0)
        time.sleep(1)


def main(argv: list[str]) -> int:
    try:
        if "--hinglish-check" in argv:
            return check(*argv[argv.index("--hinglish-check") + 1:][:1])
        if "--record-samples" in argv:
            return record_samples(int((argv[argv.index("--record-samples") + 1:] or [30])[0]))
        if "--false-wake" in argv:
            return false_wake(float((argv[argv.index("--false-wake") + 1:] or [60])[0]))
        if "--child" in argv:
            threading.Thread(target=end_with_server, daemon=True).start()
        listen(lambda s: print(s, flush=True), child="--child" in argv)
    except ModuleNotFoundError as e:
        print(f"Package nahi hai: {e.name}. Setup: docs/VOICE.md > Laptop pe lagana")
        return 1
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
