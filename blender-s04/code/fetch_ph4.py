# Story 4 casino assets; run with Blender's python on the Beast: pulls Poly Haven assets to E:\blender\assets\ph
import urllib.request, json, os, hashlib
ROOT = r'E:\blender\assets\ph'
UA = {'User-Agent': 'blender-shorts/1.0'}
TEX = ['scuba_suede', 'polar_fleece', 'brown_leather', 'leather_red_02', 'dark_wood', 'dirty_carpet', 'fabric_pattern_07', 'marble_01']
MOD = ['Chandelier_01', 'Chandelier_02', 'bar_chair_round_01', 'mantel_clock_01', 'brass_goblets', 'GreenChair_01']
HDR = ['colorful_studio', 'dancing_hall', 'cinema_hall']
def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120).read()
def save(u, p, md5=None):
    if os.path.exists(p) and (md5 is None or hashlib.md5(open(p, 'rb').read()).hexdigest() == md5): return 0
    os.makedirs(os.path.dirname(p), exist_ok=True); b = get(u); open(p, 'wb').write(b); return len(b)
log = []; total = 0
for a in TEX:
    f = json.loads(get(f'https://api.polyhaven.com/files/{a}'))
    for m in ['Diffuse', 'nor_gl', 'Rough', 'Metal', 'AO', 'Displacement']:
        if m in f and '2k' in f[m]:
            e = f[m]['2k'].get('jpg') or f[m]['2k'].get('png')
            total += save(e['url'], os.path.join(ROOT, 'tex', a, f'{a}_{m}.' + e['url'].rsplit('.', 1)[1]), e.get('md5'))
    log.append(a)
for a in MOD:
    f = json.loads(get(f'https://api.polyhaven.com/files/{a}'))
    e = f['blend']['2k']['blend']; d = os.path.join(ROOT, 'mod', a)
    total += save(e['url'], os.path.join(d, a + '.blend'), e.get('md5'))
    for rel, inc in e.get('include', {}).items(): total += save(inc['url'], os.path.join(d, rel), inc.get('md5'))
    log.append(a)
for a in HDR:
    f = json.loads(get(f'https://api.polyhaven.com/files/{a}'))
    e = f['hdri']['2k']['hdr']; total += save(e['url'], os.path.join(ROOT, 'hdri', a + '.hdr'), e.get('md5')); log.append(a)
result = {'assets': len(log), 'MB': round(total / 1e6, 1)}

print('RESULT', result, flush=True)
