# Story 1 shots. Run: blender -b --factory-startup --python shots.py -- SHOT MODE [frame]
#   MODE = still (preview frame -> jpg) | final (all frames -> jpg sequence)
import bpy, sys, os, math, random, json
sys.path.insert(0, r'E:\blender\s01'); import lib
from mathutils import Vector, Matrix, Euler
OUT = r'D:\aifilm\out\rtx5090\test\bl_s01'; FR = r'E:\blender\s01\frames'
V = 85.0 / 30.0                       # jet speed, metres per frame (~300 km/h)
VILLAGE = Vector((0, 0, 0)); FIELD = Vector((470, 540, 0))  # farmland 716 m NE of the village centre
DUR = dict(S01=108, S02=42, S03=45, S04=75, S05=150, S06=120, S07=120, S08=144, S09=84, S10=204, S11=72, S12=111, S13=135, S14=93, S15=132, S16=165)

def M(o, f):
    bpy.context.scene.frame_set(f); return o.matrix_world.copy()

def mig_clean(parts, gear=False):
    for n, o in parts.items():
        if n in ('Object_16', 'Object_18') and not gear: o.hide_render = True    # gear down + gear lights
        if n == 'Object_14' and gear: o.hide_render = True
    return parts

def canopy(parts): return parts['Object_6']

