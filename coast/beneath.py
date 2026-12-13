"""Reverse angle • optical window, moving water lattice, entrained air."""
from pathlib import Path
import os,sys,argparse,math,random,bpy,numpy as np
from math import pi,sin,cos
from mathutils import Vector
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root));os.chdir(root)
import rocks,optic
from light import Nodes,const
def environment(sc):
    sun=Vector((.036,.723,.691)).normalized()
    obj=bpy.data.lights.new('Sun through spume','SUN')
    obj.energy=5.3;obj.color=(.74,.876,1.);obj.angle=.062
    ob=bpy.data.objects.new('Sun through spume',obj);bpy.context.collection.objects.link(ob)
    ob.rotation_euler=(-sun).to_track_quat('-Z','Y').to_euler()
    w=bpy.data.worlds.new('Blue hour through the water')
    sc.world=w;g=Nodes(w)
    d=g.node('TexCoord').outputs['Generated'];nd=g.split(d)[2]
    a=g.math('MAXIMUM',g.vec('DOT_PRODUCT',d,sun),0.)
    sky=g.mix(g.remap(nd,-.11,.14),(.003,.024,.088,1),(.324,.917,1.75,1.))
    sky=g.vec('ADD',sky,g.vec('MULTIPLY',g.add(g.mul(g.math('POWER',a,13.),2.43),g.mul(g.math('POWER',a,127.),31.2)),(.627,1.07,1.48)))
    sky=g.mix(g.node('LightPath').outputs['Is Camera Ray'],sky,(.001,.029,.114,1.))
    bg=g.node('Background',sky,.452)
    g.arrange(g.node('OutputWorld',bg.outputs[0]))
def surface():
    m=bpy.data.materials.new('Water • IOR 1.336');g=Nodes(m)
    p=g.node('NewGeometry').outputs['Position']
    drift=g.node('CombineXYZ')
    for i,v in enumerate([.28,1.1,.17]):
        for fr in (180,216):
            drift.inputs[i].default_value=v*(fr-180)/24;drift.inputs[i].keyframe_insert('default_value',frame=fr)
    ripple=g.noise(g.vec('ADD',p,drift.outputs[0]),3.01,4.,.61,.127)
    wob=g.node('Bump',Strength=.61,Distance=.105,Height=ripple)
    glass=g.node('BsdfGlass',Color=(.611,.863,1.,1.),Roughness=.067,IOR=1.336,Normal=wob.outputs[0])
    g.arrange(g.node('OutputMaterial',glass.outputs[0]))
    u=np.r_[np.linspace(.0,12.,217),np.geomspace(12.1,101.,52)]
    u=np.r_[-u[:0:-1],u]
    x,y=np.meshgrid(u,u)
    def h(t):
        return .239*rocks.fb(x*.81+t*.46,y*1.1-t*.73)+.041*np.sin(x*4.3+t*6.8+y*1.91)+.037*np.sin(.75*x-6.*y-.83*t)
    ob=rocks.mesh('Underside • surface of the ocean',x,y,h(0.),m)
    ob.shape_key_add(name='Neutral')
    for i in range(1,7):
        k=ob.shape_key_add(name='Travel %02d'%i,from_mix=False)
        k.data.foreach_set('co',np.stack((x,y,h(i*.25)),axis=2).astype('f4').ravel())
        for a in (-1,0,1):
            k.value=1.0 if a==0 else .0;k.keyframe_insert('value',frame=180+6*(i+a))
def foam():
    rng=random.Random(196)
    m=bpy.data.materials.new('Air pockets • water interface')
    g=Nodes(m);f=g.node('LayerWeight',.317).outputs['Facing']
    norm=g.node('NewGeometry').outputs['Normal']
    c=g.mix(g.math('POWER',f,2.),(.016,.094,.207,1.),(.698,1.,1.35,1.))
    c=g.vec('ADD',c,g.vec('MULTIPLY',g.math('POWER',g.math('MAXIMUM',g.vec('DOT_PRODUCT',norm,(-.2,-.51,.836)),.0),9.),(3.,3.,3.)))
    ob=g.node('Emission',c,1.)
    g.arrange(g.node('OutputMaterial',ob.outputs[0]))
    for band in range(5):
        verts=[];faces=[]
        for j in range(612):
            x=rng.uniform(-2.24,2.9)+.84*sin(j*.017)
            y=rng.uniform(.445,4.1)
            z=rng.uniform(-7.5,-.12)
            r=rng.uniform(.0016,.0081)*(1.+3.*rng.random()**4.)
            base=len(verts)
            for u in range(6):
                a=pi*(-.5+u/5.)
                for v in range(9):
                    b=2*pi*v/9.
                    verts.append((x+r*cos(a)*cos(b),y+r*cos(a)*sin(b),z+.885*r*sin(a)))
                    if u>0:
                        a0=base+(u-1)*9+v;b0=base+(u-1)*9+(v+1)%9
                        faces.append((a0,b0,b0+9,a0+9))
        mesh=bpy.data.meshes.new('Entrained air')
        mesh.from_pydata(verts,[],faces)
        mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
        mesh.materials.append(m)
        ob=bpy.data.objects.new('Rising ribbons • %02d'%band,mesh);bpy.context.collection.objects.link(ob)
        for fr in range(180,217):
            t=(fr-180)/24
            ob.location=(.173*sin(3.*t+band),.09*cos(4.*t-band),(.39+.163*band)*t)
            ob.keyframe_insert('location',frame=fr)
def angle(sc):
    cam=bpy.data.cameras.new('Below POV')
    eye=bpy.data.objects.new('Below POV',cam);bpy.context.collection.objects.link(eye)
    sc.camera=eye;cam.lens=13.49;cam.clip_start=.046
    for i in range(180,218):
        t=max(.0,(i-.5)/24-7.52)
        pitch=.13+.574*(1.-math.exp(-2.59*t))
        roll=-.19+.56*math.exp(-3.12*t)
        eye.location=(.0,.89*t,-.16-6.54*(1.-math.exp(-3.86*t))-.68*t)
        eye.rotation_euler=(pi*.5+pitch,roll,0.)
        eye.keyframe_insert('location',frame=i);eye.keyframe_insert('rotation_euler',frame=i)
def main():
    p=argparse.ArgumentParser();p.add_argument('--frames',type=int,nargs='*');p.add_argument('--full',action='store_true')
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    optic.setup(sc,1920 if a.full else 900,12 if a.full else 4)
    sc.cycles.max_bounces=4;sc.cycles.transmission_bounces=3;sc.cycles.glossy_bounces=2
    sc.frame_start=181;sc.frame_end=216
    environment(sc);surface();foam();angle(sc)
    sc.frame_set(206)
    if a.full:
        sc.render.filepath='//surface/'
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(root/'Subsurface.blend'),compress=True)
    fdir=root/('surface' if a.full else 'below')
    fdir.mkdir(exist_ok=True)
    for i in (range(181,217) if a.full else a.frames):
        sc.frame_set(i);sc.render.filepath=str(fdir/f'{i:04d}.png')
        bpy.ops.render.render(write_still=True)
if __name__=='__main__':main()
