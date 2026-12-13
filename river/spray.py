"""Ballistic droplets from standing waves and landing, projected through the baked camera."""
from pathlib import Path
import sys,os,subprocess as sp
import numpy as np
import moderngl as gl
from PIL import Image
os.chdir(Path(__file__).resolve().parent)
w,h=1920,864
poses=np.load('rig.npy')
rng=np.random.default_rng(511)
random=rng.uniform
def produce():
    rows=[]
    for i in range(1,145):
        t=(i-.5)/24
        crest=.67*np.exp(-((t-1.054)/.177)**2)+1.25*np.exp(-((t-3.665)/.157)**2)+.59*np.exp(-((t-5.33)/.144)**2)
        active=1.-np.exp(-((t-3.04)/.452)**4)
        power=active*(.082+.066*np.sin(i*.226)**2+crest)
        c=poses[i,:3,3]
        direction=(poses[i,:3,3]-poses[i-1,:3,3])*24
        vec=direction*.015
        for side in [-1,1]:
            count=int(13+power*1855)
            age=rng.uniform(0.,1.,count)
            a=random(-1.,1.,count)
            b=random(-1.,1.,count)
            x=side*(.692+random(-.55,.49,count))
            y=.947+random(-.245,1.05,count)
            z=-1.14+.13*np.cos(6.9*x+1.18*i)+random(-.14,.16,count)
            # Dense fingers scatter into beads and mist across the ray cone.
            q=np.column_stack((x,y,z))
            pos=q+c+direction*(np.array([0.,0.,0.])-age[:,None]/24.)
            xv=-x*(.1+1.17*crest)+random(-2.83,2.53,count)
            yv=direction[1]*(.4+.42*a)
            zv=(.421+.46*power)*random(2.165,10.16,count)+direction[2]*.141
            vel=np.column_stack((xv,yv,zv))
            radius=random(.00085,.00353,count)
            mist=rng.random(count)<.142
            opacity=random(.276,1.57,count)
            radius[mist]=random(.015,.083,mist.sum())
            opacity[mist]=random(.007,.048,mist.sum())
            rows.append(np.column_stack(((i-age)/24,pos,vel,radius,opacity)))
    a=np.concatenate(rows)
    return a[np.argsort(a[:,0])]
cloud=produce()
def project(p,c):
    q=(p-c[:3,3])@c[:3,:3]
    depth=np.maximum(.1,-q[:,2:])
    return q[:,:2]/depth*(w*12.2/36),depth
def drops(i):
    t=i/24
    ix=np.searchsorted(cloud[:,0],t-.311)
    end=np.searchsorted(cloud[:,0],t)
    b=cloud[ix:end]
    age=t-b[:,0:1]
    visible=(age>0)&(age<.27)
    r=b[:,7:8]
    speed=b[:,4:7]
    p=b[:,1:4]+age*speed/(1+.94*age)
    p[:,2]-=4.905*age[:,0]**2
    view=poses[i]
    center,depth=project(p,view)
    width=(r+.00014)*w*12.2/(36*depth)
    delta=.158/24.
    p0=p-delta*(speed/(1+.94*age)**2-np.c_[age*0,age*0,9.81*age])
    start,_=project(p0,view*(1-.158)+poses[i-1]*.158)
    trail=center-start
    visible&=(np.abs(center[:,0:1])<w*.585)&(np.abs(center[:,1:2])<h*.67)&(depth>.36)
    opacity=b[:,8:9]*np.exp(-age*1.69)*np.minimum(1.,age*113.)
    opacity*=np.clip((.263-age)*15,0,1)
    opacity*=np.minimum(1.,width*2.4/(np.linalg.norm(trail,axis=1)[:,None]+.7))**.695
    arr=np.column_stack([center,trail,width,opacity])[visible[:,0]]
    return arr.astype('f4')
