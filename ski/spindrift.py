"""World-space ballistic spindrift from the moving ski edges, then optical finish."""
from pathlib import Path
import sys,os,subprocess as sp
import numpy as np
import moderngl as gl
from PIL import Image
os.chdir(Path(__file__).resolve().parent)
w,h=1920,864
poses=np.load('poses.npy')
gap=np.loadtxt('fit.csv',delimiter=',')[:,2].reshape(-1,2)
def produce():
    rng=np.random.default_rng(539)
    cloud=[]
    for i in range(1,145):
        t=(i-.5)/24
        for j,d in enumerate([-1,1]):
            if gap[i-1,j]>.029:continue
            touch=np.exp(-((i-43.05)*.363)**2)
            cut=np.exp(-((t-2.28)/.19)**2)+np.exp(-((t-5.11)/.205)**2) if j==1 else np.exp(-((t-3.73)/.205)**2)
            force=.114+.98*cut+.91*touch
            count=int((212+1864*force)*np.clip(.14+t*.83,0,1))
            # Small glints and broader, optically thin clouds follow the same particles.
            age=rng.uniform(0,1,count)
            source=poses[i,j+1];prev=poses[i-1,j+1]
            tip=rng.uniform(.366,.83,count)
            emit=np.stack([d*(.064+rng.uniform(0.,.028,count)),tip,rng.uniform(.005,.037,count),np.ones(count)],1)
            pos=emit@source[:3].T
            vel=(pos-emit@prev[:3].T)*24
            pos-=vel*(age[:,None]/24)
            vel*=rng.uniform(.32,.96,(count,1))
            speed=(.38+.62*force)*rng.uniform(.57,1.1,count)
            p=rng.uniform(.14,1.24,count)
            vel+=speed[:,None]*(source[:3,0]*(d*rng.uniform(1.1,6.3,(count,1)))+source[:3,2]*rng.uniform(.46,6.2,(count,1)))
            radius=rng.uniform(.00046,.00259,count)
            mist=rng.random(count)<.103
            opacity=rng.uniform(.34,1.33,count)
            radius[mist]=rng.uniform(.011,.063,mist.sum())
            opacity[mist]=rng.uniform(.003,.026,mist.sum())
            cloud.append(np.column_stack(((i-age)/24,pos,vel,radius,opacity)))
    return np.concatenate(cloud)
cloud=produce()
def project(p,c):
    q=(p-c[:3,3])@c[:3,:3]
    depth=np.maximum(.1,-q[:,2:])
    return q[:,:2]/depth*(w*11.41/36),depth
def flakes(i):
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
    view=poses[i,0]
    center,depth=project(p,view)
    width=(r+.00014)*w*11.41/(36*depth)
    delta=.157/24.
    p0=p-delta*(speed/(1+.94*age)**2-np.c_[age*0,age*0,9.81*age])
    start,_=project(p0,view*(1-.157)+poses[i-1,0]*.157)
    trail=center-start
    visible&=(np.abs(center[:,0:1])<w*.585)&(np.abs(center[:,1:2])<h*.67)&(depth>.36)
    opacity=b[:,8:9]*np.exp(-age*4.16)*np.minimum(1.,age*113.)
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
 c=mix(vec3(dot(c,vec3(.23,.671,.099))),c,1.097);
 vec3 ice=mix(vec3(.659,.776,.96),vec3(.924,.94,.973),smoothstep(.03,.76,d.r));
 float density=texture(particles,uv).r;
 c=mix(c,ice,1.-exp(-1.27*density));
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
    snow=ctx.texture(size,1,dtype='f2');layer=ctx.framebuffer([snow]);snow.repeat_x=snow.repeat_y=False
    base=ctx.texture(size,3);base.repeat_x=base.repeat_y=False
    output=ctx.simple_framebuffer(size)
    if full:
        enc=sp.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-s','1920x864','-pix_fmt','rgb24','-r','24','-i','-','-vf','vflip,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-crf','14','-preset','fast','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart','ski.mp4'],stdin=sp.PIPE)
    for i in frames:
        input_im=Image.open('final/%04d.png'%i).convert('RGB')
        base.use(0);base.write(input_im.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes());base.build_mipmaps(max_level=7)
        a=flakes(i)
        layer.use();layer.clear()
        if len(a):
            b.write(a.tobytes())
            ctx.enable(gl.BLEND);ctx.blend_func=gl.ONE,gl.ONE
            v.render(gl.TRIANGLE_STRIP,vertices=4,instances=len(a))
        ctx.disable(gl.BLEND)
        base.use(0);snow.use(1);output.use()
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
