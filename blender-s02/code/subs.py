"""Word-synced captions + on-screen labels as one ASS file (libass via ffmpeg)."""
import json, re
W0 = json.load(open('../vo_s02.words.json'))
# merge Whisper splits (MiG|-29, K|-36, Su|-34, nine|-story) and fix misheard names against the script
W = []
for w in W0:
    if w['w'].startswith('-') and W: W[-1] = dict(w=W[-1]['w'] + w['w'], s=W[-1]['s'], e=w['e'])
    else: W.append(dict(w))
FIX = {'second,': 'second?'}
for w in W:
    if w['w'] in FIX: w['w'] = FIX[w['w']]
def ts(t):
    t = max(0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f'{h}:{m:02d}:{s:05.2f}'
KEY = {'snap.', 'gone.', 'next?', 'eight', 'steel', 'ropes.', 'fail,', 'governor', 'trips.', 'wedges', 'bite.', 'stop.', 'otis', '1854.', 'cut.',
       'safe,', 'gentlemen.', 'jumping', 'barely', 'flat', 'nightmare', '1945.', 'b-25', 'bomber', 'empire', 'state', 'fog.', 'betty', 'lou', 'oliver,',
       'snap.', '75', '75th', 'floors.', 'air', 'coiled', 'cushion', 'survives.', 'world', 'record.', 'seventy-fifth'}
hdr = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter Black,88,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,7,3,5,60,60,0
Style: Lab,Inter ExtraBold,46,&H00FFFFFF,&H00FFFFFF,&H00000000,&HB4000000,1,0,0,0,100,100,2,0,3,16,0,8,60,60,170
Style: Big,Inter Black,78,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,1,0,1,6,2,8,60,60,250
Style: Tag,Inter Bold,30,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,1,0,0,0,100,100,3,0,3,8,0,9,40,40,60

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
ev = []
# captions: groups of up to 3 words, break on punctuation; active word yellow + pop
groups, cur = [], []
for w in W:
    cur.append(w)
    if len(cur) >= 2 and len(' '.join(x['w'] for x in cur)) > 15:   # too wide: push the last word to the next line
        groups.append(cur[:-1]); cur = cur[-1:]
    if len(cur) == 3 or re.search(r'[.,?!]$', w['w']): groups.append(cur); cur = []
if cur: groups.append(cur)
Y = 1250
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
        ev.append(f'Dialogue: 1,{ts(s)},{ts(e)},Cap,,0,0,0,,{{\\an5\\pos(540,{Y})}}' + ' '.join(parts))
# labels (start, end, style, text, colour)
RED, GRN, YEL = '&H003C3CFF&', '&H0050E07A&', '&H0000D7FF&'
L = [(0.2, 3.2, 'Lab', 'WHAT IF YOUR ELEVATOR CABLE SNAPS?', None),
     (8.9, 13.3, 'Big', 'UP TO 8 STEEL ROPES', YEL),
     (14.8, 19.1, 'Lab', 'OVERSPEED GOVERNOR', None),
     (19.3, 23.0, 'Lab', 'SAFETY BRAKES', None),
     (23.2, 25.1, 'Big', 'STOPPED', GRN),
     (25.4, 31.5, 'Lab', 'NEW YORK  ·  1854', None),
     (26.0, 31.5, 'Big', 'ELISHA OTIS', None),
     (31.8, 33.9, 'Big', 'JUMP? 72 → 65 MPH', RED),
     (34.0, 35.6, 'Big', 'LIE FLAT', GRN),
     (37.2, 43.3, 'Lab', 'NEW YORK  ·  JULY 28, 1945', None),
     (43.5, 47.9, 'Big', 'BETTY LOU OLIVER, 20', None),
     (56.3, 60.0, 'Big', 'SHE SURVIVED', GRN),
     (57.6, 60.0, 'Lab', 'LONGEST FALL SURVIVED · GUINNESS', None)]
for s, e, st, t, c in L:
    col = ('{\\c' + c + '}') if c else ''
    ev.append(f'Dialogue: 2,{ts(s)},{ts(e)},{st},,0,0,0,,{{\\fad(150,150)}}{col}{t}')
# floor counter while she falls (50.6-52.8 s): 75 -> 0
for k in range(0, 22):
    s = 50.6 + k * 0.1; fl = int(round(75 * (1 - (k / 21) ** 1.6)))
    ev.append(f'Dialogue: 2,{ts(s)},{ts(s + 0.1)},Big,,0,0,0,,{{\\c{RED}}}FLOOR {fl}')
for s, e in ((25.2, 31.6), (39.8, 56.3)):
    ev.append(f'Dialogue: 3,{ts(s)},{ts(e)},Tag,,0,0,0,,RECREATION')
open('s02.ass', 'w').write(hdr + '\n'.join(ev) + '\n'); print(len(ev), 'events')
