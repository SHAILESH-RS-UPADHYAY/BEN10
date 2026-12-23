"""His day: which sentences are taken and as what, what adds up, what SHIORI gets, and that nothing of it leaves the laptop any other way."""
import datetime
import json
import pathlib
import subprocess
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import chores  # noqa: E402
import daylog  # noqa: E402
import life  # noqa: E402
import links  # noqa: E402
import speak  # noqa: E402
from redact import redact  # noqa: E402

NOW = datetime.datetime(2026, 12, 23, 21)
TODAY = NOW.date()

SAID = """aaj gym gaya|track:gym
gym 45|track:gym
5 km bhaga aaj|track:running
do ghante coding ki|track:coding
aaj 3 leetcode question kiye|track:dsa
DSA ke 5 question solve kiye|track:dsa
30 push up kiye|track:push up
aaj 8 glass paani piya|track:paani
7 ghante soya|track:neend
45 minute yoga kiya|track:yoga
weight 71 kg|track:weight
20 page padhe|track:reading
2 ghante system design padha|track:padhai
cricket khela shaam ko|track:cricket
5 company me apply kiya|track:apply
Razorpay me apply kiya|company:Razorpay
maine aaj Zoho me backend role ke liye apply kiya|company:Zoho
Razorpay ka interview hua|company:Razorpay
Swiggy ka interview diya aaj|company:Swiggy
Zepto se offer aaya|company:Zepto
Meesho ne reject kiya|company:Meesho
aaj seekha ki RAG kya hota hai|learned:RAG kya hota hai
LangGraph ke baare me padha|learned:LangGraph
maine aaj Docker volumes seekhe|learned:Docker volumes
aaj AI me ye padha ki attention kaise kaam karta hai|learned:attention kaise kaam karta hai
FastAPI ka course complete kiya|learned:FastAPI
system design ka video dekha|learned:system design
Rahul se mila aaj|person:Rahul
kal Priya se baat hui|person:Priya
Inception movie dekhi|note:Inception movie
diary me likho aaj ka din accha tha|journal:aaj ka din accha tha
note karo ki server ka plan badalna hai|note:server ka plan badalna hai
diary me likho gym gaya|track:gym
kal 4 km walk kiya|track:walk
आज जिम गया|track:gym
पाँच किलोमीटर भागा|track:running
दो घंटे कोडिंग की|track:coding
आज 3 लीटकोड सवाल किए|track:dsa
आज 8 गिलास पानी पिया|track:paani
7 घंटे सोया|track:neend
30 मिनट योगा किया|track:yoga
वजन 71 किलो|track:weight
20 पेज पढ़े|track:reading
2 घंटे पढ़ाई की|track:padhai
शाम को क्रिकेट खेला|track:cricket
5 जगह अप्लाई किया|track:apply
Razorpay में अप्लाई किया|company:Razorpay
मैंने आज Zoho में बैकेंड रोल के लिए अप्लाई किया|company:Zoho
Razorpay का इंटरव्यू हुआ|company:Razorpay
आज Swiggy का इंटरव्यू दिया|company:Swiggy
Zepto से ऑफर आया|company:Zepto
Meesho ने रिजेक्ट कर दिया|company:Meesho
आज सीखा कि RAG क्या होता है|learned:RAG क्या होता है
LangGraph के बारे में पढ़ा|learned:LangGraph
मैंने आज Docker सीखा|learned:Docker
FastAPI का कोर्स खत्म किया|learned:FastAPI
सिस्टम डिजाइन का वीडियो देखा|learned:सिस्टम डिजाइन
आज राहुल से मिला|person:राहुल
कल प्रिया से बात हुई|person:प्रिया
Inception मूवी देखी|note:Inception मूवी
डायरी में लिखो आज का दिन अच्छा था|journal:आज का दिन अच्छा था
नोट करो कि सर्वर का प्लान बदलना है|note:सर्वर का प्लान बदलना है
डायरी में लिखो जिम गया|track:gym
कल 4 किलोमीटर वॉक किया|track:walk
आज जिम किया 40 मिनट|track:gym
मेडिटेशन किया 10 मिनट|track:meditation
दोपहर में फुटबॉल खेला|track:football
50 पुशअप किए|track:push up
aaj subah gym gaya tha|track:gym
aaj 1 ghanta gym kiya|track:gym
subah 3 km running ki|track:running
aaj 10 km cycle chalayi|track:cycling
raat ko 6 ghante soya|track:neend
aaj sirf 5 ghante neend aayi|track:neend
aaj 4 ghante coding ki|track:coding
aaj 2 leetcode kiye|track:dsa
DSA ke 4 sawaal solve kiye|track:dsa
aaj 20 squats kiye|track:squat
50 push ups maare|track:push up
aaj 15 minute meditation kiya|track:meditation
aaj 3 litre paani piya|track:paani
aaj 25 page padhe|track:reading
aaj dhyan kiya|track:meditation
aaj Swiggy me apply kiya|company:Swiggy
Flipkart aur Myntra me apply kiya|company:Flipkart+company:Myntra
aaj Accenture ke liye apply kiya|company:Accenture
Infosys me AI engineer role ke liye apply kiya|company:Infosys
CRED ka interview clear ho gaya|company:CRED
kal PhonePe ka interview tha|company:PhonePe
Zomato ne reject kar diya|company:Zomato
Groww se offer mila|company:Groww
aaj Kubernetes seekha|learned:Kubernetes
aaj vector database ke baare me padha|learned:vector database
aaj padha ki transformer me attention kya karta hai|learned:transformer me attention kya karta hai
Andrew Ng ka course complete kiya|learned:Andrew Ng
MCP ka tutorial dekha|learned:MCP
aaj Ankit se mila|person:Ankit
Sneha se baat hui project ke baare me|person:Sneha
kal Vikram bhaiya se mila|person:Vikram Bhaiya
Interstellar movie dekhi|note:Interstellar movie
aaj maine portfolio ka hero section banaya|note:portfolio ka hero section banaya
aaj client ko demo dikhaya|note:client ko demo dikhaya
aaj RADAR ka bug fix kiya|note:RADAR ka bug fix kiya
diary me likho aaj bahut thak gaya tha|journal:aaj bahut thak gaya tha
note karo Ankit ka birthday 5 march ko hai|note:Ankit ka birthday 5 march ko hai
diary me likho ki mummy se baat hui|person:Mummy
aaj maine resume update kiya|note:resume update kiya
aaj blog likha|note:blog likha
आज सुबह जिम गया था|track:gym
आज चार घंटे कोडिंग की|track:coding
आज 6 घंटे सोया|track:neend
सुबह 5 किलोमीटर दौड़ा|track:running
आज 40 पुशअप किए|track:push up
आज बैडमिंटन खेला|track:badminton
आज 4 सवाल सॉल्व किए|track:dsa
आज 30 पेज पढ़े|track:reading
आज 2 लीटर पानी पिया|track:paani
आज योगा किया|track:yoga
आज Paytm में अप्लाई किया|company:Paytm
Flipkart और Myntra में अप्लाई किया|company:Flipkart+company:Myntra
कल Infosys का इंटरव्यू था|company:Infosys
Zomato ने रिजेक्ट किया|company:Zomato
Groww से ऑफर मिला|company:Groww
आज Kubernetes सीखा|learned:Kubernetes
आज पढ़ा कि API कैसे काम करती है|learned:API कैसे काम करती है
Docker का कोर्स पूरा किया|learned:Docker
आज अंकित से मिला|person:अंकित
कल स्नेहा से बात हुई|person:स्नेहा
आज मैंने पोर्टफोलियो बनाया|note:पोर्टफोलियो बनाया
आज मैंने ब्लॉग लिखा|note:ब्लॉग लिखा
आज मैंने बग ठीक किया|note:बग ठीक किया
डायरी में लिखो आज बहुत थक गया|journal:आज बहुत थक गया
नोट करो अंकित का जन्मदिन 5 मार्च को है|note:अंकित का जन्मदिन 5 मार्च को है
आज वीडियो एडिट किया|note:वीडियो एडिट किया
आज क्लाइंट को डेमो दिखाया|note:क्लाइंट को डेमो दिखाया
कल क्रिकेट खेला|track:cricket"""

