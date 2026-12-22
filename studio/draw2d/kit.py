"""2D আঁকার ভাণ্ডার: পটভূমি, জিনিস, চিহ্ন। সব বিনা খরচে, কোড দিয়ে আঁকা — কোনো কপিরাইট নেই।

পটভূমি: bg(name, W, H, t, night) → SVG
জিনিস:  item(name, t) → স্থানীয় মাপে SVG (প্রায় ৩০০ একক চওড়া), আর কোথায় নোঙর (মাটিতে না মাঝখানে)
"""
import math

FONT = 'font-family="Poppins, FreeSans, sans-serif" font-weight="bold"'


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def ground_y(W, H):
    return H * (0.86 if H > W else 0.88)


def horizon_y(W, H):
    return H * (0.58 if H > W else 0.55)


def _grad(id_, stops, vertical=True):
    xy = 'x1="0" y1="0" x2="0" y2="1"' if vertical else 'x1="0" y1="0" x2="1" y2="0"'
    s = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops)
    return f'<linearGradient id="{id_}" {xy}>{s}</linearGradient>'


def _sky(W, H, top, bottom, gid="sky"):
    return f'<defs>{_grad(gid, [(0, top), (1, bottom)])}</defs><rect width="{W}" height="{H}" fill="url(#{gid})"/>'


def _trees(W, y, color="#3f7d34", n=9, h0=140, seed=0):
    o = []
    step = W / n
    for i in range(n + 1):
        x = i * step + ((i * 37 + seed) % 40) - 20
        h = h0 + (i * 53 + seed) % 90
        o.append(f'<rect x="{x - 8:.0f}" y="{y - h * 0.35:.0f}" width="16" height="{h * 0.36:.0f}" fill="#5b3b22"/>'
                 f'<ellipse cx="{x:.0f}" cy="{y - h * 0.5:.0f}" rx="{h * 0.45:.0f}" ry="{h * 0.5:.0f}" fill="{color}"/>')
    return "".join(o)


def _grass(W, H, y0, t, n=60, color="#2f6b1e"):
    o = []
    for i in range(n):
        gx = (i * 173) % W
        gy = y0 + 20 + (i * 97) % max(1, int(H - y0 - 20))
        sw = math.sin(t * 2 + i) * 5
        o.append(f'<path d="M {gx} {gy} q {sw - 6:.1f} -30 {sw - 10:.1f} -40 M {gx} {gy} q {sw + 4:.1f} -34 {sw + 10:.1f} -46" '
                 f'stroke="{color}" stroke-width="5" fill="none" stroke-linecap="round"/>')
    return "".join(o)


def _sun(x, y, r=80):
    return f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="#fff4b8" opacity="0.95"/>'


def _rain(W, H, t, n=90, op=0.5):
    o = []
    for i in range(n):
        x = (i * 97) % W
        y = ((i * 211) + t * 1400) % (H + 100) - 100
        o.append(f'<path d="M {x} {y:.0f} l -14 46" stroke="#cfe6ff" stroke-width="4" opacity="{op}"/>')
    return "".join(o)


def _house(x, y, w, h, wall="#e0b47a", roof="#a0412d"):
    return (f'<rect x="{x - w / 2:.0f}" y="{y - h:.0f}" width="{w:.0f}" height="{h:.0f}" fill="{wall}" stroke="#00000022" stroke-width="4"/>'
            f'<path d="M {x - w / 2 - 20:.0f} {y - h:.0f} L {x:.0f} {y - h - h * 0.6:.0f} L {x + w / 2 + 20:.0f} {y - h:.0f} Z" fill="{roof}"/>'
            f'<rect x="{x - w * 0.12:.0f}" y="{y - h * 0.55:.0f}" width="{w * 0.24:.0f}" height="{h * 0.55:.0f}" fill="#6b4226"/>'
            f'<rect x="{x + w * 0.22:.0f}" y="{y - h * 0.75:.0f}" width="{w * 0.18:.0f}" height="{w * 0.16:.0f}" fill="#9fd3ef" stroke="#6b4226" stroke-width="4"/>')


def _hut(x, y, w, h):
    return (f'<rect x="{x - w / 2:.0f}" y="{y - h:.0f}" width="{w:.0f}" height="{h:.0f}" fill="#c99a66"/>'
            f'<path d="M {x - w / 2 - 30:.0f} {y - h + 10:.0f} Q {x:.0f} {y - h * 1.9:.0f} {x + w / 2 + 30:.0f} {y - h + 10:.0f} Z" fill="#d8b35a" stroke="#a8842e" stroke-width="5"/>'
            f'<rect x="{x - w * 0.13:.0f}" y="{y - h * 0.6:.0f}" width="{w * 0.26:.0f}" height="{h * 0.6:.0f}" fill="#5b3b22"/>')


def _building(x, y, w, h, color, t=0):
    o = [f'<rect x="{x:.0f}" y="{y - h:.0f}" width="{w:.0f}" height="{h:.0f}" fill="{color}"/>']
    cols, rows = max(2, int(w / 60)), max(3, int(h / 70))
    for r in range(rows):
        for c in range(cols):
            lit = ((r * 7 + c * 3) % 5) != 0
            o.append(f'<rect x="{x + 14 + c * (w - 20) / cols:.0f}" y="{y - h + 18 + r * (h - 30) / rows:.0f}" '
                     f'width="{(w - 20) / cols - 16:.0f}" height="{(h - 30) / rows - 22:.0f}" fill="{"#ffe9a3" if lit else "#5d6b7a"}" opacity="0.9"/>')
    return "".join(o)


def _floor(W, H, y, c1, c2):
    return (f'<rect y="{y:.0f}" width="{W}" height="{H - y:.0f}" fill="{c1}"/>'
            + "".join(f'<path d="M {W / 2 + (i - 6) * 40:.0f} {y:.0f} L {W / 2 + (i - 6) * W / 5:.0f} {H}" stroke="{c2}" stroke-width="3"/>' for i in range(13)))


def _wall_window(x, y, w, h, night=False):
    sky = "#1d2b4f" if night else "#9fd8ff"
    return (f'<rect x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" fill="{sky}" stroke="#7a5a3a" stroke-width="14"/>'
            f'<path d="M {x + w / 2:.0f} {y:.0f} V {y + h:.0f} M {x:.0f} {y + h / 2:.0f} H {x + w:.0f}" stroke="#7a5a3a" stroke-width="10"/>')


# ------------------------------------------------------------------ পটভূমি
def bg_studio(W, H, t, night):
    return (f'<defs><radialGradient id="st" cx="0.5" cy="0.45" r="0.8"><stop offset="0" stop-color="#e6f4ff"/>'
            f'<stop offset="1" stop-color="#7fb2e0"/></radialGradient></defs><rect width="{W}" height="{H}" fill="url(#st)"/>'
            f'<ellipse cx="{W / 2}" cy="{ground_y(W, H) + 5:.0f}" rx="{W * 0.45:.0f}" ry="{H * 0.04:.0f}" fill="#000" opacity="0.08"/>')


def bg_field(W, H, t, night):
    hz = horizon_y(W, H)
    sky = ("#0f1d3a", "#33466e") if night else ("#6cc4f5", "#cfeeff")
    return (_sky(W, H, *sky) + ("" if night else _sun(W * 0.82, hz * 0.45))
            + _trees(W, hz + 10) + f'<defs>{_grad("gr", [(0, "#7cc04a"), (1, "#4f8f2c")])}</defs>'
            f'<rect y="{hz:.0f}" width="{W}" height="{H - hz:.0f}" fill="url(#gr)"/>' + _grass(W, H, hz, t))


def bg_village(W, H, t, night):
    hz = horizon_y(W, H)
    o = [_sky(W, H, *(("#0f1d3a", "#33466e") if night else ("#79c8f2", "#e3f4ff"))), _trees(W, hz + 10, "#4a8a3a", 7, 160, 5)]
    for i, x in enumerate((W * 0.15, W * 0.5, W * 0.85)):
        o.append(_hut(x, hz + 30, W * 0.18, H * 0.07))
    o.append(f'<rect y="{hz + 25:.0f}" width="{W}" height="{H - hz:.0f}" fill="#b9915c"/>'
             f'<path d="M {W * 0.35:.0f} {H} L {W * 0.47:.0f} {hz + 25:.0f} L {W * 0.53:.0f} {hz + 25:.0f} L {W * 0.65:.0f} {H} Z" fill="#d1ad78"/>')
    o.append(_grass(W, H, hz + 25, t, 30, "#6e8a2e"))
    return "".join(o)


def _road(W, H, t, night):
    hz = horizon_y(W, H)
    gy = ground_y(W, H)
    top = gy - H * 0.16
    return (f'<rect y="{hz:.0f}" width="{W}" height="{H - hz:.0f}" fill="{"#2c4a22" if night else "#6aa84f"}"/>'
            f'<rect y="{top:.0f}" width="{W}" height="{H * 0.22:.0f}" fill="{"#2b2b2b" if night else "#555"}"/>'
            f'<path d="M 0 {top + H * 0.11:.0f} H {W}" stroke="#f5f5f5" stroke-width="10" stroke-dasharray="70 60" '
            f'stroke-dashoffset="{-(t * 300) % 130:.0f}"/>'
            f'<rect y="{gy + H * 0.06:.0f}" width="{W}" height="{H * 0.02:.0f}" fill="#9a9a9a"/>')


