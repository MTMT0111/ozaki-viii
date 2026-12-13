"""Broken, interlocking, snow-capped outcrop prisms and scree."""
import bpy,math
from random import Random
import numpy as np
from ridge import axis
def ledges(surf,material):
    rng=Random(149)
    rnd=rng.uniform
    verts=[];faces=[];powder=[]
    # angular eroded prisms inclined in beds, some particles buried in the drift
    def slab(px,py,pz,rad,aspect,high,strike,flake):
        start=len(verts)
        tilt=rnd(-.34,.34);n=rng.choice([5,6,7])
        shear=rnd(-.29,.29)
        sn=math.sin(strike);cs=math.cos(strike)
        angles=[math.tau*(i+rnd(-.17,.17))/n for i in range(n)]
        bumps=[rnd(.68,1.14) for i in range(n)]
        for layer,(scale,h) in enumerate(((.85,-1.),(1.,.14),(.82,.7),(.657,.923))):
            for a,b in zip(angles,bumps):
                u=rad*(b*math.cos(a)*scale+rnd(-.089,.089)+h*shear)
                v=(b*math.sin(a)*scale+rnd(-.068,.068))*aspect*rad
                vx=cs*u-sn*v;vy=sn*u+cs*v
                vz=(h+rnd(-.105,.105))*high+u*tilt-vy*.325
                verts.append((px+vx,py+vy,pz+vz))
                powder.append(flake if layer==3 else 0.)
        for j in range(3):
            for k in range(n):
                a=start+k+j*n;b=start+(k+1)%n+j*n
                faces.extend([(a,b,b+n),(a,b+n,a+n)])
        for k in range(1,n-1):
            a=start+3*n;faces.append((a,a+k,a+k+1))
    for sign in (-1,1):
        for _ in range(80):
            y=rnd(-3.,102.)
            x=axis(y)+sign*rnd(5.2,14.35)
            scale=rnd(.52,1.82)
            strike=rnd(.35,.89)
            for i in range(rng.randint(2,7)):
                py=y+rnd(-1.87,1.87);px=x+rnd(-1.05,1.05)
                r=scale*rnd(.31,.95)
                if abs(px-axis(py))<3.83+2*r:continue
                slab(px,py,float(surf(px,py))-.38*r,r,rnd(1.,1.87),r*rnd(.79,2.47),strike,1.)
        for _ in range(1100):
            y=rnd(-3.,120.)
            x=axis(y)+sign*rnd(3.8,8.1)
            r=math.exp(rnd(-3.44,-.75))
            z=float(surf(x,y))
            slab(x,y,z-.3*r,r,rnd(.83,1.87),r*rnd(.58,1.55),rnd(-1.,1.),rnd(.26,1.))
    m=bpy.data.meshes.new('Fractures')
    m.from_pydata(verts,[],faces);m.update()
    m.materials.append(material)
    att=m.attributes.new('windpack','FLOAT','POINT')
    att.data.foreach_set('value',np.asarray(powder,'f4'))
    ob=bpy.data.objects.new('05  / Talus and bedding planes',m)
    bpy.context.collection.objects.link(ob)