NOT_HIS_DAY = """Kesariya gaana suna do
ek gaana suna
koi accha gaana sunao
Arijit ka gaana chalao
gym wali reels dikhao
gym ka plan banao
gym kitne baje jana chahiye
aaj gym jana hai
kal gym jaunga
aaj mausam kaisa hai
aaj ka brief sunao
aaj kya karna hai
aaj ke jobs dikhao
Razorpay me apply karo
Razorpay me apply kar do
Razorpay ki job kholo
Razorpay ke interview ki taiyari karwao
kitne jobs apply hue
kitne interview mail aaye
Gmail me interview ke mail dekho
aaj kitne interview hai
kal ka interview kab hai
interview ka mail aaya kya
LinkedIn pe post dekho
LinkedIn pe post scroll karo
Instagram kholo
Chrome band karo
volume 40 karo
screenshot lo
laptop lock karo
Docker kya hota hai
Docker sikhao
mujhe Docker seekhna hai
RAG samjhao
is video me kya bataya hai
ye error theek karo
server band ho gaya
build fail ho gaya
API ne error diya
code push kar diya kya
commit karo
aaj ke commits batao
radar me kitne match aaye
ek page ka portfolio banao
resume update karo
mera resume kaisa hai
Rahul ko mail bhejo
Rahul ko call karo
Rahul ka number kya hai
kal subah 8 baje uthana
10 minute ka timer lagao
paani peene ki yaad dilana
reliance ka chart dikhao
nifty kaisa hai
paper me 5 TCS kharido
kaam 1 ka proposal likho
kaam 2 kholo
koi naya kaam mila
agent banao jo roz news padhe
search karo best laptop 2026
movie suggest karo
Inception movie kaisi hai
cricket ka score batao
India match jeeta kya
note lo
notes banao RAG pe
diary kya hai
aaj date kya hai
kitne baje hai
main kaun hu
tum kaisi ho
aaj bahut thak gaya hu
mujhe neend aa rahi hai
mera mood kharab hai
aaj kuch khaas nahi hua
tumhari awaaz acchi hai
ye kaam kal karenge
isko delete kar do
file bheja kya
Vercel pe deploy ho gaya kya
aaj ki news sunao
Vettly me lesson sunao
interview ka sawaal pucho
muted reply bhej diya kya
wifi kyun nahi chal raha
Zoho ka interview kaise crack karu
apply kaise karte hai"""


