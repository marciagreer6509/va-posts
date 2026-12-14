# blender-shorts story 4 — "Why the casino always wins"   python: blender -b --factory-startup -P shots4.py -- SHOT still|final [frame]
# Cycles OptiX on the RTX 5090 ONLY (lib2.setup filters devices by name). 1080x1920, 30 fps.
import sys, os, math, random
sys.path = [r'E:\blender\s04'] + [x for x in sys.path if 's02' not in x and 's03' not in x and 's04' not in x]
sys.modules.pop('lib2', None)
import bpy, bmesh
from mathutils import Vector, Matrix, Euler
from lib2 import *
import lib2

TEX = r'E:\blender\s04\tex'
FR = r'E:\blender\s04\frames'
def out_dir(): return r'D:\aifilm\out\rtx5090\test\bl_s04'

DUR = dict(C01=132, C02=42, C03=75, C04=93, C05=87, C06=99, C07=99, C08=147, C09=174, C10=123, C11=171, C12=102,
           C13=141, C14=90, C15=192, C16=153)

# ---------------------------------------------------------------- roulette facts (American wheel, clockwise order)
ORDER = ['0', '28', '9', '26', '30', '11', '7', '20', '32', '17', '5', '22', '34', '15', '3', '24', '36', '13', '1',
         '00', '27', '10', '25', '29', '12', '8', '19', '31', '18', '6', '21', '33', '16', '4', '23', '35', '14', '2']
REDS = {1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36}
def colour_of(lbl): return 'G' if lbl in ('0', '00') else ('R' if int(lbl) in REDS else 'B')
NP = 38; STEP = 2 * math.pi / NP
def pocket_angle(i): return -i * STEP            # clockwise seen from above
R_POCKET = 0.215; Z_POCKET = 0.0195; BALL_R = 0.0095
R_TRACK = 0.386; Z_TRACK = 0.082

PCOL = {'R': (0.36, 0.008, 0.010), 'B': (0.010, 0.010, 0.012), 'G': (0.006, 0.17, 0.045)}

# ---------------------------------------------------------------- materials
def wood(name='Wood', tint=(0.30, 0.13, 0.06)):
    m = pbr(name, 'dark_wood', 0.6, tint=tint, rough_mul=0.6)
    _, b = lib2._bsdf(m); b.inputs['Coat Weight'].default_value = 1.0; b.inputs['Coat Roughness'].default_value = 0.05
    return m

def chrome(name='Chrome', color=(0.9, 0.9, 0.92), rough=0.08): return mat(name, color, metal=1.0, rough=rough)
def brass(name='Brass'): return mat(name, (0.95, 0.70, 0.36), metal=1.0, rough=0.16)

def pocket_mat(i, lbl):
    m = bpy.data.materials.new(f'P{i:02d}'); nt, b = lib2._bsdf(m); c = PCOL[colour_of(lbl)]
    b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = 0.35
    b.inputs['Coat Weight'].default_value = 0.45; b.inputs['Coat Roughness'].default_value = 0.08
    glow = {'R': (1.0, 0.03, 0.02), 'B': (0.7, 0.75, 0.85), 'G': (0.05, 1.0, 0.25)}[colour_of(lbl)]
    b.inputs['Emission Color'].default_value = (*glow, 1); b.inputs['Emission Strength'].default_value = 0.0
    return m

def felt(name='Felt', layout=False, tint=(0.018, 0.15, 0.055)):
    m = pbr(name, 'scuba_suede', 0.25, tint=tint, rough_mul=1.0, bump=0.4)
    nt, b = lib2._bsdf(m); b.inputs['Sheen Weight'].default_value = 0.15; b.inputs['Sheen Tint'].default_value = (0.5, 0.9, 0.6, 1)
    if layout:
        L = nt.links; src = b.inputs['Base Color'].links[0].from_socket
        uv = nt.nodes.new('ShaderNodeTexCoord'); im = nt.nodes.new('ShaderNodeTexImage')
        im.image = bpy.data.images.load(os.path.join(TEX, 'layout.png'), check_existing=True); im.interpolation = 'Cubic'
        L.new(uv.outputs['UV'], im.inputs['Vector'])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        L.new(im.outputs['Alpha'], mx.inputs['Factor']); L.new(src, mx.inputs['A']); L.new(im.outputs['Color'], mx.inputs['B'])
        L.new(mx.outputs['Result'], b.inputs['Base Color'])
    return m

def glow(name, color, strength): return emission(name, color, strength)

# ---------------------------------------------------------------- geometry helpers
def lathe(name, prof, m, seg=128, c='Scene', smooth_all=True):
    """revolve [(r, z), ...] around Z"""
    me = bpy.data.meshes.new(name); bm = bmesh.new(); rows = []
    for i in range(seg):
        a = 2 * math.pi * i / seg; ca, sa = math.cos(a), math.sin(a)
        rows.append([bm.verts.new((r * ca, r * sa, z)) for r, z in prof])
    for i in range(seg):
        A, B = rows[i], rows[(i + 1) % seg]
        for j in range(len(prof) - 1):
            if prof[j][0] < 1e-6 and prof[j + 1][0] < 1e-6: continue
            bm.faces.new((A[j], B[j], B[j + 1], A[j + 1]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = smooth_all
    ob = bpy.data.objects.new(name, me); link(ob, c)
    if m: me.materials.append(m)
    return ob

def sector(name, r0, r1, a0, a1, zf, m, nr=4, na=6, c='Scene'):
    """annular sector surface, z = zf(r)"""
    me = bpy.data.meshes.new(name); bm = bmesh.new(); G = []
    for i in range(na + 1):
        a = a0 + (a1 - a0) * i / na; G.append([bm.verts.new(((r0 + (r1 - r0) * j / nr) * math.cos(a), (r0 + (r1 - r0) * j / nr) * math.sin(a),
                                                           zf(r0 + (r1 - r0) * j / nr))) for j in range(nr + 1)])
    for i in range(na):
        for j in range(nr): bm.faces.new((G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1]))
    bm.normal_update(); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); link(ob, c); me.materials.append(m)
    if ob.data.polygons[0].normal.z < 0:
        try: ob.data.flip_normals()
        except Exception: pass
    return ob

