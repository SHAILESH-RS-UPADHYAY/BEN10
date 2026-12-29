"""Hindi script in, the Roman words Shani's fast commands are written in: "यूट्यूब खोलो" -> "youtube kholo".

Chrome writes what he says in Hindi script, and system.py, the brief, reminders and agents match Roman words. This is
only for matching: the brain always gets his own words. One word in, one word out, so own() can hand a part of the
sentence back exactly as he said it ("youtube pe अरिजीत सिंह के गाने chalao").

The words are what Chrome's hi-IN recognition really wrote for spoken commands (23 Dec 2026), plus common spellings, a few
of them Roman ("gaane" is the same word as "gaana"). "ai" and "rss" stand here so that they aren't read as "aayi" and "rs".
"""
import re
import unicodedata

_LINES = """
kholo खोलो खोल खोलिए खोलना खोलकर
open ओपन ओपेन
chalao चलाओ चला चलाना चलाइए chala chalana
start स्टार्ट
restart रीस्टार्ट रिस्टार्ट
use यूज़ यूज
chalo चलो
khud खुद ख़ुद
dobara दोबारा दुबारा
window विंडो
login लॉगिन लॉगइन
connect कनेक्ट
launch लॉन्च
dikhao दिखाओ दिखा दिखाना
dikhaya दिखाया दिखाई दिखाए dikhayi dikhaye
jao जाओ
bajao बजाओ बजा
lagao लगाओ लगा लगाना लगवाओ
karo करो कर करना कीजिए कीजिये करें
do दो
lo लो ले
ho हो
tum तुम
main मैं
hoon हूं हूँ
bol बोल
sakti सकती
sakta सकता
apna अपना
apni अपनी
apne अपने
roz रोज रोज़
is इस
sab सब
minimize मिनिमाइज मिनिमाइज़
dsa डीएसए
band बंद बन्द
chalu चालू शुरू
roko रोको रोक
ruko रुको रुकिए
ruk रुक
ja जा
chup चुप
bas बस
stop स्टॉप
badhao बढ़ाओ बढ़ा बढ़ाना
cancel कैंसिल
hatao हटाओ हटा
kam कम
kaam काम
ghatao घटाओ घटा
tez तेज़ तेज
dheere धीरे धीमी धीमा
zyada ज़्यादा ज्यादा
full फुल
wapas वापस
mute म्यूट
unmute अनम्यूट
volume वॉल्यूम वाल्यूम वोल्यूम
awaaz आवाज़ आवाज awaz aawaaz
sound साउंड
brightness ब्राइटनेस
percent परसेंट प्रतिशत पर्सेंट
gaana गाना गाने गानों गीत सॉन्ग सॉन्ग्स gaane gana gane
music म्यूज़िक म्यूजिक
agla अगला अगली नेक्स्ट
pichhla पिछला पिछली
pause पॉज़ पॉज
play प्ले
lock लॉक
screen स्क्रीन
laptop लैपटॉप
screenshot स्क्रीनशॉट
settings सेटिंग्स सेटिंग
wifi वाईफाई
internet इंटरनेट
network नेटवर्क
bluetooth ब्लूटूथ
display डिस्प्ले
battery बैटरी
update अपडेट
storage स्टोरेज
notification नोटिफिकेशन नोटिफिकेशंस
hotspot हॉटस्पॉट
keyboard कीबोर्ड
mouse माउस
wallpaper वॉलपेपर
chrome क्रोम
edge एज
terminal टर्मिनल
notepad नोटपैड
file फाइल फ़ाइल
files फाइल्स फाइलें
explorer एक्सप्लोरर
downloads डाउनलोड्स डाउनलोड
documents डॉक्यूमेंट्स डॉक्यूमेंट
desktop डेस्कटॉप
folder फोल्डर
projects प्रोजेक्ट्स प्रोजेक्ट
calculator कैलकुलेटर कैल्कुलेटर
task टास्क
manager मैनेजर
vs वीएस
code कोड
camera कैमरा
control कंट्रोल
panel पैनल
docker डॉकर
telegram टेलीग्राम
discord डिस्कॉर्ड
word वर्ड
excel एक्सेल
powerpoint पावरपॉइंट पावरप्वाइंट
teams टीम्स
paint पेंट
photos फोटोज़ फोटोज फोटो
store स्टोर
youtube यूट्यूब यूटूब
instagram इंस्टाग्राम इन्स्टाग्राम इंस्टा
linkedin लिंक्डइन लिंकडइन लिंकडिन लिंक्डिन
gmail जीमेल
mail मेल
github गिटहब गिठूब
claude क्लाउड क्लॉड
chatgpt चैटजीपीटी
calendar कैलेंडर
google गूगल
netflix नेटफ्लिक्स
amazon अमेज़न अमेजन अमेज़ॉन
flipkart फ्लिपकार्ट
facebook फेसबुक
twitter ट्विटर
whatsapp व्हाट्सएप व्हाट्सऐप वॉट्सऐप वाट्सएप
maps मैप्स मैप
drive ड्राइव
radar रडार राडार रेडार
shiori शिओरी शियोरी shori
diary डायरी
offline ऑफलाइन
vettly वेटली
portfolio पोर्टफोलियो
website वेबसाइट
site साइट
sites साइट्स साइटें साइटों
haal हाल
nazar नज़र नजर
nigrani निगरानी
rakho रखो
rakhna रखना
chal चल
search सर्च
dhoondho ढूंढो ढूँढो खोजो
brief ब्रीफ ब्रीफिंग
sunao सुनाओ सुना सुनाइए
batao बताओ बता बताना बताइए
padho पढ़ो पढ़
subah सुबह
dopahar दोपहर
shaam शाम
raat रात
morning मॉर्निंग
aaj आज
kal कल
parso परसों परसो
abhi अभी
sujhaav सुझाव सुझाओ
number नंबर
agent एजेंट
job जॉब जॉब्स
jobs नौकरी नौकरियां
hunt हंट
research रिसर्च
market मार्केट
nifty निफ्टी निफ़्टी
library लाइब्रेरी
shelf शेल्फ
list लिस्ट
random रैंडम
save सेव
saved सेव्ड
reels रील्स
reel रील
hacks हैक्स
hack हैक
tips टिप्स
hustle हसल
side साइड
link लिंक
export एक्सपोर्ट
mangau मंगाऊं मंगाऊ मंगवाऊं
mangwao मंगवाओ मंगाओ
cheezein चीजें चीज़ें
cheez चीज चीज़
folders फोल्डर्स
collections कलेक्शंस कलेक्शन्स
collection कलेक्शन
links लिंक्स
posts पोस्ट्स
videos वीडियोज वीडियोज़
bookmarks बुकमार्क्स
bookmark बुकमार्क
lau लाऊं लाऊ
wali वाली
wale वाले
wala वाला
mausam मौसम
weather वेदर
khabar खबर ख़बर
khabrein खबरें ख़बरें
news न्यूज़ न्यूज
headlines हेडलाइंस हेडलाइन्स
samachar समाचार
thand ठंड ठंडी
garmi गर्मी
taapmaan तापमान
bahar बाहर
setup सेटअप
step स्टेप
kadam कदम
aage आगे
sensex सेंसेक्स सेन्सेक्स
share शेयर
stock स्टॉक
bazaar बाज़ार बाजार
bhav भाव
daam दाम
price प्राइस
paper पेपर
scan स्कैन
daily डेली
review रिव्यू
care केयर
time टाइम समय
date डेट
tarikh तारीख tareekh taarikh
din दिन
baje बजे
baj बज
kitne कितने कितनी कितना kitni kitna
kya क्या
kaun कौन
kaunsa कौनसा
hua हुआ हुए हुई हुईं hui hue
hai है हैं
raha रहा रहे रही
yaad याद
dilana दिलाना दिलाओ दिलाइए dilaana dilao
dila दिला
dena देना देनी deni
minute मिनट मिनिट मिनटों
second सेकंड सेकेंड
ghante घंटे घंटा घण्टे घंटों
baad बाद
alarm अलार्म
timer टाइमर
reminder रिमाइंडर
set सेट
aadhe आधे आधा
dedh डेढ़
dhai ढाई
sadhe साढ़े
sava सवा
paune पौने
ek एक
teen तीन
char चार
paanch पाँच पांच
chhe छह छः छे
saat सात
aath आठ
nau नौ
das दस
gyarah ग्यारह
barah बारह
pandrah पंद्रह पन्द्रह
bees बीस
tees तीस
chalis चालीस
pachas पचास
pachees पच्चीस पचीस pachchis
paintalis पैंतालीस पैंतालिस
saath साठ
sattar सत्तर
assi अस्सी
nabbe नब्बे
sau सौ
apply अप्लाई अप्लाइ
interview इंटरव्यू
aaye आए आये आया आयी आई aaya aayi
call कॉल कॉल्स
pe पे पर पै
me में मे
ka का
ki की कि
ke के
ko को
se से
mera मेरा मेरी मेरे
mujhe मुझे मुझको
shani शनि शनी शानी
hey हे हाय
zara ज़रा जरा
please प्लीज़ प्लीज
chai चाय
sunna सुनना
mic माइक माइक्रोफोन
profile प्रोफाइल
founder फाउंडर
founders फाउंडर्स
connection कनेक्शन
connections कनेक्शंस कनेक्शन्स
draft ड्राफ्ट
drafts ड्राफ्ट्स
copy कॉपी
hunter हंटर
post पोस्ट
feed फीड
story स्टोरी
idea आइडिया
check चेक
proposal प्रपोजल
referral रेफरल रेफ़रल
refer रेफर
plan प्लान
learn लर्न
skill स्किल स्किल्स skills
scroll स्क्रोल स्क्रॉल
reply रिप्लाई रिप्लाय
comment कमेंट कॉमेंट
likho लिखो लिख लिखना लिखिए likh
banao बनाओ बना बनाना बनाइए
seekhna सीखना सीखूं सीखूँ सीखें seekhu seekhun
kaisa कैसा कैसी कैसे
jodo जोड़ो जोड़ जोड़ना
client क्लाइंट क्लाइंट्स क्लाएंट clients
freelance फ्रीलांस फ्रीलान्स freelancing
contract कॉन्ट्रैक्ट कांट्रैक्ट
paid पेड
paisa पैसा पैसे पैसों paise
kamana कमाना कमाऊं कमाऊँ कमाने कमाएं kamau kamaun kamane
aas आस
paas पास
local लोकल
dukaan दुकान दुकानें dukan
business बिजनेस बिज़नेस
demo डेमो
koi कोई
kuch कुछ
naya नया नए नये नयी नई nayi naye
mila मिला मिले मिली mile mili
gaya गया गए गये गयी गई gaye gayi
liye लिए लिये
bhej भेज भेजो
bhejna भेजना भेजने bhejne
bheja भेजा भेजे भेजी bheje bheji
diya दिया दिये दिए दी diye di
jawab जवाब
bid बिड
nahi नहीं नही
chahiye चाहिए चाहिये
chhodo छोड़ो छोड़
maang मांग माँग mang
log लोग
sabse सबसे
pehla पहला पहले पहली pehle pehli
doosra दूसरा दूसरे दूसरी dusra dusre doosre
teesra तीसरा तीसरे तीसरी tisra teesre
chautha चौथा चौथे चौथी
paanchva पांचवा पाँचवा पांचवां
kharch खर्च खर्चा खर्चे खर्चें खरच kharcha kharche kharach
kahan कहाँ कहां kaha
kyun क्यों क्यूँ क्यूं kyu kyon
kab कब
karz कर्ज़ कर्ज कर्ज़ा कर्जा कर्जे karza karj karja qarz
udhaar उधार उधारी udhar udhari
loan लोन
emi ईएमआई इएमआई
kisht किस्त किश्त किस्तें किश्तें kist kisth
byaaj ब्याज byaz
rupaye रुपये रुपए रुपया रूपये रूपए रुपयों रुपयो rupay rupaya rupiya rupee rupees rs
hazaar हज़ार हजार hazar hajar hajaar thousand
lakh लाख lac
crore करोड़ karod
salary सैलरी तनख्वाह तनखा tankhwah
kiya किया किये किए kiye
liya लिया
chukaya चुकाया चुकाई चुकाए चुकाये चुका chukaye chukai chuka
lautane लौटाने लौटाना लौटानी lautana lautani
chukane चुकाने चुकाना चुकानी chukana chukani
lautaya लौटाया लौटाए लौटाये लौटा लौटाई lautaye lauta lota
khana खाना खाने khane
khaya खाया खायी खाई khayi khaye
piya पिया पिए पिये पी piye
kharida खरीदा खरीदे खरीदी kharide kharidi khareeda
bhara भरा भरे भरी bhare bhari
kamaya कमाया कमाए कमाये kamaye
laga लगे लगी lage lagi
kata कटा कटे कटी kate kati
dalwaya डलवाया डलाया dalaya dalwaye
karwaya करवाया कराया karaya
hisaab हिसाब hisab hisaab
baaki बाकी बाक़ी baki
bacha बचा बचे बची bache bachi
mahine महीने महीना mahina
hafte हफ्ते हफ़्ते हफ्ता हफ़्ता hafta
aakhri आखिरी आख़िरी आखरी aakhiri akhri
galat गलत ग़लत
maine मैंने मैने
ne ने
petrol पेट्रोल
kiraya किराया किराये kiraye
bijli बिजली
recharge रिचार्ज
dawai दवाई दवा दवाइयां dava dawa
kapde कपड़े kapda
sabzi सब्ज़ी सब्जी sabji
doodh दूध dudh
nashta नाश्ता
auto ऑटो
de दे
bhar भर
bharna भरना भरने भरनी bharne bharni
karne करने करनी karni
dala डाला डाले डाली dale dali
dalo डालो daalo
daal डाल
kat कट
transfer ट्रांसफर ट्रान्सफर
mangna मांगना माँगना मांगने माँगने mangne maangna maangne
bachaya बचाया bachaye
bachat बचत
bill बिल
tha था थे थी
account अकाउंट
bank बैंक
seekha सीखा सीखी सीखे seekhi seekhe sikha
padha पढ़ा पढ़ी पढ़े padhi padhe
padhai पढ़ाई
samjha समझा समझी समझे samjhi samjhe
dekha देखा देखी देखे dekhi dekhe
gym जिम
bhaga भागा भागी दौड़ा दौड़ी daura dauda bhagi
km किलोमीटर kilometer kilometre
yoga योग योगा
meditation मेडिटेशन ध्यान dhyaan dhyan
exercise एक्सरसाइज एक्सरसाइज़ व्यायाम कसरत kasrat workout वर्कआउट
running रनिंग
walk वॉक
cycling साइकिलिंग साइकिल cycle
swimming स्विमिंग
khela खेला खेली खेले kheli khele
cricket क्रिकेट
football फुटबॉल
badminton बैडमिंटन
soya सोया सोई सोए soyi soye
paani पानी pani
glass गिलास ग्लास gilas
litre लीटर liter
coding कोडिंग
practice प्रैक्टिस
course कोर्स
complete कंप्लीट कम्पलीट
khatam खत्म ख़त्म khatm
reject रिजेक्ट रिजेक्शन rejection rejected
offer ऑफर ऑफ़र
company कंपनी
baat बात बातें
mulaqat मुलाकात
movie मूवी फिल्म film
series सीरीज सीरीज़
note नोट
baare बारे
question क्वेश्चन सवाल sawaal sawal questions
pushup पुशअप pushups
push पुश
pull पुल
up अप
leetcode लीटकोड
page पेज pages
weight वजन वज़न vajan wajan
recap रीकैप रिकैप
jagah जगह
baar बार
role रोल
solve सॉल्व
video वीडियो
kilo किलो kg
banaya बनाया बनाई बनाए बनाये banayi banaye
likha लिखा लिखी लिखे likhi likhe
utha उठा उठी uthi
ghuma घूमा घूमे घूमी ghooma ghume
bitaya बिताया bitaye
journal जर्नल
neend नींद
poora पूरा पूरी पूरे pura puri
ai एआई
rss आरएसएस
dene देने
lene लेने
lena लेना लेनी leni
tak तक
january जनवरी
february फरवरी फ़रवरी
march मार्च
april अप्रैल
may मई
june जून
july जुलाई
august अगस्त
september सितंबर सितम्बर
october अक्टूबर अक्तूबर
november नवंबर नवम्बर
december दिसंबर दिसम्बर
zabardasti जबरदस्ती ज़बरदस्ती jabardasti
saamne सामने
lao लाओ
chhoti छोटी छोटा chhota choti chota
badi बड़ी बड़ा bada
neeche नीचे niche
upar ऊपर उपर
tab टैब
temp टेंप टेम्प
saaf साफ
sula सुला
recycle रीसायकल रिसाइकल रीसाइकल
bin बिन
khali खाली
dark डार्क
mode मोड
light लाइट
aur और
bolo बोलो
startup स्टार्टअप
apps ऐप्स एप्स
slow स्लो
haan हां हाँ
type टाइप
look लुक
badlo बदलो
phone फोन
maximize मैक्सिमाइज
close क्लोज
force फोर्स
shutdown शटडाउन
sleep स्लीप
refresh रिफ्रेश
paste पेस्ट
prompt प्रॉम्प्ट
orb ऑर्ब
sentinel सेंटिनल
reactor रिएक्टर
routine रूटीन
pilot पायलट
left लेफ्ट
right राइट
pichhe पीछे
computer कंप्यूटर कम्प्यूटर
system सिस्टम
status स्टेटस
health हेल्थ
kachra कचरा
junk जंक
delete डिलीट
ip आईपी
address एड्रेस
enter एंटर
escape एस्केप
undo अनडू
select सिलेक्ट
empty एम्प्टी
kill किल
alert अलर्ट
alerts अलर्ट्स
notification नोटिफिकेशन
notifications नोटिफिकेशंस नोटिफिकेशन्स
"""

