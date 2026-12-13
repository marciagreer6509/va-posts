# Runs INSIDE the live MCP Blender: import NASA glb files once, scale to real size, save as .blend libraries for fast append.
import bpy, mathutils, os
A = r'E:\blender\assets\space'; OUT = r'E:\blender\s03\assets'; os.makedirs(OUT, exist_ok=True)
def bounds(objs):
    mn = mathutils.Vector((1e9,) * 3); mx = -mn
    for o in objs:
        if o.type != 'MESH': continue
        for c in o.bound_box:
            w = o.matrix_world @ mathutils.Vector(c); mn = mathutils.Vector(map(min, mn, w)); mx = mathutils.Vector(map(max, mx, w))
    return mn, mx
info = {}
for name, fn, target_len, axis in [('ISS', 'iss.glb', 109.0, 1), ('EMU', 'emu.glb', 1.88, 2), ('GLOVE', 'Astronaut Glove.glb', 0.30, None), ('Z2', 'z2.glb', 1.85, 2), ('GEMINI', 'Gemini Spacesuit.glb', 1.80, 2)]:
    p = os.path.join(A, fn)
    if not os.path.exists(p): info[name] = 'missing'; continue
    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=p)
    objs = list(bpy.data.objects); bpy.context.view_layer.update()
    mn, mx = bounds(objs); size = mx - mn
    L = size[axis] if axis is not None else max(size)
    k = target_len / L
    root = bpy.data.objects.new(name + '_ROOT', None); bpy.context.scene.collection.objects.link(root)
    ctr = (mn + mx) / 2
    for o in objs:
        if o.parent is None: o.parent = root
    root.location = (-ctr.x * k, -ctr.y * k, -ctr.z * k); root.scale = (k, k, k)
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    for o in list(bpy.data.objects):
        for c in o.users_collection: c.objects.unlink(o)
        col.objects.link(o)
    bpy.context.view_layer.update(); mn2, mx2 = bounds(list(bpy.data.objects))
    for im in bpy.data.images:
        if im.packed_file is None and im.source == 'FILE': pass
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, name.lower() + '.blend'), compress=True)
    info[name] = dict(scale=round(k, 3), size=[round(v, 2) for v in (mx2 - mn2)], objs=len(objs), polys=sum(len(o.data.polygons) for o in objs if o.type == 'MESH'))
bpy.ops.wm.read_homefile(use_empty=True)
result = info
