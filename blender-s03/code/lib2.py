# blender-shorts story 2 toolkit — Cycles on the RTX 5090, Poly Haven PBR, hard-surface builders.
import bpy, bmesh, math, os, random
from mathutils import Vector, Euler, Matrix

PH = r'E:\blender\assets\ph'
FPS = 30

# ---------------------------------------------------------------- scene
def reset():
    for c in list(bpy.data.collections): bpy.data.collections.remove(c)
    for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.lights, bpy.data.cameras,
                 bpy.data.images, bpy.data.node_groups, bpy.data.particles, bpy.data.textures, bpy.data.worlds, bpy.data.actions):
        for b in list(coll):
            try: coll.remove(b)
            except Exception: pass
    sc = bpy.context.scene
    sc.world = bpy.data.worlds.new('World')
    return sc

def setup(frames, samples=128, res=100, blur=True, exposure=0.0, look='AgX - Medium High Contrast'):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type = 'OPTIX'; p.get_devices()
    for d in p.devices: d.use = ('5090' in d.name)
    cy = sc.cycles
    cy.device = 'GPU'; cy.samples = samples; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.02
    cy.use_denoising = True; cy.denoiser = 'OPTIX'
    cy.max_bounces = 8; cy.diffuse_bounces = 3; cy.glossy_bounces = 4; cy.transmission_bounces = 6; cy.volume_bounces = 1
    cy.caustics_reflective = False; cy.caustics_refractive = False; cy.blur_glossy = 1.0
    cy.sample_clamp_indirect = 8.0
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920; sc.render.resolution_percentage = res
    sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = frames
    sc.render.use_motion_blur = blur; sc.render.motion_blur_shutter = 0.5
    sc.view_settings.view_transform = 'AgX'
    try: sc.view_settings.look = look
    except Exception: pass
    sc.view_settings.exposure = exposure
    sc.render.film_transparent = False
    return sc

def world_hdri(name, strength=1.0, rot=0.0, bg=None):
    w = bpy.context.scene.world; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value[2] = rot
    env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(os.path.join(PH, 'hdri', name + '.hdr'), check_existing=True)
    bgn = nt.nodes.new('ShaderNodeBackground'); bgn.inputs['Strength'].default_value = strength
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
    nt.links.new(env.outputs['Color'], bgn.inputs['Color'])
    if bg is not None:   # camera sees a flat colour, lighting still from the HDRI
        lp = nt.nodes.new('ShaderNodeLightPath'); b2 = nt.nodes.new('ShaderNodeBackground'); b2.inputs['Color'].default_value = (*bg, 1)
        mx = nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); nt.links.new(bgn.outputs[0], mx.inputs[1]); nt.links.new(b2.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs['Surface'])
    else:
        nt.links.new(bgn.outputs[0], out.inputs['Surface'])

def world_color(c, strength=1.0):
    w = bpy.context.scene.world; w.use_nodes = True; nt = w.node_tree
    bg = nt.nodes.get('Background') or nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Color'].default_value = (*c, 1); bg.inputs['Strength'].default_value = strength
    out = nt.nodes.get('World Output') or nt.nodes.new('ShaderNodeOutputWorld'); nt.links.new(bg.outputs[0], out.inputs['Surface'])

def coll(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(c)
    return c

def link(ob, c='Scene'):
    coll(c).objects.link(ob); return ob

# ---------------------------------------------------------------- materials
def _bsdf(m):
    m.use_nodes = True; nt = m.node_tree; b = nt.nodes.get('Principled BSDF'); return nt, b

def mat(name, color=(0.8, 0.8, 0.8), metal=0.0, rough=0.5, emit=None, estr=0.0, alpha=1.0, coat=0.0, aniso=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); nt, b = _bsdf(m)
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    if coat: b.inputs['Coat Weight'].default_value = coat
    if aniso: b.inputs['Anisotropic'].default_value = aniso
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = estr
    if alpha < 1: b.inputs['Alpha'].default_value = alpha
    return m

def emission(name, color, strength):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (*color, 1); e.inputs['Strength'].default_value = strength
    o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0]); return m

