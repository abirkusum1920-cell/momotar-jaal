"""আবেগের কণ্ঠ। প্রথমে Gemini TTS (এক চরিত্রের সব লাইন এক অনুরোধে — ফ্রি সীমা বাঁচে),
না পারলে Microsoft Edge কণ্ঠ (আবেগ অনুযায়ী গতি-সুর)। কোনটা ব্যবহার হল তা জানানো হয়।"""
import asyncio
import base64
import os
import re
import subprocess
import time
from pathlib import Path

import numpy as np
import requests

from . import audio, config, quota

TTS_MODELS = [m.strip() for m in os.environ.get(
    "GEMINI_TTS_MODELS", "gemini-3.1-flash-tts-preview,gemini-2.5-flash-preview-tts,gemini-2.5-flash-tts").split(",") if m.strip()]
DEAD = set()
LANG_NAME = {"bn": "Bengali (natural Kolkata / West Bengal accent)", "hi": "Hindi (natural Indian accent)", "en": "English (gentle Indian accent)"}
# চরিত্রের ধরন → (Gemini কণ্ঠ, বর্ণনা)
ROLES = {"narrator": ("Charon", "a deep, warm storyteller, slow and deeply moved"),
         "old_f": ("Gacrux", "a frail elderly mother, soft, slightly trembling, breathy"),
         "old_m": ("Algenib", "an old man, weathered and gentle"),
         "adult_m": ("Orus", "a grown son, emotional, holding back tears"),
         "adult_f": ("Sulafat", "a loving mother, tender and warm"),
         "young_m": ("Iapetus", "a busy young man, hurried at first"),
         "young_f": ("Aoede", "a young woman, sincere"),
         "child": ("Leda", "an excited little child, high and innocent")}
# আবেগ → (Edge গতি, সুর)
FEEL = {"sad": (-14, -4), "cry": (-18, -2), "tired": (-16, -6), "worried": (-6, 2), "confused": (-12, 0),
        "happy": (4, 6), "surprised": (2, 8), "calm": (-8, 0)}


def role_of(member):
    if not member:
        return "narrator"
    age, g = member.get("age", "adult"), member.get("gender", "f")
    return "child" if age == "child" else f"{age}_{g}" if f"{age}_{g}" in ROLES else f"adult_{g}"


def _gemini(prompt, voice, wav):
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
    last = "কোনো মডেল বাকি নেই"
    for model in TTS_MODELS:
        if model in DEAD:
            continue
        for attempt in range(3):
            r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                              headers={"x-goog-api-key": config.GEMINI_API_KEY}, json=body, timeout=180)
            quota.record(model, r.status_code, r.text[:2000] if r.status_code != 200 else "")
            if r.status_code == 200:
                parts = (((r.json().get("candidates") or [{}])[0]).get("content") or {}).get("parts") or []
                data = next((p["inlineData"] for p in parts if "inlineData" in p), None)
                if not data:
                    last = f"{model}: শব্দ আসেনি"
                    time.sleep(8)
                    continue
                rate = int(data.get("mimeType", "rate=24000").split("rate=")[-1].split(";")[0] or 24000)
                pcm = Path(str(wav) + ".pcm")
                pcm.write_bytes(base64.b64decode(data["data"]))
                audio.run("-f", "s16le", "-ar", rate, "-ac", 1, "-i", pcm, "-ar", audio.SR, wav)
                pcm.unlink()
                return
            last = f"{model}: HTTP {r.status_code}"
            if r.status_code == 429 and re.search(r"PerDay|per day", r.text, re.I):
                DEAD.add(model)
                break
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(22 * (attempt + 1))
                continue
            break
    raise RuntimeError(last)


