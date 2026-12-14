"""Story 4 16:9 test stills: push shots4.py, render 50 % stills in plain background Blender on the Beast (5090 only), pull + contact sheet.
  python3 tools/s04.py C01,C07:60,C11:40+120 [--nopush]"""
import sys, os, subprocess
sys.path.insert(0, os.path.dirname(__file__)); import beast
D = '/root/workspace/blender-shorts/s04-casino/blender'
OUT = '/tmp/claude-0/s/493367501543/scratchpad/s04L'
BL = r'E:\blender\blender-5.3.1-windows-x64\blender.exe'
DUR = dict(C01=132, C02=42, C03=75, C04=93, C05=87, C06=99, C07=99, C08=147, C09=174, C10=123, C11=171, C12=102,
           C13=141, C14=90, C15=192, C16=153)
def main():
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    if '--nopush' not in sys.argv: beast.push([(f'{D}/shots4.py', r'E:\blender\s04\shots4.py')], 's04code')
    jobs = []
    for s in a[0].split(','):
        sh, fr = (s.split(':') + [None])[:2]
        frames = fr.replace('+', ',') if fr else str(DUR[sh] // 2)
        jobs.append((sh, frames))
    ps = '\n'.join(f"& '{BL}' -b --factory-startup --python E:\\blender\\s04\\shots4.py -- {sh} still {fr} land 2>&1 | Select-String 'STILLS DONE|Error|Traceback|line [0-9]' | Out-String -Width 300"
                   for sh, fr in jobs)
    print(beast.run('s04still', ps, 1800))
    os.makedirs(OUT, exist_ok=True); got = []
    for sh, fr in jobs:
        for f in fr.split(','):
            n = f'{sh}_L_f{int(f):03d}.jpg'
            if beast.pull(f'rtx5090/test/bl_s04/{n}', f'{OUT}/{n}'): got.append(f'{OUT}/{n}')
    if got:
        sheet = f'{OUT}/sheet.jpg'
        subprocess.run(['ffmpeg', '-y', '-v', 'error'] + sum([['-i', g] for g in got], []) + ['-filter_complex',
                        ''.join(f'[{i}:v]scale=480:270[v{i}];' for i in range(len(got))) + ''.join(f'[v{i}]' for i in range(len(got))) +
                        f'xstack=inputs={len(got)}:layout=' + '|'.join(f'{(i % 4) * 480}_{(i // 4) * 270}' for i in range(len(got))) + ':fill=black'
                        if len(got) > 1 else '[0:v]scale=480:270', sheet])
        print('sheet', sheet, len(got), 'stills')
main()
