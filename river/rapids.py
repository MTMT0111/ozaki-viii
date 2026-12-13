"""Whitewater photorealistic POV cinemagraph. Blender 5.2 + NumPy."""
from pathlib import Path
import sys,os,time,argparse
from math import pi,cos,sin,sqrt,radians,exp
import bpy
from mathutils import Vector,Matrix,Euler
import numpy as np
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root));os.chdir(root)
from tools_cyc import Nodes,const
rng=np.random.default_rng(27365)
rnd=rng.uniform
SUN=Vector((-.312,.67,.94)).normalized()
Y0=-34.
def smooth(x):
    t=np.clip(x,0.,1.);return t*t*(3.-2.*t)
def fade(t,a,b):return smooth((t-a)/(b-a))
def obj(name,data,par=None):
    o=bpy.data.objects.new(name,data);bpy.context.scene.collection.objects.link(o)
    if par:o.parent=par
    return o
def mesh(name,v,f,materials,col=None,parent=None):
    m=bpy.data.meshes.new(name);m.from_pydata(v,[],f);m.update()
    for mat in materials:m.materials.append(mat)
    if col is not None:
        m.polygons.foreach_set('material_index',np.asarray(col,'i4'))
    return obj(name,m,parent)
def plain(name,c,met=.0,r=.63,emit=0.):
    m=bpy.data.materials.new(name)
    g=Nodes(m);b=g.node('BsdfPrincipled',**{'Base Color':(*c,1),'Metallic':met,'Roughness':r,'Emission Color':(*c,1),'Emission Strength':emit})
    g.arrange(g.node('OutputMaterial',b.outputs[0]));return m
def bar(name,p,sz,mat,fillet=0.,rot=None,parent=None):
    v=[(.5*x*sz[0],.5*y*sz[1],.5*z*sz[2]) for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)] for z in [-1,1]]
    faces=[[6,4,2,0],[1,3,5,7],[0,2,3,1],[2,4,5,3],[4,6,7,5],[6,0,1,7]]
    o=mesh(name,v,faces,[mat],parent=parent)
    o.location=p
    if rot:o.rotation_euler=rot
    if fillet:
        bevel=o.modifiers.new('Rounded edge','BEVEL');bevel.width=fillet;bevel.segments=2
    return o
def tube(name,pts,r,mat,par=None):
    c=bpy.data.curves.new(name,'CURVE');c.dimensions='3D';c.resolution_u=1
    c.bevel_depth=r;c.bevel_resolution=1;c.use_fill_caps=True
    l=c.splines.new('POLY');l.points.add(len(pts)-1)
    l.points.foreach_set('co',np.c_[pts,np.ones(len(pts))].astype('f4').ravel())
    c.materials.append(mat);return obj(name,c,par)
def world(sc):
    w=bpy.data.worlds.new('Dawn through the trees');sc.world=w;g=Nodes(w)
    d=g.node('TexCoord').outputs[0];h=g.split(d)[2]
    sky=g.mix(g.remap(h,.0,.595),(.925,1.068,1.24,1),(.078,.246,.54,1))
    f=g.noise(g.vec('MULTIPLY',d,(4.,3.,7.)),2.,4.4,.67,.47)
    sky=g.mix(g.remap(f,.47,.721),sky,(1.3,1.32,1.2,1))
    k=g.math('MAXIMUM',0.,g.vec('DOT_PRODUCT',d,SUN))
    j=g.add(g.mul(g.math('POWER',k,96.),4.),g.mul(g.remap(k,.99979,.99992),42.))
    sky=g.vec('ADD',sky,g.vec('MULTIPLY',j,(1.,.785,.448)))
    final=g.mix(g.node('LightPath').outputs[0],(.287,.424,.573,1),sky)
    g.arrange(g.node('OutputWorld',g.node('Background',final,1.45).outputs[0]))
    lm=bpy.data.lights.new('Slant sun','SUN');lm.energy=3.73;lm.color=(1.,.733,.489);lm.angle= .027
    sun=obj('High shaft',lm);sun.rotation_euler=(-SUN).to_track_quat('-Z','Y').to_euler()