@pytest.fixture
def say(tmp_path, monkeypatch):
    monkeypatch.setattr(daylog, "_sync_soon", lambda data: None)

    def go(text, now=NOW):
        return daylog.handle(text, tmp_path, None, now)

    go.data = tmp_path
    return go


def _kept(data, a=TODAY - datetime.timedelta(9), b=TODAY):
    return daylog.rows(data, a, b)


def test_what_he_says_lands_on_the_right_page(tmp_path, monkeypatch):
    """136 lines, half of them written after the patterns were done (first try: 62 of those 68)."""
    monkeypatch.setattr(daylog, "_sync_soon", lambda data: None)
    wrong = []
    for n, line in enumerate(SAID.splitlines()):
        text, want = line.split("|")
        data = tmp_path / str(n)
        data.mkdir()
        daylog.handle(text, data, None, NOW)
        got = "+".join(f"{x['kind']}:{x['text']}" for x in _kept(data))
        if got != want:
            wrong.append((text, want, got))
    assert not wrong


def test_questions_and_requests_are_left_alone(say):
    assert [t for t in NOT_HIS_DAY.splitlines() if say(t)] == [] and _kept(say.data) == []


def test_a_sentence_with_several_things(say):
    assert say("aaj gym gaya, 5 km bhaga aur Razorpay me apply kiya") == "Diary: gym; 5 km running; Razorpay, apply. Likh liya."
    assert say("Zoho, Swiggy aur Zepto me apply kiya") == "Diary: Zoho, apply; Swiggy, apply; Zepto, apply. Likh liya, 7 din me 4 jagah apply."
    assert say("aaj seekha ki list aur tuple me kya farak hai") == "Diary: seekha: list aur tuple me kya farak hai. Likh liya."
    assert say("aaj gym gaya aur usse poocho") is None  # one part unread: nothing is kept rather than half of it