def bg_road(W, H, t, night):
    hz = horizon_y(W, H)
    return _sky(W, H, "#6cc4f5", "#d8f0ff") + _sun(W * 0.8, hz * 0.4) + _trees(W, hz + 10, "#3f7d34", 8) + _road(W, H, t, False)


def bg_night_road(W, H, t, night=True):
    hz = horizon_y(W, H)
    gy = ground_y(W, H)
    o = [_sky(W, H, "#0a1330", "#24345c"), f'<circle cx="{W * 0.8:.0f}" cy="{hz * 0.35:.0f}" r="50" fill="#f2f2d0"/>',
         _trees(W, hz + 10, "#1d3a1f", 8), _road(W, H, t, True)]
    for x in (W * 0.15, W * 0.6):
        o.append(f'<rect x="{x:.0f}" y="{gy - H * 0.42:.0f}" width="12" height="{H * 0.3:.0f}" fill="#444"/>'
                 f'<path d="M {x:.0f} {gy - H * 0.42:.0f} h 70" stroke="#444" stroke-width="12"/>'
                 f'<circle cx="{x + 70:.0f}" cy="{gy - H * 0.41:.0f}" r="16" fill="#ffe9a3"/>'
                 f'<path d="M {x + 70:.0f} {gy - H * 0.41:.0f} L {x - 60:.0f} {gy:.0f} L {x + 200:.0f} {gy:.0f} Z" fill="#ffe9a3" opacity="0.12"/>')
    return "".join(o)


def bg_city(W, H, t, night):
    hz = horizon_y(W, H)
    gy = ground_y(W, H)
    o = [_sky(W, H, *(("#0f1d3a", "#33466e") if night else ("#8ccff5", "#e6f6ff")))]
    x, i = -20, 0
    cols = ["#8a9bb0", "#a7b4c4", "#7a8ca3", "#b8a690", "#9aa8b8"]
    while x < W:
        w = W * (0.16 + (i % 3) * 0.05)
        h = H * (0.22 + ((i * 7) % 4) * 0.06)
        o.append(_building(x, hz + 40, w, h, cols[i % 5]))
        x += w + 10
        i += 1
    o.append(f'<rect y="{hz + 40:.0f}" width="{W}" height="{H - hz:.0f}" fill="#bdbdbd"/>'
             f'<rect y="{gy - H * 0.12:.0f}" width="{W}" height="{H * 0.2:.0f}" fill="#d6d0c4"/>')
    return "".join(o)


def bg_kitchen(W, H, t, night):
    gy = ground_y(W, H)
    o = [f'<rect width="{W}" height="{H}" fill="#f3e3c3"/>']
    for r in range(int(gy / 70) + 1):
        o.append(f'<path d="M 0 {r * 70} H {W}" stroke="#e2cfa8" stroke-width="3"/>')
    o.append(_wall_window(W * 0.55, H * 0.28, W * 0.32, H * 0.16, night))
    # ওপরের তাক
    o.append(f'<rect x="{W * 0.06:.0f}" y="{H * 0.3:.0f}" width="{W * 0.38:.0f}" height="{H * 0.1:.0f}" fill="#a9744a" stroke="#7a5233" stroke-width="6"/>')
    # কাউন্টার
    ct = gy - H * 0.2
    o.append(f'<rect y="{ct:.0f}" width="{W}" height="{H * 0.035:.0f}" fill="#8d8d8d"/>'
             f'<rect y="{ct + H * 0.035:.0f}" width="{W}" height="{gy - ct:.0f}" fill="#b67d4d"/>'
             + "".join(f'<rect x="{W * (0.04 + k * 0.24):.0f}" y="{ct + H * 0.05:.0f}" width="{W * 0.2:.0f}" height="{gy - ct - H * 0.07:.0f}" '
                       f'fill="none" stroke="#8a5a32" stroke-width="6" rx="8"/>' for k in range(4)))
    o.append(_floor(W, H, gy, "#d9c6a3", "#c4ad85"))
    return "".join(o)


def counter_top(W, H):
    return ground_y(W, H) - H * 0.2


def bg_room(W, H, t, night):
    gy = ground_y(W, H)
    o = [f'<rect width="{W}" height="{H}" fill="#e8dcc8"/>', _wall_window(W * 0.08, H * 0.3, W * 0.3, H * 0.17, night),
         f'<rect x="{W * 0.72:.0f}" y="{gy - H * 0.38:.0f}" width="{W * 0.2:.0f}" height="{H * 0.38:.0f}" fill="#8a5a32" stroke="#6b4226" stroke-width="8"/>'
         f'<circle cx="{W * 0.76:.0f}" cy="{gy - H * 0.19:.0f}" r="10" fill="#e6b422"/>',
         f'<rect x="{W * 0.3:.0f}" y="{gy - H * 0.13:.0f}" width="{W * 0.36:.0f}" height="{H * 0.1:.0f}" rx="20" fill="#3d6e9e"/>'
         f'<rect x="{W * 0.3:.0f}" y="{gy - H * 0.2:.0f}" width="{W * 0.36:.0f}" height="{H * 0.08:.0f}" rx="20" fill="#2f5880"/>',
         _floor(W, H, gy, "#b98d5e", "#a07848")]
    return "".join(o)


def bg_bedroom(W, H, t, night):
    gy = ground_y(W, H)
    return (f'<rect width="{W}" height="{H}" fill="{"#3b3f5c" if night else "#e3e7f2"}"/>' + _wall_window(W * 0.6, H * 0.28, W * 0.28, H * 0.15, night)
            + f'<rect x="{W * 0.05:.0f}" y="{gy - H * 0.14:.0f}" width="{W * 0.5:.0f}" height="{H * 0.12:.0f}" rx="16" fill="#f4f4f4" stroke="#999" stroke-width="5"/>'
              f'<rect x="{W * 0.05:.0f}" y="{gy - H * 0.2:.0f}" width="{W * 0.06:.0f}" height="{H * 0.2:.0f}" fill="#8a5a32"/>'
              f'<rect x="{W * 0.12:.0f}" y="{gy - H * 0.17:.0f}" width="{W * 0.12:.0f}" height="{H * 0.04:.0f}" rx="14" fill="#9fc5e8"/>'
            + _floor(W, H, gy, "#a98a68", "#8f7356"))


def bg_flood(W, H, t, night):
    hz = horizon_y(W, H)
    o = [_sky(W, H, "#7d8a99", "#c6cfd8")]
    for i, x in enumerate((W * 0.12, W * 0.42, W * 0.78)):
        o.append(_house(x, hz + 60, W * 0.22, H * 0.11, ["#e0b47a", "#d9c9a3", "#c9a27a"][i]))
    o.append(_trees(W, hz + 30, "#55703f", 5, 150, 9))
    o.append(water_surface(W, H, hz + 20, t, "#6b5a3a", 0.97))
    return "".join(o)


def water_surface(W, H, y, t, color="#2f7fb5", op=0.85):
    """y থেকে নিচে জল — ঢেউসহ"""
    pts = []
    for i in range(0, int(W) + 41, 40):
        pts.append(f"L {i} {y + math.sin(i / 70 + t * 3) * 8:.1f}")
    d = f"M 0 {H} L 0 {y:.1f} " + " ".join(pts) + f" L {W} {H} Z"
    o = f'<path d="{d}" fill="{color}" opacity="{op}"/>'
    for k in range(10):
        wx = (k * 211 + t * 60) % W
        wy = y + 40 + (k * 97) % max(40, int(H - y - 60))
        o += f'<path d="M {wx:.0f} {wy:.0f} q 30 -14 60 0" stroke="#ffffff" stroke-width="5" fill="none" opacity="0.35"/>'
    return o


def bg_river(W, H, t, night):
    hz = horizon_y(W, H)
    o = [_sky(W, H, "#77c4ee", "#dcf2ff"), _trees(W, hz - 10, "#3f7d34", 8, 150, 3),
         f'<rect y="{hz - 10:.0f}" width="{W}" height="{H * 0.05:.0f}" fill="#7a9a4a"/>',
         water_surface(W, H, hz + H * 0.03, t, "#3b86b8", 0.95)]
    for k in range(8):  # স্রোতের দাগ
        x = (k * 173 + t * 260) % (W + 200) - 100
        y = hz + H * 0.08 + (k * 71) % int(H * 0.3)
        o.append(f'<path d="M {x:.0f} {y:.0f} h 120" stroke="#e6f6ff" stroke-width="6" opacity="0.6" stroke-linecap="round"/>')
    return "".join(o)


