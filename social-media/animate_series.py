#!/usr/bin/env python3
"""Sonoran Veil in motion — seamless 12s loops of the seven plates.
Renders 6s of unique frames (24fps, supersampled 2x) piped to ffmpeg,
then losslessly doubles the loop. Usage: python3 animate_series.py [plate_no]"""

import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
import imageio_ffmpeg

import make_series as ms
from make_series import (S, W, H, ESPRESSO, GOLD, SAND, PORCELAIN, BONE,
                         BLUSH, PALE_SAGE, lerp, chrome)

FPS, SECS = 24, 6
N = FPS * SECS
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "videos")
os.makedirs(OUT, exist_ok=True)
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
TAU = 2 * math.pi


def np_vgrad(top, bottom, seed):
    ramp = np.linspace(0, 1, H)[:, None, None]
    arr = np.array(top, float) + (np.array(bottom, float) - np.array(top, float)) * ramp
    arr = np.repeat(arr, W, axis=1)
    rng = np.random.default_rng(seed)
    arr += rng.normal(0, 4.5, (H, W))[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


# ---------- animated motifs (t in [0,1), perfect loops) ----------
def anim_smoothing(im, t):
    d = ImageDraw.Draw(im, "RGBA")
    top, bot, n = 235 * S, 745 * S, 34
    for i in range(n):
        u = i / (n - 1)
        y0 = top + (bot - top) * u
        amp = (1 - u) ** 2.2 * 26 * S
        freq = 3.0 + 2.0 * (1 - u)
        pts = []
        for x in range(150 * S, W - 150 * S + 1, 4 * S):
            ph = (x - 150 * S) / (W - 300 * S) * freq * TAU
            pts.append((x, y0 + amp * math.sin(ph + i * 0.55 - TAU * t)))
        col = ESPRESSO + (150,) if i < n - 1 else GOLD + (255,)
        d.line(pts, fill=col, width=S if i < n - 1 else 2 * S)


def anim_ripples(im, t):
    d = ImageDraw.Draw(im, "RGBA")
    cx, cy = W * 0.5, 490 * S
    for i in range(27):
        f = i - 1 + t
        if f < 0:
            continue
        r = (14 + f * 13.5) * S
        alpha = 190 * max(0.0, 1 - f / 30)
        if f < 1:
            alpha *= f            # fade in at birth
        gold_r = (14 + 7 * 13.5) * S
        d.ellipse([cx - r, cy - r * 0.62, cx + r, cy + r * 0.62],
                  outline=ESPRESSO + (int(alpha),), width=S)
        d.ellipse([cx - gold_r, cy - gold_r * 0.62, cx + gold_r, cy + gold_r * 0.62],
                  outline=GOLD + (255,), width=2 * S)
    pr = (5 + 1.5 * math.sin(TAU * t)) * S
    d.ellipse([cx - pr, cy - pr, cx + pr, cy + pr], fill=GOLD)


def anim_sun(im, t):
    d = ImageDraw.Draw(im, "RGBA")
    cx, cy = W / 2, 640 * S
    for i in range(23):
        f = i + t
        r = (300 - f * 13) * S
        if r < 10 * S:
            continue
        alpha = 165.0
        if f < 1:
            alpha *= f
        if f > 21:
            alpha *= max(0.0, 22 - f)
        d.arc([cx - r, cy - r, cx + r, cy + r], 180, 360,
              fill=ESPRESSO + (int(alpha),), width=S)
    gr = (300 - 4 * 13) * S
    d.arc([cx - gr, cy - gr, cx + gr, cy + gr], 180, 360, fill=GOLD + (255,), width=2 * S)
    d.line([(150 * S, cy), (W - 150 * S, cy)], fill=ESPRESSO + (220,), width=S)
    for i in range(1, 4):
        y = cy + i * 16 * S
        inset = 150 * S + i * 60 * S
        d.line([(inset, y), (W - inset, y)], fill=ESPRESSO + (120,), width=S)


def _stipple_dots():
    import random
    rng = random.Random(42)
    top, bot = 235 * S, 745 * S
    cols, rows = 42, 30
    dots = []
    for j in range(rows):
        u = j / (rows - 1)
        y = top + (bot - top) * u
        keep = 0.15 + 0.85 * u
        for i in range(cols):
            if rng.random() > keep:
                continue
            x = 165 * S + i * (W - 330 * S) / (cols - 1)
            jx = rng.uniform(-3, 3) * S * (1 - u)
            r = (1.1 + 1.9 * u) * S
            gold = rng.random() < 0.045
            dots.append((x + jx, y, r, gold, 120 + 120 * u, rng.random()))
    return dots

DOTS = _stipple_dots()

def anim_stipple(im, t):
    d = ImageDraw.Draw(im, "RGBA")
    for x, y, r, gold, base_a, ph in DOTS:
        tw = 0.7 + 0.3 * math.sin(TAU * (t + ph))
        if gold:
            col = GOLD + (int(255 * (0.55 + 0.45 * math.sin(TAU * (t + ph)))),)
        else:
            col = ESPRESSO + (int(base_a * tw),)
        d.ellipse([x - r, y - r, x + r, y + r], fill=col)


def anim_contours(im, t):
    d = ImageDraw.Draw(im, "RGBA")
    cx, cy = W / 2, 490 * S
    import random
    rng = random.Random(11)
    phases = [rng.uniform(0, TAU) for _ in range(4)]
    for i in range(16):
        base = (40 + i * 17.5) * S
        pts = []
        for adeg in range(0, 361, 3):
            a = math.radians(adeg)
            wob = (math.sin(2 * a + phases[0] + TAU * t) * 0.16 +
                   math.sin(3 * a + phases[1] - TAU * t) * 0.10 +
                   math.sin(5 * a + phases[2] + TAU * t) * 0.05)
            r = base * (1 + wob * (0.35 + i * 0.03))
            pts.append((cx + r * math.cos(a) * 1.25, cy + r * math.sin(a) * 0.78))
        col = GOLD + (255,) if i == 5 else ESPRESSO + (150,)
        d.line(pts, fill=col, width=2 * S if i == 5 else S)


def anim_phases(im, t):
    d = ImageDraw.Draw(im, "RGBA")
    n, r = 5, 62 * S
    cy = 470 * S
    xs = [W / 2 + (i - (n - 1) / 2) * 175 * S for i in range(n)]
    fade = 1.0 if t < 5 / 6 else max(0.0, (1 - t) * 6)   # graceful exit
    for i, x in enumerate(xs):
        u = i / (n - 1)
        d.ellipse([x - r, cy - r, x + r, cy + r], outline=ESPRESSO + (210,), width=S)
        if u > 0:
            start, end = i / 6, (i + 1) / 6
            prog = min(1.0, max(0.0, (t - start) / (end - start)))
            prog = prog * prog * (3 - 2 * prog)          # smoothstep
            if prog > 0:
                fr = r * math.sqrt(u) * 0.92 * prog
                d.ellipse([x - fr, cy - fr, x + fr, cy + fr],
                          fill=lerp(SAND, GOLD, u) + (int(255 * fade),))
        if i < n - 1:
            d.line([(x + r + 14 * S, cy), (xs[i + 1] - r - 14 * S, cy)],
                   fill=ESPRESSO + (110,), width=S)
    for i, x in enumerate(xs):
        d.line([(x, cy + r + 26 * S), (x, cy + r + 38 * S)], fill=ESPRESSO + (170,), width=S)
    d.line([(xs[0], cy + r + 32 * S), (xs[-1], cy + r + 32 * S)], fill=ESPRESSO + (90,), width=S)


def anim_vesica(im, t):
    d = ImageDraw.Draw(im, "RGBA")
    cy = 480 * S
    off = 118 * S
    for i in range(14):
        f = i - 1 + t
        if f < 0:
            continue
        r = (28 + f * 15) * S
        alpha = 140 * max(0.0, 1 - f / 16)
        if f < 1:
            alpha *= f
        for cx in (W / 2 - off, W / 2 + off):
            d.ellipse([cx - r, cy - r, cx + r, cy + r],
                      outline=ESPRESSO + (int(alpha),), width=S)
    gr = (28 + 8 * 15) * S
    for cx in (W / 2 - off, W / 2 + off):
        d.ellipse([cx - gr, cy - gr, cx + gr, cy + gr], outline=GOLD + (255,), width=2 * S)


ANIMS = {1: anim_smoothing, 2: anim_ripples, 3: anim_sun, 4: anim_stipple,
         5: anim_contours, 6: anim_phases, 7: anim_vesica}


def render(idx):
    p = ms.PLATES[idx - 1]
    base = np_vgrad(*p["bg"], seed=idx)
    chrome(base, p["no"], p["title"], p["sub"], title_size=p.get("title_size", 100))
    half = os.path.join(OUT, f"plate_{idx}_6s.mp4")
    final = os.path.join(OUT, f"plate_{idx}.mp4")
    cmd = [FFMPEG, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "1080x1080", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
           "-preset", "medium", "-movflags", "+faststart", half]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for k in range(N):
        frame = base.copy()
        ANIMS[idx](frame, k / N)
        frame = frame.resize((1080, 1080), Image.LANCZOS)
        proc.stdin.write(frame.tobytes())
    proc.stdin.close()
    proc.wait()
    subprocess.run([FFMPEG, "-y", "-stream_loop", "1", "-i", half,
                    "-c", "copy", final],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    os.remove(half)
    print("rendered", final, os.path.getsize(final) // 1024, "KB", flush=True)


if __name__ == "__main__":
    targets = [int(a) for a in sys.argv[1:]] or list(range(1, 8))
    for idx in targets:
        render(idx)
