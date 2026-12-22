"""মানুষ আঁকা — একটাই কঙ্কাল, পোশাক আর ভঙ্গি বদলায়।

নায়ক (লাল জ্যাকেট) সবসময় একই দেখায়, কারণ তার নকশা এখানে স্থির — Gemini শুধু ভঙ্গি আর জায়গা বলে।
স্থানীয় মাপ: পা মাটিতে (y=0), মাথার ওপর প্রায় y=-1030; উচ্চতা ~১০৩০ একক।
"""
import math

STYLES = {
    # নাম: (উপরের পোশাক, গাঢ়, নিচের পোশাক, গাঢ়, ধরন, চুল, ত্বক)
    "hero":   dict(top="#d62828", top_d="#9e1b1b", low="#2d4a7c", low_d="#203760", kind="jacket", hair="short", skin="#b9805a"),
    "man":    dict(top="#2e8b57", top_d="#1f6340", low="#5b5048", low_d="#3f3732", kind="shirt", hair="short2", skin="#a8714c"),
    "woman":  dict(top="#7b3fa0", top_d="#562a72", low="#e9d7b5", low_d="#c4b08c", kind="kurta", hair="long", skin="#c08a63"),
    "doctor": dict(top="#f4f4f4", top_d="#bdbdbd", low="#3f5f8a", low_d="#2c4566", kind="coat", hair="short2", skin="#9c6844"),
    "police": dict(top="#b59b5e", top_d="#8a7444", low="#b59b5e", low_d="#8a7444", kind="uniform", hair="cap", skin="#a8714c"),
    "elder":  dict(top="#f1ead8", top_d="#c9bfa6", low="#f1ead8", low_d="#c9bfa6", kind="kurta", hair="grey", skin="#b07a55"),
    "child":  dict(top="#f2b705", top_d="#c08f00", low="#3a6fb0", low_d="#2a5288", kind="tshirt", hair="short", skin="#c08a63"),
}

# ভঙ্গি: arm = (কাঁধের কোণ, কনুইয়ের কোণ), leg = (কোমরের কোণ, হাঁটুর কোণ); ০ = সোজা নিচে, ধনাত্মক = শরীরের বাইরে
POSES = {
    "stand":      dict(armL=(12, 8), armR=(12, 8)),
    "scared":     dict(armL=(35, -150), armR=(35, -150), face="scared", shake=1),
    "look_around": dict(armL=(14, 10), armR=(14, 10), face="scared", look=1),
    "calm":       dict(armL=(22, -128), armR=(22, -128), face="calm", eyes="closed", breathe=1),
    "phone":      dict(armL=(12, 8), armR=(140, -215), face="serious", phone=1),
    "point":      dict(armL=(12, 8), armR=(95, -5), face="serious"),
    "explain":    dict(armL=(40, -70), armR=(40, -70), face="calm", talk=1),
    "no":         dict(armL=(12, 8), armR=(70, -150), face="serious", nod="no"),
    "yes":        dict(armL=(12, 8), armR=(40, -150), face="happy", nod="yes", thumb=1),
    "wave":       dict(armL=(12, 8), armR=(150, -15), face="happy", wave=1),
    "hands_up":   dict(armL=(160, 10), armR=(160, 10), face="scared", wave2=1),
    "think":      dict(armL=(25, -140), armR=(12, 8), face="serious", look=1),
    "cough":      dict(armL=(12, 8), armR=(35, -158), face="scared", eyes="closed", shake=1),
    "walk":       dict(armL=(12, 8), armR=(12, 8), walk=1),
    "run":        dict(armL=(30, -70), armR=(30, -70), face="scared", run=1),
    "crouch":     dict(armL=(150, -145), armR=(150, -145), legL=(62, -128), legR=(62, -128), dy=250, face="scared"),
    "cover_head": dict(armL=(150, -264), armR=(150, -264), legL=(62, -128), legR=(62, -128), dy=270, face="scared"),
    "kneel":      dict(armL=(35, -40), armR=(35, -40), legL=(62, -128), legR=(62, -128), dy=250, face="serious"),
    "hold_on":    dict(armL=(150, -264), armR=(75, 25), legL=(62, -128), legR=(62, -128), dy=270, face="serious"),
    "sit":        dict(armL=(45, 25), armR=(50, 20), face="serious", sit=1),
    "sit_hurt":   dict(armL=(45, 25), armR=(30, -120), face="scared", sit=1),
    "lie_float":  dict(armL=(95, 0), armR=(95, 0), legL=(14, 0), legR=(14, 0), face="calm", rot=-82),
    "lie_hurt":   dict(armL=(40, 0), armR=(40, 0), legL=(8, 0), legR=(8, 0), face="scared", eyes="closed", rot=-90),
    "hold":       dict(armL=(12, 8), armR=(40, -80), face="serious", hold=1),
    "cover_mouth": dict(armL=(12, 8), armR=(156, -220), face="serious", cloth=1),
    "touch":      dict(armL=(12, 8), armR=(80, -15), face="serious"),
    "crawl":      dict(armL=(90, 90), armR=(-90, -90), legL=(90, -90), legR=(-90, 90), face="serious", rot=-90, rot_t=(45, 195), crawl=1),
    "roll":       dict(armL=(160, -150), armR=(160, -150), legL=(8, 0), legR=(8, 0), face="scared", eyes="closed", rot=-90, roll=1),
    "push":       dict(armL=(60, -40), armR=(60, -40), face="serious", lean=6),
    "carry":      dict(armL=(30, -100), armR=(30, -100), face="serious"),
    "happy":      dict(armL=(150, -30), armR=(150, -30), face="happy", wave2=1),
}
PEOPLE = list(STYLES)
POSE_NAMES = list(POSES)
FACES = ["calm", "scared", "serious", "happy", "sad"]