def uvsphere(name, r, loc, m, c='Scene'):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=r)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); ob.location = loc; link(ob, c); me.materials.append(m); return ob

# ---------------------------------------------------------------- the wheel
def z_numring(r): return 0.031 + (r - 0.245) * -0.10     # number ring slopes down outward
def z_cone(r): return 0.03 + max(0.0, (0.19 - r)) * 0.22

class Wheel: pass

def wheel(loc=(0, 0, 0), numbers=True):
    W = Wheel(); W.mats = []
    root = bpy.data.objects.new('WheelRoot', None); link(root); root.location = loc
    rotor = bpy.data.objects.new('Rotor', None); link(rotor); rotor.parent = root; W.root, W.rotor = root, rotor
    wd = wood(); ch = chrome(); gold = brass()
    # stator bowl: outer skirt, rim, ball-track wall, sloped track down to the rotor
    st = lathe('Stator', [(0.47, -0.02), (0.47, 0.095), (0.462, 0.112), (0.445, 0.118), (0.410, 0.116), (0.400, 0.104),
                          (0.396, 0.080), (0.392, 0.074), (0.36, 0.062), (0.32, 0.048), (0.302, 0.043), (0.300, 0.0)], wd)
    st.parent = root
    for k in range(8):                                    # chrome diamond deflectors on the track slope
        a = k * math.pi / 4 + 0.2; r = 0.345
        d = box(f'Defl{k}', (0.010, 0.026, 0.006), (r * math.cos(a), r * math.sin(a), 0.058), ch, 0.002,
                rot=(0, math.radians(-14), a)); d.parent = root
        d.rotation_euler = Euler((0, 0, a)); d.rotation_euler.rotate_axis('Y', math.radians(14))
    # rotor parts (all parented to the spinning empty)
    band = lathe('RotorBand', [(0.300, 0.0), (0.300, 0.026), (0.296, 0.030), (0.292, 0.026)], gold); band.parent = rotor
    for i, lbl in enumerate(ORDER):
        m = pocket_mat(i, lbl); W.mats.append(m); a = pocket_angle(i)
        s = sector(f'Num{i:02d}', 0.247, 0.292, a - STEP / 2, a + STEP / 2, z_numring, m); s.parent = rotor
        p = sector(f'Pkt{i:02d}', 0.180, 0.247, a - STEP / 2, a + STEP / 2, lambda r: 0.018 + (r - 0.18) * 0.03, m); p.parent = rotor
        if numbers:
            t = text(f'T{i:02d}', lbl, 0.026, (0, 0, 0), mat('NumInk', (0.95, 0.92, 0.82), rough=0.3), rot=(0, 0, 0),
                     font=r'C:\Windows\Fonts\georgiab.ttf'); t.parent = rotor
            r = 0.2695; t.location = (r * math.cos(a), r * math.sin(a), z_numring(r) + 0.0012)
            t.rotation_euler = Euler((0, 0, a - math.pi / 2)); t.rotation_euler.rotate_axis('X', math.radians(5.7))
        fa = a + STEP / 2                                  # fret between pockets
        f = box(f'Fret{i:02d}', (0.066, 0.0026, 0.013), (0.214 * math.cos(fa), 0.214 * math.sin(fa), 0.026), ch, 0.0009,
                rot=(0, 0, fa)); f.parent = rotor
    for rr, zz in ((0.181, 0.022), (0.247, 0.033)):
        t_ = torus(f'Sep{rr}', rr, 0.0028, (0, 0, zz), ch, seg=128, mseg=8); t_.parent = rotor
    pw = lathe('PocketWall', [(0.247, 0.017), (0.247, 0.0315)], wd, seg=152); pw.parent = rotor
    cone = lathe('Cone', [(0.182, 0.020), (0.15, 0.030), (0.10, 0.045), (0.06, 0.056), (0.035, 0.060), (0.0, 0.061)], wd); cone.parent = rotor
    tur = cyl('TurretBase', 0.032, 0.012, (0, 0, 0.066), ch, seg=48); tur.parent = rotor
    post = cyl('TurretPost', 0.009, 0.075, (0, 0, 0.105), ch, seg=32); post.parent = rotor
    top = uvsphere('TurretTop', 0.014, (0, 0, 0.145), ch); top.parent = rotor
    for k in range(4):
        a = k * math.pi / 2; arm = cyl(f'Arm{k}', 0.0045, 0.11, (0.055 * math.cos(a), 0.055 * math.sin(a), 0.112), ch, seg=16,
                                        rot=(0, math.pi / 2, a)); arm.parent = rotor
        kn = uvsphere(f'Knob{k}', 0.010, (0.11 * math.cos(a), 0.11 * math.sin(a), 0.112), ch); kn.parent = rotor
    W.ball = uvsphere('Ball', BALL_R, (R_TRACK, 0, Z_TRACK), mat('BallMat', (0.93, 0.93, 0.9), rough=0.12, coat=1.0))
    W.ball.parent = root
    return W

def spin_rotor(W, f0, f1, rev_per_s=0.45, a0=0.0):
    w = -rev_per_s * 2 * math.pi / 30          # rotor turns clockwise, the ball runs the other way
    W.rotor.rotation_euler = (0, 0, a0 + w * f0); W.rotor.keyframe_insert('rotation_euler', frame=f0, index=2)
    W.rotor.rotation_euler = (0, 0, a0 + w * f1); W.rotor.keyframe_insert('rotation_euler', frame=f1, index=2)
    linear(W.rotor); return lambda f: a0 + w * f

