"""দৃশ্যের বিবরণ (JSON) → নড়াচড়াসহ ছবি (ফ্রেম)।

বিবরণের ধাঁচ (সব জায়গা ০–১ ভগ্নাংশে, ০,০ = ওপর-বাঁ কোণ):
{
 "bg": "kitchen", "night": false, "camera": "wide|medium|close", "focus": [0.5, 0.6],
 "people": [{"who": "hero", "pose": "scared", "x": 0.4, "size": "big", "flip": false, "face": "",
             "depth": "none|knee|waist|chest|neck", "move": [0.2, 0]}],
 "items":  [{"what": "fire", "x": 0.7, "y": "ground|counter|0.45", "size": "medium", "flip": false,
             "move": [0, 0], "at": 0.0, "front": false, "in_hand": false}],
 "marks":  [{"type": "cross|tick|warn|pulse|arrow|label|bubble|number", "x": 0.5, "y": 0.4,
             "text": "", "to": [0.7, 0.5], "at": 0.3}]
}
"""
import io
import math
import os
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from . import kit, people

PEOPLE_H = {"vertical": {"big": 0.50, "medium": 0.38, "small": 0.25}, "horizontal": {"big": 0.64, "medium": 0.48, "small": 0.30}}
ITEM_U = {"small": 0.9, "medium": 1.4, "big": 2.1}
DEPTH = {"none": 0.0, "knee": 0.25, "waist": 0.48, "chest": 0.66, "neck": 0.8}
ZOOM = {"wide": 1.0, "medium": 1.12, "close": 1.32}
# হাতে ধরা যায় শুধু এগুলো (টেবিল, গাড়ি ইত্যাদি হাতে নয়)
HANDHELD = {"phone", "phone_share", "torch", "whistle", "knife", "watch", "water_bottle", "glass_water", "cloth", "wet_cloth",
            "extinguisher", "stick", "rope", "umbrella", "bucket", "helmet", "life_ring", "first_aid_box", "ice", "diya"}
UNDER_POSES = {"cover_head", "hold_on", "crouch", "kneel"}


def _num(v, default, lo=-0.5, hi=1.5):
    try:
        return max(lo, min(hi, float(v)))
    except (TypeError, ValueError):
        return default


def _pair(v, default=(0.0, 0.0)):
    if isinstance(v, (list, tuple)) and len(v) == 2:
        return (_num(v[0], default[0], -1, 1), _num(v[1], default[1], -1, 1))
    return default


