"""His money: what is booked, what is left alone, the sums, and that none of it leaves the laptop."""
import datetime
import pathlib
import socket
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import chores  # noqa: E402
import money  # noqa: E402
import notify  # noqa: E402
import speak  # noqa: E402
from guard import rules  # noqa: E402
from redact import redact  # noqa: E402

NOW = datetime.datetime(2026, 12, 23, 21, 0)
TODAY = NOW.date()


@pytest.fixture
def say(tmp_path, monkeypatch):
    """One book. Each sentence comes a second after the one before; none may open a connection."""
    monkeypatch.setattr(socket, "socket", lambda *a, **k: pytest.fail("money must not use the network"))
    t = [NOW]

    def go(text, now=None):
        t[0] = now or t[0] + datetime.timedelta(seconds=1)
        return money.handle(text, tmp_path, t[0])

    go.data = tmp_path
    return go


@pytest.mark.parametrize("text, do, rupees, more", [
    ("aaj 500 kharch kiya khane pe", "spend", 500, {"category": "khana"}),
    ("petrol me 800 lage", "spend", 800, {"category": "aana jaana", "what": "petrol"}),
    ("50 ki chai pi", "spend", 50, {"category": "khana"}),
    ("₹1,200 ke kapde liye", "spend", 1200, {"category": "shopping"}),
    ("Rs 450 dawai pe lage", "spend", 450, {"category": "sehat"}),
    ("chai 20", "spend", 20, {}),
    ("do hazaar paanch sau kharch kiye shopping pe", "spend", 2500, {}),
    ("sadhe teen hazaar ke joote liye", "spend", 3500, {}),
    ("paune do sau rupaye auto me gaye", "spend", 175, {}),
    ("do chai 40 ki pi", "spend", 40, {}),
    ("raat ko 11 baje 300 ka khana khaya", "spend", 300, {"what": "khana"}),
    ("kal 300 kharch kiye chai pe", "spend", 300, {"day": "2026-12-22"}),
    ("आज पेट्रोल में पाँच सौ रुपये लगे", "spend", 500, {"category": "aana jaana", "what": "petrol"}),
    ("Sonu ko 200 diye", "spend", 200, {"who": "Sonu"}),
    ("salary aayi 45000", "income", 45000, {}),
    ("papa ne 2000 diye", "income", 2000, {"who": "Papa"}),
    ("Rahul se 5000 udhaar liya", "debt", 5000, {"side": "borrowed", "who": "Rahul"}),
    ("राहुल से पाँच हज़ार उधार लिए", "debt", 5000, {"side": "borrowed", "who": "Rahul"}),
    ("Amit ko 1000 udhaar diya", "debt", 1000, {"side": "lent", "who": "Amit"}),
    ("Amit se 500 lene hain", "debt", 500, {"side": "lent"}),
    ("kal Rahul ko 500 dene hain", "debt", 500, {"side": "borrowed", "due": "2026-12-24", "day": "2026-12-23"}),
    ("HDFC ka 80000 ka loan hai 14 percent pe, EMI 4500", "debt", 80000, {"who": "HDFC", "rate": 14, "emi": 450000}),
    ("sava lakh ka loan liya ICICI se 11 percent pe", "debt", 125000, {"who": "ICICI", "rate": 11}),
    ("HDFC ke karz pe 15 percent byaaj hai", "terms", 0, {"rate": 15}),
    ("Rahul ko 2000 wapas kiya", "pay", 2000, {"side": "borrowed", "who": "Rahul"}),
    ("अमित ने 500 वापस किए", "pay", 500, {"side": "lent", "who": "Amit"}),
    ("HDFC ki EMI 4500 bhari", "pay", 4500, {"who": "HDFC"}),
    ("aaj movie dekhi 500 kharch hue", "spend", 500, {}),
    ("मूवी देखी 500 रुपये लगे", "spend", 500, {}),
    ("500 ki movie dekhi", "spend", 500, {}),
    ("300 rupaye ki film dekhi", "spend", 300, {}),
    ("Rahul ko 5000 bhej diye", "spend", 5000, {"who": "Rahul", "category": "logon ko"}),
    ("Rahul ko 5000 transfer kar diye", "spend", 5000, {"what": "Rahul"}),
    ("राहुल को 5000 दे दिए", "spend", 5000, {"who": "Rahul"}),
    ("kiraya 12000 diya", "spend", 12000, {"category": "kiraya"}),
    ("बिजली का बिल 1200 भर दिया", "spend", 1200, {"category": "bill"}),
    ("Netflix ka 199 kat gaya", "spend", 199, {"category": "subscription"}),
    ("SIP me 2000 dale", "spend", 2000, {"category": "bachat"}),
    ("Amit ne 500 diye", "income", 500, {"who": "Amit"}),
    ("papa ko 10000 bhejne hain", "debt", 10000, {"side": "borrowed", "who": "Papa"}),
    ("Rahul se 5000 borrow kiye", "debt", 5000, {"side": "borrowed", "who": "Rahul"}),
    ("Rahul pe 5000 baaki hai", "debt", 5000, {"side": "lent", "who": "Rahul"}),
    ("credit card ka 8500 baaki hai", "debt", 8500, {"side": "borrowed", "who": "Credit Card"}),
    ("Rahul ke 5000 baaki hain", "which", 5000, {}),
    ("5 january ko subah 10 baje yaad dilana Rahul ko 5000 dene hain", "debt", 5000, {"who": "Rahul", "due": "2027-01-05"}),
    ("5 lakh ka loan lena chahiye kya", "unclear", None, {}),
    ("Rahul se 5000 udhaar lena hai", "unclear", None, {}),
    ("freelance se 200 dollar mile", "foreign", None, {}),
])
def test_what_he_says_is_booked(text, do, rupees, more):
    x = money.read(text, TODAY)
    assert x["do"] == do and (rupees is None or x["paise"] == rupees * 100)
    assert {k: x[k] for k in more} == more


