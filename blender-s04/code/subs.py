"""Word-synced captions + on-screen labels as one ASS file (libass via ffmpeg)."""
import json, re, sys
LAND = 'land' in sys.argv          # 16:9 cut: 1920x1080 layout
W0 = json.load(open('../vo/vo_s04.words.json'))
# merge Whisper splits (MiG|-29, K|-36, Su|-34, nine|-story) and fix misheard names against the script
W = []
for w in W0:
    if w['w'].startswith('-') and W: W[-1] = dict(w=W[-1]['w'] + w['w'], s=W[-1]['s'], e=w['e'])
    else: W.append(dict(w))
W2 = []
for w in W:
    if w['w'].startswith(',') and W2: W2[-1] = dict(w=W2[-1]['w'] + w['w'], s=W2[-1]['s'], e=w['e']); continue
    w = dict(w); w['w'] = {'teen': 'eighteen', '18': 'eighteen', "Gambler's": 'Gamblers', '10': 'ten'}.get(w['w'], w['w']); W2.append(w)
W = W2
def ts(t):
    t = max(0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f'{h}:{m:02d}:{s:05.2f}'
KEY = {'cheat.', '$1,000,', 'red,', 'red.', 'eighteen', 'black,', 'green', 'zero,', 'zero.', 'business.', 'five', 'cents', 'forever.', 'broke?',
       '37,000.', 'double', 'loss.', 'six', '47', 'gone,', 'streaks', '1913.', '1913,', '26', 'millions', 'due.', 'memory.', 'luck.', 'playing.', 'clocks', 'windows.'}
hdr = ("""[Script Info]
ScriptType: v4.00+
PlayResX: {PX}
PlayResY: {PY}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter Black,{CAP},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,7,3,5,60,60,0
Style: Lab,Inter ExtraBold,{LAB},&H00FFFFFF,&H00FFFFFF,&H00000000,&HB4000000,1,0,0,0,100,100,2,0,3,16,0,8,60,60,{LABV}
Style: Big,Inter Black,{BIG},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,1,0,1,6,2,8,60,60,{BIGV}
Style: Tag,Inter Bold,30,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,1,0,0,0,100,100,3,0,3,8,0,9,40,40,60

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""")
G = dict(PX=1920, PY=1080, CAP=76, LAB=42, LABV=70, BIG=76, BIGV=150) if LAND else dict(PX=1080, PY=1920, CAP=88, LAB=46, LABV=170, BIG=78, BIGV=250)
for k, v in G.items(): hdr = hdr.replace('{' + k + '}', str(v))
ev = []
# captions: groups of up to 3 words, break on punctuation; active word yellow + pop
groups, cur = [], []
for w in W:
    cur.append(w)
    if len(cur) >= 2 and len(' '.join(x['w'] for x in cur)) > (24 if LAND else 15):   # too wide: push the last word to the next line
        groups.append(cur[:-1]); cur = cur[-1:]
    if len(cur) == 3 or re.search(r'[.,?!]$', w['w']): groups.append(cur); cur = []
if cur: groups.append(cur)
Y, X = (880, 960) if LAND else (1250, 540)
for gi, g in enumerate(groups):
    end_g = groups[gi + 1][0]['s'] if gi + 1 < len(groups) else g[-1]['e'] + 0.4
    for i, w in enumerate(g):
        s = w['s']; e = g[i + 1]['s'] if i + 1 < len(g) else end_g
        if e - s < 0.04: continue
        parts = []
        for j, x in enumerate(g):
            t = x['w'].upper()
            if j == i:
                col = '&H0000D7FF&' if x['w'].lower() in KEY else '&H0000FFFF&'
                parts.append('{\\c' + col + '\\fscx112\\fscy112\\t(0,90,\\fscx100\\fscy100)}' + t + '{\\c&H00FFFFFF&\\fscx100\\fscy100}')
            else: parts.append(t)
        ev.append(f'Dialogue: 1,{ts(s)},{ts(e)},Cap,,0,0,0,,{{\\an5\\pos({X},{Y})}}' + ' '.join(parts))
# labels (start, end, style, text, colour)
RED, GRN, YEL = '&H003C3CFF&', '&H0050E07A&', '&H0000D7FF&'
L = [(4.6, 5.8, 'Big', '$1,000', YEL),
     (6.0, 8.2, 'Lab', '$10 ON RED  ·  EVERY SPIN', None),
     (12.4, 13.5, 'Big', '18 RED', RED), (13.5, 14.3, 'Big', '18 BLACK', None),
     (14.6, 17.5, 'Big', '2 GREEN  ·  0 & 00', GRN),
     (21.0, 25.7, 'Big', '5.26%', YEL), (21.0, 25.7, 'Lab', 'THE HOUSE EDGE  ·  2 OF 38 POCKETS', None),
     (28.6, 31.5, 'Big', '1 IN 37,650', RED),
     (31.8, 35.6, 'Lab', 'DOUBLE AFTER EVERY LOSS', None),
     (39.0, 41.3, 'Lab', 'NEXT BET $640  ·  YOU HAVE $370', None),
     (42.6, 44.7, 'Big', '$0', RED),
     (44.9, 47.0, 'Lab', 'MONTE CARLO  ·  AUGUST 18, 1913', None),
     (49.6, 52.4, 'Lab', "THE GAMBLER'S FALLACY", None),
     (52.6, 55.9, 'Lab', 'EVERY SPIN STARTS FROM ZERO', None),
     (62.7, 64.0, 'Big', 'THE HOUSE ALWAYS WINS', YEL)]
# v2 voice (re-read, 15 Dec): word-synced labels follow the new word times (old->new map over the 161 aligned words);
# the end title stays on the picture's final hit
import numpy as np
O = json.load(open('../vo/vo_s04_v1.words.json'))
if len(O) == len(W0):
    xo, xn = np.array([w['s'] for w in O]), np.array([w['s'] for w in W0])
    L = [(float(np.interp(s, xo, xn)), float(np.interp(s, xo, xn)) + (e - s), st, t, c) if t != 'THE HOUSE ALWAYS WINS' else (s, e, st, t, c) for s, e, st, t, c in L]
for i in range(len(L) - 1):                            # same-style labels never overlap
    for j in range(i + 1, len(L)):
        if L[j][2] == L[i][2] and L[j][0] >= L[i][0] and L[j][0] < L[i][1]: L[i] = (L[i][0], L[j][0] - 0.02) + L[i][2:]
for s, e, st, t, c in L:
    col = ('{\\c' + c + '}') if c else ''
    ev.append(f'Dialogue: 2,{ts(s)},{ts(e)},{st},,0,0,0,,{{\\fad(150,150)}}{col}{t}')
for k in range(6):                                     # martingale losses, synced to the rakes in C11
    s = 35.97 + k * 0.467; ev.append(f'Dialogue: 2,{ts(s)},{ts(s + 0.46)},Big,,0,0,0,,{{\\c{RED}}}LOSS {k + 1}  ·  -${10 * 2 ** k}')
for k in range(26):                                    # Monte Carlo: black x1..x26, synced to the ball hops in C13
    s = 45.2 + k * 4 / 30; e = s + 4 / 30 if k < 25 else 49.4
    ev.append(f'Dialogue: 2,{ts(s)},{ts(e)},Big,,0,0,0,,BLACK  ×{k + 1}')
ev.append(f'Dialogue: 3,{ts(44.8)},{ts(52.5)},Tag,,0,0,0,,RECREATION')
open('s04_16x9.ass' if LAND else 's04.ass', 'w').write(hdr + '\n'.join(ev) + '\n'); print(len(ev), 'events')
