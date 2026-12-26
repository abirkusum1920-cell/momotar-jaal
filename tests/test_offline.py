"""ইন্টারনেট ছাড়া পরীক্ষা: নমুনা গল্প + কণ্ঠের বদলে সুর + নকল AI। আসল রেন্ডার, সাবটাইটেল, শব্দ, যাচাই।"""
import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np  # noqa: E402

from studio import audio, config, gemini, pipeline, story, video  # noqa: E402

os.environ.pop("GITHUB_REPOSITORY", None)  # পরীক্ষার ভিডিও কখনো Releases-এ উঠবে না


def fake_tts(script, lang, work):
    out = {i: (0.15 * np.sin(2 * np.pi * 200 * np.arange(audio.SR) / audio.SR)).astype(np.float32)
           for i, sc in enumerate(script["scenes"]) if sc["line"][lang]}
    return out, "test"


def main():
    tmp = config.ROOT / "out" / "test"
    shutil.rmtree(tmp, ignore_errors=True)
    config.STORIES, config.STATE, config.OUT = tmp / "state" / "stories", tmp / "state", tmp / "out"
    full = json.loads(story.SAMPLE.read_text(encoding="utf-8"))
    story.validate(json.loads(json.dumps(full)))
    script = dict(full, scenes=[full["scenes"][i] for i in (0, 2, 3, 6, 15, 18)])  # ছোট করে দ্রুত পরীক্ষা
    broken = {"on": True}

    def tts(s, lang, work):
        if lang == "hi" and broken["on"]:
            raise RuntimeError("ইচ্ছাকৃত ব্যর্থতা")
        return fake_tts(s, lang, work)

    st = {"id": "MJ-TEST-01", "date": "2000-01-01", "settings": {"formats": ["vertical", "landscape"], "duration": 20}, "script": script, "videos": {}, "errors": []}
    pool = video.make_pool()
    pipeline.produce(st, pool=pool, tts=tts, scale=0.3)
    status = {k: v["status"] for k, v in st["videos"].items()}
    assert status == {f"{l}-{f}": "failed" if l == "hi" else "done" for f in ("vertical", "landscape") for l in config.LANGS}, status
    broken["on"] = False
    pipeline.produce(st, pool=pool, tts=tts, scale=0.3)
    assert all(v["status"] == "done" for v in st["videos"].values()), st["videos"]
    assert st["videos"]["bn-vertical"]["tries"] == 1 and st["videos"]["hi-vertical"]["tries"] == 2
    assert story.is_duplicate(script, story.all_stories()) == "MJ-TEST-01"

    def fake_ai(prompt, **kw):
        if "Instagram Reel caption" in prompt:
            return json.dumps({"bn": "ক", "hi": "ख", "en": "c"}), "test"
        if "strict story critic" in prompt:
            return json.dumps(dict({c: 8 for c in story.CRITERIA}, reason_bn="ভালো")), "test"
        new = json.loads(json.dumps(full))
        new["title"] = {"bn": "চিঠি", "hi": "चिट्ठी", "en": "Letters From The Station"}
        new["synopsis_en"] = "A porter's mother writes to a son who never opens the envelopes until winter."
        return json.dumps(new, ensure_ascii=False), "test"

    assert story.next_relation([]) == story.RELATIONS[0]
    assert story.next_relation([{"settings": {"relation": story.RELATIONS[0]}}]) == story.RELATIONS[1]
    asked = story.prompt({"duration": 60, "idea": "রিকশাচালক বাবা"}, [])
    assert "রিকশাচালক বাবা" in asked
    config.STATE.mkdir(parents=True, exist_ok=True)
    (config.STATE / "settings.json").write_text(json.dumps({"idea": "ক"}), encoding="utf-8")
    pipeline.clear_idea("ক")
    assert config.settings()["idea"] == ""
    gemini.generate = fake_ai
    made, sid, rating = story.create({"duration": 60, "genre": "mixed"})
    assert rating["overall"] == 8.0 and sid != "MJ-TEST-01" and made["scenes"]
    told = json.loads(json.dumps(full))
    for sc in told["scenes"][:2]:
        sc.update(speaker="narrator", line={"bn": "ক", "hi": "क", "en": "a"})
    assert story.validate(told) >= 2 and not any(told["scenes"][0]["line"].values())
    pipeline.captions()
    assert story.all_stories()[0]["insta"]["en"] == "c"
    long = "গ" * 5000
    assert long in story.prompt({"duration": 60, "idea": long}, [])
    print("PASS", st["videos"]["bn-landscape"])


if __name__ == "__main__":
    main()
