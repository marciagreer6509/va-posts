# Story 2 — "What if your elevator cable snaps?" — 15 shots locked to vo_s02 timings (30 fps, 1800 frames).
# Run in the live MCP Blender:  SHOT='E04'; MODE='still'; FRAME=120; exec(open(r'E:\blender\s02\shots2.py').read())
# or CLI:  blender -b -P shots2.py -- E04 final
import bpy, math, random, sys, os
from mathutils import Vector
sys.path.insert(0, r'E:\blender\s02'); import importlib, lib2; importlib.reload(lib2); from lib2 import *

DUR = dict(E01=96, E02=69, E03=45, E04=192, E05=174, E06=117, E07=63, E08=192, E09=123,
           E10=123, E11=108, E12=138, E13=144, E14=105, E15=111)
FLOOR = 3.6            # storey height (m)
SW, SD = 2.7, 2.5      # shaft inner width (x) and depth (y)
CW, CD, CH = 1.7, 1.45, 2.4   # cab size

# ================================================================ shared materials
def M():
    return dict(
        conc=pbr('Concrete', 'concrete_wall_006', 2.0, rough_mul=1.0, bump=0.8),
        concf=pbr('ConcFloor', 'concrete_floor_worn_001', 2.0),
        rail=mat('RailSteel', (0.30, 0.31, 0.32), 1.0, 0.22),
        railb=pbr('RailBlade', 'metal_plate', 0.6, tint=(0.75, 0.75, 0.78), metal=1.0, rough_mul=0.6, bump=0.3),
        frame=pbr('FrameSteel', 'painted_metal_shutter', 1.2, tint=(0.16, 0.17, 0.18), metal=0.4, rough_mul=0.9, bump=0.4),
        yellow=pbr('SafetyYellow', 'painted_metal_shutter', 1.0, tint=(0.95, 0.62, 0.05), metal=0.2, bump=0.5),
        door=pbr('LandingDoor', 'painted_metal_shutter', 1.5, tint=(0.42, 0.44, 0.46), metal=0.6, rough_mul=0.8, bump=0.4),
        rope=rope_mat(),
        steel=brushed_steel(color=(0.5, 0.5, 0.52), rough=0.32),
        dark=mat('DarkRubber', (0.02, 0.02, 0.02), 0.0, 0.6),
        paint=mat('StencilWhite', (0.85, 0.85, 0.8), 0.0, 0.7),
        bulb=emission('Bulb', (1.0, 0.78, 0.5), 30.0),
        cw=pbr('CWPlates', 'metal_grate_rusty', 0.8, tint=(0.5, 0.45, 0.4), metal=0.8),
    )

