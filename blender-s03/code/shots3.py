# blender-shorts story 3 — "What if you float away from the space station?"  python: blender -b -P shots3.py -- SHOT still|final
import sys, os, math, random
sys.path = [r'E:\blender\s03'] + [x for x in sys.path if 's02' not in x and 's03' not in x]
for _m in ('lib2', 'space3'): sys.modules.pop(_m, None)
import lib2, space3
from space3 import *

DUR = dict(A01=77, A02=39, A03=150, A04=121, A05=138, A06=78, A07=120, A08=102, A09=84, A10=118, A11=92, A12=168, A13=180,
           A14=151, A15=71, A16=67, A17=44, T02=4)
def out_dir(): return r'D:\aifilm\out\rtx5090\test\bl_s03'
LAB = Vector((0, -2.3, 2.15)); LAB_R = 2.2          # US Lab hull: axis along Y at x=0, z=2.15
DAY = sun_dir(38, 125)                               # high sun, from the starboard-front
NIGHT = sun_dir(-40, 125)                            # sun below the horizon: night side, city lights

def world(frames, S=DAY, speed=1.0, lat0=24.5, lon0=-77.8, heading=0.0, night=False, star=0.0, sun_e=4.5, haze=1.0):
    stars(star); sun = space_sun(S, sun_e)
    orbit, eo = earth(S, lat0, lon0, heading, haze=haze, night_box=('gibs_night', (24.0, 48.0, -98.0, -66.0)) if night else None)
    orbit_motion(orbit, 1, frames, -speed, 'X')
    if S.z > -0.05:   # earthshine: the sunlit ocean/clouds below light everything from underneath (blue-white, very soft)
        ld = bpy.data.lights.new('EarthShine', 'SUN'); ld.energy = sun_e * 0.28 * max(0.15, min(1.0, S.z + 0.35)); ld.angle = math.radians(150); ld.color = (0.62, 0.76, 1.0)
        es = bpy.data.objects.new('EarthShine', ld); link(es, 'Lights'); es.rotation_euler = (math.pi, 0, 0)   # light travels up (+Z)
    return orbit, sun

def station():
    h, _ = append_lib('ISS'); h.rotation_euler = (0, 0, math.radians(90)); return h

def suit(loc, rot, c=None):
    """NASA EMU. Its imported materials carry settings that render black in Cycles -> rebuilt as clean fabric
    (base colour / texture kept); the shiny 'blinn' parts become the gold sun visor."""
    h, col = append_lib('EMU'); h.location = loc; h.rotation_euler = rot
    cache = {}
    for o in col.objects:
        for sl in getattr(o, 'material_slots', []):
            m = sl.material
            if not m or m.name.startswith('EMUc_'): continue
            if m.name not in cache:
                old = m.node_tree.nodes.get('Principled BSDF') if m.node_tree else None
                base = tuple(old.inputs['Base Color'].default_value) if old else (0.9, 0.9, 0.9, 1)
                img = next((n.image for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image), None) if m.node_tree else None
                nm = bpy.data.materials.new('EMUc_' + m.name); nm.use_nodes = True; nt = nm.node_tree; bs = nt.nodes['Principled BSDF']
                if 'blinn' in m.name.lower():
                    bs.inputs['Base Color'].default_value = (0.95, 0.72, 0.36, 1); bs.inputs['Metallic'].default_value = 1.0; bs.inputs['Roughness'].default_value = 0.12
                else:
                    bs.inputs['Base Color'].default_value = base; bs.inputs['Roughness'].default_value = 0.8; bs.inputs['Sheen Weight'].default_value = 0.3
                    if img is not None:
                        tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img; nt.links.new(tx.outputs[0], bs.inputs['Base Color'])
                cache[m.name] = nm
            sl.material = cache[m.name]
    return h

SITE = Vector((22.0, -5.2, 6.0))
DAYM = sun_dir(24, 200)                              # macro sets: sun from behind-left, rim on the steel      # worksite on the starboard truss face (truss runs along X, top side faces +Z)

