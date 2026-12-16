import io
import os
import random
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont

W, H = 1000, 1500
FONT_DIR = os.path.join(os.path.dirname(__file__), "assets", "fonts")
BOLD_FALLBACKS = ["C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
REG_FALLBACKS = ["C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]

PALETTES = [
    {"name": "blush", "bg": "#FDE8EC", "ink": "#3B2A35", "accent": "#E0457B", "card": "#FFFFFF", "soft": "#F8C9D4"},
    {"name": "sage",  "bg": "#E6F0E6", "ink": "#24352B", "accent": "#3F8F63", "card": "#FFFFFF", "soft": "#C8DFCB"},
    {"name": "sky",   "bg": "#E4EFFA", "ink": "#1F2E40", "accent": "#3C7DC4", "card": "#FFFFFF", "soft": "#C4DAF1"},
    {"name": "sand",  "bg": "#FBF0E1", "ink": "#3A2E22", "accent": "#D98B3A", "card": "#FFFFFF", "soft": "#F3DDBE"},
    {"name": "lilac", "bg": "#EEE7F8", "ink": "#2F2640", "accent": "#8A5CC8", "card": "#FFFFFF", "soft": "#DACBF0"},
]


@lru_cache(maxsize=64)
def font(bold: bool, size: int):
    name = "Poppins-Bold.ttf" if bold else "Poppins-Regular.ttf"
    paths = [os.path.join(FONT_DIR, name)] + (BOLD_FALLBACKS if bold else REG_FALLBACKS)
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default(size)


def mix(a: str, b: str, t: float) -> str:
    a, b = a.lstrip("#"), b.lstrip("#")
    ca = [int(a[i:i + 2], 16) for i in (0, 2, 4)]
    cb = [int(b[i:i + 2], 16) for i in (0, 2, 4)]
    return "#%02x%02x%02x" % tuple(int(x + (y - x) * t) for x, y in zip(ca, cb))


def tw(d, text, f):
    return d.textlength(text, font=f)


def rr(d, box, r, fill):
    d.rounded_rectangle(box, radius=r, fill=fill)


def wrap(d, text, f, max_w):
    lines, cur = [], ""
    for word in str(text).split():
        trial = (cur + " " + word).strip()
        if tw(d, trial, f) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def text_box(d, text, box, bold, start, minsize, fill, align="left", valign="top"):
    """Draw text that shrinks until it fits the box."""
    x0, y0, x1, y1 = box
    mw, mh = x1 - x0, y1 - y0
    size = start
    while True:
        f = font(bold, size)
        lines = wrap(d, text, f, mw)
        lh = int(size * 1.22)
        total = lh * len(lines)
        fits = total <= mh and all(tw(d, l, f) <= mw for l in lines)
        if fits or size <= minsize:
            break
        size -= 2
    y = y0 + ((mh - total) // 2 if valign == "middle" else 0)
    for line in lines:
        w = tw(d, line, f)
        x = x0 + ((mw - w) / 2 if align == "center" else 0)
        d.text((x, y), line, font=f, fill=fill)
        y += lh


def footer(d, c, y, pill_fill, pill_text, muted):
    rr(d, (140, y, 860, y + 84), 42, pill_fill)
    text_box(d, c["cta"], (170, y, 830, y + 84), True, 32, 20, pill_text, "center", "middle")
    text_box(d, c["source"], (80, y + 104, 920, y + 144), False, 26, 18, muted, "center", "middle")


def t_cards(d, p, c):
    d.rectangle((0, 0, W, H), fill=p["bg"])
    text_box(d, c["brand"].upper(), (80, 60, 920, 110), False, 30, 20, p["accent"], "center")
    text_box(d, c["headline"], (80, 140, 920, 520), True, 96, 44, p["ink"], "center", "middle")
    rr(d, (440, 545, 560, 555), 5, p["accent"])
    pts = c["points"]
    n, gap, top, bottom = len(pts), 24, 600, 1260
    h = min(190, (bottom - top - gap * (n - 1)) // n)
    for i, pt in enumerate(pts):
        y = top + i * (h + gap)
        rr(d, (80, y, 920, y + h), 28, p["card"])
        cx, cy = 150, y + h // 2
        d.ellipse((cx - 34, cy - 34, cx + 34, cy + 34), fill=p["accent"])
        text_box(d, str(i + 1), (cx - 34, cy - 34, cx + 34, cy + 34), True, 40, 20, "#FFFFFF", "center", "middle")
        text_box(d, pt, (215, y + 16, 890, y + h - 16), False, 40, 24, p["ink"], "left", "middle")
    footer(d, c, 1310, p["accent"], "#FFFFFF", mix(p["ink"], p["bg"], 0.35))


def t_split(d, p, c):
    d.rectangle((0, 0, W, H), fill=p["card"])
    d.rectangle((0, 0, W, 640), fill=p["accent"])
    light = mix(p["accent"], "#FFFFFF", 0.18)
    d.ellipse((650, -180, 1180, 350), fill=light)
    d.ellipse((-120, 430, 260, 810), fill=light)
    d.rectangle((0, 640, W, 700), fill=p["card"])
    text_box(d, c["brand"].upper(), (80, 70, 920, 120), False, 30, 20, "#FFFFFF")
    text_box(d, c["headline"], (80, 160, 920, 590), True, 100, 46, "#FFFFFF", "left", "middle")
    pts = c["points"]
    n, top, bottom = len(pts), 720, 1260
    h = min(150, (bottom - top) // n)
    for i, pt in enumerate(pts):
        y = top + i * h
        cy = y + h // 2
        d.ellipse((80, cy - 16, 112, cy + 16), fill=p["accent"])
        text_box(d, pt, (140, y + 6, 920, y + h - 6), False, 40, 24, p["ink"], "left", "middle")
    footer(d, c, 1310, p["accent"], "#FFFFFF", mix(p["ink"], "#FFFFFF", 0.4))


def t_bold(d, p, c):
    d.rectangle((0, 0, W, H), fill=p["ink"])
    light = p["bg"]
    text_box(d, c["brand"].upper(), (80, 70, 920, 120), False, 30, 20, p["accent"])
    text_box(d, c["headline"], (80, 150, 920, 560), True, 100, 46, light, "left", "middle")
    rr(d, (80, 590, 200, 602), 6, p["accent"])
    pts = c["points"]
    n, top, bottom = len(pts), 650, 1270
    h = min(170, (bottom - top) // n)
    for i, pt in enumerate(pts):
        y = top + i * h
        text_box(d, f"{i + 1:02d}", (80, y, 230, y + h), True, 64, 30, p["accent"], "left", "middle")
        text_box(d, pt, (250, y + 8, 920, y + h - 8), False, 40, 24, light, "left", "middle")
        d.line((80, y + h, 920, y + h), fill=mix(p["ink"], light, 0.25), width=2)
    footer(d, c, 1310, p["accent"], "#FFFFFF", mix(light, p["ink"], 0.35))


def t_frame(d, p, c):
    d.rectangle((0, 0, W, H), fill=p["soft"])
    d.ellipse((-160, -160, 260, 260), fill=mix(p["soft"], p["accent"], 0.25))
    d.ellipse((760, 1250, 1160, 1650), fill=mix(p["soft"], p["accent"], 0.25))
    rr(d, (50, 50, 950, 1460), 48, p["card"])
    text_box(d, c["brand"].upper(), (110, 100, 890, 150), False, 30, 20, p["accent"], "center")
    text_box(d, c["headline"], (110, 190, 890, 540), True, 92, 44, p["accent"], "center", "middle")
    d.line((400, 575, 600, 575), fill=p["soft"], width=6)
    pts = c["points"]
    n, top, bottom = len(pts), 620, 1250
    h = min(170, (bottom - top) // n)
    for i, pt in enumerate(pts):
        y = top + i * h
        text_box(d, pt, (130, y + 8, 870, y + h - 8), False, 40, 24, p["ink"], "center", "middle")
        if i < n - 1:
            d.line((300, y + h, 700, y + h), fill=p["soft"], width=3)
    footer(d, c, 1310, p["accent"], "#FFFFFF", mix(p["ink"], "#FFFFFF", 0.4))


TEMPLATES = {"cards": t_cards, "split": t_split, "bold": t_bold, "frame": t_frame}


def pick_design(recent: list[str]) -> tuple[str, str]:
    """Avoid repeating a recent template/palette combination or the same template twice in a row."""
    last_t = recent[0].split(":")[0] if recent else None
    combos = [(t, p["name"]) for t in TEMPLATES for p in PALETTES
              if f"{t}:{p['name']}" not in recent and t != last_t]
    if not combos:
        combos = [(t, p["name"]) for t in TEMPLATES for p in PALETTES]
    return random.choice(combos)


def render(content: dict, template: str, palette_name: str) -> bytes:
    palette = next(p for p in PALETTES if p["name"] == palette_name)
    img = Image.new("RGB", (W, H), "#FFFFFF")
    d = ImageDraw.Draw(img)
    TEMPLATES[template](d, palette, content)
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    return buf.getvalue()