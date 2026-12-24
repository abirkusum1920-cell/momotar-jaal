"""আবেগের ২ডি ছবি: চরিত্র, মুখভাব, ঘর, জিনিস। সব মাপ দৃশ্য-জগতে (চওড়া ১০৮০, উঁচু ১৯২০, মেঝে y=1560)।"""
import math

FLOOR = 1560
SKIN = "#c68e6a"
FACES = ["calm", "happy", "sad", "cry", "worried", "confused", "tired", "surprised"]
POSES = ["stand", "walk", "run", "hug", "ring", "phone", "hold", "wipe", "reach", "sit_chair", "sit_floor", "lie", "bow", "open_arms", "pull_bag", "kneel_hug"]
AGES = {"child": (0.60, 1.22), "young": (0.95, 1.0), "adult": (1.0, 1.0), "old": (0.91, 1.03)}  # (মাপ, মাথা)


def shade(c, k):
    r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
    f = lambda v: max(0, min(255, int(v * k if k <= 1 else v + (255 - v) * (k - 1))))
    return f"#{f(r):02x}{f(g):02x}{f(b):02x}"


def path(d, fill="none", stroke="none", w=0, extra=""):
    s = f' stroke="{stroke}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"' if stroke != "none" else ""
    return f'<path d="{d}" fill="{fill}"{s} {extra}/>'


def ell(x, y, rx, ry, fill, extra=""):
    return f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{fill}" {extra}/>'


def rect(x, y, w, h, fill, r=0, extra=""):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{fill}" {extra}/>'


def elbow(sx, sy, tx, ty, a, b, side):
    """দুই হাড়ের হাত: কাঁধ থেকে হাতের লক্ষ্য — কনুই কোথায়"""
    dx, dy = tx - sx, ty - sy
    d = max(1.0, min(math.hypot(dx, dy), a + b - 0.1))
    base = math.atan2(dy, dx)
    ang = math.acos(max(-1, min(1, (a * a + d * d - b * b) / (2 * a * d))))
    ex, ey = sx + a * math.cos(base - side * ang), sy + a * math.sin(base - side * ang)
    k = d / (math.hypot(dx, dy) or 1)
    return (ex, ey), (sx + dx * k, sy + dy * k)


