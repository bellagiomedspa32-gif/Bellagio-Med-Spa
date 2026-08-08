#!/usr/bin/env python3
"""Sonoran Veil — a seven-plate series for Bellagio Med Spa.
Each plate: 1080x1080, drawn at 2x and downsampled for crispness."""

import math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

S = 2                      # supersample factor
W = H = 1080 * S
FONTS = "/root/.claude/skills/canvas-design/canvas-fonts"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "plates")
os.makedirs(OUT, exist_ok=True)

# ---------- palette (mineral, warm) ----------
BONE      = (244, 237, 228)
PORCELAIN = (247, 242, 235)
SAND      = (231, 218, 202)
BLUSH     = (226, 200, 182)
CLAY      = (185, 122, 94)
SAGE      = (196, 203, 184)
PALE_SAGE = (222, 226, 213)
ESPRESSO  = (58, 46, 40)
GOLD      = (176, 141, 87)

def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)

def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def vgrad(top, bottom):
    """Vertical gradient base."""
    im = Image.new("RGB", (W, H))
    px = im.load()
    for y in range(H):
        c = lerp(top, bottom, y / (H - 1))
        for x in range(0, W, W):
            pass
        ImageDraw.Draw(im).line([(0, y), (W, y)], fill=c)
    return im

def grain(im, strength=5.0, seed=7):
    rng = np.random.default_rng(seed)
    arr = np.asarray(im).astype(np.int16)
    noise = rng.normal(0, strength, arr.shape[:2])[..., None]
    arr = np.clip(arr + noise, 0, 255).astype(np.uint8)
    return Image.fromarray(arr)

def tracked(draw, xy, text, fnt, fill, tracking, anchor="mm"):
    """Letter-spaced text, centered on xy when anchor='mm'."""
    widths = [draw.textlength(ch, font=fnt) for ch in text]
    total = sum(widths) + tracking * (len(text) - 1)
    x = xy[0] - total / 2 if anchor[0] == "m" else xy[0]
    for ch, w in zip(text, widths):
        draw.text((x, xy[1]), ch, font=fnt, fill=fill, anchor="l" + anchor[1])
        x += w + tracking

# ---------- shared chrome ----------
def chrome(im, plate_no, title, subtitle, ink=ESPRESSO, gold=GOLD,
           title_size=100, title_font="Italiana-Regular.ttf"):
    d = ImageDraw.Draw(im)
    f_word  = font("Jura-Medium.ttf", 27 * S)
    f_tiny  = font("Jura-Light.ttf", 21 * S)
    f_title = font(title_font, title_size * S)
    f_sub   = font("Jura-Light.ttf", 23 * S)

    # top wordmark
    tracked(d, (W / 2, 96 * S), "B E L L A G I O", f_word, ink, 10 * S)
    tracked(d, (W / 2, 132 * S), "M E D  S P A", f_tiny, ink, 8 * S)
    d.line([(W / 2 - 22 * S, 164 * S), (W / 2 + 22 * S, 164 * S)], fill=gold, width=S)

    # corner markers
    f_mark = font("Jura-Light.ttf", 19 * S)
    tracked(d, (92 * S, 97 * S), f"PL. {plate_no}", f_mark, ink, 3 * S, anchor="lm")
    t = "ARCADIA · AZ"
    wt = sum(d.textlength(c, font=f_mark) for c in t) + 3 * S * (len(t) - 1)
    tracked(d, (W - 92 * S - wt, 97 * S), t, f_mark, ink, 3 * S, anchor="lm")

    # bottom title block — rule sits clear of any descenders
    d.text((W / 2, 866 * S), title, font=f_title, fill=ink, anchor="mm")
    bbox = d.textbbox((W / 2, 866 * S), title, font=f_title, anchor="mm")
    rule_y = min(bbox[3] + 20 * S, 950 * S)
    d.line([(W / 2 - 30 * S, rule_y), (W / 2 + 30 * S, rule_y)], fill=gold, width=S)
    tracked(d, (W / 2, min(rule_y + 38 * S, 988 * S)), subtitle, f_sub, ink, 7 * S)

