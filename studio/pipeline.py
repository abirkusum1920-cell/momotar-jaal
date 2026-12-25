"""প্রতিদিনের কাজ।
  python -m studio.pipeline daily           নতুন গল্প + সব ভাষার ভিডিও (অটোমেশন বন্ধ থাকলে কিছু করে না)
  python -m studio.pipeline new             হাতে চালানো নতুন গল্প
  python -m studio.pipeline retry [ID]      ব্যর্থ/বাকি ভিডিও আবার
  python -m studio.pipeline sample          হাতে লেখা মা-ছেলের নমুনা গল্পের ভিডিও
একটা ভিডিও ব্যর্থ হলে বাকিগুলো চলতে থাকে।"""
import json
import os
import subprocess
import sys
import traceback

from . import config, story, video

MAX_TRIES = 4


def upload(st, path):
    """GitHub Releases — স্থায়ী, ফ্রি ভিডিও ভাণ্ডার"""
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not repo:
        return str(path)
    tag = st["id"]
    if subprocess.run(["gh", "release", "view", tag, "-R", repo], capture_output=True).returncode:
        subprocess.run(["gh", "release", "create", tag, "-R", repo, "-t", st["script"]["title"]["en"], "-n", st["id"]], check=True)
    subprocess.run(["gh", "release", "upload", tag, str(path), "-R", repo, "--clobber"], check=True)
    return f"https://github.com/{repo}/releases/download/{tag}/{path.name}"


def log_error(st, where, err):
    st.setdefault("errors", []).append({"at": story.now().isoformat(timespec="seconds"), "where": where, "error": str(err)[:500]})
    st["errors"] = st["errors"][-20:]


def clear_idea(used):
    """মালিকের ভাবনা একবারই ব্যবহার হয় — নইলে রোজ একই গল্প হত"""
    p = config.STATE / "settings.json"
    try:
        s = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    if s.get("idea") == used:
        s["idea"] = ""
        p.write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")


def jobs_for(st):
    for fmt in st["settings"]["formats"]:
        for lang in config.LANGS:
            st["videos"].setdefault(f"{lang}-{fmt}", {"lang": lang, "format": fmt, "status": "pending", "tries": 0})


def produce(st, only=None, **kw):
    jobs_for(st)
    for key, v in st["videos"].items():
        if v["status"] == "done" or (only and key not in only):
            continue
        v.update(status="processing", tries=v["tries"] + 1)
        story.save(st)
        try:
            out = config.OUT / f"{st['id']}-{key}.mp4"
            info = video.make(st["script"], v["lang"], v["format"], st["settings"]["duration"],
                              config.OUT / "work" / key, out, **kw)
            v.update(info, url=upload(st, out), status="done", error="", made=story.now().isoformat(timespec="seconds"))
            print(f"✓ {key}: {info}")
        except Exception as e:
            traceback.print_exc()
            v.update(status="failed", error=str(e)[:300])
            log_error(st, key, e)
        story.save(st)


def rate(st):
    if st.get("rating"):
        return
    try:
        st["rating"] = story.rate(st["script"])
    except Exception as e:  # রেটিং না হলেও ভিডিও আটকাবে না
        log_error(st, "rating", e)


def captions(limit=6):
    """যে গল্পে ইনস্টাগ্রামের লেখা নেই, তাতে যোগ করে (নতুন থেকে পুরোনো)"""
    for st in [s for s in story.all_stories() if not s.get("insta")][::-1][:limit]:
        try:
            st["insta"] = story.instagram(st["script"])
        except Exception as e:  # লেখা না হলেও ভিডিও আটকাবে না
            print(f"  [ইনস্টাগ্রাম] {st['id']}: {e}")
            continue
        story.save(st)


def main(argv):
    try:
        return run(argv)
    finally:
        captions()


def run(argv):
    mode = argv[0] if argv else "daily"
    over = {"duration": int(os.environ.get("DURATION") or 0), "genre": os.environ.get("GENRE"),
            "formats": [x for x in (os.environ.get("FORMATS") or "").split(",") if x]}
    st_set = config.settings(over)
    pool = video.make_pool()
    if mode == "retry":
        wanted = argv[1] if len(argv) > 1 and argv[1] else None
        todo = [s for s in story.all_stories() if (s["id"] == wanted if wanted else any(
            v["status"] != "done" and v["tries"] < MAX_TRIES for v in s["videos"].values()))][-3:]
        for st in todo:
            rate(st)
            produce(st, pool=pool)
        return 0
    if mode == "daily":
        if not st_set["automation"]:
            print("অটোমেশন বন্ধ আছে")
            return 0
        today = story.now().date().isoformat()
        if any(s["date"] == today and not s.get("sample") for s in story.all_stories()):
            print("আজকের গল্প আগেই আছে — বাকি ভিডিও থাকলে করা হচ্ছে")
            for st in story.all_stories():
                if st["date"] == today and not st.get("sample"):
                    produce(st, pool=pool)
            return 0
    if mode == "sample":
        old = [s for s in story.all_stories() if s.get("sample")]
        if old:
            st = old[-1]
        else:
            script = json.loads(story.SAMPLE.read_text(encoding="utf-8"))
            st = {"id": story.new_id(story.all_stories()), "date": story.now().date().isoformat(), "sample": True,
                  "settings": dict(st_set, formats=["vertical"], duration=60), "script": script, "videos": {}, "errors": []}
        jobs_for(st)
        story.save(st)
        rate(st)
        produce(st, pool=pool)
        return 0 if all(v["status"] == "done" for v in st["videos"].values()) else 1
    try:
        script, sid, rating = story.create(st_set)
    except Exception as e:
        traceback.print_exc()
        (config.STATE / "last_error.json").write_text(
            json.dumps({"at": story.now().isoformat(timespec="seconds"), "error": str(e)[:500]}, ensure_ascii=False))
        return 1
    (config.STATE / "last_error.json").unlink(missing_ok=True)
    if st_set.get("idea"):
        clear_idea(st_set["idea"])
    st = {"id": sid, "date": story.now().date().isoformat(), "settings": st_set, "script": script, "videos": {}, "errors": []}
    if rating:
        st["rating"] = rating
    jobs_for(st)
    story.save(st)
    rate(st)
    produce(st, pool=pool)
    return 0 if any(v["status"] == "done" for v in st["videos"].values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
