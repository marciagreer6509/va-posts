# blender-shorts shared scene library (Blender 5.3, EEVEE). Units = metres, Z up, 30 fps.
import bpy, math, random, json, os
from mathutils import Vector, Euler, Matrix
A = r'E:\blender\assets'
FPS = 30

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    return s

def setup(frames, preview=False, exposure=0.0, look='AgX - Medium High Contrast'):
    s = bpy.context.scene
    for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
        try: s.render.engine = eng; break
        except Exception: pass
    s.render.fps = FPS; s.frame_start = 1; s.frame_end = frames
    s.render.resolution_x, s.render.resolution_y = 1080, 1920
    s.render.resolution_percentage = 50 if preview else 100
    e = s.eevee
    for k, v in dict(taa_render_samples=16 if preview else 64, use_raytracing=True, volumetric_tile_size='4' if preview else '2',
                     volumetric_samples=48 if preview else 96, volumetric_end=6000.0, volumetric_start=0.5,
                     use_shadows=True, shadow_ray_count=1, shadow_step_count=6, volumetric_shadow_samples=16, use_volumetric_shadows=True,
                     clamp_surface_indirect=10.0).items():
        try: setattr(e, k, v)
        except Exception: pass
    s.render.use_motion_blur = True
    try: s.render.motion_blur_shutter = 0.5
    except Exception: pass
    vs = s.view_settings
    try: vs.view_transform = 'AgX'
    except Exception: pass
    try: vs.look = look
    except Exception: pass
    vs.exposure = exposure
    s.render.film_transparent = False
    s.render.image_settings.file_format = 'PNG'
    return s

def gpu5090():
    try:
        p = bpy.context.preferences.addons['cycles'].preferences
        p.compute_device_type = 'OPTIX'; p.refresh_devices()
        for d in p.devices: d.use = (d.type == 'OPTIX' and '5090' in d.name)
    except Exception as ex: print('gpu pick', ex)