# ------------------------------------------------------------------ মুখ
def face(look, emo, t, talk, bruise):
    """মাথার মাঝখান (0,0), ব্যাসার্ধ ~100"""
    skin, age, fem = look.get("skin", SKIN), look["age"], look["gender"] == "f"
    hair = look.get("hair") or {"old": "#c9c6c2", "adult": "#1d1512"}.get(age, "#1d1512")
    line = shade(skin, 0.55)
    o = []
    if fem:  # পিছনের চুল / খোঁপা
        o.append(ell(0, -10, 118, 124, hair))
        o.append(ell(72, -92, 48, 40, shade(hair, 0.9)) if age in ("old", "adult") else path("M -108 0 Q -140 150 -84 196 L -50 60 Z M 108 0 Q 140 150 84 196 L 50 60 Z", hair))
    o += [ell(-92, 8, 16, 26, shade(skin, 0.92)), ell(92, 8, 16, 26, shade(skin, 0.92))]
    o.append(path("M -90 -18 C -92 -112 92 -112 90 -18 C 90 46 56 98 0 108 C -56 98 -90 46 -90 -18 Z", skin))
    o.append(path("M 30 -86 C 100 -50 98 50 30 100 C 64 40 68 -30 30 -86 Z", shade(skin, 0.86), extra='opacity="0.6"'))
    blink = (t + look.get("seed", 0)) % 3.7 < 0.13
    lid = {"tired": 0.45, "sad": 0.72, "cry": 0.2, "happy": 0.7, "worried": 1.05, "surprised": 1.2}.get(emo, 0.92)
    for sx in (-1, 1):
        x = sx * 38
        if emo in ("sad", "cry", "worried"):
            brow = f"M {x - sx * 24} -44 Q {x} -40 {x + sx * 24} -27"
        elif emo == "confused":
            brow = f"M {x - 24} {-36 - sx * 9} Q {x} {-48 - sx * 6} {x + 24} {-38 - sx * 6}"
        elif emo == "surprised":
            brow = f"M {x - 24} -46 Q {x} -60 {x + 24} -46"
        else:
            brow = f"M {x - 24} -36 Q {x} -46 {x + 24} -37"
        o.append(path(brow, stroke=shade(hair, 0.8) if age != "old" else "#8d8984", w=7 if not fem else 5))
        if blink or emo == "cry":
            o.append(path(f"M {x - 21} -6 Q {x} {8 if emo != 'happy' else -16} {x + 21} -6", stroke="#2a1a14", w=6))
        else:
            h = 15 * lid
            o.append(path(f"M {x - 23} -4 Q {x} {-4 - 2 * h:.1f} {x + 23} -4 Q {x} {-4 + 1.5 * h:.1f} {x - 23} -4 Z", "#f7f1ea"))
            o += [ell(x, -4, 10, min(10, h), "#3a2215"), ell(x, -4, 5, min(5, h), "#0c0705"), ell(x + 4, -8, 3, 3, "#fff")]
            o.append(path(f"M {x - 24} -4 Q {x} {-6 - 2 * h:.1f} {x + 24} -4", stroke="#231510", w=5))
            if emo in ("sad", "worried", "tired"):
                o.append(ell(x, 8, 17, 3.5, "#cfe6ff", 'opacity="0.55"'))
    o.append(path("M -2 0 Q -13 34 -2 39 Q 8 43 14 36", stroke=line, w=4))
    mouth = "#6b2a26"
    if talk > 0.08:
        o.append(ell(0, 66, 19 + 5 * talk, 4 + 17 * talk, mouth))
        o.append(path(f"M -14 {64 - 9 * talk:.1f} L 14 {64 - 9 * talk:.1f}", stroke="#eee3da", w=4))
    elif emo == "happy":
        o.append(path("M -34 56 Q 0 98 34 56 Q 0 68 -34 56 Z", mouth) + path("M -24 61 Q 0 68 24 61", stroke="#f4ebe2", w=6))
    elif emo == "cry":
        q = math.sin(t * 23) * 2.5
        o.append(path(f"M -28 {76 + q:.1f} Q 0 {46 - q:.1f} 28 {76 + q:.1f} Q 0 {66:.1f} -28 {76 + q:.1f} Z", mouth, mouth, 3))
    elif emo in ("sad", "worried", "tired"):
        o.append(path("M -23 72 Q 0 56 23 72", stroke=mouth, w=6))
    elif emo in ("surprised", "confused"):
        o.append(ell(0, 68, 11, 13 if emo == "surprised" else 7, mouth))
    else:
        o.append(path("M -22 64 Q 0 74 22 64", stroke=mouth, w=6))
    if age == "old":
        for d in ("M -44 -70 Q 0 -80 44 -70", "M -30 -56 Q 0 -63 30 -56", "M -68 -2 l -14 -7", "M -68 8 l -14 3",
                  "M 68 -2 l 14 -7", "M 68 8 l 14 3", "M -30 40 Q -44 60 -40 78", "M 30 40 Q 44 60 40 78", "M -52 14 Q -38 24 -22 15", "M 52 14 Q 38 24 22 15"):
            o.append(path(d, stroke=line, w=3, extra='opacity="0.55"'))
    if emo == "cry" or look.get("tear"):
        for k, sx in enumerate((-1, 1)):
            x = sx * 40
            o.append(path(f"M {x} 6 Q {x + sx * 10} 44 {x + sx * 4} 80", stroke="#d6ecff", w=6, extra='opacity="0.65"'))
            p = (t * 0.75 + k * 0.45) % 1
            o.append(ell(x + sx * 7, 16 + 105 * p, 7, 11, "#e4f3ff", f'opacity="{0.95 * (1 - p * 0.6):.2f}"'))
    # সামনের চুল
    if fem:
        o.append(path("M -96 -4 C -112 -132 112 -132 96 -4 C 80 -62 46 -82 0 -84 C -46 -82 -80 -62 -96 -4 Z", hair))
        o.append(path("M 0 -112 L 0 -84", stroke="#a5262a" if look.get("married", True) and age != "child" else shade(skin, 1.0), w=5))
        if age != "child":
            o.append(ell(0, -58, 6, 6, "#a5262a"))
    else:
        o.append(path("M -92 -16 C -110 -138 100 -142 96 -14 C 82 -64 52 -74 18 -68 C -10 -92 -66 -84 -92 -16 Z", hair))
        if age == "old":
            o.append(path("M -90 -6 L -84 34 M 90 -6 L 84 34", stroke=hair, w=12))
    if look.get("glasses"):
        o.append(path("M -66 -18 h 52 v 32 h -52 Z M 14 -18 h 52 v 32 h -52 Z M -14 -8 h 28 M -66 -8 l -24 -6 M 66 -8 l 24 -6", stroke="#4a3b30", w=5))
    if bruise:
        o.append(ell(34, -60, 26, 19, "#7b2e52", 'opacity="0.72"') + ell(31, -62, 13, 9, "#b23b4a", 'opacity="0.85"'))
    return "".join(o)