def ball_run(W, rot, f0, f1, land=None, pocket=None, w0=2.1, w1=0.9):
    """keyed per frame. ball circles the track (counter to the rotor), slows, drops at land-40, rattles, settles in `pocket`
    (rotor index) at frame `land`. land=None -> it just circles. Angles solved backwards so it lands exactly."""
    wf0, wf1 = w0 * 2 * math.pi / 30, w1 * 2 * math.pi / 30
    dropf = (land - 38) if land else f1 + 1
    def wspeed(f):                                   # rad/frame, ball runs +angle (counter-clockwise) vs rotor clockwise
        k = min(1.0, max(0.0, (f - f0) / max(1, (dropf - f0))))
        return wf0 + (wf1 - wf0) * k
    ang = {}; a = 0.0
    for f in range(f0, (land or f1) + 1): ang[f] = a; a += wspeed(f) if f < dropf else wspeed(dropf) * max(0.0, 1 - (f - dropf) / 38) ** 1.6
    off = 0.0
    if land:
        target = rot(land) + pocket_angle(pocket)
        off = target - ang[land]
    for f in range(f0, f1 + 1):
        if land is None or f < dropf:
            th = ang[f] + off; r = R_TRACK; z = Z_TRACK
        elif f < land:
            k = (f - dropf) / (land - dropf); th = ang[f] + off
            # spiral in over the deflectors, then bounce across the frets and lock into the pocket
            r = R_TRACK + (R_POCKET - R_TRACK) * min(1, k * 1.25) ** 0.8
            z0 = Z_TRACK + (Z_POCKET + BALL_R - Z_TRACK) * min(1, k * 1.25)
            hop = 0.0
            if k > 0.35: hop = 0.014 * abs(math.sin((k - 0.35) * 3 * math.pi)) * (1 - k) * 2.2
            z = z0 + hop
            if k > 0.8: th = th + (rot(f) + pocket_angle(pocket) - th) * ((k - 0.8) / 0.2) ** 2
        else:
            th = rot(f) + pocket_angle(pocket); r = R_POCKET; z = Z_POCKET + BALL_R
        W.ball.location = (r * math.cos(th), r * math.sin(th), z); W.ball.keyframe_insert('location', frame=f)
    linear(W.ball)

def glow_pockets(W, idxs, f_on, f_off=None, s=2.5, ramp=4):
    for i in idxs:
        m = W.mats[i]; b = m.node_tree.nodes['Principled BSDF']; inp = b.inputs['Emission Strength']
        inp.default_value = 0.0; inp.keyframe_insert('default_value', frame=max(1, f_on - ramp))
        inp.default_value = s; inp.keyframe_insert('default_value', frame=f_on)
        if f_off:
            inp.default_value = s; inp.keyframe_insert('default_value', frame=f_off)
            inp.default_value = 0.0; inp.keyframe_insert('default_value', frame=f_off + ramp)