def macro_set(bg=(-28, 30, 4)):
    """isolated close-up set: MLI hull (axis Y, top at z=0), gold rail along Y on top; the real station far behind for bokeh"""
    h = station(); h.location = bg
    hull('Hull', 2.2, 5, (0, 0, -2.2), (math.radians(90), 0, 0))
    handrail('HR', (0, 0, 0), rot=(0, 0, math.radians(90)), length=0.9)
    return h

def hook_on_rail(name, y, open_=0.0):
    r, g = hook(name, (-0.006, y, 0.052), (0, 0, 0), 0.11)
    tether_line(name + 'Cab', (-0.026, y, -0.015), (0.35, y - 0.55, -0.45), 0.08)
    return r, g

def tether_line(name, a, b, sag=0.25, wiggle=0.0, f=None):
    a, b = Vector(a), Vector(b); pts = []
    for k in range(17):
        u = k / 16; p = a.lerp(b, u); p.z -= sag * math.sin(math.pi * u) ; p.x += wiggle * math.sin(3 * math.pi * u)
        pts.append(tuple(p))
    return tube_smooth(name, pts, 0.006, mat('TetherCable', (0.55, 0.55, 0.57), 0.8, 0.35), 'Props')

def dof(cam, dist, fstop):
    cam.data.dof.use_dof = True; cam.data.dof.focus_distance = dist; cam.data.dof.aperture_fstop = fstop

# ---------------------------------------------------------------- shots
def A01():
    """0.0-2.55 hero: a spacewalker floats in front of the station, Florida & the Bahamas below. slow push"""
    F = DUR['A01']; sc = space_setup(F); world(F); station()
    C0 = Vector((34, -22, 2.0)); tgt = Vector((6, 0, 1.0)); d = (tgt - C0).normalized()
    P = C0 + d * 3.4 + Vector((0, 0, -0.7))
    s = suit(P, (math.radians(-10), math.radians(8), math.atan2(d.y, d.x) + math.radians(70)))
    tether_line('Teth', tuple(P + Vector((0.0, 0.2, -0.1))), tuple(P + d * 6 + Vector((0, 0, -0.6))), 0.4, 0.1)
    cam = camera(30, (0.05, 200000)); key_cam(cam, 1, tuple(C0), tuple(P + Vector((0, 0, -0.55)) + d * 2)); key_cam(cam, F, tuple(C0 + d * 0.5), tuple(P + Vector((0, 0, -0.5)) + d * 2))
    return sc

def A02():
    """2.55-3.85 macro: the hook's gate snaps, the hook jumps off the handrail, cable whips away"""
    F = DUR['A02']; sc = space_setup(F); world(F, DAYM); macro_set()
    r, g = hook_on_rail('Hook', 0.0)
    key(g, 'rotation_euler', 1, 0.0, 1); key(g, 'rotation_euler', 8, 0.0, 1); key(g, 'rotation_euler', 10, math.radians(-80), 1)
    key(r, 'location', 9, Vector((-0.006, 0, 0.052))); key(r, 'location', F, Vector((0.12, -0.18, 0.32)))
    key(r, 'rotation_euler', 9, Vector((0, 0, 0))); key(r, 'rotation_euler', F, Vector((0.9, 0.7, -0.5)))
    for k in range(5):
        b = box(f'Bit{k}', (0.003, 0.003, 0.01), (0.02, 0, 0.06), brushed_steel(), c='FX')
        key(b, 'location', 9, Vector((0.02, 0, 0.06))); key(b, 'location', F, Vector((0.06 + 0.03 * k, -0.05 * (k - 2), 0.12 + 0.03 * k))); linear(b)
    cam = camera(85, (0.01, 200000)); dof(cam, 0.40, 3.5)
    key_cam(cam, 1, (0.30, -0.26, 0.13), (0.0, 0.0, 0.06)); key_cam(cam, F, (0.31, -0.28, 0.16), (0.03, -0.03, 0.11))
    shake(cam, 9, F, 0.003, 0.005, 0.9, seed=3)
    return sc

