"""Build the eight reels, sound mix and both cuts. Run python build.py --help."""
from pathlib import Path
import argparse, subprocess as sp, sys

ROOT = Path(__file__).resolve().parent
STEPS = ('river', 'air', 'abyss', 'sea', 'flight', 'ski', 'mountain', 'coast', 'sound', 'edit')

def execute(step, dry=False):
    cwd = ROOT / step if step in STEPS[:8] else ROOT
    def run(*args):
        cmd = [str(x) for x in args]
        print(f'[{cwd.name}]', sp.list2cmdline(cmd), flush=True)
        if not dry:
            sp.run(cmd, cwd=cwd, check=True)
    def py(*args):
        run(sys.executable, *args)
    def blender(script, *args):
        run('blender','-b','--factory-startup','--python-exit-code',2,'-P',script,'--',*args)
    def encode(dest, fx):
        run('ffmpeg','-v','error','-y','-framerate',24,'-start_number',1,'-i','frames/%04d.png',
            '-vf',fx,'-pix_fmt','yuv420p','-c:v','libx264','-crf',15,'-preset','fast',
            '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-movflags','+faststart',dest)
    if step in ('ski', 'mountain'):
        if not (cwd/('ski.npy' if step=='ski' else 'summit.npy')).is_file():
            py('relief.py')
    if step == 'river':
        blender('rapids.py','--width',1920,'--spp',14,'--save','--all','--dest','frames')
        py('spray.py')
    elif step == 'air':
        blender('exit.py')
        blender('reef.py')
        py('comp.py')
    elif step == 'abyss':
        blender('abyss.py','--width',1920,'--spp',12,'--save','--all','--dest','frames')
        encode('cenote.mp4', 'scale=out_color_matrix=bt709:out_range=tv,eq=contrast=1.054:saturation=1.13:brightness=-0.009,unsharp=5:5:0.23:3:3:0.0,format=yuv420p')
    elif step == 'sea':
        blender('barrel.py')
        py('finish.py','-a',5)
    elif step == 'flight':
        blender('copper.py','-w',1920,'-a',10,'--render')
        encode('flight.mp4','scale=1920:864:flags=lanczos+accurate_rnd:out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=color_trc=bt709:colorspace=bt709:color_primaries=bt709')
    elif step == 'ski':
        blender('shoot.py','--save','--width',1920,'--spp',18,'--out','final','--frames',*range(1,145))
        blender('motion.py')
        py('spindrift.py')
    elif step == 'mountain':
        blender('summit.py','--full')
        py('finish.py')
    elif step == 'coast':
        blender('cliff.py','--full')
        blender('beneath.py','--full')
        py('finish.py')
    elif step == 'sound':
        py('score.py')
    elif step == 'edit':
        py('edit.py')
        py('gallery.py')
        py('verify.py')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('steps', nargs='*', metavar='STEP', help='Default is the full film. Steps in order: ' + ', '.join(STEPS))
    parser.add_argument('--dry-run', action='store_true', help='Print commands without running them')
    args = parser.parse_args()
    for step in args.steps:
        if step not in STEPS:
            parser.error(f'Unknown step {step}')
    for step in args.steps or STEPS:
        execute(step, args.dry_run)