def cockpit_seat_loc(parts):
    c = parts['Object_6']; pts = [Vector(v) for v in c.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    loc = c.matrix_parent_inverse @ c.matrix_basis @ ((mn + mx) / 2)
    return Vector((loc.x - 0.3, 0, loc.z - 1.05))

def su27_seat():
    """Seat (kreslo) + seated pilot lifted from the Su-27 model, scaled cm->m, centred on the seat pan."""
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(lib.A, 'su27', 'scene.gltf'))
    new = [o for o in bpy.data.objects if o not in before]
    keep = [o for o in new if o.type == 'MESH' and o.data.materials and o.data.materials[0].name.startswith(('kreslo', 'pilot'))]
    root = bpy.data.objects.new('SeatPilot', None); lib.link(root)
    pts = [o.matrix_world @ Vector(c) for o in keep for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    h = mx.z - mn.z; sc = 1.45 / h; ctr = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
    # su27 model: nose = -Y in its own frame? rotate so the pilot faces +X
    for o in keep:
        mw = o.matrix_world.copy(); o.parent = None
        o.matrix_world = Matrix.Rotation(math.radians(90), 4, 'Z') @ Matrix.Scale(sc, 4) @ Matrix.Translation(-ctr) @ mw
        o.parent = root; o.matrix_parent_inverse = Matrix.Identity(4)
    for o in new:
        if o not in keep: bpy.data.objects.remove(o, do_unlink=True)
    print('SEAT size', (mx - mn) * sc)
    return root

def jet(path, f0, f1, bank=None, gear=False, fire=True, smoke=True, every=2, pitch_add=0.0, rmax=22, cockpit_red=False):
    root, parts = lib.load_mig(); mig_clean(parts, gear)
    lib.key_path(root, path, f0 - 100, f1 + 2, bank, pitch_add)
    nz = lib.nozzle_points(root)[0]
    if fire:
        lib.fire_cone(root, nz, 6.0, 0.55, 80); lib.flicker_light(nz + Vector((-1.5, 0, 0)), (1, 0.45, 0.12), 1.5e4, f0, f1, root)
    if smoke:
        lib.smoke_trail(lambda f: M(root, f) @ (nz + Vector((-2.5, 0, 0))), f0, f1, every=every, rmax=rmax)
    if cockpit_red:
        sl = cockpit_seat_loc(parts)
        L = bpy.data.lights.new('Warn', 'POINT'); L.color = (1, 0.05, 0.03); L.shadow_soft_size = 0.2
        lo = bpy.data.objects.new('Warn', L); lib.link(lo); lo.parent = root; lo.location = sl + Vector((0.9, 0, 0.7))
        for f in range(f0, f1 + 1):
            L.energy = 900 if (f // 7) % 2 == 0 else 60; L.keyframe_insert('energy', frame=f)
    return root, parts

def outdoor(seed=1, hdri='kloofendal_48d_partly_cloudy_puresky', village=True, rot=0, sun_az=140, haze=0.0):
    lib.world_hdri(hdri, 1.0, rot, haze); lib.sun(38, sun_az, 4.5); lib.sat_ground(patch=village)

def straight(start, heading_deg, climb=0.0, speed=V):
    h = math.radians(heading_deg); d = Vector((math.cos(h), math.sin(h), 0))
    return lambda f: Vector(start) + d * speed * f + Vector((0, 0, climb * f))

def follow_cam(root, local_cam, local_tgt, lens, f0, f1, shake=0.08):
    cam = lib.camera(lens)
    lib.key_cam(cam, lambda f: (M(root, f) @ Vector(local_cam), M(root, f) @ Vector(local_tgt), lens), f0, f1, shake)
    return cam

# ---------------------------------------------------------------- shots
def S01(n):
    outdoor(); p = straight((-200, -40, 175), 0, -0.12)
    root, parts = jet(p, 1, n)
    follow_cam(root, (-2, -46, 14), (-11, 0, -3), 24, 1, n, 0.12)

def S02(n):
    outdoor(); p = straight((-300, -40, 160), 0, -0.12)
    root, parts = jet(p, 1, n, every=1)
    follow_cam(root, (-5.5, -10.5, 1.8), (-10, 0, -0.4), 22, 1, n, 0.05)

def S03(n):
    outdoor(); p = straight((-250, -40, 155), 0, -0.12)
    root, parts = jet(p, 1, n, cockpit_red=True)
    sp = su27_seat(); sp.parent = root; sp.location = cockpit_seat_loc(parts)
    sl = cockpit_seat_loc(parts)
    follow_cam(root, sl + Vector((5.5, -3.2, 1.8)), sl + Vector((0.2, 0, 0.95)), 50, 1, n, 0.03)

def S04(n):
    outdoor(); p = straight((-200, -40, 150), 0, -0.12)
    root, parts = jet(p, 1, n, cockpit_red=True)
    sl = cockpit_seat_loc(parts); sp = su27_seat(); sp.parent = root; sp.location = sl
    c = canopy(parts); fly = 18
    # canopy blows up and back relative to the jet
    for f in range(1, n + 1):
        t = max(0, f - fly) / 30.0
        c.location = Vector((0, 0, 0)) + Vector((-14 * t * t * 3, 0, 9 * t - 4 * t * t)) if f > fly else Vector((0, 0, 0))
        c.rotation_euler = (0, -2.2 * t, 0.3 * t); c.keyframe_insert('location', frame=f); c.keyframe_insert('rotation_euler', frame=f)
    mp = lib.volume_mat('popsmoke', (0.5, 0.5, 0.5), 0.6, noise_scale=3)
    for i in range(6):
        o = lib.puff(sl + Vector((random.uniform(-1.5, 0.5), random.uniform(-0.5, 0.5), 1.2)), 1, mp); o.parent = root
        for k, s_ in ((fly - 1, 0.001), (fly, 0.3), (fly + 10, 0.9), (n, 1.3)):
            o.scale = (s_,) * 3; o.keyframe_insert('scale', frame=k)
    follow_cam(root, sl + Vector((2.0, -9.5, 2.4)), sl + Vector((-0.5, 0, 1.4)), 35, 1, n, 0.06)

def S05(n):
    """Seat rockets out — slow motion (jet at 25% speed)."""
    outdoor(); p = straight((-150, -40, 150), 0, -0.03, V * 0.25)
    root, parts = jet(p, 1, n, every=3)
    canopy(parts).hide_render = True
    sl = cockpit_seat_loc(parts); sp = su27_seat()
    lib.rocket_flame(sp, (0, 0, -0.1), 2.6, 160)
    lib.flicker_light((0, 0, -1.2), (1, 0.6, 0.25), 8e4, 1, n, sp)
    for f in range(1, n + 1):
        mw = M(root, f); t = (f - 1) / 30.0
        rise = 30 * t * t * 0.5 if t < 1.2 else 21.6 + 36 * (t - 1.2) - 4 * (t - 1.2) ** 2
        sp.location = mw @ sl + Vector((-1.2 * t * t, 0, rise)); sp.rotation_euler = (0.05 * math.sin(t * 3), -0.25 * t, 0)
        sp.keyframe_insert('location', frame=f); sp.keyframe_insert('rotation_euler', frame=f)
    lib.linear(sp)
    lib.smoke_trail(lambda f: (M(sp, f) @ Vector((0, 0, -1.6))), 2, n, every=1, r0=0.8, grow=0.10, rmax=7, dark=0.3, density=0.55, fire=False, coll_name='SeatSmoke', pre=0)
    cam = lib.camera(28)
    lib.key_cam(cam, lambda f: (M(sp, f).translation + Vector((6, -13, -1.5)), M(sp, f).translation + Vector((0, 0, -0.5)), 28), 1, n, 0.05)

def S06(n):
    """Empty jet diving at the village."""
    outdoor()
    a = Vector((-260, -30, 210)); b = VILLAGE + Vector((10, 0, 0))
    p = lambda f: a + (b - a) * min(1.0, f / 130.0)
    root, parts = jet(p, 1, n); canopy(parts).hide_render = True
    cam = lib.camera(40)
    lib.key_cam(cam, lambda f: (M(root, f).translation + Vector((-55, -45, 85)), M(root, f).translation.lerp(VILLAGE, 0.08), 50), 1, n, 0.12)

def S08(n):
    """Nine-story block on fire (Yeysk 2022 recreation)."""
    lib.world_hdri('kloppenheim_06_puresky', 0.8, 200, 0.0); lib.sun(22, 250, 3.0, (1, 0.85, 0.7)); lib.sat_ground(patch=False, offset=(-4000, 3000))
    wall = lib.mat('panel', (0.72, 0.70, 0.66), 0.8); win = lib.mat('win', (0.05, 0.07, 0.09), 0.1, 0.2)
    W, D, H = 72, 13, 9 * 2.9
    stripe = lib.mat('stripe', (0.55, 0.28, 0.2), 0.8); slab = lib.mat('slab', (0.62, 0.6, 0.57), 0.85); rail = lib.mat('rail', (0.35, 0.36, 0.38), 0.5, 0.6)
    roofm = lib.mat('roofb', (0.18, 0.18, 0.19), 0.9); glass = lib.mat('glass', (0.25, 0.3, 0.33), 0.05, 0.4)
    def block(x0, y0, rot):
        root = bpy.data.objects.new('Block', None); lib.link(root); root.location = (x0, y0, 0); root.rotation_euler = (0, 0, rot)
        def box(sc, lc, m):
            bpy.ops.mesh.primitive_cube_add(size=1, location=lc); o = bpy.context.object; o.scale = sc; o.data.materials.append(m); o.parent = root; return o
        box((W, D, H), (0, 0, H / 2), wall); box((W + 0.4, D + 0.4, 0.6), (0, 0, H + 0.3), roofm)
        for sx in (-W / 2 + 18, 0, W / 2 - 18): box((1.2, D + 0.3, H), (sx, 0, H / 2), stripe)
        for fl in range(9):
            z = 1.0 + fl * 2.9
            box((W, 0.25, 0.35), (0, -D / 2 - 0.1, z + 2.5), slab)
            for i in range(18):
                x = -W / 2 + 2 + i * 4
                box((1.7, 0.08, 1.5), (x, -D / 2 - 0.06, z + 0.9), win if (i + fl) % 5 else glass)
                if i % 3 == 1 and fl > 0:
                    box((3.4, 1.2, 0.15), (x, -D / 2 - 0.6, z), slab); box((3.4, 0.06, 1.0), (x, -D / 2 - 1.2, z + 0.5), rail)
        return root
    block(0, 0, 0); block(-110, 70, math.radians(90))
    # scorched gap + fire on floors 1-6 at the impact point
    fm = lib.volume_mat('bfire', (0.25, 0.08, 0.02), 4, emit=3.2, ecolor=(1, 0.33, 0.04), noise_scale=2.2)
    sm = lib.volume_mat('bsmoke', (0.05, 0.05, 0.05), 1.6, noise_scale=1.0)
    random.seed(5)
    for i in range(16):
        o = lib.puff(Vector((random.uniform(-14, 4), random.uniform(-9, -4), random.uniform(1, 18))), random.uniform(3, 5), fm)
    for i in range(24):
        z = 15 + i * 4.5
        o = lib.puff(Vector((random.uniform(-14, 4) + i * 1.2, random.uniform(-10, 0), z)), 1, sm)
        for k, s_ in ((1, 5 + i * 0.6), (n, 7 + i * 0.7)):
            o.scale = (s_,) * 3; o.location = Vector((o.location.x + 0.05 * k, o.location.y, z + 0.06 * k)); o.keyframe_insert('scale', frame=k); o.keyframe_insert('location', frame=k)
    lib.flicker_light((-5, -14, 6), (1, 0.45, 0.15), 1.2e5, 1, n, radius=6)
    cam = lib.camera(32)
    lib.key_cam(cam, lambda f: (Vector((70 - f * 0.25, -95 + f * 0.15, 14 + f * 0.02)), Vector((-4, 0, 14)), 32), 1, n, 0.08)

def S09(n):
    """Cockpit POV: he stays, banks away."""
    outdoor(); p = straight((-330, -40, 160), 0, -0.1)
    bank = lambda f: -min(1.0, max(0, f - 45) / 35.0) * math.radians(55)
    root, parts = jet(p, 1, n, bank, cockpit_red=True, smoke=False)
    sl = cockpit_seat_loc(parts); sp = su27_seat(); sp.parent = root; sp.location = sl
    follow_cam(root, sl + Vector((5.5, -3.0, 1.9)), sl + Vector((0.2, 0, 0.95)), 45, 1, n, 0.03)

def curve_path():
    pts = [Vector((-380, -40, 200)), Vector((-60, -20, 185)), Vector((180, 120, 150)), Vector((330, 330, 115)), FIELD + Vector((-60, -70, 70))]
    # Catmull-Rom through pts, parametrised so speed ~ V
    def cr(t):
        n = len(pts) - 1; i = min(int(t), n - 1); u = t - i
        p0 = pts[max(i - 1, 0)]; p1 = pts[i]; p2 = pts[i + 1]; p3 = pts[min(i + 2, n)]
        return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)
    samples = [cr(i / 400 * (len(pts) - 1)) for i in range(401)]
    acc = [0.0]
    for a, b in zip(samples, samples[1:]): acc.append(acc[-1] + (b - a).length)
    def at(f):
        d = max(0.0, f * V * 1.15 + 120)
        for i in range(400):
            if acc[i + 1] >= d: return samples[i].lerp(samples[i + 1], (d - acc[i]) / max(1e-6, acc[i + 1] - acc[i]))
        return samples[-1] + (samples[-1] - samples[-2]).normalized() * (d - acc[-1])
    return at

def S10(n):
    """Wide: he banks the burning jet away from the roofs toward the empty field."""
    outdoor(); p = curve_path()
    bank = lambda f: -math.radians(50) * max(0, min(1, (f - 10) / 30)) * (1 - max(0, min(1, (f - 160) / 40)))
    root, parts = jet(p, 1, n, bank, every=2, rmax=26)
    cam = lib.camera(30)
    lib.key_cam(cam, lambda f: (M(root, f).translation + Vector((-75, -125, 80)), M(root, f).translation.lerp(FIELD, 0.03), 30), 1, n, 0.1)

def S11(n):
    """Under 300 ft: low ejection over the field."""
    outdoor(); p = straight(FIELD + Vector((-170, -200, 88)), 49, -0.35)
    root, parts = jet(p, 1, n, every=1)
    sl = cockpit_seat_loc(parts); sp = su27_seat(); ej = 14
    c = canopy(parts)
    for f in range(1, n + 1):
        mw = M(root, min(f, ej)); t = max(0, f - ej) / 30.0
        base = M(root, f) @ sl if f <= ej else (M(root, ej) @ sl) + (M(root, ej).to_3x3() @ Vector((V * 30 * 0.6, 0, 0))) * t
        sp.location = base + Vector((0, 0, (28 * t - 4.9 * t * t) if f > ej else 0))
        sp.rotation_euler = M(root, f).to_euler() if f <= ej else Euler((0, -0.6 * t, math.radians(49)))
        sp.keyframe_insert('location', frame=f); sp.keyframe_insert('rotation_euler', frame=f)
        c.location = Vector((0, 0, 0)) if f <= ej - 4 else Vector((-6 * (f - ej + 4) / 10.0, 0, 5 * (f - ej + 4) / 10.0)); c.keyframe_insert('location', frame=f)
    rf = lib.rocket_flame(sp, (0, 0, -0.1), 2.6, 160)
    rf.scale = (0.001,) * 3; rf.keyframe_insert('scale', frame=ej - 1); rf.scale = (1, 1, 1); rf.keyframe_insert('scale', frame=ej); rf.keyframe_insert('scale', frame=ej + 24); rf.scale = (0.001,) * 3; rf.keyframe_insert('scale', frame=ej + 30)
    cam = lib.camera(30)
    lib.key_cam(cam, lambda f: (M(root, min(f, 30)).translation + Vector((-10, -34, 6)) + Vector((1.2, 1.4, 0)) * max(0, f - 30), M(sp, f).translation.lerp(M(root, f).translation, 0.55), 26), 1, n, 0.12)

def airshow():
    lib.world_hdri('kloppenheim_06_puresky', 1.1, 90, 0.0); lib.sun(50, 200, 5.0)
    lib.sat_ground(patch=False, offset=(5200, -5200))
    rw = lib.plane(1, (0, 60, 0.03), lib.mat('runway', (0.22, 0.22, 0.23), 0.9)); rw.scale = (3000, 45, 1)
    random.seed(9); cols = [(0.6, 0.1, 0.1), (0.1, 0.2, 0.5), (0.8, 0.8, 0.7), (0.15, 0.15, 0.15), (0.7, 0.5, 0.1)]
    ms = [lib.mat('crowd%d' % i, c, 0.8) for i, c in enumerate(cols)]
    for i in range(500):     # crowd line behind the camera side
        bpy.ops.mesh.primitive_cube_add(size=1, location=(random.uniform(-260, 260), random.uniform(-330, -310), 0.85)); o = bpy.context.object
        o.scale = (0.5, 0.4, 1.7); o.data.materials.append(random.choice(ms))
    for i in range(6):       # hangars
        bpy.ops.mesh.primitive_cube_add(size=1, location=(-700 + i * 130, 520, 9)); o = bpy.context.object; o.scale = (90, 60, 18); o.data.materials.append(lib.mat('hangar%d' % i, (0.55, 0.56, 0.58), 0.6, 0.3))

def S12(n):
    """Paris 1989 recreation: nose-high, right engine on fire, sinking."""
    airshow()
    p = lambda f: Vector((-140 + f * 1.25, 80, 120 - f * 0.35))
    root, parts = jet(p, 1, n, None, gear=True, every=2, pitch_add=math.radians(28), rmax=14)
    cam = lib.camera(85)
    lib.key_cam(cam, lambda f: (Vector((-20, -300, 1.7)), M(root, f).translation - Vector((0, 0, 38)), 60), 1, n, 0.04)

def S13(n):
    """Seat fires just above the ground, parachute opens."""
    airshow()
    HIT = 88
    p = lambda f: Vector((-1 + min(f, HIT) * 1.1, 80, max(2.0, 82 - min(f, HIT) * 0.55 - 0.004 * min(f, HIT) ** 2)))
    root, parts = jet(p, 1, HIT, None, gear=True, every=2, pitch_add=math.radians(15) - math.radians(0.35) * 1, rmax=14)
    for o in [c for c in bpy.data.objects if c.parent == root]:
        o.hide_render = False; o.keyframe_insert('hide_render', frame=HIT); o.hide_render = True; o.keyframe_insert('hide_render', frame=HIT + 1)
    lib.explosion(p(HIT) + Vector((0, 0, 1)), HIT + 1, 1.4)
    sl = cockpit_seat_loc(parts); sp = su27_seat(); ej = 12
    ch = lib.parachute(sp, (0, 0, 0.4)); ch.scale = (0.001,) * 3; ch.keyframe_insert('scale', frame=ej + 28)
    ch.scale = (0.35, 0.35, 0.6); ch.keyframe_insert('scale', frame=ej + 34); ch.scale = (1, 1, 1); ch.keyframe_insert('scale', frame=ej + 44)
    rf = lib.rocket_flame(sp, (0, 0, -0.1), 2.6, 160)
    rf.scale = (0.001,) * 3; rf.keyframe_insert('scale', frame=ej - 1); rf.scale = (1, 1, 1); rf.keyframe_insert('scale', frame=ej); rf.keyframe_insert('scale', frame=ej + 22); rf.scale = (0.001,) * 3; rf.keyframe_insert('scale', frame=ej + 26)
    e0 = None
    for f in range(1, n + 1):
        if f <= ej:
            sp.matrix_world = M(root, f) @ Matrix.Translation(sl); sp.keyframe_insert('location', frame=f); sp.keyframe_insert('rotation_euler', frame=f); continue
        if e0 is None: e0 = M(root, ej) @ sl
        t = (f - ej) / 30.0
        z = e0.z + (32 * t - 4.9 * t * t if t < 1.4 else 32 * 1.4 - 4.9 * 1.96 - 3.5 * (t - 1.4))
        sp.location = Vector((e0.x + 12 * t, e0.y, z)); sp.rotation_euler = (0, -0.3 * min(t, 1), 0)
        sp.keyframe_insert('location', frame=f); sp.keyframe_insert('rotation_euler', frame=f)
    cam = lib.camera(55)
    lib.key_cam(cam, lambda f: (Vector((40, -160, 1.6)), M(sp, f).translation.lerp(Vector((90, 80, 0)), 0.45), 60), 1, n, 0.05)

def S14(n):
    """Impact in the empty field, the village untouched in the foreground."""
    outdoor()
    a = FIELD + Vector((-200, -180, 120)); b = FIELD
    p = lambda f: a + (b - a) * min(1.0, f / 28.0)
    root, parts = jet(p, 1, 28, every=1)
    canopy(parts).hide_render = True
    root.hide_render = False; root.keyframe_insert('hide_render', frame=28)
    for o in root.children: pass
    for o in [c for c in bpy.data.objects if c.parent == root]:
        o.hide_render = False; o.keyframe_insert('hide_render', frame=28); o.hide_render = True; o.keyframe_insert('hide_render', frame=29)
    lib.explosion(FIELD + Vector((0, 0, 2)), 29, 2.2)
    cam = lib.camera(45)
    lib.key_cam(cam, lambda f: (Vector((40, 70, 150 + f * 0.05)), FIELD + Vector((0, 0, 30)), 40), 1, n, 0.1)

def S16(n):
    """Pilot under the parachute; the wreck burns in the field, village behind."""
    outdoor()
    lib.explosion(FIELD + Vector((0, 0, 2)), -40, 1.6)
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(lib.A, 'pilot', 'scene.gltf'))
    new = [o for o in bpy.data.objects if o not in before]
    pr = bpy.data.objects.new('PilotRig', None); lib.link(pr)
    for o in new:
        if o.parent is None: o.parent = pr
        if o.type == 'MESH' and o.name.startswith('Icosphere'): o.hide_render = True
    pr.scale = (0.95, 0.95, 0.95)
    ch = lib.parachute(pr, (0, 0, 1.1), 4.8)
    start = FIELD + Vector((-280, -320, 110))
    for f in range(1, n + 1):
        t = f / 30.0
        pr.location = start + Vector((0.8 * t, 0.6 * t, -5.5 * t)); pr.rotation_euler = (0.04 * math.sin(t * 1.3), 0.05 * math.sin(t * 1.1), math.radians(40) + 0.1 * t)
        pr.keyframe_insert('location', frame=f); pr.keyframe_insert('rotation_euler', frame=f)
    cam = lib.camera(32)
    lib.key_cam(cam, lambda f: (start + Vector((-9 + 0.05 * f, -13 + 0.03 * f, -2.5 - 0.183 * f)), start + Vector((0.8 + 0.027 * f, 0.6 + 0.02 * f, 3.4 - 0.183 * f)), 30), 1, n, 0.05)