def A03():
    """3.85-8.85 wide: station + spacewalker racing over Earth (motion exaggerated x4), camera drifts"""
    F = DUR['A03']; sc = space_setup(F); world(F, speed=4.0, heading=8)
    station(); s = suit(SITE + Vector((0, -1.2, 0)), (0.3, 0.2, 0.4))
    cam = camera(30, (0.05, 200000)); key_cam(cam, 1, (48, -92, 28), (6, 0, -6)); key_cam(cam, F, (38, -96, 24), (6, 0, -7)); ease(cam)
    return sc

def A04():
    """8.85-12.9 drift: he floats away from us toward empty space, slowly turning; the station behind"""
    F = DUR['A04']; sc = space_setup(F); world(F, speed=1.5); station()
    C0 = Vector((30, -24, 1.0)); P0 = C0 + Vector((-1.6, 2.2, -0.4)); P1 = C0 + Vector((1.4, 4.2, -2.4))
    s = suit(P0, (0, 0, 0))
    key(s, 'location', 1, P0); key(s, 'location', F, P1); linear(s)
    key(s, 'rotation_euler', 1, Vector((-0.2, 0.1, math.radians(140)))); key(s, 'rotation_euler', F, Vector((0.35, 0.5, math.radians(185)))); linear(s)
    cam = camera(26, (0.05, 200000)); key_cam(cam, 1, tuple(C0), tuple(P0 + Vector((0, 0, -0.8)))); key_cam(cam, F, tuple(C0), tuple(P1 + Vector((0, 0, -0.6))))
    return sc

def A05():
    """12.9-17.5 macro: two hooks on one rail; the second locks before the first comes off"""
    F = DUR['A05']; sc = space_setup(F); world(F, DAYM); macro_set()
    r1, g1 = hook_on_rail('HookA', -0.12); r2, g2 = hook_on_rail('HookB', 0.12)
    key(r2, 'location', 1, Vector((0.10, 0.22, 0.30))); key(r2, 'location', 34, Vector((-0.006, 0.12, 0.052))); ease(r2)
    key(g2, 'rotation_euler', 16, 0.0, 1); key(g2, 'rotation_euler', 24, math.radians(-65), 1); key(g2, 'rotation_euler', 36, math.radians(-65), 1); key(g2, 'rotation_euler', 41, 0.0, 1)
    key(g1, 'rotation_euler', 72, 0.0, 1); key(g1, 'rotation_euler', 80, math.radians(-65), 1); key(g1, 'rotation_euler', 104, math.radians(-65), 1); key(g1, 'rotation_euler', 110, 0.0, 1)
    key(r1, 'location', 82, Vector((-0.006, -0.12, 0.052))); key(r1, 'location', 108, Vector((0.12, -0.24, 0.34))); ease(r1)
    cam = camera(60, (0.01, 200000)); dof(cam, 0.52, 4.0)
    key_cam(cam, 1, (0.42, -0.30, 0.20), (0.0, 0.0, 0.06)); key_cam(cam, F, (0.40, -0.26, 0.19), (0.0, 0.0, 0.07))
    return sc

def A06():
    """17.5-20.1 tumble: camera locked to the astronaut, Earth and station wheel past"""
    F = DUR['A06']; sc = space_setup(F); world(F, speed=1.5); station()
    pivot = bpy.data.objects.new('Tumble', None); link(pivot, 'Scene'); pivot.location = SITE + Vector((2.0, -9.0, -2.5))
    s = suit((0, 0, 0), (0, 0, 0)); s.parent = pivot
    key(pivot, 'rotation_euler', 1, Vector((0, 0, 0))); key(pivot, 'rotation_euler', F, Vector((math.radians(250), math.radians(60), math.radians(35)))); linear(pivot)
    cam = camera(24, (0.05, 200000)); cam.parent = pivot; cam.location = (1.0, 3.2, 0.8); look(cam, (0, 0, 0.1))
    return sc