def bg_beach(W, H, t, night):
    hz = horizon_y(W, H)
    sea_b = hz + H * 0.1
    o = [_sky(W, H, "#5fbdf0", "#d8f1ff"), _sun(W * 0.8, hz * 0.4),
         f'<rect y="{hz:.0f}" width="{W}" height="{sea_b - hz:.0f}" fill="#1e88c7"/>']
    for k in range(4):
        y = hz + 20 + k * (sea_b - hz) / 4
        o.append(f'<path d="M 0 {y + math.sin(t * 2 + k) * 6:.0f} Q {W / 4} {y - 14:.0f} {W / 2} {y:.0f} T {W} {y:.0f}" stroke="#ffffff" stroke-width="5" fill="none" opacity="0.5"/>')
    o.append(f'<rect y="{sea_b:.0f}" width="{W}" height="{H - sea_b:.0f}" fill="#f0d79a"/>'
             f'<path d="M 0 {sea_b + 10 + math.sin(t * 1.5) * 12:.0f} Q {W / 3} {sea_b + 40:.0f} {W * 0.66:.0f} {sea_b + 10:.0f} T {W} {sea_b + 20:.0f} V {sea_b} H 0 Z" fill="#ffffff" opacity="0.7"/>')
    return "".join(o)


def bg_forest(W, H, t, night):
    hz = horizon_y(W, H)
    o = [_sky(W, H, *(("#0d1a12", "#1f3a26") if night else ("#9ccf9a", "#d9eed5"))),
         _trees(W, hz - 40, "#2f5e2a", 7, 260, 1), _trees(W, hz + 40, "#3f7d34", 6, 300, 4),
         f'<rect y="{hz + 30:.0f}" width="{W}" height="{H - hz:.0f}" fill="{"#1f3a1a" if night else "#5a7d3a"}"/>',
         _grass(W, H, hz + 30, t, 40, "#2a4f1e")]
    return "".join(o)


def bg_storm(W, H, t, night):
    hz = horizon_y(W, H)
    flash = (t % 3.2) < 0.12
    o = [_sky(W, H, "#e8ecff" if flash else "#1e2533", "#5a6478", "skys"),
         _trees(W, hz + 10, "#23401f", 6, 140, 7),
         f'<rect y="{hz:.0f}" width="{W}" height="{H - hz:.0f}" fill="#3d5f2c"/>', _grass(W, H, hz, t, 40, "#22421a")]
    if (t % 3.2) < 0.25:
        x = W * (0.25 + 0.5 * ((int(t / 3.2) * 37) % 10) / 10)
        o.append(f'<path d="M {x:.0f} 0 L {x - 40:.0f} {hz * 0.4:.0f} L {x + 20:.0f} {hz * 0.42:.0f} L {x - 30:.0f} {hz * 0.85:.0f}" '
                 f'stroke="#fffbd0" stroke-width="12" fill="none" stroke-linejoin="round"/>')
    o.append(_rain(W, H, t, 110, 0.55))
    return "".join(o)


def bg_quicksand(W, H, t, night):
    hz = horizon_y(W, H)
    gy = ground_y(W, H)
    return (_sky(W, H, "#8fd0f2", "#f3e9c6") + _trees(W, hz + 10, "#5c7d3a", 6, 120, 2)
            + f'<rect y="{hz:.0f}" width="{W}" height="{H - hz:.0f}" fill="#d8b77a"/>'
              f'<ellipse cx="{W / 2}" cy="{gy - H * 0.06:.0f}" rx="{W * 0.48:.0f}" ry="{H * 0.13:.0f}" fill="#7b5b36"/>'
              f'<ellipse cx="{W / 2}" cy="{gy - H * 0.07:.0f}" rx="{W * 0.4:.0f}" ry="{H * 0.09:.0f}" fill="#8f6a40"/>')


def bg_hospital(W, H, t, night):
    hz = horizon_y(W, H)
    gy = ground_y(W, H)
    bw, bh = W * 0.8, H * 0.3
    x0 = (W - bw) / 2
    return (_sky(W, H, "#8ccff5", "#e6f6ff") + _building(x0, hz + 60, bw, bh, "#e9eef2")
            + f'<rect x="{W * 0.3:.0f}" y="{hz + 60 - bh - 70:.0f}" width="{W * 0.4:.0f}" height="80" rx="12" fill="#1f7a4a"/>'
              f'<text x="{W / 2}" y="{hz + 60 - bh - 14:.0f}" {FONT} font-size="54" fill="#fff" text-anchor="middle">अस्पताल</text>'
              f'<rect x="{W * 0.42:.0f}" y="{hz - 60:.0f}" width="{W * 0.16:.0f}" height="120" fill="#9fd3ef" stroke="#888" stroke-width="6"/>'
              f'<rect y="{hz + 60:.0f}" width="{W}" height="{H - hz:.0f}" fill="#c9c9c9"/>'
              f'<rect y="{gy - H * 0.08:.0f}" width="{W}" height="{H * 0.2:.0f}" fill="#b0b0b0"/>')


def bg_hill(W, H, t, night):
    hz = horizon_y(W, H)
    return (_sky(W, H, "#8dc9ee", "#e8f4ff")
            + f'<path d="M 0 {hz:.0f} L {W * 0.25:.0f} {hz - H * 0.25:.0f} L {W * 0.5:.0f} {hz - H * 0.05:.0f} L {W * 0.78:.0f} {hz - H * 0.3:.0f} L {W} {hz - H * 0.1:.0f} V {H} H 0 Z" fill="#7a8f6a"/>'
              f'<path d="M {W * 0.2:.0f} {hz - H * 0.21:.0f} L {W * 0.25:.0f} {hz - H * 0.25:.0f} L {W * 0.3:.0f} {hz - H * 0.21:.0f} Z" fill="#fff"/>'
              f'<path d="M 0 {hz + H * 0.05:.0f} Q {W / 2} {hz - H * 0.05:.0f} {W} {hz + H * 0.08:.0f} V {H} H 0 Z" fill="#8b7355"/>'
            + "".join(f'<ellipse cx="{(k * 191) % W}" cy="{hz + H * 0.12 + (k * 83) % int(H * 0.25)}" rx="{30 + k % 3 * 14}" ry="{20 + k % 3 * 8}" fill="#6e5a44"/>' for k in range(9)))


def bg_heat(W, H, t, night):
    hz = horizon_y(W, H)
    o = [_sky(W, H, "#ffb347", "#ffe8b0"), f'<circle cx="{W * 0.75:.0f}" cy="{hz * 0.4:.0f}" r="{110 + math.sin(t * 3) * 6:.0f}" fill="#fff36b"/>',
         f'<circle cx="{W * 0.75:.0f}" cy="{hz * 0.4:.0f}" r="170" fill="#fff36b" opacity="0.25"/>',
         f'<rect y="{hz:.0f}" width="{W}" height="{H - hz:.0f}" fill="#d9a55f"/>']
    for k in range(14):  # ফাটা মাটি
        x, y = (k * 157) % W, hz + 40 + (k * 89) % int(H - hz - 60)
        o.append(f'<path d="M {x} {y} l 30 12 l 18 -20 l 26 18" stroke="#a8783e" stroke-width="5" fill="none"/>')
    for k in range(5):  # গরমের ঢেউ
        y = hz - 30 - k * 24
        o.append(f'<path d="M 0 {y + math.sin(t * 4 + k) * 6:.0f} Q {W / 4} {y - 10:.0f} {W / 2} {y:.0f} T {W} {y:.0f}" stroke="#fff" stroke-width="3" fill="none" opacity="0.25"/>')
    return "".join(o)


def bg_building(W, H, t, night):
    gy = ground_y(W, H)
    return (f'<rect width="{W}" height="{H}" fill="#d9dde3"/>'
            f'<rect x="{W * 0.62:.0f}" y="{gy - H * 0.36:.0f}" width="{W * 0.26:.0f}" height="{H * 0.36:.0f}" fill="#8a9bb0" stroke="#5d6b7a" stroke-width="8"/>'
            f'<rect x="{W * 0.62:.0f}" y="{gy - H * 0.44:.0f}" width="{W * 0.26:.0f}" height="{H * 0.06:.0f}" rx="8" fill="#1f9a4a"/>'
            f'<text x="{W * 0.75:.0f}" y="{gy - H * 0.4:.0f}" {FONT} font-size="44" fill="#fff" text-anchor="middle">EXIT</text>'
            f'<rect x="{W * 0.08:.0f}" y="{H * 0.3:.0f}" width="{W * 0.12:.0f}" height="{H * 0.06:.0f}" fill="#c62828"/>'
            + _floor(W, H, gy, "#b7b7b7", "#a0a0a0"))


