"""Banana Beach Club — 16.8 s concept ad, 1920x1080 @ 60 fps.

Visual rule: the deck-chair stripes. They open the film, carry every
transition (columns, rows) and close it on the end card.

Rebuild:
    python film.py --out picture.mp4            # full film, silent
    python film.py --still 5.0 --out f.png      # one frame for checks
Then mux with score.wav (see README.md).
"""
import argparse
import math
import os
import subprocess as sp
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
import skia

HERE = Path(__file__).resolve().parent
SRC = HERE.parent
sys.path.insert(0, os.path.expanduser("~/.claude/skills/cinetic-studio/scripts"))
import fx  # noqa: E402

W, H, FPS = 1920, 1080, 60
BEAT = 0.6                      # 100 BPM
DUR = 16.8                      # 7 bars
FONT = "/usr/share/fonts/opentype/inter/"

# Palette sampled from the source image.
BLUE = np.array([58, 92, 156], np.float32)
CREAM = np.array([244, 236, 222], np.float32)
YELLOW = np.array([246, 208, 74], np.float32)
SUNSET = np.array([244, 164, 106], np.float32)
INK = (32, 52, 98)

STRIPE = 160                    # stripe width in px (12 stripes across)


def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


# ---------------------------------------------------------------- sources
def load_still():
    img = cv.imread(str(SRC / "banana_zimage_turbo_1280x720.png"))[:, :, ::-1]
    return img


STILL_SRC = load_still()
STILL = cv.resize(STILL_SRC, (W, H), interpolation=cv.INTER_LANCZOS4)


def load_clip():
    cmd = ["ffmpeg", "-v", "error", "-i", str(SRC / "banana_ltx2_turbo.mp4"),
           "-vf", f"scale={W}:{H}:flags=lanczos", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = sp.check_output(cmd)
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)


CLIP = load_clip()              # 24 fps source
CLIP_FPS = 24


def clip_at(sec):
    """Blend neighbouring source frames so 60 fps playback isn't a stutter."""
    f = sec * CLIP_FPS
    i = int(math.floor(f))
    i = min(max(i, 0), len(CLIP) - 1)
    j = min(i + 1, len(CLIP) - 1)
    a = f - math.floor(f)
    if a < 0.02 or i == j:
        return CLIP[i]
    return cv.addWeighted(CLIP[i], 1 - a, CLIP[j], a, 0)


WINK = clip_at(2.04)            # the wink, before the late artifact


def push(img, scale, cx=0.5, cy=0.5):
    """Scale about a normalised centre, output W x H."""
    m = np.array([[scale, 0, (1 - scale) * cx * W],
                  [0, scale, (1 - scale) * cy * H]], np.float32)
    return cv.warpAffine(img, m, (W, H), flags=cv.INTER_LINEAR, borderMode=cv.BORDER_REPLICATE)


def crop(src, cx, cy, cw, drift=(0, 0)):
    """Crop a 16:9 window from the 1280x720 source and upscale it."""
    ch = cw * 9 / 16
    x0 = cx - cw / 2 + drift[0]
    y0 = cy - ch / 2 + drift[1]
    s = W / cw
    m = np.array([[s, 0, -x0 * s], [0, s, -y0 * s]], np.float32)
    return cv.warpAffine(src, m, (W, H), flags=cv.INTER_CUBIC, borderMode=cv.BORDER_REPLICATE)


# ---------------------------------------------------------------- stripes
def stripes(offset, sun=None):
    """Vertical deck-chair stripes scrolled by `offset` px, optional sun disc."""
    x = (np.arange(W, dtype=np.float32) + offset) % (2 * STRIPE)
    band = np.clip((x - STRIPE) + 0.5, 0, 1) - np.clip((x - 2 * STRIPE) + 0.5, 0, 1)
    band = np.clip(band + np.clip(0.5 - x, 0, 1), 0, 1)   # AA on wrap edge
    col = CREAM[None, :] * (1 - band[:, None]) + BLUE[None, :] * band[:, None]
    plate = np.broadcast_to(col[None], (H, W, 3)).copy()
    if sun is not None:
        cy, r = sun
        yy, xx = np.ogrid[:H, :W]
        d = np.sqrt((xx - W / 2) ** 2 + (yy - cy) ** 2)
        cov = np.clip(r - d + 0.5, 0, 1)[..., None]
        grad = np.clip((yy - (cy - r)) / (2 * r), 0, 1)[..., None]
        sunc = YELLOW * (1 - grad) + SUNSET * grad
        glow = np.exp(-np.clip(d - r, 0, None) / 90.0)[..., None] * 0.22
        plate = plate * (1 - glow) + YELLOW * glow
        plate = plate * (1 - cov) + sunc * cov
    return plate.astype(np.uint8)