def split(wav, texts):
    """একটানা রেকর্ডিং → লাইন ধরে টুকরো (সবচেয়ে লম্বা নীরবতায় কাটা)। সন্দেহ হলে ত্রুটি।"""
    x = audio.load(wav)
    hop = audio.SR // 100
    env = np.array([np.abs(x[i:i + hop]).max() for i in range(0, len(x), hop)])
    quiet = env < max(0.012, env.max() * 0.04)
    loud = np.where(~quiet)[0]
    if not len(loud):
        raise RuntimeError("নীরব রেকর্ডিং")
    first, last = loud[0], loud[-1] + 1
    gaps, i = [], first
    while i < last:
        if quiet[i]:
            j = i
            while j < last and quiet[j]:
                j += 1
            if j - i >= 30:
                gaps.append((j - i, (i + j) // 2))
            i = j
        else:
            i += 1
    need = len(texts) - 1
    if len(gaps) < need:
        raise RuntimeError(f"বিরতি কম: {len(gaps)}/{need}")
    cuts = sorted(mid for _, mid in sorted(gaps, reverse=True)[:need])
    bounds = [first] + cuts + [last]
    pieces = []
    for a, b, t in zip(bounds, bounds[1:], texts):
        seg = np.where(~quiet[a:b])[0]
        piece = x[max(0, (a + seg[0] - 5)) * hop:(a + seg[-1] + 12) * hop] if len(seg) else x[:0]
        cps = len(t) / max(0.01, len(piece) / audio.SR)
        if not 3 <= cps <= 30:
            raise RuntimeError(f"টুকরো মিলছে না ({cps:.0f} অক্ষর/সেকেন্ড)")
        pieces.append(piece)
    return pieces


def edge(text, lang, member, emotion, path):
    import edge_tts
    female = bool(member) and member.get("gender") == "f"
    name = config.VOICES[lang]["f" if female else "m"]
    age = member.get("age") if member else "narrator"
    rate, pitch = FEEL.get(emotion, (-8, 0))
    pitch += {"old": -10, "child": 28}.get(age, 0)
    last = None
    for i in range(4):
        try:
            c = edge_tts.Communicate(text, name, rate=f"{rate:+d}%", pitch=f"{pitch:+d}Hz")
            asyncio.run(asyncio.wait_for(c.save(str(path)), 60))
            x = audio.load(path)
            if len(x) > audio.SR * 0.3:
                return x
        except Exception as e:
            last = e
        time.sleep(5 * (i + 1))
    raise RuntimeError(f"কণ্ঠ তৈরি হলো না ({lang}): {last}")


def voices(script, lang, work):
    """ফেরত: ({দৃশ্য নম্বর: শব্দ}, কোন কণ্ঠ)"""
    groups = {}
    for i, sc in enumerate(script["scenes"]):
        if sc["line"].get(lang, "").strip():
            groups.setdefault(sc.get("speaker", "narrator"), []).append(i)
    out, used = {}, set()
    for speaker, idx in groups.items():
        member = script["cast"].get(speaker)
        texts = [script["scenes"][i]["line"][lang] for i in idx]
        feels = [script["scenes"][i].get("emotion", "calm") for i in idx]
        voice, desc = ROLES[role_of(member)]
        try:
            if not config.GEMINI_API_KEY:
                raise RuntimeError("চাবি নেই")
            prompt = (f"You are a film voice actor: {desc}. Act the following {LANG_NAME[lang]} script with real, deep emotion, "
                      f"clear pronunciation and natural pauses. Emotion of each paragraph in order: {', '.join(feels)}. "
                      "Stay silent for a full second between paragraphs. Speak only the script:\n\n" + "\n\n...\n\n".join(texts))
            wav = work / f"g_{speaker}.wav"
            _gemini(prompt, voice, wav)
            for i, piece in zip(idx, split(wav, texts)):
                out[i] = piece
            used.add("Gemini")
        except Exception as e:
            print(f"  [কণ্ঠ] {lang}/{speaker}: Gemini পাওয়া গেল না ({str(e)[:150]}) — Edge কণ্ঠ")
            for i, t, f in zip(idx, texts, feels):
                out[i] = edge(t, lang, member, f, work / f"e{i:02d}.mp3")
            used.add("Edge")
    return out, " + ".join(sorted(used))