def darken(hexc, k=0.82):
    h = hexc.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % (int(r * k), int(g * k), int(b * k))


def chain(origin, angles, lens, sx):
    x, y = origin
    pts = [(x, y)]
    a = 0.0
    for ang, ln in zip(angles, lens):
        a += ang
        r = math.radians(a)
        x += sx * math.sin(r) * ln
        y += math.cos(r) * ln
        pts.append((x, y))
    return pts


def _poly(pts):
    return "M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y in pts)


def _limb(pts, color, dark, w):
    d = _poly(pts)
    return (f'<path d="{d}" stroke="{dark}" stroke-width="{w + 8}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="{d}" stroke="{color}" stroke-width="{w}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')


def _face(kind, eyes, t, look=0.0):
    o = []
    blink = eyes == "closed" or (t % 3.1) < 0.12
    lx = look * 6
    for ex in (-36, 36):
        if blink:
            o.append(f'<path d="M {ex - 16} -905 Q {ex} -896 {ex + 16} -905" stroke="#2a1a12" stroke-width="5" fill="none" stroke-linecap="round"/>')
        else:
            pr = 7 if kind == "scared" else 9
            o.append(f'<ellipse cx="{ex}" cy="-906" rx="16" ry="{14 if kind == "scared" else 12}" fill="#fff"/>'
                     f'<circle cx="{ex + lx:.1f}" cy="-905" r="{pr}" fill="#2a1a12"/>'
                     f'<circle cx="{ex + 3 + lx:.1f}" cy="-908" r="2.5" fill="#fff"/>')
    if kind == "scared":
        o.append('<path d="M -52 -940 L -20 -948 M 20 -948 L 52 -940" stroke="#1b1210" stroke-width="7" stroke-linecap="round"/>'
                 '<ellipse cx="0" cy="-858" rx="13" ry="17" fill="#5a1f1f"/>')
    elif kind == "happy":
        o.append('<path d="M -52 -936 Q -36 -944 -20 -936 M 20 -936 Q 36 -944 52 -936" stroke="#1b1210" stroke-width="7" fill="none" stroke-linecap="round"/>'
                 '<path d="M -30 -868 Q 0 -836 30 -868 Z" fill="#5a1f1f"/><path d="M -24 -866 L 24 -866" stroke="#fff" stroke-width="6"/>')
    elif kind == "serious":
        o.append('<path d="M -52 -934 L -20 -930 M 20 -930 L 52 -934" stroke="#1b1210" stroke-width="7" stroke-linecap="round"/>'
                 '<path d="M -18 -860 L 18 -860" stroke="#5a1f1f" stroke-width="6" stroke-linecap="round"/>')
    elif kind == "sad":
        o.append('<path d="M -52 -930 L -20 -940 M 20 -940 L 52 -930" stroke="#1b1210" stroke-width="7" stroke-linecap="round"/>'
                 '<path d="M -20 -852 Q 0 -866 20 -852" stroke="#5a1f1f" stroke-width="6" fill="none" stroke-linecap="round"/>')
    else:
        o.append('<path d="M -52 -934 Q -36 -940 -20 -934 M 20 -934 Q 36 -940 52 -934" stroke="#1b1210" stroke-width="7" fill="none" stroke-linecap="round"/>'
                 '<path d="M -20 -864 Q 0 -850 20 -864" stroke="#5a1f1f" stroke-width="6" fill="none" stroke-linecap="round"/>')
    o.append('<path d="M -4 -892 Q -10 -878 2 -876" stroke="#00000033" stroke-width="4" fill="none" stroke-linecap="round"/>')
    return "".join(o)


