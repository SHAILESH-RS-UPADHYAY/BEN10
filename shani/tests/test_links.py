"""Links to Radar, Shiori and Vettly without the network: Radar's token route, Shiori task fields, Vettly prep."""
import json
import pathlib
import sys

import httpx
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import links  # noqa: E402
from guard import rules  # noqa: E402

JOB_ID = "11111111-1111-1111-1111-111111111111"
MATCH_ID = "22222222-2222-2222-2222-222222222222"
JOB = {"title": "AI Engineer", "employer": None, "companies": {"name": "Acme"}, "location": "Remote",
       "apply_url": "https://jobs.example/acme", "description": "Build agents."}


def _radar(monkeypatch, handler):
    calls = []

    def wrapped(req):
        assert req.url.path == "/api/shani"  # with a slash at the end Radar answers a 308 and every call fails
        calls.append(req)
        return handler(req)

    monkeypatch.setattr(links, "radar_api", lambda: httpx.Client(base_url="https://radar.example/api",
                                                                 transport=httpx.MockTransport(wrapped)))
    monkeypatch.setattr(links, "radar", lambda: (_ for _ in ()).throw(AssertionError("service key must not be used")))
    return calls


def test_radar_matches_through_token(monkeypatch):
    def handler(req):
        assert req.url.params["view"] == "matches" and req.url.params["min"] == "75" and req.url.params["status"] == "new"
        return httpx.Response(200, json={"matches": [{"id": MATCH_ID, "job_id": JOB_ID, "score": 88, "status": "new",
                                                      "reasoning": "fits", "missing_skills": [], "jobs": JOB}]})

    _radar(monkeypatch, handler)
    [m] = links.radar_matches(75, "new", 5)
    assert m["match_id"] == MATCH_ID and m["company"] == "Acme" and m["score"] == 88


def test_radar_mark_through_token(monkeypatch):
    def handler(req):
        if req.method == "GET":
            assert req.url.params["view"] == "job" and req.url.params["id"] == JOB_ID
            return httpx.Response(200, json={"id": MATCH_ID, "score": 80, "status": "saved", "jobs": JOB})
        assert json.loads(req.content) == {"ids": [MATCH_ID], "status": "saved"}
        return httpx.Response(200, json={"updated": 1})

    calls = _radar(monkeypatch, handler)
    assert "AI Engineer @ Acme ab 'saved'" in links.radar_mark(JOB_ID, "saved")
    assert [c.method for c in calls] == ["GET", "PATCH"]


def test_radar_mark_missing_match(monkeypatch):
    _radar(monkeypatch, lambda req: httpx.Response(404, json={"error": "No match on that job"}))
    assert "nahi mila" in links.radar_mark(JOB_ID, "saved")


def test_radar_needs_you_and_applications(monkeypatch):
    def handler(req):
        view = req.url.params["view"]
        if view == "parked":
            return httpx.Response(200, json={"parked": [{"rank": 2, "status": "needs_you", "reason": "captcha",
                                                         "form_url": "https://form", "match_scores": [{"score": 81, "jobs": JOB}]}],
                                             "ready": True})
        return httpx.Response(200, json={"applications": [{"stage": "interview", "stage_changed_at": "2026-12-17T10:00:00Z",
                                                           "notes": None, "jobs": JOB}]})

    _radar(monkeypatch, handler)
    [p] = links.radar_needs_you()
    assert p == {"rank": 2, "status": "needs_you", "reason": "captcha", "score": 81, "title": "AI Engineer",
                 "company": "Acme", "form": "https://form"}
    [a] = links.radar_applications()
    assert a["stage"] == "interview" and a["since"] == "2026-12-17"


def test_radar_empty_list_or_wrong_account(monkeypatch):
    """0 applications is only said when the account has jobs; a token on an old account says so."""
    other = {"matches": [{"id": MATCH_ID}]}

    def handler(req):
        view = req.url.params["view"]
        if view == "queue":
            return httpx.Response(500, json={"error": "Something went wrong"})
        return httpx.Response(200, json={"applications": []} if view == "ops" else other)

    _radar(monkeypatch, handler)
    assert links.radar_applications() == []
    with pytest.raises(RuntimeError, match="500"):
        links.radar_today()
    other = {"matches": []}
    for call in (links.radar_applications, links.radar_matches, links.radar_today):
        with pytest.raises(RuntimeError, match="SHANI_USER_ID"):
            call()


def test_radar_today_needs_token(monkeypatch):
    monkeypatch.setattr(links, "radar_api", lambda: None)
    assert "token" in links.radar_today()["error"]


def test_radar_api_is_off_without_both_secrets(monkeypatch):
    monkeypatch.setattr(links.config, "secret", lambda name, default=None: "https://radar.example" if name == "RADAR_URL" else None)
    assert links.radar_api() is None
    monkeypatch.setattr(links.config, "secret", lambda name, default=None: {"RADAR_URL": "https://radar.example/",
                                                                             "RADAR_SHANI_TOKEN": "t" * 40}[name])
    c = links.radar_api()
    assert str(c.build_request("GET", "shani", params={"view": "ops"}).url) == "https://radar.example/api/shani?view=ops"
    assert c.headers["authorization"] == "Bearer " + "t" * 40


def test_shiori_task_fields(monkeypatch):
    saved = []
    monkeypatch.setattr(links, "shiori_put", lambda tbl, data: saved.append((tbl, data)))
    assert "aaj ke stack" in links.shiori_task("call HR", priority=1, today=True)
    links.shiori_task("read docs", due="2026-12-20")
    (_, t1), (_, t2) = saved
    assert t1["priority"] == 1 and t1["today"] and "due" not in t1
    assert t2["due"] == "2026-12-20" and "priority" not in t2 and "today" not in t2


def test_vettly_prep_for_job(monkeypatch):
    _radar(monkeypatch, lambda req: httpx.Response(200, json={"id": MATCH_ID, "jobs": JOB}))
    sent = []

    def fake_vettly(method, path, **kw):
        sent.append((method, path, kw))
        if path == "/context/job-description":
            return httpx.Response(200, json={"status": "success"}, request=httpx.Request(method, "http://v" + path))
        cat = kw["json"]["category"]
        return httpx.Response(200, json={"entry": {"category": cat, "question": f"{cat} q?", "answer": "an answer"}},
                              request=httpx.Request(method, "http://v" + path))

    monkeypatch.setattr(links, "vettly", fake_vettly)
    out = links.vettly_prep_for_job(JOB_ID)
    assert "AI Engineer @ Acme" in out and "TECHNICAL q?" in out and "BEHAVIORAL q?" in out
    assert [p for _, p, _ in sent] == ["/context/job-description", "/prepare/single", "/prepare/single"]
    assert sent[1][2]["json"]["job_role"] == "AI Engineer"


def test_guard_knows_the_new_tools():
    for t in ("radar_needs_you", "radar_today", "radar_applications", "shiori_tasks_today", "vettly_question"):
        assert rules.classify(f"mcp__links__{t}", {}).level == rules.GREEN
    assert rules.reads_outside("mcp__links__radar_matches") and not rules.reads_outside("mcp__links__shiori_task")
