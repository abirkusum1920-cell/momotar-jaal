"""পটভূমি আর আলাদা জিনিস। পটভূমি x=-900..1980 পর্যন্ত আঁকা, যাতে চওড়া ছবিও ভরে।"""
import math

from .art import FLOOR, ell, path, photo, rect, shade

SETS = {
    "home": "inside an old Indian home: cracked warm wall, window, shelf",
    "doorway": "inside the home next to the wooden front door with a doorbell (door is on the right, x=0.82)",
    "doorstep": "outside the house: the front door from outside, small steps, plants",
    "bedroom": "dim bedroom with cot and window",
    "kitchen": "simple kitchen with stove and utensils",
    "courtyard": "village courtyard with tulsi plant, huts and trees",
    "street": "quiet lane with houses and a lamp post",
    "airport": "airport glass wall with a plane outside, cold light",
    "city_abroad": "foreign city skyline with tall towers and cold snow",
    "office": "modern office with glass window and desk",
    "hospital": "plain hospital ward",
    "station": "railway platform with a waiting train",
    "field": "open field under a big sky",
}
TIMES = ["day", "evening", "night", "memory", "snow", "rain"]
PROPS = {"suitcase": "suitcase with wheels", "chair": "wooden chair (put behind a sitting actor at the same x)", "shoes": "old pair of child's shoes on the floor",
         "photo": "framed photo on the wall (photo_of = cast id)", "diya": "oil lamp", "phone": "mobile phone ringing on a stool",
         "table": "small table", "clock": "wall clock", "letter": "letter on the floor", "schoolbag": "school bag on the floor"}
SKY = {"day": ("#9cc4dd", "#e8d9bf"), "evening": ("#57496e", "#e89a62"), "night": ("#0f1530", "#2e3658"),
       "memory": ("#e2b06a", "#f6dfae"), "snow": ("#8d9cae", "#d5dce3"), "rain": ("#4d5866", "#8b96a0")}


def grad(i, c1, c2):
    return f'<defs><linearGradient id="{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient></defs>'


def glow(i, x, y, r, c, op):
    return (f'<defs><radialGradient id="{i}"><stop offset="0" stop-color="{c}" stop-opacity="{op}"/><stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient></defs>'
            + ell(x, y, r, r, f"url(#{i})"))


def window(x, y, w, h, time):
    top, bot = SKY[time]
    return (grad("win", top, bot) + rect(x - 18, y - 18, w + 36, h + 36, "#5a3a26", 8) + rect(x, y, w, h, "url(#win)")
            + ell(x + w * 0.72, y + h * 0.24, 34, 34, "#f3ead2", 'opacity="0.9"')
            + path(f"M {x + w / 2} {y} v {h} M {x} {y + h / 2} h {w}", stroke="#5a3a26", w=14)
            + path(f"M {x - 30} {y - 30} Q {x + 60} {y + h * 0.5} {x - 30} {y + h + 30} Z M {x + w + 30} {y - 30} Q {x + w - 60} {y + h * 0.5} {x + w + 30} {y + h + 30} Z", "#8a3f3a"))


def door(x, time, opening=0.0):
    o = rect(x - 190, 600, 380, FLOOR - 600, "#3e2616", 6)
    if opening > 0:
        top, bot = SKY[time]
        o += grad("doorlight", shade(top, 1.3), shade(bot, 1.3)) + rect(x - 165, 625, 330, FLOOR - 625, "url(#doorlight)")
    w = 330 * (1 - 0.72 * opening)
    o += rect(x - 165, 625, w, FLOOR - 625, "#7a4b2a")
    for yy, hh in ((670, 330), (1060, 420)):
        o += rect(x - 165 + w * 0.12, yy, w * 0.76, hh, "none", 6, 'stroke="#5b341b" stroke-width="10"')
    o += ell(x - 165 + w * 0.88, 1070, 16, 16, "#d8b25a")
    o += rect(x - 285, 900, 62, 92, "#e9dfc8", 10) + ell(x - 254, 946, 17, 17, "#b03a2e")
    return o