# ---------------------------------------------------------------- chips
CHIP_R = 0.0195; CHIP_H = 0.0034
CHIPCOL = {'10': (0.02, 0.06, 0.40), '100': (0.012, 0.012, 0.014), '25': (0.02, 0.22, 0.06), '5': (0.42, 0.01, 0.02), '1': (0.75, 0.75, 0.72)}
_chipmesh = {}
def chip_mesh(den):
    if den in _chipmesh: return _chipmesh[den]
    me = bpy.data.meshes.new('chip' + den); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=64, radius1=CHIP_R, radius2=CHIP_R, depth=CHIP_H)
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6], offset=0.0006, segments=2, affect='EDGES')
    bm.normal_update()
    for fc in bm.faces: fc.material_index = 0 if abs(fc.normal.z) > 0.95 else 1
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = p.material_index == 1
    # top face: chip art projected from object XY
    m0 = bpy.data.materials.new('ChipTop' + den); nt, b = lib2._bsdf(m0); L = nt.links
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / (2 * CHIP_R), 1 / (2 * CHIP_R), 1); mp.inputs['Location'].default_value = (0.5, 0.5, 0)
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    im = nt.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(os.path.join(TEX, f'chip_{den}.png'), check_existing=True)
    im.extension = 'CLIP'; L.new(mp.outputs['Vector'], im.inputs['Vector']); L.new(im.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.42; b.inputs['Coat Weight'].default_value = 0.3; b.inputs['Coat Roughness'].default_value = 0.2
    # edge: base colour with 6 white inserts (radial gradient = angle)
    m1 = bpy.data.materials.new('ChipSide' + den); nt, b = lib2._bsdf(m1); L = nt.links
    tc = nt.nodes.new('ShaderNodeTexCoord'); gr = nt.nodes.new('ShaderNodeTexGradient'); gr.gradient_type = 'RADIAL'
    L.new(tc.outputs['Object'], gr.inputs['Vector'])
    mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 6.0; L.new(gr.outputs['Fac'], mu.inputs[0])
    fr = nt.nodes.new('ShaderNodeMath'); fr.operation = 'FRACT'; L.new(mu.outputs[0], fr.inputs[0])
    lt = nt.nodes.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = 0.1; L.new(fr.outputs[0], lt.inputs[0])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L.new(lt.outputs[0], mx.inputs['Factor'])
    mx.inputs['A'].default_value = (*CHIPCOL[den], 1)
    mx.inputs['B'].default_value = (0.85, 0.85, 0.82, 1) if den != '1' else (0.05, 0.12, 0.5, 1)
    L.new(mx.outputs['Result'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.5
    me.materials.append(m0); me.materials.append(m1)
    _chipmesh[den] = me; return me

def chip(den, loc, rz=None, c='Chips'):
    ob = bpy.data.objects.new('chip', chip_mesh(den)); ob.location = loc
    ob.rotation_euler = (0, 0, random.uniform(0, 6.283) if rz is None else rz); link(ob, c); return ob

def stack(den, n, x, y, z0=0.0, jit=0.0007):
    return [chip(den, (x + random.uniform(-jit, jit), y + random.uniform(-jit, jit), z0 + CHIP_H / 2 + k * CHIP_H)) for k in range(n)]

def key_loc(ob, f, loc=None, interp=None):
    if loc is not None: ob.location = loc
    ob.keyframe_insert('location', frame=f)

def drop_in(chips, f0, every=1.0, h=0.06):
    """chips fall onto their stack one after another"""
    for k, c in enumerate(chips):
        fa = int(f0 + k * every); end = c.location.copy()
        c.location = end + Vector((0, 0, h)); c.keyframe_insert('location', frame=max(1, fa - 5)); c.keyframe_insert('location', frame=1)
        c.location = end; c.keyframe_insert('location', frame=fa)
        c.scale = (0, 0, 0); c.keyframe_insert('scale', frame=max(1, fa - 6)); c.keyframe_insert('scale', frame=1)
        c.scale = (1, 1, 1); c.keyframe_insert('scale', frame=max(1, fa - 5))

def slide_away(chips, f0, d=(0, 0.9, 0), dur=18, vanish=True):
    for c in chips:
        p = c.location.copy(); c.keyframe_insert('location', frame=f0)
        c.location = p + Vector(d); c.keyframe_insert('location', frame=f0 + dur)
        if vanish:
            c.keyframe_insert('scale', frame=f0 + dur - 1); c.scale = (0, 0, 0); c.keyframe_insert('scale', frame=f0 + dur)

# ---------------------------------------------------------------- table, room, light
LAY_W, LAY_H = 2.0, 2.0 * 1700 / 4096
def layout_xy(px, py): return ((px / 4096 - 0.5) * LAY_W, (0.5 - py / 1700) * LAY_H)
RED_XY = layout_xy(1770, 1475); BLACK_XY = layout_xy(2270, 1475)

def table(with_layout=True, size=(6, 5)):
    f = felt('Felt'); pl = box('FeltBig', (size[0], size[1], 0.02), (0, 0, -0.0101), f)
    if with_layout:
        me = bpy.data.meshes.new('Layout'); bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
        uvl = bm.loops.layers.uv.new()
        for fc in bm.faces:
            for lp in fc.loops: lp[uvl].uv = (lp.vert.co.x + 0.5, lp.vert.co.y + 0.5)
        for v in bm.verts: v.co.x *= LAY_W; v.co.y *= LAY_H
        bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new('Layout', me); ob.location = (0, 0, 0.0004); link(ob)
        me.materials.append(felt('FeltLayout', layout=True))
    return pl

def bokeh_lights(n=70, center=(0, 0, 0), rmin=3.0, rmax=9.0, zr=(0.4, 3.5), seed=5, sector=(0, 360), strength=5):
    random.seed(seed)
    cols = [(1.0, 0.62, 0.25), (1.0, 0.75, 0.4), (1.0, 0.25, 0.25), (0.7, 0.3, 1.0), (1.0, 0.85, 0.55), (0.3, 0.6, 1.0)]
    for k in range(n):
        a = math.radians(random.uniform(*sector)); r = random.uniform(rmin, rmax)
        c = random.choice(cols); m = emission(f'Bok{k % 6}', c, strength)
        uvsphere(f'Bok{k}', random.uniform(0.015, 0.04), (center[0] + r * math.cos(a), center[1] + r * math.sin(a), random.uniform(*zr)), m, c='BG')

def table_lamp(loc=(0, 0, 1.6), power=260, size=(1.4, 0.8), color=(1.0, 0.80, 0.58)):
    return area('TableLamp', loc, size[0], power * 0.55, color, size_y=size[1], shape='RECTANGLE')

def casino_world(hdri='colorful_studio', strength=0.35, rot=0.0, cam=0.10):
    """HDRI lights + reflects at full strength; the camera sees it dimmed (a dark room behind the table)"""
    world_hdri(hdri, strength, rot)
    nt = bpy.context.scene.world.node_tree; out = [n for n in nt.nodes if n.type == 'OUTPUT_WORLD'][0]
    src = out.inputs['Surface'].links[0].from_socket
    lp = nt.nodes.new('ShaderNodeLightPath'); dim = nt.nodes.new('ShaderNodeBackground'); dim.inputs['Color'].default_value = (0, 0, 0, 1)
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = 0
    nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); nt.links.new(src, mx.inputs[1])
    env = [n for n in nt.nodes if n.type == 'TEX_ENVIRONMENT'][0]
    nt.links.new(env.outputs['Color'], dim.inputs['Color']); dim.inputs['Strength'].default_value = strength * cam
    nt.links.new(dim.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])

def dof(cam, dist, fstop):
    cam.data.dof.use_dof = True; cam.data.dof.focus_distance = dist; cam.data.dof.aperture_fstop = fstop

def chandelier(loc, scale=1.0, asset='Chandelier_01'):
    try:
        root, obs = ph_model(asset, loc, scale=scale); return root
    except Exception as e:
        print('chandelier fail', e); return None

# ---------------------------------------------------------------- slot machines
def slot_machine(k, x, y, face, seed):
    """cabinet facing +X (face=1) or -X (face=-1) at (x, y)"""
    rz = math.pi / 2 * face                       # screens face +Y (face=1) or -Y (face=-1), toward an aisle
    root = bpy.data.objects.new(f'Slot{k}', None); link(root, 'Slots'); root.location = (x, y, 0); root.rotation_euler = (0, 0, rz)
    body = mat('SlotBody', (0.05, 0.04, 0.06), metal=0.6, rough=0.3)
    hues = [(1.0, 0.15, 0.45), (0.2, 0.75, 1.0), (1.0, 0.7, 0.15), (0.65, 0.25, 1.0)]
    led = emission(f'SlotLED{seed % 4}', hues[seed % 4], 9)
    parts = [box('cab', (0.6, 0.62, 1.25), (0, 0, 0.625), body, 0.02, 'Slots'),
             box('ledL', (0.03, 0.03, 1.2), (0.30, 0.31, 0.66), led, 0, 'Slots'), box('ledR', (0.03, 0.03, 1.2), (0.30, -0.31, 0.66), led, 0, 'Slots'),
             box('topper', (0.5, 0.6, 0.36), (0.02, 0, 1.45), emission(f'Top{seed % 4}', hues[seed % 4], 1.5), 0.03, 'Slots'),
             box('deck', (0.36, 0.6, 0.05), (0.35, 0, 0.82), body, 0.01, 'Slots')]
    scr = bpy.data.meshes.new('scr'); bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5); uvl = bm.loops.layers.uv.new()
    for fc in bm.faces:
        for lp in fc.loops: lp[uvl].uv = (lp.vert.co.x + 0.5, lp.vert.co.y + 0.5)
    for v in bm.verts: v.co.x *= 0.48; v.co.y *= 0.64
    bm.to_mesh(me := scr); bm.free()
    so = bpy.data.objects.new('screen', scr); link(so, 'Slots'); so.location = (0.311, 0, 1.05); so.rotation_euler = (math.pi / 2, 0, math.pi / 2)
    sm = bpy.data.materials.new(f'Scr{seed}'); sm.use_nodes = True; nt = sm.node_tree; nt.nodes.clear()
    tc = nt.nodes.new('ShaderNodeTexCoord'); im = nt.nodes.new('ShaderNodeTexImage')
    im.image = bpy.data.images.load(os.path.join(TEX, f'slot_{seed % 8}.png'), check_existing=True)
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Strength'].default_value = 0.9; o = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(tc.outputs['UV'], im.inputs['Vector']); nt.links.new(im.outputs['Color'], e.inputs['Color']); nt.links.new(e.outputs[0], o.inputs[0])
    scr.materials.append(sm); parts.append(so)
    for p in parts: p.parent = root
    return root

