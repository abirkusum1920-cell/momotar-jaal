"""গল্প লেখা → যাচাই → ডুপ্লিকেট আটকানো → ৩ ভাষা → রেটিং। একটা গল্প = একটা দৃশ্য-তালিকা, ৩ ভাষার সংলাপ।"""
import difflib
import json
import re
from datetime import datetime
from zoneinfo import ZoneInfo

from . import config, gemini
from .drama import art, sets

IST = ZoneInfo("Asia/Kolkata")
CRITERIA = ["originality", "emotion", "story", "characters", "cinematic", "engagement"]
SFX = ["doorbell", "doorbell_many", "phone", "footsteps", "running", "thud", "sob", "wind", "rain", "plane", "train", "crickets", "birds"]
IDEA_MAX = 8000  # মালিক পুরো গল্পও লিখে দিতে পারেন
MIN_RATING = 7.0  # এর নিচের গল্প বাতিল করে আবার লেখা হয়
SAMPLE = config.ROOT / "studio" / "drama" / "maa.json"
# নিজে থেকে লেখা গল্পে সম্পর্ক ঘুরে ঘুরে আসে — সব মা-ছেলে নয়
RELATIONS = ["father and daughter", "grandfather and grandson", "brother and sister", "old husband and wife",
             "two childhood friends", "mother and son", "grandmother and granddaughter", "father and son",
             "mother and daughter", "a teacher and a poor student"]


def next_relation(existing):
    """যে সম্পর্ক সবচেয়ে বেশি দিন আসেনি (পুরোনো গল্পে লেখা না থাকলে সেটা মা-ছেলে)"""
    used = [(s.get("settings") or {}).get("relation", "mother and son") for s in existing]
    return min(RELATIONS, key=lambda r: len(used) - 1 - used[::-1].index(r) if r in used else -1)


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
    dur = st["duration"]
    scenes = max(7, min(60, round(dur / 6)))
    words = int(dur * 1.3)
    used = "\n".join(f"- {s['script']['title']['en']}: {s['script']['synopsis_en']}" for s in existing[-60:] if s.get("script"))
    example = json.loads(SAMPLE.read_text(encoding="utf-8"))
    shape = {"title": example["title"], "synopsis_en": "2-3 sentences", "synopsis_bn": "২-৩ বাক্য",
             "cast": {k: example["cast"][k] for k in ("maa_young", "chhoto", "maa", "saurabh")},
             "scenes": [example["scenes"][i] for i in (2, 3, 7, 15)]}  # শুধু সংলাপের দৃশ্য, লেখকের নয়
    idea = str(st.get("idea") or "").strip()[:IDEA_MAX]
    topic = (f"The studio owner gave this story idea or complete story (it may be in Bengali). Build the film on it, keeping the people and relationship it names. "
             f"If it is a complete story, follow its events, their order and its important dialogue faithfully; condense to fit the length, never swap it for a different story:\n{idea}"
             if idea else f"This story is about {st['relation']}. Do not turn it into a mother-son story unless that is the relationship just named.")
    return f"""You write heart-breaking short films about people who love each other, in the style of popular Indian emotional 2D animation reels:
quiet longing, sacrifice, distance, memory, a single object that carries the love.
Every film must be deeply moving and full of pathos (করুণ রস), and must ALWAYS end sweetly: love is returned, someone comes back or is understood, hope is restored,
so the viewer cries and then smiles. Never end in death, loss, rejection or loneliness.
Write ONE completely new story.
{topic}
The example at the end only shows the JSON shape: do NOT reuse its people or its doorbell / abroad / dementia plot. Never repeat these:
{used or '- (none yet)'}
Invent a different situation every time (poverty, sacrifice, hospital, train station, letters, old age, a promise, misunderstanding...).
Respect both characters; no suicide, no gore, no abuse.

Story arc: a striking opening image, a warm flashback, growing hardship, loneliness and false hope, a painful climax, a heart-warming turn, a silent sweet final shot.
Length about {dur} seconds: exactly about {scenes} shots, about {words} spoken words per language in total. A few shots are silent (all three lines "").
The length is a HARD limit: at most {max(10, round(words / scenes) + 3)} words in any one line, in every language. Going over makes the video too long.
DIALOGUE RULE (most important): the story is told only by the characters talking TO EACH OTHER. Every line is something one person really says to another
(face to face, on the phone, or a remembered voice). No narrator during the story, and no character may narrate or describe events to the audience.
The only exception: in the LAST shot the speaker may be "narrator", one short closing line of at most 14 words (a few seconds). Show time, place and past through pictures and dialogue.
This rule also applies when the owner's story is written as narration: turn it into conversations.
Lines: short, spoken, natural, with pauses "...". Write bn = {config.LANGS['bn']}; hi = {config.LANGS['hi']}; en = {config.LANGS['en']}.

cast: keys are short english ids. age: child|young|adult|old. gender: m|f. color: hex clothing colour. cloth: saree|frock|shirt|kurta|coat|uniform.
The same person at another age is a separate cast entry with the same name. speaker is a cast id ("narrator" only in the last shot); set "off_screen": true if the speaker is not drawn.
set: {"; ".join(f"{k} = {v}" for k, v in sets.SETS.items())}
time: {"|".join(sets.TIMES)} (use "memory" for flashbacks)
props ("what"): {"; ".join(f"{k} = {v}" for k, v in sets.PROPS.items())}
actor pose: {"|".join(art.POSES)}   face: {"|".join(art.FACES)}
actor prop held: shoes|photo|phone ("photo_of": cast id). "bruise": true, "tear": true optional. "move": walking distance in screen widths.
x is 0..1. At most 2 actors, at least 0.28 apart (except hugging). In set doorway the door is at x=0.82, in doorstep at x=0.67.
camera: {{"shot":"wide|medium|close","on":cast id,"move":"in|out|left|right"}}. Use close shots for the strongest feelings.
sfx: {"|".join(SFX)}. door_open 0 or 1. lead/pause = silent seconds before/after the line.

Return only JSON shaped like this example:
{json.dumps(shape, ensure_ascii=False)}"""


