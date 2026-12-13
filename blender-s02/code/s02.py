"""Story 2 iteration loop through the Blender MCP add-on: push code, build a shot in the LIVE Blender, render a 50 % still, pull it.
  python3 tools/s02.py E01,E04 [E04:150] [--pct 50] [--samples N]"""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(__file__)); import beast, mcp
D = '/root/workspace/blender-shorts/s02-elevator/blender'
OUT = '/tmp/claude-0/s/493367501543/scratchpad/s02'
def push():
    beast.push([(f'{D}/lib2.py', r'E:\blender\s02\lib2.py'), (f'{D}/shots2.py', r'E:\blender\s02\shots2.py')], 's02push')
def still(shot, frame=None, pct=50, samples=None):
    code = f"""
import sys, time, os
sys.argv = ['x']
ns = {{'__name__': 'shots2'}}
exec(open(r'E:\\blender\\s02\\shots2.py').read(), ns)
t = time.time(); ns['build']('{shot}'); tb = time.time() - t
import bpy
sc = bpy.context.scene; sc.render.resolution_percentage = {pct}
{'sc.cycles.samples = %d' % samples if samples else ''}
f = {frame if frame else "ns['DUR']['%s'] // 2" % shot}
p = os.path.join(ns['out_dir'](), '{shot}_f%03d.jpg' % f)
t = time.time(); ns['render_still'](p, f); tr = time.time() - t
result = {{'shot': '{shot}', 'frame': f, 'build_s': round(tb, 1), 'render_s': round(tr, 1), 'objects': len(bpy.data.objects), 'path': p}}
"""
    r = mcp.execute(code, 900)
    if r.get('status') != 'ok': print(shot, 'ERROR', r.get('message', '')[-1500:], (r.get('stderr') or '')[-1500:]); return None
    res = r['result']; os.makedirs(OUT, exist_ok=True)
    loc = f"{OUT}/{shot}_f{res['frame']:03d}.jpg"
    beast.pull(f"rtx5090/test/bl_s02/{shot}_f{res['frame']:03d}.jpg", loc)
    print(json.dumps(res), '->', loc); return loc
if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    pct = int(sys.argv[sys.argv.index('--pct') + 1]) if '--pct' in sys.argv else 50
    sm = int(sys.argv[sys.argv.index('--samples') + 1]) if '--samples' in sys.argv else None
    a = [x for x in a if not x.isdigit()]
    push()
    for s in a[0].split(','):
        sh, fr = (s.split(':') + [None])[:2]
        still(sh, int(fr) if fr else None, pct, sm)