def bg_lift(W, H, t, night):
    gy = ground_y(W, H)
    return (f'<rect width="{W}" height="{H}" fill="#b9c2cc"/>'
            f'<rect x="{W * 0.06:.0f}" y="{H * 0.2:.0f}" width="{W * 0.88:.0f}" height="{gy - H * 0.2:.0f}" fill="#cfd6dd" stroke="#8a96a3" stroke-width="10"/>'
            f'<path d="M {W / 2} {H * 0.2:.0f} V {gy:.0f}" stroke="#8a96a3" stroke-width="8"/>'
            f'<rect x="{W * 0.82:.0f}" y="{H * 0.42:.0f}" width="{W * 0.09:.0f}" height="{H * 0.2:.0f}" rx="10" fill="#555"/>'
            + "".join(f'<circle cx="{W * 0.865:.0f}" cy="{H * (0.45 + k * 0.035):.0f}" r="12" fill="{"#ffcc00" if k == 4 else "#ddd"}"/>' for k in range(5))
            + f'<rect y="{gy:.0f}" width="{W}" height="{H - gy:.0f}" fill="#8a96a3"/>')


def bg_railway(W, H, t, night):
    hz = horizon_y(W, H)
    gy = ground_y(W, H)
    tr = gy - H * 0.17
    return (_sky(W, H, "#8ccff5", "#e6f6ff") + _trees(W, hz + 10, "#3f7d34", 8)
            + f'<rect y="{hz:.0f}" width="{W}" height="{H - hz:.0f}" fill="#9e8f7a"/>'
            + "".join(f'<rect x="{k * 60}" y="{tr - 6:.0f}" width="22" height="{H * 0.06:.0f}" fill="#6b4a2e"/>' for k in range(int(W / 60) + 1))
            + f'<path d="M 0 {tr:.0f} H {W} M 0 {tr + H * 0.045:.0f} H {W}" stroke="#777" stroke-width="10"/>'
              f'<rect y="{gy - H * 0.08:.0f}" width="{W}" height="{H * 0.2:.0f}" fill="#c2b49c"/>'
              f'<rect y="{gy - H * 0.085:.0f}" width="{W}" height="14" fill="#f2c200"/>')


BGS = {
    "studio": (bg_studio, "plain soft blue background, for explaining or lists"),
    "field": (bg_field, "open grass field, trees far away, sky"),
    "village": (bg_village, "Indian village: mud huts, dirt path, trees"),
    "road": (bg_road, "daytime highway/road with lane markings, grass on sides"),
    "night_road": (bg_night_road, "dark road at night with street lights"),
    "city": (bg_city, "city street with buildings and footpath"),
    "kitchen": (bg_kitchen, "Indian home kitchen: tiled wall, window, counter (put stove/cylinder/fire as items)"),
    "room": (bg_room, "living room: sofa, window, door"),
    "bedroom": (bg_bedroom, "bedroom with a bed and window"),
    "flood": (bg_flood, "flooded village: muddy flood water everywhere, houses half under water (use depth for the person)"),
    "river": (bg_river, "river with fast current, river bank and trees"),
    "beach": (bg_beach, "sea beach: sand, waves, sea"),
    "forest": (bg_forest, "dense forest"),
    "storm": (bg_storm, "thunderstorm over an open field: dark sky, rain, lightning flashes"),
    "quicksand": (bg_quicksand, "sandy place with a wet mud/quicksand pit (use depth for the person)"),
    "hospital": (bg_hospital, "hospital building with 'अस्पताल' sign"),
    "hill": (bg_hill, "mountains and a rocky slope (landslide area)"),
    "heat": (bg_heat, "very hot sunny day, dry cracked ground, heat waves"),
    "building": (bg_building, "inside an office building corridor with a green EXIT door"),
    "lift": (bg_lift, "inside a lift/elevator with buttons"),
    "railway": (bg_railway, "railway track and platform edge with yellow line"),
}
WATERY = {"flood": "#6b5a3a", "river": "#3b86b8", "beach": "#1e88c7", "quicksand": "#7b5b36"}


def bg(name, W, H, t, night=False):
    fn = BGS.get(name, BGS["studio"])[0]
    out = fn(W, H, t, night)
    if night and name not in ("night_road", "studio", "kitchen", "room", "building", "lift", "bedroom"):
        out += f'<rect width="{W}" height="{H}" fill="#0a1030" opacity="0.35"/>'
    return out


# ------------------------------------------------------------------ জিনিস (স্থানীয় মাপ, ~৩০০ একক)
def it_snake(t):
    pts = []
    for i in range(27):
        u = i / 26
        pts.append((-150 + u * 330, -30 + math.sin(u * 9 - t * 6) * 18 * (0.4 + u * 0.6)))
    d = "M " + " L ".join(f"{a:.1f} {b:.1f}" for a, b in pts)
    hx, hy = pts[0]
    tg = 14 + 8 * math.sin(t * 20)
    return (f'<path d="{d}" stroke="#2c5e1c" stroke-width="40" fill="none" stroke-linecap="round"/>'
            f'<path d="{d}" stroke="#5aa436" stroke-width="30" fill="none" stroke-linecap="round"/>'
            f'<path d="{d}" stroke="#c9d96a" stroke-width="6" fill="none" stroke-dasharray="14 22"/>'
            f'<ellipse cx="{hx - 8:.1f}" cy="{hy:.1f}" rx="34" ry="24" fill="#4a9230" stroke="#2c5e1c" stroke-width="5"/>'
            f'<circle cx="{hx - 18:.1f}" cy="{hy - 9:.1f}" r="5" fill="#111"/>'
            f'<path d="M {hx - 40:.1f} {hy + 4:.1f} l {-tg:.1f} -6 m {tg:.1f} 6 l {-tg:.1f} 8" stroke="#d11" stroke-width="4" fill="none"/>')


def it_dog(t):
    wag = math.sin(t * 12) * 20
    return ('<ellipse cx="0" cy="-120" rx="120" ry="60" fill="#c98b4a"/>'
            '<rect x="-95" y="-90" width="26" height="90" rx="12" fill="#b0763c"/><rect x="60" y="-90" width="26" height="90" rx="12" fill="#b0763c"/>'
            '<rect x="-50" y="-90" width="26" height="90" rx="12" fill="#c98b4a"/><rect x="20" y="-90" width="26" height="90" rx="12" fill="#c98b4a"/>'
            '<ellipse cx="-130" cy="-185" rx="62" ry="54" fill="#c98b4a"/><ellipse cx="-180" cy="-170" rx="30" ry="22" fill="#a86d36"/>'
            '<circle cx="-205" cy="-176" r="10" fill="#222"/><circle cx="-140" cy="-200" r="9" fill="#222"/>'
            '<path d="M -105 -235 l 20 -40 l 18 44 Z" fill="#8a5527"/>'
            '<path d="M -200 -150 q 14 10 30 0" stroke="#fff" stroke-width="5" fill="none"/>'
            f'<path d="M 115 -140 q 40 {-30 + wag:.0f} 60 {-60 + wag:.0f}" stroke="#c98b4a" stroke-width="20" fill="none" stroke-linecap="round"/>')


def it_bees(t):
    o = []
    for k in range(14):
        a = k * 2.3 + t * 2
        x = math.cos(a * 1.3) * (60 + k * 9)
        y = -150 + math.sin(a) * (40 + k * 6)
        o.append(f'<g transform="translate({x:.0f} {y:.0f})"><ellipse rx="16" ry="11" fill="#f5c400"/>'
                 '<path d="M -4 -10 V 10 M 6 -10 V 10" stroke="#222" stroke-width="5"/>'
                 f'<ellipse cx="-2" cy="-14" rx="9" ry="6" fill="#ffffff" opacity="{0.6 + 0.3 * math.sin(t * 40 + k):.2f}"/></g>')
    return "".join(o)


def it_car(t, color="#2f6fd6"):
    return (f'<path d="M -190 -40 L -190 -110 Q -180 -130 -150 -135 L -100 -200 Q -90 -210 -70 -210 L 70 -210 Q 95 -210 110 -195 '
            f'L 160 -135 Q 195 -130 200 -105 L 200 -40 Z" fill="{color}" stroke="#00000044" stroke-width="6"/>'
            '<path d="M -85 -190 L -125 -135 L -10 -135 L -10 -190 Z M 10 -190 L 10 -135 L 140 -135 L 100 -190 Z" fill="#b8e2f8"/>'
            '<circle cx="-110" cy="-40" r="42" fill="#222"/><circle cx="-110" cy="-40" r="17" fill="#bbb"/>'
            '<circle cx="120" cy="-40" r="42" fill="#222"/><circle cx="120" cy="-40" r="17" fill="#bbb"/>'
            '<rect x="180" y="-110" width="20" height="16" rx="4" fill="#ffe9a3"/><rect x="-192" y="-110" width="14" height="16" rx="4" fill="#d22"/>')


def it_bus(t):
    return ('<rect x="-260" y="-260" width="520" height="220" rx="24" fill="#f2a900" stroke="#b07a00" stroke-width="6"/>'
            + "".join(f'<rect x="{-235 + k * 95}" y="-235" width="75" height="70" rx="8" fill="#b8e2f8"/>' for k in range(5))
            + '<rect x="-260" y="-140" width="520" height="16" fill="#c0392b"/>'
              '<circle cx="-160" cy="-40" r="44" fill="#222"/><circle cx="170" cy="-40" r="44" fill="#222"/>'
              '<circle cx="-160" cy="-40" r="18" fill="#bbb"/><circle cx="170" cy="-40" r="18" fill="#bbb"/>')