def sanitize(spec, vertical=True, headline=""):
    """মডেলের ভুল নাম/সংখ্যা ঠিক করা — রেন্ডার যেন কখনো না আটকায়। ফেরত: (spec, সতর্কবার্তা)"""
    warn = []
    s = spec if isinstance(spec, dict) else {}
    out = {"bg": s.get("bg") if s.get("bg") in kit.BGS else "studio", "night": bool(s.get("night")),
           "camera": s.get("camera") if s.get("camera") in ZOOM else "wide",
           "focus": list(_pair(s.get("focus"), (0.5, 0.55))), "people": [], "items": [], "marks": []}
    if s.get("bg") not in kit.BGS:
        warn.append(f"অজানা পটভূমি '{s.get('bg')}' → studio")
    for p in (s.get("people") or [])[:4]:
        if not isinstance(p, dict):
            continue
        pose = p.get("pose") if p.get("pose") in people.POSES else "stand"
        if p.get("pose") not in people.POSES:
            warn.append(f"অজানা ভঙ্গি '{p.get('pose')}' → stand")
        out["people"].append({
            "who": p.get("who") if p.get("who") in people.STYLES else "hero", "pose": pose,
            "x": _num(p.get("x"), 0.5, 0.05, 0.95), "size": p.get("size") if p.get("size") in ("big", "medium", "small") else "big",
            "flip": bool(p.get("flip")), "face": p.get("face") if p.get("face") in people.FACES else "",
            "depth": p.get("depth") if p.get("depth") in DEPTH else "none", "move": list(_pair(p.get("move"))),
            "y": _num(p.get("y"), None, 0.3, 1.0) if p.get("y") not in (None, "", "ground") else None})
    for it in (s.get("items") or [])[:8]:
        if not isinstance(it, dict):
            continue
        if it.get("what") not in kit.ITEMS:
            warn.append(f"অজানা জিনিস '{it.get('what')}' বাদ")
            continue
        y = it.get("y")
        if y not in ("ground", "counter"):
            y = _num(y, None, 0.05, 1.0)
            if y is None:
                y = "ground"
        if it["what"] in ("sun", "cloud_rain", "lightning"):  # আকাশের জিনিস কখনো মাটিতে নয়
            y = 0.2
        in_hand = bool(it.get("in_hand")) and it["what"] in HANDHELD
        if it.get("in_hand") and not in_hand:
            warn.append(f"'{it['what']}' হাতে ধরা যায় না → মাটিতে")
        out["items"].append({"what": it["what"], "x": _num(it.get("x"), 0.7, -0.2, 1.2), "y": y,
                             "size": it.get("size") if it.get("size") in ITEM_U else "medium", "flip": bool(it.get("flip")),
                             "move": list(_pair(it.get("move"))), "at": _num(it.get("at"), 0.0, 0, 0.9),
                             "front": bool(it.get("front")), "in_hand": in_hand})
    # টেবিলের নিচে আশ্রয়: টেবিল বড় আর সামনে, মানুষ মাঝারি — যাতে সত্যিই নিচে দেখায়
    for it in out["items"]:
        if it["what"] == "table":
            for p in out["people"]:
                if p["pose"] in UNDER_POSES and abs(p["x"] - it["x"]) < 0.18:
                    it["size"], it["front"], it["y"] = "medium", True, "ground"
                    it["x"] = min(0.62, max(0.38, it["x"]))
                    p["x"] = it["x"]
                    p["size"] = "small" if vertical else "medium"
                    out["camera"] = "wide"
    head_words = set(str(headline).replace(":", " ").replace("!", " ").split())
    for m in (s.get("marks") or [])[:6]:
        if not isinstance(m, dict) or m.get("type") not in kit.MARKS:
            continue
        if m["type"] == "label" and head_words:
            words = set(str(m.get("text", "")).replace(":", " ").replace("!", " ").split())
            if words and len(words & head_words) >= max(1, len(words) - 1):
                warn.append(f"লেবেল '{m.get('text')}' ওপরের লেখারই পুনরাবৃত্তি → বাদ")
                continue
        out["marks"].append({"type": m["type"], "x": _num(m.get("x"), 0.5, 0.05, 0.95), "y": _num(m.get("y"), 0.45, 0.25, 0.95),
                             "text": str(m.get("text") or "")[:24], "to": list(_pair(m.get("to"), (0.6, 0.6))),
                             "at": _num(m.get("at"), 0.2, 0, 0.9)})
    if not out["people"] and not out["items"]:
        out["people"].append({"who": "hero", "pose": "explain", "x": 0.5, "size": "big", "flip": False, "face": "",
                              "depth": "none", "move": [0, 0], "y": None})
        warn.append("দৃশ্যে কিছু ছিল না → নায়ক বোঝাচ্ছে")
    return out, warn


def _pop(t, at, dur=0.35):
    x = (t - at) / dur
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    e = x * x * (3 - 2 * x)
    return e + 0.25 * math.sin(x * math.pi) * (1 - x)


