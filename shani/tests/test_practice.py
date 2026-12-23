"""Interview practice: who may answer when, what is counted, what comes back, and that his words are kept nowhere."""
import datetime
import json
import pathlib
import sqlite3
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import brief  # noqa: E402
import config  # noqa: E402
import daylog  # noqa: E402
import practice  # noqa: E402

NOW = datetime.datetime(2026, 12, 23, 18, 0)
BANK = """## rag

### What is chunking? (easy)
- cut into pieces | pieces, split
- with some overlap | overlap

### What is reranking? (hard)
- a second, slower look | second
- at the best hits | best

## behavioral

### Tell me about a bug you fixed. (medium)
- what you did yourself | #i
- a number | #number
"""


@pytest.fixture
def data(tmp_path, monkeypatch):
    cards = {c.id: c for c in practice.load(BANK)}
    monkeypatch.setattr(practice, "bank", lambda *a: cards)
    monkeypatch.setattr(daylog, "_sync_soon", lambda data: None)
    return tmp_path


def coach(*said, wrong="", better="", seen=None):
    def ask(system, question, schema, model, timeout):
        if seen is not None:
            seen.append(question)
        return {"said": list(said), "wrong": wrong, "better": better}
    return ask


def test_the_questions_in_the_repo_can_all_be_marked():
    cards = practice.load((practice.HERE / "practice.md").read_text(encoding="utf-8"))
    assert len(cards) > 50 and len({c.id for c in cards}) == len(cards)
    assert all(2 <= len(c.points) <= 7 and c.topic in practice.TOPICS and c.level in ("easy", "medium", "hard") for c in cards)
    for c in cards:  # the words of a point are found in a sentence made of them
        text = "I did 3 things, I say. " + " ".join(next((w for w in words if w not in practice.SPECIAL), "") for _, words in c.points)
        assert all(practice.check(c, text, 60)), c.question


@pytest.mark.parametrize(("text", "starts"), [
    ("interview practice", True), ("इंटरव्यू प्रैक्टिस शुरू करो", True), ("RAG pe 3 sawaal pucho", True), ("mushkil sawaal pucho", True), ("mock interview lo", True), ("mera interview lo", True), ("more ke interview lo", True), ("h r round lo", True),
    ("interview ki practice kal 5 baje yaad dilana", False), ("interview kab hai", False), ("aaj maine interview practice kiya", False), ("interview mail dikhao", False), ("volume 40 percent karo", False)])
def test_what_starts_a_practice(data, text, starts):
    r = practice.handle(text, data, False, now=NOW)
    assert bool(r and r.listen) is starts


def test_a_weak_answer_comes_once_more_and_a_good_one_goes_on(data):
    seen, now = [], NOW
    r = practice.handle("RAG pe 2 easy sawaal pucho", data, False, now=now)
    assert "2 sawaal" in r.said and "Interviewer: What is chunking?" in r.said and r.listen
    r = practice.handle("i would maybe store it in the database and hope", data, True, 12, now, coach(False, False, wrong="Ye galat hai.", better="I split it.", seen=seen))
    assert r.said and not r.listen  # something at once, the rest when Claude has read it
    r = r.more()
    assert "2 me se 0" in r.said and "Reh gaya: cut into pieces; with some overlap." in r.said and "Ye galat hai." in r.said and "Aise bolo: I split it." in r.said and r.listen
    assert "What is chunking?" in seen[0] and "store it in the database" in seen[0]
    r = practice.handle("i split it into pieces with overlap", data, True, 9, now, coach(True, True)).more()
    assert "Ab 2 me se 2 baatein aayi, pehle 0" in r.said and "Interviewer: What is reranking?" in r.said and r.listen
    r = practice.handle("nahi pata", data, True, 1, now)
    assert "a second, slower look; at the best hits" in r.said and r.listen
    r = practice.handle("aage", data, True, 1, now)
    assert "Practice khatam: 2 sawaal" in r.said and not r.listen and practice.handle("aage", data, True, 1, now) is None
    assert practice.due(data, now) == 0 and practice.due(data, now + datetime.timedelta(1)) == 2
    assert "rag 0 percent (2 sawaal)" in practice.report(data)
    kept = b"".join(f.read_bytes() for f in data.glob("practice.db*"))
    assert b"database" not in kept and b"hope" not in kept and b"I split it" not in kept  # numbers only


def test_what_he_may_say_meanwhile(data):
    now = NOW
    practice.handle("interview practice", data, None, now=now)
    assert practice.handle("volume 40 percent karo", data, None, now=now) is None  # typed and short: a command
    assert practice.handle("open the chrome window and show me all of my mails please now", data, False, now=now) is None  # called by name: never an answer
    assert practice.handle("i would cut it into pieces with some overlap", data, None, now=now, ask=coach(True, True)).more
    assert practice.handle("dobara bolo", data, True, now=now).said.startswith("Interviewer: ")
    assert "Practice band" in practice.handle("bas", data, True, now=now).said
    practice.handle("interview practice", data, None, now=now)
    assert practice.handle("i would cut it into pieces with some overlap", data, True, 9, now + datetime.timedelta(hours=1)) is None  # he walked away long ago


