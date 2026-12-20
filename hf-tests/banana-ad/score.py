"""Original score + sound design for the Banana Beach Club ad.

Everything is synthesised here (no samples, no downloads): 100 BPM,
7 bars in F major, F-Dm-Bb-C-Dm-Bb-F. Cues are absolute seconds that
match film.py. Writes score.wav (48 kHz stereo, unnormalised);
loudness is set at mux time with ffmpeg loudnorm.
"""
import numpy as np
from scipy.signal import butter, sosfilt
from scipy.io import wavfile

SR = 48000
DUR = 16.8
BEAT = 0.6
N = int(SR * DUR)
L = np.zeros(N)
R = np.zeros(N)
rng = np.random.default_rng(7)


def hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


def add(sig, at, pan=0.0, gain=1.0):
    i = int(at * SR)
    if i >= N:
        return
    sig = sig[: N - i] * gain
    L[i:i + len(sig)] += sig * np.sqrt(0.5 * (1 - pan))
    R[i:i + len(sig)] += sig * np.sqrt(0.5 * (1 + pan))


def env(n, a=0.005, d=0.3):
    t = np.arange(n) / SR
    return np.minimum(t / a, 1) * np.exp(-t / d)


def bp(x, lo, hi):
    return sosfilt(butter(2, [lo, hi], btype="band", fs=SR, output="sos"), x)


def lp(x, f):
    return sosfilt(butter(2, f, btype="low", fs=SR, output="sos"), x)


def hp(x, f):
    return sosfilt(butter(2, f, btype="high", fs=SR, output="sos"), x)


# ------------------------------------------------------------ instruments
def marimba(m, dur=0.5):
    n = int(SR * dur)
    t = np.arange(n) / SR
    f = hz(m)
    s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t / 0.04)
    return s * env(n, 0.002, 0.16)


def pad(ms, dur):
    n = int(SR * dur)
    t = np.arange(n) / SR
    s = np.zeros(n)
    for m in ms:
        for det in (-0.08, 0.0, 0.08):
            ph = rng.uniform(0, 2 * np.pi)
            s += np.sin(2 * np.pi * hz(m + det) * t + ph) + 0.3 * np.sin(4 * np.pi * hz(m + det) * t + ph)
    a = np.minimum(t / 0.35, 1) * np.minimum((dur - t) / 0.4, 1).clip(0, 1)
    return lp(s * a, 2200) / (len(ms) * 3)


def kick():
    n = int(SR * 0.35)
    t = np.arange(n) / SR
    f = 50 + 90 * np.exp(-t / 0.03)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.12)


def shaker():
    n = int(SR * 0.08)
    return hp(rng.standard_normal(n), 6000) * env(n, 0.004, 0.02)


def bass(m, dur=0.5):
    n = int(SR * dur)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * hz(m) * t) + 0.2 * np.sin(4 * np.pi * hz(m) * t)
    return lp(s * env(n, 0.004, 0.25), 400)


def whoosh(dur, peak):
    """Filtered noise sweep peaking `peak` seconds in."""
    n = int(SR * dur)
    t = np.arange(n) / SR
    x = rng.standard_normal(n)
    a = np.where(t < peak, (t / peak) ** 2.5, np.exp(-(t - peak) / 0.12))
    lo = bp(x, 300, 1500)
    hi = bp(x, 1500, 7000)
    mix = np.clip(t / peak, 0, 1)
    return (lo * (1 - mix) + hi * mix) * a


def bell(m, dur=1.6):
    n = int(SR * dur)
    t = np.arange(n) / SR
    f = hz(m)
    s = (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * 2.76 * f * t) * np.exp(-t / 0.3)
         + 0.25 * np.sin(2 * np.pi * 5.4 * f * t) * np.exp(-t / 0.12))
    return s * env(n, 0.001, 0.6)


def pluck(m, dur=0.9):
    """Karplus-Strong string, a little ukulele for the words."""
    n = int(SR * dur)
    p = int(SR / hz(m))
    buf = rng.uniform(-1, 1, p)
    out = np.empty(n)
    for i in range(n):
        out[i] = buf[i % p]
        buf[i % p] = 0.996 * 0.5 * (buf[i % p] + buf[(i + 1) % p])
    return out


def thump():
    n = int(SR * 0.4)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * np.cumsum(40 + 60 * np.exp(-t / 0.05)) / SR) * env(n, 0.001, 0.15)
    crush = np.round(rng.standard_normal(n) * 3) / 3 * env(n, 0.001, 0.05) * 0.3
    return s + bp(crush, 800, 4000)


