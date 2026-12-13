"""Word-synced captions + on-screen labels as one ASS file (libass via ffmpeg)."""
import json, re
W0 = json.load(open('../vo_s03.words.json'))
# merge Whisper splits (MiG|-29, K|-36, Su|-34, nine|-story) and fix misheard names against the script
W = []
for w in W0:
    if w['w'].startswith('-') and W: W[-1] = dict(w=W[-1]['w'] + w['w'], s=W[-1]['s'], e=w['e'])
    else: W.append(dict(w))
FIX = {'balloons': 'ballooned', 'Safer.': 'SAFER.', '17': '17,500', ',500': None}
W2 = []
for w in W:
    if w['w'] in FIX:
        if FIX[w['w']] is None: W2[-1]['e'] = w['e']; continue
        w['w'] = FIX[w['w']]
    W2.append(w)
W = W2
def ts(t):
    t = max(0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f'{h}:{m:02d}:{s:05.2f}'
KEY = {'250', 'snaps.', 'fall.', '17,500', 'drift', 'slowly', 'away.', 'twice', 'locked.', 'fail,', 'chance.', 'safer.', '24', 'nitrogen', 'thrusters.',
       'tumble.', 'joystick,', 'three', 'pounds', 'gas.', 'miss,', 'eight', 'hours', 'oxygen.', 'meteor.', 'burn', '1965,', 'alexei', 'leonov,', 'ballooned',
       'stiff,', 'head', 'first.', '2013,', 'water', 'floods', 'luca', "parmitano's", 'see,', 'hear.', 'cable.', 'floated', 'yet.'}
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
L = [(0.15, 2.6, 'Lab', '250 MILES ABOVE EARTH', None),
     (6.4, 8.9, 'Big', '17,500 MPH', YEL),
     (13.2, 17.4, 'Big', 'ALWAYS 2 TETHERS', GRN),
     (20.3, 24.1, 'Lab', 'SAFER  ·  24 NITROGEN THRUSTERS', None),
     (27.7, 30.2, 'Big', '3 LB OF NITROGEN', RED),
     (34.4, 37.2, 'Lab', 'RE-ENTRY', None),
     (39.2, 43.0, 'Lab', 'MARCH 18, 1965  ·  VOSKHOD 2', None),
     (40.3, 43.0, 'Big', 'ALEXEI LEONOV', None),
     (49.0, 53.9, 'Lab', 'JULY 16, 2013  ·  ISS', None),
     (50.2, 53.9, 'Big', 'LUCA PARMITANO', None),
     (56.4, 58.6, 'Lab', 'NO ONE HAS EVER FLOATED AWAY', None)]
for s, e, st, t, c in L:
    col = ('{\\c' + c + '}') if c else ''
    ev.append(f'Dialogue: 2,{ts(s)},{ts(e)},{st},,0,0,0,,{{\\fad(150,150)}}{col}{t}')
# oxygen countdown 31.9-34.3 s: 8:00:00 running down fast
for k in range(0, 24):
    s = 31.9 + k * 0.1; left = 8 * 3600 - int((k / 23) ** 1.5 * 8 * 3600 * 0.9)
    ev.append(f'Dialogue: 2,{ts(s)},{ts(s + 0.1)},Big,,0,0,0,,{{\\c{RED}}}O₂ {left // 3600}:{left % 3600 // 60:02d}:{left % 60:02d}')
for s, e in ((37.3, 56.3),):
    ev.append(f'Dialogue: 3,{ts(s)},{ts(e)},Tag,,0,0,0,,RECREATION')
open('s03.ass', 'w').write(hdr + '\n'.join(ev) + '\n'); print(len(ev), 'events')
