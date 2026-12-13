"""Curled gravity wave. 25 sampled cross-section fields baked into an editable Blender action."""
import os,sys,math
from pathlib import Path
import bpy,numpy as np
root=Path(__file__).resolve().parent
os.chdir(root);sys.path[:0]=[str(root),str(root.parent),str(root.parent/'ski')]
from studio import *
from ridge import noise,ramp,fb
from look import Nodes,const
from math import pi,sin,cos
sc,camera=init('Lip / 9.27 mm',.572*16.2)
sc.frame_end=144
world(sc,(.421,.629,.757),.64)
emit('Glare',(1.,.813,.533),6.,(9,20,12),'SUN',.042,(-.183,-1.,-.241))
def water():
    m=bpy.data.materials.new('Blue water / cellular foam')
    g=Nodes(m)
    point=g.node('NewGeometry').outputs['Position']
    rot=g.node('VectorMath');rot.operation='ADD';const(rot,0,point)
    for f,v in [(0,(0,0,0)),(144,(31.,-5.,-34.))]:
        rot.inputs[1].default_value=v;rot.inputs[1].keyframe_insert('default_value',frame=f)
    p=rot.outputs[0]
    h=g.split(point)[2]
    axis=g.vec('MULTIPLY',p,(.43,1.8,.35))
    detail=g.noise(axis,1.75,4,.633,.267)
    foam=g.noise(p,.77,6,.715,.61)
    net=g.noise(p,8.8,3,.614,.224)
    top=g.remap(h,1.,25.)
    near=g.node('Attribute');near.attribute_name='Breaking lip'
    cover=g.remap(g.add(g.add(g.mul(detail,.47),g.mul(foam,.53)),g.mul(near.outputs['Fac'],.34)),.602,.707)
    scatter=g.mix(top,(.004,.026,.039,1),(.008,.473,.469,1))
    veins=g.mix(g.remap(detail,.306,.731),(.175,.376,.377,1),(1.5,1.52,1.45,1))
    scatter=g.vec('MULTIPLY',veins,scatter)
    c=g.mix(cover,scatter,g.mix(net,(.171,.371,.447,1),(.861,.941,.997,1)))
    bump=g.node('Bump',Strength=.69,Distance=.117,Height=detail)
    normals=g.node('Bump',Strength=.377,Distance=.027,Height=net,Normal=bump.outputs[0])
    sh=g.node('BsdfPrincipled',**{'Base Color':c,'Emission Color':c,'Emission Strength':g.add(.31,g.mul(top,.73)),'Roughness':g.add(.146,g.mul(cover,.57)),'IOR':1.331,'Normal':normals.outputs[0]})
    g.arrange(g.node('OutputMaterial',sh.outputs[0]))
    return m
def cfg(y,t):
    r=13.78+1.313*np.sin(y*.062-t*.73)+.637*np.cos(y*.104+t*.61)
    return 1.319*np.sin(.084*y+1.09*t),r
