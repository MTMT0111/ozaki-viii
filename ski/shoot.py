"""Blender 5.2. Offline generation of the Narvik run, real geometry and fitted 3D skis."""
import os,sys,time,math,argparse,json
from pathlib import Path
root=Path(__file__).resolve().parent
os.chdir(root);sys.path.insert(0,str(root))
import bpy,numpy as np
from mathutils import Vector,Matrix,Quaternion
from math import sin,cos,atan,sqrt,pi
from ridge import axis,base,Surface,ramp,near_grid,distance_land
import look
def grid_object(label,grid,material,near=False):
    x,y,z=grid
    m,n=z.shape
    xx,yy=np.meshgrid(x,y)
    vertices=np.stack((xx,yy,z),axis=-1).astype('f4')
    a=np.arange(m*n,dtype='i4').reshape((m,n))[:-1,:-1]
    tri=np.stack([a,a+1,a+n+1,a,a+n+1,a+n],axis=2).reshape((-1,3))
    mesh=bpy.data.meshes.new(label)
    mesh.vertices.add(m*n);mesh.vertices.foreach_set('co',vertices.ravel())
    mesh.loops.add(tri.size);mesh.loops.foreach_set('vertex_index',tri.ravel())
    mesh.polygons.add(len(tri));mesh.polygons.foreach_set('loop_start',np.arange(0,tri.size,3,dtype='i4'))
    mesh.polygons.foreach_set('use_smooth',np.ones(len(tri),bool))
    mesh.update(calc_edges=True)
    if near:
        att=mesh.attributes.new('windpack','FLOAT','POINT')
        fac=1-ramp(np.abs(xx-axis(yy)),2.97,4.38)
        att.data.foreach_set('value',fac.astype('f4').ravel())
    mesh.materials.append(material)
    ob=bpy.data.objects.new(label,mesh)
    bpy.context.collection.objects.link(ob)
    return ob
def build_land():
    g=near_grid()
    grid_object('01  / Wind-carved couloir',g,look.mat('Firn • schist and spindrift','snow'),True)
    f=root/'ski.npy'
    if not f.exists():raise FileNotFoundError('Run python relief.py in ski/ first')
    grid_object('02  / Ofotfjorden • Kartverket',distance_land(f),look.mat('Granite • glacial hanging valleys','hills'))
    grid_object('03  / Tide',([-23000.,23000.],[-1000.,22000.],np.array([[-1858.,-1858.],[-1858.,-1858.]])),look.mat('Sea • wind corrugation','ocean'))
    return Surface(g)
def unit(a):return a/np.linalg.norm(a)
def path(t):
    y=6.54*t+1.632*t*t
    phase=pi*(t-2.34)/1.423
    return np.array([axis(y)+1.393*cos(phase)*ramp(t,.79,2.2),y])
def facing(t):
    v=path(t+.077)-path(t-.077)
    return atan(v[0]/v[1])
def place(ground,t,side):
    phase=pi*(t-2.34)/1.423
    a=facing(t)+.014*side+.058*sin(phase)*ramp(t,1.,2.)
    dir=np.array([sin(a),cos(a)])
    lateral=np.array([cos(a),-sin(a)])
    p=path(t)+side*(.204+.031*cos(phase*1.7))*lateral+dir*side*.058*cos(phase)
    hd=(ground(*(p+.69*dir))-ground(*(p-.69*dir)))/1.38
    dh=(ground(*(p+.15*lateral))-ground(*(p-.15*lateral)))/.30
    edge=.137*cos(phase)*ramp(t,1.19,2.04)
    front=unit(np.r_[dir,hd])
    normal=unit(np.cross(np.r_[lateral,dh+edge],front))
    across=np.cross(front,normal)
    rot=np.stack([across,front,normal],axis=1)
    # A conservative envelope fitted to both edges over the full 1.89 m running length
    xr,yr=np.meshgrid(np.linspace(-1.,1.,7),np.linspace(-.80,1.09,78))
    zr=.118*(np.maximum(0.,yr-.72)/.37)**2+.029*(np.maximum(0.,-yr-.58)/.22)**2
    xr*=np.minimum(.081,.052+.029*(yr/.95)**2)
    pts=rot@np.stack([xr.ravel(),yr.ravel(),zr.ravel()])
    needed=np.max(ground(p[0]+pts[0],p[1]+pts[1])-pts[2])
    return np.array((*p,needed+.0035)),rot
takeoff,touchdown=1.012,1.712
def pose(field,t,side):
    pos,rot=place(field,t,side)
    if takeoff<t<touchdown:
        z0=place(field,takeoff,side)[0][2];z1=place(field,touchdown,side)[0][2]
        z=z0+(z1-z0)*(t-takeoff)/(touchdown-takeoff)+4.905*(t-takeoff)*(touchdown-t)
        pos[2]=max(pos[2],z)
    return pos,rot
