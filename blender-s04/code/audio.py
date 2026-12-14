"""Synthesised SFX + score for Story 4 (48 kHz stereo). Timings follow the shot list (30 fps)."""
import numpy as np, wave
SR = 48000; T = 64.2; N = int(SR * T); rng = np.random.default_rng(7)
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


def click(at, g, f=3800, d=0.025, pan=0.0):            # ball on a fret / chip edge
    i0 = int(at * SR); n = int(d * SR); tt = np.arange(n) / SR
    x = (np.sin(2 * np.pi * f * tt) * 0.6 + rng.standard_normal(n) * 0.8) * np.exp(-tt * (5 / d))
    out = np.zeros(N); out[i0:i0 + n] = x[:max(0, min(n, N - i0))]; add(out, g, pan)
def clack(at, g=0.5, pan=0.0):                          # clay chip on chip: two bright ticks + body
    click(at, g, 2900 + rng.random() * 900, 0.03, pan); click(at + 0.012, g * 0.5, 5200, 0.02, pan); add(hit(at, 0.08, 900, 500, 0.25, 0.8), g)
def rolling(a, b, rate, g):                             # ball rolling on the wooden track: grainy rumble, pulsing once per lap
    mod = 0.6 + 0.4 * np.sin(2 * np.pi * rate * t) ** 2
    return bp(white, 600, 5000) * mod * env(a, b, 0.15, 0.25) * g + lp(brown, 400) * env(a, b, 0.2, 0.3) * g * 0.8
# ---------- room: crowd murmur + far slots, the whole film
crowd = sum(bp(rng.standard_normal(N), 250 + 120 * k, 1300 + 200 * k) * (0.6 + 0.4 * np.sin(2 * np.pi * (0.7 + 0.37 * k) * t + k)) for k in range(5))
crowd /= np.abs(crowd).max()
add(lp(crowd, 900) * (0.045 + 0.06 * env(58.9, 64.2, 1.0, 0.5)) * (1 - 0.8 * env(44.8, 52.5, 0.2, 0.2)), 0.6)
def jingle(at, base, g, steps=(0, 4, 7, 12, 16), dt=0.07):
    for k, st in enumerate(steps): add(ding(at + k * dt, base * 2 ** (st / 12), g), 1.0, 0.4 * ((k % 2) * 2 - 1))
for at in (1.2, 9.5, 23.8, 33.1): jingle(at, 1046, 0.025)                       # far away slots
# ---------- C01 hook: ball racing round the track + rotor whir
add(lp(rolling(0.0, 4.5, 2.4, 0.45), 1400), 0.45)                  # v2: under the voice, no hiss in the speech band; add(tone([92, 184], 0.0, 4.5, 0.08), 0.6)
add(whoosh(0.0, 0.6, 0.5, 400, 5000), 0.35)
# C02/C03 chips
for k in range(10): clack(4.66 + k * 0.035 + rng.random() * 0.02, 0.35, 0.1)
clack(6.2, 0.9); clack(6.33, 0.35); click(6.38, 0.15, 3000)
# C04 shimmer as reds glow, C05 count ticks (red high, black low), C06 deep green ding
add(sweep(8.3, 9.6, 400, 900, 0.08, (1, 2, 4)), 0.6)
for k in range(18): add(ding(11.40 + (30 + 1.1 * k) / 30, 1568, 0.10), 0.7, 0.3)
for k in range(18): add(ding(11.40 + (64 + 0.9 * k) / 30, 523, 0.10), 0.7, -0.3)
add(ding(15.03, 196, 0.5), 0.8); add(ding(15.06, 294, 0.3), 0.8)
# C07 ball drop into 0: rolling, rattle across the frets, final clack
add(rolling(17.6, 18.2, 1.3, 0.4), 0.8)
for k in range(12): click(18.1 + 1.2 * (k / 12) ** 0.8 + rng.random() * 0.03, 0.55 * (1 - k / 14), 3000 + rng.random() * 1500, 0.02, rng.uniform(-0.3, 0.3))
clack(19.33, 0.8); add(ding(19.4, 220, 0.35), 0.8)
# C08 the house chip slides away
add(bp(white, 1200, 6000) * env(22.5, 23.25, 0.05, 0.2), 0.12); add(hit(22.5, 0.6, 90, 45, 0.6, 0.2), 0.7)
# C09 line drawing: sizzle + low boom on "one in thirty-seven thousand"
add(bp(white, 3000, 9000) * env(26.1, 30.8, 0.3, 0.3) * 0.05, 0.6); add(hit(28.65, 1.4, 70, 32, 1.0, 0.2), 0.9)
# C10 stacks build
for k in range(6):
    for i in range(2 ** k): clack(31.6 + (6 + 14 * k + 0.35 * i) / 30, 0.28, -0.4 + 0.15 * k)
