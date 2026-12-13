from pathlib import Path
import sys,os,time,subprocess as sp
import moderngl as gl
from PIL import Image
import numpy as np
from motion import pose,focal,ramp
os.chdir(Path(__file__).resolve().parent)
vs='#version 330\nvoid main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(2.*p-1.,0.,1.);}'
pre='#version 330\nuniform vec2 R; uniform float T;out vec4 resultPixel;\n'
main="""
uniform mat3 pose;
uniform vec3 eye;
uniform float lens;
uniform vec2 jitter;
uniform float gain;
uniform sampler2D ship;
uniform sampler2D reef;
void main(){
 vec2 u=gl_FragCoord.xy/R;
 vec2 uv=(gl_FragCoord.xy+jitter-.5*R)/R.y;
 vec4 plane=texture(ship,u);
 float t=T;
 vec3 c=plane.rgb;
 if(plane.a<.997){
   vec3 ray=normalize(pose*vec3(uv,-lens)).xzy;
   vec4 land=texture(reef,u);
   vec3 sky=air(ray);
   vec3 back=mix(sky,land.rgb,land.a*smoothstep(.017,.317,-ray.y)*.923);
   vec3 atm=vapor(eye,ray,back,t,uv);
   float l=pow(sat(dot(ray,sun)),16.);
   atm+=vec3(1.,.801,.543)*.041*l;
   c=mix(atm,c,plane.a);
 }
 c=clamp(c,vec3(.0),vec3(2.25));
 resultPixel=vec4(c*c,1.)*gain;
}
"""
def eye(t):
    f=max(0.,t-2.731)
    # Height and ground drift are time-compressed in the freefall montage.
    drop=ramp(f,.0,7.74)
    return (-.9-31.2*(min(4.26,t)-3.42)-.5*ramp(t,4.26,6.)+68*ramp(t,4.33,10.5),1642.-838.*drop-11.1*max(t-10.22,0),-188.+373.*ramp(f,0.,8.6)+18.*max(t-10.11,0))
def run(indices):
    test=bool(indices)
    w=980 if test else 1920
    h=round(w*.45)
    n=3 if test else 7
    size=(w,h)
    ctx=gl.create_standalone_context()
    a=np.random.default_rng(291).integers(0,256,(256,256),dtype=np.uint8)
    tex=ctx.texture((256,256),2,np.stack([a,np.roll(a,(-17,-37),axis=(0,1))],axis=-1).tobytes())
    path=Path('pre' if test else 'frames')
    ocean=ctx.texture(size,4);layer=ctx.texture(size,4);blank=bytes(4*w*h)
    p=ctx.program(vertex_shader=vs,fragment_shader=pre+'uniform sampler2D noiseTex;\n'+Path('weather.glsl').read_text()+main)
    for k,v in dict(R=size,noiseTex=0,lens=focal/16.2,gain=1/n,ship=1,reef=3).items():p[k].value=v
    v=ctx.vertex_array(p,[])
    acc=ctx.texture(size,4,dtype='f2');acc.repeat_x=acc.repeat_y=False
    mid=ctx.framebuffer([acc]);buf=ctx.simple_framebuffer(size)
    q=ctx.program(vertex_shader=vs,fragment_shader=pre+Path('print.glsl').read_text())
    q['plate'].value=2;q['R'].value=size
    vv=ctx.vertex_array(q,[])
    ctx.blend_func=gl.ONE,gl.ONE
    if not test:
        command=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x864','-r','24','-i','-','-vf','vflip,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-crf','15','-preset','fast','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart','cloud.mp4']
        writer=sp.Popen(command,stdin=sp.PIPE)
    for i in indices or range(1,289):
        t=(i-.5)/24
        ocean.use(3)
        if 93<=i<=245 or i>=259:
            fn=Path('framesIsland')/('%04d.png'%i)
            water=Image.open(fn).convert('RGBA').transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            if test:water=water.resize(size)
            ocean.write(water.tobytes())
        else:ocean.write(blank)
        layer.use(1)
        if i<=97 or i>=226:
            pic=Image.open(path/('%04d.png'%i)).convert('RGBA').transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            if test:pic=pic.resize(size)
            if i>=226:
                pic.putalpha(pic.getchannel('A').point(lambda x:int(x*ramp(i,226,234))))
            layer.write(pic.tobytes())
        else:layer.write(blank)
        tex.use(0);mid.use();mid.clear();ctx.enable(gl.BLEND)
        for k in range(n):
            u=(k+.5)/n-.5
            ti=t+u*.26/24
            p['jitter'].value=(u,((k*2)%n+.5)/n-.5)
            p['T'].value=ti/12
            p['pose'].write(pose(ti)[1].T.astype('f4').tobytes())
            p['eye'].value=eye(ti)
            v.render(vertices=3)
        ctx.disable(gl.BLEND);acc.use(2);acc.build_mipmaps(max_level=7)
        buf.use();q['T'].value=t/12
        vv.render(vertices=3)
        data=buf.read(components=3,alignment=1)
        if test:Image.frombytes('RGB',size,data).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save('check%d.jpg'%i,quality=96)
        else:
            writer.stdin.write(data)
            if i%24==0:print('Frame',i,flush=True)
    if not test:
        writer.stdin.close()
        if writer.wait():raise RuntimeError('encode')
if __name__=='__main__':run([int(x) for x in sys.argv[1:]])
