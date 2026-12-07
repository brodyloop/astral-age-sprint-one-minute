#!/usr/bin/env python3
"""Astral Age Sprint: One Minute of Star Magic.

Generates a 60-second vertical (1080x1920) pilot video for an 80s New Age
space magic fantasy series, entirely procedurally: PIL + numpy visuals,
numpy-synthesised synth-pad audio, ffmpeg encode.

Concept: "The Last Lighthouse of Andromeda". A hooded traveller keeps a
chrome lighthouse on an asteroid. The beam sweeps a violet nebula, the
traveller climbs past glowing sigils, lights the lamp, and the beam becomes
a rainbow bridge reaching a distant ringed planet.

Everything is original: no borrowed art, music, footage or characters.
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 540, 960
FPS = 24
DUR = 60.0
NFRAMES = int(FPS * DUR)
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
FRAMES = os.path.join(OUT_DIR, ".frames")
AUDIO_WAV = os.path.join(OUT_DIR, ".audio.wav")
VIDEO = os.path.join(OUT_DIR, "video.mp4")

rng_global = np.random.default_rng(20261207)

# ---------------------------------------------------------------- palettes
VIOLET = [(0.00, (6, 3, 20)), (0.30, (34, 12, 72)), (0.55, (96, 30, 128)),
          (0.75, (178, 62, 140)), (0.90, (238, 130, 130)), (1.00, (255, 205, 150))]
TEAL = [(0.00, (4, 6, 22)), (0.35, (14, 42, 78)), (0.60, (24, 96, 120)),
        (0.80, (80, 170, 165)), (1.00, (200, 240, 210))]
EMBER = [(0.00, (10, 4, 16)), (0.35, (64, 18, 52)), (0.60, (150, 52, 70)),
         (0.82, (235, 130, 80)), (1.00, (255, 215, 140))]


def build_lut(stops):
    xs = [s[0] for s in stops]
    lut = np.zeros((256, 3), dtype=np.uint8)
    for ch in range(3):
        ys = [s[1][ch] for s in stops]
        lut[:, ch] = np.interp(np.linspace(0, 1, 256), xs, ys)
    return lut


def value_noise(w, h, gw, gh, rng):
    g = rng.random((gh, gw)).astype(np.float32)
    img = Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    return np.asarray(img, dtype=np.float32) / 255.0


def make_nebula(seed, stops, core_xy=None, core_strength=0.0):
    rng = np.random.default_rng(seed)
    n = (0.55 * value_noise(W, H, 6, 11, rng)
         + 0.30 * value_noise(W, H, 12, 22, rng)
         + 0.15 * value_noise(W, H, 26, 46, rng))
    n = (n - n.min()) / (n.max() - n.min())
    n = n ** 1.25
    img = build_lut(stops)[(n * 255).astype(np.uint8)]
    if core_xy is not None and core_strength > 0:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt((xx - core_xy[0]) ** 2 + (yy - core_xy[1]) ** 2) / (W * 0.9)
        glow = np.clip(1.0 - d, 0, 1) ** 2.2 * core_strength
        warm = np.array([255, 170, 110], dtype=np.float32)
        img = np.clip(img.astype(np.float32) + glow[..., None] * warm, 0, 255)
    return Image.fromarray(img.astype(np.uint8), "RGB")


def make_stars(seed, count=260):
    rng = np.random.default_rng(seed)
    xs = rng.random(count) * W
    ys = rng.random(count) * H
    rs = rng.random(count) ** 2 * 1.8 + 0.4
    ph = rng.random(count) * 2 * math.pi
    sp = 0.4 + rng.random(count) * 1.6
    cols = [(255, 255, 255), (200, 220, 255), (255, 225, 190), (255, 200, 220)]
    cs = [cols[i % len(cols)] for i in range(count)]
    return list(zip(xs, ys, rs, ph, sp, cs))


def draw_stars(layer, stars, t, alpha=1.0):
    d = ImageDraw.Draw(layer)
    for (x, y, r, ph, sp, c) in stars:
        tw = 0.55 + 0.45 * math.sin(t * sp + ph)
        a = int(255 * tw * alpha)
        if a <= 0:
            continue
        d.ellipse([x - r, y - r, x + r, y + r], fill=c + (a,))
        if r > 1.3:
            d.line([x - r * 2.2, y, x + r * 2.2, y], fill=c + (int(a * 0.5),), width=1)
            d.line([x, y - r * 2.2, x, y + r * 2.2], fill=c + (int(a * 0.5),), width=1)


def glow_disc(layer, cx, cy, r, color, alpha=200):
    """Soft radial glow: draw a filled circle on its own layer, blur, composite."""
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(g)
    gd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color + (alpha,))
    g = g.filter(ImageFilter.GaussianBlur(r * 0.55))
    layer.alpha_composite(g)


def add_layer(base, layer):
    base.alpha_composite(layer)


# ---------------------------------------------------------------- characters
def draw_traveller(layer, x, y, s, rim=(140, 220, 255), eye=(150, 235, 255),
                   staff=False, staff_glow=1.0):
    """Hooded traveller silhouette, feet at (x, y), scale s (1.0 ~ 150px tall)."""
    d = ImageDraw.Draw(layer)
    dark = (8, 5, 18, 255)
    # cloak
    pts = [(x - 15 * s, y - 96 * s), (x + 15 * s, y - 96 * s),
           (x + 26 * s, y - 20 * s), (x + 34 * s, y + 2 * s),
           (x + 20 * s, y + 4 * s), (x, y - 4 * s),
           (x - 20 * s, y + 4 * s), (x - 34 * s, y + 2 * s),
           (x - 26 * s, y - 20 * s)]
    d.polygon(pts, fill=dark)
    # hood
    d.ellipse([x - 16 * s, y - 128 * s, x + 16 * s, y - 94 * s], fill=dark)
    d.polygon([(x - 16 * s, y - 104 * s), (x, y - 132 * s), (x + 16 * s, y - 104 * s)],
              fill=dark)
    # face void + glowing eyes
    d.ellipse([x - 9 * s, y - 118 * s, x + 9 * s, y - 100 * s], fill=(3, 2, 9, 255))
    d.ellipse([x - 6 * s, y - 112 * s, x - 2 * s, y - 108 * s], fill=eye + (255,))
    d.ellipse([x + 2 * s, y - 112 * s, x + 6 * s, y - 108 * s], fill=eye + (255,))
    # rim light along the cloak edge
    rim_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rim_layer)
    rd.line([(x - 15 * s, y - 96 * s), (x - 26 * s, y - 20 * s), (x - 34 * s, y + 2 * s)],
            fill=rim + (220,), width=max(2, int(3 * s)))
    rd.line([(x + 15 * s, y - 96 * s), (x + 26 * s, y - 20 * s), (x + 34 * s, y + 2 * s)],
            fill=rim + (160,), width=max(2, int(2 * s)))
    rd.arc([x - 16 * s, y - 128 * s, x + 16 * s, y - 94 * s], 200, 340,
           fill=rim + (220,), width=max(2, int(3 * s)))
    rim_layer = rim_layer.filter(ImageFilter.GaussianBlur(1.5))
    layer.alpha_composite(rim_layer)
    if staff:
        sx = x + 34 * s
        d.line([sx, y + 2 * s, sx + 6 * s, y - 132 * s], fill=(20, 14, 34, 255),
               width=max(2, int(3 * s)))
        glow_disc(layer, sx + 6 * s, y - 136 * s, 26 * s * staff_glow,
                  (170, 230, 255), alpha=int(210 * staff_glow))
        d.ellipse([sx + 6 * s - 5 * s, y - 141 * s, sx + 6 * s + 5 * s, y - 131 * s],
                  fill=(230, 245, 255, 255))


def draw_lighthouse(layer, x, base_y, hgt, lamp_on=1.0, beam_angle=None,
                    beam_len=900, t=0.0):
    """Chrome lighthouse tower; base at (x, base_y), height hgt. Beam optional."""
    d = ImageDraw.Draw(layer)
    top_y = base_y - hgt
    # tower body: trapezoid, chrome bands
    body = [(x - 34, base_y), (x + 34, base_y), (x - 18, top_y), (x + 18, top_y)]
    d.polygon(body, fill=(168, 178, 198, 255))
    bands = 7
    for i in range(bands):
        y0 = top_y + (base_y - top_y) * i / bands
        y1 = top_y + (base_y - top_y) * (i + 1) / bands
        w0 = 18 + (34 - 18) * (base_y - y0) / (base_y - top_y)
        w1 = 18 + (34 - 18) * (base_y - y1) / (base_y - top_y)
        shade = (200, 208, 226, 255) if i % 2 == 0 else (120, 128, 152, 255)
        d.polygon([(x - w0, y0), (x + w0, y0), (x + w1, y1), (x - w1, y1)], fill=shade)
    # chrome highlight stripe
    d.polygon([(x - 8, top_y), (x - 2, top_y), (x + 6, base_y), (x - 2, base_y)],
              fill=(235, 240, 250, 160))
    # lamp room
    d.rectangle([x - 26, top_y - 34, x + 26, top_y], fill=(40, 44, 66, 255))
    d.rectangle([x - 30, top_y - 40, x + 30, top_y - 34], fill=(150, 158, 180, 255))
    # lamp
    lamp_c = (255, 240, 200)
    glow_disc(layer, x, top_y - 17, 90 * lamp_on + 20, (255, 210, 130),
              alpha=int(190 * lamp_on))
    d.ellipse([x - 13, top_y - 30, x + 13, top_y - 4], fill=lamp_c + (255,))
    if beam_angle is not None:
        bx, by = x, top_y - 17
        ang = beam_angle
        spread = 0.16
        p1 = (bx + beam_len * math.cos(ang - spread), by + beam_len * math.sin(ang - spread))
        p2 = (bx + beam_len * math.cos(ang + spread), by + beam_len * math.sin(ang + spread))
        beam = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        bd = ImageDraw.Draw(beam)
        bd.polygon([(bx, by), p1, p2], fill=(255, 235, 190, 110))
        beam = beam.filter(ImageFilter.GaussianBlur(6))
        layer.alpha_composite(beam)
        core = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        cd = ImageDraw.Draw(core)
        p1c = (bx + beam_len * math.cos(ang - 0.05), by + beam_len * math.sin(ang - 0.05))
        p2c = (bx + beam_len * math.cos(ang + 0.05), by + beam_len * math.sin(ang + 0.05))
        cd.polygon([(bx, by), p1c, p2c], fill=(255, 246, 220, 200))
        core = core.filter(ImageFilter.GaussianBlur(3))
        layer.alpha_composite(core)


def draw_sigil(layer, cx, cy, r, t, color=(120, 230, 255), pulse=1.0):
    """Glowing rune circle: rings, spokes, dots. alpha pulses with t."""
    a = int(200 * (0.72 + 0.28 * math.sin(t * 2.2)) * pulse)
    if a <= 0:
        return
    s = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(s)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color + (a,), width=3)
    d.ellipse([cx - r * 0.62, cy - r * 0.62, cx + r * 0.62, cy + r * 0.62],
              outline=color + (int(a * 0.8),), width=2)
    for k in range(8):
        ang = k * math.pi / 4 + t * 0.15
        x1 = cx + r * 0.62 * math.cos(ang)
        y1 = cy + r * 0.62 * math.sin(ang)
        x2 = cx + r * math.cos(ang)
        y2 = cy + r * math.sin(ang)
        d.line([x1, y1, x2, y2], fill=color + (int(a * 0.9),), width=2)
    for k in range(5):
        ang = k * 2 * math.pi / 5 - math.pi / 2 + t * 0.1
        px = cx + r * 0.38 * math.cos(ang)
        py = cy + r * 0.38 * math.sin(ang)
        d.ellipse([px - 4, py - 4, px + 4, py + 4], fill=color + (a,))
    d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=(255, 255, 255, a))
    s = s.filter(ImageFilter.GaussianBlur(1.2))
    layer.alpha_composite(s)
    glow_disc(layer, cx, cy, r * 0.9, color, alpha=int(60 * pulse))


def draw_planet(layer, cx, cy, r, tilt=0.32, bands=None):
    """Ringed planet: banded disc + tilted ring (back arc, disc, front arc)."""
    if bands is None:
        bands = [(235, 190, 140), (200, 130, 110), (160, 90, 130), (120, 70, 120),
                 (210, 160, 120), (170, 110, 130)]
    # back half of ring
    d = ImageDraw.Draw(layer)
    rx, ry = r * 1.9, r * 1.9 * tilt
    d.arc([cx - rx, cy - ry, cx + rx, cy + ry], 180, 360,
          fill=(210, 200, 230, 200), width=max(3, int(r * 0.10)))
    d.arc([cx - rx * 0.82, cy - ry * 0.82, cx + rx * 0.82, cy + ry * 0.82], 180, 360,
          fill=(160, 150, 190, 150), width=max(2, int(r * 0.05)))
    # disc with bands, clipped to a circle
    disc = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dd = ImageDraw.Draw(disc)
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    nb = len(bands)
    for i, col in enumerate(bands):
        y0 = cy - r + 2 * r * i / nb
        y1 = cy - r + 2 * r * (i + 1) / nb
        dd.rectangle([cx - r, y0, cx + r, y1], fill=col + (255,))
    # limb shading
    shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    sd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(0, 0, 0, 0))
    disc.putalpha(mask)
    layer.alpha_composite(disc)
    # terminator shadow: dark crescent on the right
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shd = ImageDraw.Draw(sh)
    shd.ellipse([cx - r + r * 0.55, cy - r, cx + r + r * 0.25, cy + r],
                fill=(10, 6, 24, 130))
    sh.putalpha(Image.composite(mask, Image.new("L", (W, H), 0), sh.split()[3]))
    layer.alpha_composite(sh)
    # front half of ring
    d.arc([cx - rx, cy - ry, cx + rx, cy + ry], 0, 180,
          fill=(235, 225, 250, 230), width=max(3, int(r * 0.10)))
    d.arc([cx - rx * 0.82, cy - ry * 0.82, cx + rx * 0.82, cy + ry * 0.82], 0, 180,
          fill=(180, 170, 210, 170), width=max(2, int(r * 0.05)))


def draw_rainbow_bridge(layer, cx, cy, r0, width, t):
    """Concentric spectrum arcs rising from below the frame."""
    cols = [(255, 60, 80), (255, 140, 40), (255, 235, 90), (90, 230, 120),
            (70, 160, 255), (130, 90, 255), (220, 90, 255)]
    arc = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(arc)
    for i, c in enumerate(cols):
        r = r0 - i * width
        d.arc([cx - r, cy - r, cx + r, cy + r], 195, 345,
              fill=c + (200,), width=width)
    arc = arc.filter(ImageFilter.GaussianBlur(2))
    layer.alpha_composite(arc)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.arc([cx - r0, cy - r0, cx + r0, cy + r0], 195, 345,
           fill=(255, 255, 255, 90), width=width * 2)
    glow = glow.filter(ImageFilter.GaussianBlur(10))
    layer.alpha_composite(glow)


def draw_asteroid(layer, y_base, color=(52, 44, 74), rim=(150, 120, 200)):
    d = ImageDraw.Draw(layer)
    pts = [(0, y_base + 40), (70, y_base - 26), (200, y_base - 52), (340, y_base - 44),
           (470, y_base - 18), (540, y_base + 10), (540, 960), (0, 960)]
    d.polygon(pts, fill=color + (255,))
    d.line(pts[:6], fill=rim + (180,), width=3)
    # craters
    for (cx, cy, cr) in [(120, y_base + 30, 26), (300, y_base + 18, 34), (440, y_base + 44, 20)]:
        d.ellipse([cx - cr, cy - cr // 2, cx + cr, cy + cr // 2],
                  fill=(36, 30, 54, 255))


def vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = (xx - W / 2) / (W / 2)
    dy = (yy - H / 2) / (H / 2)
    dist = np.sqrt(dx ** 2 + dy ** 2)
    v = np.clip(1.0 - 0.32 * np.clip(dist - 0.55, 0, 1) ** 1.5, 0, 1)
    return (v * 255).astype(np.uint8)


VIG = vignette()
TITLE_FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", 54)
SUB_FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22)


def finish(base_rgb, layer, zoom=1.0, cx=W / 2, cy=H / 2, grain=6.0):
    """Composite layer over base, apply slow zoom, vignette, grain. Returns RGB PIL."""
    img = base_rgb.convert("RGBA")
    img.alpha_composite(layer)
    if zoom != 1.0:
        cw, ch = int(W / zoom), int(H / zoom)
        x0 = int(max(0, min(W - cw, cx - cw / 2)))
        y0 = int(max(0, min(H - ch, cy - ch / 2)))
        img = img.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.BICUBIC)
    out = np.asarray(img.convert("RGB")).astype(np.float32)
    if grain > 0:
        n = rng_global.normal(0, grain, (H, W, 1)).astype(np.float32)
        out = np.clip(out + n, 0, 255)
    out *= (VIG[..., None].astype(np.float32) / 255.0)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")


# ---------------------------------------------------------------- shot bases
NEB1 = make_nebula(11, VIOLET, core_xy=(400, 300), core_strength=0.55)
NEB2 = make_nebula(23, EMBER, core_xy=(270, 200), core_strength=0.35)
NEB3 = make_nebula(37, VIOLET, core_xy=(270, 480), core_strength=0.7)
NEB4 = make_nebula(51, TEAL, core_xy=(270, 330), core_strength=0.5)
STARS1 = make_stars(101)
STARS2 = make_stars(202, 200)
STARS3 = make_stars(303, 300)


# ---------------------------------------------------------------- shots
def shot1(t, u):
    """Opening: lighthouse beam sweeping the violet nebula; traveller at base."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_stars(layer, STARS1, t)
    draw_asteroid(layer, 880)
    # beam sweeps slowly from upper-left to upper-right
    ang = -2.35 + 0.55 * u
    draw_lighthouse(layer, 150, 880, 560, lamp_on=1.0, beam_angle=ang, beam_len=1000, t=t)
    draw_traveller(layer, 250, 872, 0.85)
    glow_disc(layer, 150, 880 - 560 - 17, 120, (255, 210, 130), alpha=120)
    return finish(NEB1, layer, zoom=1.0 + 0.05 * u, cx=270, cy=430)