# C11 six rakes + ghost stack riser + heartbeat
for k in range(6):
    at = 35.97 + k * 0.467; add(bp(white, 900, 5000) * env(at, at + 0.4, 0.03, 0.2), 0.14); add(hit(at, 0.25, 160, 60, 0.35, 0.3), 0.6)
add(sweep(39.0, 40.0, 120, 420, 0.18, (1, 2, 3)), 0.7)
for k in np.arange(39.2, 44.6, 0.7): add(hit(k, 0.18, 70, 40, 0.5, 0.1) + hit(k + 0.2, 0.15, 60, 35, 0.35, 0.1), 0.8)
# C12 swept, then "gone"
add(bp(white, 900, 5000) * env(41.87, 42.45, 0.03, 0.25), 0.14); add(hit(42.6, 1.2, 60, 30, 1.0, 0.2), 0.9)
# C13/C14 1913: gramophone crackle, ball click per hop, sweep of the red bets
crack = np.zeros(N); idx = rng.integers(int(44.8 * SR), int(52.5 * SR), 2200); crack[idx] = rng.standard_normal(2200)
add(hp(crack, 1500) * 0.5 + bp(white, 500, 3500) * env(44.8, 52.5, 0.3, 0.3) * 0.03, 0.7)
for k in range(26): click(45.2 + k * 4 / 30, 0.45, 3400, 0.02, 0.2 * ((k % 2) * 2 - 1))
add(bp(white, 900, 5000) * env(51.03, 51.6, 0.03, 0.25), 0.16); add(hit(51.03, 0.5, 120, 50, 0.4, 0.4), 0.6)
# C15 ball circling forever
add(lp(rolling(52.5, 58.95, 1.6, 0.32), 1400), 0.5)
# C16 slot floor: jingles everywhere + final hit
for at in np.arange(59.0, 63.6, 0.55): jingle(at + rng.random() * 0.2, rng.choice([784, 880, 1046, 1175]), 0.05, dt=0.055)
add(hit(62.7, 1.4, 55, 28, 1.1, 0.2), 0.9)
# ---------------- score: noir pulse (D minor), 1913 old-piano section, open chord at the end
def saw(f): return 2 * ((t * f) % 1.0) - 1
def pad(freqs, a, b, g, cut=900):
    s = sum(saw(f * (1 + d)) for f in freqs for d in (-0.003, 0.003)) / (2 * len(freqs))
    return lp(s, cut) * env(a, b, 1.0, 1.5) * g
mus = pad([73.42, 110.0, 146.83, 174.61], 0.0, 20.9, 0.40, 800) + pad([69.30, 103.83, 138.59, 164.81], 20.9, 31.6, 0.42, 900) \
    + pad([73.42, 110.0, 146.83, 174.61, 220.0], 31.6, 44.8, 0.48, 1300) + pad([73.42, 110.0, 146.83, 174.61, 220.0], 52.5, 64.2, 0.42, 1000)
bass = np.zeros(N)
for k in np.arange(4.4, 44.6, 0.6):                     # 100 bpm pulse
    i0 = int(k * SR); n = int(0.4 * SR); tt = np.arange(n) / SR; f = 36.71 if int((k - 4.4) / 2.4) % 2 == 0 else 34.65
    bass[i0:i0 + n] += np.sin(2 * np.pi * f * 2 * tt) * np.exp(-tt * 7)
mus += bass * 0.8
for k, f in enumerate([293.7, 349.2, 440.0, 349.2, 293.7, 261.6, 293.7, 220.0, 293.7, 349.2, 440.0, 523.3]):   # 1913 piano, detuned
    at = 44.9 + k * 0.62; i0 = int(at * SR); n = int(1.8 * SR); tt = np.arange(n) / SR
    mus[i0:i0 + n] += sum(np.sin(2 * np.pi * f * h * 1.004 * tt) / h ** 1.5 for h in (1, 2, 3, 4)) * np.exp(-tt * 2.5) * 0.25
mus += lp(rng.standard_normal(N), 5000) * env(37.5, 39.0, 1.4, 0.02) * 0.15
mus2 = np.stack([mus, np.roll(mus, 240)], 1)
def wr(name, x):
    x = x / max(1e-9, np.abs(x).max()) * 0.89
    with wave.open(name, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())
wr('sfx.wav', sfx); wr('music.wav', mus2); print('ok')
