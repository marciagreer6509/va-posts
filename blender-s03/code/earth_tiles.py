# Runs INSIDE the MCP Blender on the Beast: download NASA GIBS VIIRS true-colour (26 Apr 2024) tiles, stitch to one JPEG per box.
import bpy, os, urllib.request, numpy as np
OUT = r'E:\blender\assets\space'
DATE = '2024-04-26'
BOXES = {  # name: (lat0, lat1, lon0, lon1, rows, cols, deg_per_px, layer)
    'gibs_near': (18.0, 32.0, -86.0, -70.0, 4, 4, 0.00225, 'VIIRS_SNPP_CorrectedReflectance_TrueColor'),
    'gibs_wide': (0.0, 50.0, -110.0, -45.0, 4, 4, 0.009, 'VIIRS_SNPP_CorrectedReflectance_TrueColor'),
}
log = {}
for name, (la0, la1, lo0, lo1, R, C, d, layer) in BOXES.items():
    if os.path.exists(os.path.join(OUT, name + '.jpg')): log[name] = 'exists'; continue
    tw = round((lo1 - lo0) / C / d); th = round((la1 - la0) / R / d)
    big = np.zeros((th * R, tw * C, 4), np.float32)
    for r in range(R):
        for c in range(C):
            a0 = la0 + r * (la1 - la0) / R; a1 = a0 + (la1 - la0) / R
            o0 = lo0 + c * (lo1 - lo0) / C; o1 = o0 + (lo1 - lo0) / C
            url = (f'https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.3.0&LAYERS={layer}'
                   f'&CRS=EPSG:4326&BBOX={a0},{o0},{a1},{o1}&WIDTH={tw}&HEIGHT={th}&FORMAT=image/jpeg&TIME={DATE}')
            fp = os.path.join(OUT, f'_t_{name}_{r}_{c}.jpg')
            urllib.request.urlretrieve(url, fp)
            im = bpy.data.images.load(fp); px = np.empty(tw * th * 4, np.float32); im.pixels.foreach_get(px)
            big[r * th:(r + 1) * th, c * tw:(c + 1) * tw] = px.reshape(th, tw, 4)   # Blender rows go bottom-up = south first
            bpy.data.images.remove(im); os.remove(fp)
    H, W = big.shape[:2]
    out = bpy.data.images.new(name, W, H, alpha=False); out.pixels.foreach_set(big.ravel())
    out.filepath_raw = os.path.join(OUT, name + '.jpg'); out.file_format = 'JPEG'
    bpy.context.scene.render.image_settings.quality = 95
    out.save(); bpy.data.images.remove(out)
    log[name] = [W, H, os.path.getsize(os.path.join(OUT, name + '.jpg'))]
result = log