# ------------------------------------------------------------------ শরীর
def person(x, look, pose="stand", emo="calm", t=0.0, talk=0.0, flip=False, prop="", bruise=False, y=FLOOR, size=1.0):
    scale, head = AGES[look["age"]]
    s = scale * size
    col = look.get("color", "#8c5a6b")
    dark, lite = shade(col, 0.68), shade(col, 1.18)
    skin = look.get("skin", SKIN)
    fem, age = look["gender"] == "f", look["age"]
    cloth = look.get("cloth") or ("saree" if fem and age in ("adult", "old") else "frock" if fem else "shirt")
    low = look.get("low", "#38404f")
    breathe = math.sin(t * 1.7) * 4
    sob = math.sin(t * 9) * 5 if emo == "cry" else 0
    step = math.sin(t * (9 if pose == "run" else 4.6)) if pose in ("walk", "run", "pull_bag") else 0
    sit = pose in ("sit_chair", "sit_floor", "kneel_hug")
    drop = {"sit_chair": 150, "sit_floor": 330, "bow": 300, "kneel_hug": 250}.get(pose, 0)
    hy, sy = -440 + drop, -760 + drop + breathe + sob  # কোমর, কাঁধ
    hunch = 34 if age == "old" else 0
    if pose == "bow":
        sy, hunch = sy + 95, 0
    hx_off = 0
    o = []
    shoe = "#241c1a"
    # পা
    if pose in ("sit_floor", "bow", "kneel_hug"):
        o.append(path(f"M -150 -40 Q 0 {hy - 60} 150 -40 Q 0 30 -150 -40 Z", low if cloth not in ("saree", "frock") else dark))
    elif pose == "sit_chair":
        for sx in (-1, 1):
            o.append(path(f"M {sx * 44} {hy} L {sx * 74} {hy + 60} L {sx * 66} -20", stroke=low, w=74))
            o.append(ell(sx * 72, -8, 50, 22, shoe))
    elif cloth != "saree":
        for sx in (-1, 1):
            f = step * sx
            kx, fx, fy = sx * 46 + f * 34, sx * 52 + f * 74, -max(0, f) * 44
            o.append(path(f"M {sx * 44} {hy} L {kx:.0f} {hy / 2:.0f} L {fx:.0f} {fy - 18:.0f}", stroke=low, w=70))
            o.append(ell(fx + sx * 12, fy - 8, 52, 23, shoe))
    else:
        for sx in (-1, 1):
            o.append(ell(sx * 48 + step * sx * 40, -10, 44, 19, skin))
    # ধড়
    if cloth == "saree":
        if not sit and pose != "bow":
            sw = step * 22
            o.append(path(f"M -88 {hy - 10} C -106 {hy + 150} {-120 + sw} -140 {-132 + sw} -24 Q {sw} 8 {132 + sw} -24 C {120 + sw} -140 106 {hy + 150} 88 {hy - 10} Z", col))
            for k in (-44, -12, 22):
                o.append(path(f"M {k} {hy + 10} Q {k + sw / 2} -220 {k * 1.4 + sw} -18", stroke=dark, w=5, extra='opacity="0.6"'))
            o.append(path(f"M {-132 + sw} -30 Q {sw} 2 {132 + sw} -30", stroke="#c9a45c", w=14))
        elif pose == "sit_chair":
            o.append(path(f"M -100 {hy - 20} Q -150 {hy + 70} -112 -40 L 112 -40 Q 150 {hy + 70} 100 {hy - 20} Z", col))
    if cloth == "frock":
        o.append(path(f"M -74 {hy - 70} L -132 {hy + 90} Q 0 {hy + 130} 132 {hy + 90} L 74 {hy - 70} Z", col))
    bottom = hy + (110 if cloth == "kurta" else 14)
    o.append(path(f"M -100 {sy + 6} Q -122 {sy + 30} -108 {sy + 110} L -86 {bottom} Q 0 {bottom + 22} 86 {bottom} L 108 {sy + 110} Q 122 {sy + 30} 100 {sy + 6} Q 0 {sy - 34} -100 {sy + 6} Z",
                  col if cloth != "saree" else shade(look.get("blouse", col), 0.82)))
    o.append(path(f"M 46 {sy - 12} Q 130 {sy + 40} 108 {sy + 110} L 86 {bottom} L 40 {bottom + 8} Z", dark, extra='opacity="0.45"'))
    if cloth == "saree":
        o.append(path(f"M 104 {sy - 2} Q 30 {sy + 130} -92 {hy - 30} L -82 {hy + 26} Q 60 {hy - 60} 112 {sy + 90} Z", col))
        o.append(path(f"M 104 {sy - 2} Q 30 {sy + 130} -92 {hy - 30}", stroke="#c9a45c", w=12))
    elif cloth in ("shirt", "uniform", "coat"):
        o.append(path(f"M -40 {sy - 14} L 0 {sy + 46} L 40 {sy - 14}", "#efe9df" if cloth != "coat" else lite))
        o.append(path(f"M 0 {sy + 50} L 0 {bottom}", stroke=dark, w=5))
        for k in (100, 165, 230):
            o.append(ell(14, sy + k, 6, 6, "#e8e0d2"))
        if cloth == "uniform":
            o.append(path(f"M 0 {sy + 40} L -16 {sy + 70} L 0 {sy + 170} L 16 {sy + 70} Z", "#7a1f2b"))
            o.append(path(f"M -92 {sy + 20} L -70 {hy - 20} M 92 {sy + 20} L 70 {hy - 20}", stroke="#3d2b1c", w=22))
    elif cloth == "kurta":
        o.append(path(f"M -30 {sy - 16} L 0 {sy + 40} L 30 {sy - 16} M 0 {sy + 40} L 0 {sy + 150}", stroke=dark, w=6))
    # হাতের লক্ষ্য
    rest = {-1: (-150, sy + 372), 1: (150, sy + 372)}
    if step:
        rest = {sx: (sx * 146 - step * sx * 40, sy + 364 - step * sx * 46) for sx in (-1, 1)}
    hands = dict(rest)
    if pose == "hug":
        hands = {-1: (60, sy + 90), 1: (-60, sy + 150)} if age != "child" else {-1: (90, sy + 140), 1: (250, sy + 40)}
    elif pose == "kneel_hug":
        hands = {-1: (170, sy + 170), 1: (290, sy + 70)}
    elif pose == "ring":
        hands[1] = (225, sy - 250) if age == "child" else (236, sy + 140 + abs(math.sin(t * 9)) * 12)
    elif pose == "phone":
        hands[1] = (124, sy - 96)
    elif pose == "hold":
        hands = {-1: (-52, sy + 170), 1: (52, sy + 170)}
    elif pose == "wipe":
        hands[1] = (262, sy + 120 + math.sin(t * 2.4) * 18)
    elif pose == "reach":
        hands[1] = (230, sy + 130 + math.sin(t * 6) * 6)
    elif pose == "open_arms":
        hands = {-1: (-300, sy + 70), 1: (300, sy + 70)}
    elif pose == "bow":
        hands = {-1: (-120, -46), 1: (120, -46)}
    elif pose == "pull_bag":
        hands[1] = (190, sy + 300)
    elif sit:
        hands = {-1: (-46, hy - 40), 1: (46, hy - 40)}
    arms = []
    for sx in (-1, 1):
        shx, shy = sx * 100, sy + 34
        tx, ty = hands[sx]
        d = math.hypot(tx - shx, ty - shy)
        up, lo = (176, 170) if d > 250 else (max(104, d * 0.72),) * 2
        both = [elbow(shx, shy, tx, ty, up, lo, side) for side in (-1, 1)]
        raised = ty < shy - 60
        (ex, ey), (hx, hy2) = max(both, key=lambda e: e[0][0] * sx if raised else e[0][1] + 0.6 * e[0][0] * sx)
        arms.append(path(f"M {shx} {shy:.0f} L {ex:.0f} {ey:.0f}", stroke=col, w=64))
        sleeve = col if cloth in ("shirt", "coat", "kurta", "uniform") else skin
        arms.append(path(f"M {ex:.0f} {ey:.0f} L {hx:.0f} {hy2:.0f}", stroke=sleeve, w=46 if sleeve == col else 36))
        arms.append(ell(hx, hy2, 29, 31, skin))
        if fem and cloth == "saree":
            arms.append(ell(hx - (hx - ex) * 0.16, hy2 - (hy2 - ey) * 0.16, 23, 23, "none", 'stroke="#c9a45c" stroke-width="8"'))
    # মাথা
    tilt = {"sad": 7, "cry": 9, "confused": -10, "tired": 8}.get(emo, 0) + math.sin(t * 1.1 + look.get("seed", 0)) * 1.4
    hcy = sy - 128 + hunch + (80 if pose == "bow" else 26 if emo in ("sad", "cry") else 0)
    neck = rect(-30, sy - 70 + hunch, 60, 90, shade(skin, 0.82), 20)
    head_svg = (f'<g transform="translate({hx_off} {hcy:.1f}) rotate({tilt:.1f} 0 90) scale({head})">'
                + face(look, emo, t, talk, bruise) + "</g>")
    if pose == "bow":  # সামনে ঝুঁকে মাথা নামানো: মাথার চাঁদি দেখা যায়
        hair = look.get("hair") or ("#c9c6c2" if age == "old" else "#1d1512")
        head_svg = (f'<g transform="translate(0 {sy + 40 + sob:.0f})">' + ell(0, 0, 104, 96, hair)
                    + path("M -60 -40 Q 0 -84 60 -40 M -70 0 Q 0 -44 70 0 M 0 -92 V -40", stroke=shade(hair, 1.25), w=8)
                    + ell(-104, 20, 16, 26, skin) + ell(104, 20, 16, 26, skin) + "</g>")
    o += [neck, head_svg] + arms
    if prop == "shoes":
        for sx in (-1, 1):
            o.append(f'<g transform="translate({sx * 38} {sy + 182}) rotate({sx * 14})">' + ell(0, 0, 40, 62, "#4a2e1e") + ell(0, 14, 22, 30, "#23150d")
                     + path("M -20 -22 L 20 -10 M 20 -22 L -20 -10", stroke="#d8c7a8", w=5) + "</g>")
    elif prop == "photo":
        o.append(f'<g transform="translate(0 {sy + 165}) scale(0.62)">{photo(look.get("photo_of"), t)}</g>')
    elif prop == "phone":
        o.append(rect(104, sy - 158, 44, 94, "#191919", 12))
    body = "".join(o)
    if pose == "lie":  # মেঝেতে কাত হয়ে শোয়া
        body = f'<g transform="translate(390 -130) rotate(-84)">{body}</g>'
    sx_ = -s if flip else s
    shadow = ell(x, y + 6, (470 if pose == "lie" else 180) * s, 30, "#000", 'opacity="0.28"')
    return shadow + f'<g transform="translate({x:.1f} {y:.1f}) scale({sx_:.3f} {s:.3f})">{body}</g>'


def head_xy(x, look, pose, y=FLOOR, size=1.0):
    """ক্যামেরার জন্য মাথার আনুমানিক জায়গা"""
    s = AGES[look["age"]][0] * size
    if pose == "lie":
        return x - 366 * s, y - 215 * s
    drop = {"sit_chair": 150, "sit_floor": 330, "bow": 470, "kneel_hug": 250}.get(pose, 0)
    return x, y - (888 - drop) * s


def photo(look, t=0.0):
    """বাঁধানো ছবি (মাঝখান 0,0; ৩০০×৩৬০)"""
    o = rect(-150, -180, 300, 360, "#6b4426", 10) + rect(-128, -158, 256, 316, "#d9c6a0")
    if look:
        o += path("M -110 158 Q -100 60 0 60 Q 100 60 110 158 Z", look.get("color", "#35577a"))
        o += f'<g transform="translate(0 -26) scale(0.82)">{face(look, "happy", 0.5, 0, False)}</g>'
    return o + path("M -128 -158 L 40 -158 L -128 90 Z", "#ffffff", extra='opacity="0.12"')
