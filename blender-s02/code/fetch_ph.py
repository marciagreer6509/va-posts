# Runs INSIDE the Beast's live Blender via the MCP add-on: pulls Poly Haven assets to E:\blender\assets\ph
import urllib.request, json, os, hashlib
ROOT = r'E:\blender\assets\ph'
UA = {'User-Agent': 'blender-shorts/1.0'}
TEX = ['concrete_wall_006', 'concrete_floor_worn_001', 'metal_plate', 'painted_metal_shutter', 'dark_wood', 'marble_01',
       'old_wood_floor', 'corrugated_iron_02', 'brushed_concrete', 'metal_grate_rusty']
MOD = ['caged_hanging_light', 'wooden_crate_01', 'wooden_barrels_01', 'mounted_fluorescent_lights', 'industrial_caged_sconce',
       'power_box_01', 'modular_electric_cables', 'old_military_compressor', 'metal_tool_chest', 'fire_alarm',
       'modular_industrial_pipes_01', 'hanging_industrial_lamp', 'Barrel_01', 'cement_bag']
HDR = ['leadenhall_market', 'industrial_pipe_and_valve_01', 'unfinished_office_night', 'misty_dawn', 'kloofendal_misty_morning_puresky']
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
