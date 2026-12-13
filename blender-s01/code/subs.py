"""Word-synced captions + on-screen labels as one ASS file (libass via ffmpeg)."""
import json, re
W0 = json.load(open('../vo_s01.words.json'))
# merge Whisper splits (MiG|-29, K|-36, Su|-34, nine|-story) and fix misheard names against the script
W = []
for w in W0:
    if w['w'].startswith('-') and W: W[-1] = dict(w=W[-1]['w'] + w['w'], s=W[-1]['s'], e=w['e'])
    else: W.append(dict(w))
FIX = {'Anatolik': 'Anatoly', 'Fochor': 'Kvochur', '15': 'Fifteen', 'handle': 'handle,', 'feet': 'feet,', 'fuel': 'fuel,', 'homes': 'homes,'}
for w in W:
    if w['w'] in FIX: w['w'] = FIX[w['w']]
def ts(t):
    t = max(0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f'{h}:{m:02d}:{s:05.2f}'
KEY = {'mig-29', 'k-36', 'su-34', 'nine-story', 'kvochur', 'anatoly', 'fifteen', 'village.', 'fire.', 'seconds.', 'rocket', 'k-36', 'zero', 'falling.', 'houses.', 'su-34', 'nine-story', 'fifteen', 'died.',
       'choice.', 'stays.', 'empty', 'field.', 'height', '300', 'feet,', 'too', 'low?', '1989,', 'kvochur', 'lived.', 'untouched.', 'really', 'happened.',
       '2024,', 'agra,', 'india,', 'homes,', 'ejected.', 'nobody', 'hurt.', 'handle,', 'handle.', 'stays.', 'burning'}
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
L = [(0.3, 3.5, 'Lab', 'WHAT IF A MiG-29 FAILS OVER A VILLAGE?', None),
     (6.6, 10.6, 'Lab', 'K-36 EJECTION SEAT', None),
     (10.6, 14.0, 'Big', 'SPEED 0  ·  ALTITUDE 0', YEL),
     (18.1, 22.0, 'Lab', 'YEYSK, RUSSIA  ·  OCTOBER 2022', None),
     (22.0, 26.8, 'Big', 'Su-34 HITS APARTMENTS', None),
     (24.0, 26.8, 'Lab', '15 DEAD', RED),
     (36.4, 38.8, 'Big', 'ALTITUDE 290 FT', RED),
     (38.8, 47.0, 'Lab', 'PARIS AIR SHOW  ·  1989', None),
     (41.5, 47.0, 'Big', 'ANATOLY KVOCHUR', None),
     (48.2, 50.1, 'Big', 'VILLAGE UNTOUCHED', GRN),
     (50.2, 54.5, 'Lab', 'AGRA, INDIA  ·  NOVEMBER 2024', None),
     (55.5, 60.0, 'Big', '0 HURT ON THE GROUND', GRN)]
for s, e, st, t, c in L:
    col = ('{\\c' + c + '}') if c else ''
    ev.append(f'Dialogue: 2,{ts(s)},{ts(e)},{st},,0,0,0,,{{\\fad(150,150)}}{col}{t}')
# altitude counter while he banks away (29.6-36.4 s): 1,200 ft -> 420 ft
for k in range(0, 68):
    s = 29.6 + k * 0.1; alt = int(1200 - (1200 - 420) * (k / 67) ** 1.3)
    ev.append(f'Dialogue: 2,{ts(s)},{ts(s + 0.1)},Big,,0,0,0,,ALTITUDE {alt:,} FT')
# recreation tag on the reconstructions
for s, e in ((22.0, 26.8), (38.8, 47.0)):
    ev.append(f'Dialogue: 3,{ts(s)},{ts(e)},Tag,,0,0,0,,RECREATION')
open('s01.ass', 'w').write(hdr + '\n'.join(ev) + '\n'); print(len(ev), 'events')
