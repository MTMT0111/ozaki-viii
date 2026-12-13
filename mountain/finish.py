"""Finish the lens response on the 192 original Cycles plates."""
import os
import subprocess as sp
import sys
from pathlib import Path

import moderngl as gl
import numpy as np
from PIL import Image

os.chdir(Path(__file__).resolve().parent)
vs="""#version 330
void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(2.*p-1.,0.,1.);}
"""
fs="""#version 330
uniform sampler2D plate,noiseTex;
uniform vec2 R;
uniform float T;
out vec4 col;
float sq(float q){return q*q;}
float hash(vec2 p){
    vec3 k=fract(vec3(p.xyx)*.1031);
    k+=dot(k,k.yzx+33.33);
    return fract((k.x+k.y)*k.z);
}
float field(vec2 xy){
    vec2 n=floor(xy),a=fract(xy);
    a=a*a*(3.-2.*a);
    return textureLod(noiseTex,(n+a+.5)/256.,0.).r;
}
float diffuseFog(vec2 p){
    p+=vec2(.71,-.29)*field(p*1.8+T*.537);
    return .52*field(p)+.24*field(2.*p)+.145*field(4.8*p)+.095*field(11.37*p);
}
void main(){
    vec2 q=gl_FragCoord.xy/R;
    vec2 uv=(gl_FragCoord.xy-R*.5)/R.y;
    vec3 c=textureLod(plate,q,.0).rgb;
    vec3 glow=max(textureLod(plate,q,5.4).rgb-.724,vec3(.0));
    c+=.204*(c-textureLod(plate,q,1.41).rgb)+.078*(c-textureLod(plate,q,3.26).rgb);
    c+=glow*.197;
    // Diffusion from powder crossing the lens, with gusts matching the snow meshes.
    float yaw=2.92*smoothstep(3.1,6.94,T);
    vec2 p=uv*vec2(2.6,6.4)+vec2(6.4*T-12.65*max(T-5.28,.0),1.276*T);
    float mist=smoothstep(.343,.859,diffuseFog(p));
    float puff=exp(-sq((T-1.4)*2.82))+.82*exp(-sq((T-3.28)*2.21))+.82*exp(-sq((T-6.27)*1.94));
    c=mix(c,vec3(.852,.932,1.),mist*(.032+.182*puff)*abs(cos(yaw)));
    c=mix(vec3(dot(c,vec3(.24,.68,.08))),c,1.059);
    vec2 w=(q-.5)*2.;
    c=c*(1.062-.042*dot(w,w)-.021*sq(dot(w,w)))-.019;
    c+=.0147*(hash(gl_FragCoord.xy+T*3.77)+hash(gl_FragCoord.yx+T*86.)-1.);
    col=vec4(c,1.);
}
"""
def go(test):
    ctx=gl.create_standalone_context()
    size=1920,864
    p=ctx.program(vertex_shader=vs,fragment_shader=fs)
    p['R'].value=size
    p['plate'].value=1
    p['noiseTex'].value=0
    v=ctx.vertex_array(p,[])
    a=np.random.default_rng(291).integers(0,256,(256,256),dtype=np.uint8)
    noise=ctx.texture((256,256),1,a.tobytes())
    plate=ctx.texture(size,3)
    plate.repeat_x=False
    plate.repeat_y=False
    buf=ctx.simple_framebuffer(size)
    if not test:
        enc=sp.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-s','1920x864','-pix_fmt','rgb24','-r','24','-i','-',
                      '-vf','vflip,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-crf','15','-preset','fast',
                      '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart','summit.mp4'],stdin=sp.PIPE)
    for i in test or range(1,193):
        img=Image.open('frames/%04d.png'%i).convert('RGB')
        plate.use(1)
        plate.write(img.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes())
        plate.build_mipmaps(max_level=6)
        noise.use(0)
        plate.use(1)
        p['T'].value=(i-.5)/24
        buf.use()
        v.render(vertices=3)
        rgb=buf.read(components=3,alignment=1)
        if test:
            thumb=Image.frombytes('RGB',size,rgb).transpose(Image.Transpose.FLIP_TOP_BOTTOM).resize((1000,450))
            thumb.save('cut%03d.jpg'%i,quality=95)
        else:
            enc.stdin.write(rgb)
    if not test:
        enc.stdin.close()
        assert not enc.wait()

if __name__=='__main__':go([int(i) for i in sys.argv[1:]])
