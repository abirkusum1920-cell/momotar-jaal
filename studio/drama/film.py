"""দৃশ্য-তালিকা → ফ্রেম: ধীর ক্যামেরা, ফিল্মের রং, দানা, লেখা।"""
import subprocess

import numpy as np
from PIL import Image, ImageDraw

from . import art, sets

SIZES = {"wide": (1920, 1500), "medium": (1300, 1050), "close": (760, 620)}  # (খাড়া ছবির উচ্চতা, চওড়ার)


def focus_point(scene, cast):
    cam = scene.get("camera") or {}
    actors = scene.get("actors") or []
    on = cam.get("on")
    if "x" in cam:
        return cam["x"] * 1080, cam.get("y", 1000)
    for a in actors:
        if a["who"] == on:
            return art.head_xy(a.get("x", 0.5) * 1080, cast[on], a.get("pose", "stand"))
    for p in scene.get("props") or []:
        if p["what"] == on:
            return p.get("x", 0.5) * 1080, {"photo": p.get("y") or 640, "clock": p.get("y") or 420}.get(on, art.FLOOR - 120)
    if actors:
        a = actors[0]
        return art.head_xy(a.get("x", 0.5) * 1080, cast[a["who"]], a.get("pose", "stand"))
    return 540, 1000


def view(scene, cast, W, H, p):
    """ক্যামেরার জানালা (x, y, চওড়া, উঁচু) — p: ০→১"""
    cam = scene.get("camera") or {}
    size = cam.get("shot") if cam.get("shot") in SIZES else "medium"
    vert = H > W
    vh = SIZES[size][0 if vert else 1]
    move = cam.get("move", "in")
    ease = p * p * (3 - 2 * p)
    vh *= 1.06 - 0.12 * ease if move == "in" else 0.94 + 0.12 * ease if move == "out" else 1.0
    vh = min(vh, 2100)
    vw = vh * W / H
    if size == "wide":
        cx, cy = 540, 1000 if vert else 1060
    else:
        fx, fy = focus_point(scene, cast)
        cx, cy = fx, fy + vh * (0.10 if size == "close" else 0.17)
    if move in ("left", "right"):
        cx += (ease - 0.5) * 160 * (1 if move == "right" else -1)
    if vert and vw <= 1080:
        cx = min(1080 - vw / 2, max(vw / 2, cx))
    cy = min(2150 - vh / 2, max(-150 + vh / 2, cy))
    return cx - vw / 2, cy - vh / 2, vw, vh


def svg(scene, cast, W, H, t, dur, speech):
    time = scene.get("time", "evening")
    p = min(1.0, t / max(dur, 0.1))
    door = scene.get("door_open", 0)
    body = [sets.background(scene.get("set", "home"), time, t, door)]
    back = [q for q in scene.get("props") or [] if not q.get("front")]
    for q in back:
        body.append(sets.prop(q["what"], q.get("x", 0.5) * 1080, t, cast.get(q.get("photo_of")), q.get("y")))
    speaker = scene.get("speaker")
    for a in scene.get("actors") or []:
        look = dict(cast[a["who"]])
        look["photo_of"] = cast.get(a.get("photo_of"))
        look["tear"] = a.get("tear")
        talk = 0.0
        if a["who"] == speaker and speech[0] <= t < speech[1] and not scene.get("off_screen"):
            talk = abs(np.sin(t * 11)) * (0.55 + 0.45 * abs(np.sin(t * 3.1)))
        x = (a.get("x", 0.5) + a.get("move", 0) * p) * 1080
        body.append(art.person(x, look, a.get("pose", "stand"), a.get("face", scene.get("emotion", "calm")), t, float(talk),
                               a.get("flip", False), a.get("prop", ""), a.get("bruise", False), size=a.get("size", 1.0)))
    for q in scene.get("props") or []:
        if q.get("front"):
            body.append(sets.prop(q["what"], q.get("x", 0.5) * 1080, t, cast.get(q.get("photo_of")), q.get("y")))
    x, y, vw, vh = view(scene, cast, W, H, p)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}"><svg width="{W}" height="{H}" viewBox="{x:.1f} {y:.1f} {vw:.1f} {vh:.1f}" preserveAspectRatio="xMidYMid slice">'
            + "".join(body) + "</svg>" + sets.weather(time, W, H, t) + "</svg>")


# সময় অনুযায়ী রং: (রঙের গাঢ়তা, গুণক)
GRADE = {"memory": (0.62, (1.10, 1.00, 0.80)), "night": (0.62, (0.72, 0.80, 1.02)), "snow": (0.55, (0.90, 0.96, 1.08)),
         "rain": (0.60, (0.88, 0.94, 1.04)), "evening": (0.74, (1.04, 0.95, 0.86)), "day": (0.72, (1.00, 0.97, 0.92))}
_cache = {}


def _overlays(W, H):
    if (W, H) not in _cache:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = ((xx / W - 0.5) ** 2 + (yy / H - 0.5) ** 2) * 2
        vig = (1 - 0.55 * np.clip(r - 0.08, 0, 1))[..., None]
        rg = np.random.default_rng(3)
        grain = [np.repeat(np.repeat(rg.normal(0, 4, (H // 2, W // 2)), 2, 0), 2, 1).astype(np.float32)[..., None] for _ in range(6)]
        _cache[(W, H)] = vig.astype(np.float32), grain
    return _cache[(W, H)]


def grade(img, time, k):
    W, H = img.size
    vig, grain = _overlays(W, H)
    a = np.asarray(img, np.float32)
    sat, tint = GRADE.get(time, GRADE["evening"])
    lum = (a @ np.array([0.299, 0.587, 0.114], np.float32))[..., None]
    a = (lum + (a - lum) * sat) * np.array(tint, np.float32)
    a = a * vig + grain[0]
    return np.clip(a, 0, 255).astype(np.uint8)


def frame(job):
    """একটা ফ্রেম → RGB বাইট (আলাদা প্রসেসেও চলে)"""
    scene, cast, W, H, t, dur, speech, k = job
    png = subprocess.run(["rsvg-convert"], input=svg(scene, cast, W, H, t, dur, speech).encode(), capture_output=True, check=True).stdout
    import io
    img = Image.open(io.BytesIO(png)).convert("RGB")
    return grade(img, scene.get("time", "evening"), k).tobytes()


def text(img, rows, font, y_frac, fill="#fff6e6"):
    W, H = img.size
    d = ImageDraw.Draw(img)
    lh = int(font.size * 1.45)
    y = int(H * y_frac) - lh * len(rows) // 2
    for r in rows:
        d.text((W / 2, y), r, font=font, fill=fill, stroke_width=max(3, font.size // 10), stroke_fill="#120c0a", anchor="mm")
        y += lh