@pytest.mark.parametrize("text", """500 rupaye me accha mouse batao
UPI se 500 bhejo Rahul ko
Rahul ko 500 de do
API ne 500 error diya
is project me 500 error aaya hai, theek karo
5000 token kharch hue
timeout me 500 laga diya
Pay a refundable security deposit of Rs 2500 before joining
Kindly pay registration fee Rs 999
AI agent for our clinic: 250 se 750 dollar, 3 bid, 1 ghante purana
petrol 105 ka ho gaya
server ko 500 dena hai
5 task baaki hain
battery kitni baaki hai
10 roti khayi
500 ml doodh piya
Rahul ko 3 file bheji
5 jobs me apply kiya
aaj 2 ghante padha
2 interview diye
iPhone 15 liya
bus 45 me aayegi
mera budget 500 rupaye hai
product ka price 500 rupaye hai
github account me 45 repo hain
client se paise lene ka message likho
client ko 15000 ka quotation diya
loan app banao 5 page ka
100 rupaye ka note kaisa dikhta hai
Amazon se 500 ka mouse lena hai
paper me 10 reliance kharido
reliance ka price kya hai
loan kya hota hai
paise kaise kamau
Claude pe kitna kharch hua
shiori me likho 500 petrol
claude se poocho 5 lakh ka loan lena chahiye kya""".splitlines())
def test_other_talk_goes_on_to_claude(text, say):
    assert say(text) is None


@pytest.mark.parametrize("text", ["meri salary 45000 hai", "mera CTC 12 lakh hai", "bank me 23000 bache hain", "bijli ka bill 1450 rupaye aaya", "mujhe 2 lakh chukane hain",
                                  "har mahine 1 tarikh ko 9 baje rent 12000 yaad dilana", "borrowed 5000 from Rahul", "Rahul ko paise dene hain", "Amit ne paise wapas kiye kya"])
def test_what_is_not_understood_stays_here_too(text, say):
    assert say(text).startswith("Hisaab: ")


def test_a_reminder_about_money_is_known(say):
    for text in ("Rahul ko 5000 bhejna hai", "Rahul ko paise dene hain", "credit card ka bill 8500 bharna hai", "makaan malik ko 12000", "gym ki fees 1500 deni hai", "Rahul ka 5k dena hai",
                 "Rahul ka hisaab karna hai", "SIP ke 2000 dalne hain"):
        assert money.about(text), text
    for text in ("paani peena hai", "client ko call karna hai", "DSA ke 5 question", "room 305 me interview hai", "flight 6E 2341 ka web check-in", "2 ghante ka exam hai", "maa ko phone"):
        assert not money.about(text), text