# ================================================================= SHOTS
def base(frames, samples=160, blur=True, exposure=0.0):
    sc = setup(frames, samples=samples, blur=blur, exposure=exposure, look='AgX - Punchy')
    sc.render.motion_blur_shutter = 0.5
    return sc

def C01():   # hook: low macro of the wheel racing, ball streaking on the track
    sc = base(DUR['C01']); casino_world(strength=0.4); table(False)
    W = wheel(); rot = spin_rotor(W, 1, DUR['C01'], 0.55); ball_run(W, rot, 1, DUR['C01'], w0=2.4, w1=1.9)
    table_lamp((0.1, -0.2, 1.3), 160); spot('Rim', (-0.9, 1.2, 0.5), 60, 30, (1.0, 0.7, 0.45), r=0.1).rotation_euler = (math.radians(70), 0, math.radians(215))
    bokeh_lights(80, rmin=2.5, rmax=7, zr=(0.2, 2.2), sector=(30, 150))
    chandelier((0.8, 4.0, 2.4), 1.0)
    cam = camera(55, (0.01, 100)); dof(cam, 0.62, 2.0)
    key_cam(cam, 1, (0.05, -0.78, 0.24), (0.0, 0.12, 0.05)); key_cam(cam, DUR['C01'], (0.02, -0.56, 0.18), (0.0, 0.10, 0.06))
    shake(cam, 1, DUR['C01'], amp=0.002, rot=0.002, freq=0.4, decay=False)
    return sc

def C02():   # $1,000: five stacks of twenty $10 chips slide onto the felt
    sc = base(DUR['C02']); casino_world(strength=0.35); table(True)
    table_lamp((0, -0.3, 1.4), 220); bokeh_lights(60, center=(0, 0, 0), rmin=2.5, rmax=7, zr=(0.3, 2.5), sector=(40, 140))
    cx, cy = RED_XY[0] - 0.05, RED_XY[1] - 0.16
    for s in range(5):
        ch = stack('10', 20, cx + (s - 2) * 0.043, cy)
        for c in ch:
            p = c.location.copy(); c.location = p + Vector((0, -0.30, 0)); c.keyframe_insert('location', frame=1)
            c.location = p; c.keyframe_insert('location', frame=14 + s * 2)
    cam = camera(65, (0.01, 100)); dof(cam, 0.48, 2.8)
    key_cam(cam, 1, (cx + 0.10, cy - 0.40, 0.20), (cx, cy, 0.03)); key_cam(cam, DUR['C02'], (cx + 0.06, cy - 0.36, 0.18), (cx, cy, 0.035))
    return sc

def C03():   # $10 on red: one chip dropped onto the red diamond
    sc = base(DUR['C03']); casino_world(strength=0.35); table(True)
    table_lamp((0, -0.2, 1.4), 220); bokeh_lights(50, rmin=2.5, rmax=7, zr=(0.3, 2.5), sector=(40, 140))
    x, y = RED_XY
    c = chip('10', (x, y, CHIP_H / 2), rz=0.4)
    c.location = (x - 0.05, y - 0.12, 0.07); c.rotation_euler = (0.5, 0.2, 0.4); c.keyframe_insert('location', frame=1); c.keyframe_insert('rotation_euler', frame=1)
    c.location = (x, y, CHIP_H / 2 + 0.006); c.rotation_euler = (0.05, 0, 0.6); c.keyframe_insert('location', frame=12); c.keyframe_insert('rotation_euler', frame=12)
    c.location = (x, y, CHIP_H / 2); c.rotation_euler = (0, 0, 0.62); c.keyframe_insert('location', frame=16); c.keyframe_insert('rotation_euler', frame=16)
    stack('100', 3, x + 0.30, y + 0.05)                      # someone's chips on BLACK side for depth
    cam = camera(50, (0.01, 100)); dof(cam, 0.36, 2.2)
    key_cam(cam, 1, (x + 0.02, y - 0.30, 0.22), (x, y, 0.0)); key_cam(cam, DUR['C03'], (x + 0.02, y - 0.24, 0.19), (x, y + 0.01, 0.0))
    return sc

def C04():   # nearly half the wheel is red: top-down, reds glow
    sc = base(DUR['C04']); casino_world(strength=0.3); table(False)
    W = wheel(); rot = spin_rotor(W, 1, DUR['C04'], 0.12); W.ball.hide_render = True
    reds = [i for i, l in enumerate(ORDER) if colour_of(l) == 'R']; glow_pockets(W, reds, 10, None, 0.5, 8)
    table_lamp((0, 0, 1.5), 200, (1.0, 1.0)); bokeh_lights(30, rmin=1.2, rmax=3, zr=(-0.5, 0.0))
    cam = camera(40, (0.01, 100)); dof(cam, 1.25, 5.6)
    key_cam(cam, 1, (0, -0.05, 1.32), (0, 0, 0.03), roll=0.0); key_cam(cam, DUR['C04'], (0, -0.04, 1.18), (0, 0, 0.03), roll=0.08)
    return sc

def C05():   # count: 18 red (one by one) then 18 black
    sc = base(DUR['C05']); casino_world(strength=0.3); table(False)
    W = wheel(); W.ball.hide_render = True
    W.rotor.rotation_euler = (0, 0, 0.3)
    reds = [i for i, l in enumerate(ORDER) if colour_of(l) == 'R']; blacks = [i for i, l in enumerate(ORDER) if colour_of(l) == 'B']
    reds.sort(key=lambda i: int(ORDER[i])); blacks.sort(key=lambda i: int(ORDER[i]))
    for k, i in enumerate(reds): glow_pockets(W, [i], 30 + int(k * 1.1), 64, 0.6, 2)      # VO "Eighteen red" @12.42 -> shot f31
    for k, i in enumerate(blacks): glow_pockets(W, [i], 64 + int(k * 0.9), None, 1.4, 2)   # "black" @13.6 -> f66
    table_lamp((0, 0, 1.5), 200, (1.0, 1.0))
    cam = camera(40, (0.01, 100)); dof(cam, 1.1, 5.6)
    key_cam(cam, 1, (0, -0.02, 1.10), (0, 0, 0.03)); key_cam(cam, DUR['C05'], (0, -0.02, 1.02), (0, 0, 0.03), roll=0.05)
    return sc