def key(ob,t,p,r):
    q=Matrix(r.tolist()).to_quaternion()
    if ob.rotation_quaternion.dot(q)<0:q.negate()
    ob.location=p
    ob.rotation_mode='QUATERNION';ob.rotation_quaternion=q
    ob.keyframe_insert('location',frame=t)
    ob.keyframe_insert('rotation_quaternion',frame=t)
def choreograph(scn,snow):
    import ski_model
    skis=[ski_model.make_ski(k) for k in (-1,1)]
    cam=bpy.data.cameras.new('11.4mm rectilinear')
    cam.lens=11.41;cam.clip_start=.04;cam.clip_end=35000.
    eye=bpy.data.objects.new('04  / POV',cam);bpy.context.collection.objects.link(eye)
    scn.camera=eye
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    for i in range(-4,583):
        frame=i/4
        t=(frame-.5)/24
        phase=pi*(t-2.34)/1.423
        poses=[pose(snow,t,side) for side in (-1,1)]
        for ob,(p,r) in zip(skis,poses):key(ob,frame,p,r)
        mid=(poses[0][0]+poses[1][0])*.5
        roll=-.229*cos(phase)*ramp(t,.87,1.91)+.011*sin(t*6.2)
        aim=.64*facing(t+.207)+.36*facing(t)+.029*sin(t*3.1)
        pitch=-.335-.346*ramp(t,.37,1.61)+.117*ramp(t,1.81,2.93)+.062*ramp(t,4.75,5.97)-.041*cos(phase)+.012*sin(t*5.43)
        height=1.155-.075*cos(phase)**2-.107*math.exp(-((t-1.8)*7.3)**2)+.038*sin(t*4.16)
        mid[:2]+=-.094*np.array([sin(aim),cos(aim)])+.202*roll*np.array([cos(aim),-sin(aim)])
        mid[2]+=height
        pitch-=.025
        pitch-=.075*math.exp(-((t-1.29)/.39)**2)
        view=np.array([sin(aim)*cos(pitch),cos(aim)*cos(pitch),sin(pitch)])
        right=np.array([cos(aim),-sin(aim),0.])
        up=np.cross(right,view)
        mat=np.stack((right*cos(roll)+up*sin(roll),up*cos(roll)-right*sin(roll),-view),axis=1)
        key(eye,frame,mid,mat)
    return skis,eye
def gpu(sc):
    sc.render.engine='CYCLES'
    p=bpy.context.preferences.addons['cycles'].preferences
    for method in ['OPTIX','CUDA']:
        try:p.compute_device_type=method;p.refresh_devices()
        except Exception:continue
        devices=[d.name for d in p.devices if d.type==method]
        if devices:
            for d in p.devices:d.use=d.type==method
            print('RENDER',method,devices,flush=True)
            sc.cycles.device='GPU';break
    else:sc.cycles.device='CPU'
def setup(sc,w,samples):
    gpu(sc)
    sc.render.resolution_x=w;sc.render.resolution_y=round(w*.45);sc.render.resolution_percentage=100
    sc.render.fps=24;sc.frame_start=1;sc.frame_end=144
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
    sc.render.image_settings.compression=16
    sc.cycles.samples=samples;sc.cycles.use_denoising=True
    sc.cycles.denoiser='OPTIX'
    sc.cycles.use_adaptive_sampling=True
    sc.cycles.adaptive_threshold=.041
    sc.cycles.max_bounces=3;sc.cycles.diffuse_bounces=2;sc.cycles.glossy_bounces=2
    sc.cycles.sample_clamp_indirect=3.;sc.cycles.use_light_tree=True
    sc.render.use_motion_blur=True;sc.render.motion_blur_shutter=.157
    sc.render.use_persistent_data=True
    sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=.05
def make():
    args=argparse.ArgumentParser()
    args.add_argument('--width',type=int,default=920)
    args.add_argument('--spp',type=int,default=4)
    args.add_argument('--frames',type=int,nargs='*',default=[])
    args.add_argument('--out',default='tests')
    args.add_argument('--save',action='store_true')
    args.add_argument('--source')
    opts=args.parse_args(sys.argv[sys.argv.index('--')+1:])
    if opts.source:bpy.ops.wm.open_mainfile(filepath=str(root/opts.source))
    else:bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    setup(sc,opts.width,opts.spp)
    if not opts.source:
        look.atmosphere(sc)
        field=build_land()
        from schist import ledges
        ledges(field,bpy.data.objects['01  / Wind-carved couloir'].data.materials[0])
        pair,cam=choreograph(sc,field)
        sc.frame_set(9)
        from audit import audit
        audit(sc,field,pair,cam,root/'fit.json')
    dest=root/opts.out;dest.mkdir(exist_ok=True,parents=True)
    if opts.save:
        sc.render.filepath='//frames/shot_'
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(root/'The Couloir.blend'),compress=True)
    clock=time.time()
    for frame in opts.frames:
        if frame==0:continue
        sc.frame_set(frame)
        sc.render.filepath=str(dest/('%04d.png'%frame))
        bpy.ops.render.render(write_still=True)
        print('FRAME',frame,'ELAPSED',round(time.time()-clock,3),flush=True)
if __name__=='__main__':make()