def safer_rig(name='Rig', loc=(0, 0, 0), rot=(0, 0, 0)):
    """hero backpack + SAFER for the close-ups (the NASA suit mesh is too coarse this close)"""
    rig = bpy.data.objects.new(name, None); link(rig, 'Props'); rig.location = loc; rig.rotation_euler = rot
    pl = box('PLSS', (0.62, 0.26, 0.72), (0, -0.30, 1.1), mli_mat('PLSS_MLI', (0.84, 0.84, 0.82), 0.12), bevel=0.04, c='Props'); pl.parent = rig
    base, noz = safer_unit(rig)
    hc = box('HandCtl', (0.12, 0.16, 0.06), (0.36, -0.05, 0.62), mat('HCBlk', (0.06, 0.06, 0.06), 0.1, 0.5), bevel=0.01, c='Props'); hc.parent = rig
    return rig, noz

def fire(noz, idx, f0, f1, size=0.45):
    for i in idx:
        e = noz[i]; bpy.context.view_layer.update(); w = e.matrix_world.translation
        side = 1 if e.location.x > 0 else -1
        d = e.parent.matrix_world.to_3x3() @ Vector((side, 0, 0))
        puff(f'Puff_{i}_{f0}', tuple(w), tuple(d), f0, f1, size=size)

def A07():
    """20.1-24.1 SAFER: camera rides behind the backpack, cold-gas puffs fire from its corners"""
    F = DUR['A07']; sc = space_setup(F); world(F, speed=1.5); station()
    P = SITE + Vector((4.0, -14.0, -2.0)); s = suit(P, (0.25, 0.1, math.radians(55)))
    key(s, 'rotation_euler', 1, Vector((0.25, 0.1, math.radians(55)))); key(s, 'rotation_euler', F, Vector((0.1, 0.02, math.radians(47)))); linear(s)
    corners = [(-0.5, -0.6, -0.45), (0.5, -0.6, -0.45), (-0.5, -0.6, 0.5), (0.5, -0.6, 0.5)]
    for f0, cs in ((42, (0, 2)), (52, (1, 3)), (64, (0, 1)), (76, (2, 3)), (90, (0, 3)), (102, (1, 2))):
        for ci in cs:
            cx, cy, cz = corners[ci]
            puff(f'Pf{f0}_{ci}', (cx, cy, cz), (1 if cx > 0 else -1, -0.3, 0), f0, f0 + 6, size=0.95, dens=30, parent=s)
    bpy.context.view_layer.update(); M = s.matrix_world
    cam = camera(32, (0.02, 200000)); dof(cam, 4.0, 8.0)
    key_cam(cam, 1, tuple(M @ Vector((2.7, 1.7, 0.6))), tuple(M @ Vector((0.0, -0.3, 0.1))))
    key_cam(cam, F, tuple(M @ Vector((2.45, 1.5, 0.55))), tuple(M @ Vector((0.0, -0.3, 0.1))))
    return sc

def A08():
    """24.1-27.5 tumble stops, he flies home: chase cam behind, station growing ahead"""
    F = DUR['A08']; sc = space_setup(F); world(F, speed=1.5); station()
    s = suit((26, -14, 4), (0, 0, 0))
    key(s, 'rotation_euler', 1, Vector((0.9, 0.5, 0.6))); key(s, 'rotation_euler', 30, Vector((0.15, 0.05, math.radians(-125)))); key(s, 'rotation_euler', F, Vector((0.1, 0, math.radians(-125))))
    key(s, 'location', 1, Vector((26, -14, 4))); key(s, 'location', 34, Vector((25.6, -13.7, 4.0))); key(s, 'location', F, Vector((23.2, -8.0, 5.0)))
    for f0 in (2, 12, 22, 36, 50):   # little cold-gas puffs at the backpack corners
        for sx in (-0.45, 0.45):
            puff(f'P{f0}{sx}', (sx, -0.58, -0.35), (sx, -0.3, 0), f0, f0 + 5, size=0.5, dens=18, parent=s)
    cam = camera(30, (0.05, 200000)); bpy.context.view_layer.update()
    key_cam(cam, 1, (27.6, -17.2, 4.8), (25.5, -12.5, 4.1)); key_cam(cam, F, (24.4, -11.2, 5.5), (21.5, -3.5, 5.5)); ease(cam)
    shake(cam, 1, 30, 0.02, 0.01, 0.6, seed=8)
    return sc