def _num(v, lo, hi, default):
    try:
        return max(lo, min(hi, float(v)))
    except (TypeError, ValueError):
        return default


def validate(script):
    """অসম্পূর্ণ গল্প বাতিল; আঁকার বাইরের মান ঠিক করে নেওয়া হয়"""
    for k in ("title", "synopsis_en", "cast", "scenes"):
        if not script.get(k):
            raise ValueError(f"গল্পে '{k}' নেই")
    cast, scenes = script["cast"], script["scenes"]
    for k, c in cast.items():
        c["age"] = c.get("age") if c.get("age") in art.AGES else "adult"
        c["gender"] = c.get("gender") if c.get("gender") in ("m", "f") else "f"
        for f in ("color", "blouse", "hair", "low", "skin"):
            if f in c and not re.fullmatch(r"#[0-9a-fA-F]{6}", str(c[f])):
                del c[f]
        if c.get("cloth") not in ("saree", "frock", "shirt", "kurta", "coat", "uniform"):
            c.pop("cloth", None)
    if len(scenes) < 6:
        raise ValueError("দৃশ্য খুব কম")
    if not all(str(script["title"].get(l, "")).strip() for l in config.LANGS):
        raise ValueError("তিন ভাষার শিরোনাম নেই")
    spoken = muted = 0
    for i, sc in enumerate(scenes):
        line = sc.get("line") or {}
        line = {l: str(line.get(l) or "").strip() for l in config.LANGS}
        if any(line.values()) and not all(line.values()):
            raise ValueError(f"দৃশ্য {i + 1}-এ কোনো ভাষার সংলাপ নেই")
        sc["speaker"] = sc.get("speaker") if sc.get("speaker") in cast else "narrator"
        if sc["speaker"] == "narrator" and i < len(scenes) - 2 and any(line.values()):  # লেখক শুধু শেষে
            line = dict.fromkeys(config.LANGS, "")
            muted += 1
        spoken += bool(line["en"])
        sc["line"] = line
        sc["set"] = sc.get("set") if sc.get("set") in sets.SETS else "home"
        sc["time"] = sc.get("time") if sc.get("time") in sets.TIMES else "evening"
        sc["emotion"] = sc.get("emotion") if sc.get("emotion") in art.FACES else "calm"
        sc["sfx"] = [x for x in sc.get("sfx") or [] if x in SFX]
        sc["door_open"] = _num(sc.get("door_open"), 0, 1, 0)
        sc["lead"] = _num(sc.get("lead"), 0.2, 2.0, 0.6)
        sc["pause"] = _num(sc.get("pause"), 0.3, 3.0, 1.0)
        sc["min"] = _num(sc.get("min"), 2.5, 6.0, 3.0)
        actors = [a for a in sc.get("actors") or [] if a.get("who") in cast][:2]
        for a in actors:
            a["pose"] = a.get("pose") if a.get("pose") in art.POSES else "stand"
            a["face"] = a.get("face") if a.get("face") in art.FACES else sc["emotion"]
            a["x"] = _num(a.get("x"), 0.15, 0.85, 0.5)
            a["move"] = _num(a.get("move"), -0.6, 0.6, 0)
            a["size"] = 1.0
            if a["pose"] == "ring":
                sc["set"] = "doorstep"
                a["x"] = 0.32 if cast[a["who"]]["age"] == "child" else 0.22
        if len(actors) == 2 and abs(actors[0]["x"] - actors[1]["x"]) < 0.28 and not {a["pose"] for a in actors} & {"hug", "kneel_hug", "bow"}:
            left, right = sorted(actors, key=lambda a: a["x"])
            left["x"], right["x"] = 0.34, 0.68
        if len(actors) == 2 and {a["pose"] for a in actors} & {"hug", "kneel_hug"}:  # আলিঙ্গনে কেউ যেন ঢাকা না পড়ে
            actors.sort(key=lambda a: cast[a["who"]]["age"] == "child")
            actors[0].update(x=0.40, flip=False, move=0)
            actors[1].update(x=0.63, flip=True, move=0)
            if cast[actors[1]["who"]]["age"] == "child":
                actors[0]["pose"], actors[1]["pose"] = "kneel_hug", "hug"
        sc["actors"] = actors
        sc["props"] = [dict(p, x=_num(p.get("x"), 0.05, 0.95, 0.5), y=None) for p in sc.get("props") or [] if p.get("what") in sets.PROPS]
        for p in sc["props"]:  # টেবিল-ফোন যেন দাঁড়ানো মানুষকে না ঢাকে
            if p["what"] in ("table", "phone") and any(abs(a["x"] - p["x"]) < 0.25 for a in actors):
                p["x"] = 0.12 if all(a["x"] > 0.35 for a in actors) else 0.88
        cam = sc.get("camera") if isinstance(sc.get("camera"), dict) else {}
        sc["camera"] = {"shot": cam.get("shot", "medium"), "on": cam.get("on"), "move": cam.get("move", "in")}
        if len(actors) == 2:
            sc["camera"].update(shot="medium", x=sum(a["x"] for a in actors) / 2, y=950)
    if spoken < 5:
        raise ValueError("সংলাপ খুব কম")
    return muted