def test_numbers_add_up(say):
    say("30 minute coding ki", NOW - datetime.timedelta(2))
    assert say("2 ghante coding ki") == "Diary: 2 ghante coding (7 din me 2.5 ghante). Likh liya."
    say("kal gym gaya")
    assert _kept(say.data)[1]["day"] == "2026-12-22" and say("gym 45").startswith("Diary: 45 minute gym (7 din me 1 baar, 45 minute)")
    assert say("is mahine kitne ghante coding ki") == "Diary: Is mahine coding 2.5 ghante."
    assert say("is hafte kitni baar gym gaya").startswith("Diary: 7 din me gym") and "ek baar bhi nahi" in say("is hafte kitni baar yoga kiya")
    say("weight 72")
    assert say("weight 71") == "Diary: 71 kilo weight. Likh liya."


def test_he_gets_his_day_back(say):
    assert "kuch likha nahi" in say("aaj maine kya kiya")
    for text in ("gym gaya", "Razorpay me backend role ke liye apply kiya", "aaj seekha ki RAG kya hota hai", "Rahul se mila", "diary me likho aaj ka din accha tha"):
        say(text)
    assert say("aaj maine kya kiya") == "Diary: Aaj. Seekha: RAG kya hota hai. gym. Apply: Razorpay. Mile: Rahul. Diary: aaj ka din accha tha."
    assert say("is hafte kya seekha") == "Diary: 7 din me. Seekha: RAG kya hota hai."
    assert say("Razorpay me kab apply kiya tha") == "Diary: Razorpay, 23 dec, apply." and say("Google me kab apply kiya tha") is None
    assert say("diary me RAG dhoondho") == "Diary: 23 dec: RAG kya hota hai." and "nahi mila" in say("diary me Kafka dhoondho")
    assert say("diary me se aakhri hatao") == "Diary: hata diya: aaj ka din accha tha." and "Diary: Aaj" in say("aaj ka recap")
    assert "accha tha" not in say("aaj maine kya kiya")


def test_a_call_counts_only_from_a_company_he_applied_to(say):
    assert say("Amit ka call aaya") is None
    say("Razorpay me apply kiya")
    assert say("Razorpay ka call aaya") == "Diary: Razorpay, jawab aaya. Likh liya."


def test_after_midnight_it_is_still_the_same_day(say):
    say("gym gaya", datetime.datetime(2026, 12, 24, 2))
    assert [x["day"] for x in _kept(say.data)] == ["2026-12-23"]


def test_commits_of_the_day(tmp_path):
    def git(*a, **env):
        subprocess.run(["git", "-C", str(tmp_path / "radar"), "-c", "user.name=x", "-c", "user.email=x@example.com", "-c", "commit.gpgsign=false", *a],
                       check=True, capture_output=True, env={**__import__("os").environ, **env})

    (tmp_path / "radar").mkdir()
    (tmp_path / "notes").mkdir()
    git("init", "-q")
    for at in ("2026-12-22T12:00:00", "2026-12-23T12:00:00", "2026-12-24T01:00:00"):
        git("commit", "-q", "--allow-empty", "-m", "x", GIT_AUTHOR_DATE=at, GIT_COMMITTER_DATE=at)
    assert daylog.commits(tmp_path, TODAY, TODAY) == {"radar": 2}  # one of them after midnight
    assert daylog.recap(tmp_path, tmp_path, TODAY, TODAY) == "Aaj. 2 commit: radar 2."


