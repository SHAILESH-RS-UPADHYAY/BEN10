"""Paid work: reading the free sources, the score with its reasons, and what "kaam 2 ..." does. No network."""
import json
import pathlib
import sys
from contextlib import closing

import httpx
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import chores  # noqa: E402
import hindi  # noqa: E402
import leads  # noqa: E402
import links  # noqa: E402
import system  # noqa: E402
import vault  # noqa: E402
from guard import rules  # noqa: E402

NOW = 1_800_000_000.0
H = 3600


def post(key="fl1", title="AI agent for our clinic", hours=1.0, **k):
    return leads._post(key, title, f"https://www.freelancer.com/projects/{key}", NOW - hours * H, **{"text": "", "bids": 3, "lo": 250, "hi": 750, "per": "fix", **k})


ANSWERS = {
    "www.freelancer.com": {"result": {"projects": [{"id": 7, "title": "WhatsApp bot", "seo_url": "ai/WhatsApp-bot", "submitdate": NOW - H, "description": "For my &amp; clinic", "type": "hourly",
                                                    "currency": {"exchange_rate": .5}, "budget": {"minimum": 20, "maximum": 40}, "jobs": [{"name": "Chatbot"}], "bid_stats": {"bid_count": 4}}]}},
    "himalayas.app": {"jobs": [{"guid": "https://himalayas.app/companies/a/jobs/x", "title": "AI Engineer", "companyName": "Acme", "applicationLink": "https://himalayas.app/companies/a/jobs/x",
                                "pubDate": NOW - 48 * H, "description": "<p>RAG</p>", "categories": ["AI"], "minSalary": 30, "maxSalary": 40, "currency": "USD"}]},
    "remotive.com": {"jobs": [{"id": 5, "title": "Dev", "company_name": "B", "url": "https://remotive.com/x", "publication_date": "2027-01-10T00:00:00", "job_type": j, "description": "x", "salary": "$20",
                               "candidate_required_location": "Worldwide"} for j in ("contract", "full_time")]},
}
WWR = """<rss><channel><item><title>Codeco: Python Developer</title><region>Anywhere in the World</region><skills>Python, and SQL</skills><type>Contract</type><description>x</description>
<pubDate>Wed, 13 Jan 2027 10:00:00 +0000</pubDate><guid>https://weworkremotely.com/1</guid><link>https://weworkremotely.com/1</link></item><item><title>D: E</title><type>Full-Time</type></item></channel></rss>"""


def _site(request):
    if request.url.host == "hn.algolia.com":
        if "story,author_whoishiring" in request.url.params["tags"]:
            return httpx.Response(200, json={"hits": [{"objectID": "8", "title": "Ask HN: Who wants to be hired?"}, {"objectID": "9", "title": "Ask HN: Who is hiring? (January 2027)"}]})
        said = {"Acme | AI Engineer | REMOTE (US) | Contract": 9, "Beta | RAG Engineer | REMOTE | Part-time contract | $40/hr": 9, "Gamma | Dev | REMOTE | Full-time": 9, "me too, remote | contract": 5}
        return httpx.Response(200, json={"hits": [{"objectID": str(i), "parent_id": p, "comment_text": t, "created_at_i": NOW - H} for i, (t, p) in enumerate(said.items())]})
    if request.url.host == "weworkremotely.com":
        return httpx.Response(200, text=WWR)
    return httpx.Response(200, json=ANSWERS[request.url.host])


def test_reading_the_sources():
    with httpx.Client(transport=httpx.MockTransport(_site)) as c:
        got = {name: read(c) for name, (_, _, read) in leads.SOURCES.items()}
    [f] = got["freelancer"]
    assert (f["id"], f["lo"], f["hi"], f["per"], f["bids"], f["text"], f["tags"]) == ("fl7", 10, 20, "hour", 4, "For my & clinic", ["Chatbot"])
    assert [(h["title"], h["who"], h["where"]) for h in got["hackernews"]] == [("AI Engineer", "Acme", "REMOTE (US)"), ("RAG Engineer", "Beta", "REMOTE")]
    assert [(h["title"], h["who"], h["hi"], h["per"], h["bids"]) for h in got["himalayas"]] == [("AI Engineer", "Acme", 40, "hour", None)]
    assert [r["title"] for r in got["remotive"]] == ["Dev"]
    assert [(w["title"], w["who"], w["tags"]) for w in got["weworkremotely"]] == [("Python Developer", "Codeco", ["Python", "SQL"])]
    assert all(p["url"].startswith(leads.SITES) and p["at"] > 1e9 for posts in got.values() for p in posts)