# ---------------------------------------------------------------- maps
def lonlat(lon, lat, lon0, lat0, k=1.0):
    return Vector(((lon - lon0) * math.cos(math.radians(lat0)) * 111.0 * k, (lat - lat0) * 111.0 * k, 0))

def map_scene(n, focus, iso_hi, iso_mid, pin, lon0, lat0, cam_from, cam_to, lens0, lens1):
    import bmesh
    lib.world_color((0.002, 0.004, 0.01))
    gj = json.load(open(os.path.join(lib.A, 'geo', 'countries50.geojson'), encoding='utf-8'))
    sea = lib.plane(40000, (0, 0, -0.5), None, 'Sea')
    m = bpy.data.materials.new('sea'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.004, 0.012, 0.03, 1); b.inputs['Roughness'].default_value = 0.6
    tc = nt.nodes.new('ShaderNodeTexCoord'); br = nt.nodes.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 1.0
    br.offset = 0.0; br.inputs['Mortar Size'].default_value = 0.006
    br.inputs['Color1'].default_value = (0, 0, 0, 1); br.inputs['Color2'].default_value = (0, 0, 0, 1); br.inputs['Mortar'].default_value = (0.05, 0.25, 0.6, 1)
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / 60.0, 1 / 30.0, 1)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs[0], br.inputs['Vector'])
    nt.links.new(br.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.2
    sea.data.materials.append(m)
    lm = {k: lib.mat('land_' + k, c, 0.85, emit=e, estr=s) for k, c, e, s in
          [('hi', (0.35, 0.06, 0.05), (0.9, 0.12, 0.08), 0.35), ('mid', (0.05, 0.12, 0.25), (0.1, 0.35, 0.9), 0.25), ('lo', (0.03, 0.05, 0.05), (0.1, 0.2, 0.2), 0.05)]}
    edge = {k: lib.emission_mat('edge_' + k, c, s) for k, c, s in [('hi', (1, 0.25, 0.15), 12), ('mid', (0.35, 0.7, 1), 10), ('lo', (0.25, 0.45, 0.5), 2.5)]}
    for ft in gj['features']:
        iso = ft['properties'].get('ADM0_A3') or ft['properties'].get('ISO_A3')
        g = ft['geometry']; polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
        lvl = 'hi' if iso in iso_hi else 'mid' if iso in iso_mid else 'lo'
        for poly in polys:
            ring = poly[0]
            pts = [lonlat(x, y, lon0, lat0) for x, y in ring]
            if max(abs(p.x) for p in pts) > 9000 and min(abs(p.x) for p in pts) > 4000: continue
            bm = bmesh.new(); vs = [bm.verts.new(p) for p in pts[:-1]]
            if len(vs) < 3: bm.free(); continue
            es = [bm.edges.new((vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))]
            bmesh.ops.triangle_fill(bm, use_beauty=True, edges=es)
            ext = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
            for v in [e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)]: v.co.z += 6 if lvl == 'hi' else 3
            me = bpy.data.meshes.new('land'); bm.to_mesh(me); bm.free()
            o = bpy.data.objects.new('land_' + str(iso), me); lib.link(o); me.materials.append(lm[lvl])
            # glowing border
            cu = bpy.data.curves.new('b', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 1.6 if lvl != 'lo' else 0.6
            sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
            for i, p in enumerate(pts): sp.points[i].co = (p.x, p.y, (7 if lvl == 'hi' else 4), 1)
            co = bpy.data.objects.new('edge', cu); lib.link(co); cu.materials.append(edge[lvl])
    # pin with pulsing rings
    pp = lonlat(pin[0], pin[1], lon0, lat0)
    pm = lib.emission_mat('pin', (1, 0.85, 0.2), 25)
    bpy.ops.mesh.primitive_cylinder_add(radius=3, depth=60, location=pp + Vector((0, 0, 30))); bpy.context.object.data.materials.append(pm)
    rm = lib.emission_mat('ring', (1, 0.3, 0.15), 18)
    for i in range(3):
        bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=0.05, location=pp + Vector((0, 0, 8))); r = bpy.context.object; r.data.materials.append(rm)
        for k in range(1, n + 1, 3):
            ph = ((k / 30.0) + i * 0.6) % 1.8 / 1.8; s_ = 8 + ph * 70; r.scale = (s_, s_, s_); r.keyframe_insert('scale', frame=k)
    lib.sun(55, 160, 1.5)
    cam = lib.camera(lens0)
    A0, A1 = Vector(cam_from), Vector(cam_to)
    def cf(f):
        u = (f - 1) / (n - 1); e = u * u * (3 - 2 * u)
        loc = A0.lerp(A1, e) + pp; return loc, pp + Vector((0, 0, 0)).lerp(Vector((0, 0, 0)), e), lens0 + (lens1 - lens0) * e
    lib.key_cam(cam, cf, 1, n, 0.0)

def S07(n):
    map_scene(n, 'yeysk', ['RUS'], ['UKR'], (38.27, 46.71), 38.27, 46.71, (-300, -1600, 1500), (-40, -260, 230), 30, 40)

def S15(n):
    map_scene(n, 'agra', ['IND'], [], (78.01, 27.18), 78.01, 27.18, (300, -1700, 1600), (30, -260, 230), 30, 40)

# ---------------------------------------------------------------- main
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    shot, mode = a[0], a[1]; n = DUR[shot]
    frame = int(a[2]) if len(a) > 2 else n // 2
    lib.reset(); lib.gpu5090()
    s = lib.setup(n, preview=(mode == 'still'))
    random.seed(1)
    globals()[shot](n)
    os.makedirs(OUT, exist_ok=True)
    if mode == 'still':
        s.render.image_settings.file_format = 'JPEG'; s.render.image_settings.quality = 88
        lib.render_still(os.path.join(OUT, f'{shot}_f{frame:03d}.jpg'), frame)
    else:
        d = os.path.join(FR, shot); os.makedirs(d, exist_ok=True); lib.render_anim(d)
    print('DONE', shot, mode)
