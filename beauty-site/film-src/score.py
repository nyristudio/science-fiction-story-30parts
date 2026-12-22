"""Original score + sound design, synthesised from scratch (seamless 64 s loop + one-shots)."""
import numpy as np, subprocess, sys
from scipy.signal import fftconvolve, butter, sosfilt
SR = 44100; rng = np.random.default_rng(11); T = 64.0; N = int(T * SR); f0 = lambda m: 440 * 2 ** ((m - 69) / 12)
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)
def lp(x, c, o=2): return sosfilt(butter(o, c, 'low', fs=SR, output='sos'), x)
def ir(sec, seed, bright=1.):
    r = np.random.default_rng(seed); n = int(sec * SR); t = np.arange(n) / SR; out = np.zeros(n)
    for lo, hi, rt, g in ((60, 250, 1.0, .7), (250, 900, .92, 1.), (900, 2600, .68, .8 * bright), (2600, 7000, .42, .5 * bright), (7000, 14000, .24, .25 * bright)): out += g * bp(r.normal(size=n), lo, hi) * 10 ** (-3 * t / (sec * rt))
    out *= np.clip(t / .018, 0, 1); return out / np.sqrt((out ** 2).sum())
IRL, IRR = ir(5.5, 1), ir(5.5, 2)
def circ(x, h): n = len(x); return np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(h, n), n)
L, R, wet = np.zeros(N), np.zeros(N), np.zeros(N)
def add(buf, x, t0): i = (int(t0 * SR) + np.arange(len(x))) % N; np.add.at(buf, i, x) if len(x) > N else buf.__setitem__(i, buf[i] + x)
def pad(m, t0, dur, g):
    n = int((dur + 3.6) * SR); t = np.arange(n) / SR; env = np.clip(t / 2.8, 0, 1) ** 1.6 * np.clip((dur + 3.6 - t) / 3.6, 0, 1) ** 1.5
    for v in range(4):
        f = f0(m) * 2 ** (rng.normal(0, 3.2) / 1200); ph = rng.random() * 6.28; x = np.zeros(n); vib = .0011 * np.sin(2 * np.pi * rng.uniform(3.6, 4.8) * t + rng.random() * 6) * np.clip(t / 4, 0, 1); p = 2 * np.pi * f * (t + np.cumsum(vib) / SR) + ph; k = 1
        while k * f < 3000 and k < 13: x += np.sin(k * p + k * k * .7) / k ** 1.25 * np.exp(-k * f / 820) * (1 + .3 * np.sin(2 * np.pi * rng.uniform(.05, .16) * t + rng.random() * 6)); k += 1
        x *= env * g; pan = (v - 1.5) / 1.5 * .7; a, b = np.sqrt((1 - pan) / 2), np.sqrt((1 + pan) / 2); add(L, x * a, t0); add(R, x * b, t0); add(wet, x * .55, t0)
def felt(m, t0, g, pan=0.):
    n = int(4.5 * SR); t = np.arange(n) / SR; f = f0(m); x = np.zeros(n)
    for k in range(1, 10): fk = f * k * np.sqrt(1 + .0004 * k * k); x += (np.sin(2 * np.pi * fk * t + k) if fk < 9000 else 0) * np.exp(-t * (1.15 + .55 * k + f / 900)) * np.exp(-.62 * (k - 1)) * (.9 if k % 2 else .6)
    x *= np.clip(t / .007, 0, 1); th = lp(rng.normal(size=n), 420) * np.exp(-t / .028) * .5; x = (x + th) * g; a, b = np.sqrt((1 - pan) / 2), np.sqrt((1 + pan) / 2); add(L, x * a, t0); add(R, x * b, t0); add(wet, x * .9, t0)
CH = [([38, 45, 54, 61, 64], 38), ([35, 47, 50, 57, 61], 35), ([31, 43, 50, 59, 66], 31), ([33, 45, 52, 55, 62], 33), ([42, 49, 57, 64, 68], 30), ([35, 47, 54, 57, 62], 35), ([31, 43, 50, 59, 61], 31), ([33, 45, 52, 57, 62], 33)]
for i, (c, root) in enumerate(CH):
    for j, m in enumerate(c): pad(m, i * 8. - .4 + .12 * j, 8., .070 * (1.25 if j < 2 else 1.) / (1 + max(0, m - 60) * .03))
    n = int(9.5 * SR); t = np.arange(n) / SR; s = np.sin(2 * np.pi * f0(root) * t) * np.clip(t / 1.8, 0, 1) * np.clip((9.5 - t) / 2.4, 0, 1) * .16; add(L, s, i * 8.); add(R, s, i * 8.)
MEL = [(0.0, 69, .9), (1.6, 78, .55), (3.1, 76, .7), (5.2, 73, .5), (8.1, 74, .85), (10.6, 71, .5), (12.4, 78, .62), (14.7, 76, .4), (16.0, 79, .8), (17.7, 78, .5), (19.4, 74, .65), (21.9, 71, .45), (24.2, 76, .8), (26.9, 74, .5), (29.0, 69, .55), (32.0, 73, .85), (33.5, 76, .5), (35.2, 80, .6), (37.8, 78, .42), (40.1, 78, .8), (42.3, 74, .5), (44.6, 73, .6), (48.0, 71, .82), (49.7, 78, .5), (51.6, 85, .42), (53.4, 78, .4), (56.1, 74, .8), (58.0, 76, .55), (60.3, 69, .6), (62.2, 73, .4)]
for t0, m, g in MEL: felt(m, t0 + rng.normal(0, .018), g * .21, rng.uniform(-.3, .3))
for t0, m in ((0, 50), (8, 47), (16, 43), (24, 45), (32, 42), (40, 47), (48, 43), (56, 45)): felt(m, t0 + .02, .13, -.1)
def plink(f, g):
    n = int(.5 * SR); t = np.arange(n) / SR; return np.sin(2 * np.pi * (f * t + f * 1.5 * t * t)) * np.exp(-t / .045) * np.clip(t / .002, 0, 1) * g