def _ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def svg(spec, W, H, t, dur):
    vert = H > W
    gy = kit.ground_y(W, H)
    u0 = min(W, H) / 1080
    prog = _ease(t / max(dur, 0.1))
    body = [kit.bg(spec["bg"], W, H, t, spec.get("night"))]
    # মানুষের অবস্থান আগে হিসাব (হাতে জিনিস আর জলের জন্য)
    ppl = []
    for p in spec["people"]:
        hfrac = PEOPLE_H["vertical" if vert else "horizontal"][p["size"]]
        s = hfrac * H / 1030
        x = (p["x"] + p["move"][0] * prog) * W
        y = (p["y"] * H if p["y"] else gy) + p["move"][1] * prog * H
        ppl.append((p, x, y, s))
    heads0 = [people.head_point(x, y, s, p["pose"], p["who"]) for p, x, y, s in ppl]
    back, front = [], []
    for it in spec["items"]:
        k = _pop(t, it["at"] * dur)
        if k <= 0:
            continue
        g, anchor = kit.item(it["what"], t)
        u = ITEM_U[it["size"]] * u0
        if it["in_hand"] and ppl:  # নায়কের হাতে (নায়ক না থাকলে প্রথম জনের)
            p0, x0, y0, s0 = next((q for q in ppl if q[0]["who"] == "hero"), ppl[0])
            x, y = people.hand_point(x0, y0, s0, p0["pose"], p0["flip"])
            u *= 0.55
            anchor = "center"
        else:
            x = (it["x"] + it["move"][0] * prog) * W
            if it["y"] == "ground":
                y = gy
            elif it["y"] == "counter":
                y = kit.counter_top(W, H)
            else:
                y = it["y"] * H
            y += it["move"][1] * prog * H
            if anchor == "center":  # ভাসমান জিনিস (১১২, সূর্য…) কারও মুখের ওপর পড়লে পাশে সরানো
                for hx, hy, r in heads0:
                    if math.hypot(x - hx, y - hy) < r + 150 * u:
                        x = hx + (1 if hx < W / 2 else -1) * (r + 170 * u)
                        x = min(W - 140 * u, max(140 * u, x))
        sx = -u if it["flip"] else u
        dy = 150 if anchor == "center" else 0
        el = f'<g transform="translate({x:.1f} {y:.1f}) scale({sx * k:.4f} {u * k:.4f}) translate(0 {dy})">{g}</g>'
        (front if it["front"] or it["in_hand"] else back).append(el)
    body += back
    water = kit.WATERY.get(spec["bg"])
    for p, x, y, s in sorted(ppl, key=lambda q: q[2]):
        d = DEPTH[p["depth"]]
        body.append(people.person(x, y, s, p["who"], p["pose"], t, p["face"] or None, p["flip"], d,
                                  speaking=p["who"] == spec.get("speaker") and t < spec.get("speech", dur)))
        if d > 0:
            wl = y - d * 1030 * s
            col = water or "#3b86b8"
            if spec["bg"] == "quicksand":
                body.append(f'<path d="M 0 {H} V {wl:.0f} H {W} V {H} Z" fill="{col}" opacity="0.96"/>'
                            f'<ellipse cx="{x:.0f}" cy="{wl:.0f}" rx="{230 * s + 40:.0f}" ry="{40 * s + 10:.0f}" fill="#9a7448"/>'
                            f'<ellipse cx="{x:.0f}" cy="{wl:.0f}" rx="{150 * s + 20:.0f}" ry="{22 * s + 6:.0f}" fill="{col}"/>')
            else:
                body.append(kit.water_surface(W, H, wl, t, col, 0.88))
    body += front
    if spec.get("rain"):  # বৃষ্টির দৃশ্যে মেঘলা আলো আর বৃষ্টি
        body.append(f'<rect width="{W}" height="{H}" fill="#1d2b45" opacity="0.28"/>' + kit._rain(W, H, t, 130, 0.6))
    # ক্যামেরা: ধীরে কাছে যাওয়া
    z = ZOOM[spec["camera"]] * (1 + 0.04 * prog)
    fx, fy = spec["focus"][0] * W, spec["focus"][1] * H
    scene = f'<g transform="translate({fx:.1f} {fy:.1f}) scale({z:.4f}) translate({-fx:.1f} {-fy:.1f})">{"".join(body)}</g>'
    def cam(px, py):  # ক্যামেরার জুমের সঙ্গে চিহ্নের জায়গাও মেলে
        return fx + (px - fx) * z, fy + (py - fy) * z
    heads = []
    for p, x, y, s in ppl:
        hx, hy, r = people.head_point(x, y, s, p["pose"], p["who"])
        hx, hy = cam(hx, hy)
        heads.append((hx, hy, r * z))
    marks = []
    for m in spec["marks"]:
        k = _pop(t, m["at"] * dur)
        mx, my = cam(m["x"] * W, m["y"] * H)
        if m["type"] != "pulse":  # চিহ্ন কারও মুখের ওপর পড়লে পাশে সরানো
            for hx, hy, r in heads:
                if math.hypot(mx - hx, my - hy) < r * 1.7:
                    side = 1 if hx < W / 2 else -1
                    mx = min(W * 0.88, max(W * 0.12, hx + side * r * 2.6))
                    my = max(H * 0.3, min(H * 0.7, my))
        to = cam(m["to"][0] * W, m["to"][1] * H)
        marks.append(kit.mark(m["type"], mx, my, u0, t, k, m["text"], to))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            f'{scene}{"".join(marks)}</svg>')