def test_a_pasted_list_is_read_line_by_line(say):
    assert "6,300" in say("\n".join(["petrol 500", "chai 20", "kiraya 5780"])) and say("x " * 300 + "5000 rupaye kharch kiye") is None
    assert say("Rahul ka kitna baaki hai") is None and say("Rahul se 700 udhaar liya") and "700" in say("Rahul ka kitna baaki hai")


def test_a_number_from_a_server_is_no_income(say):
    assert say("server se 500 aaya") is None and say("backend ne 500 diya") is None
    say("Amit ko 700 udhaar diya")
    assert "Baaki 200 rupaye" in say("Amit ne 500 diye")


def test_debts_by_name(say):
    say("Rahul se 5000 udhaar liya")
    assert "Kul dena 7,000 rupaye" in say("राहुल से 2000 उधार लिए")  # one person in two scripts
    say("Sumit se 1000 udhaar liya")
    assert "Amit ka khula karz likha nahi hai" in say("Amit ko 500 wapas kiya")  # Amit is not Sumit
    assert "Baaki 1,000 rupaye" in say("Rahul ko 6000 diye")  # both loans, the older one first
    assert "2,000 rupaye zyada gaya" in say("Rahul ko 3000 wapas kiya")
    assert "Ye khatam" in say("Sumit ka udhaar chuka diya")  # no sum: all of it
    say("Rahul Sharma se 100 udhaar liya")
    say("Rahul Verma se 200 udhaar liya")
    assert "Rahul Sharma ya Rahul Verma" in say("Rahul ko 50 wapas kiya")
    assert "Baaki 150 rupaye" in say("Rahul Verma ko 50 wapas kiya")
    assert say("Rahul Verma ka udhaar kitna hai").count("Rahul") == 1


def test_emi_moves_to_the_next_month(say):
    say("HDFC ka 80000 ka loan hai 14 percent pe, EMI 4500 har mahine 5 tarikh ko")
    assert "5 jan tak" in say("kitna karz baaki hai")
    assert "4,500 rupaye chukaye" in say("HDFC ki EMI bhar di")  # it knows how much
    assert "5 feb tak" in say("kitna karz baaki hai")


def test_the_last_sentence_can_be_taken_back(say):
    say("salary aayi 45000")
    assert "Aaj kul 620 rupaye" in say("petrol 500, chai 20 aur 100 auto me")
    assert say("petrol 500 aur kuch 300 aur 20").endswith("100 ka auto.")  # one part unclear: nothing is written
    assert say("petrol 500 bhara aur 2 ghante coding ki").count("rupaye") == 2 and "petrol" in say("hisaab me se aakhri hatao")
    assert "petrol" in say("hisaab me se aakhri hatao") and "zyada" not in say("aaj ka hisaab")
    say("Rahul se 5000 udhaar liya")
    say("hisaab me se aakhri hatao")
    assert "Koi karz likha nahi" in say("kitna karz baaki hai")
    assert "45,000" in say("aakhri kharcha hatao") and "kuch nahi hai" in say("aakhri kharcha hatao")


def test_questions(say):
    say("khane pe 900 kharch kiye", datetime.datetime(2026, 11, 10, 12))
    say("khane pe 5000 kharch kiye", datetime.datetime(2026, 11, 28, 12))
    say("aaj 1200 kharch kiye khane pe", NOW)
    say("300 rupaye auto me gaye", datetime.datetime(2026, 12, 24, 2))  # still his 23rd: the day ends at four
    assert "Aaj 1,500 rupaye kharch" in say("aaj kitna kharch hua", NOW)
    month = say("is mahine ka hisaab", NOW)
    assert "Pichhle mahine is tarikh tak 900 rupaye tha" in month and "khana 1,200 rupaye" in month
    assert "khana pe 1,200 rupaye, kul 1,500" in say("is mahine khane pe kitna kharch hua", NOW)
    assert "5,900" in say("november me kitna kharch hua", NOW) and "5,900" in say("pichhle mahine kitna kharch hua", NOW)


