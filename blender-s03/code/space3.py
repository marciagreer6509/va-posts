# blender-shorts story 3 — space toolkit: real-proportion Earth (1/100 scale), NASA VIIRS photo overlays, analytic atmosphere limb,
# night lights, sun, star map, NASA ISS/EMU libraries.  Uses lib2 for scene/camera/animation helpers.
import bpy, math, os
from mathutils import Vector, Matrix, Euler
from lib2 import *

SP = r'E:\blender\assets\space'; LIB = r'E:\blender\s03\assets'
SCALE = 0.01                    # Earth/world distances at 1/100 (angles exact from the station)
R = 6371000 * SCALE             # Earth radius in scene metres
ALT = 420000 * SCALE            # ISS altitude
C = Vector((0, 0, -(R + ALT)))  # Earth centre
H_ATM = 8000 * SCALE            # scale height
ATM_GAIN = {}
BOXES = {'gibs_near': (18.0, 32.0, -86.0, -70.0), 'gibs_wide': (0.0, 50.0, -110.0, -45.0)}

class NB:
    """tiny node builder"""
    def __init__(s, nt): s.nt = nt; s.x = 0
    def n(s, t, **kw):
        nd = s.nt.nodes.new(t); nd.location = (s.x, 0); s.x += 40
        for k, v in kw.items():
            if k == 'op': nd.operation = v
            elif k == 'dt': nd.data_type = v
            elif k == 'bt': nd.blend_type = v
            else: setattr(nd, k, v)
        return nd
    def L(s, a, b): s.nt.links.new(a, b)
    def math(s, op, a, b=None, clamp=False):
        nd = s.n('ShaderNodeMath', op=op); nd.use_clamp = clamp
        s._in(nd.inputs[0], a)
        if b is not None: s._in(nd.inputs[1], b)
        return nd.outputs[0]
    def vmath(s, op, a, b=None):
        nd = s.n('ShaderNodeVectorMath', op=op); s._in(nd.inputs[0], a)
        if b is not None: s._in(nd.inputs[1], b)
        return nd.outputs['Value'] if op in ('DOT_PRODUCT', 'LENGTH', 'DISTANCE') else nd.outputs['Vector']
    def _in(s, sock, v):
        if isinstance(v, (int, float)): sock.default_value = v
        elif isinstance(v, (tuple, list, Vector)):
            if len(sock.default_value) == 4 and len(v) == 3: v = (*v, 1)
            sock.default_value = v
        else: s.L(v, sock)
    def vscale(s, a, k):
        nd = s.n('ShaderNodeVectorMath', op='SCALE'); s._in(nd.inputs[0], a); s._in(nd.inputs['Scale'], k); return nd.outputs['Vector']
    def vec(s, v):
        nd = s.n('ShaderNodeCombineXYZ'); nd.inputs[0].default_value, nd.inputs[1].default_value, nd.inputs[2].default_value = v; return nd.outputs[0]
    def tex(s, path, vec, ext='REPEAT', cs='sRGB'):
        nd = s.n('ShaderNodeTexImage'); nd.image = bpy.data.images.load(path, check_existing=True); nd.extension = ext
        nd.image.colorspace_settings.name = cs; nd.interpolation = 'Cubic'; s.L(vec, nd.inputs['Vector']); return nd.outputs['Color']
    def mix(s, f, a, b):
        nd = s.n('ShaderNodeMix', dt='RGBA'); s._in(nd.inputs['Factor'], f); s._in(nd.inputs['A'], a); s._in(nd.inputs['B'], b); return nd.outputs['Result']
    def smooth(s, x, e0, e1):
        nd = s.n('ShaderNodeMapRange'); nd.interpolation_type = 'SMOOTHSTEP'; s._in(nd.inputs['Value'], x)
        nd.inputs['From Min'].default_value = e0; nd.inputs['From Max'].default_value = e1; return nd.outputs['Result']