def tree(x, y, s, c="#4f6b3a"):
    return (rect(x - 22 * s, y - 260 * s, 44 * s, 260 * s, "#5b4030") + ell(x, y - 340 * s, 150 * s, 140 * s, c)
            + ell(x - 100 * s, y - 270 * s, 100 * s, 90 * s, shade(c, 0.85)) + ell(x + 100 * s, y - 280 * s, 105 * s, 95 * s, shade(c, 1.1)))


def house(x, y, w, h, wall, time):
    lit = "#ffd27a" if time in ("evening", "night") else "#6d7f8c"
    return (rect(x, y - h, w, h, wall) + path(f"M {x - 30} {y - h} L {x + w / 2} {y - h - w * 0.35} L {x + w + 30} {y - h} Z", "#8b4a36")
            + rect(x + w * 0.16, y - h * 0.68, w * 0.24, h * 0.26, lit) + rect(x + w * 0.6, y - h * 0.5, w * 0.24, h * 0.5, "#4a2e1e"))


def background(name, time, t, opening=0.0):
    top, bot = SKY.get(time, SKY["day"])
    o = []
    indoor = name in ("home", "doorway", "bedroom", "kitchen", "hospital", "office")
    if indoor:
        wall = {"home": "#b98d68", "doorway": "#b28764", "bedroom": "#8d7a78", "kitchen": "#a99274", "hospital": "#b9c3c2", "office": "#8795a3"}[name]
        if time == "memory":
            wall = shade(wall, 1.22)
        o.append(grad("wall", shade(wall, 0.72), shade(wall, 1.04)) + rect(-900, -200, 2880, FLOOR + 200, "url(#wall)"))
        floor = {"hospital": "#8f9a99", "office": "#4f5864"}.get(name, "#7a5a46")
        o.append(rect(-900, FLOOR - 90, 2880, 900, floor) + path(f"M -900 {FLOOR - 90} h 2880", stroke=shade(floor, 0.6), w=14))
        for k in range(-900, 1981, 240):
            o.append(path(f"M {k} {FLOOR - 90} L {k + (k - 540) * 0.6:.0f} 2200", stroke=shade(floor, 0.8), w=5))
        if name in ("home", "doorway", "bedroom"):
            o.append(path("M 140 240 l 30 90 l -24 60 l 34 110 M 940 180 l -40 70 l 16 90", stroke=shade(wall, 0.7), w=4, extra='opacity="0.7"'))
        if name == "home":
            o.append(window(130, 520, 330, 440, time) + rect(720, 760, 330, 22, "#5a3a26") + rect(760, 660, 60, 100, "#8b6a3c", 14) + ell(930, 728, 56, 34, "#9b5a3a"))
        if name == "doorway":
            o.append(window(70, 540, 270, 360, time) + door(885, time, opening))
        if name == "bedroom":
            o.append(window(620, 480, 320, 420, time) + rect(-80, 1270, 700, 110, "#6e4a5a", 30) + rect(-80, 1360, 700, 60, "#4a3020") + rect(-40, 1220, 200, 80, "#d8cfc4", 36))
        if name == "kitchen":
            o.append(window(100, 520, 280, 340, time) + rect(560, 1150, 620, 60, "#6b5443") + rect(580, 1210, 580, 300, "#806450") + ell(720, 1125, 80, 40, "#c9c9c9") + ell(900, 1110, 60, 55, "#a86b3a"))
        if name == "office":
            o.append(rect(90, 320, 900, 720, "#b7c9d8") + "".join(rect(120 + i * 150, 620 - (i * 97) % 220, 100, 420 + (i * 97) % 220, "#6e8298") for i in range(6))
                     + path("M 390 320 v 720 M 690 320 v 720", stroke="#4a5663", w=12) + rect(520, 1240, 620, 40, "#3c434d") + rect(560, 1280, 30, 250, "#2e343c"))
        if name == "hospital":
            o.append(window(120, 500, 300, 380, time) + rect(600, 1230, 620, 110, "#dfe5e6", 26) + rect(620, 1340, 30, 180, "#77868a"))
    else:
        o.append(grad("sky", top, bot) + rect(-900, -200, 2880, FLOOR + 200, "url(#sky)"))
        if time == "night":
            o.append("".join(ell((i * 197) % 2400 - 600, (i * 131) % 800 + 60, 3, 3, "#fff", f'opacity="{0.4 + 0.5 * abs(math.sin(t + i)):.2f}"') for i in range(60)))
        ground = {"airport": "#8c9299", "city_abroad": "#c3ccd6", "station": "#8a8078", "street": "#77706a"}.get(name, "#a58561")
        if time == "snow":
            ground = "#d9dee4"
        if name == "airport":
            o.append(rect(-900, 1120, 2880, 260, "#6c737c"))
            o.append(f'<g transform="translate({760 - t * 24:.0f} {620 - t * 12:.0f}) rotate(-8)">' + ell(0, 0, 300, 58, "#e9edf0")
                     + path("M -40 10 L 120 190 L 190 190 L 90 10 Z M -40 -20 L 90 -160 L 140 -160 L 80 -20 Z M 230 -30 L 310 -150 L 340 -150 L 310 -10 Z", "#c5ccd3")
                     + "".join(ell(-200 + i * 52, -12, 11, 13, "#56687a") for i in range(8)) + "</g>")
            o.append("".join(rect(k, 100, 26, 1330, "#49525c") for k in range(-840, 1981, 420)) + rect(-900, 1040, 2880, 22, "#49525c"))
        elif name == "city_abroad":
            for i in range(-6, 14):
                h = 520 + (i * 173) % 460
                o.append(rect(i * 170, FLOOR - 120 - h, 140, h, "#56657a" if i % 2 else "#6b7b90"))
                o.append("".join(rect(i * 170 + 24 + c * 56, FLOOR - 80 - h + r * 90, 30, 44, "#e8d9a8", extra='opacity="0.65"') for c in range(2) for r in range(int(h / 100)) if (i + r + c) % 3))
        elif name == "doorstep":
            o.append(rect(-900, 320, 2880, FLOOR - 320, shade("#c39a72", 0.75 if time in ("night", "evening") else 1.0)) + door(720, time, opening)
                     + rect(500, FLOOR - 30, 440, 40, "#8b7b6a") + tree(90, FLOOR, 1.2) + ell(1020, FLOOR - 70, 60, 80, "#4f6b3a") + rect(970, FLOOR - 50, 100, 60, "#8b4a36"))
        elif name == "station":
            o.append(rect(-900, 900, 2880, 460, "#7d3b35") + "".join(rect(k, 980, 170, 200, "#b9c6cc", 16) for k in range(-880, 1981, 250)) + rect(-900, 1360, 2880, 40, "#333"))
        else:
            o.append(path(f"M -900 1180 Q -300 1040 300 1150 T 1980 1090 V {FLOOR} H -900 Z", shade("#6f7f55", 0.55 if time in ("night", "evening") else 1.0)))
            if name == "courtyard":
                o.append(house(-60, FLOOR - 120, 420, 440, "#c9a079", time) + house(820, FLOOR - 160, 340, 360, "#b98d68", time) + tree(610, FLOOR - 130, 1.3)
                         + rect(70, FLOOR - 150, 130, 170, "#a5543a", 12) + ell(135, FLOOR - 220, 70, 90, "#4f7a38"))
            if name == "street":
                o.append("".join(house(k, FLOOR - 100, 380, 470 + (k % 3) * 40, ["#c9a079", "#9fa8a0", "#b98d68"][abs(k // 450) % 3], time) for k in range(-850, 1900, 450))
                         + rect(1000, 560, 18, FLOOR - 560, "#3a3a3e") + glow("lamp", 990, 560, 230, "#ffd98a", 0.8 if time in ("night", "evening") else 0.0))
            if name == "field":
                o.append(tree(150, FLOOR - 130, 1.0))
        o.append(rect(-900, FLOOR - 110, 2880, 900, ground))
    if time in ("evening", "memory"):
        o.append(glow("warm", 260, 640, 900, "#ffb45e", 0.38))
    return "".join(o)


def prop(name, x, t, look=None, y=None):
    if name == "suitcase":
        return (ell(x, FLOOR + 14, 120, 22, "#000", 'opacity="0.25"') + path(f"M {x - 40} {FLOOR - 270} v -90 h 80 v 90", stroke="#2c2c30", w=16)
                + rect(x - 100, FLOOR - 270, 200, 270, "#7a3b34", 26) + path(f"M {x - 45} {FLOOR - 245} v 220 M {x + 45} {FLOOR - 245} v 220", stroke="#5c2b26", w=14)
                + ell(x - 62, FLOOR + 6, 18, 18, "#222") + ell(x + 62, FLOOR + 6, 18, 18, "#222"))
    if name == "chair":
        return (rect(x - 135, FLOOR - 620, 270, 330, "#6d4327", 24) + rect(x - 100, FLOOR - 585, 200, 250, "#8a5a36", 14)
                + rect(x - 160, FLOOR - 305, 320, 55, "#7a4b2a", 16) + rect(x - 150, FLOOR - 260, 30, 270, "#5b341b") + rect(x + 120, FLOOR - 260, 30, 270, "#5b341b"))
    if name == "shoes":
        return "".join(ell(x + k, FLOOR - 8, 56, 26, "#4a2e1e") + ell(x + k + 10, FLOOR - 18, 30, 12, "#1e120b") for k in (-58, 64))
    if name == "photo":
        return f'<g transform="translate({x:.0f} {y or 640}) scale(0.9)">{photo(look, t)}</g>'
    if name == "diya":
        f = math.sin(t * 13) * 5
        return (glow("diyaglow", x, FLOOR - 70, 260, "#ffb347", 0.55) + path(f"M {x - 55} {FLOOR - 30} Q {x} {FLOOR + 30} {x + 55} {FLOOR - 30} Z", "#a5543a")
                + path(f"M {x} {FLOOR - 120 - f:.0f} Q {x + 24} {FLOOR - 55} {x} {FLOOR - 36} Q {x - 24} {FLOOR - 55} {x} {FLOOR - 120 - f:.0f} Z", "#ffd45a"))
    if name == "phone":
        sh = math.sin(t * 40) * 5 if t % 1.6 < 0.9 else 0
        return (rect(x - 90, FLOOR - 250, 180, 30, "#6d4327") + rect(x - 14, FLOOR - 220, 28, 220, "#5b341b") + rect(x - 38 + sh, FLOOR - 390, 76, 136, "#17181c", 14)
                + rect(x - 30 + sh, FLOOR - 378, 60, 106, "#8fd0ff", 6) + glow("ring", x, FLOOR - 325, 190, "#8fd0ff", 0.45))
    if name == "table":
        return rect(x - 180, FLOOR - 300, 360, 40, "#7a4b2a", 10) + rect(x - 160, FLOOR - 260, 30, 270, "#5b341b") + rect(x + 130, FLOOR - 260, 30, 270, "#5b341b")
    if name == "clock":
        a = t * 0.7
        return (ell(x, y or 420, 90, 90, "#5a3a26") + ell(x, y or 420, 74, 74, "#efe6d2")
                + path(f"M {x} {y or 420} l {52 * math.sin(a):.0f} {-52 * math.cos(a):.0f} M {x} {y or 420} l 34 8", stroke="#222", w=8))
    if name == "letter":
        return rect(x - 70, FLOOR - 40, 140, 90, "#efe6d2", 4) + path(f"M {x - 70} {FLOOR - 40} L {x} {FLOOR + 8} L {x + 70} {FLOOR - 40}", stroke="#a08c6a", w=5)
    if name == "schoolbag":
        return rect(x - 75, FLOOR - 170, 150, 170, "#2f5a86", 40) + rect(x - 45, FLOOR - 100, 90, 70, "#244666", 16)
    return ""


def weather(time, W, H, t):
    """পর্দার ওপর তুষার / বৃষ্টি (ছবির মাপে)"""
    if time == "snow":
        return "".join(ell((i * 137 + math.sin(t + i) * 30) % W, (i * 263 + t * (70 + i % 5 * 18)) % H, 3 + i % 4, 3 + i % 4, "#fff", 'opacity="0.85"') for i in range(150))
    if time == "rain":
        return "".join(path(f"M {(i * 97) % W} {(i * 211 + t * 1500) % H:.0f} l -10 40", stroke="#dcebff", w=3, extra='opacity="0.5"') for i in range(150))
    return ""