def pbr(name, tex, scale=1.0, tint=None, metal=None, rough_mul=1.0, bump=1.0, blend=0.25):
    """Poly Haven texture set, box-projected in object space (no UVs needed). scale = metres per tile."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); nt, b = _bsdf(m); L = nt.links
    d = os.path.join(PH, 'tex', tex)
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / scale,) * 3
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    def img(kind, non_color):
        fs = [f for f in os.listdir(d) if f.startswith(f'{tex}_{kind}.')]
        if not fs: return None
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(os.path.join(d, fs[0]), check_existing=True)
        if non_color: n.image.colorspace_settings.name = 'Non-Color'
        n.projection = 'BOX'; n.projection_blend = blend; L.new(mp.outputs['Vector'], n.inputs['Vector']); return n
    di = img('Diffuse', False)
    if di:
        if tint:
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
            L.new(di.outputs['Color'], mx.inputs['A']); mx.inputs['B'].default_value = (*tint, 1); L.new(mx.outputs['Result'], b.inputs['Base Color'])
        else: L.new(di.outputs['Color'], b.inputs['Base Color'])
    ro = img('Rough', True)
    if ro:
        mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = rough_mul; mm.use_clamp = True
        L.new(ro.outputs['Color'], mm.inputs[0]); L.new(mm.outputs[0], b.inputs['Roughness'])
    me = img('Metal', True)
    if metal is not None: b.inputs['Metallic'].default_value = metal
    elif me: L.new(me.outputs['Color'], b.inputs['Metallic'])
    no = img('nor_gl', True)
    if no:
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = bump
        L.new(no.outputs['Color'], nm.inputs['Color']); L.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m

def brushed_steel(name='BrushedSteel', color=(0.62, 0.62, 0.64), rough=0.28, scratches=0.5):
    """Stainless with anisotropic streaks + fine scratches (procedural)."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); nt, b = _bsdf(m); L = nt.links
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Metallic'].default_value = 1.0
    b.inputs['Anisotropic'].default_value = 0.6
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (60, 1.5, 60)
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 40; nz.inputs['Detail'].default_value = 6
    L.new(mp.outputs['Vector'], nz.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = rough * 0.6; mr.inputs['To Max'].default_value = rough * 1.5
    L.new(nz.outputs['Fac'], mr.inputs['Value']); L.new(mr.outputs['Result'], b.inputs['Roughness'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.04 * scratches; bp.inputs['Distance'].default_value = 0.002
    L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

def rope_mat(name='SteelRope', color=(0.32, 0.31, 0.30), twist=26.0):
    """Wire rope: diagonal strand stripes as bump + slight grease."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); nt, b = _bsdf(m); L = nt.links
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Metallic'].default_value = 0.9; b.inputs['Roughness'].default_value = 0.38
    tc = nt.nodes.new('ShaderNodeTexCoord'); wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'DIAGONAL'
    wv.inputs['Scale'].default_value = twist; wv.inputs['Distortion'].default_value = 0.0
    L.new(tc.outputs['UV'], wv.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6; L.new(wv.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

def volume(name, density=0.02, color=(0.8, 0.8, 0.8), aniso=0.3):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    v = nt.nodes.new('ShaderNodeVolumePrincipled'); v.inputs['Density'].default_value = density; v.inputs['Color'].default_value = (*color, 1)
    v.inputs['Anisotropy'].default_value = aniso
    o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(v.outputs[0], o.inputs['Volume']); return m

def dist_fog(m, color=(0.6, 0.62, 0.65), k=600.0, power=1.0):
    """Cheap fog baked into a surface material: mix to emission by 1-exp(-d/k) of camera distance."""
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; out = nt.nodes['Material Output']; L = nt.links
    cd = nt.nodes.new('ShaderNodeCameraData'); dv = nt.nodes.new('ShaderNodeMath'); dv.operation = 'DIVIDE'; dv.inputs[1].default_value = -k
    L.new(cd.outputs['View Distance'], dv.inputs[0])
    ex = nt.nodes.new('ShaderNodeMath'); ex.operation = 'EXPONENT'; L.new(dv.outputs[0], ex.inputs[0])
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; L.new(ex.outputs[0], inv.inputs[1])
    pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = power; L.new(inv.outputs[0], pw.inputs[0])
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*color, 1); em.inputs['Strength'].default_value = 1.0
    mx = nt.nodes.new('ShaderNodeMixShader'); L.new(pw.outputs[0], mx.inputs[0]); L.new(b.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs['Surface'])
    return m

# ---------------------------------------------------------------- geometry
def box(name, size, loc=(0, 0, 0), m=None, bevel=0.0, c='Scene', rot=(0, 0, 0)):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); ob.location = loc; ob.rotation_euler = rot; link(ob, c)
    if m: me.materials.append(m)
    if bevel: bev(ob, bevel)
    return ob

def bev(ob, w, seg=2):
    md = ob.modifiers.new('Bevel', 'BEVEL'); md.width = w; md.segments = seg; md.limit_method = 'ANGLE'
    md.harden_normals = False
    for p in ob.data.polygons: p.use_smooth = True
    try: ob.data.shade_smooth_by_angle = True
    except Exception: pass
    return md

def smooth(ob, angle=35):
    for p in ob.data.polygons: p.use_smooth = True
    try:
        md = ob.modifiers.new('Smooth', 'NODES')
        bpy.ops.object.shade_auto_smooth  # noqa (exists in 4.1+, needs context) — fallback below
    except Exception: pass
    return ob

def cyl(name, r, h, loc=(0, 0, 0), m=None, seg=48, rot=(0, 0, 0), c='Scene', r2=None, cap=True):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=seg, radius1=r, radius2=(r if r2 is None else r2), depth=h)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); ob.location = loc; ob.rotation_euler = rot; link(ob, c)
    for p in me.polygons: p.use_smooth = len(p.vertices) == 4
    if m: me.materials.append(m)
    return ob

def torus(name, R, r, loc=(0, 0, 0), m=None, rot=(0, 0, 0), c='Scene', seg=64, mseg=16):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    for i in range(seg):
        a = 2 * math.pi * i / seg
        for j in range(mseg):
            b = 2 * math.pi * j / mseg
            bm.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b)))
    bm.verts.ensure_lookup_table()
    for i in range(seg):
        for j in range(mseg):
            a = i * mseg + j; b_ = ((i + 1) % seg) * mseg + j; c_ = ((i + 1) % seg) * mseg + (j + 1) % mseg; d = i * mseg + (j + 1) % mseg
            bm.faces.new((bm.verts[a], bm.verts[b_], bm.verts[c_], bm.verts[d]))
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); ob.location = loc; ob.rotation_euler = rot; link(ob, c)
    if m: me.materials.append(m)
    return ob

def tube(name, pts, r, m=None, c='Scene', res=10):
    """Poly-line → round tube (curve bevel), UVs for rope stripes."""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 3; cu.use_fill_caps = True
    cu.resolution_u = res
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (*p, 1)
    try: cu.use_uv_as_generated = False
    except Exception: pass
    ob = bpy.data.objects.new(name, cu); link(ob, c)
    if m: cu.materials.append(m)
    return ob

def tube_smooth(name, pts, r, m=None, c='Scene'):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 3; cu.use_fill_caps = True
    sp = cu.splines.new('NURBS'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (*p, 1)
    sp.use_endpoint_u = True; sp.order_u = 3
    ob = bpy.data.objects.new(name, cu); link(ob, c)
    if m: cu.materials.append(m)
    return ob

def text(name, body, size, loc, m, rot=(math.pi / 2, 0, 0), c='Scene', align='CENTER', extrude=0.0, font=None):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.size = size; cu.align_x = align; cu.align_y = 'CENTER'; cu.extrude = extrude
    if font: cu.font = bpy.data.fonts.load(font, check_existing=True)
    ob = bpy.data.objects.new(name, cu); ob.location = loc; ob.rotation_euler = rot; link(ob, c); cu.materials.append(m); return ob

def t_rail(name, x, y, z0, z1, face_axis='X', side=1, m=None, c='Scene'):
    """Elevator T guide rail: blade faces the car along face_axis. side=+1 blade points +axis."""
    h = z1 - z0; zc = (z0 + z1) / 2
    if face_axis == 'X':
        base = box(name + '_base', (0.012, 0.127, h), (x, y, zc), m, 0.002, c)
        blade = box(name + '_blade', (0.089, 0.016, h), (x + side * 0.0505, y, zc), m, 0.003, c)
    else:
        base = box(name + '_base', (0.127, 0.012, h), (x, y, zc), m, 0.002, c)
        blade = box(name + '_blade', (0.016, 0.089, h), (x, y + side * 0.0505, zc), m, 0.003, c)
    return base, blade

def append_blend(path, name_hint=None, c='Props'):
    """Append all objects from a Poly Haven .blend into collection c; returns list."""
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = list(src.objects)
    obs = []
    for ob in dst.objects:
        if ob is None: continue
        link(ob, c); obs.append(ob)
    return obs

def ph_model(asset, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, c='Props'):
    """Poly Haven model → parented under an empty you can move."""
    obs = append_blend(os.path.join(PH, 'mod', asset, asset + '.blend'), c=c)
    root = bpy.data.objects.new(asset + '_root', None); link(root, c)
    for ob in obs:
        if ob.parent is None: ob.parent = root
    root.location = loc; root.rotation_euler = rot; root.scale = (scale,) * 3
    return root, obs

# ---------------------------------------------------------------- lights / camera
def area(name, loc, size, power, color=(1, 1, 1), rot=(0, 0, 0), shape='RECTANGLE', size_y=None, c='Lights'):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = power; l.color = color; l.shape = shape; l.size = size
    if size_y: l.size_y = size_y
    ob = bpy.data.objects.new(name, l); ob.location = loc; ob.rotation_euler = rot; link(ob, c)
    ob.visible_camera = False; ob.visible_glossy = False
    return ob

def point(name, loc, power, color=(1, 1, 1), r=0.05, c='Lights'):
    l = bpy.data.lights.new(name, 'POINT'); l.energy = power; l.color = color; l.shadow_soft_size = r
    ob = bpy.data.objects.new(name, l); ob.location = loc; link(ob, c); return ob

def spot(name, loc, power, angle=40, color=(1, 1, 1), rot=(0, 0, 0), r=0.05, blend=0.3, c='Lights'):
    l = bpy.data.lights.new(name, 'SPOT'); l.energy = power; l.color = color; l.spot_size = math.radians(angle); l.spot_blend = blend; l.shadow_soft_size = r
    ob = bpy.data.objects.new(name, l); ob.location = loc; ob.rotation_euler = rot; link(ob, c); return ob

def sun(strength, rot, color=(1, 1, 1), angle=1.0):
    l = bpy.data.lights.new('Sun', 'SUN'); l.energy = strength; l.color = color; l.angle = math.radians(angle)
    ob = bpy.data.objects.new('Sun', l); ob.rotation_euler = rot; link(ob, 'Lights'); return ob

def camera(lens=24, clip=(0.02, 5000), sensor=36, dof=None):
    cd = bpy.data.cameras.new('Cam'); cd.lens = lens; cd.clip_start, cd.clip_end = clip; cd.sensor_width = sensor; cd.sensor_fit = 'HORIZONTAL'
    if dof:
        cd.dof.use_dof = True; cd.dof.aperture_fstop = dof[1]; cd.dof.focus_distance = dof[0]
    ob = bpy.data.objects.new('Cam', cd); link(ob, 'Scene'); bpy.context.scene.camera = ob; return ob

def look(ob, target, up=None):
    f = (Vector(target) - ob.location).normalized()
    u = Vector(up) if up else (Vector((0, 0, 1)) if abs(f.z) < 0.9 else Vector((0, 1, 0)))
    r = f.cross(u).normalized(); u2 = r.cross(f)
    M3 = Matrix(((r.x, u2.x, -f.x), (r.y, u2.y, -f.y), (r.z, u2.z, -f.z)))
    ob.rotation_euler = M3.to_euler('XYZ', ob.rotation_euler)

def key_cam(cam, f, loc, target, lens=None, roll=0.0, up=None):
    cam.location = loc; look(cam, target, up)
    if roll: cam.rotation_euler.rotate_axis('Z', roll)
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
    if lens: cam.data.lens = lens; cam.data.keyframe_insert('lens', frame=f)

def shake(cam, f0, f1, amp=0.02, rot=0.01, freq=0.5, seed=1, decay=True):
    """Additive camera shake via noise F-curve modifiers on location/rotation, faded with influence keys."""
    ad = cam.animation_data or cam.animation_data_create()
    if not ad.action: cam.keyframe_insert('location', frame=f0); cam.keyframe_insert('rotation_euler', frame=f0)
    for fc in _fcurves(ad.action):
        if fc.data_path not in ('location', 'rotation_euler'): continue
        md = fc.modifiers.new('NOISE'); md.scale = 1 / freq; md.strength = (amp if fc.data_path == 'location' else rot) * 2
        md.phase = seed * 7 + fc.array_index * 13; md.use_restricted_range = True; md.frame_start = f0; md.frame_end = f1
        md.blend_in = 0 if not decay else 1; md.blend_out = (f1 - f0) * 0.7 if decay else 2

def _fcurves(act):
    try: return list(act.fcurves)
    except AttributeError:
        out = []
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags: out += list(cb.fcurves)
        return out

def linear(ob):
    ad = ob.animation_data
    if ad and ad.action:
        for fc in _fcurves(ad.action):
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'

def ease(ob, kind='BEZIER'):
    ad = ob.animation_data
    if ad and ad.action:
        for fc in _fcurves(ad.action):
            for k in fc.keyframe_points: k.interpolation = kind

def key(ob, path, f, val, idx=-1):
    if idx >= 0: getattr(ob, path)[idx] = val
    else: setattr(ob, path, val)
    ob.keyframe_insert(path, frame=f, index=idx)

def key_light(lt, f, e):
    lt.data.energy = e; lt.data.keyframe_insert('energy', frame=f)

def key_emit(m, f, s, node='Emission', inp='Strength'):
    n = m.node_tree.nodes.get(node) or m.node_tree.nodes.get('Principled BSDF')
    i = n.inputs[inp] if inp in n.inputs else n.inputs['Emission Strength']
    i.default_value = s; i.keyframe_insert('default_value', frame=f)

# ---------------------------------------------------------------- sparks (instanced streaks, keyed ballistic)
def sparks(name, origin, f0, n=120, life=(6, 16), speed=(3, 8), spread=(1, 1, 0.6), up=0.0, g=9.8, seed=3, rate=None, f1=None, c='FX',
           color=(1.0, 0.55, 0.15), estr=60.0, axis=(0, 0, -1), size=0.004):
    """Bright tiny streaks flying from origin (callable or tuple). Burst at f0, or continuous from f0..f1 at `rate` per frame."""
    rnd = random.Random(seed); m = emission(name + '_m', color, estr)
    me = bpy.data.meshes.new(name + '_me'); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * size, v.co.y * size, v.co.z * size))
    bm.to_mesh(me); bm.free(); me.materials.append(m)
    births = [f0] * n if not rate else [f0 + i / rate for i in range(int((f1 - f0) * rate))]
    obs = []
    for i, fb in enumerate(births):
        o = origin(fb) if callable(origin) else Vector(origin)
        v = Vector((rnd.uniform(-1, 1) * spread[0], rnd.uniform(-1, 1) * spread[1], rnd.uniform(-1, 1) * spread[2] + up)) + Vector(axis) * 0.5
        v = v.normalized() * rnd.uniform(*speed); L = rnd.randint(*life)
        ob = bpy.data.objects.new(f'{name}{i}', me); link(ob, c); ob.scale = (0, 0, 0)
        fb_i = int(fb)
        ob.keyframe_insert('scale', frame=fb_i - 1)
        for k in range(0, L + 1, 2):
            t = k / FPS; p = o + v * t + Vector((0, 0, -0.5 * g * t * t))
            ob.location = p; ob.keyframe_insert('location', frame=fb_i + k)
            s = 1.0 - k / L * 0.6; ob.scale = (s, s, s); ob.keyframe_insert('scale', frame=fb_i + k)
        ob.scale = (0, 0, 0); ob.keyframe_insert('scale', frame=fb_i + L + 1)
        ad = ob.animation_data
        for fc in _fcurves(ad.action):
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
        obs.append(ob)
    return obs

# ---------------------------------------------------------------- output
def render_still(path, frame):
    sc = bpy.context.scene; sc.frame_set(frame)
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)

def render_anim(folder):
    sc = bpy.context.scene; os.makedirs(folder, exist_ok=True)
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 95
    sc.render.filepath = os.path.join(folder, '####'); bpy.ops.render.render(animation=True)