for t0, f in ((6.7, 1150), (6.93, 1500), (22.8, 980), (37.1, 1320), (46.4, 1080), (46.75, 1420), (61.4, 1240)): p = plink(f, .05); add(wet, p, t0); add(L if f > 1200 else R, p * .3, t0)
out = np.stack([L * .62 + circ(wet, IRL) * 1.05, R * .62 + circ(wet, IRR) * 1.05]); out -= out.mean(1, keepdims=True); F = np.fft.rfftfreq(N, 1 / SR); hp = 1 / np.sqrt(1 + (32 / np.maximum(F, 1e-3)) ** 4); out = np.stack([np.fft.irfft(np.fft.rfft(c) * hp, N) for c in out]); out = np.tanh(out / np.abs(out).max() * 1.15) * .72
def wr(name, x, br='96k'):
    x = np.clip(x, -1, 1); p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 's16le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'libmp3lame', '-b:a', br, f'../film/audio/{name}.mp3'], stdin=subprocess.PIPE); p.communicate((x.T * 32767).astype('<i2').tobytes())
e = int(.5 * SR); wr('score', np.concatenate([out[:, -e:], out, out[:, :e]], 1), '112k')
def shot(name, dry, sec, wetg=.8, peak=.8, br='96k', seed=21, irs=2.6):
    n = int(sec * SR); d = np.zeros((2, n)); dry = np.atleast_2d(dry); dry = np.vstack([dry, dry]) if len(dry) == 1 else dry; m = min(n, dry.shape[1]); d[:, :m] = dry[:, :m]
    w = np.stack([fftconvolve(d[i], ir(irs, seed + i))[:n] for i in (0, 1)]); x = d + w * wetg; x *= np.clip((sec - np.arange(n) / SR) / .5, 0, 1); wr(name, x / np.abs(x).max() * peak, br)
t = np.arange(int(1.2 * SR)) / SR; fr = 230 + 620 * np.clip(t / .085, 0, 1) ** 1.7; plop = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t / .055) * np.clip(t / .003, 0, 1); sub = np.sin(2 * np.pi * np.cumsum(52 + 60 * np.exp(-t / .05)) / SR) * np.exp(-t / .32) * .8; spark = np.zeros_like(t)
for q, f in ((.12, 1500), (.19, 2100), (.27, 1750), (.41, 2400)): p = plink(f, .16); i = int(q * SR); spark[i:i + len(p)] += p[:len(spark) - i]
shot('drop', plop * .8 + sub + spark, 3.6, .9)
n = int(2.2 * SR); t = np.arange(n) / SR; nz = np.random.default_rng(5).normal(size=(2, n)); e1 = np.exp(-((t - .85) / .38) ** 2); sil = np.stack([bp(c, 700, 2600) * e1 + bp(c, 2600, 8000) * np.exp(-((t - .95) / .30) ** 2) * .8 for c in nz]); sil *= 1 + .35 * np.sin(2 * np.pi * 11 * t + 3 * np.sin(7 * t)); shot('silk', sil, 3., .35, .5)
n = int(2.6 * SR); t = np.arange(n) / SR; nz = np.random.default_rng(6).normal(size=(2, n)); e1 = np.clip(t / 1.25, 0, 1) ** 2.4 * np.exp(-np.clip(t - 1.25, 0, 9) / .30); wh = np.stack([lp(c, 420) * 2.4 * e1 + bp(c, 420, 1500) * e1 ** 1.6 * .5 for c in nz]); wh += np.sin(2 * np.pi * np.cumsum(70 - 26 * np.clip((t - 1.2) / .9, 0, 1)) / SR) * np.exp(-((t - 1.32) / .30) ** 2) * .5; shot('whoosh', wh, 3.6, .7, .6)
n = int(5.2 * SR); t = np.arange(n) / SR; sw = np.clip(t / 3.6, 0, 1) ** 2 * np.clip((5.2 - t) / 1.6, 0, 1); ri = np.zeros((2, n))
for j, m in enumerate((62, 69, 73, 76, 78, 81, 85, 88, 90)):
    for c in (0, 1): f = f0(m) * 2 ** (rng.normal(0, 4) / 1200); ri[c] += np.sin(2 * np.pi * f * t + rng.random() * 6) * np.clip((t - j * .28) / 1.4, 0, 1) * (1 + .4 * np.sin(2 * np.pi * rng.uniform(4, 7) * t)) / (1 + j * .28)
shot('light', ri * sw, 7., 1.1, .55, irs=4.)
print('AUDIO ok peak', np.abs(out).max(), 'rms dB', 20 * np.log10(np.sqrt((out ** 2).mean())))
