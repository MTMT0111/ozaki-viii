"""Edit decision list, chapter mux and an independent 12 s music/foley arrangement."""
import os,sys,subprocess as sp,json
from pathlib import Path
import numpy as np
from scipy.io.wavfile import write
names='river/river air/cloud abyss/cenote sea/barrel flight/flight ski/ski mountain/summit coast/dive'.split()
seconds=[6,12,9,6,6,6,8,9]
fps=24
root=Path(sys.argv[1] if len(sys.argv)>1 else 'release').resolve()
reels=root/'Chapters'
reels.mkdir(exist_ok=True,parents=True)
title='OZAKI VIII'
labels=['Whitewater','Freefall','The Sinkhole','The Barrel','Wingsuit','The Couloir','Knife Edge','The Plunge']
master=root/'OZAKI-VIII-Film.mp4'
teaser=root/'OZAKI-VIII-12s.mp4'
credit=('Digitally sculpted relief derived from Mapzen Terrain Tiles on AWS. '
        'Norway terrain data © Kartverket. European relief from EU-funded Copernicus EU-DEM. '
        'SRTM and GMTED2010 courtesy of the US Geological Survey. ETOPO1 courtesy of NOAA. '
        'https://github.com/tilezen/joerd/blob/master/docs/attribution.md')
starts=np.cumsum([0]+seconds[:-1]).tolist()
# (shot number, in frame, length) at 24 fps
cuts=[(0,58,36),(1,62,19),(1,242,17),(2,28,13),(2,91,23),(3,57,36),(4,74,36),(5,33,36),
      (6,29,13),(6,135,23),(7,62,10),(7,169,26)]
def ff(*arg):
    sp.run(['ffmpeg','-loglevel','error','-y',*arg],check=True)
def metadata(caption):
    return ['-metadata','title='+caption,'-metadata','album='+title,'-metadata','comment='+credit,
            '-c:a','aac','-b:a','256k','-ar','48000','-movflags','+faststart']
def short_score():
    import score as s
    s.compose()
    score=s.music*1.184+.215*s.bp(s.music,301,3500)+s.drums+.75*s.space()
    s.soundstage()
    y=score[33*s.sr:45*s.sr].copy()
    sync=np.zeros_like(y)
    start=0
    for i,inpoint,count in cuts:
        idx=starts[i]*s.sr+inpoint*2000
        n=count*2000
        e=s.env(s.timeline(count/24),.018,.061)[:n,None]
        sync[start:start+n]=s.foley[idx:idx+n]*e
        start+=n
    t=s.timeline(12)
    below=s.smooth((t-11.426)/.041)[:,None]
    y=y*(1.-below*.78)+.928*sync
    y=y*(1.-below)+below*s.bp(y,0,1190,3)
    y=s.bp(y,25,0,3)*s.env(t,.016,.173)[:,None]
    y*=10**((-14.8-s.loudness(y))/20)
    y=.873*np.tanh(y/.873)
    write('twelve.wav',s.sr,np.rint(y*32767).astype('<i2'))
def build():
    spans=[';FFMETADATA1']
    queue=[]
    for i,(name,j,l) in enumerate(zip(names,starts,seconds)):
        label=f'{i+1:02d} {labels[i]}'
        path=reels/(label+'.mp4')
        queue.append("file '"+name+".mp4'")
        spans+=['[CHAPTER]','TIMEBASE=1/1000',f'START={j*1000}',f'END={(j+l)*1000}','title='+label]
        ff('-i',name+'.mp4','-ss',str(j),'-t',str(l),'-i','score.wav','-map','0:v:0','-map','1:a:0',
           '-af',f'afade=t=in:d=0.021,afade=t=out:st={l-.103}:d=0.103',
           '-c:v','copy',*metadata(title+' / '+label),str(path))
    Path('queue.txt').write_text('\n'.join(queue)+'\n',encoding='utf8')
    Path('chapters.txt').write_text('\n'.join(spans)+'\n',encoding='utf8')
    ff('-f','concat','-safe','0','-i','queue.txt','-i','score.wav','-f','ffmetadata','-i','chapters.txt',
       '-map','0:v:0','-map','1:a:0','-map_chapters','2','-c:v','copy',*metadata(title+' / First Person'),str(master))
    short_score()
    filters=[]
    for k,(i,j,n) in enumerate(cuts):
        a=starts[i]*fps+j
        filters.append(f'[0:v]trim=start_frame={a}:end_frame={a+n},setpts=PTS-STARTPTS[t{k}]')
    filters.append(''.join(f'[t{k}]' for k in range(len(cuts)))+f'concat=n={len(cuts)}:v=1:a=0[v]')
    ff('-i',str(master),'-i','twelve.wav','-filter_complex',';'.join(filters),'-map','[v]','-map','1:a:0',
       '-map_chapters','-1','-c:v','libx264','-pix_fmt','yuv420p','-crf','17','-preset','fast','-color_primaries','bt709',
       '-color_trc','bt709','-colorspace','bt709',*metadata(title+' / 12 seconds'),str(teaser))
def check():
    for path,duration in [(master,sum(seconds)),(teaser,12),*zip(sorted(reels.glob('*.mp4')),seconds)]:
        info=json.loads(sp.check_output(['ffprobe','-loglevel','error','-of','json','-show_format','-show_streams','-show_chapters',str(path)],encoding='utf8'))
        v,a=info['streams'][:2]
        print(path.name,v['nb_frames'],v['r_frame_rate'],v['width'],v['height'],v['duration'],a['duration'],len(info['chapters']),flush=True)
        assert v['width']==1920 and v['height']==864 and int(v['nb_frames'])==duration*24
        assert abs(float(v['duration'])-duration)<.005 and abs(float(a['duration'])-duration)<.025
        assert v['codec_name']=='h264' and a['codec_name']=='aac' and a['channels']==2
        if path==master:assert len(info['chapters'])==8
if __name__=='__main__':
    build()
    check()