def _hair(kind, skin):
    if kind == "long":
        return ('<path d="M -102 -900 Q -110 -1015 0 -1018 Q 110 -1015 102 -900 L 112 -760 Q 80 -740 70 -790 Q 90 -900 60 -960 '
                'Q 0 -940 -60 -960 Q -90 -900 -70 -790 Q -80 -740 -112 -760 Z" fill="#1b1210"/>'
                '<circle cx="0" cy="-952" r="5" fill="#c81d25"/>')
    if kind == "grey":
        return ('<path d="M -98 -900 Q -104 -1000 0 -1004 Q 104 -1000 98 -900 Q 92 -950 60 -966 Q 0 -990 -60 -966 Q -92 -950 -98 -900 Z" fill="#d9d9d9"/>'
                '<path d="M -40 -900 h 30 M 10 -900 h 30" stroke="#444" stroke-width="4"/>'
                '<circle cx="-36" cy="-905" r="24" fill="none" stroke="#444" stroke-width="4"/>'
                '<circle cx="36" cy="-905" r="24" fill="none" stroke="#444" stroke-width="4"/>')
    if kind == "cap":
        return ('<path d="M -100 -930 Q -96 -1030 0 -1030 Q 96 -1030 100 -930 Z" fill="#6b5a2e"/>'
                '<path d="M -110 -930 L 130 -930 Q 120 -910 -110 -918 Z" fill="#4a3e1f"/>'
                '<circle cx="0" cy="-985" r="16" fill="#e6c34a"/>')
    if kind == "short2":
        return ('<path d="M -98 -905 Q -100 -1012 0 -1012 Q 100 -1012 98 -905 Q 90 -960 40 -972 Q -20 -950 -70 -970 Q -94 -950 -98 -905 Z" fill="#2b1d14"/>')
    return ('<path d="M -98 -900 Q -104 -1010 -10 -1016 Q 70 -1030 104 -960 Q 108 -930 98 -900 '
            'Q 92 -950 60 -968 Q 0 -945 -60 -966 Q -92 -950 -98 -900 Z" fill="#1b1210"/>'
            '<path d="M -30 -1012 Q 20 -1050 70 -1008 Q 30 -1020 -30 -1012 Z" fill="#1b1210"/>')