CUTS = [c for c in range(STRIPE, W, STRIPE)]   # column edges match stripes


# ---------------------------------------------------------------- type
_faces = {}


def face(name):
    if name not in _faces:
        _faces[name] = skia.Typeface.MakeFromFile(FONT + name)
    return _faces[name]


def text_tile(words, size, color=(255, 255, 255), weight="Inter-Medium.otf",
              shadow=0.5, pad=60, upto=None):
    """Render one line as premultiplied RGBA. Layout uses the FULL line so
    adding words never moves the ones already on screen."""
    font = skia.Font(face(weight), size)
    full = " ".join(words)
    width = font.measureText(full)
    shown = " ".join(words[:upto]) if upto is not None else full
    m = font.getMetrics()
    tw, th = int(width + 2 * pad), int(-m.fAscent + m.fDescent + 2 * pad)
    info = skia.ImageInfo.Make(tw, th, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)
    surf = skia.Surface.MakeRaster(info)
    c = surf.getCanvas()
    c.clear(skia.ColorTRANSPARENT)
    base = pad - m.fAscent
    if shadow:
        sp_ = skia.Paint(AntiAlias=True, Color=skia.Color(16, 12, 30, int(255 * shadow)),
                         MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, size * 0.12))
        c.drawString(shown, pad, base + size * 0.04, font, sp_)
    p = skia.Paint(AntiAlias=True, Color=skia.Color(*color))
    c.drawString(shown, pad, base, font, p)
    return surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType,
                                             alphaType=skia.kPremul_AlphaType), width


def place(frame, tile_info, t_in, now, cy, rack=True, fade_out=None):
    """Centre a tile horizontally at baseline-ish y, arriving with fx.rack."""
    tile, width = tile_info
    if now < t_in:
        return frame
    u = (now - t_in) / (10 / FPS)            # 10-frame focus arrival
    layer = fx.rack(tile, min(u, 1), shift=(0, 16), sigma=6) if rack and u < 1 else tile
    if fade_out is not None and now > fade_out[0]:
        k = 1 - smooth((now - fade_out[0]) / fade_out[1])
        layer = (layer.astype(np.float32) * k).astype(np.uint8)
    x = int(round(W / 2 - tile.shape[1] / 2))
    y = int(round(cy - tile.shape[0] / 2))
    return fx.over(frame, layer, (x, y))


T_TOOHOT = text_tile(["Too", "hot?"], 92, color=INK, shadow=0)
T_SLOW = text_tile(["Slow", "down."], 92)
T_SHADES = text_tile(["Lift", "your", "shades."], 92)
SSP = ["Sun.", "Sea.", "Peel."]
T_SSP = [text_tile(SSP, 104, upto=k) for k in (1, 2, 3)]
T_TITLE = text_tile(["Banana", "Beach", "Club"], 96, weight="Inter-SemiBold.otf")
T_MARK = text_tile(["BANANA", "BEACH", "CLUB"], 104, color=INK, weight="Inter-SemiBold.otf", shadow=0)
T_TAG = text_tile(["Ripe", "for", "summer."], 48, color=INK, weight="Inter-Regular.otf", shadow=0)


# ---------------------------------------------------------------- shots
def shot_open(t):
    """0–2.4 s. Stripes already moving; the sun rises into the first read."""
    off = 140 * t + 900 * max(0.0, t - 1.6) ** 2       # rush into the cut
    rise = ease_out(t / 0.7)
    sun = (H + 300 - rise * (H * 0.5 + 300), 250)       # lands centred at 0.7 s
    return stripes(off, sun)


def still_pull(t):
    """2.4–4.8 s. Pull back from 1.10 to exactly 1.0 so the cut to the
    living clip at 4.8 s lands on the same picture."""
    u = smooth((t - 2.4) / 2.4)
    return push(STILL, 1.10 - 0.10 * u, 0.62, 0.48)


PANELS = [  # (cx, cy, width) in 1280x720 source coords
    (300, 215, 600),    # the sun
    (330, 470, 560),    # the sea
    (700, 470, 520),    # the peel
]


def panel(k, t):
    cx, cy, cw = PANELS[k]
    return crop(STILL_SRC, cx, cy, cw, drift=(-18 * t, 0))


