"""এক ভাষা + এক ফরম্যাট = একটা MP4। তারপর ফাইল যাচাই।"""
import json
import math
from concurrent.futures import ProcessPoolExecutor
import os
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, features

from . import audio, config, voice
from .drama import film

FONTS = {"bn": ["NotoSansBengali-Bold.ttf", "NotoSansBengali-Regular.ttf", "FreeSerif.ttf"], "hi": ["NotoSansDevanagari-Bold.ttf", "FreeSerifBold.ttf"],
         "en": ["NotoSans-Bold.ttf", "DejaVuSans-Bold.ttf", "FreeSansBold.ttf"]}
XFADE = 0.5
def watermark(lang, W, H):
    """ভাষা অনুযায়ী লোগো — উপরে ডান কোণের দিকে, ছোট আর পরিষ্কার, প্রতিটি ফ্রেমে"""
    side = int(min(W, H) * 0.22)
    logo = Image.open(Path(__file__).parent / "drama" / f"logo_{lang}.png").convert("RGBA")
    logo.thumbnail((side, side), Image.LANCZOS)
    logo.putalpha(logo.getchannel("A").point(lambda a: int(a * 0.95)))
    gap = int(min(W, H) * 0.035)
    return logo, (W - logo.width - gap, gap * 2 if H > W else gap)


def font(lang, size):
    if not features.check("raqm"):
        raise RuntimeError("raqm নেই — বাংলা/হিন্দি যুক্তাক্ষর ভেঙে যাবে")
    for name in FONTS[lang]:
        for p in Path("/usr/share/fonts").rglob(name):
            f = ImageFont.truetype(str(p), size)
            a, b = {"bn": ("ক", "খ"), "hi": ("क", "ख"), "en": ("a", "b")}[lang]
            if bytes(f.getmask(a)) != bytes(f.getmask(b)):  # অক্ষর না থাকলে দুটোই একই ফাঁকা বাক্স
                return f
    raise RuntimeError(f"{lang} ফন্ট নেই")


