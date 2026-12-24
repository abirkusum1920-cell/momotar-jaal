"""মমতার জাল — সাধারণ সেটিংস। ব্যবহারকারীর পছন্দ থাকে state/settings.json-এ (স্থায়ী)।"""
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "state"
STORIES = STATE / "stories"
OUT = ROOT / "out"

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GEMINI_MODELS = [m.strip() for m in os.environ.get(
    "GEMINI_MODELS", "gemini-3.5-flash,gemini-flash-latest,gemini-3.5-flash-lite,gemini-flash-lite-latest").split(",") if m.strip()]

LANGS = {"bn": "Bengali (natural West Bengal Bengali, not Bangladeshi usage)",
         "hi": "Hindi (natural Indian Hindi)", "en": "English (natural, simple)"}
SIZES = {"vertical": (1080, 1920), "landscape": (1920, 1080)}
FPS = 24
# প্রতি ভাষায় ভয়েস: (কণ্ঠ, pitch) — Microsoft Edge নিউরাল কণ্ঠ (ফ্রি, চাবি লাগে না)
VOICES = {
    "bn": {"m": "bn-IN-BashkarNeural", "f": "bn-IN-TanishaaNeural"},
    "hi": {"m": "hi-IN-MadhurNeural", "f": "hi-IN-SwaraNeural"},
    "en": {"m": "en-IN-PrabhatNeural", "f": "en-IN-NeerjaNeural"},
}
PITCH = {"narrator": "+0Hz", "man": "-3Hz", "woman": "+2Hz", "elder": "-14Hz", "child": "+28Hz"}

DEFAULTS = {"automation": True, "formats": ["vertical"], "duration": 60, "genre": "mixed", "idea": ""}
GENRES = {"mixed": "any mix, choose what was not used recently", "family": "family relationships",
          "mystery": "mystery", "love": "love", "humanity": "humanity and kindness", "drama": "intense drama",
          "kids": "gentle children's adventure"}


def settings(override=None):
    s = dict(DEFAULTS)
    try:
        s.update(json.loads((STATE / "settings.json").read_text(encoding="utf-8")))
    except (OSError, ValueError):
        pass
    s.update({k: v for k, v in (override or {}).items() if v})
    s["duration"] = max(20, min(600, int(s["duration"])))
    s["formats"] = [f for f in s["formats"] if f in SIZES] or ["vertical"]
    return s