def test_score():
    s = lambda **k: leads.score(post(**k), NOW)  # noqa: E731
    good, why = s()
    assert good >= leads.GOOD and "AI agent" in why and "clinic" in why
    assert s(bids=150)[0] < s(bids=30)[0] < good and s(hours=60)[0] < good and s(lo=10, hi=30)[0] < good
    assert s(title="Video editor for AI agent ads")[0] < 50 and s(title="Logo design", tags=["Python"])[0] < 40
    assert "sirf commission" in s(text="Commission only, no salary")[1]
    for bad in ({"text": "AI aviator predictor bot"}, {"text": "write my university assignment"}, {"text": "rent your Upwork account"}, {"text": "pay a registration fee"},
                {"hours": 24 * 8}, {"bids": None, "where": "REMOTE (US/Canada)"}, {"bids": None, "where": "Americas, USA timezones"}):
        assert s(**bad)[0] == 0, bad
    assert s(bids=None, where="REMOTE (US or anywhere)")[0] and s(bids=None, where="Worldwide")[0] and s(bids=None, where="REMOTE")[0]
    assert leads.score({**post(), "url": "https://evil.example/x"}, NOW)[0] == 0  # only the sites she reads are ever opened


@pytest.fixture
def data(tmp_path):
    posts = [post("fl1"), post("fl2", "RAG chatbot in Python", bids=90), post("hi3", "LLM engineer", bids=None, who="Acme") | {"url": "https://himalayas.app/3"},
             post("hi4", "LLM engineer 2", bids=None, who="Acme") | {"url": "https://himalayas.app/4"}, post("fl5", "Logo design", bids=90)]
    assert leads.refresh(tmp_path, NOW, {"freelancer": ("F", 1, lambda c: posts)}) == []
    return tmp_path


def test_the_list_is_numbered_and_one_per_company(data):
    rows = leads.best(data, 5)
    assert [r["n"] for r in rows] == [1, 2, 3] and [r["who"] for r in rows].count("Acme") == 1 and rows[0]["title"] == "AI agent for our clinic"
    assert leads.say(rows[0], NOW).startswith("1) AI agent for our clinic: 250 se 750 dollar, 3 bid, 1 ghante purana. AI agent, clinic")


def test_a_second_look(data):
    leads.best(data)
    assert "bhej diya" in leads.mark(data, 1, "sent", NOW) and "hata diya" in leads.mark(data, 2, "no", NOW)
    calls = []

    def second(c):
        calls.append(1)
        return [post("fl2", "RAG chatbot in Python", bids=25), post("fl9", "Voice agent for hospital", bids=1)]

    again = {"freelancer": ("F", 1, second), "remotive": ("R", 6, lambda c: 1 / 0)}
    assert leads.refresh(data, NOW + H / 2, again) == ["remotive"] and not calls  # not its turn yet; a broken site is named
    assert leads.refresh(data, NOW + 1.5 * H, again) == [] and calls  # and not asked again at once
    assert leads.refresh(data, NOW + 3 * H, again) == ["remotive"]
    left = {r["title"]: r for r in leads.best(data, 9, 1)}
    assert list(left) == ["Voice agent for hospital"]  # what he removed stays removed, what is gone there is gone here
    with closing(leads._db(data)) as c:
        kept = c.execute("SELECT title, text, status FROM leads WHERE id = 'fl1'").fetchone()
    assert tuple(kept) == ("AI agent for our clinic", "", "sent")
    assert leads.brief(data, NOW + 3 * H).startswith("Freelance kaam: 1) Voice agent") and "ek baar aur likh do: AI agent for our clinic" in leads.brief(data, NOW + 5 * 24 * H)


