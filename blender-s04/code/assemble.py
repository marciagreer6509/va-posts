"""Pull the 15 rendered shots from the Beast, cut them together, grade, burn captions/labels, mux the mix."""
import sys, os, subprocess
sys.path.insert(0, '/root/workspace/blender-shorts/tools'); import beast
SH = ['C%02d' % i for i in range(1, 17)]
os.makedirs('shots', exist_ok=True)
only = [a for a in sys.argv[1:] if not a.startswith('--')] or SH
for s in only:
    if not os.path.exists(f'shots/{s}.mp4') or '--force' in sys.argv:
        ok = beast.pull(f'rtx5090/test/bl_s04/shots/{s}.mp4', f'shots/{s}.mp4'); print('pull', s, ok)
have = [s for s in SH if os.path.exists(f'shots/{s}.mp4')]
SEPIA = "colorchannelmixer=.393:.769:.189:0:.349:.686:.168:0:.272:.534:.131,eq=contrast=1.05:brightness=0.01,noise=alls=10:allf=t"
BW = "hue=s=0,eq=contrast=1.18:gamma=0.95,noise=alls=14:allf=t,eq=brightness='0.012*sin(31*t)'"
BLOOM = "format=gbrp,split[a][b];[b]lutrgb=r='if(gt(val,200),(val-200)*4,0)':g='if(gt(val,200),(val-200)*4,0)':b='if(gt(val,200),(val-200)*4,0)',gblur=sigma=26[g];[a][g]blend=all_mode=screen:all_opacity=0.7,format=yuv420p"
GRADE = {'C13': SEPIA, 'C14': SEPIA, 'C09': BLOOM, 'C16': BLOOM, 'C01': BLOOM}
os.makedirs('graded', exist_ok=True)
for s in have:
    g = GRADE.get(s)
    if g:
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', f'shots/{s}.mp4', '-vf', g, '-c:v', 'libx264', '-crf', '14', '-preset', 'fast', '-pix_fmt', 'yuv420p', f'graded/{s}.mp4'], check=True)
    else:
        subprocess.run(['cp', f'shots/{s}.mp4', f'graded/{s}.mp4'], check=True)
open('list.txt', 'w').write(''.join(f"file 'graded/{s}.mp4'\n" for s in have))
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', 'list.txt', '-c:v', 'libx264', '-crf', '12', '-preset', 'fast', '-pix_fmt', 'yuv420p', 'cut.mp4'], check=True)
vf = ("eq=contrast=1.04:saturation=1.06:gamma=0.98,"
      "vignette=angle=PI/5:mode=forward,"
            "ass=s04.ass:fontsdir=/usr/share/fonts/opentype/inter")
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', 'cut.mp4', '-i', 'mix.m4a', '-vf', vf, '-map', '0:v', '-map', '1:a',
                '-c:v', 'libx264', '-preset', 'slow', '-crf', '19', '-maxrate', '5200k', '-bufsize', '10400k', '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-movflags', '+faststart',
                '-c:a', 'copy', '-t', '64', 'casino_what_if.mp4'], check=True)
print(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration,size', '-of', 'csv=p=0', 'casino_what_if.mp4'], capture_output=True, text=True).stdout)