def _torso(st, sc):
    top, dark, kind = st["top"], st["top_d"], st["kind"]
    bottom = -380 if kind in ("kurta", "coat") else -452
    o = [f'<g transform="translate(0 -635) scale({sc:.3f}) translate(0 635)">',
         f'<path d="M -118 -790 Q -132 -640 -{116 if bottom < -400 else 124} {bottom} L {116 if bottom < -400 else 124} {bottom} '
         f'Q 132 -640 118 -790 Q 0 -820 -118 -790 Z" fill="{top}" stroke="{dark}" stroke-width="8"/>',
         f'<path d="M 30 -800 Q 60 -640 70 {bottom - 3} L 112 {bottom} Q 132 -640 118 -790 Z" fill="{dark}" opacity="0.3"/>']
    if kind == "jacket":
        o.append('<path d="M 0 -800 L 0 -455" stroke="#f2f2f2" stroke-width="7"/>'
                 '<rect x="-112" y="-478" width="224" height="26" rx="10" fill="#8a1717"/>'
                 '<path d="M -48 -812 L 0 -770 L 48 -812" fill="none" stroke="#ef4b4b" stroke-width="16" stroke-linejoin="round"/>'
                 '<path d="M -96 -640 L -60 -640 M 60 -640 L 96 -640" stroke="#fff" stroke-width="6" opacity="0.8"/>')
    elif kind in ("shirt", "uniform"):
        o.append(f'<path d="M -40 -812 L 0 -760 L 40 -812" fill="#fff" stroke="{dark}" stroke-width="6"/>'
                 + "".join(f'<circle cx="0" cy="{y}" r="7" fill="{dark}"/>' for y in (-720, -650, -580, -510)))
        if kind == "uniform":
            o.append('<rect x="-100" y="-480" width="200" height="22" fill="#3b2f17"/><rect x="40" y="-735" width="50" height="40" rx="6" fill="#8a7444"/>')
    elif kind == "kurta":
        o.append(f'<path d="M -30 -812 L 0 -740 L 30 -812" fill="none" stroke="{dark}" stroke-width="6"/>'
                 f'<path d="M -100 -420 Q 0 -400 100 -420" stroke="{dark}" stroke-width="6" fill="none"/>')
    elif kind == "coat":
        o.append('<path d="M -50 -812 L 0 -700 L 50 -812" fill="#3f8fd2"/>'
                 '<path d="M -50 -812 L -10 -600 M 50 -812 L 10 -600" stroke="#bdbdbd" stroke-width="8" fill="none"/>'
                 '<path d="M -60 -790 Q -80 -650 -20 -640 Q 30 -640 30 -700" stroke="#333" stroke-width="7" fill="none"/>'
                 '<circle cx="30" cy="-700" r="12" fill="#777"/>')
    elif kind == "tshirt":
        o.append('<path d="M -40 -812 Q 0 -770 40 -812" fill="none" stroke="#c08f00" stroke-width="8"/>'
                 '<circle cx="0" cy="-640" r="40" fill="#fff" opacity="0.7"/>')
    o.append('</g>')
    return "".join(o)


