"""এক ভাষা + এক ফরম্যাট = একটা MP4। তারপর ফাইল যাচাই।"""
import json
import math
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, features

from . import audio, config
from .draw2d import render

FONTS = {"bn": ["NotoSansBengali-Bold.ttf", "NotoSansBengali-Regular.ttf", "FreeSerif.ttf"], "hi": ["NotoSansDevanagari-Bold.ttf", "FreeSerifBold.ttf"],
         "en": ["NotoSans-Bold.ttf", "DejaVuSans-Bold.ttf", "FreeSansBold.ttf"]}
FADE = 0.3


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


def chunks(text, lines=2, per=7):
    words = text.split()
    n = lines * per // 2 + 2
    return [" ".join(words[i:i + n]) for i in range(0, len(words), n)] or [""]


def caption(img, text, f, y_frac):
    W, H = img.size
    d = ImageDraw.Draw(img)
    rows = wrap(d, text, f, W * 0.86)
    lh = int(f.size * 1.4)
    y = int(H * y_frac) - lh * len(rows) // 2
    for r in rows:
        d.text((W / 2, y), r, font=f, fill="white", stroke_width=max(4, f.size // 9), stroke_fill="black", anchor="mm")
        y += lh


def styles_of(script):
    looks = {"man": ("shirt", "short2"), "woman": ("kurta", "long"), "child": ("tshirt", "short"), "elder": ("kurta", "grey")}
    out = {}
    for c in script["characters"]:
        kind, hair = looks.get(c.get("type"), looks["man"])
        if c.get("gender") == "f" and c.get("type") in ("child", "elder"):
            kind, hair = "kurta", "long" if c["type"] == "child" else "grey"
        top, low = (c.get(k) if str(c.get(k, "")).startswith("#") and len(c[k]) == 7 else d
                    for k, d in (("top", "#2e8b57"), ("bottom", "#3a4a6b")))
        out[c["id"]] = dict(top=top, top_d=darken(top), low=low, low_d=darken(low), kind=kind, hair=hair,
                            skin="#b9805a", small=c.get("type") == "child")
    return out


def darken(h):
    return "#" + "".join(f"{int(int(h[i:i + 2], 16) * 0.72):02x}" for i in (1, 3, 5))


def scene_spec(scene, styles, speech, vertical):
    """render.sanitize শুধু বাঁধা চরিত্র চেনে — তাই আগে নিবন্ধন করা হয়"""
    render.people.STYLES.update(styles)
    spec, warn = render.sanitize(scene.get("visual"), vertical)
    spk = scene["speaker"]
    if spk != "narrator" and not any(p["who"] == spk for p in spec["people"]):
        spec["people"].append({"who": spk, "pose": "explain", "x": 0.5, "size": "big", "flip": False, "face": "",
                               "depth": "none", "move": [0, 0], "y": None})
    spec.update(styles=styles, speaker=spk, speech=speech, rain=scene.get("sfx") in ("rain", "thunder"))
    return spec


def make(script, lang, fmt, target, work, out_path, tts=audio.speak, pool=None, scale=1.0):
    W, H = (int(v * scale) // 2 * 2 for v in config.SIZES[fmt])
    vertical = H > W
    work = Path(work)
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    chars = {c["id"]: c for c in script["characters"]}
    styles = styles_of(script)
    scenes = script["scenes"]
    # ১) কণ্ঠ
    voices = []
    for i, sc in enumerate(scenes):
        c = chars.get(sc["speaker"])
        p = work / f"v{i:02d}.mp3"
        voices.append((p, tts(sc["line"][lang], lang, c["gender"] if c else "m", c["type"] if c else "narrator", p)))
    # ২) চাওয়া দৈর্ঘ্যের কাছে আনা: গতি সামান্য (০.৯২–১.১৫), বাকিটা বিরতিতে
    spoken = sum(d for _, d in voices)
    gap = 0.45
    tempo = max(0.92, min(1.15, spoken / max(1.0, target - gap * len(voices))))
    pad = max(gap, min(2.0, (target - spoken / tempo) / len(voices)))
    f = font(lang, int(min(W, H) * 0.052))
    tf = font(lang, int(min(W, H) * 0.062))
    segs = []
    for i, (sc, (vp, d)) in enumerate(zip(scenes, voices)):
        speech = d / tempo
        n = math.ceil((speech + pad) * config.FPS)
        dur = n / config.FPS
        spec = scene_spec(sc, styles, speech, vertical)
        fd = work / f"s{i:02d}"
        render.render_scene(spec, W, H, dur, n, fd, fps=config.FPS, step=2, pool=pool)
        parts = chunks(sc["line"][lang])
        y = render.subtitle_y(spec, W, H)
        total = sum(len(p) for p in parts)
        bounds, acc = [], 0
        for p in parts:
            acc += len(p)
            bounds.append(speech * acc / total)
        edit = work / f"e{i:02d}"
        edit.mkdir()
        fade_n = int(FADE * config.FPS)
        for k in range(n):
            img = Image.open(fd / f"f{k + 1:05d}.jpg").convert("RGB")
            t = k / config.FPS
            if t < speech:
                caption(img, parts[next(j for j, b in enumerate(bounds) if t < b)], f, y)
            if i == 0 and t < 3:
                caption(img, script["title"][lang], tf, 0.14)
            edge = min(k, n - 1 - k)  # দৃশ্য বদল: হালকা ফেড
            if edge < fade_n:
                img = img.point(lambda v, a=0.25 + 0.75 * edge / fade_n: int(v * a))
            img.save(edit / f"f{k + 1:05d}.jpg", quality=88)
        audio.bed(sc.get("mood"), sc.get("sfx"), dur, work / f"bed{i:02d}.wav")
        seg = work / f"seg{i:02d}.mp4"
        audio.run("-framerate", config.FPS, "-i", edit / "f%05d.jpg", "-i", vp, "-i", work / f"bed{i:02d}.wav",
                  "-filter_complex", f"[1]atempo={tempo:.4f},aresample=44100,apad[v];[v][2]amix=inputs=2:duration=shortest:normalize=0[a]",
                  "-map", "0:v", "-map", "[a]", "-t", f"{dur:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
                  "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", "-f", "matroska", seg)
        segs.append((seg, dur))
        shutil.rmtree(fd)
        shutil.rmtree(edit)
    lst = work / "list.txt"
    lst.write_text("".join(f"file '{s.resolve()}'\n" for s, _ in segs))
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    audio.run("-f", "concat", "-safe", "0", "-i", lst, "-c:v", "copy", "-af", "loudnorm=I=-15:TP=-1.5", "-ar", "44100",
              "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out_path)
    info = check(out_path, W, H, sum(d for _, d in segs))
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