def shot2(t, u):
    """Spiral stair: warm corridor, glowing sigils on the wall, traveller climbs."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_stars(layer, STARS2, t, alpha=0.5)
    d = ImageDraw.Draw(layer)
    # stairwell walls
    d.polygon([(0, 0), (180, 0), (120, 960), (0, 960)], fill=(26, 16, 44, 255))
    d.polygon([(540, 0), (360, 0), (420, 960), (540, 960)], fill=(22, 13, 38, 255))
    # spiral steps
    for i in range(9):
        y = 980 - i * 110 + u * 60
        w = 200 - i * 12
        d.polygon([(270 - w // 2, y), (270 + w // 2, y), (270 + w // 2 - 30, y + 26),
                   (270 - w // 2 - 30, y + 26)], fill=(64, 52, 96, 255))
        d.line([(270 - w // 2, y), (270 + w // 2, y)], fill=(150, 130, 200, 200), width=2)
    draw_sigil(layer, 120, 300, 52, t, color=(120, 230, 255))
    draw_sigil(layer, 430, 520, 44, t + 2, color=(255, 200, 120))
    draw_sigil(layer, 110, 720, 38, t + 4, color=(200, 140, 255))
    # traveller climbing: rises with u
    ty = 760 - 260 * u
    draw_traveller(layer, 270, ty, 1.05, staff=True, staff_glow=0.8 + 0.2 * math.sin(t * 3))
    glow_disc(layer, 270, ty - 130, 90, (150, 220, 255), alpha=70)
    return finish(NEB2, layer, zoom=1.0 + 0.04 * u, cx=270, cy=480)


def shot3(t, u):
    """Sigil touch: close-up, traveller's hand reaches a great glowing sigil."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_stars(layer, STARS3, t)
    # huge sigil centre-right
    pulse = 1.0 + 0.9 * max(0.0, (u - 0.7) / 0.3)  # flare near the end
    draw_sigil(layer, 330, 420, 190, t, color=(140, 230, 255), pulse=pulse)
    draw_sigil(layer, 330, 420, 110, t * 1.3, color=(255, 210, 140), pulse=pulse)
    # traveller large at left, reaching
    draw_traveller(layer, 150, 780, 2.1, staff=False)
    d = ImageDraw.Draw(layer)
    # reaching arm toward the sigil
    d.line([185, 640, 260, 520], fill=(8, 5, 18, 255), width=16)
    glow_disc(layer, 265, 515, 46, (180, 235, 255), alpha=int(160 * pulse))
    d.ellipse([252, 502, 278, 528], fill=(235, 248, 255, 255))
    # light spill across the frame as the sigil wakes
    if u > 0.6:
        spill = Image.new("RGBA", (W, H), (120, 200, 255, int(50 * (u - 0.6) / 0.4)))
        layer.alpha_composite(spill)
    return finish(NEB3, layer, zoom=1.02 + 0.06 * u, cx=300, cy=460)


