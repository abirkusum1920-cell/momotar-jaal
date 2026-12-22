"""গল্প লেখা → যাচাই → ডুপ্লিকেট আটকানো → ৩ ভাষা → রেটিং। একটা গল্প = একটা দৃশ্য-তালিকা, ৩ ভাষার সংলাপ।"""
import difflib
import json
from datetime import datetime
from zoneinfo import ZoneInfo

from . import config, gemini
from .draw2d import kit, people

IST = ZoneInfo("Asia/Kolkata")
CRITERIA = ["originality", "emotion", "story", "characters", "cinematic", "engagement"]
MOODS = ["calm", "happy", "tense", "sad", "hopeful", "mystery"]
SFX = ["none", "rain", "wind", "thunder", "water", "birds", "night", "heartbeat", "bell"]


def now():
    return datetime.now(IST)


def all_stories():
    out = []
    for p in sorted(config.STORIES.glob("*.json")):
        try:
            out.append(json.loads(p.read_text(encoding="utf-8")))
        except ValueError:
            print(f"  [সতর্কতা] নষ্ট ফাইল: {p.name}")
    return out


def save(st):
    config.STORIES.mkdir(parents=True, exist_ok=True)
    tmp = config.STORIES / (st["id"] + ".tmp")
    tmp.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(config.STORIES / (st["id"] + ".json"))


def new_id(existing):
    day = now().strftime("%Y%m%d")
    n = 1
    while f"MJ-{day}-{n:02d}" in {s["id"] for s in existing}:
        n += 1
    return f"MJ-{day}-{n:02d}"


def is_duplicate(script, existing):
    a = script["synopsis_en"].lower()
    t = script["title"]["en"].lower()
    for s in existing:
        sc = s.get("script", {})
        if (difflib.SequenceMatcher(None, t, sc.get("title", {}).get("en", "").lower()).ratio() > 0.85
                or difflib.SequenceMatcher(None, a, sc.get("synopsis_en", "").lower(), autojunk=False).ratio() > 0.6):
            return s["id"]
    return None


def prompt(st, existing):
    words = int(st["duration"] * 2.1)
    scenes = max(5, min(60, round(st["duration"] / 7)))
    used = "\n".join(f"- {s['script']['title']['en']}: {s['script']['synopsis_en']}" for s in existing[-60:] if s.get("script"))
    bgs, items = kit.catalog()
    return f"""You are an award-winning screenwriter for short animated films. Write ONE completely original story.
Genre: {config.GENRES.get(st['genre'], st['genre'])}. It needs a clear beginning, middle, climax and ending, real emotion, and must stay family-friendly.
Never retell an existing story, film, folk tale or any of these earlier ones:
{used or '- (none yet)'}

Length: about {st['duration']} seconds. Use about {scenes} scenes and about {words} spoken words per language in total.
Each scene has exactly one spoken line (narrator or one character). Write every line in all three languages:
bn = {config.LANGS['bn']}; hi = {config.LANGS['hi']}; en = {config.LANGS['en']}. Adapt naturally, do not translate word by word.

Characters (1-4): ids c1..c4. type: man|woman|child|elder. gender: m|f. top and bottom are hex colors that make each one easy to recognise.

Visual of each scene uses only these:
backgrounds:
{bgs}
items: {items}
poses: {', '.join(people.POSE_NAMES)}
faces: {', '.join(people.FACES)}
To put a hand-held item (umbrella, phone, torch...) in a character's hand set "in_hand": true.
marks (use rarely, never text): cross, tick, warn, pulse
x is 0..1 left to right. camera: wide|medium|close. The speaking character must be visible. Change background/pose/camera so it feels like a film.

Return only JSON:
{{"title":{{"bn":"","hi":"","en":""}},"synopsis_en":"2-3 sentences","synopsis_bn":"",
"characters":[{{"id":"c1","name":{{"bn":"","hi":"","en":""}},"type":"woman","gender":"f","top":"#7b3fa0","bottom":"#e9d7b5"}}],
"scenes":[{{"speaker":"narrator or c1","line":{{"bn":"","hi":"","en":""}},"mood":"{'|'.join(MOODS)}","sfx":"{'|'.join(SFX)}",
"visual":{{"bg":"village","night":false,"camera":"medium","focus":[0.5,0.6],
"people":[{{"who":"c1","pose":"walk","face":"happy","x":0.3,"size":"big","flip":false,"move":[0.2,0]}}],
"items":[{{"what":"tree","x":0.8,"y":"ground","size":"big"}}],"marks":[]}}}}]}}"""


def validate(script):
    """অসম্পূর্ণ গল্প বাতিল — আধা-তৈরি জিনিস কখনো ভিডিও হবে না"""
    for k in ("title", "synopsis_en", "characters", "scenes"):
        if not script.get(k):
            raise ValueError(f"গল্পে '{k}' নেই")
    ids = {c.get("id") for c in script["characters"]} | {"narrator"}
    if len(script["scenes"]) < 4:
        raise ValueError("দৃশ্য খুব কম")
    for lang in config.LANGS:
        if not script["title"].get(lang):
            raise ValueError(f"শিরোনাম নেই: {lang}")
        for i, sc in enumerate(script["scenes"]):
            if not str(sc.get("line", {}).get(lang, "")).strip():
                raise ValueError(f"দৃশ্য {i + 1}-এ {lang} সংলাপ নেই")
    for sc in script["scenes"]:
        if sc.get("speaker") not in ids:
            sc["speaker"] = "narrator"


def rate(script):
    text = "\n".join(s["line"]["en"] for s in script["scenes"])
    p = (f"You are a strict story critic. Rate this short animated story. Be honest; an ordinary story is 5-6.\n"
         f"Title: {script['title']['en']}\n{text}\n\nReturn only JSON: {{" +
         ", ".join(f'"{c}": 0' for c in CRITERIA) + ', "reason_bn": "কারণ, সহজ বাংলায় ২-৩ বাক্য"}')
    out = gemini.parse_json(gemini.generate(p, json_mode=True, temperature=0.2)[0])
    scores = {c: max(0.0, min(10.0, float(out[c]))) for c in CRITERIA}
    return {"scores": scores, "overall": round(sum(scores.values()) / len(scores), 1),
            "reason_bn": str(out.get("reason_bn", "")), "by": "AI-এর নিজের মূল্যায়ন (দর্শকের রেটিং নয়)"}


def create(st):
    existing = all_stories()
    last = None
    for attempt in range(3):
        try:
            raw = gemini.generate(prompt(st, existing), json_mode=True, temperature=1.0)[0]
            script = gemini.parse_json(raw)
            validate(script)
            dup = is_duplicate(script, existing)
            if dup:
                raise ValueError(f"{dup}-এর সঙ্গে মিল — নতুন করে লিখতে হবে")
            return script, new_id(existing)
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            last = e
            print(f"  [গল্প] চেষ্টা {attempt + 1} বাতিল: {e}")
    raise RuntimeError(f"গল্প তৈরি হলো না: {last}")