# ---------- motifs ----------
def motif_smoothing(im):
    """Waves that relax into perfectly straight lines — the softened line."""
    d = ImageDraw.Draw(im, "RGBA")
    top, bot, n = 235 * S, 745 * S, 34
    for i in range(n):
        t = i / (n - 1)
        y0 = top + (bot - top) * t
        amp = (1 - t) ** 2.2 * 26 * S
        freq = 3.0 + 2.0 * (1 - t)
        pts = []
        for x in range(150 * S, W - 150 * S + 1, 4 * S):
            ph = (x - 150 * S) / (W - 300 * S) * freq * 2 * math.pi
            pts.append((x, y0 + amp * math.sin(ph + i * 0.55)))
        col = ESPRESSO + (150,) if i < n - 1 else GOLD + (255,)
        d.line(pts, fill=col, width=S if i < n - 1 else 2 * S)

def motif_ripples(im):
    """Concentric rings from a single drop, off-center."""
    d = ImageDraw.Draw(im, "RGBA")
    cx, cy = W * 0.5, 490 * S
    for i in range(26):
        r = (14 + i * 13.5) * S
        alpha = int(190 * (1 - i / 30))
        col = GOLD + (255,) if i == 7 else ESPRESSO + (alpha,)
        wdt = 2 * S if i == 7 else S
        d.ellipse([cx - r, cy - r * 0.62, cx + r, cy + r * 0.62],
                  outline=col, width=wdt)
    d.ellipse([cx - 5 * S, cy - 5 * S, cx + 5 * S, cy + 5 * S], fill=GOLD)

def motif_sun(im):
    """A setting desert sun of layered arcs — the summer reset."""
    d = ImageDraw.Draw(im, "RGBA")
    cx, cy = W / 2, 640 * S
    for i in range(22):
        r = (300 - i * 13) * S
        a = math.acos(min(1, (cy - 235 * S) / max(r, 1))) if r > 0 else 0
        col = GOLD + (255,) if i == 4 else ESPRESSO + (165,)
        d.arc([cx - r, cy - r, cx + r, cy + r], 180, 360,
              fill=col, width=2 * S if i == 4 else S)
    # horizon
    d.line([(150 * S, cy), (W - 150 * S, cy)], fill=ESPRESSO + (220,), width=S)
    for i in range(1, 4):
        y = cy + i * 16 * S
        inset = 150 * S + i * 60 * S
        d.line([(inset, y), (W - inset, y)], fill=ESPRESSO + (120,), width=S)

def motif_stipple(im):
    """A field of fine points densifying into renewed surface."""
    d = ImageDraw.Draw(im, "RGBA")
    rng = random.Random(42)
    top, bot = 235 * S, 745 * S
    cols, rows = 42, 30
    for j in range(rows):
        t = j / (rows - 1)
        y = top + (bot - top) * t
        keep = 0.15 + 0.85 * t
        for i in range(cols):
            if rng.random() > keep:
                continue
            x = 165 * S + i * (W - 330 * S) / (cols - 1)
            jx = rng.uniform(-3, 3) * S * (1 - t)
            r = (1.1 + 1.9 * t) * S
            gold = rng.random() < 0.045
            col = GOLD if gold else ESPRESSO + (int(120 + 120 * t),)
            d.ellipse([x + jx - r, y - r, x + jx + r, y + r], fill=col)

def motif_contours(im):
    """Topographic intervals around a quiet organic form."""
    d = ImageDraw.Draw(im, "RGBA")
    cx, cy = W / 2, 490 * S
    rng = random.Random(11)
    phases = [rng.uniform(0, 2 * math.pi) for _ in range(4)]
    for i in range(16):
        base = (40 + i * 17.5) * S
        pts = []
        for adeg in range(0, 361, 3):
            a = math.radians(adeg)
            wob = (math.sin(2 * a + phases[0]) * 0.16 +
                   math.sin(3 * a + phases[1]) * 0.10 +
                   math.sin(5 * a + phases[2]) * 0.05)
            r = base * (1 + wob * (0.35 + i * 0.03))
            pts.append((cx + r * math.cos(a) * 1.25, cy + r * math.sin(a) * 0.78))
        col = GOLD + (255,) if i == 5 else ESPRESSO + (150,)
        d.line(pts, fill=col, width=2 * S if i == 5 else S)