def A09():
    """27.5-30.3 the gas runs out: weaker puffs, then nothing"""
    F = DUR['A09']; sc = space_setup(F); world(F, speed=1.5); station()
    P = SITE + Vector((6.0, -16.0, -2.0)); s = suit(P, (0.1, -0.2, math.radians(75)))
    for f0, sz, cx in ((4, 0.6, -0.5), (6, 0.6, 0.5), (22, 0.38, -0.5), (36, 0.22, 0.5), (47, 0.12, -0.5)):
        puff(f'Pf{f0}', (cx, -0.6, -0.45), (1 if cx > 0 else -1, -0.3, 0), f0, f0 + 5, size=sz * 1.6, dens=30, parent=s)
    bpy.context.view_layer.update(); M = s.matrix_world
    cam = camera(38, (0.02, 200000)); dof(cam, 3.9, 8.0)
    key_cam(cam, 1, tuple(M @ Vector((-2.7, 1.6, 0.5))), tuple(M @ Vector((0.0, -0.3, 0.1)))); key_cam(cam, F, tuple(M @ Vector((-2.5, 1.45, 0.45))), tuple(M @ Vector((0.0, -0.3, 0.1))))
    return sc

def A10():
    """30.3-34.3 night: lit only by his helmet lamps he drifts away; the station's lights shrink behind"""
    F = DUR['A10']; sc = space_setup(F, exposure=0.6); world(F, NIGHT, speed=1.5, lat0=35.0, lon0=-80.0, night=True, star=0.35)
    station()
    for k, p in enumerate(((2.3, 3.0, 2.5), (-2.5, -4.0, 2.0), (6.5, 6.0, 1.0), (0.0, -13.0, 3.0), (45, 0, 1), (-45, 0, 1))):
        point(f'StLamp{k}', p, 40 if k < 4 else 15, (1.0, 0.85, 0.6), 0.05)
        emission('BeaconM', (1.0, 0.85, 0.6), 30); cyl(f'Beacon{k}', 0.06, 0.04, p, emission(f'BcM{k}', (1.0, 0.8, 0.55), 60), 12, (0, 0, 0), 'FX')
    s = suit((5.6, -5.0, 3.6), (0.3, 0.2, math.radians(160)))
    key(s, 'location', 1, Vector((5.6, -5.0, 3.6))); key(s, 'location', F, Vector((10.5, -8.6, 2.2))); linear(s)
    key(s, 'rotation_euler', 1, Vector((0.3, 0.2, math.radians(160)))); key(s, 'rotation_euler', F, Vector((0.7, 0.5, math.radians(200)))); linear(s)
    helmet_lights(s, 80)
    point('SuitFill', (0, 0, 0), 2, (0.6, 0.7, 1.0)).parent = s
    cam = camera(30, (0.05, 200000)); key_cam(cam, 1, (3.6, -3.4, 4.4), (5.8, -5.2, 3.2)); key_cam(cam, F, (3.4, -3.2, 4.5), (9.8, -8.0, 2.0))
    return sc

def A11():
    """34.3-37.3 re-entry: a fireball streak through the atmosphere over the night side"""
    F = DUR['A11']; sc = space_setup(F, exposure=0.8); world(F, NIGHT, speed=1.0, lat0=33.0, lon0=-84.0, night=True, star=0.5)
    # streak 60-90 km up (scene: 600-900 m above the surface), ~700 km ahead of the station
    hb = C + Vector((0, -0.0, R + 750))
    head0 = C + (Vector((-220, -2600, 0)) + Vector((0, 0, R + 780))).normalized() * (R + 780)
    head1 = C + (Vector((380, -2500, 0)) + Vector((0, 0, R + 620))).normalized() * (R + 620)
    ball = bpy.data.objects.new('Fire', None); link(ball, 'FX')
    core = cyl('Core', 16, 3, (0, 0, 0), emission('FireCore', (1.0, 0.8, 0.55), 6000), 24, (0, 0, 0), 'FX'); core.parent = ball
    core.scale = (1, 1, 1)
    trail = cyl('Trail', 14, 420, (0, 0, 210), emission('FireTrail', (1.0, 0.5, 0.18), 700), 24, (0, 0, 0), 'FX', r2=0.5); trail.parent = ball
    d = (head1 - head0).normalized(); ball.rotation_euler = (-d).to_track_quat('Z', 'Y').to_euler()
    key(ball, 'location', 1, head0); key(ball, 'location', F, head1); linear(ball)
    point('FireLight', (0, 0, 0), 4e6, (1.0, 0.55, 0.25), 6).parent = ball
    cam = camera(40, (0.5, 200000)); key_cam(cam, 1, (0, 40, 30), tuple(C + Vector((60, -2560, R + 650)))); key_cam(cam, F, (0, 40, 30), tuple(C + Vector((160, -2540, R + 640))))
    return sc