def frame(i):
    t = i / FPS
    # -- 0.0–2.4 open on stripes + sun
    if t < 2.4:
        f = shot_open(t)
        f = place(f, T_TOOHOT, 0.55, t, H * 0.5 + 8)
        if t >= 2.4 - 24 / FPS:        # stripes take the image in, column by column
            u = (t - (2.4 - 24 / FPS)) / (24 / FPS)
            order = np.abs(np.linspace(-1, 1, len(CUTS) + 1))
            f = fx.bands(f, still_pull(2.4), u, cuts=CUTS, order=1 - order,
                         lag=.45, direction=[1 if k % 2 else -1 for k in range(len(CUTS) + 1)],
                         axis="y", blur=60)
        return f
    # -- 2.4–4.8 still, pulling back to the clip's first frame
    if t < 4.8:
        f = still_pull(t)
        return place(f, T_SLOW, 3.0, t, H * 0.16, fade_out=(4.45, 0.3))
    # -- 4.8–7.2 the clip: hand up, shades lift, wink
    if t < 7.2:
        src = (t - 4.8) * (2.28 / 2.4)
        f = clip_at(src)
        f = place(f, T_SHADES, 5.55, t, H * 0.16)
        if t >= 7.2 - 14 / FPS:            # seam opens on the wink into the sun panel
            u = (t - (7.2 - 14 / FPS)) / (14 / FPS)
            f = fx.split(f, panel(0, 0), u, axis="x", pivot=.62)
        return f
    # -- 7.2–10.8 Sun. Sea. Peel. — one growing line over moving detail
    if t < 10.8:
        k = min(int((t - 7.2) / 1.2), 2)
        lt = t - 7.2 - 1.2 * k
        f = panel(k, lt + 1.2 * k)
        if k < 2 and lt >= 1.2 - 18 / FPS:   # rows swap to the next detail
            u = (lt - (1.2 - 18 / FPS)) / (18 / FPS)
            nxt = panel(k + 1, 1.2 * (k + 1))
            rows = list(range(135, H, 135))
            f = fx.bands(f, nxt, u, cuts=rows, lag=.4,
                         direction=[1 if r % 2 else -1 for r in range(len(rows) + 1)],
                         axis="x", blur=80)
        start = 7.2 + 1.2 * k + 0.08
        tile = T_SSP[k]
        return place(f, tile, start, t, H * 0.5, rack=True)
    # -- 10.8–13.8 resolution cut to the wink, title
    if t < 13.8:
        lt = t - 10.8
        hold = push(WINK, 1.06 - 0.04 * smooth(lt / 3.0), 0.62, 0.45)
        if lt < 17 / FPS:
            f = fx.coarse_cut(panel(2, 3.6), hold, lt / (17 / FPS), cell=64,
                              origin=(int(W * .6), int(H * .5)), peak=7 / 17)
        else:
            f = hold
        f = place(f, T_TITLE, 11.25, t, H * 0.16)
        if t >= 13.8 - 24 / FPS:
            u = (t - (13.8 - 24 / FPS)) / (24 / FPS)
            order = np.linspace(0, 1, len(CUTS) + 1)
            f = fx.bands(f, end_plate(13.8), u, cuts=CUTS, order=order, lag=.5,
                         direction=-1, axis="y", blur=60)
        return f
    # -- 13.8–16.8 end card, stationary for the last 1.4 s
    return end_card(t)


def end_plate(t):
    lt = max(0.0, t - 13.8)
    off = -220 * (1 - (1 - min(lt / 1.6, 1)) ** 2) * 1.0   # decelerate to rest
    plate = stripes(off).astype(np.float32)
    # cream stage behind the mark: a widened stripe
    top, bot = int(H * 0.34), int(H * 0.66)
    open_ = ease_out((t - 13.95) / 0.45)
    half = int((bot - top) / 2 * open_)
    mid = (top + bot) // 2
    if half > 0:
        plate[mid - half:mid + half] = CREAM
    return plate.astype(np.uint8)


def end_card(t):
    f = end_plate(t)
    f = place(f, T_MARK, 14.25, t, H * 0.475, rack=True)
    f = place(f, T_TAG, 14.85, t, H * 0.575, rack=True)
    return f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--still", type=float)
    ap.add_argument("--start", type=float, default=0)
    ap.add_argument("--end", type=float, default=DUR)
    a = ap.parse_args()
    if a.still is not None:
        cv.imwrite(a.out, frame(round(a.still * FPS))[:, :, ::-1])
        return
    n0, n1 = round(a.start * FPS), round(a.end * FPS)
    enc = sp.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                    "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                    "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                    "-color_trc", "bt709", "-color_range", "tv", a.out], stdin=sp.PIPE)
    for i in range(n0, n1):
        enc.stdin.write(np.ascontiguousarray(frame(i)).tobytes())
        if i % 120 == 0:
            print(f"{i / FPS:5.1f}s", flush=True)
    enc.stdin.close()
    enc.wait()


if __name__ == "__main__":
    main()