def motif_phases(im):
    """From outline to gold — beginning, over time."""
    d = ImageDraw.Draw(im, "RGBA")
    n, r = 5, 62 * S
    cy = 470 * S
    xs = [W / 2 + (i - (n - 1) / 2) * 175 * S for i in range(n)]
    for i, x in enumerate(xs):
        t = i / (n - 1)
        d.ellipse([x - r, cy - r, x + r, cy + r], outline=ESPRESSO + (210,), width=S)
        if t > 0:
            fr = r * math.sqrt(t) * 0.92
            fill_col = lerp(SAND, GOLD, t)
            d.ellipse([x - fr, cy - fr, x + fr, cy + fr], fill=fill_col)
        if i < n - 1:
            d.line([(x + r + 14 * S, cy), (xs[i + 1] - r - 14 * S, cy)],
                   fill=ESPRESSO + (110,), width=S)
    # measured ticks beneath
    for i, x in enumerate(xs):
        d.line([(x, cy + r + 26 * S), (x, cy + r + 38 * S)], fill=ESPRESSO + (170,), width=S)
    d.line([(xs[0], cy + r + 32 * S), (xs[-1], cy + r + 32 * S)],
           fill=ESPRESSO + (90,), width=S)

def motif_vesica(im):
    """Two systems of rings meeting — the conversation."""
    d = ImageDraw.Draw(im, "RGBA")
    cy = 480 * S
    off = 118 * S
    for i in range(13):
        r = (28 + i * 15) * S
        for cx in (W / 2 - off, W / 2 + off):
            col = GOLD + (255,) if i == 8 else ESPRESSO + (140,)
            d.ellipse([cx - r, cy - r, cx + r, cy + r],
                      outline=col, width=2 * S if i == 8 else S)

# ---------- plates ----------
PLATES = [
    dict(no="I",   bg=(PORCELAIN, SAND),        motif=motif_smoothing,
         title="Botox", sub="NATURAL RESULTS · LICENSED APRNS"),
    dict(no="II",  bg=(PORCELAIN, PALE_SAGE),   motif=motif_ripples,
         title="Hydrafacial", sub="GLOW · NO DOWNTIME"),
    dict(no="III", bg=(BONE, BLUSH),            motif=motif_sun,
         title="The Summer Reset", sub="CHEMICAL PEELS · DERMAPLANING", title_size=88),
    dict(no="IV",  bg=(PORCELAIN, BONE),        motif=motif_stipple,
         title="Microneedling + PRP", sub="COLLAGEN, NATURALLY", title_size=84),
    dict(no="V",   bg=(PALE_SAGE, BONE),        motif=motif_contours,
         title="Body Contouring", sub="SCULPT · TIGHTEN · REFINE", title_size=90),
    dict(no="VI",  bg=(BONE, SAND),             motif=motif_phases,
         title="Begin Today", sub="CARECREDIT · PATIENTFI · AFFIRM · HFD"),
    dict(no="VII", bg=(PORCELAIN, SAND),        motif=motif_vesica,
         title="The Consultation", sub="COMPLIMENTARY · ARCADIA, PHOENIX", title_size=88),
]

def main():
  for i, p in enumerate(PLATES, 1):
      im = vgrad(*p["bg"])
      p["motif"](im)
      chrome(im, p["no"], p["title"], p["sub"], title_size=p.get("title_size", 100))
      im = grain(im, 4.5, seed=i)
      im = im.resize((1080, 1080), Image.LANCZOS)
      path = os.path.join(OUT, f"plate_{i}.png")
      im.save(path)
      print("saved", path)

if __name__ == "__main__":
    main()
