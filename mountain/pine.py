"""High camp. An articulated, two-colour polyester fixed line and ice stakes."""
import bpy,math,random
from math import pi,sin,cos
from mathutils import Vector
from shading import stock
from relief_mesh import axis
def curve(name,xyz,r,mat):
    c=bpy.data.curves.new(name,'CURVE');c.dimensions='3D';c.resolution_u=2
    c.bevel_depth=r;c.bevel_resolution=1;c.use_fill_caps=True
    path=c.splines.new('POLY')
    path.points.add(len(xyz)-1)
    for v,p in zip(path.points,xyz):v.co=(*p,1.)
    c.materials.append(mat)
    ob=bpy.data.objects.new(name,c);bpy.context.collection.objects.link(ob)
    return ob
def gear(surf):
    orange=stock('Vermilion',(.944,.068,.011),0.,.495)
    flame=stock('Bright tracer',(1.,.28,.014),.01,.49)
    black=stock('Basalt polymer',(.018,.021,.035),.081)
    alloy=stock('Forged alloy',(.646,.674,.736),.866,.239)
    gold=stock('Ochre sleeve',(.945,.326,.047),.637,.29)
    pins=[]
    for k in range(-9,8):
        y=k*1.674+.18;x=axis(y)+.39+.054*sin(k*5.48)
        anchor=Vector((x,y,surf(x,y)+.339))
        incline=Vector((.094,.019,1.)).normalized()
        pins.append(anchor)
        curve('Ice stake',[anchor-incline*.72,anchor+incline*.098],.0157,alloy)
        curve('Stake collar',[anchor-incline*.224,anchor-incline*.063],.0189,black)
        loop=[]
        for i in range(33):
            a=i*pi/16.
            loop.append(anchor+Vector((.015*sin(a),.029*sin(a),.054*cos(a))))
        curve('Carabiner',loop,.0051,gold)
        curve('Trigger',[loop[21],loop[27]],.0045,alloy)
        curve('Head plug',[anchor+incline*.085,anchor+incline*.106],.019,black)
        for i in range(3):
            knot=[anchor+Vector((.024*sin(t),.024*cos(t),i*.012-.013)) for t in [j*pi/10. for j in range(21)]]
            curve('Lashing',knot,.0065,flame)
    for a,b in zip(pins,pins[1:]):
        strand=[]
        for j in range(81):
            t=j/80.
            p=a.lerp(b,t);p.z-=.063*4*t*(1.-t)
            p.z=max(p.z,surf(p.x,p.y)+.017)
            strand.append(p)
        curve('Static line',strand,.0114,orange)
        for phase in (0.,pi):
            tracer=[]
            f=(b-a).normalized();u=Vector((1,0,0)).cross(f).normalized()
            v=u.cross(f).normalized()
            for j in range(722):
                t=j/722.
                a1=int(80*t)
                p=strand[a1].lerp(strand[a1+1],80*t-a1)
                w=2*pi*65*t+phase
                tracer.append(p+(u*cos(w)+v*sin(w))*.0111)
            curve('Braided tracer',tracer,.00092,flame if phase==0. else black)
def gusts():
    rnd=random.Random(631)
    crystal=stock('Entrained snow',(.851,.911,.997),.0,.64,.81)
    for lane in range(7):
        verts=[];faces=[]
        speed=rnd.uniform(2.93,7.2)
        for i in range(2353):
            x=rnd.uniform(-14.,speed*8.+17.)
            y=rnd.uniform(-9.3,9.3)
            z=rnd.uniform(-9.3,11.4)
            r=rnd.uniform(.00076,.00616)*(1.+.69*rnd.random()**4)
            j=len(verts)
            verts.extend([(x-r*2.1,y,z-.41*r),(x+.63*r,y-r,z+r),(x+r*1.41,y,z-r),(x+r*.94,y+r,z+r)])
            faces.extend([(j,j+2,j+1),(j,j+1,j+3),(j+2,j,j+3),(j+1,j+2,j+3)])
        data=bpy.data.meshes.new('Saltation')
        data.from_pydata(verts,[],faces)
        data.materials.append(crystal)
        ob=bpy.data.objects.new('Blown crystals',data);bpy.context.collection.objects.link(ob)
        ob.visible_shadow=False
        for i in range(0,197,4):
            t=i/24.
            ob.location=(-speed*t+.22*sin(2.82*t+lane),.27*sin(t*2.7-.2*lane),-.625*t+.14*sin(t*2.9+lane*2.))
            ob.keyframe_insert('location',frame=i)

def talus(surface,mat):
    rng=random.Random(8362);rand=rng.uniform
    verts=[];faces=[];pack=[]
    for i in range(1184):
        j=-1 if i%4!=0 else 1
        y=rand(-13.,12.)
        r=math.exp(rand(-3.21,-.841))
        x=axis(y)+j*(rand(.636+r,1.62)+.079*abs(y))
        z=surface(x,y)-r*.31
        amp=rand(.52,1.44)
        n=rng.randint(5,8)
        start=len(verts)
        angle=rand(-.54,.54)
        ax=[(cos(2.*k*pi/n+angle)*rand(.65,1.),sin(2*k*pi/n+angle)*rand(.84,1.43)) for k in range(n)]
        cover=rand(.41,1.24)
        for layer,(g,h) in enumerate(((.89,-1.64),(1.,.075),(.78,.729),(.56,.908))):
            for a,b in ax:
                u,v=(a+rand(-.12,.12))*g,(b+rand(-.15,.15))*g
                verts.append((x+r*u,y+r*v,z+r*(h*amp+.379*v-.114*u+rand(-.13,.13))))
                pack.append(min(1.,cover) if layer==3 else .0)
        for k in range(3):
            for c in range(n):
                a=start+k*n+c;b=start+k*n+(c+1)%n
                faces.extend([(a,b,b+n),(a,b+n,a+n)])
        for c in range(1,n-1):
            a=start+3*n;faces.append((a,a+c,a+c+1))
    m=bpy.data.meshes.new('Shale lenses')
    m.from_pydata(verts,[],faces);m.update()
    m.materials.append(mat)
    import numpy as np
    att=m.attributes.new('pack','FLOAT','POINT')
    att.data.foreach_set('value',np.array(pack,'f4'))
    ob=bpy.data.objects.new('Scattered flakes of schist',m);bpy.context.collection.objects.link(ob)