def leonov(loc, rot):
    h, _ = append_lib('GEMINI'); h.location = loc; h.rotation_euler = rot; return h

def A12():
    """37.3-42.9 1965 (B&W in post): Voskhod 2 over Earth, Leonov outside on his tether"""
    F = DUR['A12']; sc = space_setup(F); world(F, sun_dir(30, 60), speed=1.2, lat0=52.0, lon0=40.0, heading=30)
    vos, vol = voskhod2((0, 0, 0), (0, math.radians(20), math.radians(30)))
    bpy.context.view_layer.update(); mouth = vol.matrix_world @ Vector((0, 0, 2.5))
    L = leonov(tuple(mouth + Vector((1.6, -1.2, 0.8))), (0.4, -0.3, 0.8))
    key(L, 'location', 1, mouth + Vector((1.6, -1.2, 0.8))); key(L, 'location', F, mouth + Vector((2.3, -1.6, 1.2))); linear(L)
    key(L, 'rotation_euler', 1, Vector((0.4, -0.3, 0.8))); key(L, 'rotation_euler', F, Vector((0.7, -0.1, 1.3))); linear(L)
    tether_line('Umbilical', tuple(mouth), tuple(mouth + Vector((1.7, -1.3, 0.75))), 0.6, 0.15)
    cam = camera(30, (0.05, 200000)); key_cam(cam, 1, tuple(mouth + Vector((7.5, -8.5, 3.0))), tuple(mouth + Vector((0.4, -0.2, 0.1)))); key_cam(cam, F, tuple(mouth + Vector((6.3, -7.6, 2.4))), tuple(mouth + Vector((0.8, -0.5, 0.4)))); ease(cam)
    return sc

def A13():
    """42.9-48.9 the suit balloons, won't fit; he vents air and squeezes in head first"""
    F = DUR['A13']; sc = space_setup(F); world(F, sun_dir(30, 60), speed=1.2, lat0=50.0, lon0=44.0, heading=30)
    vos, vol = voskhod2((0, 0, 0), (0, math.radians(20), math.radians(30)))
    bpy.context.view_layer.update(); M = vol.matrix_world; mouth = M @ Vector((0, 0, 2.5)); axis = (M.to_3x3() @ Vector((0, 0, 1))).normalized()
    L = leonov(tuple(mouth + axis * 1.4), (0, 0, 0))
    qrot = (-axis).to_track_quat('Z', 'Y').to_euler()           # head (model +Z) pointing into the airlock
    L.rotation_euler = qrot
    for f, d, sc_ in ((1, 1.5, 1.0), (40, 1.25, 1.14), (75, 1.2, 1.16), (100, 1.22, 1.16), (125, 1.15, 1.0), (150, 0.4, 0.98), (F, -0.6, 0.98)):
        key(L, 'location', f, mouth + axis * d); L.scale = (sc_, sc_, 1 + (sc_ - 1) * 0.5); L.keyframe_insert('scale', frame=f)
    for f, w in ((55, 0.06), (62, -0.06), (70, 0.05), (82, -0.05), (92, 0.04)):
        L.rotation_euler = (qrot[0] + w, qrot[1] - w, qrot[2]); L.keyframe_insert('rotation_euler', frame=f)
    L.rotation_euler = qrot; L.keyframe_insert('rotation_euler', frame=1); L.keyframe_insert('rotation_euler', frame=110)
    cam = camera(28, (0.05, 200000)); key_cam(cam, 1, tuple(mouth + axis * 2.2 + Vector((2.2, -2.4, 1.3))), tuple(mouth + axis * 0.9))
    key_cam(cam, F, tuple(mouth + axis * 1.4 + Vector((1.7, -2.0, 1.0))), tuple(mouth + axis * 0.2)); ease(cam)
    return sc