vert="""#version 330
in vec2 pos,velocity;in float radius,alpha;
out vec2 q;out float amt;
void main(){
 vec2 uv=vec2((gl_VertexID&1)*2-1,(gl_VertexID/2)*2-1);
 vec2 x=normalize(velocity+vec2(.0001));
 vec2 y=vec2(-x.y,x.x);
 vec2 pt=pos+x*(2.4*radius+length(velocity)*.46)*uv.x+y*(2.4*radius+.56)*uv.y;
 gl_Position=vec4(pt/vec2(960.,432.),0.,1.);
 q=uv;amt=alpha;
}
"""
frag="""#version 330
in vec2 q;in float amt;out vec4 color;
void main(){color=vec4(amt*exp(-dot(q,q)*3.2));}
"""
vs="""#version 330
void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(2.*p-1.,0.,1.);}
"""
finish="""#version 330
uniform sampler2D plate;
uniform sampler2D particles;
uniform float tick;
out vec4 pixel;
float hash(vec2 x){vec3 p=fract(vec3(x.xyx)*.1031);p+=dot(p,p.yzx+33.33);return fract((p.x+p.y)*p.z);}
void main(){
 vec2 uv=gl_FragCoord.xy/vec2(1920.,864.);
 vec2 o=(uv-.5)*2.;
 float r=dot(o,o);
 vec3 c=textureLod(plate,uv,0.).rgb;
 vec3 a=textureLod(plate,uv,1.32).rgb;
 vec3 d=textureLod(plate,uv,3.2).rgb;
 vec3 l=textureLod(plate,uv,5.8).rgb;
 c+=(c-a)*.26+(c-d)*.052;
 c+=max(vec3(0.),l-.694)*.134+max(vec3(0.),d-.833)*.091;
 c=mix(vec3(dot(c,vec3(.23,.671,.099))),c,1.018);
 vec3 spray=mix(vec3(.671,.795,.832),vec3(.987,1.03,1.04),smoothstep(.03,.76,d.r));
 float density=texture(particles,uv).r;
 c=mix(c,spray,1.-exp(-1.7*density));
 c=c*(1.061-.047*r-.028*r*r)-.023;
 float grain=hash(gl_FragCoord.xy+tick*.92)+hash(gl_FragCoord.yx+tick*2.93)-1.;
 c+=vec3(.009,.011,.018)*exp(-c*6.)+grain*.018;
 pixel=vec4(c,1.);
}
"""
def go(frames,full):
    ctx=gl.create_standalone_context()
    size=w,h
    b=ctx.buffer(reserve=10_000_000)
    p=ctx.program(vertex_shader=vert,fragment_shader=frag)
    v=ctx.vertex_array(p,[(b,'2f 2f 1f 1f /i','pos','velocity','radius','alpha')])
    f=ctx.program(vertex_shader=vs,fragment_shader=finish)
    f['plate'].value=0;f['particles'].value=1
    q=ctx.vertex_array(f,[])
    mist=ctx.texture(size,1,dtype='f2');layer=ctx.framebuffer([mist]);mist.repeat_x=mist.repeat_y=False
    base=ctx.texture(size,3);base.repeat_x=base.repeat_y=False
    output=ctx.simple_framebuffer(size)
    if full:
        enc=sp.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-s','1920x864','-pix_fmt','rgb24','-r','24','-i','-','-vf','vflip,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-crf','14','-preset','fast','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart','river.mp4'],stdin=sp.PIPE)
    for i in frames:
        input_im=Image.open('frames/%04d.png'%i).convert('RGB')
        base.use(0);base.write(input_im.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes());base.build_mipmaps(max_level=7)
        a=drops(i)
        layer.use();layer.clear()
        if len(a):
            b.write(a.tobytes())
            ctx.enable(gl.BLEND);ctx.blend_func=gl.ONE,gl.ONE
            v.render(gl.TRIANGLE_STRIP,vertices=4,instances=len(a))
        ctx.disable(gl.BLEND)
        base.use(0);mist.use(1);output.use()
        f['tick'].value=i
        q.render(vertices=3)
        data=output.read(components=3,alignment=1)
        if full:enc.stdin.write(data)
        else:Image.frombytes('RGB',size,data).transpose(Image.Transpose.FLIP_TOP_BOTTOM).resize((1080,486)).save('finish%d.jpg'%i,quality=96)
    if full:
        enc.stdin.close()
        if enc.wait():raise RuntimeError('encode failed')
if __name__=='__main__':
    go([int(i) for i in sys.argv[1:]] if len(sys.argv)>1 else range(1,145),len(sys.argv)==1)
