"""Print an index of unaltered film frames with production and chapter information."""
from edit import root,master,starts,labels
from PIL import Image,ImageDraw,ImageFont
import os,subprocess as sp
from pathlib import Path
def still(t):
    out=sp.check_output(['ffmpeg','-loglevel','error','-ss',str(t),'-i',str(master),'-frames:v','1','-vf','scale=900:405:flags=lanczos:in_color_matrix=bt709','-pix_fmt','rgb24','-f','rawvideo','-'])
    return Image.frombytes('RGB',(900,405),out)
def ft(name,size):
    path=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'/(name+'.ttf')
    return ImageFont.truetype(str(path) if path.exists() else 'DejaVuSans.ttf',size)
def gallery():
    canvas=Image.new('RGB',(1920,2080),'#0e1114')
    g=ImageDraw.Draw(canvas)
    chalk='#f1f1ed';silver='#a4afb3';red='#f47046'
    def label(x,y,t,s,c=chalk,f='consola',a='ls'):
        g.text((x,y),t,fill=c,font=ft(f,s),anchor=a)
    for j in range(8):
        x=52+j*11;y=103
        h=34+min(j,7-j)*11
        g.polygon([(x,y),(x+5,y),(x+12,y-h),(x+7,y-h)],fill=red)
    label(175,104,'OZAKI  VIII',76, chalk,'arialbd')
    label(1868,69,'A   F I R S T - P E R S O N   A N T H O L O G Y',22,chalk,'consola','rs')
    label(1868,105,'62 SEC    /    24 FPS    /    STEREO',20,silver,'consola','rs')
    g.line((52,141,1868,141),'#353c40',2)
    times=(.72,.42,2.81,3.26,3.8,1.47,6.54,3.24)
    for i,(t,name) in enumerate(zip(times,labels)):
        x=52+(i%2)*916;y=172+(i//2)*476
        img=still(t+starts[i])
        canvas.paste(img,(x,y))
        label(x,y+442,f'{i+1:02}',22,red,'consolab')
        label(x+51,y+442,name.upper(),24,chalk,'arialbd')
        label(x+899,y+442,'00:'+str(starts[i]).zfill(2),21,silver,'consola','rs')
    canvas.save(root/'OZAKI-VIII-Contact.jpg',quality=95,subsampling=0)
if __name__=='__main__':gallery()