def C06():   # two green pockets: macro push to 0, drift to 00
    sc = base(DUR['C06']); casino_world(strength=0.35); table(False)
    W = wheel(); W.ball.hide_render = True; W.rotor.rotation_euler = (0, 0, math.radians(-80))
    greens = [0, 19]; glow_pockets(W, greens, 22, None, 3.0, 10)
    table_lamp((0, -0.2, 1.3), 180); bokeh_lights(70, rmin=2.0, rmax=6, zr=(0.2, 2.0), sector=(20, 160))
    def wp(i, r=0.235, z=0.03):
        a = pocket_angle(i) + W.rotor.rotation_euler.z; return Vector((r * math.cos(a), r * math.sin(a), z))
    p0, p1 = wp(0), wp(19)
    cam = camera(60, (0.005, 100)); dof(cam, 0.30, 2.0)
    key_cam(cam, 1, tuple(p0 + (p0.normalized() * 0.32) + Vector((0, 0, 0.17))), tuple(p0))
    key_cam(cam, 50, tuple(p0 + (p0.normalized() * 0.20) + Vector((0, 0, 0.12))), tuple(p0))
    key_cam(cam, DUR['C06'], tuple(p1 + (p1.normalized() * 0.22) + Vector((0, 0, 0.13))), tuple(p1))
    return sc

def C07():   # ball drops into green 0
    sc = base(DUR['C07']); casino_world(strength=0.35); table(False)
    W = wheel(); rot = spin_rotor(W, 1, DUR['C07'], 0.30, a0=0.0)
    ball_run(W, rot, 1, DUR['C07'], land=52, pocket=0, w0=1.3, w1=0.75); glow_pockets(W, [0], 56, None, 2.4, 6)
    table_lamp((0, -0.2, 1.3), 170); bokeh_lights(70, rmin=2.0, rmax=6, zr=(0.2, 2.0), sector=(20, 160))
    # camera rides along with the rotor so the landing pocket stays framed
    for f in (1, 30, 52, DUR['C07']):
        a = rot(min(f, 52)) + pocket_angle(0) + math.radians(-18)
        tgt = Vector((R_POCKET * math.cos(a), R_POCKET * math.sin(a), 0.03))
        camp = tgt + Vector((math.cos(a), math.sin(a), 0)) * (0.30 if f < 52 else 0.24) + Vector((0, 0, 0.16 if f < 52 else 0.12))
        key_cam(cam if f > 1 else (cam := camera(58, (0.005, 100))), f, tuple(camp), tuple(tgt))
    dof(cam, 0.30, 2.4)
    return sc

def C08():   # 1 of every 19: a stack of 19 $1 chips; the house's green chip slides out of the middle
    sc = base(DUR['C08']); casino_world(strength=0.35); table(True)
    table_lamp((0, -0.2, 1.4), 220); bokeh_lights(50, rmin=2.5, rmax=7, zr=(0.3, 2.5), sector=(40, 140))
    x, y = RED_XY[0] + 0.05, RED_XY[1] + 0.10; random.seed(19)
    chips = []
    for k in range(19):
        den = '25' if k == 9 else '1'
        chips.append(chip(den, (x + random.uniform(-0.0006, 0.0006), y + random.uniform(-0.0006, 0.0006), CHIP_H / 2 + k * CHIP_H)))
    h = chips[9]; hp = h.location.copy()
    h.keyframe_insert('location', frame=44); h.location = hp + Vector((0.02, 0.10, 0)); h.keyframe_insert('location', frame=54)
    h.location = hp + Vector((0.05, 0.60, -CHIP_H * 9)); h.keyframe_insert('location', frame=80)
    for c in chips[10:]:                          # the chips above settle down one slot
        c.keyframe_insert('location', frame=54); c.location.z -= CHIP_H; c.keyframe_insert('location', frame=59)
    stack('1', 19, x - 0.07, y + 0.05); stack('1', 19, x + 0.075, y + 0.07)     # the same bet, again and again
    cam = camera(55, (0.01, 100)); dof(cam, 0.30, 2.8)
    key_cam(cam, 1, (x - 0.05, y - 0.27, 0.07), (x, y, 0.035)); key_cam(cam, DUR['C08'], (x + 0.03, y - 0.33, 0.12), (x + 0.01, y + 0.08, 0.03))
    return sc

def C09():   # bankroll line: $1,000 drifts to $0, never reaching $2,000
    sc = base(DUR['C09'], samples=128); world_color((0.004, 0.006, 0.006), 1.0); table(False, size=(8, 8))
    random.seed(11); bal = 100; pts = []; n = 0
    while bal > 0 and n < 4000:
        bal += 1 if random.random() < 18 / 38 else -1; n += 1
        if n % 8 == 0: pts.append(bal)
    pts.append(0)
    L = 1.6; H = 0.30                                    # 1.6 m of time, $2000 = 0.6 m above $0
    P = [(-0.8 + L * i / (len(pts) - 1), 0.0, 0.02 + H * p / 100) for i, p in enumerate(pts)]
    line = tube('Bankroll', P, 0.0045, emission('LineGlow', (1.0, 0.12, 0.05), 7), res=2)
    line.data.bevel_factor_end = 0.0; line.data.keyframe_insert('bevel_factor_end', frame=8)
    line.data.bevel_factor_end = 1.0; line.data.keyframe_insert('bevel_factor_end', frame=150)
    goal = emission('GoalGlow', (1.0, 0.62, 0.12), 2.5)
    for k in range(40):
        box(f'goal{k}', (0.022, 0.003, 0.003), (-0.8 + k * 0.041, 0.0, 0.02 + H * 2), goal)
    base_l = emission('Axis', (0.6, 0.6, 0.65), 2.0); box('zero', (1.62, 0.002, 0.002), (0, 0, 0.02), base_l)
    ink = emission('Ink', (0.95, 0.95, 0.95), 1.5)
    text('t2000', '$2,000 GOAL', 0.075, (-0.62, 0.0, 0.05 + H * 2), goal, rot=(math.pi / 2, 0, 0), align='LEFT')
    text('t1000', '$1,000 START', 0.06, (-0.78, 0.0, 0.07 + H), ink, rot=(math.pi / 2, 0, 0), align='LEFT')
    text('t0', '$0', 0.075, (0.62, 0.0, 0.045), emission('Zero', (1.0, 0.12, 0.05), 3), rot=(math.pi / 2, 0, 0), align='LEFT')
    cam = camera(32, (0.01, 100))
    key_cam(cam, 1, (-0.55, -1.25, 0.42), (-0.25, 0.0, 0.30)); key_cam(cam, DUR['C09'], (0.15, -1.45, 0.40), (0.0, 0.0, 0.26))
    return sc

