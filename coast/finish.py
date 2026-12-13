"""Perform optical finishing on all 216 native Cycles frames."""
import moderngl as gl
import numpy as np
from pathlib import Path
import sys,os,subprocess as sp
from PIL import Image
os.chdir(Path(__file__).resolve().parent)
vs="""#version 330
void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2); gl_Position=vec4(2.*p-1.,0.,1.);}
"""
prefix="""#version 330
uniform sampler2D plate,noiseTex;
uniform vec2 R;uniform float T;
out vec4 col;
"""
fs=prefix+Path('submerged.glsl').read_text(encoding='utf8')+"""
float hash(vec2 p){
 vec3 k=fract(vec3(p.xyx)*.1031);
 k+=dot(k,k.yzx+33.33);
 return fract((k.x+k.y)*k.z);
}
void main(){
 vec2 q=gl_FragCoord.xy/R;
 vec2 uv=(gl_FragCoord.xy-R*.5)/R.y;
 float dt=T-7.52;
 vec3 c=textureLod(plate,q,.0).rgb;
 c+=.173*(c-textureLod(plate,q,1.4).rgb)+.061*(c-textureLod(plate,q,3.2).rgb);
 c+=max(textureLod(plate,q,5.22).rgb-.663,vec3(.0))*.153;
 if(dt>0.){
   vec3 scat=below(uv,dt);
   float wake=exp(-dt*3.59);
   c=mix(c*vec3(.729,.762,.824),scat,.405+.412*wake);
   c+=scat*.144;
 }else{
   float mist=smoothstep(6.26,7.47,T);
   vec2 p=uv*12.+T*1.01;
   c+=vec3(.69,.79,.99)*.077*mist*fb(p-vec2(0.,2.32*T));
 }
 c=mix(c,vec3(.807,.907,1.036),exp(-sq(dt*20.35)));
 c=mix(vec3(dot(c,vec3(.24,.68,.08))),c,1.06);
 vec2 w=(q-.5)*2.;
 c=c*(1.059-.033*dot(w,w)-.024*sq(dot(w,w)))-.017;
 c+=.011*(hash(gl_FragCoord.xy+T*3.77)+hash(gl_FragCoord.yx+T*86.)-1.);
 col=vec4(c,1.);
}
"""
def go(test):
    ctx=gl.create_standalone_context()
    size=1920,864
    p=ctx.program(vertex_shader=vs,fragment_shader=fs)
    p['R'].value=size;p['plate'].value=1;p['noiseTex'].value=0
    v=ctx.vertex_array(p,[])
    a=np.random.default_rng(291).integers(0,256,(256,256),dtype=np.uint8)
    noise=ctx.texture((256,256),2,np.stack([a,np.roll(a,(-17,-37),axis=(0,1))],axis=-1).tobytes())
    plate=ctx.texture(size,3)
    plate.repeat_x=False;plate.repeat_y=False
    buf=ctx.simple_framebuffer(size)
    if not test:
        enc=sp.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-s','1920x864','-pix_fmt','rgb24','-r','24','-i','-','-vf','vflip,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-crf','15','-preset','fast','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart','dive.mp4'],stdin=sp.PIPE)
    for i in test or range(1,217):
        img=Image.open('surface/%04d.png'%i).convert('RGB')
        plate.use(1);plate.write(img.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes());plate.build_mipmaps(max_level=6)
        noise.use(0);plate.use(1)
        p['T'].value=(i-.5)/24
        buf.use();v.render(vertices=3)
        rgb=buf.read(components=3,alignment=1)
        if test:Image.frombytes('RGB',size,rgb).transpose(Image.Transpose.FLIP_TOP_BOTTOM).resize((900,405)).save('cut%03d.jpg'%i,quality=94)
        else:enc.stdin.write(rgb)
    if not test:
        enc.stdin.close()
        assert not enc.wait()
if __name__=='__main__':go([int(i) for i in sys.argv[1:]])