def rock():
    m=bpy.data.materials.new('Dissolution • damp limestone');g=Nodes(m)
    geo=g.node('NewGeometry');p=geo.outputs['Position'];z=g.split(p)[2];n=g.split(geo.outputs['Normal'])[2]
    streak=g.noise(g.vec('MULTIPLY',p,(1.,1.,.153)),.376,5,.678,.26)
    strata=g.noise(g.vec('MULTIPLY',p,(.41,.72,4.2)),1.69,5,.673,.13)
    algae=g.noise(p,.888,6,.681,.145)
    grit=g.noise(p,8.6,3,.6,.038)
    a=g.mix(g.remap(g.add(g.mul(streak,.56),g.mul(strata,.44)),.305,.668),(.013,.014,.014,1),(.259,.247,.225,1))
    moss=g.mix(g.remap(grit,.33,.664),(.015,.038,.009,1),(.136,.182,.051,1))
    close=g.remap(z,-127.,-13.)
    f=g.add(g.mul(close,.12),g.add(g.mul(n,.172),g.add(g.mul(streak,.26),g.mul(algae,.74))))
    lichen=g.remap(f,.726,.815)
    base=g.mix(lichen,a,moss)
    base=g.vec('MULTIPLY',base,g.mix(g.remap(grit,.317,.698),(.22,.27,.27,1),(1.28,1.32,1.4,1)))
    bb=g.node('Bump',Strength=.619,Distance=.086,Height=strata)
    nn=g.node('Bump',Strength=.465,Distance=.054,Height=grit,Normal=bb.outputs[0])
    cold=g.mix(g.remap(z,-170.,-48.),(.028,.163,.195,1),(.036,.076,.112,1))
    fill=g.vec('MULTIPLY',base,cold)
    b=g.node('BsdfPrincipled',**{'Base Color':base,'Roughness':.546,'Normal':nn.outputs[0],'Emission Color':fill,'Emission Strength':.89})
    dist=g.node('CameraData').outputs['View Distance']
    dens=g.sub(1.,g.math('EXPONENT',g.mul(dist,-.0083)))
    haze=g.mix(g.remap(z,-120.,-31.),(.241,.342,.412,1),(.367,.464,.56,1))
    mist=g.node('Emission',haze,.663)
    g.arrange(g.node('OutputMaterial',g.node('MixShader',dens,b.outputs[0],mist.outputs[0]).outputs[0]))
    return m
lut=rng.random((512,512))*2.-1.
def N(x,y):
    i=np.floor(x).astype('i4');j=np.floor(y).astype('i4')
    a=smooth(x-i);b=smooth(y-j)
    return (1-a)*((1-b)*lut[j&511,i&511]+b*lut[(j+1)&511,i&511])+a*((1-b)*lut[j&511,(i+1)&511]+b*lut[(j+1)&511,(i+1)&511])
def fract(x,y,k=5):
    f=0.;s=1.
    for _ in range(k):
        f+=s*N(x,y);s*=.526
        x,y=1.927*x-.707*y+9.,1.927*y+.707*x
    return f
def path(y):return 1.83*np.sin(.134*y)-1.72*np.sin(.086*y+1.7)
def bed(y):return -.132*y-8.6*fade(y,22.,34.)
def lip(y):return np.exp(-((y-36.8)*.67)**2)
def pos(t):
    y=7.5*t+.42*t*t+6.*fade(t,2.6,4.6)
    x=path(y)+.58*sin(.244*y+.45)
    jump=max(0,min(1.,(t-2.65)/1.08));jolt=exp(-((t-3.76)*8.8)**2)
    h=bed(y)+1.287+.129*sin(1.36*y)+.092*sin(2.03*y)
    ballistic=bed(22.83)+1.39-1.44*jump-8.17*jump*jump
    a=fade(t,2.53,2.74)*(1.-fade(t,3.62,3.87))
    h+=a*(ballistic-h)+lip(y)*.823-.21*jolt
    return (x,y,h)
