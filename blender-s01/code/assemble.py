"""Pull the 16 rendered shots from the Beast, cut them together, grade, burn captions/labels, mux the mix."""
import sys, os, subprocess
sys.path.insert(0, '/root/workspace/blender-shorts/tools'); import beast
SH = ['S%02d' % i for i in range(1, 17)]
only = [a for a in sys.argv[1:] if not a.startswith('--')] or SH
for s in only:
    if not os.path.exists(f'shots/{s}.mp4') or '--force' in sys.argv:
        ok = beast.pull(f'rtx5090/test/bl_s01/shots/{s}.mp4', f'shots/{s}.mp4'); print('pull', s, ok)
have = [s for s in SH if os.path.exists(f'shots/{s}.mp4')]
open('list.txt', 'w').write(''.join(f"file 'shots/{s}.mp4'\n" for s in have))
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', 'list.txt', '-c', 'copy', 'cut.mp4'], check=True)
vf = ("eq=contrast=1.06:saturation=1.10:gamma=0.98,"
      "vignette=angle=PI/5:mode=forward,"
            "ass=s01.ass:fontsdir=/usr/share/fonts/opentype/inter")
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', 'cut.mp4', '-i', 'mix.m4a', '-vf', vf, '-map', '0:v', '-map', '1:a',
                '-c:v', 'libx264', '-preset', 'slow', '-crf', '19', '-maxrate', '6500k', '-bufsize', '13000k', '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-movflags', '+faststart',
                '-c:a', 'copy', '-shortest', 'mig29_what_if.mp4'], check=True)
print(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration,size', '-of', 'csv=p=0', 'mig29_what_if.mp4'], capture_output=True, text=True).stdout)