def A14():
    """48.9-53.9 inside Parmitano's helmet: water creeps over the view until he can't see"""
    F = DUR['A14']; sc = space_setup(F); world(F, speed=1.5); station()
    eye = Vector((24.0, -12.0, 4.0)); fwd = Vector((-0.75, 0.45, -0.48)).normalized()
    cam = camera(20, (0.005, 200000)); cam.location = eye; look(cam, eye + fwd)
    # helmet: dark shell around the eye with a clear front bubble (visor)
    hs = bpy.data.objects.new('HelmetPivot', None); link(hs, 'Props'); hs.location = eye; hs.rotation_euler = fwd.to_track_quat('Y', 'Z').to_euler()
    shell = cyl('HelmetRim', 0.17, 0.08, (0, 0.03, 0), mat('HelmetIn', (0.03, 0.03, 0.03), 0.0, 0.6), 64, (math.radians(90), 0, 0), 'Props', cap=False); shell.parent = hs
    vm = bpy.data.materials.new('Visor'); vm.use_nodes = True; bs = vm.node_tree.nodes['Principled BSDF']
    bs.inputs['Transmission Weight'].default_value = 1.0; bs.inputs['Roughness'].default_value = 0.0; bs.inputs['IOR'].default_value = 1.45
    import bmesh
    me = bpy.data.meshes.new('VisorM'); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=48, radius=0.19)
    for v in [v for v in bm.verts if v.co.y < 0.06]: bm.verts.remove(v)
    bm.to_mesh(me); bm.free(); [setattr(p, 'use_smooth', True) for p in me.polygons]; me.materials.append(vm)
    vis = bpy.data.objects.new('Visor', me); link(vis, 'Props'); vis.parent = hs
    w1 = water_blob('Water', (0, 0, 0), 0.02, 0.085, 1, F); w1.parent = hs
    key(w1, 'location', 1, Vector((-0.1, 0.09, -0.09))); key(w1, 'location', F, Vector((-0.01, 0.07, -0.005)))
    for k in range(6):
        d = water_blob(f'Drop{k}', (0, 0, 0), 0.004, 0.009 + 0.003 * k, 1, F); d.parent = hs
        key(d, 'location', 1, Vector((0.08 - 0.03 * k, 0.1, 0.06 - 0.025 * k))); key(d, 'location', F, Vector((0.05 - 0.02 * k, 0.09, 0.03 - 0.02 * k)))
    point('Lamp', tuple(eye + Vector((0, 0, 0.1))), 0.6, (1, 0.95, 0.9), 0.02)
    dof(cam, 0.1, 2.2); key(cam.data.dof, 'focus_distance', 1, 1.5); key(cam.data.dof, 'focus_distance', F, 0.09)
    shake(cam, 1, F, 0.002, 0.004, 0.7, seed=5, decay=False)
    return sc

