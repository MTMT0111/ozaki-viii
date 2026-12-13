"""Check metadata, decode all video and audio, spot blank frames and silent mixes."""
import json, subprocess as sp
from pathlib import Path
import numpy as np
from edit import check, master, teaser, reels, starts, labels, seconds

def ff(path, *args):
    return sp.check_output(['ffmpeg','-v','error','-xerror','-i',str(path),*args,'-'])

if __name__ == '__main__':
    check()
    manifest = json.loads(sp.check_output(['ffprobe','-v','error','-show_chapters','-of','json',str(master)]))
    for i, chapter in enumerate(manifest['chapters']):
        assert chapter['tags']['title']==f'{i+1:02d} {labels[i]}'
        assert abs(float(chapter['start_time'])-starts[i])<.001
        assert abs(float(chapter['end_time'])-starts[i]-seconds[i])<.001
    for path, length in [(master,sum(seconds)),(teaser,12),*zip(sorted(reels.glob('*.mp4')),seconds)]:
        rgb=ff(path,'-map','0:v','-vf','scale=120:54','-fps_mode','passthrough','-pix_fmt','gray','-f','rawvideo')
        x=np.frombuffer(rgb,'u1').reshape(-1,54,120)
        assert len(x)==length*24
        avg=x.mean((1,2))
        assert 1<avg.min() and avg.max()<254
        samples=ff(path,'-map','0:a','-ar','48000','-ac','2','-f','f32le')
        a=np.frombuffer(samples,'<f4').reshape(-1,2)
        assert np.isfinite(a).all() and abs(len(a)-length*48000)<1024
        assert np.min(np.std(a,axis=0))>0.002
        print(f'OK {path.name}  Y {avg.min():.1f}..{avg.max():.1f}  audio peak {20*np.log10(abs(a).max()):.1f} dBFS', flush=True)
