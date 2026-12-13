"""Synthesised SFX + score for Story 1 (48 kHz stereo). Timings follow the shot list (30 fps)."""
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
# jet roar beds (rumble + hiss whine, slow flanging)
roar = lp(brown, 400) * 0.9 + bp(white, 1500, 5000) * 0.12
whine = np.sin(2 * np.pi * (2400 + 40 * np.sin(2 * np.pi * 0.3 * t)) * t) * 0.02
jet = roar + whine
jet_env = env(0, 14.0, 0.3, 1.0) * 0.9 + env(14.0, 18.0, 0.2, 0.5) * 1.1 + env(26.8, 36.4, 0.4, 0.4) * 0.8 + env(36.4, 38.8, 0.05, 0.3) * 1.0 + env(38.8, 47.9, 0.4, 0.3) * 0.75
add(jet * jet_env, 0.55)
# fire crackle
cr = (rng.random(N) < 0.0025) * rng.standard_normal(N) * 3.0; cr = bp(cr, 800, 6000) + bp(white, 200, 900) * 0.15
add(cr * (env(3.6, 6.6, 0.1, 0.4) + env(29.6, 31.0, 0.1, 0.5) * 0.5), 0.5)
# master caution: two-tone beeps
beep = np.zeros(N)
for k in np.arange(4.9, 8.6, 0.42):
    for f, off in ((880, 0.0), (660, 0.17)):
        i0 = int((k + off) * SR); n = int(0.14 * SR); tt = np.arange(n) / SR
        beep[i0:i0 + n] += np.sign(np.sin(2 * np.pi * f * tt)) * 0.25 * np.minimum(1, np.minimum(tt, 0.14 - tt) * 80)
add(lp(beep, 3000), 0.35)
def hit(at, dur, f0, f1, g, noise=0.6):   # boom/pop: pitch-dropping sine + noise burst
    i0 = int(at * SR); n = int(dur * SR); tt = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-tt * 18); ph = 2 * np.pi * np.cumsum(f) / SR
    s = (np.sin(ph) + noise * rng.standard_normal(n)) * np.exp(-tt * (3.0 / dur))
    out = np.zeros(N); out[i0:i0 + n] = s[:max(0, min(n, N - i0))]; return out * g
def whoosh(a, b, g, lo=300, hi=3000):
    e = env(a, b, (b - a) * 0.6, (b - a) * 0.4); return bp(white, lo, hi) * e * g
add(hit(7.1, 0.8, 900, 120, 0.9, 1.0), 0.6)                    # canopy charge
add(whoosh(7.0, 8.2, 0.35), 0.8, 0.2)
for at, slow in ((9.0, True), (36.9, False), (42.9, False)):  # seat rocket
    d = 2.6 if slow else 1.2
    r = lp(brown, 260 if slow else 600) * 1.2 + bp(white, 400, 2500) * (0.2 if slow else 0.35)
    add(r * env(at, at + d, 0.03, d * 0.6), 0.9)
    add(hit(at, 0.6, 400 if slow else 700, 60, 0.9, 1.0), 0.7)
add(whoosh(14.0, 18.0, 0.5, 200, 1800), 0.8, -0.2)             # dive
add(hit(18.0, 1.4, 120, 40, 0.8, 0.3), 0.7); add(whoosh(17.4, 18.1, 0.4, 500, 6000), 0.6)   # map hit
add(lp(brown, 120) * env(22.0, 26.8, 0.2, 1.0), 0.9)          # burning block rumble
add(cr * env(22.0, 26.8, 0.2, 1.0), 0.35)
add(hit(26.8, 1.2, 140, 45, 0.7, 0.2), 0.6)
add(hit(47.97, 3.5, 90, 28, 1.6, 1.3), 1.0)                    # field impact
add(lp(brown, 90) * env(48.0, 53.0, 0.05, 3.0), 1.2)
add(hit(50.1, 1.6, 110, 40, 0.6, 0.2), 0.6); add(whoosh(49.6, 50.2, 0.35, 500, 6000), 0.6)
add(bp(white, 150, 900) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.23 * t)) * env(54.5, 60.1, 1.0, 1.5), 0.25)   # wind under the canopy
# ---------------- score: D minor drone + pulse, swells, resolves to D major at 50.1 s
def saw(f): return 2 * ((t * f) % 1.0) - 1
def pad(freqs, a, b, g, cut=900):
    s = sum(saw(f * (1 + d)) for f in freqs for d in (-0.003, 0.003)) / (2 * len(freqs))
    return lp(s, cut) * env(a, b, 1.5, 2.0) * g
mus = pad([73.42, 110.0, 146.83, 174.61], 0.0, 18.0, 0.5) + pad([73.42, 110.0, 146.83, 174.61], 18.0, 29.6, 0.45, 600) \
    + pad([69.30, 103.83, 138.59, 164.81], 29.6, 47.9, 0.5, 1100) + pad([73.42, 110.0, 146.83, 185.0, 220.0], 50.1, 60.1, 0.55, 1500)
# pulse (low tom-like hits), 100 bpm, during the tension
kick = np.zeros(N)
for k in np.arange(14.0, 47.6, 0.6):
    i0 = int(k * SR); n = int(0.35 * SR); tt = np.arange(n) / SR
    kick[i0:i0 + n] += np.sin(2 * np.pi * (55 + 90 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 9)
mus += kick * 0.55 * np.clip((t - 14) / 10, 0.4, 1.0)
mus += lp(rng.standard_normal(N), 6000) * env(45.5, 47.95, 2.4, 0.02) * 0.25          # riser into impact
mus *= 1 - 0.85 * env(47.95, 50.1, 0.01, 0.6)                                          # silence after the impact
mus2 = np.stack([mus, np.roll(mus, 240)], 1)
def wr(name, x):
    x = x / max(1e-9, np.abs(x).max()) * 0.89
    with wave.open(name, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())
wr('sfx.wav', sfx); wr('music.wav', mus2); print('ok')