MART = [1, 2, 4, 8, 16, 32]
def mart_stacks(f_build=None):
    xs = [-0.30 + k * 0.10 for k in range(6)]; y = RED_XY[1] + 0.20; S = []
    for k, n in enumerate(MART):
        s = stack('10', n, xs[k], y); S.append(s)
        if f_build: drop_in(s, f_build + k * 14, every=0.35, h=0.05)
    return S, xs, y

def C10():   # double after every loss: stacks 1-2-4-8-16-32 rise
    sc = base(DUR['C10']); casino_world(strength=0.35); table(True)
    table_lamp((0, -0.1, 1.4), 220); bokeh_lights(50, rmin=2.5, rmax=7, zr=(0.3, 2.5), sector=(40, 140))
    S, xs, y = mart_stacks(f_build=6)
    cam = camera(50, (0.01, 100)); dof(cam, 0.32, 2.8)
    key_cam(cam, 1, (xs[0] - 0.02, y - 0.30, 0.07), (xs[0] + 0.03, y, 0.02))
    for k in range(6):                            # follow the stack being built
        h = MART[k] * CHIP_H; key_cam(cam, 6 + 14 * k + 10, (xs[k] + 0.03, y - 0.30 - h * 0.8, 0.06 + h * 0.6), (xs[k] + 0.02, y, 0.012 + h * 0.5))
    key_cam(cam, DUR['C10'], (xs[5] + 0.01, y - 0.42, 0.16), (xs[4], y, 0.06))
    return sc

def C11():   # six misses: each stack is raked; $370 left vs a $640 ghost stack
    sc = base(DUR['C11']); casino_world(strength=0.35); table(True)
    table_lamp((0, -0.1, 1.4), 220); bokeh_lights(50, rmin=2.5, rmax=7, zr=(0.3, 2.5), sector=(40, 140))
    S, xs, y = mart_stacks()
    for k, s in enumerate(S): slide_away(s, 8 + k * 14, d=(0, 0.8, 0), dur=14)
    left = []
    for j, n in enumerate((20, 17)): left += stack('10', n, 0.36 + j * 0.043, y - 0.05)
    ghost = bpy.data.materials.new('Ghost'); ghost.use_nodes = True; nt = ghost.node_tree; nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (1.0, 0.25, 0.2, 1); e.inputs['Strength'].default_value = 1.5
    t = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = 0.25
    o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(t.outputs[0], mx.inputs[1]); nt.links.new(e.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs[0])
    g = cyl('Ghost64', CHIP_R, 64 * CHIP_H, (0.20, y, 64 * CHIP_H / 2), ghost, seg=64)
    g.scale = (1, 1, 0); g.keyframe_insert('scale', frame=100); g.scale = (1, 1, 1); g.keyframe_insert('scale', frame=128)
    g.location.z = 0; g.keyframe_insert('location', frame=100); g.location.z = 64 * CHIP_H / 2; g.keyframe_insert('location', frame=128)
    cam = camera(42, (0.01, 100)); dof(cam, 0.62, 3.5)
    key_cam(cam, 1, (-0.05, y - 0.58, 0.14), (-0.05, y, 0.04)); key_cam(cam, 95, (0.12, y - 0.70, 0.16), (0.12, y, 0.06))
    key_cam(cam, DUR['C11'], (0.30, y - 0.62, 0.20), (0.28, y, 0.10))
    return sc

def C12():   # the thousand is gone: last chips swept, camera rises over empty felt
    sc = base(DUR['C12']); casino_world(strength=0.35); table(True)
    table_lamp((0, -0.1, 1.4), 220); bokeh_lights(50, rmin=2.5, rmax=7, zr=(0.3, 2.5), sector=(40, 140))
    y = RED_XY[1] + 0.20 - 0.05; left = []
    for j, n in enumerate((20, 17)): left += stack('10', n, 0.36 + j * 0.043, y)
    slide_away(left, 14, d=(-0.05, 0.85, 0), dur=16)
    cam = camera(40, (0.01, 100)); dof(cam, 0.6, 5.6)
    key_cam(cam, 1, (0.40, y - 0.50, 0.16), (0.38, y, 0.04)); key_cam(cam, DUR['C12'], (0.30, y - 0.55, 0.85), (0.15, y + 0.15, 0.0))
    return sc

def C13():   # Monte Carlo 1913: black, 26 times in a row (ball hops black to black)
    sc = base(DUR['C13']); casino_world('dancing_hall', 0.55); table(False)
    W = wheel(); rot = spin_rotor(W, 1, DUR['C13'], 0.10)
    blacks = [i for i, l in enumerate(ORDER) if colour_of(l) == 'B']; random.seed(26)
    seq = [random.choice(blacks) for _ in range(26)]
    W.ball.parent = W.rotor
    for k, i in enumerate(seq):
        f = 12 + k * 4; a = pocket_angle(i)
        W.ball.location = (R_POCKET * math.cos(a), R_POCKET * math.sin(a), Z_POCKET + BALL_R)
        W.ball.keyframe_insert('location', frame=f)
        glow_pockets(W, [i], f, f + 3, 1.6, 1)
    ease(W.ball, 'CONSTANT')
    chandelier((0.2, 0.6, 1.9), 0.7, 'Chandelier_02'); table_lamp((0, 0, 1.6), 150, (1, 1), (1.0, 0.85, 0.65))
    cam = camera(36, (0.01, 100)); dof(cam, 1.0, 5.6)
    key_cam(cam, 1, (0, -0.55, 0.95), (0, 0, 0.02)); key_cam(cam, DUR['C13'], (0, -0.42, 0.80), (0, 0, 0.02), roll=0.05)
    return sc

