"""Synthesised SFX + score for Story 2 (48 kHz stereo). Timings follow the shot list (30 fps)."""
import numpy as np, wave
SR = 48000; T = 60.1; N = int(SR * T); rng = np.random.default_rng(7)
t = np.arange(N) / SR
def env(a, b, att=0.05, rel=0.3):
    e = np.zeros(N); i0, i1 = int(a * SR), int(b * SR); n = i1 - i0
    if n <= 0: return e
    x = np.ones(n); na = min(n, int(att * SR)); nr = min(n, int(rel * SR))
    x[:na] = np.linspace(0, 1, na); x[n - nr:] *= np.linspace(1, 0, nr); e[i0:i1] = x; return e
def lp(x, fc):                       # one-pole low-pass, applied twice
    a = np.exp(-2 * np.pi * fc / SR); y = np.empty_like(x); s = 0.0
    from scipy.signal import lfilter
    return lfilter([1 - a], [1, -a], lfilter([1 - a], [1, -a], x))
def hp(x, fc): return x - lp(x, fc)
def bp(x, lo, hi): return lp(hp(x, lo), hi)
white = rng.standard_normal(N)
brown = np.cumsum(white); brown = hp(brown, 15); brown /= np.abs(brown).max()
sfx = np.zeros((N, 2))
def add(sig, gain=1.0, pan=0.0):
    sfx[:, 0] += sig * gain * (1 - max(0, pan)); sfx[:, 1] += sig * gain * (1 + min(0, pan))
def hit(at, dur, f0, f1, g, noise=0.6):   # boom/pop: pitch-dropping sine + noise burst
    i0 = int(at * SR); n = int(dur * SR); tt = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-tt * 18); ph = 2 * np.pi * np.cumsum(f) / SR
    s = (np.sin(ph) + noise * rng.standard_normal(n)) * np.exp(-tt * (3.0 / dur))
    out = np.zeros(N); out[i0:i0 + n] = s[:max(0, min(n, N - i0))]; return out * g
def whoosh(a, b, g, lo=300, hi=3000):
    e = env(a, b, (b - a) * 0.6, (b - a) * 0.4); return bp(white, lo, hi) * e * g
def tone(freqs, a, b, g, att=0.05, rel=0.3):
    return sum(np.sin(2 * np.pi * f * t) for f in freqs) / len(freqs) * env(a, b, att, rel) * g
def sweep(a, b, f0, f1, g, harm=(1, 2, 3)):
    e = env(a, b, 0.2, 0.15); f = f0 + (f1 - f0) * np.clip((t - a) / (b - a), 0, 1) ** 1.5
    ph = 2 * np.pi * np.cumsum(f) / SR; return sum(np.sin(ph * h) / h for h in harm) * e * g
def ding(at, f, g):
    i0 = int(at * SR); n = int(1.6 * SR); tt = np.arange(n) / SR
    s = (np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(2 * np.pi * f * 2.76 * tt)) * np.exp(-tt * 3)
    out = np.zeros(N); out[i0:i0 + n] = s[:max(0, min(n, N - i0))]; return out * g
# elevator: hum + door, ding
add(tone([60, 120, 180], 0.0, 3.3, 0.18, 0.3, 0.05) + bp(white, 100, 400) * env(0, 3.3, 0.3, 0.05) * 0.08, 0.6)
add(ding(0.25, 1046.5, 0.35) + ding(0.62, 784.0, 0.35), 0.5)
add(whoosh(1.0, 2.05, 0.18, 200, 1500), 0.5, 0.1); add(hit(2.05, 0.35, 220, 80, 0.5, 0.6), 0.5)
# SNAP: crack + rope twangs + whip
add(hit(3.26, 0.25, 4000, 600, 1.2, 1.6), 0.9)
for k, f in enumerate((180, 233, 311, 147)):
    add(tone([f, f * 2.01], 3.28 + k * 0.03, 4.8, 0.25, 0.005, 1.2) * np.exp(-np.clip(t - 3.28, 0, None) * 2.5), 0.4, (-0.5, 0.3, 0.6, -0.2)[k])
add(whoosh(3.3, 4.0, 0.6, 800, 7000), 0.7, -0.3); add(whoosh(3.4, 4.2, 0.5, 600, 6000), 0.7, 0.3)
add(whoosh(4.0, 7.2, 0.6, 150, 2500), 0.9)                                         # free fall
buzz = np.sign(np.sin(2 * np.pi * 440 * t)) * (np.sin(2 * np.pi * 3 * t) > 0)
add(lp(buzz, 2500) * env(5.6, 7.0, 0.02, 0.1), 0.12)                                 # alarm
# shaft ambience + rope creaks
add(lp(brown, 160) * env(7.0, 13.4, 0.4, 0.4), 0.7)
for at in (8.4, 10.1, 11.9):
    add(sweep(at, at + 0.6, 90, 70, 0.15, (1, 3, 5)), 0.6)