# ================================================================ modern shaft
def shaft(m, z0, z1, doors=True, front=True, lights=True, numbers=True, dust=0.012, cut_side=None):
    """Concrete hoistway from z0 to z1. Front wall (y=-SD/2) has landing doors each floor. cut_side='+x' drops that wall (cutaway)."""
    h = z1 - z0; zc = (z0 + z1) / 2; t = 0.25
    if cut_side != '-x': box('WallL', (t, SD + 2 * t, h), (-SW / 2 - t / 2, 0, zc), m['conc'], c='Shaft')
    if cut_side != '+x': box('WallR', (t, SD + 2 * t, h), (SW / 2 + t / 2, 0, zc), m['conc'], c='Shaft')
    box('WallB', (SW, t, h), (0, SD / 2 + t / 2, zc), m['conc'], c='Shaft')
    # rails (car: on the side walls; counterweight: on the back wall)
    for s in (-1, 1):
        x = s * (CW / 2 + 0.28)
        t_rail(f'Rail{s}', x, 0, z0, z1, 'X', -s, m['railb'], 'Shaft')
        for k in range(int(z0 // 2.5), int(z1 // 2.5) + 1):       # brackets
            box(f'Brk{s}_{k}', (0.42, 0.16, 0.012), (s * (SW / 2 - 0.15), 0, k * 2.5), m['frame'], 0.003, 'Shaft')
            box(f'BrkV{s}_{k}', (0.012, 0.16, 0.12), (s * (SW / 2 - 0.01), 0, k * 2.5 - 0.06), m['frame'], 0.003, 'Shaft')
        t_rail(f'CwRail{s}', s * 0.66, SD / 2 - 0.08, z0, z1, 'Y', -1, m['rail'], 'Shaft')
    if front:
        k0, k1 = int(z0 // FLOOR) - 1, int(z1 // FLOOR) + 1
        for k in range(k0, k1 + 1):
            fz = k * FLOOR
            if fz < z0 - FLOOR or fz > z1 + FLOOR: continue
            y = -SD / 2
            # wall pieces around the door opening (1.1 x 2.2)
            box(f'FW_l{k}', (SW / 2 - 0.55, t, FLOOR), (-(SW / 4 + 0.275), y - t / 2, fz + FLOOR / 2), m['conc'], c='Shaft')
            box(f'FW_r{k}', (SW / 2 - 0.55, t, FLOOR), ((SW / 4 + 0.275), y - t / 2, fz + FLOOR / 2), m['conc'], c='Shaft')
            box(f'FW_t{k}', (1.1, t, FLOOR - 2.2), (0, y - t / 2, fz + 2.2 + (FLOOR - 2.2) / 2), m['conc'], c='Shaft')
            if doors:
                box(f'Sill{k}', (1.4, 0.10, 0.04), (0, y + 0.05, fz - 0.02), m['railb'], 0.004, 'Shaft')
                box(f'Track{k}', (2.3, 0.12, 0.16), (0, y + 0.07, fz + 2.32), m['frame'], 0.006, 'Shaft')
                for s in (-1, 1):
                    box(f'Door{k}{s}', (0.56, 0.035, 2.2), (s * 0.28, y - 0.02, fz + 1.1), m['door'], 0.004, 'Shaft')
                box(f'Lock{k}', (0.18, 0.05, 0.08), (0.42, y + 0.05, fz + 2.12), m['yellow'], 0.004, 'Shaft')
            if numbers:
                text(f'Num{k}', str(k), 0.42, (-0.95, y + 0.002, fz + 1.75), m['paint'], rot=(math.pi / 2, 0, 0))
            if lights:
                lx, ly, lz = SW / 2 - 0.1, SD / 2 - 0.35, fz + 2.9
                box(f'Lamp{k}', (0.08, 0.16, 0.10), (lx, ly, lz), m['frame'], 0.005, 'Shaft')
                cyl(f'LampB{k}', 0.035, 0.06, (lx - 0.06, ly, lz), m['bulb'], 16, (0, math.pi / 2, 0), 'Shaft')
                point(f'LampL{k}', (lx - 0.12, ly, lz), 45, (1.0, 0.8, 0.55), 0.03)
    if dust:
        d = box('ShaftDust', (SW, SD, h), (0, 0, zc), volume('Dust', dust, (0.9, 0.85, 0.8), 0.45), c='Shaft')
        d.visible_shadow = False
    return

def car(m, z=0.0, ropes=True, rope_top=None, interior_light=True, n_ropes=8, gate=False):
    """Car + sling under empty 'Car' (origin = cab floor). rope_top = z where ropes end (None = 60 m up)."""
    root = bpy.data.objects.new('Car', None); link(root, 'Car'); root.location = (0, 0, z)
    P = lambda ob: (setattr(ob, 'parent', root), ob)[1]
    cab = P(box('Cab', (CW, CD, CH), (0, 0, CH / 2), m['frame'], 0.01, 'Car'))
    P(box('CabTop', (CW + 0.04, CD + 0.04, 0.06), (0, 0, CH + 0.03), m['frame'], 0.005, 'Car'))
    P(box('Platform', (CW + 0.1, CD + 0.1, 0.16), (0, 0, -0.08), m['frame'], 0.006, 'Car'))
    P(box('Toeguard', (1.2, 0.02, 0.6), (0, -CD / 2 - 0.05, -0.38), m['door'], 0.003, 'Car'))
    for s in (-1, 1):
        sx = s * (CW / 2 + 0.11)
        P(box(f'Stile{s}', (0.10, 0.20, CH + 0.9), (sx, 0, CH / 2 - 0.05), m['yellow'], 0.006, 'Car'))
        for zz, nm in ((CH + 0.32, 'GT'), (-0.42, 'GB')):     # roller guides on the rail blade
            P(box(f'{nm}{s}', (0.12, 0.16, 0.14), (s * (CW / 2 + 0.2), 0, zz), m['frame'], 0.006, 'Car'))
            for dy in (-0.06, 0.06):
                P(cyl(f'{nm}R{s}{dy}', 0.04, 0.03, (s * (CW / 2 + 0.29), dy, zz), m['dark'], 24, (0, 0, 0), 'Car'))
        # safety gear block (the "wedges") at the bottom of each stile, hugging the rail blade
        P(box(f'Safety{s}', (0.16, 0.22, 0.22), (s * (CW / 2 + 0.23), 0, -0.25), m['frame'], 0.008, 'Car'))
        for dy in (-0.035, 0.035):
            w = P(box(f'Wedge{s}{dy}', (0.07, 0.022, 0.12), (s * (CW / 2 + 0.31), dy * 1.4, -0.30), m['railb'], 0.003, 'Car'))
            w['wedge'] = 1
    P(box('Crosshead', (CW + 0.36, 0.22, 0.20), (0, 0, CH + 0.48), m['yellow'], 0.008, 'Car'))
    P(box('Plank', (CW + 0.36, 0.22, 0.18), (0, 0, -0.52), m['yellow'], 0.008, 'Car'))
    P(box('Hitch', (0.42, 0.20, 0.06), (0, 0, CH + 0.61), m['frame'], 0.005, 'Car'))
    P(box('Operator', (1.3, 0.22, 0.16), (0, -CD / 2 + 0.12, CH + 0.14), m['frame'], 0.006, 'Car'))
    P(box('Railing', (CW, 0.04, 0.04), (0, CD / 2 - 0.05, CH + 1.1), m['yellow'], 0.004, 'Car'))
    for s in (-1, 1): P(box(f'Post{s}', (0.04, 0.04, 1.06), (s * (CW / 2 - 0.05), CD / 2 - 0.05, CH + 0.56), m['yellow'], 0.004, 'Car'))
    rp = []
    if ropes:
        top = rope_top if rope_top is not None else z + 60
        for i in range(n_ropes):
            x = (i % 4 - 1.5) * 0.075; y = (i // 4 - 0.5) * 0.07
            P(cyl(f'Shackle{i}', 0.022, 0.32, (x, y, CH + 0.80), m['steel'], 16, (0, 0, 0), 'Car'))
            P(box(f'Spring{i}', (0.05, 0.05, 0.12), (x, y, CH + 0.70), m['dark'], 0.01, 'Car'))
            r = tube(f'Rope{i}', [(x, y, CH + 0.95), (x, y, top - z)], 0.0065, m['rope'], 'Car'); r.parent = root; rp.append(r)
    trav = tube_smooth('Travel', [(0.6, 0.55, -0.55), (0.6, 0.55, -4), (0.62, 0.7, -7.5), (0.65, 0.9, -4), (0.66, 1.0, 5)], 0.02, m['dark'], 'Car')
    trav.parent = root
    return root, rp

def counterweight(m, z, h=3.2):
    root = bpy.data.objects.new('CW', None); link(root, 'Car'); root.location = (0, SD / 2 - 0.33, z)
    for s in (-1, 1):
        b = box(f'CWs{s}', (0.08, 0.16, h), (s * 0.58, 0, h / 2), m['yellow'], 0.005, 'Car'); b.parent = root
    for k in range(int(h / 0.1) - 4):
        b = box(f'CWp{k}', (1.08, 0.12, 0.09), (0, 0, 0.25 + k * 0.1), m['cw'], 0.004, 'Car'); b.parent = root
    for i in range(8):
        r = tube(f'CWrope{i}', [((i % 4 - 1.5) * 0.075, (i // 4 - 0.5) * 0.06, h), ((i % 4 - 1.5) * 0.075, (i // 4 - 0.5) * 0.06, 80)], 0.0065, m['rope'], 'Car')
        r.parent = root
    return root

# ================================================================ modern car interior
def cab_interior(m, z=0.0, doors_open=1.0, floor_no='75', lobby=True):
    """Interior seen from inside: steel walls, ceiling light, handrail, indicator, button panel, doors at y=-CD/2."""
    S = m['steel']; c = 'Cab'
    wood = pbr('CabWood', 'dark_wood', 1.2, rough_mul=0.7, bump=0.4)
    floor = pbr('CabFloor', 'marble_01', 1.0, rough_mul=0.5)
    box('IFloor', (CW, CD, 0.02), (0, 0, z - 0.01), floor, c=c)
    box('ICeil', (CW, CD, 0.03), (0, 0, z + CH + 0.015), mat('Ceil', (0.08, 0.08, 0.085), 0.8, 0.35), c=c)
    lp = emission('CeilLight', (1.0, 0.93, 0.82), 12.0)
    for i in range(3):
        for j in (-1, 1):
            cyl(f'Down{i}{j}', 0.045, 0.012, (j * 0.42, (i - 1) * 0.45, z + CH - 0.004), lp, 32, (0, 0, 0), c)
            cyl(f'DownRim{i}{j}', 0.06, 0.008, (j * 0.42, (i - 1) * 0.45, z + CH - 0.001), S, 32, (0, 0, 0), c)
    area('CeilArea', (0, 0, z + CH - 0.03), 1.1, 100, (1.0, 0.92, 0.80), (0, 0, 0), size_y=0.9)
    for s in (-1, 1):
        box(f'IWall{s}', (0.03, CD, CH), (s * (CW / 2 + 0.015), 0, z + CH / 2), S, 0.002, c)
        box(f'IPanel{s}', (0.012, CD - 0.3, 1.3), (s * (CW / 2 - 0.006), 0.05, z + 1.35), wood, 0.004, c)
        tube(f'Rail{s}', [(s * (CW / 2 - 0.06), -CD / 2 + 0.25, z + 0.92), (s * (CW / 2 - 0.06), CD / 2 - 0.15, z + 0.92)], 0.019, S, c)
        for yy in (-CD / 2 + 0.3, CD / 2 - 0.2):
            tube(f'RailP{s}{yy}', [(s * (CW / 2 - 0.06), yy, z + 0.92), (s * (CW / 2 - 0.005), yy, z + 0.92)], 0.012, S, c)
    box('IBack', (CW, 0.03, CH), (0, CD / 2 + 0.015, z + CH / 2), S, 0.002, c)
    box('IBackPanel', (CW - 0.3, 0.012, 1.3), (0, CD / 2 - 0.006, z + 1.35), wood, 0.004, c)
    mirror = mat('Mirror', (0.9, 0.9, 0.9), 1.0, 0.02)
    box('IMirror', (CW - 0.5, 0.006, 0.9), (0, CD / 2 - 0.016, z + 1.75), mirror, 0.002, c)
    # front: return panels + header + 2 sliding doors
    y = -CD / 2
    box('FrontL', (0.30, 0.04, CH), (-(CW / 2 - 0.15), y, z + CH / 2), S, 0.002, c)
    box('FrontR', (0.30, 0.04, CH), ((CW / 2 - 0.15), y, z + CH / 2), S, 0.002, c)
    box('Header', (CW, 0.04, 0.22), (0, y, z + CH - 0.11), S, 0.002, c)
    dl = box('DoorL', (0.56, 0.03, 2.16), (-0.28, y - 0.03, z + 1.08), S, 0.002, c)
    dr = box('DoorR', (0.56, 0.03, 2.16), (0.28, y - 0.03, z + 1.08), S, 0.002, c)
    # indicator
    disp = mat('DispGlass', (0.01, 0.01, 0.01), 0.0, 0.08)
    box('Ind', (0.44, 0.02, 0.16), (0, y + 0.025, z + CH - 0.11), disp, 0.004, c)
    red = emission('Digits', (1.0, 0.25, 0.08), 14.0)
    num = text('IndNum', floor_no, 0.13, (0.03, y + 0.036, z + CH - 0.112), red, rot=(math.pi / 2, 0, math.pi), font=r'C:\Windows\Fonts\consolab.ttf')
    arr = text('IndArr', '▼', 0.09, (-0.14, y + 0.036, z + CH - 0.112), red, rot=(math.pi / 2, 0, math.pi), font=r'C:\Windows\Fonts\seguisym.ttf')
    # button panel on the right return
    bp = box('BtnPanel', (0.02, 0.18, 0.62), (CW / 2 - 0.02, y + 0.17, z + 1.15), S, 0.004, c)
    bl = emission('BtnLit', (1.0, 0.75, 0.4), 3.0); bd = mat('Btn', (0.5, 0.5, 0.52), 1.0, 0.2)
    for r in range(8):
        for col in range(2):
            n = r * 2 + col
            cyl(f'Btn{n}', 0.018, 0.012, (CW / 2 - 0.035, y + 0.13 + col * 0.08, z + 0.92 + r * 0.06), bl if n == 5 else bd, 24, (0, math.pi / 2, 0), c)
    # lobby behind the doors
    if lobby:
        lw = pbr('LobbyMarble', 'marble_01', 1.6, rough_mul=0.4)
        box('LobbyWall', (5, 0.1, 3.2), (0, y - 2.6, z + 1.6), lw, c=c)
        box('LobbyFloor', (5, 3, 0.02), (0, y - 1.5, z - 0.02), lw, c=c)
        area('LobbyLight', (0, y - 1.4, z + 3.0), 2.0, 300, (1.0, 0.85, 0.65))
        box('Jamb', (1.3, 0.25, 0.08), (0, y - 0.15, z + 2.24), S, 0.004, c)
    return dict(dl=dl, dr=dr, num=num, ceil=lp)

# ================================================================ shots
def E01():   # inside the car, 75th floor, doors close (0.0–3.2 s)
    m = M(); setup(DUR['E01'], 96); world_color((0.02, 0.02, 0.02), 1.0)
    I = cab_interior(m)
    for f, o in ((1, 1.0), (14, 1.0), (62, 0.0)):
        for d, s in ((I['dl'], -1), (I['dr'], 1)):
            d.location.x = s * (0.28 + 0.55 * o); d.keyframe_insert('location', frame=f, index=0)
    ease(I['dl']); ease(I['dr'])
    cam = camera(16, (0.01, 100))
    key_cam(cam, 1, (0.25, CD / 2 - 0.22, 1.62), (0.0, -CD / 2, 1.55)); key_cam(cam, DUR['E01'], (0.18, CD / 2 - 0.38, 1.60), (-0.02, -CD / 2, 1.62))
    return cam

def E04():   # on top of the car looking up: eight ropes rising into the dark (7.0–13.4 s)
    m = M(); setup(DUR['E04'], 128, exposure=0.4); world_color((0, 0, 0), 0)
    shaft(m, -6, 60, dust=0.02)
    root, rp = car(m, 0.0, rope_top=60)
    counterweight(m, 26.0)
    area('TopGlow', (0, 0, 59.0), 2.4, 9000, (0.6, 0.75, 1.0), (0, 0, 0), size_y=2.2)
    point('CarTopLamp', (-0.6, 0.5, CH + 0.5), 60, (1.0, 0.8, 0.6), 0.05)
    cam = camera(20, (0.02, 300))
    key_cam(cam, 1, (-0.32, -0.42, 3.75), (0.0, 0.05, 9.0), up=(0, 1, 0))
    key_cam(cam, DUR['E04'], (-0.25, -0.36, 4.55), (0.0, 0.05, 10.0), up=(0, 1, 0))
    root.keyframe_insert('location', frame=1); root.location.z = 0.5; root.keyframe_insert('location', frame=DUR['E04']); linear(root)
    return cam

def fall_z(f, f0, z0=0.0, g=9.81, vmax=40.0):
    t = max(0.0, (f - f0) / FPS); tv = vmax / g
    return z0 - (0.5 * g * t * t if t < tv else 0.5 * g * tv * tv + vmax * (t - tv))

def key_fall(ob, f0, f1, z0=0.0, step=1, vmax=40.0):
    for f in range(f0, f1 + 1, step):
        ob.location.z = fall_z(f, f0, z0, vmax=vmax); ob.keyframe_insert('location', index=2, frame=f)
    linear(ob)

def split_ropes(rp, root, zbreak, f_snap, seed=5, top=60.0):
    """Replace each full rope by an upper piece (yanked up out of shot) + a lower stub that flops over."""
    rnd = random.Random(seed)
    m = rp[0].data.materials[0]
    for r in rp:
        p0 = Vector(r.data.splines[0].points[0].co[:3]); x, y = p0.x, p0.y; nm = r.name
        bpy.data.objects.remove(r)
        up = tube(nm + 'U', [(0, 0, 0), (0, 0, top)], 0.0065, m, 'Car'); up.location = (x, y, zbreak); up.parent = root
        up.keyframe_insert('location', frame=f_snap)
        for k in range(1, 16):
            up.location.z = zbreak + 1.2 * k * k * 0.25; up.location.x = x + rnd.uniform(-0.03, 0.03) * k; up.keyframe_insert('location', frame=f_snap + k)
        lo = tube(nm + 'L', [(0, 0, 0), (0, 0, zbreak - p0.z)], 0.0065, m, 'Car'); lo.location = (x, y, p0.z); lo.parent = root
        lo.keyframe_insert('rotation_euler', frame=f_snap)
        ax, ay = rnd.uniform(-1.6, 1.6), rnd.uniform(-1.6, 1.6)
        for k, s in ((3, 0.25), (6, 0.8), (9, 1.25), (12, 1.05), (16, 1.15)):
            lo.rotation_euler = (ax * s, ay * s, 0); lo.keyframe_insert('rotation_euler', frame=f_snap + k)

def E02():   # SNAP: on top of the car, the ropes part and the car drops away (3.2–5.5 s)
    m = M(); setup(DUR['E02'], 128, exposure=0.4); world_color((0, 0, 0), 0)
    shaft(m, -60, 30, dust=0.02)
    root, rp = car(m, 0.0, rope_top=30)
    area('TopGlow', (0, 0, 29.0), 2.4, 6000, (0.6, 0.75, 1.0), (0, 0, 0), size_y=2.2)
    lamp = point('CarTopLamp', (-0.6, 0.5, CH + 0.5), 60, (1.0, 0.8, 0.6), 0.05); lamp.parent = root
    zb = CH + 2.0
    split_ropes(rp, root, zb, 4)
    sparks('SnapSp', (0, 0, zb), 4, n=90, life=(5, 14), speed=(2, 6), spread=(1, 1, 1), up=0.3)
    key_fall(root, 10, DUR['E02'])
    cam = camera(18, (0.02, 300))
    key_cam(cam, 1, (0.85, -0.75, CH + 1.25), (0.0, 0.0, CH + 1.6))
    key_cam(cam, DUR['E02'], (0.85, -0.75, CH + 1.1), (0.0, 0.0, CH - 1.5))
    shake(cam, 3, 20, 0.03, 0.02, 0.6, 2)
    return cam

def E03():   # inside: lights die, red emergency light, everything lifts (5.5–7.0 s)
    m = M(); setup(DUR['E03'], 96, exposure=0.2); world_color((0, 0, 0), 0)
    I = cab_interior(m, doors_open=0.0, floor_no='74', lobby=False)
    I['dl'].location.x = -0.28; I['dr'].location.x = 0.28
    ca = bpy.data.objects['CeilArea']
    for f, e in ((1, 70), (3, 5), (5, 60), (7, 0), (10, 30), (11, 0)): key_light(ca, f, e)
    for f, e in ((1, 1.1), (3, 0.1), (5, 1.0), (7, 0.0), (10, 0.5), (11, 0.0)): key_emit(I['ceil'], f, e)
    red = point('Emergency', (0, -CD / 2 + 0.2, CH - 0.15), 0, (1.0, 0.08, 0.04), 0.04)
    key_light(red, 11, 0); key_light(red, 13, 9); key_light(red, DUR['E03'], 9)
    box('EmLamp', (0.12, 0.04, 0.05), (0, -CD / 2 + 0.05, CH - 0.24), emission('EmLampM', (1, 0.1, 0.05), 6), c='Cab')
    cam = camera(16, (0.01, 100))
    key_cam(cam, 1, (0.2, CD / 2 - 0.3, 1.55), (0.0, -CD / 2, 1.6))
    key_cam(cam, DUR['E03'], (0.15, CD / 2 - 0.35, 1.85), (0.05, -CD / 2, 1.5), roll=0.12)
    shake(cam, 1, DUR['E03'], 0.035, 0.03, 0.4, 3, decay=False)
    return cam

def governor(m, loc, f_trip, n=None):
    """Overspeed governor on a pedestal: sheave + flyweights, spins faster, jaw trips at f_trip."""
    gx, gy, gz = loc
    red = pbr('GovRed', 'painted_metal_shutter', 0.6, tint=(0.55, 0.05, 0.03), metal=0.3, bump=0.3)
    box('GovBase', (0.5, 0.36, 0.08), (gx, gy, gz + 0.04), m['frame'], 0.008, 'Mach')
    box('GovPost', (0.22, 0.06, 0.62), (gx, gy + 0.14, gz + 0.38), red, 0.008, 'Mach')
    cyl('GovAxle', 0.025, 0.16, (gx, gy + 0.07, gz + 0.62), m['steel'], 16, (math.pi / 2, 0, 0), 'Mach')
    rot = bpy.data.objects.new('GovRot', None); link(rot, 'Mach'); rot.location = (gx, gy, gz + 0.62); rot.rotation_euler = (math.pi / 2, 0, 0)
    sh = torus('GovRim', 0.24, 0.035, (0, 0, 0), m['railb'], (0, 0, 0), 'Mach'); sh.parent = rot
    gr = torus('GovGroove', 0.215, 0.012, (0, 0, 0), m['dark'], (0, 0, 0), 'Mach'); gr.parent = rot
    hub = cyl('GovHub', 0.05, 0.12, (0, 0, 0), m['steel'], 24, (0, 0, 0), 'Mach'); hub.parent = rot
    for i in range(5):
        a = i * 2 * math.pi / 5
        sp = box(f'GovSpoke{i}', (0.2, 0.025, 0.02), (0.11 * math.cos(a), 0.11 * math.sin(a), 0), red, 0.004, 'Mach', (0, 0, a)); sp.parent = rot
    fw = []
    for s in (-1, 1):
        w = box(f'Fly{s}', (0.09, 0.05, 0.05), (s * 0.11, 0, 0.07), m['yellow'], 0.008, 'Mach'); w.parent = rot; fw.append(w)
        w.keyframe_insert('location', frame=1); w.location.x = s * 0.17; w.keyframe_insert('location', frame=f_trip); ease(w)
    # rope over the sheave going down through the floor
    for s in (-1, 1):
        tube(f'GovRope{s}', [(gx + s * 0.235, gy, gz + 0.62), (gx + s * 0.235, gy, gz - 0.5)], 0.005, m['rope'], 'Mach')
    tube('GovRopeTop', [(gx - 0.235, gy, gz + 0.62), (gx, gy, gz + 0.86), (gx + 0.235, gy, gz + 0.62)], 0.005, m['rope'], 'Mach')
    jaw = box('Jaw', (0.14, 0.12, 0.05), (gx + 0.2, gy, gz + 0.95), m['yellow'], 0.008, 'Mach')
    jaw.keyframe_insert('location', frame=f_trip); jaw.location.z = gz + 0.89; jaw.keyframe_insert('location', frame=f_trip + 2)
    # angle: speed ramps 0.8 → 5 rev/s, then stops dead at the trip
    ang = 0.0
    for f in range(1, f_trip + 1):
        rps = 0.8 + 4.2 * ((f - 1) / (f_trip - 1)) ** 1.6; ang += rps * 2 * math.pi / FPS
        rot.rotation_euler = (math.pi / 2, 0, ang); rot.keyframe_insert('rotation_euler', index=2, frame=f)
    rot.rotation_euler = (math.pi / 2, 0, ang + 0.15); rot.keyframe_insert('rotation_euler', index=2, frame=f_trip + 2)
    linear(rot)
    return rot

def E05():   # machine room: the governor feels the speed and trips (13.4–19.2 s)
    m = M(); setup(DUR['E05'], 128, exposure=0.2); world_hdri('industrial_pipe_and_valve_01', 0.25)
    W, D, H = 9.0, 7.0, 4.2
    box('MFloor', (W, D, 0.2), (0, 0, -0.1), m['concf'], c='Mach')
    box('MCeil', (W, D, 0.2), (0, 0, H + 0.1), m['conc'], c='Mach')
    for s in (-1, 1):
        box(f'MW{s}', (0.2, D, H), (s * W / 2, 0, H / 2), m['conc'], c='Mach')
        box(f'MWy{s}', (W, 0.2, H), (0, s * D / 2, H / 2), m['conc'], c='Mach')
    green = pbr('MotorGreen', 'painted_metal_shutter', 0.8, tint=(0.12, 0.25, 0.2), metal=0.3, bump=0.4)
    # traction machine: motor + gearbox + grooved sheave, ropes down through the slot
    box('MachBed', (2.6, 1.1, 0.3), (-1.2, 1.2, 0.15), m['frame'], 0.01, 'Mach')
    cyl('Motor', 0.42, 1.1, (-2.0, 1.2, 0.85), green, 48, (0, math.pi / 2, 0), 'Mach')
    for i in range(10): cyl(f'Fin{i}', 0.44, 0.02, (-2.45 + i * 0.1, 1.2, 0.85), green, 48, (0, math.pi / 2, 0), 'Mach')
    box('Gearbox', (0.8, 0.9, 0.95), (-1.05, 1.2, 0.78), green, 0.03, 'Mach')
    cyl('Brake', 0.3, 0.25, (-1.55, 1.2, 0.85), m['railb'], 48, (0, math.pi / 2, 0), 'Mach')
    shv = cyl('Sheave', 0.48, 0.42, (-0.3, 1.2, 0.95), m['railb'], 64, (0, math.pi / 2, 0), 'Mach')
    for i in range(8):
        x = -0.48 + i * 0.052
        torus(f'Groove{i}', 0.48, 0.008, (x, 1.2, 0.95), m['rope'], (0, math.pi / 2, 0), 'Mach')
        tube(f'MRope{i}', [(x, 1.2 - 0.48, 0.95), (x, 1.2 - 0.48, -1.0)], 0.0065, m['rope'], 'Mach')
        tube(f'MRopeB{i}', [(x, 1.2 + 0.48, 0.95), (x, 1.2 + 0.48, -1.0)], 0.0065, m['rope'], 'Mach')
    box('Slot', (0.6, 1.3, 0.02), (-0.3, 1.2, 0.002), m['dark'], c='Mach')
    shv.keyframe_insert('rotation_euler', frame=1); shv.rotation_euler.x = 40; shv.keyframe_insert('rotation_euler', frame=DUR['E05']); linear(shv)
    f_trip = 152
    gov_objs0 = set(bpy.data.objects)
    governor(m, (0.0, 0.0, 0.0), f_trip)
    gp = bpy.data.objects.new('GovRig', None); link(gp, 'Mach'); gp.location = (1.0, -0.6, 0.0); gp.rotation_euler.z = math.radians(-42)
    for ob in set(bpy.data.objects) - gov_objs0:
        if ob.parent is None and ob is not gp: ob.parent = gp
    # props
    ph_model('power_box_01', (3.9, 2.2, 0), (0, 0, -math.pi / 2), 1.6, 'Mach')
    ph_model('power_box_01', (3.9, 1.0, 0), (0, 0, -math.pi / 2), 1.6, 'Mach')
    ph_model('metal_tool_chest', (-3.6, -2.6, 0), (0, 0, 0.4), 1.0, 'Mach')
    ph_model('fire_alarm', (4.38, -1.2, 1.6), (0, 0, -math.pi / 2), 1.0, 'Mach')
    for i, x in enumerate((-2.5, 0.5, 3.0)):
        r, _ = ph_model('mounted_fluorescent_lights', (x, 0, H - 0.05), (0, 0, 0), 1.0, 'Mach')
        area(f'Fluo{i}', (x, 0, H - 0.2), 1.3, 90 if i != 2 else 0, (0.8, 0.92, 1.0), (0, 0, 0), size_y=0.2)
    hl = spot('GovLamp', (1.5, -1.3, 2.6), 600, 35, (1.0, 0.75, 0.45), (math.radians(20), math.radians(10), 0), 0.08)
    look(hl, Vector((1.0, -0.6, 0.6)))
    cam = camera(28, (0.02, 100), dof=(1.6, 2.8))
    key_cam(cam, 1, (3.2, -3.0, 1.75), (0.0, 0.2, 0.7))
    key_cam(cam, 90, (2.2, -1.9, 1.15), (1.0, -0.6, 0.62))
    key_cam(cam, DUR['E05'], (1.85, -1.45, 0.92), (1.0, -0.6, 0.66))
    cam.data.dof.keyframe_insert('focus_distance', frame=1)
    cam.data.dof.focus_distance = 1.2; cam.data.dof.keyframe_insert('focus_distance', frame=110)
    shake(cam, f_trip, f_trip + 14, 0.008, 0.006, 0.4, 4)
    return cam

def E06():   # under the car: the wedges ride up and bite the rail, sparks (19.2–23.1 s)
    m = M(); setup(DUR['E06'], 128, exposure=0.3); world_color((0, 0, 0), 0)
    shaft(m, -120, 30, front=False, dust=0.015)
    root, rp = car(m, 0.0, ropes=False)
    # car falling at 12 m/s, braking from f30 to stop at f108
    z = 0.0; v = 12.0
    for f in range(1, DUR['E06'] + 1):
        if f > 30: v = max(0.0, v - 12.0 / 78)
        z -= v / FPS; root.location.z = z; root.keyframe_insert('location', index=2, frame=f)
    linear(root)
    for ob in root.children:
        if ob.get('wedge'):
            ob.keyframe_insert('location', frame=18); ob.location.z += 0.05; ob.keyframe_insert('location', frame=28); ease(ob)
    s = 1
    rail_x = s * (CW / 2 + 0.28)
    def contact(fb, root=root):
        return Vector((rail_x - 0.04, 0.0, fall_contact(fb) - 0.20))
    zs = {}
    zz = 0.0; vv = 12.0
    for f in range(1, DUR['E06'] + 1):
        if f > 30: vv = max(0.0, vv - 12.0 / 78)
        zz -= vv / FPS; zs[f] = zz
    def fall_contact(fb): return zs.get(int(fb), zz)
    sparks('Brake', contact, 28, rate=14, f1=104, life=(5, 14), speed=(2, 7), spread=(0.4, 1.0, 0.3), up=0.6, axis=(-1, -1.0, -0.6), estr=120.0, size=0.008)
    glow = point('SparkGlow', (rail_x - 0.1, 0, 0), 0, (1.0, 0.5, 0.15), 0.02); glow.parent = root; glow.location = (rail_x - 0.1, 0, -0.25)
    key_light(glow, 27, 0); key_light(glow, 30, 300); key_light(glow, 100, 150); key_light(glow, 110, 0)
    work = point('Work', (0.55, -1.0, -0.1), 220, (1, 0.85, 0.7), 0.05); work.parent = root
    rim = point('Rim', (1.25, 0.6, 0.2), 160, (0.6, 0.75, 1.0), 0.05); rim.parent = root
    cam = camera(24, (0.01, 300), dof=(0.6, 4.0)); cam.parent = root
    cam.location = (rail_x - 0.30, -0.42, -0.85); look(cam, Vector((rail_x - 0.02, 0.0, -0.30)))
    cam.keyframe_insert('location', frame=1); cam.keyframe_insert('rotation_euler', frame=1)
    cam.location = (rail_x - 0.26, -0.38, -0.80); cam.keyframe_insert('location', frame=DUR['E06'])
    shake(cam, 28, 110, 0.006, 0.008, 0.25, 6)
    return cam

def E07():   # the car grinds to a stop in the shaft (23.1–25.2 s)
    m = M(); setup(DUR['E07'], 128, exposure=0.4); world_color((0, 0, 0), 0)
    shaft(m, -20, 30, dust=0.025, cut_side='-x')
    root, rp = car(m, 0.0, ropes=False)
    z = 6.0; v = 5.0
    for f in range(1, DUR['E07'] + 1):
        v = max(0.0, v - 5.0 / 36); z -= v / FPS
        root.location.z = z; root.keyframe_insert('location', index=2, frame=f)
    linear(root)
    stop_z = z
    for s in (-1, 1):
        sparks(f'Stop{s}', (s * (CW / 2 + 0.24), 0, stop_z - 0.2), 2, rate=6, f1=34, life=(5, 12), speed=(1.5, 5), spread=(0.6, 1, 0.3), up=0.5)
    area('TopGlow', (0, 0, 29.0), 2.4, 6000, (0.6, 0.75, 1.0), (0, 0, 0), size_y=2.2)
    k1 = area('Key', (-3.0, -2.2, stop_z + 3.2), 1.5, 900, (1.0, 0.85, 0.7)); look(k1, Vector((0, 0, stop_z + 1.0)))
    k2 = area('Fill', (-2.5, 1.8, stop_z - 0.5), 1.0, 300, (0.6, 0.75, 1.0)); look(k2, Vector((0, 0, stop_z + 1.0)))
    for s in (-1, 1):
        g = point(f'StopGlow{s}', (s * (CW / 2 + 0.2), -0.2, stop_z - 0.25), 0, (1.0, 0.5, 0.15), 0.02)
        key_light(g, 1, 250); key_light(g, 34, 120); key_light(g, 40, 0)
    cam = camera(24, (0.02, 300))
    key_cam(cam, 1, (-4.2, -1.6, stop_z + 1.6), (0, 0, stop_z + 1.6))
    key_cam(cam, DUR['E07'], (-3.9, -1.4, stop_z + 1.3), (0, 0, stop_z + 1.4))
    shake(cam, 34, 46, 0.03, 0.015, 0.5, 7)
    return cam

def E08():   # 1854, Crystal Palace: Otis has his own rope cut (25.2–31.6 s)
    m = M(); setup(DUR['E08'], 128, exposure=0.0, look='AgX - Base Contrast'); world_hdri('leadenhall_market', 1.0, rot=0.6)
    wood = pbr('OldWood', 'old_wood_floor', 1.2, rough_mul=1.0)
    plank = pbr('Plank', 'dark_wood', 1.0, tint=(1.0, 0.9, 0.75))
    iron = mat('Iron', (0.08, 0.08, 0.08), 0.9, 0.5)
    box('Stage', (14, 10, 0.3), (0, 0, -0.15), wood, c='Otis')
    H = 7.0
    for s in (-1, 1):
        box(f'Post{s}', (0.26, 0.26, H), (s * 1.25, 0, H / 2), plank, 0.01, 'Otis')
        box(f'Ratchet{s}', (0.04, 0.1, H - 0.6), (s * 1.1, 0, H / 2), iron, 0.003, 'Otis')
        for k in range(int((H - 0.8) / 0.12)):
            box(f'Tooth{s}{k}', (0.05, 0.1, 0.05), (s * 1.06, 0, 0.5 + k * 0.12), iron, 0.0, 'Otis', (0, s * 0.6, 0))
        box(f'Brace{s}', (0.12, 0.12, 2.4), (s * 1.25, 0.9, 1.0), plank, 0.01, 'Otis', (0.7, 0, 0))
    box('TopBeam', (2.9, 0.3, 0.3), (0, 0, H + 0.15), plank, 0.01, 'Otis')
    pul = cyl('Pulley', 0.28, 0.08, (0, 0, H + 0.45), iron, 48, (math.pi / 2, 0, 0), 'Otis')
    plat = bpy.data.objects.new('Platform', None); link(plat, 'Otis'); plat.location = (0, 0, 3.4)
    P = lambda o: (setattr(o, 'parent', plat), o)[1]
    P(box('Deck', (2.0, 1.8, 0.12), (0, 0, 0), plank, 0.008, 'Otis'))
    for s in (-1, 1):
        P(box(f'Side{s}', (0.1, 0.1, 1.9), (s * 0.95, 0, 0.95), plank, 0.006, 'Otis'))
    P(box('Cross', (2.0, 0.12, 0.12), (0, 0, 1.9), plank, 0.006, 'Otis'))
    spring = P(tube_smooth('WagonSpring', [(-0.85, 0, 2.0), (-0.4, 0, 2.18), (0, 0, 2.22), (0.4, 0, 2.18), (0.85, 0, 2.0)], 0.03, iron, 'Otis'))
    for s in (-1, 1):
        pw = P(box(f'Pawl{s}', (0.22, 0.06, 0.05), (s * 0.95, 0, 2.0), iron, 0.004, 'Otis'))
        pw['pawl'] = s
    cr, _ = ph_model('wooden_crate_01', (0.35, 0.2, 0.06), (0, 0, 0.2), 1.0, 'Otis'); cr.parent = plat
    br, _ = ph_model('Barrel_01', (-0.45, -0.3, 0.06), (0, 0, 0), 0.9, 'Otis'); br.parent = plat
    cr2, _ = ph_model('wooden_crate_01', (0.3, 0.25, 0.75), (0, 0, -0.3), 0.8, 'Otis'); cr2.parent = plat
    rope = pbr('Hemp', 'old_wood_floor', 0.05, tint=(0.9, 0.75, 0.5))
    ru = tube('RopeUp', [(0, 0, 2.2), (0, 0, H + 0.2)], 0.022, rope, 'Otis'); ru.parent = plat
    tube('RopeDown', [(0.28, 0, H + 0.45), (0.3, 0, 0.9), (2.6, 0.6, 0.6)], 0.022, rope, 'Otis')
    box('Winch', (0.6, 0.5, 0.6), (2.9, 0.6, 0.3), plank, 0.01, 'Otis')
    f_cut = 110
    # rope cut: upper part whips up, platform drops 9 cm in 3 frames, pawls bite, bounce
    ru.keyframe_insert('scale', frame=f_cut); ru.scale = (1, 1, 0.0); ru.keyframe_insert('scale', frame=f_cut + 1)
    ru2 = tube('RopeUp2', [(0, 0, 0), (0, 0, H - 3.2)], 0.022, rope, 'Otis'); ru2.location = (0, 0, 3.4 + 2.6); ru2.scale = (1, 1, 0)
    ru2.keyframe_insert('scale', frame=f_cut); ru2.scale = (1, 1, 1); ru2.keyframe_insert('scale', frame=f_cut + 1)
    ru2.keyframe_insert('location', frame=f_cut + 1)
    for k, (dz, rx) in enumerate(((0.6, 0.2), (1.4, -0.3), (2.2, 0.25), (2.8, -0.1)), 1):
        ru2.location.z = 6.0 + dz; ru2.rotation_euler.x = rx; ru2.keyframe_insert('location', frame=f_cut + 1 + k * 2); ru2.keyframe_insert('rotation_euler', frame=f_cut + 1 + k * 2)
    plat.keyframe_insert('location', frame=f_cut)
    for k, z in ((2, 3.36), (3, 3.31), (5, 3.33), (7, 3.315), (10, 3.32)):
        plat.location.z = z; plat.keyframe_insert('location', frame=f_cut + k)
    spring.keyframe_insert('scale', frame=f_cut); spring.scale = (1.02, 1, 0.7); spring.keyframe_insert('scale', frame=f_cut + 2)
    for pw in [o for o in plat.children if o.get('pawl')]:
        pw.keyframe_insert('location', frame=f_cut); pw.location.x += pw['pawl'] * 0.08; pw.keyframe_insert('location', frame=f_cut + 2)
    sun(3.0, (math.radians(50), 0, math.radians(30)), (1.0, 0.92, 0.8), 2.0)
    cam = camera(30, (0.05, 400), dof=(4.6, 4.0))
    key_cam(cam, 1, (2.2, -4.6, 1.2), (0, 0, 4.1))
    key_cam(cam, DUR['E08'], (1.6, -3.7, 1.5), (0, 0, 4.3))
    shake(cam, f_cut + 1, f_cut + 12, 0.01, 0.008, 0.4, 8)
    return cam

def E09():   # jumping at the last second barely helps — lie flat (31.6–35.7 s)
    m = M(); setup(DUR['E09'], 128, exposure=0.5); world_color((0, 0, 0), 0)
    shaft(m, -150, 30, dust=0.02, cut_side='-x')
    root, rp = car(m, 0.0, ropes=False)
    I = cab_interior(m, 0.0, doors_open=0.0, floor_no='--', lobby=False)
    for ob in list(bpy.data.collections['Cab'].objects):
        if ob.name.startswith('IWall-1') or ob.name.startswith('IPanel-1') or ob.name.startswith('Rail-1') or ob.name.startswith('RailP-1'):
            bpy.data.objects.remove(ob); continue
        if ob.parent is None: ob.parent = root
    bpy.data.objects['Cab'].hide_render = True
    I['dl'].location.x = -0.28; I['dr'].location.x = 0.28
    key_fall(root, 1, DUR['E09'], 0.0, vmax=32.0)
    for ob in list(bpy.data.collections['Lights'].objects):
        if ob.name == 'CeilArea': ob.parent = root
    red = point('Emergency', (0, -CD / 2 + 0.2, CH - 0.15), 12, (1.0, 0.1, 0.05), 0.04); red.parent = root
    cam = camera(22, (0.02, 400)); cam.parent = root
    cam.location = (-3.4, -0.9, 1.3); look(cam, Vector((0, 0, 1.1)))
    cam.keyframe_insert('location', frame=1); cam.keyframe_insert('rotation_euler', frame=1)
    cam.location = (-3.0, -0.7, 1.2); cam.keyframe_insert('location', frame=DUR['E09'])
    shake(cam, 1, DUR['E09'], 0.02, 0.01, 0.35, 9, decay=False)
    return cam

# ---------------------------------------------------------------- 1945 New York
def skyline(seed=11, fog=(0.62, 0.64, 0.66), k=520.0, esb=(0, 0, 0)):
    rnd = random.Random(seed)
    lime = pbr('Limestone', 'concrete_wall_006', 6.0, tint=(0.85, 0.83, 0.78), rough_mul=1.0, bump=0.3)
    dist_fog(lime, fog, k)
    city = []
    bmats = []
    for i in range(4):
        mm = pbr(f'Bldg{i}', ['brushed_concrete', 'concrete_wall_006', 'corrugated_iron_02', 'concrete_floor_worn_001'][i], 8.0,
                 tint=[(0.6, 0.55, 0.5), (0.7, 0.68, 0.65), (0.5, 0.45, 0.42), (0.75, 0.72, 0.7)][i])
        dist_fog(mm, fog, k); bmats.append(mm)
    for gx in range(-12, 13):
        for gy in range(-12, 13):
            x, y = gx * 80 + rnd.uniform(-8, 8), gy * 70 + rnd.uniform(-8, 8)
            if abs(x - esb[0]) < 90 and abs(y - esb[1]) < 70: continue
            dd = math.hypot(x, y)
            h = max(12, rnd.lognormvariate(3.4, 0.55) * (1.4 if dd < 500 else 0.8))
            h = min(h, 230)
            w, d = rnd.uniform(28, 60), rnd.uniform(24, 50)
            mm = bmats[rnd.randrange(4)]
            box(f'B{gx}_{gy}', (w, d, h), (x, y, h / 2), mm, c='City')
            if h > 90 and rnd.random() < 0.6:
                box(f'Bt{gx}_{gy}', (w * 0.6, d * 0.6, h * 0.25), (x, y, h + h * 0.125), mm, c='City')
    ground = mat('Street', (0.12, 0.12, 0.12), 0.0, 0.8); dist_fog(ground, fog, k)
    box('Ground', (4000, 4000, 1), (0, 0, -0.5), ground, c='City')
    # Empire State Building massing (1945: roof 381 m with mast)
    ex, ey, ez = esb
    E = lambda n, s, z0, z1: box('ESB_' + n, (s[0], s[1], z1 - z0), (ex, ey, ez + (z0 + z1) / 2), lime, c='ESB')
    E('base', (130, 60, 0), 0, 25); E('s1', (100, 50, 0), 25, 82); E('s2', (62, 46, 0), 82, 245)
    E('w1', (78, 32, 0), 82, 230); E('w2', (46, 58, 0), 82, 236)
    E('s3', (52, 40, 0), 245, 262); E('s4', (44, 34, 0), 262, 282); E('s5', (38, 30, 0), 282, 320)
    E('s6', (30, 24, 0), 320, 328); E('s7', (24, 20, 0), 328, 336)
    cyl('ESB_mast', 9, 40, (ex, ey, ez + 356), lime, 32, (0, 0, 0), 'ESB')
    cyl('ESB_dome', 6, 12, (ex, ey, ez + 382), lime, 32, (0, 0, 0), 'ESB', r2=2.5)
    cyl('ESB_needle', 0.8, 14, (ex, ey, ez + 395), lime, 12, (0, 0, 0), 'ESB')
    # window rows: thin dark inset strips on the shaft faces
    win = mat('ESBWin', (0.05, 0.05, 0.055), 0.6, 0.25); dist_fog(win, fog, k)
    for face in (-1, 1):
        for i in range(-7, 8):
            box(f'Wv{face}{i}', (1.2, 0.3, 160), (ex + i * 3.8, ey + face * 23.05, ez + 82 + 80), win, c='ESB')
            box(f'Wu{face}{i}', (0.3, 1.2, 160), (ex + face * 31.05, ey + i * 2.9, ez + 82 + 80), win, c='ESB')
    return lime

def b25(loc=(0, 0, 0), c='Plane'):
    od = pbr('OliveDrab', 'painted_metal_shutter', 1.5, tint=(0.24, 0.26, 0.17), metal=0.4, rough_mul=0.9, bump=0.2)
    glass = mat('Glazing', (0.2, 0.22, 0.25), 0.0, 0.05, alpha=1.0)
    root = bpy.data.objects.new('B25', None); link(root, c); root.location = loc
    P = lambda o: (setattr(o, 'parent', root), o)[1]
    # fuselage along +X (nose at +X), 16 m
    P(cyl('Fus', 1.0, 11.0, (0.5, 0, 0), od, 32, (0, math.pi / 2, 0), c))
    P(cyl('FusNose', 1.0, 3.0, (7.5, 0, 0), od, 32, (0, math.pi / 2, 0), c, r2=0.55))
    P(cyl('NoseGlass', 0.55, 1.0, (9.5, 0, 0), glass, 32, (0, math.pi / 2, 0), c, r2=0.15))
    P(cyl('FusTail', 1.0, 3.0, (-6.5, 0, 0.15), od, 32, (0, -math.pi / 2, 0), c, r2=0.35))
    P(box('Canopy', (1.6, 1.0, 0.6), (4.8, 0, 0.95), glass, 0.25, c))
    # high wing, 20.6 m span, slight gull
    for s in (-1, 1):
        P(box(f'WingIn{s}', (3.2, 3.6, 0.35), (1.2, s * 2.6, 0.75), od, 0.1, c))
        P(box(f'WingOut{s}', (2.4, 6.6, 0.25), (1.0, s * 7.6, 0.85), od, 0.08, c, (s * -0.05, 0, 0)))
        P(cyl(f'Nacelle{s}', 0.75, 4.2, (2.2, s * 4.0, 0.45), od, 24, (0, math.pi / 2, 0), c, r2=0.6))
        disc = P(cyl(f'Prop{s}', 1.85, 0.03, (4.4, s * 4.0, 0.45), mat('PropBlur', (0.05, 0.05, 0.05), 0.0, 0.5, alpha=0.25), 48, (0, math.pi / 2, 0), c))
        for i in range(3):
            bl = P(box(f'Blade{s}{i}', (0.06, 0.24, 1.8), (4.42, s * 4.0, 0.45), mat('BladeM', (0.03, 0.03, 0.03), 0.3, 0.4), 0.02, c, (i * 2.094, 0, 0)))
            bl.location.z = 0.45; bl.rotation_mode = 'XYZ'
            for f, a in ((1, i * 2.094), (31, i * 2.094 + 60 * math.pi)):
                bl.rotation_euler.x = a; bl.keyframe_insert('rotation_euler', index=0, frame=f)
            linear(bl)
        P(box(f'Fin{s}', (1.6, 0.18, 2.2), (-7.2, s * 2.6, 1.0), od, 0.06, c))
    P(box('Tailplane', (1.8, 5.6, 0.18), (-7.2, 0, 0.35), od, 0.05, c))
    return root

def flash_sphere(loc, f, scale=20, c='FX'):
    m = emission('Flash', (1.0, 0.8, 0.5), 40.0)
    s = cyl('FlashS', 1, 1, loc, m, 24, (0, 0, 0), c); s.scale = (0, 0, 0)
    s.keyframe_insert('scale', frame=f - 1); s.scale = (scale, scale, scale * 0.6); s.keyframe_insert('scale', frame=f + 2)
    s.scale = (scale * 1.6,) * 3; s.keyframe_insert('scale', frame=f + 8); s.scale = (0, 0, 0); s.keyframe_insert('scale', frame=f + 14)
    l = point('FlashL', loc, 0, (1.0, 0.75, 0.45), 4)
    key_light(l, f - 1, 0); key_light(l, f + 1, 4e7); key_light(l, f + 10, 5e6); key_light(l, f + 20, 0)
    return s

FOG45 = (0.66, 0.67, 0.68)

def E10():   # July 1945, Manhattan in fog (35.7–39.8 s)
    m = M(); setup(DUR['E10'], 64, exposure=0.0, look='AgX - Base Contrast'); world_color(FOG45, 1.0)
    skyline(fog=FOG45, k=650.0)
    sun(1.5, (math.radians(60), 0, math.radians(-40)), (1, 1, 1), 8.0)
    cam = camera(40, (1, 20000))
    key_cam(cam, 1, (-520, -700, 210), (0, 0, 250))
    key_cam(cam, DUR['E10'], (-440, -610, 235), (0, 0, 268))
    return cam

def E11():   # a B-25 bomber comes out of the fog into the 79th floor (39.8–43.4 s)
    m = M(); setup(DUR['E11'], 64, exposure=0.0, look='AgX - Base Contrast'); world_color(FOG45, 1.0)
    skyline(fog=FOG45, k=300.0)
    sun(1.5, (math.radians(60), 0, math.radians(-40)), (1, 1, 1), 8.0)
    pl = b25((-900, -300, 290))
    for mm in ('OliveDrab', 'Glazing', 'BladeM'):
        if bpy.data.materials.get(mm): dist_fog(bpy.data.materials[mm], FOG45, 300.0)
    f_hit = 84
    tgt = Vector((-34, -18, 279)); p0 = Vector(pl.location)
    d = (tgt - p0).normalized(); pl.rotation_euler = (0.0, 0.01, math.atan2(d.y, d.x))
    for f in range(1, f_hit + 1):
        u = (f - 1) / (f_hit - 1); pl.location = p0.lerp(tgt, u); pl.keyframe_insert('location', frame=f)
    linear(pl)
    pl.keyframe_insert('hide_render', frame=f_hit); pl.hide_render = True; pl.keyframe_insert('hide_render', frame=f_hit + 1)
    flash_sphere((-34, -18, 279), f_hit + 1, 14)
    deb = mat('Debris', (0.1, 0.1, 0.1), 0.5, 0.6)
    rnd = random.Random(4)
    for i in range(40):
        d = box(f'Deb{i}', (rnd.uniform(0.3, 1.5),) * 3, (-34, -18, 279), deb, c='FX'); d.scale = (0, 0, 0)
        d.keyframe_insert('scale', frame=f_hit); d.scale = (1, 1, 1); d.keyframe_insert('scale', frame=f_hit + 1)
        v = Vector((rnd.uniform(-1, 0.3), rnd.uniform(-1, 1), rnd.uniform(-0.3, 0.8))).normalized() * rnd.uniform(15, 40)
        for k in range(0, 25, 3):
            t = k / FPS; d.location = Vector((-34, -18, 279)) + v * t + Vector((0, 0, -4.9 * t * t)); d.keyframe_insert('location', frame=f_hit + 1 + k)
    cam = camera(35, (1, 20000))
    C = Vector((-80, -85, 274))
    for f in (1, 30, 55, 70, 78):
        u = (f - 1) / (f_hit - 1); key_cam(cam, f, C, p0.lerp(tgt, u).lerp(tgt, 0.25))
    key_cam(cam, f_hit, C, tgt + Vector((0, 0, 4))); key_cam(cam, DUR['E11'], C + Vector((-2, -2, 0)), tgt + Vector((0, 0, 6)))
    shake(cam, f_hit + 1, DUR['E11'], 0.6, 0.01, 0.4, 10)
    return cam

def old_cab(m, z=0.0, lit=True, c='Old'):
    wood = pbr('OldCabWood', 'dark_wood', 0.9, tint=(0.85, 0.7, 0.55), rough_mul=0.8)
    brass = mat('Brass', (0.78, 0.56, 0.25), 1.0, 0.3)
    floor = pbr('OldFloor', 'old_wood_floor', 0.8)
    box('OFloor', (CW, CD, 0.03), (0, 0, z - 0.015), floor, c=c)
    box('OCeil', (CW, CD, 0.04), (0, 0, z + CH + 0.02), wood, c=c)
    for s in (-1, 1): box(f'OW{s}', (0.04, CD, CH), (s * (CW / 2 + 0.02), 0, z + CH / 2), wood, 0.004, c)
    box('OBack', (CW, 0.04, CH), (0, CD / 2 + 0.02, z + CH / 2), wood, 0.004, c)
    for s in (-1, 1):
        for zz in (0.4, 1.2, 2.0):
            box(f'Mould{s}{zz}', (0.02, CD - 0.1, 0.05), (s * (CW / 2 - 0.005), 0, z + zz), wood, 0.006, c)
        tube(f'BrassRail{s}', [(s * (CW / 2 - 0.07), -CD / 2 + 0.2, z + 0.95), (s * (CW / 2 - 0.07), CD / 2 - 0.2, z + 0.95)], 0.02, brass, c)
    # scissor gate at the front (y=-CD/2)
    for i in range(-8, 9):
        x = i * 0.1
        box(f'GateV{i}', (0.012, 0.012, 2.2), (x, -CD / 2 + 0.03, z + 1.1), brass, 0.0, c)
        box(f'GateX{i}', (0.008, 0.008, 0.36), (x + 0.05, -CD / 2 + 0.035, z + 1.1), brass, 0.0, c, (0, 0.28, 0))
    box('GateTop', (CW, 0.03, 0.04), (0, -CD / 2 + 0.03, z + 2.22), brass, 0.004, c)
    # dial indicator above the gate
    dial = cyl('Dial', 0.16, 0.02, (0, -CD / 2 + 0.06, z + CH - 0.15), brass, 48, (math.pi / 2, 0, 0), c)
    face = cyl('DialFace', 0.14, 0.022, (0, -CD / 2 + 0.06, z + CH - 0.15), mat('DialFaceM', (0.85, 0.82, 0.7), 0, 0.5), 48, (math.pi / 2, 0, 0), c)
    needle = box('Needle', (0.01, 0.005, 0.12), (0, -CD / 2 + 0.085, z + CH - 0.15 + 0.05), mat('NeedleM', (0.05, 0.05, 0.05)), 0, c)
    lamp, _ = ph_model('caged_hanging_light', (0, 0.1, z + CH), (0, 0, 0), 0.45, c)
    bulb = point('OldBulb', (0, 0.1, z + CH - 0.3), 60 if lit else 0, (1.0, 0.7, 0.4), 0.03); bulb.parent = lamp
    return lamp, bulb, needle

def E12():   # 1945: Betty Lou Oliver is put in a car to go down (43.4–48.0 s)
    m = M(); setup(DUR['E12'], 128, exposure=0.3, look='AgX - Base Contrast'); world_color((0, 0, 0), 0)
    lamp, bulb, needle = old_cab(m)
    lamp.rotation_mode = 'XYZ'
    for f, a in ((1, 0.06), (35, -0.05), (70, 0.045), (105, -0.04), (138, 0.035)):
        lamp.rotation_euler.x = a; lamp.keyframe_insert('rotation_euler', index=0, frame=f)
    for f, e in ((1, 60), (60, 60), (62, 15), (64, 55), (100, 55), (101, 10), (103, 58)): key_light(bulb, f, e)
    dust = box('OldDust', (CW, CD, CH), (0, 0, CH / 2), volume('OldDustM', 0.06, (0.9, 0.85, 0.8), 0.4), c='Old'); dust.visible_shadow = False
    # corridor outside the gate (smoke-filled, lit from far)
    box('Hall', (6, 0.1, 3), (0, -CD / 2 - 2.5, 1.5), pbr('HallPlaster', 'brushed_concrete', 2.0), c='Old')
    area('HallLight', (0, -CD / 2 - 1.2, 2.8), 2.0, 80, (1.0, 0.9, 0.8))
    cam = camera(20, (0.01, 50))
    key_cam(cam, 1, (0.55, CD / 2 - 0.15, 1.35), (-0.1, -CD / 2, 1.55))
    key_cam(cam, DUR['E12'], (0.42, CD / 2 - 0.3, 1.4), (-0.12, -CD / 2, 1.7))
    shake(cam, 1, DUR['E12'], 0.006, 0.004, 0.2, 11, decay=False)
    return cam

def E13():   # the cables snap — she falls seventy-five floors (48.0–52.8 s)
    m = M(); setup(DUR['E13'], 128, exposure=0.4, look='AgX - Base Contrast'); world_color((0, 0, 0), 0)
    shaft(m, -220, 30, dust=0.02, lights=True)
    root, rp = car(m, 0.0, rope_top=30)
    area('TopGlow', (0, 0, 29.0), 2.4, 5000, (0.8, 0.85, 1.0), (0, 0, 0), size_y=2.2)
    f_snap = 59
    split_ropes(rp, root, CH + 2.2, f_snap, seed=9, top=30)
    sparks('Snap2', (0, 0, CH + 2.2), f_snap, n=80, life=(5, 14), speed=(2, 6), spread=(1, 1, 1), up=0.3)
    key_fall(root, f_snap + 4, DUR['E13'], 0.0, vmax=45.0)
    lamp = point('CarTopLamp', (-0.6, 0.5, CH + 0.5), 50, (1.0, 0.8, 0.6), 0.05); lamp.parent = root
    cam = camera(20, (0.02, 600))
    cam.location = (0.9, -0.8, CH + 1.4); look(cam, Vector((0.0, 0.1, CH + 2.6)))
    cam.keyframe_insert('location', frame=1); cam.keyframe_insert('rotation_euler', frame=1)
    cam.keyframe_insert('location', frame=f_snap + 4); cam.keyframe_insert('rotation_euler', frame=f_snap + 4)
    # then the camera rides the falling car, looking down the shaft past its side
    for f in range(f_snap + 5, DUR['E13'] + 1, 1):
        z = fall_z(f, f_snap + 4, 0.0, vmax=45.0)
        u = min(1.0, (f - f_snap - 5) / 18)
        cam.location = Vector((0.9, -0.8, CH + 1.4 + z)).lerp(Vector((1.05, -0.9, CH + 0.6 + z)), u)
        tgt = Vector((0.0, 0.1, CH + 2.6 + z)).lerp(Vector((0.4, -0.2, z - 30)), u)
        look(cam, tgt); cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
    linear(cam)
    shake(cam, f_snap, DUR['E13'], 0.02, 0.012, 0.3, 12, decay=False)
    return cam

def coil(name, center, r0, r1, turns, h, m, c='Pit'):
    pts = []
    for i in range(int(turns * 40)):
        a = i / 40 * 2 * math.pi; u = i / (turns * 40)
        r = r0 + (r1 - r0) * (0.5 + 0.5 * math.sin(u * 17)) ; z = h * u + 0.03 * math.sin(a * 3)
        pts.append((r * math.cos(a), r * math.sin(a), 0.05 + z))
    ob = tube_smooth(name, pts, 0.022, m, c); ob.location = center; return ob

def E14():   # the pit: air and the coiled cable cushion the fall (52.8–56.3 s)
    m = M(); setup(DUR['E14'], 128, exposure=0.5, look='AgX - Base Contrast'); world_color((0, 0, 0), 0)
    shaft(m, -2, 40, front=True, dust=0.01, lights=True)
    box('PitFloor', (SW, SD, 0.4), (0, 0, -2.2), m['concf'], c='Pit')
    coils = []
    for i, (r0, r1, tu, hh) in enumerate(((0.5, 0.95, 6, 0.35), (0.3, 0.8, 5, 0.28), (0.6, 1.05, 4, 0.22))):
        coils.append(coil(f'Coil{i}', (0.1 * i - 0.1, 0.05 * i, -2.0 + i * 0.12), r0, r1, tu, hh, m['rope']))
    for s in (-1, 1):
        cyl(f'Buffer{s}', 0.12, 0.6, (s * 0.6, 0.6, -1.7), m['yellow'], 24, (0, 0, 0), 'Pit')
    root, rp = car(m, 30.0, ropes=False)
    f_hit = 24
    for f in range(1, DUR['E14'] + 1):
        if f <= f_hit: z = -0.95 + (f_hit - f) * 1.3
        else:
            k = f - f_hit; z = -0.95 - 0.28 * (1 - math.exp(-k / 2.5)) + 0.05 * math.exp(-k / 6) * math.sin(k * 0.9)
        root.location.z = z; root.keyframe_insert('location', index=2, frame=f)
    linear(root)
    for cl in coils:
        cl.keyframe_insert('scale', frame=f_hit); cl.scale = (1.15, 1.15, 0.45); cl.keyframe_insert('scale', frame=f_hit + 4)
    # dust burst: expanding volume puffs
    rnd = random.Random(14); dm = volume('PitDust', 0.22, (0.75, 0.72, 0.68), 0.3)
    for i in range(9):
        p = cyl(f'Puff{i}', 1, 1, (rnd.uniform(-1.0, 0.4), rnd.uniform(-0.4, 1.0), -1.85), dm, 16, (0, 0, 0), 'Pit'); p.scale = (0, 0, 0)
        p.keyframe_insert('scale', frame=f_hit); s = rnd.uniform(0.25, 0.45); p.scale = (s, s, s * 0.5); p.keyframe_insert('scale', frame=f_hit + 4)
        p.location.z += rnd.uniform(0.3, 1.2); p.scale = (s * 1.6,) * 3; p.keyframe_insert('scale', frame=DUR['E14']); p.keyframe_insert('location', frame=DUR['E14'])
    lamp = point('PitLamp', (1.1, -1.0, -1.5), 40, (1.0, 0.8, 0.6), 0.05)
    key_light(lamp, f_hit, 40); key_light(lamp, f_hit + 2, 0); key_light(lamp, f_hit + 6, 25); key_light(lamp, f_hit + 8, 3); key_light(lamp, f_hit + 12, 18)
    cam = camera(16, (0.02, 300))
    key_cam(cam, 1, (1.15, -1.05, -1.25), (-0.4, 0.4, 0.6))
    key_cam(cam, f_hit, (1.15, -1.05, -1.25), (-0.4, 0.4, -0.6))
    key_cam(cam, DUR['E14'], (1.12, -1.02, -1.3), (-0.4, 0.4, -1.1))
    shake(cam, f_hit, f_hit + 30, 0.05, 0.04, 0.4, 13)
    return cam

def E15():   # bookend: a modern car arrives safely, the doors open on the lobby (56.3–60.0 s)
    m = M(); setup(DUR['E15'], 128, exposure=0.2); world_color((0.02, 0.02, 0.02), 1.0)
    I = cab_interior(m, floor_no='G')
    for f, o in ((1, 0.0), (12, 0.0), (52, 1.0)):
        for d, s in ((I['dl'], -1), (I['dr'], 1)):
            d.location.x = s * (0.28 + 0.55 * o); d.keyframe_insert('location', frame=f, index=0)
    ease(I['dl']); ease(I['dr'])
    bpy.data.objects['LobbyLight'].data.energy = 600
    cam = camera(16, (0.01, 100))
    key_cam(cam, 1, (0.15, CD / 2 - 0.3, 1.6), (0.0, -CD / 2, 1.6)); key_cam(cam, DUR['E15'], (0.0, -0.1, 1.62), (0.0, -CD / 2 - 1.0, 1.55))
    return cam


SHOTS = {k: globals()[k] for k in DUR}

def build(shot):
    reset(); random.seed(7); return SHOTS[shot]()

def out_dir(): return r'D:\aifilm\out\rtx5090\test\bl_s02'

if __name__ == '__main__' and '--' in sys.argv:
    a = sys.argv[sys.argv.index('--') + 1:]
    shot, mode = a[0], a[1]
    build(shot)
    if mode == 'still':
        bpy.context.scene.render.resolution_percentage = 50
        f = int(a[2]) if len(a) > 2 else DUR[shot] // 2
        render_still(os.path.join(out_dir(), f'{shot}_f{f:03d}.jpg'), f)
    elif mode == 'final':
        render_anim(os.path.join(r'E:\blender\s02\frames', shot))