def A15():
    """53.9-56.3 night: blind, he pulls himself home along his cable toward the airlock light"""
    F = DUR['A15']; sc = space_setup(F, exposure=0.8); world(F, NIGHT, speed=1.5, lat0=36.0, lon0=-79.0, night=True, star=0.3); station()
    cab = tether_line('Cable', (9.0, -7.0, 3.6), (5.6, 1.5, 3.0), 0.15)
    s = suit((8.4, -5.6, 3.3), (0.2, 0.0, math.radians(-160)))
    key(s, 'location', 1, Vector((8.4, -5.6, 3.3))); key(s, 'location', F, Vector((7.8, -4.0, 3.15))); linear(s)
    helmet_lights(s, 90)
    point('Hatch', (5.6, 2.4, 3.0), 300, (1.0, 0.9, 0.7), 0.3); cyl('HatchGlow', 0.45, 0.02, (5.62, 2.3, 3.0), emission('HatchE', (1.0, 0.85, 0.6), 25), 48, (math.radians(90), 0, 0), 'FX')
    cam = camera(30, (0.05, 200000)); key_cam(cam, 1, (10.8, -9.2, 4.6), (7.3, -2.6, 3.1)); key_cam(cam, F, (10.4, -8.3, 4.5), (6.9, -1.6, 3.1))
    return sc

def A16():
    """56.3-58.55 orbital sunrise: the sun breaks over the limb behind the station"""
    F = DUR['A16']; Sr = sun_dir(-19.2, 10); sc = space_setup(F, exposure=0.3); space3.ATM_GAIN['v'] = 40.0
    stars(0.25); sun = space_sun(Sr, 7.0); orbit, eo = earth(Sr, 20.0, -40.0, 0.0, haze=1.0); orbit_motion(orbit, 1, F, -1.5, 'X')
    bpy.data.objects['Atmosphere'].active_material.node_tree.nodes  # (keep default strength)
    key(sun.data, 'energy', 1, 0.6); key(sun.data, 'energy', 45, 7.0)
    station(); s = suit(SITE, (math.radians(-8), 0, math.radians(10)))
    sd = Vector(Sr); disc = cyl('SunDisc', 3000 * 0.0093 * 1.4, 1, tuple(sd * 3000), emission('SunE', (1.0, 0.93, 0.8), 3000), 48, (0, 0, 0), 'FX')
    disc.rotation_euler = sd.to_track_quat('Z', 'Y').to_euler()
    key(disc, 'location', 1, sd * 3000 + Vector((0, 0, -26))); key(disc, 'location', F, sd * 3000); linear(disc)
    cam = camera(35, (0.05, 200000)); tgt = sd * 3000
    key_cam(cam, 1, (16, -95, -2), tuple(tgt + Vector((0, 0, 260)))); key_cam(cam, F, (14, -92, -2.5), tuple(tgt + Vector((0, 0, 255))))
    return sc

def A17():
    """58.55-60 last beat 'yet.': a hook's gate creeps open on the rail, low sun"""
    F = DUR['A17']; sc = space_setup(F); world(F, sun_dir(6, 200), speed=1.5, sun_e=4); macro_set()
    r, g = hook_on_rail('Hook', 0.0)
    key(g, 'rotation_euler', 1, 0.0, 1); key(g, 'rotation_euler', F, math.radians(-16), 1)
    cam = camera(90, (0.01, 200000)); dof(cam, 0.36, 2.8)
    key_cam(cam, 1, (0.27, -0.22, 0.11), (0.0, 0.0, 0.055)); key_cam(cam, F, (0.26, -0.20, 0.105), (0.0, 0.0, 0.055))
    return sc

def T02():
    sc = space_setup(4); sc.render.use_motion_blur = False; S = sun_dir(20, 200); stars(0.0); space_sun(S, 6)
    emu, _ = append_lib('EMU'); cam = camera(50, (0.05, 2000)); key_cam(cam, 1, (0.6, 3.6, 0.6), (0, 0, 0)); return sc

SHOTS = {k: globals()[k] for k in DUR}
def build(shot):
    space3.ATM_GAIN.clear(); reset(); random.seed(7); return SHOTS[shot]()

if __name__ == '__main__' and '--' in sys.argv:
    a = sys.argv[sys.argv.index('--') + 1:]
    shot, mode = a[0], a[1]; build(shot)
    if mode == 'still':
        bpy.context.scene.render.resolution_percentage = 50
        f = int(a[2]) if len(a) > 2 else DUR[shot] // 2
        render_still(os.path.join(out_dir(), f'{shot}_f{f:03d}.jpg'), f)
    elif mode == 'final':
        render_anim(os.path.join(r'E:\blender\s03\frames', shot))