def shot4(t, u):
    """Lamp lighting: traveller raises the staff, the great lamp ignites."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_stars(layer, STARS1, t)
    draw_asteroid(layer, 900)
    lamp = 0.35 + 0.65 * max(0.0, min(1.0, (u - 0.25) / 0.35))
    draw_lighthouse(layer, 270, 900, 620, lamp_on=lamp, beam_angle=None, t=t)
    # burst of light when the lamp ignites (ignition starts early so the
    # sampled mid-shot still already shows the lamp fully lit)
    if u > 0.25:
        b = (u - 0.25) / 0.75
        glow_disc(layer, 270, 900 - 620 - 17, 260 * b + 60, (255, 225, 160),
                  alpha=int(200 * min(1.0, b * 1.4)))
    draw_traveller(layer, 270, 880, 1.5, staff=True, staff_glow=0.6 + 0.8 * lamp)
    # rising motes of light
    d = ImageDraw.Draw(layer)
    for k in range(26):
        mx = (k * 97) % 540
        my = 900 - ((k * 61 + t * 90) % 700)
        a = int(120 + 80 * math.sin(t * 2 + k))
        d.ellipse([mx - 2, my - 2, mx + 2, my + 2], fill=(255, 230, 170, max(0, a)))
    return finish(NEB3, layer, zoom=1.0 + 0.05 * u, cx=270, cy=420)


def shot5(t, u):
    """The beam becomes a rainbow bridge across the stars."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_stars(layer, STARS3, t)
    # beam from the lamp room at lower-left, arcing up-right
    draw_lighthouse(layer, 60, 980, 420, lamp_on=1.0, beam_angle=-0.5, beam_len=700, t=t)
    # rainbow bridge unfurls with u
    r0 = 700
    draw_rainbow_bridge(layer, 60, 980, r0, 16, t)
    # traveller at the foot of the bridge
    draw_traveller(layer, 120, 950, 1.0)
    # distant planet where the bridge leads
    draw_planet(layer, 430, 240, 62)
    return finish(NEB1, layer, zoom=1.0 + 0.04 * u, cx=270, cy=500)