def test_shiori_gets_each_line_once(say, monkeypatch, tmp_path):
    sent, up = [], [False]

    def put(tbl, row, deleted=False):
        if not up[0]:
            raise RuntimeError("503")
        sent.append((tbl, row["kind"], row["text"], row.get("tracker"), row.get("value"), row["day"], deleted))

    monkeypatch.setattr(links, "SESSION", tmp_path / "session.json")
    monkeypatch.setattr(links, "shiori_put", put)
    monkeypatch.setattr(links, "shiori_rows", lambda **k: [{"data": {"id": "t1", "name": "Gym"}}])
    say("gym gaya")
    assert daylog.sync(say.data) == 0  # not signed in there: it waits here
    links.SESSION.write_text("{}")
    with pytest.raises(RuntimeError):
        daylog.sync(say.data)
    up[0] = True
    say("5 km bhaga")  # he has no tracker of that name
    assert daylog.sync(say.data) == 2 and daylog.sync(say.data) == 0
    assert sent == [("entries", "track", "gym", "t1", 1.0, "2026-12-23", False), ("entries", "note", "5 km running", None, None, "2026-12-23", False)]
    say("diary me se aakhri hatao")
    assert daylog.sync(say.data) == 1 and sent[-1][2:] == ("5 km running", None, None, "2026-12-23", True) and len(_kept(say.data)) == 1


def test_a_row_is_written_over_in_shiori(monkeypatch):
    calls = []
    monkeypatch.setattr(links, "shiori_token", lambda: "t")
    monkeypatch.setattr(links, "shiori", lambda path, **k: calls.append((path, k)))
    links.shiori_put("entries", {"id": "1", "text": "x"})
    links.shiori_put("entries", {"id": "1", "text": "x"}, deleted=True)
    assert all(k["params"] == {"on_conflict": "user_id,tbl,id"} and k["headers"] == {"Authorization": "Bearer t", "Prefer": "resolution=merge-duplicates"} for _, k in calls)
    assert [(k["json"]["data"], k["json"]["deleted"]) for _, k in calls] == [({"id": "1", "text": "x"}, False), (None, True)]


def test_nothing_leaves_the_laptop(say):
    reply = say("diary me likho aaj ka din accha tha")
    assert reply.startswith("Diary: ") and "\n" not in reply and speak.PRIVATE.search(reply).start() == 0
    assert redact(f"x\n{reply}\ny") == "x\n[hidden:diary]\ny"
    assert life.private("gym gaya") == life.private("aaj maine kya kiya") == "Diary:" and life.private("aaj 500 kharch kiya") == "Hisaab:" and life.private("mausam kaisa hai") is None
    for text in ("Razorpay me kab apply kiya tha", "is mahine kitni baar gym gaya", "Rahul se kab mila tha", "Razorpay ka call aaya", "diary me RAG dhoondho"):
        assert life.private(text) == "Diary:", text
    assert not [t for t in NOT_HIS_DAY.splitlines() if (life.private(t) or "") == "Diary:"]
    assert daylog.told("diary me likho subah 6 baje alarm se utha") and daylog.told("aaj subah 6 baje alarm se utha")
    assert not daylog.told("note karo aur kal 5 baje yaad dilana ki call karna hai") and not daylog.told("subah 6 baje ka alarm lagao")


def test_the_evening_recap(say, monkeypatch):
    said, ctx = [], lambda now: chores.Ctx(say.data, say.data / "none", {}, now)
    evening, locked = datetime.datetime(2026, 12, 23, 21, 45), [False]
    monkeypatch.setattr("voice.locked", lambda: locked[0])
    monkeypatch.setattr(links, "SESSION", say.data / "session.json")
    assert chores.check_day(ctx(evening), said.append) == ("Aaj 0 baatein likhi", False) and said == []  # he doesn't use it: no nagging
    say("Razorpay me apply kiya")
    phone, alert = chores.check_day(ctx(evening), said.append)
    assert not alert and "Razorpay" not in phone and said == ["Diary: Aaj. Apply: Razorpay."]
    phone, alert = chores.check_day(ctx(evening + datetime.timedelta(1)), said.append)
    assert alert and "Razorpay" not in phone and said[1].startswith("Diary: aaj ka kuch likha nahi")
    chores.check_day(ctx(evening + datetime.timedelta(hours=2)), said.append)
    locked[0] = True
    chores.check_day(ctx(evening), said.append)
    assert len(said) == 2  # not in the quiet hours, and not from a locked laptop


def test_a_long_entry_is_whole(say):
    long = "aaj ka din " + "bahut " * 30 + "accha tha"
    say(f"diary me likho {long}")
    [x] = _kept(say.data)
    assert len(x["text"]) <= 90 and x["detail"] == long and json.dumps(x)