def rate(script):
    text = "\n".join(s["line"]["en"] for s in script["scenes"] if s["line"]["en"])
    p = (f"You are a strict story critic. Rate this short emotional animated story (the pictures and music carry much of it). Be honest; an ordinary story is 5-6.\n"
         f"Title: {script['title']['en']}\n{text}\n\nReturn only JSON: {{" +
         ", ".join(f'"{c}": 0' for c in CRITERIA) + ', "reason_bn": "কারণ, সহজ বাংলায় ২-৩ বাক্য"}')
    out = gemini.parse_json(gemini.generate(p, json_mode=True, temperature=0.2)[0])
    scores = {c: max(0.0, min(10.0, float(out[c]))) for c in CRITERIA}
    return {"scores": scores, "overall": round(sum(scores.values()) / len(scores), 1),
            "reason_bn": str(out.get("reason_bn", "")), "by": "AI-এর নিজের মূল্যায়ন (দর্শকের রেটিং নয়)"}


def instagram(script):
    """ইনস্টাগ্রামে দেওয়ার লেখা, তিন ভাষায় (পোস্ট করা হয় না — শুধু লেখা)"""
    p = ("Write an Instagram Reel caption for this short emotional animated film, once in Bengali (West Bengal), once in Hindi, once in English. "
         "Each: a hooking first line, 2-3 short emotional lines that do not reveal the ending, a question inviting comments, then 6-10 relevant hashtags on the last line. "
         "Do not call it a true story.\n"
         f"Title: {json.dumps(script['title'], ensure_ascii=False)}\nSynopsis: {script['synopsis_en']}\n"
         'Return only JSON: {"bn": "...", "hi": "...", "en": "..."}')
    out = gemini.parse_json(gemini.generate(p, json_mode=True, temperature=0.8)[0])
    cap = {l: str(out.get(l) or "").strip() for l in config.LANGS}
    if not all(cap.values()):
        raise ValueError("তিন ভাষার ক্যাপশন পাওয়া গেল না")
    return cap