def shot6(t, u):
    """Bridge walk: traveller crosses the rainbow bridge, chrome shapes float."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_stars(layer, STARS2, t)
    d = ImageDraw.Draw(layer)
    # bridge band across the frame
    for i, c in enumerate([(255, 60, 80), (255, 140, 40), (255, 235, 90),
                           (90, 230, 120), (70, 160, 255), (130, 90, 255)]):
        y = 700 + i * 14
        d.polygon([(0, y), (540, y - 260), (540, y - 260 + 14), (0, y + 14)],
                  fill=c + (210,))
    # floating chrome polyhedra
    for (px, py, ps, rot) in [(120, 260, 46, 0.4), (430, 380, 60, -0.3), (300, 150, 34, 0.9)]:
        pts = []
        for k in range(6):
            a = rot + k * math.pi / 3 + t * 0.1
            pts.append((px + ps * math.cos(a), py + ps * 0.8 * math.sin(a)))
        d.polygon(pts, fill=(190, 198, 220, 255))
        d.polygon(pts[:4], fill=(140, 148, 175, 255))
        d.line(pts + [pts[0]], fill=(240, 244, 252, 220), width=2)
        glow_disc(layer, px, py, ps * 1.4, (160, 200, 255), alpha=50)
    draw_planet(layer, 450, 830, 90)
    # traveller walks along the bridge
    tx = 90 + 340 * u
    ty = 690 - 160 * u + 14
    draw_traveller(layer, tx, ty, 1.15, staff=True, staff_glow=0.9)
    return finish(NEB4, layer, zoom=1.0 + 0.03 * u, cx=270, cy=480)


def shot7(t, u):
    """Ringed planet vista: the beam reaches toward the planet."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_stars(layer, STARS3, t)
    draw_planet(layer, 300, 330, 190)
    # beam streak from lower-left toward the planet (kept narrow so it
    # reads as a shaft of light, not haze over the planet)
    beam = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(beam)
    bd.polygon([(70, 960), (150, 920), (330, 420), (300, 400)], fill=(255, 240, 200, 120))
    beam = beam.filter(ImageFilter.GaussianBlur(8))
    layer.alpha_composite(beam)
    draw_asteroid(layer, 920)
    draw_traveller(layer, 120, 905, 1.0)
    # small lighthouse silhouette on the asteroid edge
    draw_lighthouse(layer, 420, 920, 190, lamp_on=0.9, beam_angle=-1.1, beam_len=500, t=t)
    return finish(NEB1, layer, zoom=1.0 + 0.05 * u, cx=300, cy=380)


