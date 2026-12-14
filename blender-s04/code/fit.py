"""Re-fit the raw Gemini take (take_c.wav, 77 s) onto the locked 64 s picture WITHOUT cutting inside words.
The old vo_s04.wav cut pauses from Whisper timestamps and chopped words ("eighteen" -> "teen").
Here: split the take only at phrase ends (punctuation), cut points on the quietest 10 ms inside each pause,
trim each phrase's own silence, then place every phrase so its first word starts where it starts in the cut
picture (vo_s04.words.json). A phrase that is longer than its slot is time-stretched alone (rubberband, formant-
preserved). Output vo_fit.wav (48 kHz) + report."""
import json, re, subprocess, difflib, numpy as np
from faster_whisper import WhisperModel
SR = 48000
def load(p):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
    return np.frombuffer(r, np.float32).copy()
def norm(w): return re.sub(r'[^a-z0-9]', '', w.lower())
import sys
SRC = sys.argv[1] if len(sys.argv) > 1 else 'take_c.wav'
take = load(SRC)
m = WhisperModel('small.en', device='cpu', compute_type='int8')
seg, _ = m.transcribe(SRC, word_timestamps=True, beam_size=5)
TW = [dict(w=w.word.strip(), s=w.start, e=w.end) for s in seg for w in s.words]
OLD = json.load(open('vo_s04.words.json'))
sm = difflib.SequenceMatcher(a=[norm(x['w']) for x in TW], b=[norm(x['w']) for x in OLD], autojunk=False)
amap = {}
for a, b, n in sm.get_matching_blocks():
    for k in range(n): amap[a + k] = b + k
print('take words', len(TW), 'old words', len(OLD), 'aligned', len(amap))
# phrase ends = punctuation (and every boundary whose pause is clearly a pause)
ends = [i for i, w in enumerate(TW[:-1]) if re.search(r'[.,?!:;]$', w['w']) or TW[i + 1]['s'] - w['e'] > 0.35]
def rms_frames(x, hop=int(0.01 * SR)):
    n = len(x) // hop; return np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1)), hop
R, hop = rms_frames(take)
def quietest(t0, t1):
    a, b = int(t0 * SR / hop), max(int(t0 * SR / hop) + 1, int(t1 * SR / hop)); return (a + int(np.argmin(R[a:b]))) * hop
cuts = [0]
for i in ends:
    cuts.append(quietest(TW[i]['e'] - 0.08, TW[i + 1]['s'] + 0.08))
cuts.append(len(take))
starts_w = [0] + [i + 1 for i in ends]                       # first word index of each phrase
thr = 10 ** (-48 / 20)
out = np.zeros(int(64.2 * SR), np.float32); rep = []
tgt = []
for k, w0 in enumerate(starts_w):
    j = amap.get(w0)
    if j is None:                                             # interpolate from neighbours
        near = [amap[x] for x in range(w0, w0 + 4) if x in amap]; j = near[0] if near else None
    tgt.append(OLD[j]['s'] if j is not None else None)
GAP = 0.13                                                    # breath between phrases inside a sentence
phr = []
for k in range(len(starts_w)):
    x = take[cuts[k]:cuts[k + 1]]
    loud = np.where(np.abs(x) > thr)[0]
    a = max(0, loud[0] - int(0.04 * SR)); b = min(len(x), loud[-1] + int(0.09 * SR)); phr.append(x[a:b].copy())
# a sentence starts at phrase 0 and after any phrase ending in . ? !  -> anchor to the cut picture there
anch = [0] + [k + 1 for k in range(len(starts_w) - 1) if re.search(r'[.?!]$', TW[starts_w[k + 1] - 1]['w'])]
prev_end = 0.0
for q, k0 in enumerate(anch):
    k1 = anch[q + 1] if q + 1 < len(anch) else len(starts_w)
    x = np.concatenate([np.concatenate([p, np.zeros(int(GAP * SR), np.float32)]) for p in phr[k0:k1]])[:-int(GAP * SR)]
    EARLY, LATE, BR = 0.7, 0.35, 0.15                     # a sentence may move 0.7 s early / 0.35 s late around its picture cue
    nxt = tgt[anch[q + 1]] - 0.05 + LATE if q + 1 < len(anch) else 63.9
    cue = tgt[k0] - 0.05; need = min(EARLY, max(0.0, len(x) / SR - (nxt - cue - BR)) + 0.4)   # move early only as much as needed (+0.4 s slack for the next one)
    t0 = max(0.0, cue - need, prev_end + BR) if q else 0.0
    slot = nxt - t0 - BR; L = len(x) / SR; f = 1.0
    if L > slot:
        f = L / slot
        p = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af',
                            f'rubberband=tempo={f:.4f}:pitchq=quality:formant=preserved:transients=smooth:window=standard',
                            '-f', 'f32le', '-'], input=x.tobytes(), capture_output=True)
        x = np.frombuffer(p.stdout, np.float32).copy()
    fi = int(0.006 * SR); x[:fi] *= np.linspace(0, 1, fi); x[-fi:] *= np.linspace(1, 0, fi)
    i0 = int(t0 * SR); n = min(len(x), len(out) - i0); out[i0:i0 + n] += x[:n]; prev_end = t0 + len(x) / SR
    rep.append((q, round(t0, 2), round(L, 2), round(slot, 2), round(f, 3), ' '.join(w['w'] for w in TW[starts_w[k0]:(starts_w[k1] if k1 < len(starts_w) else len(TW))])))
for r in rep: print(*r)
print('max stretch', max(r[4] for r in rep), 'phrases', len(rep))
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'pcm_s16le', 'vo_fit.wav'], input=out.tobytes(), check=True)
