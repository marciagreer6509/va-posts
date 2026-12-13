"""Synthesised SFX + score for Story 3 (48 kHz stereo). Timings follow the shot list (30 fps)."""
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

# ---------- inside-the-suit world (no sound in vacuum: everything is what the astronaut hears)
fan = bp(white, 180, 1400) * 0.05 + tone([118, 236], 0, 60.1, 0.03)               # suit fan + pump
add(fan * (1 - env(37.3, 48.9, 0.3, 0.3) * 0.7), 0.5)
def breath(a, b, period, g, lo=500, hi=2600):
    ph = ((t - a) % period) / period
    shape = np.where(ph < 0.42, np.sin(np.pi * ph / 0.42) ** 2, 0.7 * np.sin(np.pi * (ph - 0.42) / 0.58) ** 2)
    return bp(white, lo, hi) * shape * env(a, b, 0.4, 0.4) * g
add(breath(0.0, 3.0, 3.2, 0.30), 0.7)
add(breath(3.0, 13.0, 1.9, 0.34), 0.7)                                               # breathing speeds up after the snap
add(breath(17.5, 24.3, 1.25, 0.38), 0.7)
add(breath(24.3, 37.3, 1.6, 0.34), 0.7)
add(breath(48.9, 56.3, 1.05, 0.30, 300, 1500), 0.7)                                  # Parmitano: muffled, wet
def quindar(at, f=2525, d=0.25): return tone([f], at, at + d, 0.22, 0.005, 0.01)
for at in (0.35, 1.9): add(quindar(at), 0.35, 0.2)
for at in (12.9, 13.9): add(quindar(at, 2475), 0.35, 0.2)
# radio voice-like chatter (band-limited babble), quiet under the VO
chat = sum(bp(rng.standard_normal(N), 400 + 150 * k, 1800 + 300 * k) * (np.sin(2 * np.pi * (3.1 + 0.7 * k) * t) > 0.2) for k in range(3))
add(chat * (env(0.4, 1.8, 0.05, 0.05) + env(13.0, 13.8, 0.05, 0.05)), 0.05)
# A02 tether snap: metallic clank through the suit + spring ping
add(hit(2.62, 0.35, 2600, 500, 1.1, 1.3), 0.8); add(tone([1870, 2930], 2.62, 3.6, 0.25, 0.002, 0.9) * np.exp(-np.clip(t - 2.62, 0, None) * 4), 0.5)
add(hit(2.66, 0.8, 140, 55, 0.7, 0.4), 0.7)
# heartbeat while drifting
for k in np.arange(8.8, 17.5, 0.62):
    add(hit(k, 0.18, 70, 40, 0.5, 0.1) + hit(k + 0.2, 0.15, 60, 35, 0.35, 0.1), 0.7)
# A05: carabiner clicks
for at in (14.25, 15.75, 16.85): add(hit(at, 0.08, 4200, 1500, 0.6, 1.4), 0.6, 0.3)
# A06 tumble: rising wind-like rush + suit creaks
add(whoosh(17.5, 20.1, 0.35, 200, 1600), 0.8)
for at in (18.2, 19.3): add(sweep(at, at + 0.5, 150, 120, 0.1, (1, 3)), 0.5)
# SAFER: hiss bursts (cold-gas thrusters felt through the backpack)
for a, b in ((21.5, 21.9), (22.2, 22.45), (22.9, 23.5), (24.6, 25.3), (25.9, 26.3), (26.6, 27.1), (27.7, 28.1), (28.4, 28.6), (28.9, 29.0)):
    add(bp(white, 2500, 9000) * env(a, b, 0.01, 0.06), 0.35, 0.1)