def fast_sphere(name, r, nu=1024, nv=512):
    """UV-sphere mesh built with numpy (bmesh/ops take 80 s at this size)"""
    import numpy as np
    th = np.linspace(0, np.pi, nv + 1)[1:-1]; ph = np.linspace(0, 2 * np.pi, nu, endpoint=False)
    T, P = np.meshgrid(th, ph, indexing='ij')
    v = np.stack([r * np.sin(T) * np.cos(P), r * np.sin(T) * np.sin(P), r * np.cos(T)], -1).reshape(-1, 3)
    v = np.vstack([v, [[0, 0, r], [0, 0, -r]]]); top, bot = len(v) - 2, len(v) - 1
    rows = nv - 1; idx = np.arange(rows * nu).reshape(rows, nu); nxt = np.roll(idx, -1, axis=1)
    quads = np.stack([idx[:-1], nxt[:-1], nxt[1:], idx[1:]], -1).reshape(-1, 4)
    tris_t = np.stack([np.full(nu, top), nxt[0], idx[0]], -1); tris_b = np.stack([idx[-1], nxt[-1], np.full(nu, bot)], -1)
    loops = np.concatenate([quads[:, ::-1].ravel(), tris_t[:, ::-1].ravel(), tris_b[:, ::-1].ravel()])   # outward winding
    sizes = np.concatenate([np.full(len(quads), 4), np.full(2 * nu, 3)])
    starts = np.concatenate([[0], np.cumsum(sizes)[:-1]])
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(v)); me.vertices.foreach_set('co', v.astype(np.float32).ravel())
    me.loops.add(len(loops)); me.loops.foreach_set('vertex_index', loops.astype(np.int32))
    me.polygons.add(len(sizes)); me.polygons.foreach_set('loop_start', starts.astype(np.int32)); me.polygons.foreach_set('loop_total', sizes.astype(np.int32))
    me.polygons.foreach_set('use_smooth', np.ones(len(sizes), bool))
    me.update(calc_edges=True); me.validate(); return me

def sun_dir(elev_deg, azim_deg):
    """unit vector TOWARD the sun; elev relative to the local horizontal at the station, azim from +Y toward +X"""
    e, a = math.radians(elev_deg), math.radians(azim_deg)
    return Vector((math.cos(e) * math.sin(a), math.cos(e) * math.cos(a), math.sin(e))).normalized()

def space_sun(S, strength=4.5):
    ld = bpy.data.lights.new('Sun', 'SUN'); ld.energy = strength; ld.angle = math.radians(0.53); ld.color = (1.0, 0.98, 0.95)
    ob = bpy.data.objects.new('Sun', ld); link(ob, 'Lights')
    ob.rotation_euler = (-S).to_track_quat('-Z', 'Y').to_euler(); return ob