def wrap(d, text, f, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    return lines + [cur]


def chunks(text, n=8):
    words = text.split()
    parts = max(1, math.ceil(len(words) / n))
    size = math.ceil(len(words) / parts)
    return [" ".join(words[i:i + size]) for i in range(0, len(words), size)] or [""]


def make_pool():
    pool = ProcessPoolExecutor(max_workers=max(1, os.cpu_count() or 2))
    list(pool.map(abs, range(16)))  # কর্মীগুলো ffmpeg-এর আগেই চালু হোক, নইলে তারা ওর পাইপ ধরে রাখে আর ভিডিও শেষ হয় না
    return pool


def timeline(scenes, spoken, lo=62.0, hi=90.0):
    """প্রতি দৃশ্যের দৈর্ঘ্য: কথা + নীরব বিরতি; মোট যেন ৬২–৯০ সেকেন্ডে থাকে"""
    lead = [float(s.get("lead", 0.6)) for s in scenes]
    pause = [float(s.get("pause", 1.2)) for s in scenes]
    base = [max(float(s.get("min", 3.0)), lead[i] + spoken.get(i, 0) + pause[i]) for i, s in enumerate(scenes)]
    total = sum(base)
    if total < lo:
        base = [d + (lo - total) / len(base) for d in base]
    elif total > hi:
        slack = [d - (lead[i] + spoken.get(i, 0) + 0.3) for i, d in enumerate(base)]
        cut = min(1.0, (total - hi) / max(0.01, sum(x for x in slack if x > 0)))
        base = [d - max(0, slack[i]) * cut for i, d in enumerate(base)]
    return [math.ceil(d * config.FPS) / config.FPS for d in base], lead


def fit(scenes, clips, hi, work):
    """কথা বেশি লম্বা হলে বিরতি কমায় আর কথা সামান্য দ্রুত করে (সর্বোচ্চ ১.১৮ গুণ)"""
    spoken = {i: len(x) / audio.SR for i, x in clips.items()}
    need = sum(max(float(s.get("min", 3.0)), float(s.get("lead", 0.6)) + spoken.get(i, 0) + 0.3) for i, s in enumerate(scenes))
    if need <= hi or not clips:
        return scenes, clips
    scenes = [dict(s, lead=min(float(s.get("lead", 0.6)), 0.5), min=min(float(s.get("min", 3.0)), 3.0)) for s in scenes]
    total = sum(spoken.values())
    speed = min(1.18, total / max(1.0, total - (need - hi)))
    out = {}
    for i, x in clips.items():
        src, dst = work / "fit_in.wav", work / "fit_out.wav"
        audio.save(src, x * 0.8)
        audio.run("-i", src, "-af", f"atempo={speed:.3f}", dst)
        out[i] = audio.load(dst)
    return scenes, out


def make(script, lang, fmt, target, work, out_path, tts=voice.voices, pool=None, scale=1.0):
    W, H = (int(v * scale) // 2 * 2 for v in config.SIZES[fmt])
    work = Path(work)
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    scenes, cast = script["scenes"], script["cast"]
    clips, used = tts(script, lang, work)
    hi = max(target * 1.05, target + 6)
    scenes, clips = fit(scenes, clips, hi, work)
    spoken = {i: len(x) / audio.SR for i, x in clips.items()}
    durs, lead = timeline(scenes, spoken, lo=target - 2, hi=hi)
    starts = [sum(durs[:i]) for i in range(len(durs))]
    total = sum(durs)
    voices = [(clips[i], starts[i] + lead[i]) for i in clips]
    effects = []
    for i, sc in enumerate(scenes):
        for name in sc.get("sfx") or []:
            effects.append((name, starts[i], durs[i]))
    audio.mix(total, voices, effects, work / "mix.wav")
    f = font(lang, int(min(W, H) * 0.048))
    tf = font(lang, int(min(W, H) * 0.075))
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(config.FPS / 2), "-i", "-", "-i", str(work / "mix.wav"), "-r", str(config.FPS),
                            "-c:v", "libx264", "-preset", "medium", "-crf", "24", "-pix_fmt", "yuv420p",
                            "-c:a", "aac", "-b:a", "160k", "-af", "loudnorm=I=-15:TP=-1.5", "-ar", "44100",
                            "-movflags", "+faststart", "-shortest", str(out_path)], stdin=subprocess.PIPE)
    mark, spot = watermark(lang, W, H)
    prev = None
    step = 2 / config.FPS
    for i, sc in enumerate(scenes):
        d, n = durs[i], int(round(durs[i] / step))
        speech = (lead[i], lead[i] + spoken.get(i, 0))
        jobs = [(sc, cast, W, H, k * step, d, speech, k) for k in range(n)]
        frames = pool.map(film.frame, jobs, chunksize=2) if pool else map(film.frame, jobs)
        line = sc["line"].get(lang, "").strip()
        parts = chunks(line) if line else []
        weight = sum(len(p) for p in parts) or 1
        bounds, acc = [], 0
        for p in parts:
            acc += len(p)
            bounds.append(speech[0] + spoken.get(i, 0) * acc / weight)
        last = None
        for k, raw in enumerate(frames):
            t = k * step
            img = Image.frombytes("RGB", (W, H), raw)
            last = img.copy()
            if prev is not None and t < XFADE:  # আগের দৃশ্য মিলিয়ে যায়
                img = Image.blend(prev, img, t / XFADE)
            if i == 0 and t < 1.0:
                img = Image.blend(Image.new("RGB", (W, H)), img, t)
            fade = min(1.0, (t - (d - 1.8)) / 1.6) if i == len(scenes) - 1 and t > d - 1.8 else 0.0
            if fade:  # শেষে ছবি কালো হয়, লোগো থেকে যায়
                img = Image.blend(img, Image.new("RGB", (W, H)), fade)
            img.paste(mark, spot, mark)
            if parts and speech[0] <= t < speech[1] + 0.4 and fade < 0.5:
                rows = wrap(ImageDraw.Draw(img), parts[next((j for j, b in enumerate(bounds) if t < b), len(parts) - 1)], f, W * 0.86)
                film.text(img, rows, f, 0.80 if H > W else 0.87)
            if i == 0 and t < 3.5:
                film.text(img, wrap(ImageDraw.Draw(img), script["title"][lang], tf, W * (0.86 if H > W else 0.68)), tf, 0.22 if H > W else 0.13, "#ffe3a8")
            enc.stdin.write(img.tobytes())
        prev = last
    enc.stdin.close()
    if enc.wait():
        raise RuntimeError("ভিডিও এনকোড ব্যর্থ")
    info = check(out_path, W, H, total)
    info["voice"] = used
    shutil.rmtree(work)
    return info


def check(path, W, H, expected):
    """ভিডিও সত্যিই তৈরি হয়েছে কিনা — না হলে 'তৈরি' বলা হবে না"""
    p = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
                       capture_output=True, text=True)
    d = json.loads(p.stdout or "{}")
    v = next((s for s in d.get("streams", []) if s["codec_type"] == "video"), None)
    a = next((s for s in d.get("streams", []) if s["codec_type"] == "audio"), None)
    dur = float(d.get("format", {}).get("duration", 0))
    size = Path(path).stat().st_size
    if not v or not a or v["width"] != W or v["height"] != H or abs(dur - expected) > 2 or size < 50_000:
        raise RuntimeError(f"ভিডিও যাচাই ব্যর্থ: {W}x{H}, {dur:.1f}s/{expected:.1f}s, {size} বাইট")
    return {"duration": round(dur, 1), "resolution": f"{W}x{H}", "bytes": size}