def it_truck(t):
    return ('<rect x="-260" y="-250" width="330" height="200" fill="#c0392b" stroke="#8e2a1f" stroke-width="6"/>'
            '<path d="M 70 -190 L 170 -190 L 230 -120 L 230 -50 L 70 -50 Z" fill="#e67e22" stroke="#a85a17" stroke-width="6"/>'
            '<path d="M 90 -175 L 160 -175 L 205 -120 L 90 -120 Z" fill="#b8e2f8"/>'
            '<circle cx="-170" cy="-40" r="44" fill="#222"/><circle cx="-60" cy="-40" r="44" fill="#222"/><circle cx="160" cy="-40" r="44" fill="#222"/>')


def it_motorbike(t):
    return ('<circle cx="-120" cy="-55" r="55" fill="none" stroke="#222" stroke-width="18"/>'
            '<circle cx="130" cy="-55" r="55" fill="none" stroke="#222" stroke-width="18"/>'
            '<path d="M -120 -55 L -30 -130 L 70 -130 L 130 -55 M 70 -130 L 95 -190 L 130 -195" stroke="#444" stroke-width="14" fill="none" stroke-linejoin="round"/>'
            '<path d="M -60 -150 Q 0 -190 70 -150 L 60 -125 L -50 -125 Z" fill="#c0392b"/>'
            '<rect x="-90" y="-150" width="70" height="20" rx="8" fill="#222"/>')


def it_ambulance(t):
    blink = int(t * 6) % 2
    c = "#1e6bff" if blink else "#ff2a2a"
    return ('<rect x="-230" y="-200" width="400" height="190" rx="22" fill="#fafafa" stroke="#888" stroke-width="6"/>'
            '<path d="M 170 -150 L 250 -150 L 300 -80 L 300 -10 L 170 -10 Z" fill="#fafafa" stroke="#888" stroke-width="6"/>'
            '<path d="M 182 -138 L 244 -138 L 284 -84 L 182 -84 Z" fill="#9fd3ef"/>'
            '<rect x="-230" y="-95" width="530" height="28" fill="#ff7a00"/>'
            f'<text x="-30" y="-120" {FONT} font-size="46" fill="#e01010" text-anchor="middle">एम्बुलेंस</text>'
            f'<rect x="-40" y="-232" width="70" height="32" rx="8" fill="{c}"/>'
            f'<circle cx="-5" cy="-216" r="{70 if blink else 40}" fill="{c}" opacity="0.2"/>'
            '<circle cx="-130" cy="-8" r="46" fill="#222"/><circle cx="-130" cy="-8" r="18" fill="#bbb"/>'
            '<circle cx="200" cy="-8" r="46" fill="#222"/><circle cx="200" cy="-8" r="18" fill="#bbb"/>')


def it_train(t):
    return ('<rect x="-420" y="-300" width="840" height="250" rx="30" fill="#1f5fa8" stroke="#123c6b" stroke-width="8"/>'
            + "".join(f'<rect x="{-380 + k * 150}" y="-260" width="110" height="80" rx="10" fill="#b8e2f8"/>' for k in range(6))
            + '<rect x="-420" y="-160" width="840" height="22" fill="#f2c200"/>'
            + "".join(f'<circle cx="{-330 + k * 220}" cy="-45" r="36" fill="#333"/>' for k in range(4)))


def it_boat(t):
    rk = math.sin(t * 2) * 4
    return (f'<g transform="rotate({rk:.1f})"><path d="M -220 -80 L 220 -80 L 160 0 L -160 0 Z" fill="#a0522d" stroke="#6b3a1e" stroke-width="8"/>'
            '<path d="M -200 -80 L 200 -80" stroke="#f2c200" stroke-width="10"/></g>')


def it_tyre(t):
    return ('<circle cx="0" cy="-110" r="110" fill="#222"/><circle cx="0" cy="-110" r="55" fill="#999"/><circle cx="0" cy="-110" r="22" fill="#555"/>'
            + "".join(f'<path d="M {math.cos(a) * 85:.0f} {-110 + math.sin(a) * 85:.0f} l {math.cos(a) * 20:.0f} {math.sin(a) * 20:.0f}" stroke="#444" stroke-width="10"/>' for a in [k * 0.52 for k in range(12)]))


def it_warning_triangle(t):
    return ('<path d="M 0 -230 L 130 0 L -130 0 Z" fill="none" stroke="#e01010" stroke-width="30" stroke-linejoin="round"/>'
            '<path d="M 0 -180 L 90 -15 L -90 -15 Z" fill="#fff2cc"/>')


def it_traffic_light(t):
    k = int(t) % 3
    return ('<rect x="-12" y="-420" width="24" height="420" fill="#444"/><rect x="-55" y="-560" width="110" height="250" rx="20" fill="#222"/>'
            + "".join(f'<circle cx="0" cy="{-520 + j * 80}" r="30" fill="{c if j == k else "#444"}"/>' for j, c in enumerate(("#f22", "#fc0", "#2c2"))))


def it_helmet(t):
    return ('<path d="M -110 -20 Q -120 -200 0 -205 Q 120 -200 110 -20 Z" fill="#e01010" stroke="#8e0f0f" stroke-width="8"/>'
            '<path d="M -20 -150 Q 60 -150 100 -90 L 100 -60 L -20 -60 Z" fill="#333" opacity="0.75"/>')


def it_fire(t):
    o = []
    for k, (dx, h, c) in enumerate(((-60, 170, "#ff7a00"), (40, 210, "#ff4500"), (0, 260, "#ff9f1a"), (-20, 150, "#ffd400"), (30, 120, "#fff3a0"))):
        f = 1 + 0.12 * math.sin(t * 14 + k * 1.7)
        hh = h * f
        o.append(f'<path d="M {dx - 70} 0 Q {dx - 80} {-hh * 0.5:.0f} {dx} {-hh:.0f} Q {dx + 80} {-hh * 0.5:.0f} {dx + 70} 0 Z" fill="{c}" opacity="0.92"/>')
    return "".join(o)


def it_smoke(t):
    o = []
    for k in range(6):
        u = (t * 0.35 + k / 6) % 1
        r = 50 + u * 90
        o.append(f'<circle cx="{math.sin(k * 2 + t) * 40 + u * 60:.0f}" cy="{-u * 420:.0f}" r="{r:.0f}" fill="#6b6b6b" opacity="{0.6 * (1 - u):.2f}"/>')
    return "".join(o)


def it_gas_cylinder(t):
    return ('<rect x="-75" y="-300" width="150" height="290" rx="60" fill="#d62828" stroke="#8e1717" stroke-width="8"/>'
            '<rect x="-35" y="-345" width="70" height="55" rx="10" fill="#777"/><rect x="-55" y="-360" width="110" height="20" rx="8" fill="#555"/>'
            '<rect x="-75" y="-40" width="150" height="30" fill="#8e1717"/>'
            f'<text x="0" y="-160" {FONT} font-size="38" fill="#fff" text-anchor="middle">LPG</text>')


def it_stove(t):
    return ('<rect x="-180" y="-70" width="360" height="70" rx="14" fill="#3a3a3a"/>'
            '<circle cx="-85" cy="-70" r="50" fill="#222" stroke="#777" stroke-width="8"/><circle cx="85" cy="-70" r="50" fill="#222" stroke="#777" stroke-width="8"/>'
            '<circle cx="-110" cy="-25" r="14" fill="#bbb"/><circle cx="110" cy="-25" r="14" fill="#bbb"/>')


def it_pan_fire(t):
    return ('<path d="M -140 -60 L 140 -60 L 110 0 L -110 0 Z" fill="#333"/><rect x="140" y="-55" width="140" height="18" rx="8" fill="#5b3b22"/>'
            f'<g transform="translate(0 -55) scale(0.75)">{it_fire(t)}</g>')


def it_pressure_cooker(t):
    s = (t * 3) % 1
    return ('<rect x="-110" y="-200" width="220" height="200" rx="30" fill="#c9cfd5" stroke="#7d8790" stroke-width="8"/>'
            '<path d="M -120 -200 Q 0 -250 120 -200 Z" fill="#9aa3ab"/><rect x="100" y="-230" width="150" height="26" rx="12" fill="#222"/>'
            f'<rect x="-14" y="-275" width="28" height="40" rx="6" fill="#222"/><circle cx="0" cy="{-310 - s * 90:.0f}" r="{24 + s * 30:.0f}" fill="#fff" opacity="{0.7 * (1 - s):.2f}"/>')


def it_socket(t):
    on = int(t * 5) % 2
    return ('<rect x="-110" y="-160" width="220" height="160" rx="20" fill="#f4f4f4" stroke="#999" stroke-width="8"/>'
            '<circle cx="-40" cy="-80" r="14" fill="#333"/><circle cx="40" cy="-80" r="14" fill="#333"/><circle cx="0" cy="-125" r="14" fill="#333"/>'
            + (f'<path d="M 110 -150 l 40 -30 l -14 30 l 40 -20" stroke="#ffd400" stroke-width="8" fill="none"/>' if on else ""))