# machine room: motor + governor whirr rising, trip clack
add(tone([50, 100, 150, 300], 13.4, 19.2, 0.25, 0.3, 0.2) + bp(white, 300, 1500) * env(13.4, 19.2, 0.3, 0.2) * 0.05, 0.6)
add(sweep(13.4, 18.46, 40, 420, 0.25, (1, 2, 4, 6)), 0.6, 0.2)
add(hit(18.46, 0.3, 2500, 400, 1.0, 1.2), 0.8, 0.2); add(hit(18.5, 0.6, 300, 90, 0.6, 0.4), 0.6)
# wedges: clank, metal screech, sparks, final clunk
add(hit(19.95, 0.4, 1800, 300, 0.9, 1.0), 0.8)
scr = bp(white, 2000, 7000) * (0.6 + 0.4 * np.sin(2 * np.pi * 13 * t)) + sweep(20.2, 24.4, 3100, 1800, 0.5, (1, 2))
add(scr * env(20.2, 24.4, 0.05, 0.4), 0.45)
spk = (rng.random(N) < 0.004) * rng.standard_normal(N) * 3.0; spk = bp(spk, 2000, 9000)
add(spk * env(20.2, 24.6, 0.05, 0.3), 0.4)
add(lp(brown, 200) * env(20.2, 24.4, 0.1, 0.3), 0.6)
add(hit(24.42, 0.9, 160, 50, 1.0, 0.5), 0.8)
# 1854: crowd murmur, rope cut, drop clack, gasp, applause
babble = sum(bp(rng.standard_normal(N), 300 + 120 * k, 900 + 200 * k) * (0.6 + 0.4 * np.sin(2 * np.pi * (0.7 + 0.31 * k) * t)) for k in range(4))
add(babble * env(25.2, 31.6, 0.6, 0.4), 0.10)
add(hit(28.87, 0.15, 3000, 800, 0.8, 1.2), 0.6); add(hit(28.95, 0.4, 600, 120, 0.9, 0.9), 0.7)
add(bp(white, 500, 3000) * env(28.95, 29.9, 0.1, 0.6), 0.12)
clap = (rng.random(N) < 0.02) * rng.standard_normal(N); clap = bp(clap, 800, 5000) * env(30.9, 31.8, 0.2, 0.4)
add(clap, 0.25)
add(whoosh(31.6, 35.8, 0.7, 120, 2200), 0.9)                                        # falling again
# 1945: projector flutter, B-25 engines, impact
proj = bp(white, 1000, 5000) * (0.5 + 0.5 * (np.sin(2 * np.pi * 24 * t) > 0.6)) * 0.08
add(proj * env(35.7, 56.3, 0.3, 0.3), 0.5)

def saw(f): return 2 * ((t * f) % 1.0) - 1
eng = lp(saw(86) + 0.8 * saw(89.5) + 0.3 * saw(172), 1100) * env(39.0, 42.62, 1.5, 0.02) * np.clip((t - 39.0) / 3.6, 0, 1) ** 2
add(eng, 0.5, -0.2)
add(hit(42.62, 3.5, 100, 30, 1.6, 1.4), 1.0); add(lp(brown, 90) * env(42.7, 46.0, 0.05, 2.5), 1.0)
for k in range(3): add(sweep(43.8 + k * 1.3, 45.2 + k * 1.3, 620, 760, 0.04, (1,)), 0.5)   # distant sirens
add(sweep(44.0, 47.8, 70, 60, 0.12, (1, 3)), 0.5)                                     # old car creak
# the fall and the pit
add(hit(49.97, 0.25, 4000, 600, 1.2, 1.6), 0.9)
for k, f in enumerate((160, 210, 280)):
    add(tone([f, f * 2.01], 50.0 + k * 0.03, 51.5, 0.2, 0.005, 1.0) * np.exp(-np.clip(t - 50.0, 0, None) * 2.5), 0.4, (-0.4, 0.4, 0)[k])
add(whoosh(50.1, 53.62, 1.0, 150, 3500), 1.0)
add(hit(53.62, 3.0, 85, 26, 1.8, 1.4), 1.0); add(lp(brown, 80) * env(53.65, 56.5, 0.05, 2.5), 1.2)
add(tone([420, 655, 980], 53.62, 55.5, 0.12, 0.003, 1.5) * np.exp(-np.clip(t - 53.62, 0, None) * 2.0), 0.5)   # coiled cable ring
add(bp(white, 150, 800) * env(56.0, 60.1, 1.0, 1.5), 0.12)
# ---------------- score: D minor drone + pulse, swells, resolves to D major at 50.1 s
def saw(f): return 2 * ((t * f) % 1.0) - 1
def pad(freqs, a, b, g, cut=900):
    s = sum(saw(f * (1 + d)) for f in freqs for d in (-0.003, 0.003)) / (2 * len(freqs))
    return lp(s, cut) * env(a, b, 1.5, 2.0) * g
mus = pad([73.42, 110.0, 146.83, 174.61], 3.3, 25.2, 0.5, 800) + pad([98.0, 146.83, 196.0, 246.94], 25.2, 31.6, 0.35, 1600) \
    + pad([73.42, 110.0, 146.83, 174.61], 31.6, 35.7, 0.45, 700) + pad([69.30, 103.83, 138.59, 164.81], 35.7, 53.62, 0.5, 1000) \
    + pad([73.42, 110.0, 146.83, 185.0, 220.0], 56.0, 60.1, 0.6, 1600)
kick = np.zeros(N)
for k in np.arange(7.0, 25.0, 0.6):
    i0 = int(k * SR); n = int(0.35 * SR); tt = np.arange(n) / SR
    kick[i0:i0 + n] += np.sin(2 * np.pi * (55 + 90 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 9)
for k in np.arange(43.4, 53.4, 0.5):
    i0 = int(k * SR); n = int(0.35 * SR); tt = np.arange(n) / SR
    kick[i0:i0 + n] += np.sin(2 * np.pi * (50 + 90 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 9)
mus += kick * 0.5
mus += lp(rng.standard_normal(N), 6000) * env(51.2, 53.6, 2.2, 0.02) * 0.25
mus *= 1 - 0.9 * env(0.0, 3.3, 0.01, 0.01)                                            # no score in the calm open
mus *= 1 - 0.85 * env(53.62, 56.0, 0.01, 0.6)
mus2 = np.stack([mus, np.roll(mus, 240)], 1)
def wr(name, x):
    x = x / max(1e-9, np.abs(x).max()) * 0.89
    with wave.open(name, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())
wr('sfx.wav', sfx); wr('music.wav', mus2); print('ok')