def test_a_ping_is_sent_once_and_keeps_the_numbers_of_the_list(data):
    with closing(leads._db(data)) as c, c:
        c.execute("UPDATE leads SET score = 90 - rowid WHERE id IN ('fl1', 'fl2')")
    first = [r["title"] for r in leads.best(data, 2)]
    text = leads.news(data)
    assert text.count("dollar") == 2 and "'Kaam 1 kholo'" in text and leads.news(data) is None
    assert [leads.get(data, n)["title"] for n in (1, 2)] == first


def test_what_he_says(data, monkeypatch):
    opened = []
    monkeypatch.setattr(system, "run", lambda a, workdir="": opened.append(a.arg) or a.say)
    monkeypatch.setattr(leads, "refresh", lambda d: [])
    ask = lambda s: leads.handle(hindi.roman(s), data)  # noqa: E731
    for s in ("Koi naya kaam mila?", "कोई काम मिला क्या", "client dhoondho", "फ्रीलांस काम दिखाओ", "mere liye freelance project dhoondho", "koi naya client mila hai kya"):
        assert ask(s).startswith("3 kaam: 1) AI agent for our clinic"), s
    for s in ("aaj ke kaam batao", "koi kaam baki hai kya", "naya kaam jodo", "ye kaam kar do", "kaam 1 ka proposal likho", "client ko mail likho", "projects kholo", "kaam karo"):
        assert ask(s) is None, s
    assert ask("kaam 1 kholo") == "AI agent for our clinic khol diya." and ask("दूसरा काम खोलो") and opened == [
        "https://www.freelancer.com/projects/fl1", "https://www.freelancer.com/projects/fl2"]
    assert "3 bid" in ask("kaam ek batao") and "nahi hai" in ask("kaam 8 kholo")
    assert "yaad dilaungi" in ask("काम एक भेज दिया") and "jawab aa gaya" in ask("kaam 1 ka jawab aaya") and "hata diya" in ask("doosra kaam hatao")
    monkeypatch.setattr(leads.time, "time", lambda: NOW)
    assert ask("maine kitne proposal bheje") == "30 din me 1 client ko likha: Freelancer pe 1, 1 jawab."


def test_what_clients_ask_for(tmp_path):
    vault.replace("resume", ["Skills: Python, FastAPI"], path=tmp_path / "vault.db")
    leads.refresh(tmp_path, NOW, {"freelancer": ("F", 1, lambda c: [post("a", "AI agent, N8N", tags=["n8n"]), post("b", text="chatbot with n8n and FastAPI")])})
    assert leads.demand(tmp_path) == "2 khuli posts me. Jo tumhare resume me hai: FastAPI 1. Jo resume me nahi hai: n8n 2."


def test_tools_chore_and_guard(data, monkeypatch):
    monkeypatch.setattr(links, "DATA", data)
    monkeypatch.setattr(leads, "refresh", lambda d: ["remotive"])
    monkeypatch.setattr(leads, "look_near", lambda d: False)
    assert links.client_leads(2)[0]["title"] == "AI agent for our clinic" and links.client_lead(1)["text"] == "" and "error" in links.client_lead(9)
    ctx = chores.Ctx(data, data, {}, None)
    assert chores.check_leads(ctx)[1] is True and chores.check_leads(ctx) == ("Koi naya achha kaam nahi; nahi khula: remotive", False)
    assert "likh liya" in links.client_lead_mark(1, "reply")
    for tool in ("client_leads", "client_lead", "client_demand", "client_lead_mark"):
        assert rules.classify(f"mcp__links__{tool}", {}).level == rules.GREEN
        assert bool(rules.OUTSIDE_MCP.search(tool)) == (tool != "client_lead_mark")  # a stranger's text raises the guard for what follows
    assert json.loads(json.dumps(links.client_leads(5)))