def it_spark_wire(t):
    o = ['<path d="M -200 -40 Q -60 -160 60 -60 Q 120 -10 180 -90" stroke="#222" stroke-width="16" fill="none" stroke-linecap="round"/>']
    for k in range(7):
        a = k * 0.9 + t * 20
        r = 30 + (k * 13 + int(t * 30)) % 50
        o.append(f'<path d="M 180 -90 l {math.cos(a) * r:.0f} {math.sin(a) * r:.0f}" stroke="#ffe23a" stroke-width="6"/>')
    o.append('<circle cx="180" cy="-90" r="22" fill="#fff6a0"/>')
    return "".join(o)


def it_main_switch(t):
    return ('<rect x="-110" y="-280" width="220" height="280" rx="16" fill="#8a96a3" stroke="#5d6b7a" stroke-width="8"/>'
            '<rect x="-60" y="-230" width="120" height="160" rx="10" fill="#333"/><rect x="-25" y="-200" width="50" height="60" rx="8" fill="#e01010"/>'
            f'<text x="0" y="-30" {FONT} font-size="34" fill="#fff" text-anchor="middle">MAIN</text>')


def it_extinguisher(t):
    return ('<rect x="-60" y="-300" width="120" height="290" rx="40" fill="#d62828" stroke="#8e1717" stroke-width="8"/>'
            '<rect x="-30" y="-340" width="60" height="45" fill="#333"/><path d="M 30 -330 Q 120 -330 130 -230" stroke="#222" stroke-width="16" fill="none"/>'
            '<rect x="-60" y="-200" width="120" height="70" fill="#fff"/>')


def it_bucket(t):
    return ('<path d="M -110 -200 L 110 -200 L 85 0 L -85 0 Z" fill="#2f7fd6" stroke="#1d5aa0" stroke-width="8"/>'
            '<ellipse cx="0" cy="-200" rx="110" ry="24" fill="#7fc4ff"/><path d="M -110 -200 Q 0 -330 110 -200" stroke="#555" stroke-width="8" fill="none"/>')


def it_wet_cloth(t):
    return ('<path d="M -140 -40 Q -60 -120 0 -60 Q 60 -10 140 -80 L 140 0 L -140 0 Z" fill="#6fb7e6" stroke="#3b86b8" stroke-width="6"/>'
            + "".join(f'<path d="M {-80 + k * 60} 10 q -6 20 0 30" stroke="#3b86b8" stroke-width="6" fill="none"/>' for k in range(4)))


def it_door(t):
    return ('<rect x="-110" y="-420" width="220" height="420" fill="#8a5a32" stroke="#5b3b22" stroke-width="10"/>'
            '<circle cx="70" cy="-210" r="14" fill="#e6b422"/>')


def it_window(t):
    return _wall_window(-150, -300, 300, 240)


def it_phone(t):
    return ('<rect x="-90" y="-320" width="180" height="320" rx="26" fill="#1c1c1c"/><rect x="-74" y="-290" width="148" height="250" rx="10" fill="#5fc8ff"/>'
            f'<text x="0" y="-140" {FONT} font-size="68" fill="#e01010" text-anchor="middle">112</text>')


def it_phone_share(t):
    k = 1 + 0.08 * math.sin(t * 6)
    return ('<rect x="-90" y="-320" width="180" height="320" rx="26" fill="#1c1c1c"/><rect x="-74" y="-290" width="148" height="250" rx="10" fill="#5fc8ff"/>'
            f'<g transform="translate(0 -165) scale({k:.3f})"><path d="M -35 0 L 35 -40 M -35 0 L 35 40" stroke="#fff" stroke-width="12"/>'
            '<circle cx="-35" cy="0" r="22" fill="#fff"/><circle cx="35" cy="-40" r="22" fill="#fff"/><circle cx="35" cy="40" r="22" fill="#fff"/></g>')


def it_torch(t):
    return ('<rect x="-40" y="-60" width="160" height="60" rx="14" fill="#333"/><path d="M -40 -70 L -80 -90 L -80 10 L -40 -10 Z" fill="#555"/>'
            '<path d="M -80 -90 L -360 -200 L -360 120 L -80 10 Z" fill="#fff6b0" opacity="0.4"/>')


def it_whistle(t):
    return ('<path d="M -100 -60 H 60 Q 120 -60 120 0 Q 120 60 60 60 Q 0 60 0 0 H -100 Z" fill="#f2c200" stroke="#b08800" stroke-width="8"/>'
            + "".join(f'<path d="M {140 + k * 30} {-20 - k * 10} q 20 20 0 40" stroke="#555" stroke-width="5" fill="none" opacity="{0.8 - k * 0.2}"/>' for k in range(3)))


def it_first_aid_box(t):
    return ('<rect x="-150" y="-200" width="300" height="200" rx="20" fill="#1f9a4a" stroke="#136a32" stroke-width="8"/>'
            '<rect x="-50" y="-230" width="100" height="40" rx="10" fill="none" stroke="#136a32" stroke-width="12"/>'
            '<path d="M -20 -160 h 40 v 40 h 40 v 40 h -40 v 40 h -40 v -40 h -40 v -40 h 40 Z" fill="#fff"/>')


def it_cloth(t):
    return ('<rect x="-140" y="-100" width="280" height="100" rx="12" fill="#f4f4f4" stroke="#bbb" stroke-width="6"/>'
            '<path d="M -140 -60 H 140 M -140 -30 H 140" stroke="#ddd" stroke-width="5"/>')


def it_water_bottle(t):
    return ('<rect x="-50" y="-280" width="100" height="270" rx="24" fill="#bfe6ff" stroke="#5aa9d6" stroke-width="7"/>'
            '<rect x="-30" y="-320" width="60" height="45" rx="8" fill="#2f7fd6"/><rect x="-50" y="-170" width="100" height="70" fill="#2f7fd6" opacity="0.6"/>')


def it_glass_water(t):
    return ('<path d="M -70 -200 L 70 -200 L 55 0 L -55 0 Z" fill="#dff3ff" stroke="#8cc9ec" stroke-width="7"/>'
            '<path d="M -64 -130 L 64 -130 L 55 0 L -55 0 Z" fill="#7fc4ff" opacity="0.7"/>')


def it_umbrella(t):
    return ('<path d="M -180 -300 Q 0 -460 180 -300 Z" fill="#7b3fa0"/><path d="M 0 -380 V -40 Q 0 0 -40 0" stroke="#333" stroke-width="12" fill="none"/>')


def it_tree(t):
    sw = math.sin(t * 1.5) * 6
    return (f'<rect x="-25" y="-300" width="50" height="300" fill="#6b4226"/>'
            f'<g transform="rotate({sw:.1f} 0 -300)"><circle cx="0" cy="-420" r="170" fill="#3f7d34"/>'
            f'<circle cx="-110" cy="-340" r="110" fill="#4a8a3a"/><circle cx="110" cy="-350" r="120" fill="#4a8a3a"/></g>')


def it_rock(t):
    return ('<path d="M -150 0 L -120 -100 L -30 -150 L 80 -130 L 150 -50 L 140 0 Z" fill="#8a8a8a" stroke="#5e5e5e" stroke-width="8"/>'
            '<path d="M -60 -110 L 0 -60 L 60 -100" stroke="#6e6e6e" stroke-width="6" fill="none"/>')


def it_rubble(t):
    return "".join(f'<rect x="{-200 + k * 60}" y="{-40 - (k * 37) % 80}" width="{70 + k % 3 * 20}" height="{40 + k % 2 * 20}" '
                   f'transform="rotate({(k * 23) % 50 - 25} {-170 + k * 60} -40)" fill="{["#b5651d", "#999", "#a0522d"][k % 3]}"/>' for k in range(7))


def it_house(t):
    return _house(0, 0, 300, 220)


def it_hut(t):
    return _hut(0, 0, 280, 160)


def it_rope(t):
    return ("".join(f'<ellipse cx="0" cy="-90" rx="{r + 30}" ry="{r}" fill="none" stroke="#9a6a3a" stroke-width="16"/>' for r in (80, 62, 44))
            + '<path d="M 100 -60 Q 150 0 110 40" stroke="#9a6a3a" stroke-width="16" fill="none" stroke-linecap="round"/>')


def it_stick(t):
    return '<path d="M -200 -20 L 200 -60" stroke="#7a5233" stroke-width="22" stroke-linecap="round"/>'


def it_life_ring(t):
    return ('<circle cx="0" cy="-130" r="120" fill="none" stroke="#ff5a1f" stroke-width="60"/>'
            + "".join(f'<path d="M {math.cos(a) * 92:.0f} {-130 + math.sin(a) * 92:.0f} L {math.cos(a) * 150:.0f} {-130 + math.sin(a) * 150:.0f}" stroke="#fff" stroke-width="34"/>' for a in (0.8, 2.4, 3.9, 5.5)))