def profile(sec):
    y=np.r_[np.linspace(-95.,-17.,142,endpoint=False),np.linspace(-17.,137.,456),np.linspace(137.65,257.,87)][:,None]
    x0,r=cfg(y,sec)
    a=.534+3.49*ramp(.14+.355*sec-.00846*y,-.04,1.05)+.127*np.sin(y*.27+.32*sec)+.129*np.sin(y*.14+1.26*sec)+.038*noise(y*1.37,sec)
    u=np.linspace(0,1,189)[None,:]
    theta=-np.pi/2+u*(a+np.pi/2)
    xf=np.r_[np.linspace(129,27,16,endpoint=False),np.linspace(27.,0.,71,endpoint=False)][None,:]
    # C2 contact with the trough. Circular nose of the lip rolls back along the outside.
    dz=1.43+.317*noise(y*.26,sec)
    arc=np.linspace(.08,3.14,19)[None,:]
    nx=-np.cos(a)*(r+dz)+dz*np.cos(a-arc)
    nz=np.sin(a)*(r+dz)-dz*np.sin(a-arc)
    x=np.hstack((xf+x0,-np.cos(theta)*r+x0,nx+x0))
    z=np.hstack((-r+xf*0,np.sin(theta)*r,nz))+.975*r
    band=np.hstack((np.zeros((1,xf.size)),ramp(u,.903,1),arc*0+1))
    run=.097*y-.47*sec
    fold=.88+.29*np.sin(run)+.15*np.sin(y*.235+sec*.742)
    for i in range(3):
        if i==0:oz=z.copy()
        high=ramp(z,0,26)
        z=oz-high*(.22*np.maximum(x-x0,-8.)+.96*np.cos(.87*run+.31*sec))
    x+=high*(5.8*fold+1.4*np.sin(y*.079+.38*sec))-np.sin(high*3.14)*1.05*fold
    # Distorted swell, cross-current wavelets, turbulence and rebound
    disp=fb(x*.261+sec*.366+z*.235,y*.244-.75*sec,4)*.281+noise(x*1.297-.77*sec+z*.75,y*1.431+sec*.72)*.121
    disp+=.067*np.sin(x*1.564+y*.242+sec*3.47)+.043*np.sin(y*1.973-.77*x+sec*4.)
    x+=disp*high+band*.452*noise(y*.721,z*1.23+sec)
    z+=disp*(.87+band*1.46)
    trough=ramp(a,3.255,3.954)*(1.-ramp(np.abs(x-x0-r*.772),1.86,12.6))*(1-ramp(z,2.,6.))
    z+=trough*(.774+.63*noise(x*.714,y*.972-sec*3.))
    return np.stack([x,np.broadcast_to(y,x.shape),z],axis=2).astype('f4'),np.broadcast_to(band,x.shape).astype('f4')
def frame_at(f):
    t=(f-.5)/144;sec=t*6;y=97*t
    x0,r=cfg(y,sec)
    x=8.9-16.1*ramp(t,.01,.65)+5.2*ramp(t,.76,.99)
    ride=.975*r-math.sqrt(r*r-min(0,x)**2)
    p=(x+x0,y,ride+1.573+.123*sin(sec*7.5)+.052*cos(sec*12.2))
    yaw=-1.13+1.34*ramp(t,.05,.57)+.074*sin(6.*t)
    pitch=.395+.294*sin(5.91*t+.04)+.036*ramp(t,.74,1.)+.026*sin(18.*t)
    roll=-.084+.211*sin(8.5*t-.65)+.019*sin(24.*t)
    view=np.array([sin(yaw)*cos(pitch),cos(yaw)*cos(pitch),sin(pitch)])
    right=np.array([cos(yaw),-sin(yaw),0.])
    up=np.cross(right,view)
    mat=np.stack((right*cos(roll)+up*sin(roll),up*cos(roll)-right*sin(roll),-view),axis=1)
    return p,mat
def mesh():
    keys=[]
    vert,foam=profile(0)
    r,n,_=vert.shape
    a=np.arange(r*n,dtype='i4').reshape(r,n)[:-1,:-1]
    tri=np.stack([a,a+n,a+1,a+n,a+n+1,a+1],axis=2).reshape((-1,3))
    m=bpy.data.meshes.new('Unbroken crest');m.vertices.add(r*n)
    m.vertices.foreach_set('co',vert.ravel())
    m.loops.add(tri.size);m.loops.foreach_set('vertex_index',tri.ravel())
    m.polygons.add(len(tri));m.polygons.foreach_set('loop_start',np.arange(0,tri.size,3,dtype='i4'))
    m.polygons.foreach_set('use_smooth',np.ones(len(tri),bool));m.update(calc_edges=True)
    m.attributes.new('Breaking lip','FLOAT','POINT').data.foreach_set('value',foam.ravel())
    wave=obj('Standing wave / animated cross-sections',m)
    m.materials.append(water())
    wave.shape_key_add(name='Trough')
    keys.append(vert.reshape(-1,3))
    for i in range(1,25):
        v,_=profile(i/4);k=wave.shape_key_add(name='T + %.2f'%(i/4))
        k.data.foreach_set('co',v.ravel())
        for off,value in [(-1,0.),(0,1.),(1,0.)]:
            k.value=value;k.keyframe_insert('value',frame=.5+6*(i+off))
        keys.append(v.reshape(-1,3))
    np.savez('wave.npz',tri=tri,keys=np.stack(keys))
    for i in range(146):key(camera,i,*frame_at(i))
mesh()
args=[int(i) for i in sys.argv[sys.argv.index('--')+1:]]
execute(sc,'Inside the Break',args or range(1,145),bool(args),960 if args else 1920,5 if args else 10)
