"""Pull the 15 rendered shots from the Beast, cut them together, grade, burn captions/labels, mux the mix."""
import sys, os, subprocess
sys.path.insert(0, '/root/workspace/blender-shorts/tools'); import beast
SH = ['C%02d' % i for i in range(1, 17)]
LAND = '--land' in sys.argv            # 16:9 cut: shots16/ -> casino_what_if_16x9.mp4
SD, GD, CUT, ASS, OUT, RD = (('shots16', 'graded16', 'cut16.mp4', 's04_16x9.ass', 'casino_what_if_16x9.mp4', 'shots16') if LAND else
                             ('shots', 'graded', 'cut.mp4', 's04.ass', 'casino_what_if.mp4', 'shots'))
os.makedirs(SD, exist_ok=True)
only = [a for a in sys.argv[1:] if not a.startswith('--')] or SH
for s in only:
    if not os.path.exists(f'{SD}/{s}.mp4') or '--force' in sys.argv:
        ok = beast.pull(f'rtx5090/test/bl_s04/{RD}/{s}.mp4', f'{SD}/{s}.mp4'); print('pull', s, ok)
have = [s for s in SH if os.path.exists(f'{SD}/{s}.mp4')]
SEPIA = "colorchannelmixer=.393:.769:.189:0:.349:.686:.168:0:.272:.534:.131,eq=contrast=1.05:brightness=0.01,noise=alls=10:allf=t"
BW = "hue=s=0,eq=contrast=1.18:gamma=0.95,noise=alls=14:allf=t,eq=brightness='0.012*sin(31*t)'"
BLOOM = "format=gbrp,split[a][b];[b]lutrgb=r='if(gt(val,200),(val-200)*4,0)':g='if(gt(val,200),(val-200)*4,0)':b='if(gt(val,200),(val-200)*4,0)',gblur=sigma=26[g];[a][g]blend=all_mode=screen:all_opacity=0.7,format=yuv420p"
GRADE = {'C13': SEPIA, 'C14': SEPIA, 'C09': BLOOM, 'C16': BLOOM, 'C01': BLOOM}
os.makedirs(GD, exist_ok=True)
for s in have:
    g = GRADE.get(s)
    if g:
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', f'{SD}/{s}.mp4', '-vf', g, '-c:v', 'libx264', '-crf', '14', '-preset', 'fast', '-pix_fmt', 'yuv420p', f'{GD}/{s}.mp4'], check=True)
    else:
        subprocess.run(['cp', f'{SD}/{s}.mp4', f'{GD}/{s}.mp4'], check=True)
open('list16.txt' if LAND else 'list.txt', 'w').write(''.join(f"file '{GD}/{s}.mp4'\n" for s in have))
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', 'list16.txt' if LAND else 'list.txt', '-c:v', 'libx264', '-crf', '12', '-preset', 'fast', '-pix_fmt', 'yuv420p', CUT], check=True)
vf = ("eq=contrast=1.04:saturation=1.06:gamma=0.98,"
      "vignette=angle=PI/5:mode=forward,"
            "ass=" + ASS + ":fontsdir=/usr/share/fonts/opentype/inter")
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', CUT, '-i', 'mix.m4a', '-vf', vf, '-map', '0:v', '-map', '1:a',
                '-c:v', 'libx264', '-preset', 'slow', '-crf', '19', '-maxrate', '5200k', '-bufsize', '10400k', '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-movflags', '+faststart',
                '-c:a', 'copy', '-t', '64', OUT], check=True)
print(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration,size', '-of', 'csv=p=0', OUT], capture_output=True, text=True).stdout)
