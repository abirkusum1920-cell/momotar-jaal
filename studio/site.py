"""ড্যাশবোর্ডের জন্য _site/ বানায়: পাতা + data.json + সাম্প্রতিক ভিডিও (ফোনে সরাসরি চালানোর জন্য)।
পুরোনো সব ভিডিও GitHub Releases-এ স্থায়ীভাবে থাকে।"""
import json
import os
import shutil

import requests

from . import config, story

PLAY_LIMIT = 700 * 1024 * 1024  # GitHub Pages-এর ১ জিবি সীমার নিচে


def main():
    site = config.ROOT / "_site"
    shutil.rmtree(site, ignore_errors=True)
    shutil.copytree(config.ROOT / "docs", site)
    (site / "media").mkdir()
    stories = sorted(story.all_stories(), key=lambda s: s["id"], reverse=True)
    used = 0
    for st in stories:
        for key, v in st["videos"].items():
            if v.get("status") != "done" or not str(v.get("url", "")).startswith("https://"):
                continue
            if used + v["bytes"] > PLAY_LIMIT:
                continue
            name = f"{st['id']}-{key}.mp4"
            local = config.OUT / name
            try:
                if local.exists():
                    shutil.copy(local, site / "media" / name)
                else:
                    r = requests.get(v["url"], timeout=300)
                    r.raise_for_status()
                    (site / "media" / name).write_bytes(r.content)
                v["play"] = f"media/{name}"
                used += v["bytes"]
            except (OSError, requests.RequestException) as e:
                print(f"  [সাইট] {name} আনা গেল না: {e}")
    err = None
    try:
        err = json.loads((config.STATE / "last_error.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    (site / "data.json").write_text(json.dumps(
        {"repo": os.environ.get("GITHUB_REPOSITORY", ""), "updated": story.now().isoformat(timespec="seconds"),
         "settings": config.settings(), "last_error": err, "stories": stories}, ensure_ascii=False), encoding="utf-8")
    print(f"সাইট তৈরি: {len(stories)}টা গল্প, চালানোর মতো ভিডিও {used // 1048576} MB")


if __name__ == "__main__":
    main()