def person(x, y, s, who="hero", pose="stand", t=0.0, face=None, flip=False, depth=0.0, speaking=False):
    """x, y: পায়ের জায়গা (পিক্সেল), s: মাপ (১ = ১০৩০ পিক্সেল লম্বা)। depth: জলে/কাদায় ডোবা (০–১, শরীরের ভগ্নাংশ)"""
    st = STYLES.get(who, STYLES["hero"])
    p = dict(POSES.get(pose, POSES["stand"]))
    fk = face or p.get("face", "calm")
    eyes = p.get("eyes", "open")
    sit = p.get("sit")
    dy = 340 if sit else p.get("dy", 0)
    bob = 0 if (sit or p.get("rot")) else math.sin(t * 2.2) * 4
    if p.get("run"):
        bob = -abs(math.sin(t * 9)) * 24
    up = dy + bob
    g = []
    if not p.get("rot") and depth <= 0.02:
        g.append(f'<ellipse cx="{120 if sit else 0}" cy="6" rx="{330 if sit else 190}" ry="34" fill="#000" opacity="0.18"/>')
    # পা
    if sit:
        legR = chain((55, -130), (90, 0), (230, 240), 1)
        legL = chain((-55, -130), (75, -150), (230, 240), -1)
    else:
        hipy = -470 + dy
        aL, aR = p.get("legL", (4, 0)), p.get("legR", (4, 0))
        if p.get("walk") or p.get("run"):
            k = 9 if p.get("run") else 5
            amp = 75 if p.get("run") else 45
            ph = math.sin(t * k)
            aL = (4 + max(0, ph) * amp * 0.25, -max(0, ph) * amp)     # এক পা ওঠে, অন্যটা মাটিতে
            aR = (4 + max(0, -ph) * amp * 0.25, -max(0, -ph) * amp)
        lens = p.get("leglens", (230, 240))
        legR = chain((55, hipy), aR, lens, 1)
        legL = chain((-55, hipy), aL, lens, -1)
    shoe = "#262626"
    for lg in (legL, legR):
        g.append(_limb(lg, st["low"], st["low_d"], 84))
        fx, fy = lg[-1]
        side = 1 if fx >= 0 else -1
        if sit and lg is legR:
            g.append(f'<ellipse cx="{fx + 30:.1f}" cy="{fy - 10:.1f}" rx="38" ry="58" fill="{shoe}"/>')
        else:
            g.append(f'<ellipse cx="{fx + side * 16:.1f}" cy="{fy + 2:.1f}" rx="62" ry="30" fill="{shoe}"/>'
                     f'<rect x="{fx + side * 16 - 58:.1f}" y="{fy - 2:.1f}" width="116" height="10" rx="5" fill="#eee"/>')
    # উপরের শরীর
    br = (math.sin(t * 1.6) + 1) / 2 if p.get("breathe") else 0
    lean = p.get("lean", 0)
    shake = math.sin(t * 40) * 3 if p.get("shake") else 0
    g.append(f'<g transform="translate({shake:.1f} {up:.1f}) rotate({lean} 0 -470)">')
    g.append(_torso(st, 1 + br * 0.03))
    g.append(f'<rect x="-30" y="-835" width="60" height="50" rx="12" fill="{darken(st["skin"])}"/>')
    tilt = 0.0
    if p.get("nod") == "no":
        tilt = math.sin(t * 8) * 9
    look = math.sin(t * 1.3) if p.get("look") else 0
    if p.get("look"):
        tilt = look * 5
    ny = math.sin(t * 7) * 6 if p.get("nod") == "yes" else 0
    g.append(f'<g transform="translate(0 {ny:.1f}) rotate({tilt:.1f} 0 -820)">')
    sk = st["skin"]
    g.append(f'<ellipse cx="-94" cy="-892" rx="16" ry="24" fill="{sk}" stroke="#00000022" stroke-width="4"/>'
             f'<ellipse cx="94" cy="-892" rx="16" ry="24" fill="{sk}" stroke="#00000022" stroke-width="4"/>'
             f'<ellipse cx="0" cy="-895" rx="94" ry="104" fill="{sk}"/>')
    talk = p.get("talk") and (int(t * 6) % 2 == 0)
    g.append(_face("happy" if talk and fk == "calm" else fk, eyes, t, look))
    if speaking:  # কথা বলার সময় ঠোঁট নড়ে
        op = abs(math.sin(t * 11)) * (0.6 + 0.4 * abs(math.sin(t * 3.7)))
        g.append(f'<ellipse cx="0" cy="-858" rx="24" ry="{6 + 20 * op:.1f}" fill="{sk}"/>'
                 f'<ellipse cx="0" cy="-860" rx="18" ry="{3 + 15 * op:.1f}" fill="#5a1f1f"/>')
    g.append(_hair(st["hair"], sk))
    g.append('</g>')
    # হাত
    aL, aR = list(p["armL"]), list(p["armR"])
    if p.get("wave"):
        aR[1] = -15 + math.sin(t * 9) * 22
    if p.get("wave2"):
        aL[1] = 10 + math.sin(t * 9) * 20
        aR[1] = 10 - math.sin(t * 9) * 20
    if p.get("nod") == "no":
        aR[1] = -150 + math.sin(t * 8) * 25
    if p.get("run"):
        sw = math.sin(t * 9) * 40
        aL[0], aR[0] = 30 + sw, 30 - sw
    if p.get("walk"):
        sw = math.sin(t * 5) * 14
        aL[0], aR[0] = 10 + sw, 10 - sw
    if p.get("talk"):
        aL[1] = -70 + math.sin(t * 4) * 15
        aR[1] = -70 - math.sin(t * 4) * 15
    armL = chain((-105, -770), aL, (170, 160), -1)
    armR = chain((105, -770), aR, (170, 160), 1)
    for ar in (armL, armR):
        g.append(_limb(ar, st["top"], st["top_d"], 60))
        hx, hy = ar[-1]
        g.append(f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="31" fill="{sk}" stroke="#00000033" stroke-width="5"/>')
    if p.get("thumb"):
        hx, hy = armR[-1]
        g.append(f'<rect x="{hx - 10:.1f}" y="{hy - 62:.1f}" width="20" height="44" rx="10" fill="{sk}" stroke="#00000033" stroke-width="4"/>')
    if p.get("phone"):
        hx, hy = armR[-1]
        g.append(f'<g transform="translate({hx:.1f} {hy:.1f}) rotate(18)">'
                 '<rect x="-30" y="-120" width="60" height="120" rx="12" fill="#1c1c1c"/>'
                 '<rect x="-23" y="-110" width="46" height="96" rx="6" fill="#5fc8ff"/></g>'
                 f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="31" fill="{sk}" stroke="#00000033" stroke-width="5"/>')
        wv = (t * 3) % 1
        for j in range(3):
            r = 40 + j * 28 + wv * 20
            g.append(f'<path d="M {hx + 60 + r * 0.5:.0f} {hy - 110 - r * 0.6:.0f} a {r:.0f} {r:.0f} 0 0 1 0 {r * 1.2:.0f}" '
                     f'stroke="#ffffff" stroke-width="7" fill="none" opacity="{0.9 - j * 0.25:.2f}"/>')
    g.append('</g>')
    body = "".join(g)
    if p.get("cloth"):
        hx, hy = armR[-1]
        body = body[:-len('</g>')] + (f'<g transform="translate({shake:.1f} {up:.1f})"><rect x="{hx - 60:.1f}" y="{hy - 70:.1f}" width="110" height="80" rx="14" '
                                      f'fill="#6fb7e6" stroke="#3b86b8" stroke-width="6" transform="rotate(-12 {hx:.1f} {hy:.1f})"/></g>') + '</g>'
    if p.get("rot"):
        tx, ty = p.get("rot_t", (45, 360))
        if p.get("roll"):
            tx += math.sin(t * 2.5) * 60
        if p.get("crawl"):
            tx += -t * 40
        body = f'<g transform="translate({tx:.1f} {ty}) rotate({p["rot"]} 0 -470)">{body}</g>'
    if st.get("small") or who == "child":
        s *= 0.66
    sx = -s if flip else s
    out = f'<g transform="translate({x:.1f} {y:.1f}) scale({sx:.4f} {s:.4f})">{body}</g>'
    return out


def head_point(x, y, s, pose="stand", who="hero"):
    """মাথার মাঝখান আর ব্যাসার্ধ (পিক্সেল) — চিহ্ন যাতে মুখ না ঢাকে"""
    p = POSES.get(pose, POSES["stand"])
    if p.get("rot"):
        return x - 470 * s, y - 120 * s, 120 * s
    if STYLES.get(who, {}).get("small") or who == "child":
        s *= 0.66
    dy = 340 if p.get("sit") else p.get("dy", 0)
    return x, y + (-895 + dy) * s, 125 * s


def hand_point(x, y, s, pose="hold", flip=False):
    """হাতে জিনিস ধরার জায়গা (পিক্সেল) — 'hold' ভঙ্গির ডান হাত"""
    p = POSES.get(pose, POSES["hold"])
    hx, hy = chain((105, -770), p["armR"], (170, 160), 1)[-1]
    hy += p.get("dy", 0)
    return x + (-hx if flip else hx) * s, y + hy * s