def mat(name, color=(0.8, 0.8, 0.8), rough=0.5, metal=0.0, emit=None, estr=0.0, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = estr
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    return m

def emission_mat(name, color, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial'); e = nt.nodes.new('ShaderNodeEmission')
    e.inputs['Color'].default_value = (*color, 1); e.inputs['Strength'].default_value = strength
    nt.links.new(e.outputs[0], o.inputs['Surface']); return m

def volume_mat(name, color=(0.05, 0.05, 0.05), density=1.5, emit=0.0, ecolor=(1, 0.4, 0.05), noise_scale=2.0, blackbody=0.0):
    """Soft-edged volume puff: density = noise * spherical falloff (object coords)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial'); v = nt.nodes.new('ShaderNodeVolumePrincipled')
    tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = noise_scale; nz.inputs['Detail'].default_value = 6
    ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'
    fall = nt.nodes.new('ShaderNodeMapRange'); fall.inputs['From Min'].default_value = 0.9; fall.inputs['From Max'].default_value = 0.15
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    mul2 = nt.nodes.new('ShaderNodeMath'); mul2.operation = 'MULTIPLY'; mul2.inputs[1].default_value = density
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector']); nt.links.new(tc.outputs['Object'], ln.inputs[0])
    nt.links.new(ln.outputs['Value'], fall.inputs['Value'])
    if emit:   # fire: contrast the noise so it breaks into licks instead of a glowing ball
        nz.inputs['Detail'].default_value = 8; nz.inputs['Roughness'].default_value = 0.65
        sb = nt.nodes.new('ShaderNodeMath'); sb.operation = 'SUBTRACT'; sb.inputs[1].default_value = 0.47
        mk = nt.nodes.new('ShaderNodeMath'); mk.operation = 'MULTIPLY'; mk.inputs[1].default_value = 4.0; mk.use_clamp = True
        nt.links.new(nz.outputs['Fac'], sb.inputs[0]); nt.links.new(sb.outputs[0], mk.inputs[0])
        nt.links.new(mk.outputs[0], mul.inputs[0])
    else:
        nt.links.new(nz.outputs['Fac'], mul.inputs[0])
    nt.links.new(fall.outputs['Result'], mul.inputs[1])
    nt.links.new(mul.outputs[0], mul2.inputs[0]); nt.links.new(mul2.outputs[0], v.inputs['Density'])
    v.inputs['Color'].default_value = (*color, 1)
    if emit:
        v.inputs['Emission Strength'].default_value = emit; v.inputs['Emission Color'].default_value = (*ecolor, 1)
    if blackbody:
        v.inputs['Blackbody Intensity'].default_value = blackbody; v.inputs['Temperature'].default_value = 1400
    nt.links.new(v.outputs[0], o.inputs['Volume']); return m

def world_hdri(name='kloofendal_48d_partly_cloudy_puresky', strength=1.0, rot=0.0, haze=0.0):
    s = bpy.context.scene; w = bpy.data.worlds.new('W'); s.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes['Background']; et = nt.nodes.new('ShaderNodeTexEnvironment')
    et.image = bpy.data.images.load(os.path.join(A, 'hdri', name + '.exr'))
    mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord')
    mp.inputs['Rotation'].default_value[2] = math.radians(rot)
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs[0], et.inputs['Vector'])
    nt.links.new(et.outputs[0], bg.inputs['Color']); bg.inputs['Strength'].default_value = strength
    if haze:
        vs = nt.nodes.new('ShaderNodeVolumeScatter'); vs.inputs['Density'].default_value = haze
        vs.inputs['Color'].default_value = (0.75, 0.82, 0.95, 1)
        nt.links.new(vs.outputs[0], nt.nodes['World Output'].inputs['Volume'])
    return w

def world_color(c=(0.004, 0.007, 0.016), strength=1.0):
    s = bpy.context.scene; w = bpy.data.worlds.new('W'); s.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (*c, 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = strength

def sun(elev=35, azim=140, strength=4.0, color=(1.0, 0.95, 0.88), angle=1.5):
    d = bpy.data.lights.new('Sun', 'SUN'); d.energy = strength; d.color = color; d.angle = math.radians(angle)
    o = bpy.data.objects.new('Sun', d); bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = Euler((math.radians(90 - elev), 0, math.radians(azim)))
    return o

def link(o):
    bpy.context.scene.collection.objects.link(o); return o

def plane(size, loc=(0, 0, 0), m=None, name='Plane'):
    bpy.ops.mesh.primitive_plane_add(size=size, location=loc); o = bpy.context.object; o.name = name
    if m: o.data.materials.append(m)
    return o

def farmland_mat(seed=1, cell=140.0):
    """Patchwork of fields (voronoi cells) + fine detail texture + track lines between fields."""
    m = bpy.data.materials.new('Farmland'); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.95
    tc = nt.nodes.new('ShaderNodeTexCoord')
    vor = nt.nodes.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 1.0 / cell
    vor.inputs['Randomness'].default_value = 0.85
    try: vor.voronoi_dimensions = '2D'
    except Exception: pass
    nt.links.new(tc.outputs['Object'], vor.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); cr = ramp.color_ramp; cr.interpolation = 'CONSTANT'
    cols = [(0.13, 0.20, 0.05), (0.32, 0.28, 0.10), (0.20, 0.27, 0.07), (0.42, 0.33, 0.16), (0.09, 0.16, 0.05), (0.36, 0.36, 0.14), (0.26, 0.19, 0.10)]
    cr.elements[0].color = (*cols[0], 1); cr.elements[1].position = 1.0 / len(cols); cr.elements[1].color = (*cols[1], 1)
    for i, c in enumerate(cols[2:], start=2):
        el = cr.elements.new(i / len(cols)); el.color = (*c, 1)
    sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(vor.outputs['Color'], sep.inputs[0])
    nt.links.new(sep.outputs[0], ramp.inputs['Fac'])
    # detail
    img = nt.nodes.new('ShaderNodeTexImage'); img.image = bpy.data.images.load(os.path.join(A, 'tex', 'aerial_grass_rock_diff_2k.jpg'))
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / 18.0, 1 / 18.0, 1)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs[0], img.inputs['Vector'])
    ov = nt.nodes.new('ShaderNodeMix'); ov.data_type = 'RGBA'; ov.blend_type = 'OVERLAY'; ov.inputs['Factor'].default_value = 0.55
    nt.links.new(ramp.outputs['Color'], ov.inputs['A']); nt.links.new(img.outputs['Color'], ov.inputs['B'])
    # furrow stripes inside fields
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 0.08; wv.inputs['Distortion'].default_value = 0.3
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    mx2 = nt.nodes.new('ShaderNodeMix'); mx2.data_type = 'RGBA'; mx2.blend_type = 'MULTIPLY'; mx2.inputs['Factor'].default_value = 0.18
    nt.links.new(ov.outputs['Result'], mx2.inputs['A']); nt.links.new(wv.outputs['Color'], mx2.inputs['B'])
    # tracks between fields (voronoi distance to edge)
    ve = nt.nodes.new('ShaderNodeTexVoronoi'); ve.feature = 'DISTANCE_TO_EDGE'; ve.inputs['Scale'].default_value = 1.0 / cell
    ve.inputs['Randomness'].default_value = 0.85
    try: ve.voronoi_dimensions = '2D'
    except Exception: pass
    nt.links.new(tc.outputs['Object'], ve.inputs['Vector'])
    th = nt.nodes.new('ShaderNodeMapRange'); th.inputs['From Min'].default_value = 0.0; th.inputs['From Max'].default_value = 0.012
    th.inputs['To Min'].default_value = 1.0; th.inputs['To Max'].default_value = 0.0; th.clamp = True
    nt.links.new(ve.outputs['Distance'], th.inputs['Value'])
    mx3 = nt.nodes.new('ShaderNodeMix'); mx3.data_type = 'RGBA'; mx3.inputs['B'].default_value = (0.42, 0.38, 0.30, 1)
    nt.links.new(th.outputs['Result'], mx3.inputs['Factor']); nt.links.new(mx2.outputs['Result'], mx3.inputs['A'])
    nt.links.new(mx3.outputs['Result'], b.inputs['Base Color'])
    return m

def ground(size=60000, seed=1):
    g = plane(size, (0, 0, 0), farmland_mat(seed), 'Ground')
    return g

def house(loc, rot, w, d, h, wall_m, roof_m, coll):
    x, y, z = loc
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, h / 2)); b = bpy.context.object
    b.scale = (w, d, h); b.rotation_euler[2] = rot; b.data.materials.append(wall_m)
    # gable roof = triangular prism
    rh = w * 0.45
    verts = [(-w/2-0.4, -d/2-0.4, 0), (w/2+0.4, -d/2-0.4, 0), (0, -d/2-0.4, rh), (-w/2-0.4, d/2+0.4, 0), (w/2+0.4, d/2+0.4, 0), (0, d/2+0.4, rh)]
    faces = [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (0, 2, 5, 3)]
    me = bpy.data.meshes.new('roof'); me.from_pydata(verts, [], faces); me.update()
    r = bpy.data.objects.new('roof', me); r.location = (x, y, h); r.rotation_euler[2] = rot
    r.data.materials.append(roof_m)
    for o in (b, r):
        for c in o.users_collection: c.objects.unlink(o)
        coll.objects.link(o)
    return b, r

def tree(loc, s, m_leaf, m_trunk, coll):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=s, location=(loc[0], loc[1], s * 1.6)); t = bpy.context.object
    t.scale = (1, 1, 1.15); t.data.materials.append(m_leaf)
    for c in t.users_collection: c.objects.unlink(t)
    coll.objects.link(t)
    return t

def village(center=(0, 0), n=70, radius=260, seed=3, coll_name='Village'):
    random.seed(seed)
    coll = bpy.data.collections.new(coll_name); bpy.context.scene.collection.children.link(coll)
    walls = [mat('wall%d' % i, c, 0.85) for i, c in enumerate([(0.82, 0.80, 0.74), (0.86, 0.84, 0.78), (0.74, 0.66, 0.55), (0.9, 0.88, 0.84), (0.68, 0.70, 0.66)])]
    roofs = []
    for i, f in enumerate(['clay_roof_tiles', 'red_slate_roof_tiles_01']):
        m = bpy.data.materials.new('roof%d' % i); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
        im = nt.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(os.path.join(A, 'tex', f + '_diff_2k.jpg'))
        nt.links.new(im.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.8; roofs.append(m)
    roofs += [mat('roofg', (0.18, 0.2, 0.22), 0.6), mat('roofr', (0.45, 0.12, 0.07), 0.7)]
    leaf = mat('leaf', (0.05, 0.12, 0.03), 0.9); trunk = mat('trunk', (0.1, 0.07, 0.05), 0.9)
    road = mat('road', (0.16, 0.15, 0.14), 0.95)
    cx, cy = center
    # two crossing roads
    for ang in (0.2, 1.75):
        bpy.ops.mesh.primitive_plane_add(size=1, location=(cx, cy, 0.05)); r = bpy.context.object
        r.scale = (radius * 3, 7, 1); r.rotation_euler[2] = ang; r.data.materials.append(road)
    houses = []
    for i in range(n):
        ang = random.choice([0.2, 1.75]); along = random.uniform(-radius, radius); off = random.choice([-1, 1]) * random.uniform(14, 40)
        x = cx + math.cos(ang) * along - math.sin(ang) * off; y = cy + math.sin(ang) * along + math.cos(ang) * off
        w, d = random.uniform(8, 12), random.uniform(9, 15); h = random.uniform(3.2, 6.5)
        houses.append(house((x, y, 0), ang + random.uniform(-0.05, 0.05), w, d, h, random.choice(walls), random.choice(roofs), coll))
    for i in range(int(n * 2.2)):
        a = random.uniform(0, 2 * math.pi); rr = random.uniform(20, radius * 1.15)
        tree((cx + math.cos(a) * rr, cy + math.sin(a) * rr), random.uniform(3, 6), leaf, trunk, coll)
    return coll

def load_mig(name='MiG'):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(A, 'mig29', 'scene.gltf'))
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name, None); link(root)
    meshes = [o for o in new if o.type == 'MESH']
    # world-space bbox
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    L = mx.x - mn.x; sc = 17.3 / L
    ctr = (mn + mx) / 2
    parts = {}
    for o in meshes:
        mw = o.matrix_world.copy(); o.parent = None
        o.matrix_world = Matrix.Scale(sc, 4) @ Matrix.Translation(-ctr) @ mw
        o.parent = root; o.matrix_parent_inverse = Matrix.Identity(4)
        parts[o.name] = o
    for o in new:
        if o.type != 'MESH': bpy.data.objects.remove(o, do_unlink=True)
    root['len'] = 17.3
    print('MIG parts', list(parts.keys()), 'bbox', mn, mx, 'scale', sc)
    return root, parts

def nozzle_points(root):
    """Approximate nozzle exits in MiG local coords (nose = +X): tail end, two engines ±1.1 m."""
    return [Vector((-8.4, -1.15, -0.25)), Vector((-8.4, 1.15, -0.25))]

def key_path(obj, fn, f0, f1, bank_fn=None, pitch_add=0.0):
    """fn(frame)->Vector position. Orients +X along velocity, rolls by bank_fn(frame) radians."""
    for f in range(f0, f1 + 1):
        p = fn(f); q = fn(f + 1); v = (q - p)
        if v.length < 1e-6: v = Vector((1, 0, 0))
        yaw = math.atan2(v.y, v.x); pitch = math.atan2(v.z, math.hypot(v.x, v.y)) + pitch_add
        roll = bank_fn(f) if bank_fn else 0.0
        obj.location = p
        obj.rotation_mode = 'ZYX'
        obj.rotation_euler = Euler((roll, -pitch, yaw), 'ZYX')
        obj.keyframe_insert('location', frame=f); obj.keyframe_insert('rotation_euler', frame=f)
    linear(obj)

def linear(obj):
    ad = obj.animation_data
    if ad and ad.action:
        try:
            for fc in ad.action.fcurves:
                for k in fc.keyframe_points: k.interpolation = 'LINEAR'
        except Exception:
            pass

def camera(lens=35, name='Cam', clip_end=60000):
    c = bpy.data.cameras.new(name); c.lens = lens; c.clip_end = clip_end; c.clip_start = 0.3
    o = bpy.data.objects.new(name, c); link(o); bpy.context.scene.camera = o
    return o

def key_cam(cam, fn, f0, f1, shake=0.0, seed=7):
    """fn(f)->(loc, target, lens). Adds handheld/turbulence shake (metres, scaled)."""
    random.seed(seed)
    ph = [random.uniform(0, 100) for _ in range(6)]
    for f in range(f0, f1 + 1):
        loc, tgt, lens = fn(f)
        t = f / FPS
        jit = Vector((math.sin(t * 9.1 + ph[0]) + 0.5 * math.sin(t * 23.7 + ph[1]),
                      math.sin(t * 8.3 + ph[2]) + 0.5 * math.sin(t * 19.1 + ph[3]),
                      math.sin(t * 7.7 + ph[4]) + 0.5 * math.sin(t * 21.3 + ph[5]))) * shake
        cam.location = loc + jit
        d = (tgt - cam.location)
        cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        cam.data.lens = lens
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
        cam.data.keyframe_insert('lens', frame=f)
    linear(cam)

def puff(loc, r, m, coll=None):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1, location=loc); o = bpy.context.object
    o.scale = (r, r, r); o.data.materials.append(m); o.rotation_euler = (random.random() * 6, random.random() * 6, random.random() * 6)
    if coll:
        for c in o.users_collection: c.objects.unlink(o)
        coll.objects.link(o)
    return o

def smoke_trail(world_fn, f0, f1, every=1, r0=1.2, grow=0.14, rmax=22.0, dark=0.035, density=1.8, fire=True, coll_name='Smoke', life=None, pre=90):
    """world_fn(f) -> world position of the emitter at frame f. Puffs stay where emitted and grow (+ rise)."""
    coll = bpy.data.collections.new(coll_name); bpy.context.scene.collection.children.link(coll)
    ms = [volume_mat('smk%d' % i, (dark * (1 + 0.5 * i),) * 3, density, noise_scale=1.2 + 0.5 * i) for i in range(3)]
    mf = volume_mat('fire', (0.2, 0.08, 0.02), 4.0, emit=9.0, ecolor=(1.0, 0.38, 0.06), noise_scale=2.5)
    endf = bpy.context.scene.frame_end
    for f in range(f0 - pre, f1 + 1, every):
        p = world_fn(f)
        o = puff(p, r0, random.choice(ms), coll)
        sz0 = 0.001
        for k in (f - 1, f, f + 20, f + 60, endf + 1):
            if k < f:
                s_ = sz0
            else:
                age = k - f; s_ = min(rmax, r0 + grow * age * (1 + 0.02 * age))
            o.scale = (s_,) * 3; o.location = p + Vector((0, 0, 0.04 * max(0, k - f)))
            o.keyframe_insert('scale', frame=k); o.keyframe_insert('location', frame=k)
        if fire and f >= f0 - 8:
            o2 = puff(p, r0 * 0.8, mf, coll)
            for k, s_ in ((f - 1, 0.001), (f, r0 * 0.6), (f + 2, r0 * 0.95), (f + 4, 0.001)):
                o2.scale = (s_,) * 3; o2.keyframe_insert('scale', frame=k)
    return coll

def flicker_light(loc, color, energy, f0, f1, parent=None, radius=1.5, seed=2, name='Fire'):
    L = bpy.data.lights.new(name, 'POINT'); L.color = color; L.shadow_soft_size = radius
    o = bpy.data.objects.new(name, L); link(o); o.location = loc
    if parent: o.parent = parent
    random.seed(seed)
    for f in range(f0, f1 + 1, 2):
        L.energy = energy * random.uniform(0.6, 1.25); L.keyframe_insert('energy', frame=f)
    return o

def fire_cone(parent, local, length=7.0, radius=0.7, strength=60):
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=radius, radius2=0.05, depth=length, location=(0, 0, 0)); c = bpy.context.object
    c.rotation_euler = (0, math.radians(-90), 0); c.data.materials.append(flame_mat('flame', (1.0, 0.55, 0.15), strength * 0.6))
    c.parent = parent; c.location = local + Vector((-length / 2, 0, 0))
    return c

def explosion(loc, f0, scale=1.0, coll_name='Boom'):
    coll = bpy.data.collections.new(coll_name); bpy.context.scene.collection.children.link(coll)
    mfs = [volume_mat('boomfire%d' % j, (0.25, 0.1, 0.03), 5.0, emit=e, ecolor=c, noise_scale=n) for j, (e, c, n) in
           enumerate([(7.0, (1.0, 0.5, 0.1), 3.0), (4.5, (1.0, 0.33, 0.05), 2.2), (2.5, (0.9, 0.2, 0.03), 3.6)])]
    mss = [volume_mat('boomsmoke%d' % j, (c, c * 0.95, c * 0.9), 1.6, noise_scale=n) for j, (c, n) in enumerate([(0.09, 2.0), (0.14, 2.8), (0.2, 1.6)])]
    random.seed(11)
    for i in range(34):                       # fireball: many small fast puffs that burn out into the smoke
        off = Vector((random.gauss(0, 0.6), random.gauss(0, 0.6), abs(random.gauss(0.4, 0.5)))) * 10 * scale
        o = puff(Vector(loc) + off * 0.3, 1, random.choice(mfs), coll); d = random.randint(0, 5); r = random.uniform(5, 11) * scale
        for k, s_ in ((f0 + d - 1, 0.001), (f0 + d + 1, r * 0.5), (f0 + d + 7, r), (f0 + d + 22, r * 0.8), (f0 + d + 40, 0.001)):
            o.scale = (s_,) * 3; o.keyframe_insert('scale', frame=k)
        o.location = Vector(loc) + off * 0.3; o.keyframe_insert('location', frame=f0 + d)
        o.location = Vector(loc) + off * 1.4 + Vector((0, 0, 14 * scale)); o.keyframe_insert('location', frame=f0 + d + 40)
    for i in range(30):                       # rolling black smoke that takes over and rises
        off = Vector((random.gauss(0, 0.7), random.gauss(0, 0.7), abs(random.gauss(0.6, 0.5)))) * 11 * scale
        o = puff(Vector(loc) + off, 1, random.choice(mss), coll); d = random.randint(3, 16); r = random.uniform(8, 15) * scale
        for k, s_ in ((f0 + d - 1, 0.001), (f0 + d + 6, r * 0.6), (f0 + d + 40, r), (f0 + d + 160, r * 1.7)):
            o.scale = (s_,) * 3; o.keyframe_insert('scale', frame=k)
        o.location = Vector(loc) + off; o.keyframe_insert('location', frame=f0 + d)
        o.location = Vector(loc) + off + Vector((6 * scale, 2 * scale, (45 + random.uniform(0, 30)) * scale)); o.keyframe_insert('location', frame=f0 + d + 160)
    ms = mss[0]
    # ground shock / dust ring
    dust = volume_mat('dust', (0.35, 0.3, 0.22), 0.8, noise_scale=2.5)
    for i in range(16):
        a = i / 16 * 2 * math.pi; o = puff(Vector(loc), 1, dust, coll)
        for k, rr, s_ in ((f0, 2, 0.001), (f0 + 2, 6, 4 * scale), (f0 + 20, 45, 9 * scale), (f0 + 70, 70, 12 * scale)):
            o.location = Vector(loc) + Vector((math.cos(a) * rr * scale, math.sin(a) * rr * scale, 2 * scale)); o.keyframe_insert('location', frame=k)
            o.scale = (s_,) * 3; o.keyframe_insert('scale', frame=k)
    # smoke column
    for i in range(12):
        o = puff(Vector(loc) + Vector((random.uniform(-4, 4), random.uniform(-4, 4), 10 + i * 9)) * scale, 1, ms, coll)
        for k, s_ in ((f0 + 10 + i * 3, 0.001), (f0 + 20 + i * 3, 10 * scale), (f0 + 120, 18 * scale)):
            o.scale = (s_,) * 3; o.keyframe_insert('scale', frame=k)
    L = bpy.data.lights.new('Flash', 'POINT'); L.color = (1, 0.55, 0.2); L.shadow_soft_size = 8
    lo = bpy.data.objects.new('Flash', L); link(lo); lo.location = Vector(loc) + Vector((0, 0, 8))
    for k, e in ((f0 - 1, 0), (f0, 6e7 * scale), (f0 + 6, 3e7 * scale), (f0 + 30, 6e6 * scale), (f0 + 120, 2e6 * scale)):
        L.energy = e; L.keyframe_insert('energy', frame=k)
    # debris
    dm = mat('debris', (0.08, 0.08, 0.08), 0.6, 0.5)
    for i in range(40):
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.data.materials.append(dm)
        o.scale = (random.uniform(0.3, 1.5), random.uniform(0.2, 1.0), random.uniform(0.05, 0.3))
        v = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(0.4, 1.5))) * random.uniform(15, 40) * scale
        for k in range(f0, f0 + 60, 3):
            t = (k - f0) / FPS
            o.location = Vector(loc) + v * t + Vector((0, 0, -4.9 * t * t)); o.keyframe_insert('location', frame=k)
            o.rotation_euler = (t * 7 + i, t * 5, t * 3); o.keyframe_insert('rotation_euler', frame=k)
        o.scale = (0.001,) * 3; o.keyframe_insert('scale', frame=f0 - 1)
        o.scale = (random.uniform(0.3, 1.5), random.uniform(0.2, 1.0), random.uniform(0.05, 0.3)); o.keyframe_insert('scale', frame=f0)
        for c in o.users_collection: c.objects.unlink(o)
        coll.objects.link(o)
    return coll

def pilot(parent=None, loc=(0, 0, 0)):
    """Stylised pilot: olive flight suit, white/grey helmet with dark visor + oxygen mask."""
    root = bpy.data.objects.new('Pilot', None); link(root); root.location = loc
    if parent: root.parent = parent
    suit = mat('suit', (0.12, 0.14, 0.07), 0.8); helm = mat('helm', (0.75, 0.76, 0.74), 0.35)
    visor = mat('visor', (0.01, 0.01, 0.012), 0.05, 0.6); mask = mat('mask', (0.08, 0.09, 0.08), 0.6)
    def add(prim, sc, lc, m, **kw):
        getattr(bpy.ops.mesh, prim)(location=lc, **kw); o = bpy.context.object; o.scale = sc; o.data.materials.append(m)
        bpy.ops.object.shade_smooth(); o.parent = root; return o
    add('primitive_uv_sphere_add', (0.22, 0.2, 0.32), (0, 0, 0.35), suit)          # torso
    add('primitive_uv_sphere_add', (0.16, 0.16, 0.17), (0.02, 0, 0.85), helm)      # helmet
    add('primitive_uv_sphere_add', (0.09, 0.13, 0.07), (0.13, 0, 0.86), visor)     # visor
    add('primitive_uv_sphere_add', (0.07, 0.06, 0.07), (0.14, 0, 0.74), mask)      # mask
    for sy in (-1, 1):
        add('primitive_cylinder_add', (0.06, 0.06, 0.26), (0.18, sy * 0.2, 0.3), suit)   # arms
        add('primitive_cylinder_add', (0.08, 0.08, 0.3), (0.35, sy * 0.12, 0.05), suit)  # thighs
    return root

def seat(parent=None, loc=(0, 0, 0), with_pilot=True):
    root = bpy.data.objects.new('Seat', None); link(root); root.location = loc
    if parent: root.parent = parent
    dk = mat('seatdk', (0.05, 0.05, 0.05), 0.5, 0.3); gr = mat('seatgr', (0.15, 0.17, 0.13), 0.6)
    ylw = mat('ylw', (0.9, 0.7, 0.05), 0.4); red = mat('seatred', (0.5, 0.04, 0.03), 0.5)
    def box(sc, lc, m):
        bpy.ops.mesh.primitive_cube_add(size=1, location=lc); o = bpy.context.object; o.scale = sc; o.data.materials.append(m)
        bpy.ops.object.modifier_add(type='BEVEL'); o.modifiers[-1].width = 0.02; o.parent = root; return o
    box((0.55, 0.55, 0.12), (0.15, 0, 0), gr); box((0.14, 0.6, 1.05), (-0.18, 0, 0.5), dk)
    box((0.18, 0.4, 0.3), (-0.12, 0, 1.15), gr); box((0.05, 0.5, 0.06), (0.3, 0, 0.08), ylw)
    box((0.22, 0.06, 0.9), (-0.22, -0.34, 0.45), dk); box((0.22, 0.06, 0.9), (-0.22, 0.34, 0.45), dk)
    box((0.3, 0.3, 0.25), (-0.05, 0, -0.2), red)
    if with_pilot: pilot(root, (0.0, 0, 0.05))
    return root

def rocket_flame(parent, local=(0, 0, -0.35), length=3.0, strength=120):
    bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.25, radius2=0.02, depth=length, location=(0, 0, 0)); c = bpy.context.object
    c.data.materials.append(flame_mat('rflame', (1.0, 0.75, 0.35), strength * 0.5)); c.parent = parent
    c.rotation_euler = (math.radians(180), 0, 0); c.location = Vector(local) + Vector((0, 0, -length / 2))
    return c

def parachute(parent=None, loc=(0, 0, 0), r=4.5):
    root = bpy.data.objects.new('Chute', None); link(root); root.location = loc
    if parent: root.parent = parent
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=14, radius=r, location=(0, 0, 0)); c = bpy.context.object
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
    for v in c.data.vertices: v.select = v.co.z < -0.05
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.delete(type='VERT'); bpy.ops.object.mode_set(mode='OBJECT')
    c.scale = (1, 1, 0.55); c.location = (0, 0, 7.0)
    m = bpy.data.materials.new('chute'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    gc = nt.nodes.new('ShaderNodeTexCoord'); g = nt.nodes.new('ShaderNodeTexGradient'); g.gradient_type = 'RADIAL'
    mt = nt.nodes.new('ShaderNodeMath'); mt.operation = 'MULTIPLY'; mt.inputs[1].default_value = 14
    fr = nt.nodes.new('ShaderNodeMath'); fr.operation = 'FRACT'; gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.5
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['A'].default_value = (0.9, 0.9, 0.88, 1); mx.inputs['B'].default_value = (0.85, 0.25, 0.05, 1)
    nt.links.new(gc.outputs['Object'], g.inputs['Vector']); nt.links.new(g.outputs['Fac'], mt.inputs[0]); nt.links.new(mt.outputs[0], fr.inputs[0])
    nt.links.new(fr.outputs[0], gt.inputs[0]); nt.links.new(gt.outputs[0], mx.inputs['Factor']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.7
    try: b.inputs['Subsurface Weight'].default_value = 0.0
    except Exception: pass
    c.data.materials.append(m); bpy.ops.object.shade_smooth()
    bpy.ops.object.modifier_add(type='SOLIDIFY'); c.modifiers[-1].thickness = 0.03
    c.parent = root
    lm = mat('lines', (0.8, 0.8, 0.8), 0.6)
    for i in range(10):
        a = i / 10 * 2 * math.pi; top = Vector((math.cos(a) * r * 0.98, math.sin(a) * r * 0.98, 7.0)); bot = Vector((0, 0, 1.0))
        mid = (top + bot) / 2; d = top - bot
        bpy.ops.mesh.primitive_cylinder_add(radius=0.01, depth=d.length, location=mid); l = bpy.context.object
        l.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); l.data.materials.append(lm); l.parent = root
    return root

def output(path):
    s = bpy.context.scene; s.render.filepath = path

def render_still(path, frame):
    s = bpy.context.scene; s.frame_set(frame); s.render.filepath = path; bpy.ops.render.render(write_still=True)

def render_anim(dirpath):
    s = bpy.context.scene; s.render.filepath = os.path.join(dirpath, '')
    s.render.image_settings.file_format = 'JPEG'; s.render.image_settings.quality = 95
    bpy.ops.render.render(animation=True)

# ---------------- satellite ground (real farmland village near Agra, ESRI z18 3.4 km + z16 13.6 km) + 3D village patch
SAT18, SAT16, SAT13, PATCH = 6400 * 0.5316, 6400 * 2.1264, 3200 * 17.011, 2000 * 0.5316

def _sat_mat(name, img, size, fade=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.92
    try: b.inputs['Specular IOR Level'].default_value = 0.2
    except Exception: pass
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / size, 1 / size, 1); mp.inputs['Location'].default_value = (0.5, 0.5, 0)
    im = nt.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(os.path.join(A, 'sat', img)); im.extension = 'EXTEND'
    try: im.interpolation = 'Cubic'
    except Exception: pass
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs[0], im.inputs['Vector'])
    hsv = nt.nodes.new('ShaderNodeHueSaturation'); hsv.inputs['Saturation'].default_value = 1.12; hsv.inputs['Value'].default_value = 1.0
    nt.links.new(im.outputs['Color'], hsv.inputs['Color']); nt.links.new(hsv.outputs['Color'], b.inputs['Base Color'])
    aerial(nt, b)
    if fade:
        # alpha fades out in the outer 12% so the z18 patch melts into the z16 ground
        sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(mp.outputs[0], sep.inputs[0])
        def edge(ch):
            a1 = nt.nodes.new('ShaderNodeMath'); a1.operation = 'SUBTRACT'; a1.inputs[1].default_value = 0.5; nt.links.new(sep.outputs[ch], a1.inputs[0])
            a2 = nt.nodes.new('ShaderNodeMath'); a2.operation = 'ABSOLUTE'; nt.links.new(a1.outputs[0], a2.inputs[0]); return a2
        mxn = nt.nodes.new('ShaderNodeMath'); mxn.operation = 'MAXIMUM'; nt.links.new(edge(0).outputs[0], mxn.inputs[0]); nt.links.new(edge(1).outputs[0], mxn.inputs[1])
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.5; mr.inputs['From Max'].default_value = 0.44
        nt.links.new(mxn.outputs[0], mr.inputs['Value'])
        out = nt.nodes['Material Output']; cur = out.inputs['Surface'].links[0].from_socket
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); m2 = nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(mr.outputs['Result'], m2.inputs['Fac']); nt.links.new(tr.outputs[0], m2.inputs[1]); nt.links.new(cur, m2.inputs[2]); nt.links.new(m2.outputs[0], out.inputs['Surface'])
        try: m.surface_render_method = 'DITHERED'
        except Exception: pass
    return m

HAZE = (0.56, 0.66, 0.84)
def aerial(nt, bsdf, k=9000.0, strength=1.25):
    """Mix the surface toward a sky-coloured glow by camera distance: 1 - exp(-d/k)."""
    out = nt.nodes['Material Output']; cd = nt.nodes.new('ShaderNodeCameraData')
    d = nt.nodes.new('ShaderNodeMath'); d.operation = 'DIVIDE'; d.inputs[1].default_value = -k; nt.links.new(cd.outputs['View Distance'], d.inputs[0])
    ex = nt.nodes.new('ShaderNodeMath'); ex.operation = 'EXPONENT'; nt.links.new(d.outputs[0], ex.inputs[0])
    f = nt.nodes.new('ShaderNodeMath'); f.operation = 'SUBTRACT'; f.inputs[0].default_value = 1.0; f.use_clamp = True; nt.links.new(ex.outputs[0], f.inputs[1])
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*HAZE, 1); em.inputs['Strength'].default_value = strength
    mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(f.outputs[0], mx.inputs['Fac']); nt.links.new(bsdf.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface'])

def sat_ground(patch=True, offset=(0, 0)):
    g13 = plane(SAT13, (offset[0], offset[1], -18.0), _sat_mat('sat13', 'sat_z13.jpg', SAT13), 'Sat13')
    g16 = plane(SAT16, (offset[0], offset[1], -5.0), _sat_mat('sat16', 'sat_z16.jpg', SAT16, fade=True), 'Sat16')
    fm = mat('farfield', (0.20, 0.19, 0.12), 0.95); aerial(fm.node_tree, fm.node_tree.nodes['Principled BSDF'])
    big = plane(400000, (0, 0, -50.0), fm, 'FarField')
    g18 = plane(SAT18, (offset[0], offset[1], 0.0), _sat_mat('sat18', 'sat_z18.jpg', SAT18, fade=True), 'Sat18')
    # planes are positioned at offset and use Object coords, so the mapping stays centred (0.5)
    if patch:
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=1000, y_subdivisions=1000, size=PATCH, location=(offset[0], offset[1], 0.25)); p = bpy.context.object; p.name = 'VillagePatch'
        p.data.materials.append(g18.data.materials[0])
        tex = bpy.data.textures.new('vh', 'IMAGE'); tex.image = bpy.data.images.load(os.path.join(A, 'sat', 'height_village.png'))
        tex.image.colorspace_settings.name = 'Non-Color'; tex.extension = 'EXTEND'
        try: tex.use_interpolation = False
        except Exception: pass
        dm = p.modifiers.new('disp', 'DISPLACE'); dm.texture = tex; dm.texture_coords = 'UV'; dm.strength = 12.0; dm.mid_level = 0.0
        p.data.polygons.foreach_set('use_smooth', [False] * len(p.data.polygons))
    return g16

def flame_mat(name, color=(1.0, 0.45, 0.08), strength=40.0):
    """Emission that fades along the cone (generated Z) and flickers with noise; transparent elsewhere."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial'); e = nt.nodes.new('ShaderNodeEmission'); t = nt.nodes.new('ShaderNodeBsdfTransparent')
    mx = nt.nodes.new('ShaderNodeMixShader'); tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 6; nz.inputs['Detail'].default_value = 4
    nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(tc.outputs['Generated'], nz.inputs['Vector'])
    pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 1.6; nt.links.new(sep.outputs['Z'], pw.inputs[0])
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; nt.links.new(pw.outputs[0], mul.inputs[0]); nt.links.new(nz.outputs['Fac'], mul.inputs[1])
    mul2 = nt.nodes.new('ShaderNodeMath'); mul2.operation = 'MULTIPLY'; mul2.inputs[1].default_value = 1.8; mul2.use_clamp = True; nt.links.new(mul.outputs[0], mul2.inputs[0])
    bb = nt.nodes.new('ShaderNodeMix'); bb.data_type = 'RGBA'; bb.inputs['A'].default_value = (1.0, 0.12, 0.02, 1); bb.inputs['B'].default_value = (*color, 1)
    nt.links.new(mul2.outputs[0], bb.inputs['Factor']); nt.links.new(bb.outputs['Result'], e.inputs['Color']); e.inputs['Strength'].default_value = strength
    nt.links.new(mul2.outputs[0], mx.inputs['Fac']); nt.links.new(t.outputs[0], mx.inputs[1]); nt.links.new(e.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], o.inputs['Surface'])
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    return m
