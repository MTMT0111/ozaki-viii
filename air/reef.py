"""Second photographic layer. Sea surface, reef bathymetry and islands at jump altitude."""
from pathlib import Path
import os,sys,numpy as np
here=Path(__file__).resolve().parent
os.chdir(here)
sys.path[:0]=[str(here),str(here.parent),str(here.parent/'ski')]
from studio import *
from math import cos,sin
from motion import pose,focal,ramp
from ridge import fb,ramp as smooth
from shoot import grid_object
os.chdir(here)
from look import Nodes
sc,eye=init('Halo',focal)
sc.frame_end=288
world(sc,(.301,.543,.94),.56)
emit('Tropic sun',(1.,.851,.641),5.7,(0,0,5),'SUN',.039,(.552,-.719,-.418))
def island():
    ax=np.r_[np.linspace(0.,1240.,330),np.geomspace(1244.,6920.,125)]
    ax=np.r_[-ax[:0:-1],ax]
    x,y=np.meshgrid(ax,ax)
    r=np.hypot(x,y)
    h=np.full_like(x,-236.)
    for cx,cy,a,b,rot in [(-618,672,347,488,.74),(759,243,344,485,-.41),(-641,-475,269,398,.58),(140,-725,210,348,1.12),(-265,992,287,400,.95),(153,1920,637,417,.28),(1455,1256,670,717,-.19),(-1712,132,596,560,-.64)]:
        u=x-cx;v=y-cy
        d=np.hypot((u*cos(rot)+v*sin(rot))/a,(-u*sin(rot)+v*cos(rot))/b)
        h=np.maximum(h,154.*(1-d))
    q=fb(x*.0044,y*.0044,6)
    h+=45.*q+22.*fb(.012*x,.016*y,5,True)
    h+=smooth(h,12,114)*(27*fb(x*.014,y*.014,4)+61.)
    h+=smooth(h,1.,14.)*3.7*fb(x*.123,y*.123)
    h+=98.*fb(x*.00092,y*.00092,4)*smooth(r,1500,3490)
    s=np.minimum(h*.51,h)
    mat=bpy.data.materials.new('Shore and canopy');g=Nodes(mat)
    geo=g.node('NewGeometry');p=geo.outputs['Position']
    up=g.split(geo.outputs['Normal'])[2];alt=g.split(p)[2]
    n=g.noise(p,.087,5,.69)
    f=g.noise(p,.417,2,.72)
    trees=g.mix(g.remap(g.add(g.mul(n,.64),g.mul(f,.36)),.264,.752),(.008,.021,.013,1),(.108,.182,.056,1))
    gravel=g.mix(n,(.021,.022,.027,1),(.24,.21,.187,1))
    hill=g.mix(g.remap(up,.384,.69),gravel,trees)
    color=g.mix(g.remap(g.add(alt,g.mul(n,7.)),3.,9.1),(.738,.571,.336,1),hill)
    bump=g.node('Bump',Height=n,Strength=.78,Distance=2.8)
    sh=g.node('BsdfPrincipled',**{'Base Color':color,'Roughness':.9,'Normal':bump.outputs[0]})
    g.arrange(g.node('OutputMaterial',sh.outputs[0]))
    grid_object('Volcanic rock and beach',(ax,ax,s),mat)
    m=bpy.data.materials.new('Continental shelf / swell');g=Nodes(m)
    geo=g.node('NewGeometry');p=geo.outputs['Position']
    att=g.node('Attribute');att.attribute_name='Shoal'
    n=g.noise(p,.013,5,.64);f=g.noise(p,.29,3,.66)
    ca=g.noise(p,.081,3,.71)
    shelf=g.add(att.outputs['Fac'],g.mul(g.sub(n,.5),32.))
    surf=g.remap(g.add(shelf,g.mul(f,6.)),-8.,2.)
    tint=g.mix(g.remap(shelf,-113.,-16.),(.005,.027,.062,1),(.005,.264,.281,1))
    c=g.mix(g.mul(g.remap(shelf,-61.,0.),g.remap(ca,.227,.76)),tint,(.094,.713,.717,1))
    c=g.mix(g.mul(surf,g.remap(f,.41,.64)),c,(.92,.97,1.,1))
    bump=g.node('Bump',Height=f,Strength=.32,Distance=.263)
    sh=g.node('BsdfPrincipled',**{'Base Color':c,'Roughness':.248,'IOR':1.33,'Normal':bump.outputs[0]})
    g.arrange(g.node('OutputMaterial',sh.outputs[0]))
    z=.29*fb(x*.042,y*.049,3)
    sea=grid_object('Tide',(ax,ax,z),m)
    sea.data.attributes.new('Shoal','FLOAT','POINT').data.foreach_set('value',s.astype('f4').ravel())
    grid_object('Far ocean',([-20000.,20000.],[-20000.,20000.],np.full((2,2),-1.1)),material('Blue horizon',(.005,.027,.052)))
island()
for i in range(290):
    t=(i-.5)/24;f=max(0.,t-2.731)
    p=(-.9-31.2*(min(4.26,t)-3.42)-.5*ramp(t,4.26,6.)+68*ramp(t,4.33,10.5),-188.+373.*ramp(f,0.,8.6)+18.*max(t-10.11,0),1642.-838.*ramp(f,0.,7.74)-11.1*max(t-10.22,0))
    key(eye,i,p,pose(t)[1])
args=[int(i) for i in sys.argv[sys.argv.index('--')+1:]]
execute(sc,'Reef',args or list(range(93,246))+list(range(259,289)),bool(args),980 if args else 1920,4 if args else 9)