add(hit(29.15, 0.3, 300, 120, 0.4, 0.3), 0.5)                                         # empty: last pop
# low-oxygen warning beeps 31-34.3
for at in np.arange(31.0, 34.3, 0.5): add(tone([1400, 2100], at, at + 0.18, 0.18, 0.005, 0.03), 0.5)
# re-entry: deep roar
add(lp(brown, 220) * env(34.3, 37.3, 0.6, 0.4), 1.2); add(whoosh(34.6, 37.2, 0.4, 300, 3000), 0.6)
# 1965: film projector + radio static + Morse-like beeps
proj = bp(white, 1000, 5000) * (0.5 + 0.5 * (np.sin(2 * np.pi * 24 * t) > 0.6)) * 0.08
add(proj * env(37.3, 48.9, 0.3, 0.3), 0.6)
add(bp(white, 800, 4000) * env(37.4, 48.8, 0.4, 0.4) * 0.06, 0.6)
for at in np.arange(38.0, 48.5, 1.7): add(tone([1000], at, at + 0.12, 0.12, 0.003, 0.02) + tone([1000], at + 0.2, at + 0.45, 0.12, 0.003, 0.02), 0.4, -0.3)
for at in (43.6, 44.5): add(sweep(at, at + 0.8, 95, 80, 0.12, (1, 2, 5)), 0.6)     # suit fabric strain
add(bp(white, 1500, 7000) * env(46.2, 47.4, 0.05, 0.3), 0.35)                          # air let out
# 2013: water gurgle in the helmet
gl = np.zeros(N)
for k in range(140):
    at = 49.0 + rng.random() * 6.8; i0 = int(at * SR); n = int(0.05 * SR); tt = np.arange(n) / SR
    f = 300 + rng.random() * 700; gl[i0:i0 + n] += np.sin(2 * np.pi * f * (1 + 6 * tt) * tt) * np.exp(-tt * 70)
add(lp(gl, 2500) * env(49.0, 56.0, 0.8, 0.5), 0.7)
add(lp(brown, 300) * env(49.2, 56.0, 0.6, 0.5) * 0.4, 0.6)                             # muffled ears
for at in (54.4, 54.95, 55.5): add(hit(at, 0.1, 900, 300, 0.4, 0.6), 0.5)              # hand-over-hand on the cable
# ending: calm breath, then one creak of the hook gate on 'yet'
add(breath(56.3, 60.1, 3.4, 0.22), 0.7)
add(sweep(58.7, 59.6, 900, 700, 0.14, (1, 2)), 0.7)
# ---------------- score: cold ambient pads (A minor), tension pulse, Leonov/Parmitano sections, open fifth at the end
def saw(f): return 2 * ((t * f) % 1.0) - 1
def pad(freqs, a, b, g, cut=900):
    s = sum(saw(f * (1 + d)) for f in freqs for d in (-0.003, 0.003)) / (2 * len(freqs))
    return lp(s, cut) * env(a, b, 1.5, 2.0) * g
mus = pad([55.0, 82.41, 110.0, 130.81], 0.0, 17.5, 0.45, 700) + pad([55.0, 82.41, 110.0, 130.81, 164.81], 17.5, 37.3, 0.5, 1100) \
    + pad([58.27, 87.31, 116.54, 138.59], 37.3, 48.9, 0.35, 600) + pad([51.91, 77.78, 103.83, 123.47], 48.9, 56.3, 0.45, 800) \
    + pad([55.0, 82.41, 110.0, 164.81, 220.0], 56.3, 60.1, 0.5, 1500)
kick = np.zeros(N)
for k in np.arange(17.5, 30.3, 0.55):
    i0 = int(k * SR); n = int(0.35 * SR); tt = np.arange(n) / SR
    kick[i0:i0 + n] += np.sin(2 * np.pi * (50 + 80 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 9)
mus += kick * 0.45
mus += lp(rng.standard_normal(N), 5000) * env(33.0, 34.3, 1.2, 0.02) * 0.2           # riser into re-entry
mus2 = np.stack([mus, np.roll(mus, 240)], 1)
def wr(name, x):
    x = x / max(1e-9, np.abs(x).max()) * 0.89
    with wave.open(name, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())
wr('sfx.wav', sfx); wr('music.wav', mus2); print('ok')
