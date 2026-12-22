"""ইন্টারনেট ছাড়া পরীক্ষা: হাতে লেখা নমুনা গল্প + কণ্ঠের বদলে সুর। আসল রেন্ডার, সাবটাইটেল, শব্দ, যাচাই।"""
import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from studio import audio, config, pipeline, story  # noqa: E402

os.environ.pop("GITHUB_REPOSITORY", None)  # পরীক্ষার ভিডিও কখনো Releases-এ উঠবে না

L = lambda bn, hi, en: {"bn": bn, "hi": hi, "en": en}


def sc(speaker, line, mood, sfx, bg, people, items=()):
    return {"speaker": speaker, "line": line, "mood": mood, "sfx": sfx,
            "visual": {"bg": bg, "camera": "medium", "people": people, "items": list(items), "marks": []}}


P = lambda who, pose, x, face="": {"who": who, "pose": pose, "x": x, "size": "big", "face": face}
SCRIPT = {
    "title": L("বৃষ্টির ছাতা", "बारिश का छाता", "The Rain Umbrella"),
    "synopsis_en": "A girl shares her only umbrella with a tired old man and learns he once did the same for her mother.",
    "characters": [{"id": "c1", "name": L("মিতু", "मीतू", "Mitu"), "type": "child", "gender": "f", "top": "#e4572e", "bottom": "#35524a"},
                   {"id": "c2", "name": L("দাদু", "दादा", "Grandpa"), "type": "elder", "gender": "m", "top": "#f1ead8", "bottom": "#8c7b6b"}],
    "scenes": [
        sc("narrator", L("সেদিন সন্ধ্যায় আকাশ ভেঙে বৃষ্টি নামল।", "उस शाम आसमान टूटकर बरसा।", "That evening the sky broke into rain."), "calm", "rain", "village", [P("c1", "walk", 0.35)], [{"what": "tree", "x": 0.8, "y": "ground", "size": "big"}]),
        sc("c2", L("এই বুড়ো মানুষটাকে একটু দাঁড়াতে দেবে মা?", "बिटिया, इस बूढ़े को थोड़ी जगह दोगी?", "Child, will you let an old man stand with you?"), "sad", "rain", "road", [P("c1", "stand", 0.3), P("c2", "stand", 0.68, "sad")]),
        sc("c1", L("আসুন দাদু, ছাতাটা দুজনের জন্যই যথেষ্ট।", "आइए दादा, छाता हम दोनों के लिए काफ़ी है।", "Come, Grandpa, this umbrella is enough for two."), "hopeful", "rain", "road", [P("c1", "explain", 0.36, "happy"), P("c2", "stand", 0.66, "happy")], [{"what": "umbrella", "x": 0.5, "y": 0.5, "size": "big"}]),
        sc("narrator", L("পরে জানা গেল, বহু বছর আগে তিনিই মিতুর মাকে বাড়ি পৌঁছে দিয়েছিলেন।", "बाद में पता चला, बरसों पहले उन्होंने ही मीतू की माँ को घर पहुँचाया था।", "Later she learned that long ago, he had walked her mother home."), "happy", "birds", "village", [P("c1", "happy", 0.34), P("c2", "wave", 0.68)], [{"what": "hut", "x": 0.82, "y": "ground", "size": "big"}]),
    ],
}


def fake_tts(text, lang, gender, kind, path):
    d = len(text) / 14
    audio.run("-f", "lavfi", "-i", f"sine=f={300 if gender == 'f' else 160}:d={d:.2f}", "-af", "volume=0.2", path)
    return audio.duration(path)


if __name__ == "__main__":
    tmp = Path("/tmp/mj-test")
    shutil.rmtree(tmp, ignore_errors=True)
    config.STORIES, config.OUT = tmp / "stories", tmp / "out"
    story.validate(SCRIPT)
    st = {"id": "TEST-1", "date": "2026-12-22", "script": SCRIPT, "videos": {}, "errors": [],
          "settings": {"formats": ["vertical", "landscape"], "duration": 20}}
    pool = pipeline.video.render.make_pool()

    def flaky(text, lang, *a):  # ইচ্ছে করে হিন্দি ব্যর্থ — বাকি দুটো চলে কিনা
        if lang == "hi":
            raise RuntimeError("পরীক্ষার ইচ্ছাকৃত ব্যর্থতা")
        return fake_tts(text, lang, *a)

    pipeline.produce(st, tts=flaky, pool=pool, scale=0.5)
    first = {k: v["status"] for k, v in st["videos"].items()}
    assert first["hi-vertical"] == "failed" and first["bn-vertical"] == "done" and first["en-landscape"] == "done", first
    pipeline.produce(st, tts=fake_tts, pool=pool, scale=0.5)  # retry
    assert all(v["status"] == "done" for v in st["videos"].values()), st["videos"]
    assert story.is_duplicate(SCRIPT, [st]) == "TEST-1"
    print("PASS", json.dumps({k: (v["duration"], v["resolution"], v["tries"]) for k, v in st["videos"].items()}))