NUMBERS = {"aadhe": .5, "ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4, "paanch": 5, "panch": 5, "chhe": 6, "saat": 7, "aath": 8,
           "nau": 9, "das": 10, "gyarah": 11, "barah": 12, "pandrah": 15, "bees": 20, "tees": 30, "chalis": 40, "pachas": 50,
           "pachees": 25, "paintalis": 45, "saath": 60, "sattar": 70, "assi": 80, "nabbe": 90, "sau": 100}


def _spelt(w: str) -> str:
    """One spelling for the many in Roman letters: aavaaz, awaz and awaaz; sunaav and sunao; chaay and chai."""
    w = re.sub("aav$", "ao", w).replace("ee", "i").replace("oo", "u").translate(str.maketrans("wy", "vi"))
    return re.sub(r"(.)\1+", r"\1", w)


def _key(w: str) -> str:
    """The same word however it is spelt: no nukta, no hyphen or joiners, one i and one u."""
    w = re.sub("[\u093c\u200c\u200d-]", "", unicodedata.normalize("NFD", w))
    return w.translate(str.maketrans("ॉँीूईऊ", "ांिुइउ"))


WORDS = {_key(w): line.split()[0] for line in _LINES.strip().splitlines() for w in line.split()}
ROMAN = {_spelt(w): line.split()[0] for line in reversed(_LINES.strip().splitlines()) for w in line.split() if w.isascii()}


def words(text: str) -> list[str]:
    """His words without the marks between them."""
    return re.sub(r"[?,।!;\"]+|[.](?=\s|$)", " ", text).split()


def roman(text: str) -> str:
    """Lower-case Roman words for matching, one for each of words(text)."""
    said = " ".join(WORDS.get(_key(w)) or ROMAN.get(_spelt(w), w) for w in words(text.lower()))
    return re.sub(r"\bkaro (?=(?:do|lo|sakt[aei])\b)", "kar ", re.sub(r"\blo (?=lo\b)", "le ", said))  # "कर दो" and "ले लो", the way he types them


def own(text: str, start: int, end: int) -> str:
    """The part roman(text)[start:end], in his own words."""
    r = roman(text)
    first = len(r[:start].split())
    return " ".join(words(text)[first:first + len(r[start:end].split())])
