"""Batch stills for Story 3 in ONE live-Blender call (no per-still bridge round trip).
  python3 tools/s03b.py A01:40,A02:20 [--pct 50]"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__)); import beast, mcp
D = '/root/workspace/blender-shorts/s03-spacewalk/blender'; OUT = '/tmp/claude-0/s/493367501543/scratchpad/s03'
a = [x for x in sys.argv[1:] if not x.startswith('--') and not x.isdigit()]
pct = int(sys.argv[sys.argv.index('--pct') + 1]) if '--pct' in sys.argv else 50
jobs = [(s.split(':')[0], int(s.split(':')[1])) for s in a[0].split(',')]
beast.push([(f'{D}/{n}', 'E:\\blender\\s03\\' + n) for n in ('lib2.py', 'space3.py', 'shots3.py')], 's03push')
code = f"""
import sys, time, os, traceback
ns = {{'__name__': 'shots3'}}
exec(open(r'E:\\\\blender\\\\s03\\\\shots3.py').read(), ns)
import bpy
res = []
for shot, f in {jobs!r}:
    try:
        t = time.time(); ns['build'](shot); tb = time.time() - t
        sc = bpy.context.scene; sc.render.resolution_percentage = {pct}
        p = os.path.join(ns['out_dir'](), '%s_f%03d.jpg' % (shot, f))
        t = time.time(); ns['render_still'](p, f); res.append([shot, f, round(tb, 1), round(time.time() - t, 1), 'ok'])
    except Exception:
        res.append([shot, f, 0, 0, traceback.format_exc()[-800:]])
result = {{'res': res}}
"""
r = mcp.execute(code, 3000)
if r.get('status') != 'ok': print('ERROR', r.get('message', '')[-2000:]); sys.exit(1)
os.makedirs(OUT, exist_ok=True)
for shot, f, tb, tr, st in r['result']['res']:
    if st != 'ok': print(shot, f, 'FAIL', st); continue
    n = f'{shot}_f{f:03d}.jpg'; beast.pull(f'rtx5090/test/bl_s03/{n}', f'{OUT}/{n}'); print(shot, f, 'build', tb, 'render', tr)