def test_interest_and_the_way_out():
    loan = {"id": 1, "paise": 100_000_00, "day": "2025-12-23", "rate": 12, "who": "A", "emi": None, "due": None}
    assert money.left(loan, [], TODAY) == 112_000_00
    assert money.left(loan, [{"debt": 1, "day": "2025-12-23", "paise": 100_000_00}], TODAY) == 0
    # 80,000 at 14 percent with 4,500 a month: the usual loan formula gives 20.04 months
    assert money.plan([{"who": "A", "left": 80_000_00, "rate": 14, "emi": 4500_00}], 4500_00, lambda d: 0)[0] == 21
    two = [{"who": "big", "left": 50_000_00, "rate": 24, "emi": None}, {"who": "small", "left": 10_000_00, "rate": 6, "emi": None}]
    dear, small = money.plan(two, 5000_00, lambda d: -d["rate"]), money.plan(two, 5000_00, lambda d: d["left"])
    assert dear[1] < small[1] and dear[2] == ["big", "small"] and small[2] == ["small", "big"]
    assert two[0]["left"] == 50_000_00  # a plan changes nothing
    assert money.plan([{"who": "A", "left": 100_000_00, "rate": 36, "emi": None}], 2000_00, lambda d: 0) is None


def test_the_way_out_in_words(say):
    assert "Koi karz likha nahi" in say("karz kaise chukau")
    say("HDFC ka 50000 ka loan hai 24 percent pe, EMI 2000")
    say("Rahul se 5000 udhaar liya")
    text = say("karz kaise chukau, mahine ke 5000 de sakta hu")
    assert "(HDFC, Rahul)" in text and "(Rahul, HDFC)" in text and "Rahul ka byaaj nahi pata" in text
    assert "nahi chalega" in say("karz kaise chukau, mahine ke 1000 de sakta hu")


def test_nothing_leaves_the_laptop(say, monkeypatch):
    reply = say("Rahul se 5000 udhaar liya")
    assert reply.startswith("Hisaab: ") and "\n" not in reply
    assert speak.PRIVATE.search(reply).start() == 0  # only the laptop's own voice reads it
    assert redact(f"x\n{reply}\ny") == "x\n[hidden:money]\ny"  # logs, phone, Claude's tools
    sent = []
    monkeypatch.setattr(notify.config, "secret", lambda name: "x")
    notify.send(f"Yaad dila rahi hoon: {reply}", post=lambda url, json, timeout: sent.append(json["text"]) or type("R", (), {"status_code": 200}))
    assert sent == ["Yaad dila rahi hoon: [hidden:money]"]
    for ti in ({"file_path": r"C:\Users\DELL\project\ben10\shani\data\hisaab.db"}, {"command": "sqlite3 ben10/shani/data/hisaab.db .dump"},
               {"command": "cp ben10/shani/data/* /tmp"}, {"command": 'python -c "import money; print(money.due())"'}, {"path": "shani/data/hisaab.db", "pattern": "."}):
        assert rules.classify("Bash" if "command" in ti else "Read", ti).level == rules.NEVER, ti
    assert rules.classify("Read", {"file_path": "ben10/shani/money.py"}).level == rules.GREEN  # the code is no secret


def test_a_date_is_told_only_here(say, monkeypatch):
    monkeypatch.setattr("voice.locked", lambda: False)
    said, ctx = [], lambda day, hour=10: chores.Ctx(say.data, say.data, {}, datetime.datetime(2026, 12, day, hour))
    assert chores.check_dues(ctx(23), said.append) == ("Aaj kal me koi tareekh nahi", False)
    say("kal Rahul ko 500 dene hain")
    phone, alert = chores.check_dues(ctx(23), said.append)
    assert alert and "Rahul" not in phone and "500" not in phone and said == ["Hisaab: Rahul ko 500 rupaye dene hain, kal."]
    chores.check_dues(ctx(23, 23), said.append)
    assert len(said) == 1  # not at night
    assert [chores.check_dues(ctx(d), said.append)[1] for d in (24, 25, 30, 31)] == [True, False, False, True]  # the day itself, then once a week
    say("Rahul ka udhaar chuka diya")
    assert not chores.check_dues(ctx(24), said.append)[1]