def subtitle_y(spec, W, H):
    """সাবটাইটেল কোথায় বসবে (ভগ্নাংশ): কারও মুখ নিচের দিকে থাকলে লেখা একটু ওপরে, যাতে মুখ না ঢাকে"""
    vert = H > W
    base = 0.775 if vert else 0.86
    gy = kit.ground_y(W, H)
    for p in spec.get("people", []):
        s = PEOPLE_H["vertical" if vert else "horizontal"][p["size"]] * H / 1030
        y = p["y"] * H if p.get("y") else gy
        _, hy, r = people.head_point(p["x"] * W, y, s, p["pose"], p["who"])
        if abs(hy - base * H) < r + H * 0.06:
            return 0.6 if vert else 0.7
    return base


def to_png(svg_text, w=None):
    cmd = ["rsvg-convert"] + (["-w", str(w)] if w else [])
    return subprocess.run(cmd, input=svg_text.encode("utf-8"), capture_output=True, check=True).stdout


def still(spec, W, H, dur, frac=0.6, small=360):
    """যাচাইয়ের জন্য একটা ছোট JPEG"""
    from PIL import Image
    png = to_png(svg(spec, W, H, dur * frac, dur), w=small if W < H else int(small * 16 / 9))
    im = Image.open(io.BytesIO(png)).convert("RGB")
    b = io.BytesIO()
    im.save(b, "JPEG", quality=82)
    return b.getvalue()


def _job(args):
    spec, W, H, t, dur, path = args
    people.STYLES.update(spec.get("styles", {}))  # প্রতি গল্পের নিজস্ব চরিত্র (আলাদা প্রসেসেও)
    from PIL import Image
    png = to_png(svg(spec, W, H, t, dur))
    Image.open(io.BytesIO(png)).convert("RGB").save(path, "JPEG", quality=88)
    return path


def render_scene(spec, W, H, dur, n_frames, out_dir, fps=24, step=1, pool=None):
    """n_frames-টা ফ্রেম f00001.jpg… লেখে। step=2 হলে প্রতি দ্বিতীয় ফ্রেম আঁকে, মাঝেরটা একই ছবি (সময় বাঁচে)।"""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    jobs = [(spec, W, H, i / fps, dur, str(out / f"f{i + 1:05d}.jpg")) for i in range(0, n_frames, step)]
    if pool:
        list(pool.map(_job, jobs, chunksize=4))
    else:
        for j in jobs:
            _job(j)
    if step > 1:
        for i in range(n_frames):
            p = out / f"f{i + 1:05d}.jpg"
            if not p.exists():
                src = out / f"f{(i // step) * step + 1:05d}.jpg"
                os.link(src, p)
    return n_frames


def make_pool():
    return ProcessPoolExecutor(max_workers=max(1, os.cpu_count() or 2))