def grid(name,x,y,z,m,flip=False,smooth=True):
    xv,yv,zv=np.broadcast_arrays(x,y,z);nx=xv.shape[1]
    vt=np.stack([xv,yv,zv],axis=2).astype('f4')
    a=np.arange(vt.size//3,dtype='i4').reshape(vt.shape[:2])[:-1,:-1]
    tri=np.stack((a,a+1,a+nx+1,a,a+nx+1,a+nx),axis=2).reshape(-1,3)
    if flip:tri=tri[:,::-1].copy()
    geom=bpy.data.meshes.new(name);geom.vertices.add(xv.size);geom.vertices.foreach_set('co',vt.ravel())
    geom.loops.add(tri.size);geom.loops.foreach_set('vertex_index',tri.ravel())
    geom.polygons.add(len(tri));geom.polygons.foreach_set('loop_start',np.arange(0,tri.size,3,dtype='i4'))
    geom.polygons.foreach_set('use_smooth',np.full(len(tri),smooth,dtype=bool))
    geom.update(calc_edges=True);geom.materials.append(m)
    return obj(name,geom)
def plaster(m):
    # Additional weathering and quartz seams at approximately 1/40 m.
    g=Nodes.__new__(Nodes);g.tree=m.node_tree
    b=next(i for i in g.tree.nodes if i.type=='BSDF_PRINCIPLED')
    p=next(i for i in g.tree.nodes if i.type=='NEW_GEOMETRY').outputs['Position']
    n=g.noise(g.vec('MULTIPLY',p,(.72,1.,1.9)),24.,4,.71,.02)
    rough=g.remap(n,.3,.8)
    c=b.inputs['Base Color'].links[0].from_socket
    const(b,'Base Color',g.vec('MULTIPLY',c,g.mix(rough,(.48,.46,.46,1),(1.44,1.36,1.13,1))))
    const(b,'Roughness',g.add(.193,g.mul(n,.431)))
    g.arrange(next(i for i in g.tree.nodes if i.type=='OUTPUT_MATERIAL'))
def boulders(m):
    # Segmented battered gneiss. Circumference, height and bed orientation vary per stone.
    v=[];f=[]
    def granite(x,y,z,r,h):
        size=len(v);tilt=rnd(-.67,.67);skew=rnd(-.41,.41)
        nx=27;nz=16
        angle=rnd(0.,6.28);cs=cos(angle);sn=sin(angle)
        yscale=rnd(.81,1.21)
        for j in range(nz):
            phi=j*pi/(nz-1)-.5*pi
            for i in range(nx):
                a=i*2*pi/nx
                u=r*cos(a)*cos(phi);vv=r*sin(a)*cos(phi);w=h*sin(phi)
                k=rnd(.893,1.081)/max(.746,max(abs(cos(a)*cos(phi)),abs(sin(a)*cos(phi)),abs(sin(phi))))
                w=k*w+.33*u*skew+.439*vv*tilt+.08*sin(19.*u+1.43*vv)
                u=u*k+w*tilt;vv=vv*k*yscale+w*skew
                v.append((x+u*cs-vv*sn,y+u*sn+vv*cs,z+w))
                if j:
                    p=size+j*nx+i;q=size+j*nx+(i+1)%nx
                    f.extend([(p-nx,q-nx,q),(p-nx,q,p)])
    def place(sign,y,r,g):
        x=path(y)+sign*(g+r)
        z=bed(y)-r*rnd(.24,.49)
        granite(x,y,z,r,r*rnd(.828,1.03))
    for sign in [-1,1]:
        for y in np.arange(-5.+sign*2.,119.,7.5):
            place(sign,y,rnd(1.4,3.8),rnd(2.35,4.9))
        for i in range(81):place(sign,rnd(-2.,89.),rnd(.39,1.3),rnd(3.56,8.2))
    for e in [(-1,4.1,1.72,1.62),(1,8.65,1.47,1.74),(-1,14.9,2.38,1.88),(1,23.,2.94,2.263),(-1,26.4,2.56,1.96),(1,36.,2.34,2.87),(-1,39.,1.17,1.54),(1,47.,1.8,2.23),(-1,57.,1.8,1.86),(1,62.4,2.21,2.18),(-1,68.,1.47,2.28)]:place(*e)
    b=mesh('03 / Boulder train',v,f,[m]);b.data.polygons.foreach_set('use_smooth',np.full(len(f),True))
def gorge():
    m=rock();plaster(m)
    boulders(m)
    plants=[]
    for s in [-1,1]:
        y,u=np.meshgrid(np.linspace(-9.,173.,1098),np.r_[np.linspace(-8.,16.,172),np.linspace(16.53,63.,57)])
        a=y*.141+1.89*s;b=u*.142
        cl=fract(a,b,6)
        ledge=fade(u,9.,16.)
        w=(7.28+2.16*cl+2.13*N(.121*a,.57*b)+1.36*fract(a*3.,b*2.21,5)+.157*u+ledge*7.74+.39*np.maximum(0,u-17.))
        z=bed(y)+u+1.58*fract(a*.535,b*.831,4)*ledge
        x=path(y)+s*np.maximum(w,3.11+.166*u)
        grid('01 / Fjell sides',x,y,z,m,flip=s<0)
        for _ in range(196):
            i=int(rnd(140.,193.));j=int(rnd(0.,1018.))
            plants.append((x[i,j],y[i,j],z[i,j]-1.26))
    for i in range(3):
        x,y=np.meshgrid(np.linspace(-610.,610.,383),np.linspace(153.+i*165.,355.+i*194.,138))
        z=(6.+24.*i)+.19*np.abs(x)+(.49+.4*i)*32.*fract(.0194*x,.0164*y,7)+16.*N(x*.067,y*.044)
        z=z*fade(y,153.+i*165.,232.+i*165.)-113.+23.*i+56.*fade(y,152.+i*165.,220.+i*165.)
        grid('02 / High valley',x,y,z,m)
    pine(plain('Black spruce',(.022,.062,.029),0.,.79,.21),plants)

def pine(m,locations):
    leaves=bpy.data.materials.new('Cedar boughs');g=Nodes(leaves)
    n=g.noise(g.node('NewGeometry').outputs['Position'],3.,3,.69)
    a=g.mix(g.remap(n,.326,.663),(.009,.013,.009,1),(.037,.115,.043,1))
    b=g.node('BsdfPrincipled',**{'Base Color':a,'Roughness':.852})
    dist=g.node('CameraData').outputs['View Distance']
    dens=g.sub(1.,g.math('EXPONENT',g.mul(dist,-.0083)))
    mist=g.node('Emission',(.291,.373,.429,1),.628)
    g.arrange(g.node('OutputMaterial',g.node('MixShader',dens,b.outputs[0],mist.outputs[0]).outputs[0]))
    v=[];f=[]
    for x,y,z in locations:
        h=rnd(4.1,11.7);w=rnd(.088,.149)*h
        lean=rnd(-.45,.38)
        for j in range(99):
            t=.02+.957*j/99
            a=2.39996*j+rnd(0.,.32)
            d=w*(1.-t)**.69*rnd(.647,1.414)
            dx=d*cos(a);dy=d*sin(a)
            q=z+t*h
            b=len(v)
            v.append((x+lean*t,y,q));v.append((x+lean*t+dx,y+dy,q-.37*d))
            for k in range(7):
                h1=k/7.;l=(1.-h1)*rnd(.16,.58)
                side=1 if k%2 else -1
                v.append((x+lean*t+h1*dx+dy*l*side,y+h1*dy-dx*l*side,q-.37*d*h1+l*d*.54))
                f.append((b,b+1,b+2+k))
            if j%4==0:
                b=len(v)
                v.extend([(x+lean*t,y-.044,q+.066*h),(x+lean*t,y+.044,q+.066*h),(x+lean*t-.066,y,q-.042*h),(x+lean*t+.066,y,q-.042*h)])
                f.extend([(b,b+1,b+2),(b+1,b+3,b+2)])
    mesh('04 / High trees',v,f,[leaves])
def hydro():
    flow=obj('Rip currents',None)
    for f in range(0,146,4):
        t=(f-.5)/24
        _,y,z=pos(t)
        flow.location=(0.,.806*y+.43*t,z)
        flow.keyframe_insert('location',frame=f)
    m=bpy.data.materials.new('Fresnel • aeration / mineral blue')
    g=Nodes(m)
    uv=g.node('TexCoord');uv.object=flow;p=uv.outputs['Object']
    point=g.vec('MULTIPLY',p,(1.,.621,1.04))
    swell=g.noise(point,1.864,5,.652,.39)
    streak=g.noise(point,7.44,4,.67,.343)
    texture=g.noise(point,32.,2,.58,.127)
    attr=g.node('Attribute');attr.attribute_name='oxygen'
    density=g.add(g.mul(swell,.6),g.add(g.mul(streak,.253),g.mul(texture,.147)))
    density=g.add(density,g.mul(attr.outputs['Fac'],.215))
    foam=g.remap(density,.579,.718)
    b=g.node('Bump',Strength=.473,Distance=.046,Height=streak)
    n=g.node('Bump',Strength=.257,Distance=.016,Height=texture,Normal=b.outputs[0])
    c=g.mix(g.remap(swell,.24,.79),(.001,.014,.024,1),(.033,.236,.226,1))
    milk=g.mix(g.remap(streak,.243,.65),(.209,.381,.404,1),(1.,1.,1.,1))
    base=g.mix(foam,c,milk)
    emit=g.mix(foam,(.007,.079,.079,1),(.76,.823,.864,1))
    wash=g.node('BsdfPrincipled',**{'Base Color':base,'Roughness':g.add(.117,g.mul(foam,.518)),'Metallic':g.mul(.425,g.sub(1.,foam)),'IOR':1.345,'Normal':n.outputs[0],'Emission Color':emit,'Emission Strength':.143})
    g.arrange(g.node('OutputMaterial',wash.outputs[0]))
    # Wave modes with independent phases. Advected detail travels in a faster local current.
    x,y=np.meshgrid(np.sinh(np.linspace(-2.345,2.345,165))*3.14,np.r_[np.arange(-5.,76.,.091),np.arange(76.,135.,.286)])
    x+=path(y)
    drop=fade(y,21.,28.)*(1.-fade(y,28.,35.))
    standing=.356*fract(x*.376,y*.414,4)+.082*fract(x*1.6,y*1.55,4)
    h=standing*(1.-drop*.64)+lip(y)*(.87+.266*np.cos(x*1.56+.78))+.061*fract(x*3.33,y*2.45,2)
    h+=.53*np.exp(-((y-10.53)/1.14)**2)+.32*np.exp(-((y-61.)/1.19)**2)
    z=bed(y)+h
    oxygen=np.clip(.5+h*.82+.2*drop+fade(np.abs(x-path(y)),2.,6.)*.32+.23*fract(x*.98,y*.89,4),0,1)
    o=grid('05 / The river',x,y,z,m)
    att=o.data.attributes.new('oxygen','FLOAT','POINT');att.data.foreach_set('value',oxygen.astype('f4').ravel())
    o.shape_key_add(name='Standing wave')
    for j,(w,k,ampl,freq) in enumerate([(.77,1.91,.146,12.4),(-2.8,3.23,.111,19.11),(5.38,5.91,.076,31.3),(-8.33,8.89,.056,35.1)]):
        phase=w*x+k*y+1.77*fract(x*.53,y*.338,3)
        for mode in [0,1]:
            key=o.shape_key_add(name='Travelling wave '+str(j)+' • '+str(mode))
            key.slider_min=-1.;key.slider_max=1.
            amp=ampl*(.76+.27*N(x*.633+j,y*.46)+.193*lip(y))*(1.-drop*.5)
            pts=np.stack([x,y,z+amp*np.cos(phase-mode*pi/2)],axis=2).astype('f4')
            key.data.foreach_set('co',pts.ravel())
            for f in range(-1,147):
                key.value=cos((f-.5)*freq/24.-mode*pi/2)
                key.keyframe_insert('value',frame=f)
def ride(sc):

    sc.render.fps=24;sc.frame_start=1;sc.frame_end=144
    c=bpy.data.cameras.new('Helmet • 12.2mm');c.lens=12.2;c.clip_start=.05;c.clip_end=2025.
    eye=obj('06 / River eye',c);sc.camera=eye
    for f in range(-1,147):
        t=(f-.5)/24;x,y,z=pos(t)
        yaw=np.arctan((path(y+5.)-path(y))*.14-.096*sin(y*.244+.45))
        pitch=-.168-.526*fade(t,2.13,3.13)*(1.-fade(t,3.22,3.84))
        pitch+=.044*sin(1.16*y)+.028*cos(.44*y)+.097*exp(-((t-3.99)*5.63)**2)
        roll=.139*sin(y*.353)+.046*sin(y*.873)+.23*sin((t-3.76)*13.)*exp(-((t-3.76)*2.47)**2)
        eye.location=(x,y,z);eye.rotation_mode='QUATERNION'
        eye.rotation_quaternion=Euler((pi*.5+pitch,0.,-yaw),'XYZ').to_quaternion() @ Euler((0.,0.,roll),'XYZ').to_quaternion()
        eye.keyframe_insert('location',frame=f);eye.keyframe_insert('rotation_quaternion',frame=f)
def build(sc):
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    world(sc);gorge();hydro();ride(sc)
def main():
    parser=argparse.ArgumentParser()
    for n,d in [('width',880),('spp',5)]:parser.add_argument('--'+n,type=int,default=d)
    parser.add_argument('--frames',type=int,nargs='*',default=[])
    parser.add_argument('--dest',default='tests')
    parser.add_argument('--save',action='store_true')
    parser.add_argument('--reload',action='store_true')
    parser.add_argument('--all',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    fn=str(root/'The Narrows.blend')
    if args.reload:bpy.ops.wm.open_mainfile(filepath=fn)
    else:bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    if not args.reload:build(sc)
    sc.render.engine='CYCLES'
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='OPTIX';prefs.refresh_devices()
    for d in prefs.devices:d.use=d.type=='OPTIX'
    sc.cycles.device='GPU';sc.cycles.denoiser='OPTIX'
    sc.render.use_persistent_data=True
    sc.cycles.max_bounces=3;sc.cycles.diffuse_bounces=1;sc.cycles.volume_bounces=1
    sc.cycles.samples=args.spp;sc.cycles.use_denoising=True
    sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.048
    sc.cycles.sample_clamp_indirect=2.8
    sc.render.resolution_x=args.width;sc.render.resolution_y=round(.45*args.width);sc.render.resolution_percentage=100
    sc.render.use_motion_blur=True;sc.render.motion_blur_shutter=.212
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB';sc.render.image_settings.compression=9
    sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=.067
    pose=[]
    for f in range(0,145):
        sc.frame_set(f)
        pose.append(np.array(sc.camera.matrix_world).copy())
    np.save('rig.npy',np.array(pose))
    sc.render.filepath='//frames/'
    if args.save:
        bpy.context.preferences.filepaths.save_version=0
        sc.frame_set(1)
        bpy.ops.wm.save_as_mainfile(filepath=fn,compress=True)
    dest=root/args.dest;dest.mkdir(exist_ok=True,parents=True)
    clock=time.time()
    for i in (range(1,145) if args.all else args.frames):
        frame=dest/f'{i:04d}.png'
        if args.all and frame.exists():continue
        sc.frame_set(i);sc.render.filepath=str(frame)
        bpy.ops.render.render(write_still=True)
        print('frame',i,'elapsed',round(time.time()-clock,2),flush=True)
main()