def too_long(script, duration):
    """সবচেয়ে লম্বা ভাষার শব্দ গুনে দেখা — বেশি হলে ভিডিও ঠিক করা সময়ে আঁটবে না"""
    words = max(sum(len(s["line"][l].split()) for s in script["scenes"]) for l in config.LANGS)
    return words > duration * 1.55


def create(st):
    """সেরা গল্প বেছে নেয়: MIN_RATING না পেলে আবার লেখে (সর্বোচ্চ ৩ বার)। ফেরত: (গল্প, ID, রেটিং)"""
    existing = all_stories()
    if not str(st.get("idea") or "").strip():
        st["relation"] = next_relation(existing)
    else:
        st["relation"] = "owner idea"
    best, last = None, None
    for attempt in range(3):
        try:
            script = gemini.parse_json(gemini.generate(prompt(st, existing), json_mode=True, temperature=1.0)[0])
            muted = validate(script)
            dup = None if st["relation"] == "owner idea" else is_duplicate(script, existing)
            if dup:
                raise ValueError(f"{dup}-এর সঙ্গে মিল — নতুন করে লিখতে হবে")
        except (ValueError, KeyError, TypeError, AttributeError, RuntimeError) as e:
            last = e
            print(f"  [গল্প] চেষ্টা {attempt + 1} বাতিল: {e}")
            continue
        try:
            rating = rate(script)
        except Exception as e:  # রেটিং না হলেও ভিডিও আটকাবে না
            print(f"  [রেটিং] হলো না: {e}")
            rating = None
        fits = not too_long(script, st["duration"]) and muted <= 1  # লেখকের কথা বাদ পড়লে আবার লেখা ভালো
        score = (fits, rating["overall"] if rating else 0)
        if not best or score > best[0]:
            best = (score, script, rating)
        if fits and (not rating or rating["overall"] >= MIN_RATING):
            break
        print(f"  [গল্প] রেটিং {score[1]}, দৈর্ঘ্য/লেখকের নিয়ম {'ঠিক' if fits else 'ঠিক নেই'} — আবার লেখার চেষ্টা")
    if not best:
        raise RuntimeError(f"গল্প তৈরি হলো না: {last}")
    return best[1], new_id(existing), best[2]