def it_life_jacket(t):
    return ('<path d="M -120 -320 L -40 -320 L 0 -260 L 40 -320 L 120 -320 L 130 0 L -130 0 Z" fill="#ff7a00" stroke="#b85600" stroke-width="8"/>'
            '<path d="M -130 -120 H 130 M -130 -60 H 130" stroke="#333" stroke-width="12"/>')


def it_sandbag(t):
    return "".join(f'<ellipse cx="{-110 + (k % 3) * 110 + (55 if k > 2 else 0)}" cy="{-40 - (k // 3) * 70}" rx="62" ry="38" fill="#c8b27a" stroke="#8f7a46" stroke-width="6"/>' for k in range(5))


def it_ice(t):
    return ('<rect x="-90" y="-180" width="180" height="170" rx="26" fill="#bfeaff" stroke="#6bbbe0" stroke-width="8"/>'
            '<path d="M -60 -150 L -20 -150" stroke="#fff" stroke-width="12" stroke-linecap="round"/>')


def it_knife(t):
    return ('<path d="M -95 -60 L 120 -150 Q 160 -160 140 -120 L -70 -30 Z" fill="#cfd6dd" stroke="#555" stroke-width="5"/>'
            '<rect x="-170" y="-60" width="90" height="38" rx="12" fill="#6b4226" transform="rotate(-23 -125 -41)"/>')


def it_watch(t):
    return ('<rect x="-34" y="-220" width="68" height="220" rx="14" fill="#2b2b2b"/><circle cx="0" cy="-110" r="62" fill="#e9e9e9" stroke="#333" stroke-width="10"/>'
            '<path d="M 0 -110 L 0 -150 M 0 -110 L 26 -100" stroke="#222" stroke-width="7" stroke-linecap="round"/>')


def it_diya(t):
    return ('<path d="M -110 -40 Q 0 30 110 -40 Z" fill="#c8662a" stroke="#8a3f14" stroke-width="6"/>'
            f'<path d="M 0 -50 Q -26 -110 0 -160 Q 26 -110 0 -50 Z" fill="#ffb300" transform="scale(1 {1 + 0.1 * math.sin(t * 12):.2f})"/>')


def it_sun(t):
    return (f'<circle cx="0" cy="-150" r="{100 + math.sin(t * 3) * 6:.0f}" fill="#ffd93b"/>'
            + "".join(f'<path d="M {math.cos(a) * 125:.0f} {-150 + math.sin(a) * 125:.0f} L {math.cos(a) * 170:.0f} {-150 + math.sin(a) * 170:.0f}" stroke="#ffd93b" stroke-width="14" stroke-linecap="round"/>' for a in [k * 0.785 + t * 0.3 for k in range(8)]))


def it_cloud_rain(t):
    o = ['<g><circle cx="-80" cy="-260" r="80" fill="#5a6478"/><circle cx="20" cy="-290" r="100" fill="#5a6478"/><circle cx="110" cy="-250" r="75" fill="#5a6478"/>'
         '<rect x="-160" y="-260" width="340" height="80" rx="40" fill="#5a6478"/></g>']
    for k in range(9):
        y = -170 + ((k * 37 + t * 400) % 170)
        o.append(f'<path d="M {-130 + k * 32} {y:.0f} l -8 26" stroke="#7fc4ff" stroke-width="7" stroke-linecap="round"/>')
    return "".join(o)


def it_lightning(t):
    on = (t % 1.2) < 0.5
    return (f'<path d="M 20 -400 L -60 -190 L 10 -190 L -40 0 L 90 -240 L 20 -240 L 70 -400 Z" fill="{"#fff36b" if on else "#e8d24a"}" '
            f'stroke="#c9a400" stroke-width="8" opacity="{1 if on else 0.6}"/>')


def it_wave(t):
    s = math.sin(t * 2) * 20
    return (f'<path d="M -300 0 Q -200 {-180 + s:.0f} 0 -220 Q 180 -250 230 -120 Q 150 -170 90 -110 Q 160 -60 300 0 Z" fill="#1e88c7"/>'
            '<path d="M 0 -220 Q 180 -250 230 -120 Q 150 -170 90 -110" stroke="#fff" stroke-width="14" fill="none"/>')


def it_heart(t):
    b = 1 + 0.12 * abs(math.sin(t * 5))
    return (f'<g transform="translate(0 -130) scale({b:.3f})"><path d="M 0 90 C -160 -10 -120 -140 -40 -120 C -10 -112 0 -90 0 -80 '
            'C 0 -90 10 -112 40 -120 C 120 -140 160 -10 0 90 Z" fill="#e01030"/></g>')


def it_thermometer(t):
    return ('<rect x="-30" y="-330" width="60" height="280" rx="30" fill="#fff" stroke="#888" stroke-width="7"/>'
            '<circle cx="0" cy="-50" r="55" fill="#e01010" stroke="#888" stroke-width="7"/>'
            f'<rect x="-14" y="{-300 + 40 * (1 + math.sin(t)):.0f}" width="28" height="{250 - 40 * (1 + math.sin(t)):.0f}" fill="#e01010"/>')


def it_clock(t):
    a = t * 2
    return ('<circle cx="0" cy="-150" r="140" fill="#fff" stroke="#333" stroke-width="14"/>'
            f'<path d="M 0 -150 L {math.sin(a) * 100:.0f} {-150 - math.cos(a) * 100:.0f} M 0 -150 L 50 -150" stroke="#222" stroke-width="12" stroke-linecap="round"/>')


def it_table(t):
    return ('<rect x="-260" y="-340" width="520" height="44" rx="8" fill="#9a6a3a"/>'
            '<rect x="-240" y="-296" width="32" height="296" fill="#7a5233"/><rect x="208" y="-296" width="32" height="296" fill="#7a5233"/>')


def it_cupboard(t):
    return ('<rect x="-140" y="-460" width="280" height="460" fill="#8a5a32" stroke="#5b3b22" stroke-width="10"/>'
            '<path d="M 0 -460 V 0" stroke="#5b3b22" stroke-width="8"/><circle cx="-20" cy="-230" r="10" fill="#e6b422"/><circle cx="20" cy="-230" r="10" fill="#e6b422"/>')


def it_crowd(t):
    o = []
    for k in range(9):
        x = -330 + k * 82
        y = -((k * 37) % 30) + math.sin(t * 6 + k) * 6
        c = ["#5b6c8a", "#8a5b6c", "#6c8a5b", "#8a7a5b", "#5b8a86"][k % 5]
        o.append(f'<circle cx="{x}" cy="{y - 300:.0f}" r="36" fill="#a8714c"/><rect x="{x - 42}" y="{y - 262:.0f}" width="84" height="170" rx="30" fill="{c}"/>'
                 f'<rect x="{x - 30}" y="{y - 100:.0f}" width="24" height="100" fill="#333"/><rect x="{x + 6}" y="{y - 100:.0f}" width="24" height="100" fill="#333"/>')
    return "".join(o)


def it_hospital_sign(t):
    return ('<rect x="-12" y="-300" width="24" height="300" fill="#666"/><rect x="-160" y="-420" width="320" height="130" rx="16" fill="#1f7a4a"/>'
            f'<text x="0" y="-335" {FONT} font-size="56" fill="#fff" text-anchor="middle">अस्पताल</text>')


def it_number_112(t):
    return ('<circle cx="0" cy="-140" r="140" fill="#e01010"/>'
            f'<text x="0" y="-108" {FONT} font-size="100" fill="#fff" text-anchor="middle">112</text>')