def C14():   # gamblers bet red because it was "due" -> swept
    sc = base(DUR['C14']); casino_world('dancing_hall', 0.55); table(True)
    table_lamp((0, -0.1, 1.5), 180, color=(1.0, 0.85, 0.65)); chandelier((0.3, 1.2, 1.7), 0.7, 'Chandelier_02')
    x, y = RED_XY; random.seed(14); allc = []
    for k in range(9):
        den = random.choice(['100', '25', '5', '100']); n = random.randint(6, 18)
        allc += stack(den, n, x + random.uniform(-0.09, 0.09), y + random.uniform(-0.06, 0.06))
    slide_away(allc, 46, d=(0.0, 0.9, 0), dur=16)
    cam = camera(42, (0.01, 100)); dof(cam, 0.55, 3.5)
    key_cam(cam, 1, (x + 0.10, y - 0.48, 0.26), (x, y, 0.03)); key_cam(cam, DUR['C14'], (x + 0.04, y - 0.40, 0.30), (x, y + 0.06, 0.02))
    return sc

def C15():   # no memory: slow orbit, the ball circling forever
    sc = base(DUR['C15']); casino_world(strength=0.25); table(False)
    W = wheel(); rot = spin_rotor(W, 1, DUR['C15'], 0.35); ball_run(W, rot, 1, DUR['C15'], w0=1.6, w1=1.5)
    spot('Key', (0, 0, 1.5), 90, 40, (1.0, 0.8, 0.6), r=0.2); bokeh_lights(90, rmin=2.0, rmax=8, zr=(0.0, 2.5))
    cam = camera(45, (0.01, 100)); dof(cam, 0.9, 2.8)
    n = 6
    for k in range(n + 1):
        f = 1 + int((DUR['C15'] - 1) * k / n); a = math.radians(-90 + 70 * k / n)
        key_cam(cam, f, (0.85 * math.cos(a), 0.85 * math.sin(a), 0.42 - 0.08 * k / n), (0, 0, 0.05))
    linear(cam)
    return sc

def C16():   # no clocks, no windows: slot aisle pull-back
    sc = base(DUR['C16'], samples=192); world_color((0.0, 0.0, 0.0), 0.0)
    carpet = pbr('Carpet', 'dirty_carpet', 1.2, tint=(0.75, 0.22, 0.28), rough_mul=1.0)
    box('Floor', (30, 30, 0.02), (0, 0, -0.01), carpet)
    box('Ceil', (30, 30, 0.05), (0, 0, 3.6), mat('CeilM', (0.04, 0.03, 0.03), rough=0.6))
    wallm = mat('WallM', (0.08, 0.03, 0.04), rough=0.7)
    box('WallL', (30, 0.1, 3.6), (0, 6, 1.8), wallm); box('WallR', (30, 0.1, 3.6), (0, -6, 1.8), wallm); box('WallB', (0.1, 12, 3.6), (14, 0, 1.8), wallm)
    k = 0
    for side in (-1, 1):
        for row in range(2):
            for j in range(11):
                x = -2 + j * 0.66; y = side * (1.0 + row * 2.4)
                slot_machine(k, x, y, -side if row == 0 else side, k * 3 + row); k += 1
    for j in range(4):
        chandelier((-1 + j * 3.0, 0, 3.35), 1.0, 'Chandelier_01')
        for s in (-1, 1): point(f'Down{j}{s}', (-1 + j * 3.0, s * 2.2, 3.4), 120, (1.0, 0.75, 0.5), r=0.15)
    neon = emission('Neon', (1.0, 0.2, 0.55), 12)
    box('NeonL', (26, 0.04, 0.04), (0, 5.9, 3.2), neon); box('NeonR', (26, 0.04, 0.04), (0, -5.9, 3.2), neon)
    for j in range(6):
        try:
            r, _ = ph_model('bar_chair_round_01', (-0.4 + j * 1.32, -0.52, 0), (0, 0, random.uniform(-0.3, 0.3)))
        except Exception as e: print('chair', e)
    cam = camera(24, (0.05, 200)); dof(cam, 3.0, 8.0)
    key_cam(cam, 1, (-1.6, 0.0, 1.35), (3.0, 0.0, 1.2)); key_cam(cam, DUR['C16'], (-4.2, 0.0, 2.35), (3.0, 0.0, 0.9))
    return sc

SHOTS = {k: globals()[k] for k in DUR}
def build(shot):
    reset(); _chipmesh.clear(); random.seed(7); return SHOTS[shot]()

# 16:9 version: same scenes and camera paths, frame 1920x1080. Short side (now vertical) sees LAND_K x what the
# vertical cut saw across; LAND_FIX = per-shot (k, camera nudge toward/away from target) after test stills.
LAND_K = 1.15
LAND_FIX = {'C04': {'k': 1.0}, 'C05': {'k': 1.0}, 'C08': {'k': 0.8}, 'C09': {'k': 0.7}, 'C10': {'k': 0.9},
            'C14': {'k': 0.8}, 'C15': {'k': 0.85}}
def landscape(sc, shot):
    k = LAND_FIX.get(shot, {}).get('k', LAND_K)
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    cd = sc.camera.data; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36 * k

if __name__ == '__main__' and '--' in sys.argv:
    a = sys.argv[sys.argv.index('--') + 1:]
    LAND = 'land' in a; a = [x for x in a if x != 'land']
    if LAND: FR = FR + '_16x9'
    shot, mode = a[0], a[1]; sc = build(shot)
    if LAND: landscape(sc, shot)
    if mode == 'still':
        bpy.context.scene.render.resolution_percentage = 50
        frames = [int(x) for x in a[2].split(',')] if len(a) > 2 else [DUR[shot] // 2]
        os.makedirs(out_dir(), exist_ok=True)
        for f in frames: render_still(os.path.join(out_dir(), f'{shot}{"_L" if LAND else ""}_f{f:03d}.jpg'), f)
        print('STILLS DONE', shot, flush=True)
    elif mode == 'final':
        render_anim(os.path.join(FR, shot)); print('DONE', shot, flush=True)