def stars(strength=0.0, rot=(0, 0, 0)):
    """world: star map seen by the camera only; no ambient light (space)."""
    w = bpy.context.scene.world; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); b = NB(nt)
    tc = b.n('ShaderNodeTexCoord'); mp = b.n('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = rot; b.L(tc.outputs['Generated'], mp.inputs['Vector'])
    env = b.n('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(os.path.join(SP, 'stars_8k.exr'), check_existing=True); b.L(mp.outputs[0], env.inputs['Vector'])
    bg = b.n('ShaderNodeBackground'); b.L(env.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = strength
    blk = b.n('ShaderNodeBackground'); blk.inputs['Color'].default_value = (0, 0, 0, 1)
    lp = b.n('ShaderNodeLightPath'); mx = b.n('ShaderNodeMixShader')
    b.L(lp.outputs['Is Camera Ray'], mx.inputs[0]); b.L(blk.outputs[0], mx.inputs[1]); b.L(bg.outputs[0], mx.inputs[2])
    out = b.n('ShaderNodeOutputWorld'); b.L(mx.outputs[0], out.inputs['Surface'])

def _lonlat(b):
    tc = b.n('ShaderNodeTexCoord'); sp = b.n('ShaderNodeSeparateXYZ'); b.L(tc.outputs['Object'], sp.inputs[0])
    ln = b.math('ARCTAN2', sp.outputs['Y'], sp.outputs['X'])
    lat = b.math('ARCSINE', b.math('DIVIDE', sp.outputs['Z'], b.vmath('LENGTH', tc.outputs['Object'])))
    return ln, lat

def _box_uv(b, ln, lat, box):
    la0, la1, lo0, lo1 = box
    u = b.math('DIVIDE', b.math('SUBTRACT', b.math('MULTIPLY', ln, 180 / math.pi), lo0), lo1 - lo0)
    v = b.math('DIVIDE', b.math('SUBTRACT', b.math('MULTIPLY', lat, 180 / math.pi), la0), la1 - la0)
    e = b.math('MINIMUM', b.math('MINIMUM', u, b.math('SUBTRACT', 1.0, u)), b.math('MINIMUM', v, b.math('SUBTRACT', 1.0, v)))
    mask = b.smooth(e, 0.0, 0.06)
    uv = b.n('ShaderNodeCombineXYZ'); b.L(u, uv.inputs[0]); b.L(v, uv.inputs[1])
    return uv.outputs[0], mask

def earth(S, lat0=25.0, lon0=-77.5, heading=0.0, night_gain=6.0, haze=1.0, clouds=True, night_box=None):
    """Earth sphere below the station; (lat0, lon0) is straight below at frame 1. Returns (orbit_empty, earth_obj)."""
    orbit = bpy.data.objects.new('Orbit', None); orbit.location = C; link(orbit, 'Earth')
    me = fast_sphere('EarthMesh', R)
    eo = bpy.data.objects.new('Earth', me); link(eo, 'Earth'); eo.parent = orbit
    rot = Matrix.Rotation(math.radians(heading), 4, 'Z') @ Matrix.Rotation(math.radians(lat0 - 90), 4, 'Y') @ Matrix.Rotation(math.radians(-lon0), 4, 'Z')
    eo.matrix_basis = rot
    m = bpy.data.materials.new('EarthMat'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); b = NB(nt)
    ln, lat = _lonlat(b)
    gu = b.math('ADD', b.math('DIVIDE', ln, 2 * math.pi), 0.5); gv = b.math('ADD', b.math('DIVIDE', lat, math.pi), 0.5)
    guv = b.n('ShaderNodeCombineXYZ'); b.L(gu, guv.inputs[0]); b.L(gv, guv.inputs[1]); guv = guv.outputs[0]
    col = b.tex(os.path.join(SP, 'earth_day_8k.jpg'), guv)
    cloud_mask = 1.0
    for nm in ('gibs_wide', 'gibs_near'):
        uv, mk = _box_uv(b, ln, lat, BOXES[nm]); t = b.tex(os.path.join(SP, nm + '.jpg'), uv, 'EXTEND')
        col = b.mix(mk, col, t)
        if nm == 'gibs_wide': cloud_mask = b.math('SUBTRACT', 1.0, mk)
    if clouds:   # global clouds only outside the photo boxes (the photo has its own real clouds)
        cl = b.tex(os.path.join(SP, 'earth_clouds_8k.jpg'), guv, cs='Non-Color')
        cs = b.n('ShaderNodeSeparateColor'); b.L(cl, cs.inputs[0])
        cf = b.math('MULTIPLY', cs.outputs[0], cloud_mask)
        col = b.mix(cf, col, (0.95, 0.95, 0.95))
    spec = b.tex(os.path.join(SP, 'earth_spec_8k.tif'), guv, cs='Non-Color'); ss = b.n('ShaderNodeSeparateColor'); b.L(spec, ss.inputs[0])
    rough = b.mix(ss.outputs[0], (0.9, 0.9, 0.9), (0.32, 0.32, 0.32))
    geo = b.n('ShaderNodeNewGeometry')
    Sv = b.vec(tuple(S))
    ndl = b.vmath('DOT_PRODUCT', geo.outputs['Normal'], Sv)
    mu = b.math('MAXIMUM', b.vmath('DOT_PRODUCT', geo.outputs['Normal'], geo.outputs['Incoming']), 0.035)
    am = b.math('DIVIDE', 1.0, mu)
    hz = b.math('SUBTRACT', 1.0, b.math('EXPONENT', b.math('MULTIPLY', am, -0.11 * haze)))
    lit = b.smooth(ndl, -0.08, 0.25)
    base = b.mix(b.math('MULTIPLY', hz, 0.8), col, (0.10, 0.16, 0.28))
    bs = b.n('ShaderNodeBsdfPrincipled'); b.L(base, bs.inputs['Base Color']); sr = b.n('ShaderNodeSeparateColor'); b.L(rough, sr.inputs[0]); b.L(sr.outputs[0], bs.inputs['Roughness'])
    bs.inputs['Specular IOR Level'].default_value = 0.35
    he = b.n('ShaderNodeEmission'); he.inputs['Color'].default_value = (0.30, 0.52, 1.0, 1); b.L(b.math('MULTIPLY', b.math('MULTIPLY', hz, lit), 0.55 * haze), he.inputs['Strength'])
    ntex = b.tex(os.path.join(SP, 'earth_night_8k.jpg'), guv)
    if night_box:
        nuv, nmk = _box_uv(b, ln, lat, night_box[1]); ntex = b.mix(nmk, ntex, b.tex(os.path.join(SP, night_box[0] + '.jpg'), nuv, 'EXTEND'))
    nf = b.smooth(ndl, 0.02, -0.12)
    ne = b.n('ShaderNodeEmission'); b.L(ntex, ne.inputs['Color']); b.L(b.math('MULTIPLY', nf, night_gain), ne.inputs['Strength'])
    a1 = b.n('ShaderNodeAddShader'); b.L(bs.outputs[0], a1.inputs[0]); b.L(he.outputs[0], a1.inputs[1])
    a2 = b.n('ShaderNodeAddShader'); b.L(a1.outputs[0], a2.inputs[0]); b.L(ne.outputs[0], a2.inputs[1])
    out = b.n('ShaderNodeOutputMaterial'); b.L(a2.outputs[0], out.inputs['Surface'])
    me.materials.append(m)
    atmosphere(S, orbit)
    return orbit, eo

def atmosphere(S, parent, strength=9.0, top=100000 * SCALE):
    strength = ATM_GAIN.get('v', strength)
    """analytic limb: emission ∝ exp(-(b-R)/H) where b = ray's closest approach to Earth's centre; colour from sun angle there."""
    import bmesh
    me = fast_sphere('AtmMesh', R + top)
    ob = bpy.data.objects.new('Atmosphere', me); link(ob, 'Earth'); ob.location = C
    ob.visible_shadow = False; ob.visible_diffuse = False; ob.visible_glossy = False
    m = bpy.data.materials.new('AtmMat'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); b = NB(nt)
    geo = b.n('ShaderNodeNewGeometry')
    D = b.vmath('SUBTRACT', geo.outputs['Position'], b.vec(tuple(C)))
    I = b.vscale(geo.outputs['Incoming'], -1.0)   # ray direction
    bl = b.vmath('LENGTH', b.vmath('CROSS_PRODUCT', D, I))
    alt = b.math('SUBTRACT', bl, R)
    up = b.math('EXPONENT', b.math('DIVIDE', b.math('MULTIPLY', alt, -1.0), H_ATM))        # above limb
    dn = b.math('EXPONENT', b.math('DIVIDE', alt, H_ATM * 0.35))                             # in front of the disc: fade fast
    gt = b.math('GREATER_THAN', alt, 0.0)
    f = b.math('ADD', b.math('MULTIPLY', gt, up), b.math('MULTIPLY', b.math('SUBTRACT', 1.0, gt), dn))
    Pc = b.vmath('SUBTRACT', D, b.vscale(I, b.vmath('DOT_PRODUCT', D, I)))
    sdot = b.vmath('DOT_PRODUCT', b.vmath('NORMALIZE', Pc), b.vec(tuple(S)))
    cr = b.n('ShaderNodeValToRGB'); b.L(b.math('ADD', b.math('MULTIPLY', sdot, 0.5), 0.5), cr.inputs[0]); e = cr.color_ramp.elements
    e[0].position = 0.38; e[0].color = (0, 0, 0, 1); e[1].position = 0.62; e[1].color = (0.25, 0.55, 1.0, 1)
    for pos, c in ((0.455, (0.55, 0.12, 0.02, 1)), (0.5, (1.0, 0.45, 0.12, 1)), (0.54, (0.75, 0.65, 0.55, 1))):
        el = e.new(pos); el.color = c
    em = b.n('ShaderNodeEmission'); b.L(cr.outputs[0], em.inputs['Color'])
    bf = b.math('SUBTRACT', 1.0, geo.outputs['Backfacing'])
    b.L(b.math('MULTIPLY', b.math('MULTIPLY', f, bf), strength), em.inputs['Strength'])
    tr = b.n('ShaderNodeBsdfTransparent'); ad = b.n('ShaderNodeAddShader'); b.L(tr.outputs[0], ad.inputs[0]); b.L(em.outputs[0], ad.inputs[1])
    out = b.n('ShaderNodeOutputMaterial'); b.L(ad.outputs[0], out.inputs['Surface'])
    me.materials.append(m); return ob

def orbit_motion(orbit, f0, f1, speed=1.0, axis='X'):
    """Earth turns under the station: 7.66 km/s over (R+ALT). speed>1 exaggerates."""
    w = 7660 / (6371000 + 420000) * speed / FPS
    i = 'XYZ'.index(axis)
    orbit.rotation_euler[i] = 0.0; orbit.keyframe_insert('rotation_euler', frame=f0, index=i)
    orbit.rotation_euler[i] = w * (f1 - f0); orbit.keyframe_insert('rotation_euler', frame=f1, index=i); linear(orbit)

def append_lib(name, c=None):
    """append the NASA model collection (ISS / EMU / GLOVE / Z2 / GEMINI); returns its root empty"""
    p = os.path.join(LIB, name.lower() + '.blend')
    with bpy.data.libraries.load(p, link=False) as (src, dst): dst.collections = [name]
    col = dst.collections[0]; bpy.context.scene.collection.children.link(col)
    root = [o for o in col.objects if o.name.startswith(name + '_ROOT')][0]
    hold = bpy.data.objects.new(name + '_HOLD', None); col.objects.link(hold); root.parent = hold   # move/rotate the model about its centre
    return hold, col

def instance_lib(name, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    """a cheap moving copy: collection instance (for several astronauts)"""
    if name not in bpy.data.collections:
        r, col = append_lib(name); bpy.context.scene.collection.children.unlink(col)
    col = bpy.data.collections[name]
    ob = bpy.data.objects.new(name + '_inst', None); ob.instance_type = 'COLLECTION'; ob.instance_collection = col
    link(ob, 'Scene'); ob.location = loc; ob.rotation_euler = rot; ob.scale = (scale,) * 3; return ob

def space_setup(frames, samples=192, exposure=0.0):
    sc = setup(frames, samples=samples, exposure=exposure, look='AgX - Punchy')
    cy = sc.cycles; cy.transparent_max_bounces = 24; cy.max_bounces = 10
    sc.render.use_persistent_data = True          # keep BVH/textures on the GPU between frames
    return sc

# ------------------------------------------------------------------ props
def gold_rail_mat():
    return mat('HandrailGold', (0.78, 0.55, 0.12), metal=0.6, rough=0.35)

def handrail(name, loc, length=0.62, rot=(0, 0, 0), c='Props'):
    m = gold_rail_mat(); par = bpy.data.objects.new(name, None); link(par, c); par.location = loc; par.rotation_euler = rot
    bar = box(name + '_bar', (length, 0.026, 0.017), (0, 0, 0.085), m, bevel=0.004, c=c); bar.parent = par
    for x in (-length / 2 + 0.03, length / 2 - 0.03):
        s = box(name + '_post', (0.022, 0.022, 0.085), (x, 0, 0.042), m, bevel=0.003, c=c); s.parent = par
    return par

def hook(name, loc=(0, 0, 0), rot=(0, 0, 0), size=0.11, c='Props'):
    """EVA tether hook: D-shaped steel body + hinged gate (returns root, gate). Gate opens by rotating gate.rotation_euler.y"""
    st = brushed_steel('HookSteel', (0.7, 0.7, 0.72), 0.22, 0.4)
    root = bpy.data.objects.new(name, None); link(root, c); root.location = loc; root.rotation_euler = rot
    w, h = size * 0.55, size; pts = []
    for k in range(41):           # D shape: straight spine on -x, round bow on +x
        a = math.pi * (k / 40) - math.pi / 2
        pts.append((w * 0.35 + w * 0.65 * math.cos(a), 0, h / 2 * math.sin(a)))
    pts = [(-w * 0.35, 0, -h / 2 + 0.012)] + pts + [(-w * 0.35, 0, h / 2 - 0.012)]
    body = tube_smooth(name + '_body', pts, size * 0.075, st, c); body.parent = root
    spine = cyl(name + '_spine', size * 0.07, h * 0.82, (-w * 0.35, 0, 0), st, 24, (0, 0, 0), c); spine.parent = root
    gate = bpy.data.objects.new(name + '_gatepivot', None); link(gate, c); gate.parent = root; gate.location = (w * 0.3, 0, -h / 2 + 0.01)
    g = cyl(name + '_gate', size * 0.045, h * 0.86, (0, 0, h * 0.43), st, 20, (0, 0, 0), c); g.parent = gate
    lock = cyl(name + '_sleeve', size * 0.062, h * 0.22, (0, 0, h * 0.12), mat('SleeveBlk', (0.05, 0.05, 0.05), 0.3, 0.45), 20, (0, 0, 0), c); lock.parent = gate
    eye = torus(name + '_eye', size * 0.12, size * 0.03, (-w * 0.35, 0, -h / 2 - size * 0.1), st, (math.pi / 2, 0, 0), c); eye.parent = root
    return root, gate

def strap(name, pts, width=0.025, m=None, c='Props'):
    """flat webbing strap along points (EVA waist tether)"""
    m = m or mat('Webbing', (0.75, 0.72, 0.62), 0, 0.85)
    ob = tube_smooth(name, pts, width * 0.5, m, c); ob.scale = (1, 1, 1); return ob

def safer_unit(parent, c='Props'):
    """SAFER jetpack under the PLSS: grey box + 24 nozzles; returns list of nozzle world-anchors (empties)"""
    g = mat('SaferGrey', (0.55, 0.56, 0.57), 0.2, 0.55)
    base = box('SAFER', (0.62, 0.24, 0.16), (0, -0.30, 0.58), g, bevel=0.015, c=c); base.parent = parent
    for x in (-0.33, 0.33):
        tw = box('SAFER_tower', (0.06, 0.2, 0.62), (x, -0.30, 0.95), g, bevel=0.012, c=c); tw.parent = parent
    noz = []; dk = mat('Nozzle', (0.08, 0.08, 0.08), 0.8, 0.35)
    for i in range(24):
        side = (-1, 1)[i % 2]; row = i // 2
        z = 0.52 + (row % 6) * 0.1; x = side * (0.36 if row < 6 else 0.31); y = -0.30 + (0.12 if row >= 6 else -0.12)
        n = cyl(f'Noz{i}', 0.012, 0.03, (x, y, z), dk, 12, (0, math.pi / 2, 0), c); n.parent = parent
        e = bpy.data.objects.new(f'NozE{i}', None); link(e, c); e.parent = parent; e.location = (x + side * 0.03, y, z); noz.append(e)
    return base, noz

def puff(name, loc, direction, f0, f1, c='FX', size=0.5, dens=6.0, parent=None):
    """cold nitrogen plume: soft cone of scattering gas, dense at the nozzle, fading out; short-lived"""
    m = bpy.data.materials.new(name + 'M'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); b = NB(nt)
    tc = b.n('ShaderNodeTexCoord'); sp = b.n('ShaderNodeSeparateXYZ'); b.L(tc.outputs['Generated'], sp.inputs[0])
    fall = b.math('POWER', b.math('SUBTRACT', 1.0, sp.outputs['Z']), 2.2)
    nz = b.n('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 6.0; nz.inputs['Detail'].default_value = 4; b.L(tc.outputs['Object'], nz.inputs['Vector'])
    rad = b.math('MULTIPLY', b.vmath('LENGTH', b.vmath('SUBTRACT', b.vmath('MULTIPLY', tc.outputs['Generated'], b.vec((1, 1, 0))), b.vec((0.5, 0.5, 0)))), 2.0)
    rad = b.math('DIVIDE', rad, b.math('MAXIMUM', b.math('ADD', b.math('MULTIPLY', sp.outputs['Z'], 0.7), 0.3), 0.05))   # radius relative to the cone at this height
    soft = b.math('POWER', b.math('MAXIMUM', b.math('SUBTRACT', 1.0, rad), 0.0), 2.5)          # feathered edge, no hard cone
    d = b.math('MULTIPLY', b.math('MULTIPLY', b.math('MULTIPLY', fall, soft), b.math('ADD', nz.outputs['Fac'], 0.2)), dens * 2.2)
    pv = b.n('ShaderNodeVolumePrincipled'); pv.inputs['Color'].default_value = (0.92, 0.95, 1.0, 1); b.L(d, pv.inputs['Density'])
    pv.inputs['Emission Color'].default_value = (0.85, 0.9, 1.0, 1); b.L(b.math('MULTIPLY', d, 0.05), pv.inputs['Emission Strength'])
    out = b.n('ShaderNodeOutputMaterial'); b.L(pv.outputs[0], out.inputs['Volume'])
    ob = cyl(name, size * 0.03, size, (0, 0, 0), m, 24, (0, 0, 0), c, r2=size * 0.3)
    for v in ob.data.vertices: v.co.z += size / 2          # base (nozzle) at the origin
    if parent: ob.parent = parent
    ob.location = loc; ob.rotation_euler = Vector(direction).to_track_quat('Z', 'Y').to_euler()
    ob.scale = (0.01, 0.01, 0.01); ob.keyframe_insert('scale', frame=f0 - 1)
    ob.scale = (1, 1, 1); ob.keyframe_insert('scale', frame=f0 + 2); ob.keyframe_insert('scale', frame=max(f0 + 3, f1))
    ob.scale = (1.6, 1.6, 1.5); ob.keyframe_insert('scale', frame=f1 + 5)
    ob.hide_render = True; ob.keyframe_insert('hide_render', frame=f0 - 2)
    ob.hide_render = False; ob.keyframe_insert('hide_render', frame=f0 - 1); ob.keyframe_insert('hide_render', frame=f1 + 4)
    ob.hide_render = True; ob.keyframe_insert('hide_render', frame=f1 + 5)
    return ob

def water_blob(name, loc, r0, r1, f0, f1, c='FX'):
    """wobbling water ball (surface tension in micro-g): glass IOR 1.33 on a displaced sphere"""
    import bmesh
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1.0); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); link(ob, c); ob.location = loc
    tx = bpy.data.textures.new(name + 'N', 'CLOUDS'); tx.noise_scale = 0.6
    d = ob.modifiers.new('wob', 'DISPLACE'); d.texture = tx; d.strength = 0.18; d.texture_coords = 'OBJECT'
    nz = bpy.data.objects.new(name + '_noise', None); link(nz, c); d.texture_coords_object = nz
    nz.location = (0, 0, 0); nz.keyframe_insert('location', frame=f0); nz.location = (0.9, 0.6, -0.7); nz.keyframe_insert('location', frame=f1); linear(nz)
    m = bpy.data.materials.new(name + 'M'); m.use_nodes = True; bs = m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (0.92, 0.97, 1.0, 1); bs.inputs['Transmission Weight'].default_value = 1.0
    bs.inputs['IOR'].default_value = 1.333; bs.inputs['Roughness'].default_value = 0.02
    me.materials.append(m)
    ob.scale = (r0,) * 3; ob.keyframe_insert('scale', frame=f0); ob.scale = (r1,) * 3; ob.keyframe_insert('scale', frame=f1)
    return ob

def voskhod2(loc=(0, 0, 0), rot=(0, 0, 0), c='Voskhod'):
    """Voskhod 2 (1965): 2.3 m descent sphere + instrument module + the inflatable 'Volga' airlock on the side hatch"""
    root = bpy.data.objects.new('Voskhod', None); link(root, c); root.location = loc; root.rotation_euler = rot
    shell = mat('VoskhodShell', (0.55, 0.55, 0.52), 0.5, 0.45); dark = mat('VoskhodDark', (0.12, 0.12, 0.12), 0.2, 0.6)
    fab = mat('VolgaFabric', (0.82, 0.8, 0.74), 0.0, 0.8)
    s = bpy.data.meshes.new('VSph'); import bmesh
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=48, radius=1.15); bm.to_mesh(s); bm.free()
    for p in s.polygons: p.use_smooth = True
    sph = bpy.data.objects.new('VoskhodSphere', s); link(sph, c); sph.parent = root; s.materials.append(shell)
    ins = cyl('VInstr', 1.25, 2.3, (0, 0, -2.2), dark, 64, (0, 0, 0), c, r2=1.0); ins.parent = root
    for k in range(6):
        a = k * math.pi / 3; tank = cyl(f'VTank{k}', 0.18, 0.9, (1.1 * math.cos(a), 1.1 * math.sin(a), -1.7), shell, 24, (0, 0, 0), c); tank.parent = root
    for k in range(4):
        ant = cyl(f'VAnt{k}', 0.012, 1.4, (0, 0, 0), shell, 8, (0, 0, 0), c); ant.parent = root
        a = k * math.pi / 2 + 0.4; ant.location = (1.0 * math.cos(a), 1.0 * math.sin(a), 0.9); ant.rotation_euler = (0.6 * math.sin(a), -0.6 * math.cos(a), 0)
    vol = bpy.data.objects.new('Volga', None); link(vol, c); vol.parent = root; vol.location = (1.05, 0, 0.15); vol.rotation_euler = (0, math.pi / 2, 0)
    tube_ = cyl('VolgaTube', 0.6, 2.4, (0, 0, 1.2), fab, 64, (0, 0, 0), c); tube_.parent = vol
    for k in range(9):
        rg = torus(f'VolgaRib{k}', 0.62, 0.035, (0, 0, 0.15 + k * 0.27), fab, (0, 0, 0), c); rg.parent = vol
    lip = torus('VolgaLip', 0.6, 0.06, (0, 0, 2.42), dark, (0, 0, 0), c); lip.parent = vol
    hole = cyl('VolgaHole', 0.5, 0.05, (0, 0, 2.43), emission('VolgaInside', (0.02, 0.02, 0.02), 0.0), 48, (0, 0, 0), c); hole.parent = vol
    return root, vol

def mli_mat(name='MLI', color=(0.86, 0.86, 0.83), quilt=0.18):
    """ISS beta-cloth thermal blanket: off-white woven fabric, quilting stitches, soft wrinkles"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (*color, 1); bs.inputs['Roughness'].default_value = 0.72
    bs.inputs['Sheen Weight'].default_value = 0.25
    tc = nt.nodes.new('ShaderNodeTexCoord')
    br = nt.nodes.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 1 / quilt; br.inputs['Mortar Size'].default_value = 0.008
    br.offset = 0.0; br.inputs['Color1'].default_value = (1, 1, 1, 1); br.inputs['Color2'].default_value = (1, 1, 1, 1); br.inputs['Mortar'].default_value = (0, 0, 0, 1)
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 6
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 900; wv.inputs['Distortion'].default_value = 0.0
    for n in (br, nz, wv): nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY_ADD'
    nt.links.new(nz.outputs['Fac'], mx.inputs[0]); mx.inputs[1].default_value = 0.35; nt.links.new(br.outputs['Fac'], mx.inputs[2])
    ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; nt.links.new(wv.outputs['Fac'], ad.inputs[0]); ad.inputs[1].default_value = 0.04; nt.links.new(mx.outputs[0], ad.inputs[2])
    bp_ = nt.nodes.new('ShaderNodeBump'); bp_.inputs['Strength'].default_value = 0.35; bp_.inputs['Distance'].default_value = 0.01
    nt.links.new(ad.outputs[0], bp_.inputs['Height']); nt.links.new(bp_.outputs['Normal'], bs.inputs['Normal'])
    dirt = nt.nodes.new('ShaderNodeTexNoise'); dirt.inputs['Scale'].default_value = 1.2
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*[c * 0.82 for c in color], 1); cr.color_ramp.elements[1].color = (*color, 1)
    nt.links.new(tc.outputs['Object'], dirt.inputs['Vector']); nt.links.new(dirt.outputs['Fac'], cr.inputs[0]); nt.links.new(cr.outputs[0], bs.inputs['Base Color'])
    return m

def hull(name, radius, length, loc, rot=(0, 0, 0), c='Props'):
    """a module hull section covered in MLI blankets (close-up stand-in for the station surface)"""
    return cyl(name, radius, length, loc, mli_mat(name + 'MLI'), 128, rot, c)

def helmet_lights(emu, power=60, c='Lights'):
    """two EMU helmet lamps (vacuum: no visible beams), parented to the suit"""
    out = []
    for sx in (-0.13, 0.13):
        ld = bpy.data.lights.new('HelmetLamp', 'SPOT'); ld.energy = power; ld.spot_size = math.radians(55); ld.spot_blend = 0.4; ld.shadow_soft_size = 0.02
        ld.color = (1.0, 0.96, 0.9); ob = bpy.data.objects.new('HelmetLamp', ld); link(ob, c); ob.parent = emu
        ob.location = (sx, 0.32, 0.72); ob.rotation_euler = (math.radians(92), 0, 0); out.append(ob)
    return out