def rise(dur):
    n = int(SR * dur)
    t = np.arange(n) / SR
    f = 220 * 2 ** (t / dur * 1.5)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * (t / dur) ** 1.5 * np.exp(-np.maximum(t - dur * 0.9, 0) / 0.05)


# ------------------------------------------------------------ ocean bed
def ocean():
    x = rng.standard_normal(N)
    t = np.arange(N) / SR
    surf = lp(x, 900) * (0.55 + 0.45 * np.sin(2 * np.pi * t / 4.8 - 1.2) ** 2)
    hiss = bp(x, 2500, 9000) * 0.25 * np.clip(np.sin(2 * np.pi * t / 4.8 - 0.6), 0, 1) ** 3
    level = np.interp(t, [0, 2.0, 2.4, 7.2, 7.6, 10.8, 13.8, 14.4, 15.8, DUR],
                         [0.18, 0.2, 0.55, 0.55, 0.35, 0.55, 0.55, 0.25, 0.22, 0.0])
    return (surf + hiss) * level


oc = ocean()
L += oc * 0.9
R += np.roll(oc, 900) * 0.9            # a little width

# ------------------------------------------------------------ harmony
CHORDS = [[53, 57, 60, 65], [50, 57, 62, 65], [46, 53, 58, 62], [48, 55, 60, 64],
          [50, 57, 62, 65], [46, 53, 58, 62], [53, 57, 60, 65]]
ROOTS = [41, 38, 34, 36, 38, 34, 41]
for b, ch in enumerate(CHORDS):
    d = 2.4 if b < 6 else DUR - 14.4
    add(pad(ch, d + 0.3), b * 2.4, gain=0.22 if b == 0 else 0.3)

# marimba arpeggio: sparse in bar 1, eighths after, rests under the words bar
ARP = [0, 2, 1, 3, 2, 1, 3, 2]
for b in range(6):
    ch = CHORDS[b]
    for k in range(8):
        at = b * 2.4 + k * 0.3
        if b == 0 and (at < 0.55 or k % 2):
            continue
        if b == 3 and k % 4:             # leave room for the plucked words
            continue
        add(marimba(ch[ARP[k]] + 12), at, pan=0.3 * (1 if k % 2 else -1), gain=0.28)

# groove from the clip onward (4.8 s), drops out for the end card swap
for k in range(int((13.8 - 4.8) / BEAT)):
    at = 4.8 + k * BEAT
    add(kick(), at, gain=0.55)
for k in range(int((13.8 - 2.4) / 0.15)):
    at = 2.4 + k * 0.15
    add(shaker(), at, pan=0.4, gain=0.12 if k % 2 else 0.07)
for b in range(2, 6):
    for off in (0.0, 0.9, 1.5):
        add(bass(ROOTS[b]), b * 2.4 + off, gain=0.45)

# ------------------------------------------------------------ sound design
add(rise(0.7), 0.0, gain=0.12)                       # sun rising
add(marimba(77, 0.8), 0.55, gain=0.22)               # "Too hot?" lands
add(whoosh(0.6, 0.45), 2.4 - 0.45, gain=0.35)        # stripes take the image
add(whoosh(0.35, 0.2), 6.38 - 0.2, pan=0.2, gain=0.12)   # hand lifts the shades
add(bell(84), 6.9, pan=0.25, gain=0.22)              # the wink
add(whoosh(0.45, 0.23), 7.2 - 0.23, gain=0.3)        # seam opens
for k, m in enumerate((65, 69, 72)):                 # Sun. Sea. Peel.
    add(pluck(m), 7.28 + 1.2 * k, pan=-0.2 + 0.2 * k, gain=0.5)
for at in (8.4, 9.6):                                # rows swap
    add(whoosh(0.4, 0.3), at - 0.3, pan=-0.3 if at < 9 else 0.3, gain=0.22)
add(thump(), 10.8 + 7 / 60, gain=0.5)                # resolution cut lands
add(bell(77, 2.0), 11.25, gain=0.12)                 # title
add(whoosh(0.6, 0.4), 13.8 - 0.4, gain=0.32)         # stripes close
add(bell(72, 2.6), 14.25, pan=-0.1, gain=0.18)       # mark
add(bell(77, 2.4), 14.85, pan=0.1, gain=0.12)        # tagline

# gentle fade on the very tail
fade = np.ones(N)
fade[-int(SR * 0.6):] = np.linspace(1, 0, int(SR * 0.6)) ** 2
mix = np.stack([L * fade, R * fade], 1)
mix /= np.abs(mix).max() / 0.8
wavfile.write("score.wav", SR, (mix * 32767).astype(np.int16))
print("score.wav", mix.shape[0] / SR, "s")