def shot8(t, u):
    """Finale: traveller silhouetted in the lamp room, beam reaching the planet."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_stars(layer, STARS1, t)
    draw_asteroid(layer, 940)
    # lamp room close-up: big lamp glow, beam to the ringed planet upper-right
    draw_lighthouse(layer, 200, 940, 700, lamp_on=1.0, beam_angle=-0.62, beam_len=1100, t=t)
    draw_planet(layer, 470, 190, 74)
    draw_traveller(layer, 200, 920, 1.35, staff=True, staff_glow=1.0)
    # title fades in over the last 3 seconds
    if u > 0.62:
        a = int(255 * min(1.0, (u - 0.62) / 0.25))
        title = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        td = ImageDraw.Draw(title)
        txt = "ASTRAL AGE"
        tw = td.textlength(txt, font=TITLE_FONT)
        td.text(((W - tw) / 2, 690), txt, font=TITLE_FONT,
                fill=(240, 230, 255, a), stroke_width=2,
                stroke_fill=(60, 30, 90, a))
        sub = "one minute of star magic"
        sw = td.textlength(sub, font=SUB_FONT)
        td.text(((W - sw) / 2, 760), sub, font=SUB_FONT,
                fill=(200, 190, 230, a))
        layer.alpha_composite(title)
    return finish(NEB1, layer, zoom=1.0 + 0.03 * u, cx=270, cy=420)


SHOTS = [shot1, shot2, shot3, shot4, shot5, shot6, shot7, shot8]
SHOT_LEN = DUR / len(SHOTS)


def render_frame(i):
    t = i / FPS
    s = int(t // SHOT_LEN)
    u = (t - s * SHOT_LEN) / SHOT_LEN
    return SHOTS[s](t, u)


# ---------------------------------------------------------------- audio
def synth_audio():
    sr = 44100
    n = int(sr * DUR)
    tt = np.arange(n) / sr
    audio = np.zeros((n, 2), dtype=np.float32)
    # chord progression: Am9 - Fmaj7 - Cmaj7 - G6, 15 s each
    chords = [
        [110.00, 164.81, 196.00, 246.94, 293.66],   # A2 C3 E3 G3 B3 (Am9)
        [87.31, 174.61, 220.00, 261.63, 329.63],   # F2 F3 A3 C4 E4 (Fmaj7)
        [130.81, 164.81, 196.00, 246.94, 329.63],  # C3 E3 G3 B3 E4 (Cmaj7)
        [98.00, 146.83, 196.00, 246.94, 293.66],   # G2 D3 G3 B3 D4 (G6)
    ]
    seg = int(sr * 15)
    for ci, freqs in enumerate(chords):
        s0, s1 = ci * seg, min(n, (ci + 1) * seg)
        env = np.ones(s1 - s0, dtype=np.float32)
        fade = int(sr * 2.5)
        env[:fade] = np.linspace(0, 1, fade) ** 1.5
        env[-fade:] = np.linspace(1, 0, fade) ** 1.5
        seg_t = tt[s0:s1]
        pad = np.zeros(s1 - s0, dtype=np.float32)
        for f in freqs:
            for det in (-1.003, 1.0, 1.003):
                pad += np.sin(2 * np.pi * f * det * seg_t + 0.3 * ci) / 3.0
            # slow shimmer on the top voice
            pad += 0.25 * np.sin(2 * np.pi * f * 2 * seg_t) * np.sin(2 * np.pi * 0.07 * seg_t)
        pad *= 0.16 * env
        audio[s0:s1, 0] += pad
        audio[s0:s1, 1] += pad * 0.97
    # pentatonic plucks, one every ~0.45 s, alternating ears
    penta = [440.00, 523.25, 587.33, 659.25, 783.99, 880.00, 1046.50]
    rng = np.random.default_rng(7)
    pluck_times = np.arange(1.0, DUR - 1.0, 0.45)
    for k, pt in enumerate(pluck_times):
        f = penta[rng.integers(0, len(penta))] * (2 if k % 5 == 4 else 1)
        start = int(pt * sr)
        ln = int(sr * 1.1)
        env = np.exp(-np.arange(ln) / (sr * 0.28))
        tone = np.sin(2 * np.pi * f * np.arange(ln) / sr) * env * 0.11
        ch = k % 2
        audio[start:start + ln, ch] += tone
    # soft airy noise swell
    noise = rng.normal(0, 1, n).astype(np.float32)
    kernel = np.ones(2048) / 2048
    noise = np.convolve(noise, kernel, mode="same")
    swell = 0.5 + 0.5 * np.sin(2 * np.pi * tt / DUR)
    audio[:, 0] += noise * 0.012 * swell
    audio[:, 1] += noise * 0.012 * swell
    # master fade in/out + normalise
    audio[: int(sr * 2)] *= np.linspace(0, 1, int(sr * 2))[:, None]
    audio[-int(sr * 4):] *= np.linspace(1, 0, int(sr * 4))[:, None]
    peak = np.max(np.abs(audio))
    audio *= 0.85 / max(peak, 1e-6)
    pcm = (np.clip(audio, -1, 1) * 32767).astype(np.int16)
    with open(AUDIO_WAV, "wb") as f:
        import wave
        w = wave.open(f, "wb")
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
        w.close()
    return AUDIO_WAV


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", default=None,
                    help="re-render only frames START:END (e.g. 540:720)")
    ap.add_argument("--no-encode", action="store_true")
    args = ap.parse_args()
    os.makedirs(FRAMES, exist_ok=True)
    if args.frames:
        lo, hi = [int(x) for x in args.frames.split(":")]
    else:
        lo, hi = 0, NFRAMES
    print(f"rendering frames {lo}..{hi} at {W}x{H}, {FPS} fps ...", flush=True)
    import time
    t0 = time.time()
    for i in range(lo, hi):
        img = render_frame(i)
        img.save(os.path.join(FRAMES, f"frame-{i:04d}.png"))
        if (i - lo) % 120 == 0:
            el = time.time() - t0
            print(f"  frame {i}/{hi} ({el:.0f}s elapsed, "
                  f"eta {(el / max(i - lo, 1)) * (hi - i):.0f}s)", flush=True)
    print(f"frames done in {time.time() - t0:.0f}s", flush=True)
    if args.no_encode:
        return
    synth_audio()
    print("audio done", flush=True)
    cmd = ["ffmpeg", "-v", "error", "-y",
           "-framerate", str(FPS), "-i", os.path.join(FRAMES, "frame-%04d.png"),
           "-i", AUDIO_WAV,
           "-vf", "scale=1080:1920:flags=lanczos,hqdn3d=3:3:6:6",
           "-c:v", "libx264", "-preset", "medium", "-crf", "26",
           "-pix_fmt", "yuv420p", "-r", str(FPS),
           "-c:a", "aac", "-b:a", "160k", "-shortest", VIDEO]
    subprocess.run(cmd, check=True)
    print(VIDEO)
    print(f"size={os.path.getsize(VIDEO)} bytes")


if __name__ == "__main__":
    main()