def test_what_the_ears_make_of_it(data):
    """Commands as the laptop's own ears wrote them down."""
    assert "result aakhir me" in practice.handle("mok interview lo", data, False, now=NOW).said
    for text, does in (("Repeat the question.", "Interviewer:"), ("Mujhe nahin pata.", "Ye bolna tha"), ("Aage badon.", "Sawaal 2"), ("Practice bank karo.", "Practice khatam")):
        assert does in practice.handle(text, data, True, 1, NOW).said, text
    assert [t for t in ("Aage.", "Next question.", "Dobara bolo.", "Practice bank karo.", "Jawab batao.", "I don't know.", "Next we embed the chunks and store them.", "First we split it.") if practice.quick(t)] == [
        "Aage.", "Next question.", "Dobara bolo.", "Practice bank karo.", "Jawab batao."]  # these need no silence after them


def test_a_late_verdict_does_not_move_a_practice_that_has_moved_on(data):
    practice.handle("interview practice", data, None, now=NOW)
    late = practice.handle("i would cut it into pieces with some overlap", data, True, 9, NOW, coach(True, True)).more
    assert "Sawaal 2" in practice.handle("aage", data, False, now=NOW).said
    assert late() == practice.Reply() and practice._live(data, NOW)["i"] == 1


def test_without_claude_words_are_counted_but_not_remembered(data):
    def gone(*a, **k):
        raise RuntimeError("Claude: limit")
    practice.handle("RAG pe 1 easy sawaal pucho", data, None, now=NOW)
    r = practice.handle("you split the text into pieces with some overlap", data, True, 9, NOW, gone).more()
    assert "2 me se 2" in r.said and "Claude nahi mila" in r.said and "Practice khatam" in r.said
    assert practice.history(data) == {}


def test_a_mock_interview_gives_the_result_at_the_end(data):
    r = practice.handle("mock interview lo", data, None, now=NOW)
    for i, said in enumerate(((True, True), (False, True), (True, False)), 1):
        r = practice.handle("a long enough answer to the question that was asked", data, True, 30, NOW, coach(*said, better="Say it like this."))
        assert r.said == "Theek hai."
        r = r.more()
        assert ("Reh gaya" not in r.said and f"Sawaal {i + 1}." in r.said) if i < 3 else "Practice khatam: 3 sawaal" in r.said
    assert r.said.count(" of 2.") == 3 and "Aise bolo: Say it like this." in r.said


def test_numbers_and_length_are_not_left_to_claude(data):
    card = next(c for c in practice.bank().values() if c.topic == "behavioral")
    assert practice.mark(card, "I fixed it in 3 days, I wrote the test and I shipped it", 20, coach(False, False))[0] == [True, True]
    assert practice.mark(card, "we fixed it and our team shipped it", 20, coach(True, True))[0] == [False, False]


def test_a_question_comes_back_later_each_time_it_goes_well(data):
    practice._db(data).close()
    cid = next(iter(practice.bank()))
    with sqlite3.connect(data / "practice.db") as c:
        for day, score in ((0, .9), (3, .8), (10, 1), (26, .2)):
            c.execute("INSERT INTO tries VALUES (?, ?, 'rag', ?, 0, 0, 0)", ((NOW + datetime.timedelta(day)).timestamp(), cid, score))
    assert practice.history(data)[cid][0] == NOW.date() + datetime.timedelta(27)
    with sqlite3.connect(data / "practice.db") as c:
        c.execute("DELETE FROM tries WHERE score < .5")
    assert practice.history(data)[cid][0] == NOW.date() + datetime.timedelta(26)  # 3, 7, then 16 days


def test_the_brief_says_how_many_come_back(data, monkeypatch):
    monkeypatch.setattr(config, "DATA", data)
    assert brief.rehearse(NOW) is None
    practice.handle("interview practice", data, None, now=NOW)
    practice.handle("mujhe nahi pata", data, True, 1, NOW)
    assert brief.rehearse(NOW + datetime.timedelta(1)) == "Interview ke 1 sawaal aaj dohrane hain. Bolo: interview practice."


def test_a_level_is_filled_up_with_others(data):
    cards = practice.bank()
    got = practice.pick(cards, {}, 3, NOW.date(), [], "hard")
    assert len(got) == 3 and cards[got[0]].level == "hard"
    assert [cards[c].topic for c in practice.pick(cards, {}, 5, NOW.date(), ["rag"], "")] == ["rag", "rag"]


def test_his_own_projects_come_from_his_bank(tmp_path):
    f = tmp_path / "qa.json"
    f.write_text(json.dumps({"entries": [
        {"question": "How does it stream?", "answer": "With SSE from FastAPI into React", "keywords": ["SSE", "FastAPI", "React", "Kafka"], "category": "TECHNICAL", "difficulty": "hard"},
        {"question": "What is your salary?", "answer": "a b c d", "keywords": ["a", "b", "c"], "category": "SALARY"}]}), encoding="utf-8")
    (card,) = practice.from_vettly(f)
    assert card.topic == "projects" and card.level == "hard" and [p for p, _ in card.points] == ["SSE", "FastAPI", "React"]
    assert practice.from_vettly(tmp_path / "none.json") == []