ITEMS = {
    # নাম: (ফাংশন, নোঙর, বিবরণ)
    "snake": (it_snake, "ground", "a snake on the ground"),
    "dog": (it_dog, "ground", "a dog"),
    "bees": (it_bees, "ground", "a swarm of bees"),
    "car": (it_car, "ground", "a car (side view)"),
    "bus": (it_bus, "ground", "a bus"),
    "truck": (it_truck, "ground", "a truck"),
    "motorbike": (it_motorbike, "ground", "a motorbike"),
    "ambulance": (it_ambulance, "ground", "an ambulance with flashing light"),
    "train": (it_train, "ground", "a train"),
    "boat": (it_boat, "ground", "a small boat"),
    "tyre": (it_tyre, "ground", "a car tyre/wheel"),
    "warning_triangle": (it_warning_triangle, "ground", "red warning triangle (road breakdown)"),
    "traffic_light": (it_traffic_light, "ground", "traffic signal"),
    "helmet": (it_helmet, "ground", "a bike helmet"),
    "fire": (it_fire, "ground", "flames"),
    "smoke": (it_smoke, "ground", "rising dark smoke"),
    "gas_cylinder": (it_gas_cylinder, "ground", "red LPG gas cylinder"),
    "stove": (it_stove, "ground", "gas stove (put on kitchen counter: y=counter)"),
    "pan_fire": (it_pan_fire, "ground", "frying pan with oil fire"),
    "pressure_cooker": (it_pressure_cooker, "ground", "pressure cooker with steam"),
    "socket": (it_socket, "center", "electric wall socket with sparks"),
    "spark_wire": (it_spark_wire, "center", "broken electric wire with sparks"),
    "main_switch": (it_main_switch, "center", "main electric switch box (MAIN)"),
    "extinguisher": (it_extinguisher, "ground", "fire extinguisher"),
    "bucket": (it_bucket, "ground", "bucket of water"),
    "wet_cloth": (it_wet_cloth, "ground", "wet cloth/towel"),
    "door": (it_door, "ground", "a door"),
    "window": (it_window, "center", "a window"),
    "phone": (it_phone, "center", "big mobile phone showing 112"),
    "phone_share": (it_phone_share, "center", "mobile phone showing a share icon"),
    "torch": (it_torch, "center", "torch/flashlight with beam"),
    "whistle": (it_whistle, "center", "a whistle being blown"),
    "first_aid_box": (it_first_aid_box, "ground", "green first-aid box"),
    "cloth": (it_cloth, "ground", "clean folded cloth"),
    "water_bottle": (it_water_bottle, "ground", "water bottle"),
    "glass_water": (it_glass_water, "ground", "glass of water"),
    "umbrella": (it_umbrella, "ground", "umbrella"),
    "tree": (it_tree, "ground", "a big tree"),
    "rock": (it_rock, "ground", "a rock"),
    "rubble": (it_rubble, "ground", "fallen bricks/rubble"),
    "house": (it_house, "ground", "a house"),
    "hut": (it_hut, "ground", "a village hut"),
    "rope": (it_rope, "ground", "coiled rope"),
    "stick": (it_stick, "ground", "a long stick/branch"),
    "life_ring": (it_life_ring, "center", "life ring / life buoy"),
    "life_jacket": (it_life_jacket, "ground", "life jacket"),
    "sandbag": (it_sandbag, "ground", "sandbags"),
    "ice": (it_ice, "ground", "ice cube"),
    "knife": (it_knife, "center", "a knife"),
    "watch": (it_watch, "center", "wrist watch"),
    "diya": (it_diya, "ground", "oil lamp (for 'jhaad-phoonk' / superstition)"),
    "sun": (it_sun, "center", "hot sun"),
    "cloud_rain": (it_cloud_rain, "center", "rain cloud"),
    "lightning": (it_lightning, "center", "lightning bolt"),
    "wave": (it_wave, "ground", "big sea wave"),
    "heart": (it_heart, "center", "beating heart icon"),
    "thermometer": (it_thermometer, "center", "thermometer (heat/fever)"),
    "clock": (it_clock, "center", "clock (time matters)"),
    "table": (it_table, "ground", "strong table (take cover under it)"),
    "cupboard": (it_cupboard, "ground", "tall cupboard"),
    "crowd": (it_crowd, "ground", "a crowd of people"),
    "hospital_sign": (it_hospital_sign, "ground", "hospital sign board"),
    "number_112": (it_number_112, "center", "big red 112 badge"),
}


def item(name, t):
    fn, anchor, _ = ITEMS.get(name, ITEMS["number_112"])
    return fn(t), anchor


# ------------------------------------------------------------------ চিহ্ন
def mark(kind, x, y, u, t, k, text="", to=None, color=None):
    """k = আসার অগ্রগতি (০–১)"""
    if k <= 0:
        return ""
    txt = esc(text)
    if kind == "cross":
        r = 110 * u
        return (f'<g transform="translate({x:.0f} {y:.0f}) scale({k:.3f})"><circle r="{r:.0f}" fill="none" stroke="#e01010" stroke-width="{r * 0.16:.0f}"/>'
                f'<path d="M {-r * .55:.0f} {-r * .55:.0f} L {r * .55:.0f} {r * .55:.0f} M {r * .55:.0f} {-r * .55:.0f} L {-r * .55:.0f} {r * .55:.0f}" '
                f'stroke="#e01010" stroke-width="{r * 0.2:.0f}" stroke-linecap="round"/></g>')
    if kind == "tick":
        r = 80 * u
        return (f'<g transform="translate({x:.0f} {y:.0f}) scale({k:.3f})"><circle r="{r:.0f}" fill="#1fa84a" stroke="#fff" stroke-width="8"/>'
                f'<path d="M {-r * .45:.0f} 0 L {-r * .1:.0f} {r * .38:.0f} L {r * .5:.0f} {-r * .38:.0f}" stroke="#fff" stroke-width="{r * 0.2:.0f}" '
                'fill="none" stroke-linecap="round" stroke-linejoin="round"/></g>')
    if kind == "warn":
        r = 90 * u
        return (f'<g transform="translate({x:.0f} {y:.0f}) scale({k:.3f})"><path d="M 0 {-r:.0f} L {r * 1.1:.0f} {r * .85:.0f} L {-r * 1.1:.0f} {r * .85:.0f} Z" '
                f'fill="#ffd400" stroke="#222" stroke-width="8" stroke-linejoin="round"/>'
                f'<path d="M 0 {-r * .35:.0f} V {r * .3:.0f}" stroke="#222" stroke-width="{r * 0.18:.0f}" stroke-linecap="round"/>'
                f'<circle cy="{r * .58:.0f}" r="{r * .1:.0f}" fill="#222"/></g>')
    if kind == "pulse":
        rr = (40 + ((t * 70) % 70)) * u
        return (f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rr:.0f}" fill="none" stroke="#e01010" stroke-width="{8 * u:.0f}" opacity="{k * (1 - ((t * 70) % 70) / 70):.2f}"/>'
                f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{12 * u:.0f}" fill="#e01010" opacity="{k:.2f}"/>')
    if kind == "arrow" and to:
        tx, ty = to
        ex, ey = x + (tx - x) * k, y + (ty - y) * k
        ang = math.atan2(ey - y, ex - x)
        h = 46 * u
        c = color or "#ffd400"
        return (f'<path d="M {x:.0f} {y:.0f} L {ex:.0f} {ey:.0f}" stroke="#222" stroke-width="{24 * u:.0f}" stroke-linecap="round"/>'
                f'<path d="M {x:.0f} {y:.0f} L {ex:.0f} {ey:.0f}" stroke="{c}" stroke-width="{14 * u:.0f}" stroke-linecap="round"/>'
                f'<path d="M {ex + math.cos(ang) * h * 0.6:.0f} {ey + math.sin(ang) * h * 0.6:.0f} L {ex + math.cos(ang + 2.4) * h:.0f} {ey + math.sin(ang + 2.4) * h:.0f} '
                f'L {ex + math.cos(ang - 2.4) * h:.0f} {ey + math.sin(ang - 2.4) * h:.0f} Z" fill="{c}" stroke="#222" stroke-width="5"/>')
    if kind == "label":
        size = 58 * u
        w = max(2, len(text)) * size * 0.52 + 70 * u
        c = color or "#1fa84a"
        return (f'<g transform="translate({x:.0f} {y:.0f}) scale({k:.3f})"><rect x="{-w / 2:.0f}" y="{-size * 0.95:.0f}" width="{w:.0f}" height="{size * 1.7:.0f}" '
                f'rx="{size * 0.5:.0f}" fill="{c}" stroke="#fff" stroke-width="6"/>'
                f'<text x="0" y="{size * 0.3:.0f}" {FONT} font-size="{size:.0f}" fill="#fff" text-anchor="middle">{txt}</text></g>')
    if kind == "bubble":
        size = 62 * u
        w = max(3, len(text)) * size * 0.5 + 90 * u
        h = size * 2
        return (f'<g transform="translate({x:.0f} {y:.0f}) scale({k:.3f})"><path d="M {-w / 2:.0f} {-h / 2:.0f} H {w / 2:.0f} V {h / 2:.0f} H {-w * 0.1:.0f} '
                f'L {-w * 0.3:.0f} {h / 2 + 50 * u:.0f} L {-w * 0.25:.0f} {h / 2:.0f} H {-w / 2:.0f} Z" fill="#fff" stroke="#222" stroke-width="7" stroke-linejoin="round"/>'
                f'<text x="0" y="{size * 0.35:.0f}" {FONT} font-size="{size:.0f}" fill="#222" text-anchor="middle">{txt}</text></g>')
    if kind == "number":
        size = 150 * u
        return (f'<g transform="translate({x:.0f} {y:.0f}) scale({k:.3f})">'
                f'<text x="0" y="{size * 0.35:.0f}" {FONT} font-size="{size:.0f}" fill="{color or "#ffd400"}" stroke="#222" stroke-width="{12 * u:.0f}" '
                f'paint-order="stroke" text-anchor="middle">{txt}</text></g>')
    return ""


MARKS = ["cross", "tick", "warn", "pulse", "arrow", "label", "bubble", "number"]


def catalog():
    """এজেন্টদের জন্য: কী কী আঁকা যায়"""
    bgs = "\n".join(f"  - {k}: {v[1]}" for k, v in BGS.items())
    its = ", ".join(f"{k} ({v[2]})" for k, v in ITEMS.items())
    return bgs, its
