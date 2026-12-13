"""Third descent: El Pozo del Sol, an invented Karst BASE site. Blender 5.2 + NumPy."""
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
SUN=Vector((.236,.139,1.)).normalized()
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
    sky=g.mix(g.remap(h,.0,.895),(1.3,1.,.705,1),(.235,.457,.71,1))
    f=g.noise(g.vec('MULTIPLY',d,(4.,3.,7.)),2.,4.4,.67,.47)
    sky=g.mix(g.remap(f,.42,.67),sky,(1.3,1.32,1.2,1))
    k=g.math('MAXIMUM',0.,g.vec('DOT_PRODUCT',d,SUN))
    j=g.add(g.mul(g.math('POWER',k,96.),4.),g.mul(g.remap(k,.99979,.99992),42.))
    sky=g.vec('ADD',sky,g.vec('MULTIPLY',j,(1.,.785,.448)))
    final=g.mix(g.node('LightPath').outputs[0],(.179,.293,.51,1),sky)
    g.arrange(g.node('OutputWorld',g.node('Background',final,1.45).outputs[0]))
    lm=bpy.data.lights.new('Slant sun','SUN');lm.energy=4.92;lm.color=(1.,.733,.489);lm.angle= .027
    sun=obj('High shaft',lm);sun.rotation_euler=(-SUN).to_track_quat('-Z','Y').to_euler()
def rock():
    m=bpy.data.materials.new('Dissolution • damp limestone');g=Nodes(m)
    geo=g.node('NewGeometry');p=geo.outputs['Position'];z=g.split(p)[2];n=g.split(geo.outputs['Normal'])[2]
    streak=g.noise(g.vec('MULTIPLY',p,(1.,1.,.153)),.376,5,.678,.26)
    strata=g.noise(g.vec('MULTIPLY',p,(.41,.72,4.2)),1.69,5,.673,.13)
    algae=g.noise(p,.61,6,.707,.145)
    grit=g.noise(p,8.6,3,.6,.038)
    a=g.mix(g.remap(g.add(g.mul(streak,.56),g.mul(strata,.44)),.305,.668),(.018,.015,.011,1),(.547,.469,.374,1))
    moss=g.mix(g.remap(grit,.33,.664),(.015,.038,.009,1),(.157,.275,.053,1))
    close=g.remap(z,-127.,-13.)
    f=g.add(g.mul(close,.12),g.add(g.mul(n,.172),g.add(g.mul(streak,.26),g.mul(algae,.74))))
    lichen=g.remap(f,.641,.704)
    base=g.mix(lichen,a,moss)
    base=g.vec('MULTIPLY',base,g.mix(g.remap(grit,.19,.746),(.22,.27,.27,1),(1.28,1.32,1.4,1)))
    bb=g.node('Bump',Strength=.619,Distance=.086,Height=strata)
    nn=g.node('Bump',Strength=.465,Distance=.054,Height=grit,Normal=bb.outputs[0])
    cold=g.mix(g.remap(z,-170.,-48.),(.028,.163,.195,1),(.046,.156,.279,1))
    fill=g.vec('MULTIPLY',base,cold)
    b=g.node('BsdfPrincipled',**{'Base Color':base,'Roughness':.546,'Normal':nn.outputs[0],'Emission Color':fill,'Emission Strength':.89})
    dist=g.node('CameraData').outputs['View Distance']
    dens=g.sub(1.,g.math('EXPONENT',g.mul(dist,-.005)))
    haze=g.mix(g.remap(z,-120.,-31.),(.024,.063,.078,1),(.062,.113,.183,1))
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
def wall(u,z):
    v=32*np.cos(u);w=38*np.sin(u)
    curvature=2.9*np.sin(u*3+2.1)+2.8*np.sin(u*5-.73)+2.27*np.cos(u*8.)
    m=1.48*N(.391*v+w*.32,z*.032)+1.57*N(.097*v-.167*w,z*.044)
    joint=fract(v*.497+w*.15,.082*z+w*.118,5)
    layer=.13*z+.66*N(.16*v+w*.31,z*.052)
    groove=1.46*np.exp(-np.abs(np.sin(layer*1.621))**.843*4.)
    f=curvature+m+1.346*joint+groove+.544*fract(.89*v-.82*w,.856*z,4)+.47*np.sin(.235*z+.081*v)
    return (34.+f)*np.cos(u),(44.+f)*np.sin(u)
def cavity(s):
    # One continuous mesh rising from the bottom lake and rolling away from the rim.
    nx=960;depth=698
    u,z=np.meshgrid(np.linspace(0,2*pi,nx,endpoint=False),np.r_[np.linspace(-249.,-1.,depth),np.geomspace(.43,270.,108)])
    x,y=wall(u,np.minimum(z,0))
    rim=-3.3+2.36*np.sin(u*4.+.45)+1.91*np.cos(u*6.27)+3.89*np.sin(u)+1.9*fract(np.cos(u)*5.,np.sin(u)*5.)
    rim+=1.38*fract(.52*x,.64*y)
    out=np.maximum(z,0.)
    x+=out*np.cos(u);y+=out*np.sin(u)
    h=np.minimum(z,.0)+rim*fade(z,-32.,0.)+fade(z,0.,48.)*(4.+.042*y+12.*fract(x*.022,y*.021,6)+1.63*fract(x*.19,y*.25))
    vert=np.stack([x,y,h],axis=2).astype('f4')
    a=np.arange(vert.size//3,dtype='i4').reshape(vert.shape[:2])[:-1];b=np.roll(a,-1,axis=1)
    tri=np.stack([a,b+nx,b,a,a+nx,b+nx],axis=2).reshape(-1,3)
    m=bpy.data.meshes.new('Sima • folded and gouged limestone')
    m.vertices.add(nx*len(h));m.vertices.foreach_set('co',vert.ravel())
    m.loops.add(tri.size);m.loops.foreach_set('vertex_index',tri.ravel())
    m.polygons.add(len(tri));m.polygons.foreach_set('loop_start',np.arange(0,tri.size,3,dtype='i4'))
    m.polygons.foreach_set('use_smooth',np.ones(len(tri),bool))
    m.update(calc_edges=True);m.materials.append(rock())
    obj('01  /  Karst caldera',m)
    return vert[depth]
def foliage(top):
    mats=[plain('Thicket '+str(i),c,.0,.615,.15) for i,c in enumerate([(.008,.034,.012),(.023,.071,.022),(.051,.139,.032),(.035,.097,.013),(.097,.203,.048)])]
    verts=[];faces=[];idx=[]
    for i in range(1260):
        base=top[int(rnd(0,len(top)))]
        if base[1]<-19 and abs(base[0])<19.:continue
        c=base+np.array([base[0],base[1],0.])*rnd(0.,.41)
        rad=rnd(.277,.987)
        for j in range(4):
            q=c+rng.normal(0.,rad*.59,3);q[2]+=rad*.3
            size=rnd(.37,1.08)*rad
            b=len(verts);n=6
            verts.append(tuple(q+[0.,0.,size]));verts.append(tuple(q-[0.,0.,size]))
            for k in range(n):
                u=k*2*pi/n
                verts.append(tuple(q+size*rnd(.86,1.26)*np.array([cos(u),sin(u),rnd(-.35,.47)])))
            for k in range(n):
                a=b+2+k;d=b+2+(k+1)%n
                faces.extend([[b,a,d],[b+1,d,a]]);idx.extend([int(rnd(0,5)),0])
            for _ in range(17):
                d=unit(rng.normal(size=3))
                center=q+size*d
                v=np.cross(d,[.1,.15,1.])
                l=rnd(.14,.36)*size
                h=len(verts)
                verts.extend([tuple(center),tuple(center+l*(d+v)),tuple(center+l*(1.61*d+.41)),tuple(center+l*(d-v))])
                faces.extend([[h,h+1,h+2],[h,h+2,h+3]])
                idx.extend([int(rnd(0,5))]*2)
    o=mesh('02  /  Rim vegetation',verts,faces,mats,idx)
    o.data.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
def unit(v):return v/np.linalg.norm(v)
def pool():
    m=bpy.data.materials.new('Cold spring');g=Nodes(m)
    p=g.node('NewGeometry').outputs['Position']
    k=g.noise(p,.071,6,.659,.39)
    cm=g.mix(g.remap(k,.27,.72),(.008,.129,.166,1),(.049,.357,.38,1))
    b=g.node('BsdfPrincipled',**{'Base Color':cm,'Roughness':.29,'Emission Color':cm,'Emission Strength':.35})
    g.arrange(g.node('OutputMaterial',b.outputs[0]))
    bar('03  /  Spring',(0,0,-239),(150,150,2),m)
def timber():
    m=bpy.data.materials.new('Weathered cedar');g=Nodes(m)
    p=g.node('NewGeometry').outputs['Position']
    a=g.noise(g.vec('MULTIPLY',p,(15.,.28,9.)),2.77,5,.627,.34)
    dust=g.noise(p,7.4,5,.671,.18)
    color=g.mix(g.remap(g.add(g.mul(a,.7),g.mul(dust,.3)),.331,.686),(.03,.017,.008,1),(.403,.277,.149,1))
    n=g.node('Bump',Strength=.44,Distance=.004,Height=a)
    b=g.node('BsdfPrincipled',**{'Base Color':color,'Roughness':.58,'Normal':n.outputs[0]})
    g.arrange(g.node('OutputMaterial',b.outputs[0]));return m
def deck():
    wood=timber()
    steel=plain('Weathered steel',(.131,.162,.187),.813,.36)
    bolt=plain('Fasteners',(.43,.435,.418),.87,.341)
    rust=plain('Enamel  /  orange',(.937,.152,.007),.024,.389)
    ivory=plain('Painted legends',(.757,.747,.635))
    black=plain('Non-slip coating',(.041,.035,.023))
    for i in range(10):
        x=(i-4.5)*.231
        bar('Cedar',(x,Y0-6.,-.051),(.223,11.91,.101),wood,.007)
        for j in [.24,1.48,2.72,3.96,5.2]:
            for dx in [-.067,.067]:
                bar('Rivet',(x+dx,Y0-j,.0004),(.026,.026,.006),bolt,.0028)
    bar('Edge member',(0.,Y0-.049,-.089),(2.4,.119,.174),steel,.005)
    for x in [-1.14,1.14]:
        bar('Stringer',(x,Y0-6.,-.12),(.08,12.,.238),steel,.008)
        bar('Stanchion',(x,Y0-3.,.388),(.055,.054,1.36),steel,.007)
        for j in range(3):
            bar('Stanchion',(x,Y0-5.-j*2.,.388),(.055,.054,1.36),steel,.007)
        for h in [.45,1.018]:
            bar('Pipe',(x,Y0-7.,h),(.055,8.1,.054),rust,.008)
        bar('Tread',(x*.921,Y0-1.47,.002),(.094,2.79,.004),rust)
        tube('Brace',[(x,Y0,-.17),(x,Y0-11.,-6.)],.08,steel)
    for y in [-.277,-1.63]:
        bar('Hazard plate',(0.,Y0+y,.002),(2.,.279,.006),black)
        for j in range(-4,5):
            bar('High visibility',(j*.193,Y0+y,.006),(.087,.288,.002),rust,rot=(0.,0.,.469))
    def letter(name,y,size,m):
        f=bpy.data.curves.new(name,'FONT');f.body=name;f.align_x='CENTER';f.align_y='CENTER';f.size=size;f.extrude=.00067
        f.space_character=1.043;f.materials.append(m)
        ob=obj(name,f);ob.location=(0,Y0+y,.003)
    letter('BASE  03',-.753,.41,ivory)
    letter('238 M',-1.21,.251,ivory)
    # A lightly vibrating wind pennant marks the exposed corner.
    tube('Windsock pole',[(1.184,Y0-.196,-.146),(1.184,Y0-.196,1.61)],.019,steel)
    v=[];f=[];ix=[]
    for i in range(22):
        u=i/21.
        for j in [-1,1]:v.append((1.184+u*1.08,Y0-.196+.09*sin(u*9.2),1.46-.16*u+.049*sin(u*8.)+j*.127*(1-u*.69)))
        if i:f.append([2*i-2,2*i-1,2*i+1,2*i]);ix.append(int(i>12 and i<17))
    pennant=mesh('Windsock',v,f,[rust,ivory],ix)
    pennant.shape_key_add(name='Rest');flutter=pennant.shape_key_add(name='Wind')
    for i,p in enumerate(flutter.data):
        k=i/43.;p.co.y-=.174*sin(k*7.6)*k;p.co.z+=.12*sin(k*6.8)*k
    for f in range(0,61,4):flutter.value=.5+.46*sin(.73*f);flutter.keyframe_insert('value',frame=f)
def ride(sc):
    sc.render.fps=24;sc.frame_start=1;sc.frame_end=216
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    c=bpy.data.cameras.new('Helmet • 12.4mm');c.lens=12.4;c.clip_start=.031;c.clip_end=950.
    eye=obj('POV',c);sc.camera=eye
    rig=obj('Risers',None)
    charcoal=plain('Webbing',(.016,.018,.022))
    orange=plain('Dyneema',(.85,.125,.014),0,.4,.09)
    ivory=plain('Lines',(.54,.50,.47))
    steel=plain('Buckles',(.39,.36,.35),.833,.292)
    for sign in [-1,1]:
        center=sign*.398
        for k in (-1,1):
            tube('Webbing',[(center*.735,-.02,-.53),(center,.12,.12),(center*1.12,.204+k*.089,.81)],.015,charcoal,rig)
            tube('Thread',[(center*.735-sign*.013,.004,-.53),(center-sign*.013,.143,.12),(center*1.12-sign*.013,.223+k*.089,.81)],.0035,orange,rig)
            bar('Lock',(center*1.12,.204+k*.089,.823),(.066,.051,.084),steel,.006,parent=rig)
            for i in range(5):tube('Lines',[(center*1.12,.204+k*.089,.856),(sign*(.396363636+.792727273*i),k*.75*1.539-.61,6.109-(1+2*i)**2/121.*1.63-.42*.75**2)],.0091,ivory,rig)
        bar('Handle',(center,.127,.243),(.106,.054,.093),orange,.013,parent=rig)
    v=[];f=[];idx=[]
    for i in range(177):
        u=i/176*2.-1.
        for j in range(17):
            w=j/8.-1.
            v.append((u*4.36,w*1.539-.61,6.1-u*u*1.63-.42*w*w-.155*sin(i*pi/16.)**2))
            if i*j:
                a=i*17+j;f.append([a,a-1,a-18,a-17]);idx.append(0 if abs(u)>.82 else 2 if abs(u)<.27 else 1)
    sail=mesh('Ram-air cells',v,f,[charcoal,orange,ivory],idx,rig)
    sail.data.polygons.foreach_set('use_smooth',np.ones(len(f),bool))
    for i in range(0,177,16):tube('Seams',[v[i*17+k] for k in range(17)],.014,charcoal,rig)
    tube('Hem',[v[i*17+16] for i in range(177)],.026,charcoal,rig)
    tube('Hem',[v[i*17] for i in range(177)],.026,charcoal,rig)
    for frame in range(-1,219):
        t=(frame-.5)/24
        dt=max(0.,t-2.15)
        e=min(dt,5.16)
        x=.054*sin(6.23*t)-3.83*dt+.91*dt*fade(t,7.24,8.93)
        y=Y0-3.69+1.28*min(t,2.15)+.96*fade(t,1.75,2.15)+dt*5.26
        z=1.62+.039*sin(t*12.)-.189*exp(-((t-1.82)*7.)**2)+1.03*e-4.905*e*e
        k=max(dt-e,.0)
        z-=5.*k+44.61*(1.-exp(-5.21*k))/5.21
        pitch=-.367-.436*fade(t,.134,1.71)-.577*fade(t,1.82,3.14)+.54*fade(t,3.5,4.98)-.621*fade(t,5.16,6.78)+2.68*fade(t,7.19,8.64)-.157*fade(t,8.64,9.)+.021*sin(7.14*t)
        yaw=.061*sin(3.27*t)-1.09*fade(t,2.2,4.94)+.97*fade(t,4.95,6.44)+1.29*fade(t,7.25,8.83)
        roll=.029*sin(t*5.43)+.551*fade(t,2.1,3.8)-1.02*fade(t,3.72,5.24)+.814*fade(t,5.39,7.38)-.51*fade(t,7.48,8.6)
        eye.location=(x,y,z);eye.rotation_mode='QUATERNION'
        q=Euler((pi*.5+pitch,0.,-yaw),'XYZ').to_quaternion() @ Euler((0.,0.,roll),'XYZ').to_quaternion()
        if q.dot(eye.rotation_quaternion)<0:q.negate()
        eye.rotation_quaternion=q
        eye.keyframe_insert('location',frame=frame);eye.keyframe_insert('rotation_quaternion',frame=frame)
        rig.location=(x,y-.08,z+4.*(1.-fade(t,7.24,7.65)))
        rig.rotation_euler=(.11*sin(t*7.5),.095*sin(t*5.5),-yaw)
        deployment=.001+.999*fade(t,7.236,7.65)
        rig.scale=(deployment,deployment,.001+.999*fade(t,7.21,7.68))
        for p in ('location','rotation_euler','scale'):rig.keyframe_insert(p,frame=frame)
def mist():
    # Homogeneous media in the shaft allow the actual edge silhouette to cut the sun.
    m=bpy.data.materials.new('Atomized spray')
    g=Nodes(m);fog=g.node('VolumeScatter',Color=(.735,.835,1.,1),Density=.00133,Anisotropy=.495)
    g.arrange(g.node('OutputMaterial',None,fog.outputs[0]))
    bar('04  /  Mist',(0.,0.,-113.),(136.,152.,277.),m)
def flock():
    # A spiral of nesting swifts. Swept wings and forked tails cut across the sun.
    mat=plain('Swift plumage',(.008,.009,.015),.0,.61)
    silver=plain('White throat',(.57,.522,.439),.0,.61)
    for group in range(15):
        verts=[];faces=[];idx=[]
        for i in range(24):
            a=rnd(-.62,2.95)+pi
            r=rnd(7.,27.)
            center=np.array([r*cos(a),r*sin(a),rnd(-132.,-12.)])
            if i<2:center=np.array([rnd(-21.,-9.),rnd(-22.,-9.),rnd(-81.,-37.)])
            w=rnd(.23,.415);curl=rnd(-.46,.56);bank=rnd(-.43,.51)
            rot=np.array(Euler((rnd(-.1,.17),bank,a+pi),'XYZ').to_matrix())
            for k in (-1,1):
                v=[(0,.55,.06),(.13*k,.14,.061),(.068*k,-.21,.13),(.18*k,-.75,.225),(0,-.46,.17),(0,.16,-.122),(.59*k,.4,.14), (1.25*k,-.13,curl),(.52*k,.02,.12)]
                b=len(verts)
                verts.extend((center+np.array(v)@rot.T*w).tolist())
                for j,f in enumerate([(0,1,5),(0,5,4),(0,4,1),(1,2,4),(2,3,4),(2,5,4),(1,5,2),(1,6,2),(6,7,8),(2,6,8)]):
                    faces.append([b+l for l in f]);idx.append(1 if j==0 else 0)
        o=mesh('Swift column',verts,faces,[mat,silver],idx)
        yaw=rnd(-.44,-.32)
        for t in [0,3,6,9]:
            o.location=(0.,0.,(t-5.)*1.69);o.rotation_euler=(0.,0.,yaw*(t-5.))
            o.keyframe_insert('rotation_euler',frame=1+24*t);o.keyframe_insert('location',frame=1+24*t)
def build(sc):
    world(sc)
    top=cavity(sc);foliage(top)
    deck();pool();ride(sc);flock();mist()
def main():
    parser=argparse.ArgumentParser()
    for n,d in [('width',880),('spp',5)]:parser.add_argument('--'+n,type=int,default=d)
    parser.add_argument('--frames',type=int,nargs='*',default=[])
    parser.add_argument('--dest',default='tests')
    parser.add_argument('--save',action='store_true')
    parser.add_argument('--reload',action='store_true')
    parser.add_argument('--all',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    fn=str(root/'Sunshaft.blend')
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
    sc.render.use_motion_blur=True;sc.render.motion_blur_shutter=.174
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB';sc.render.image_settings.compression=9
    sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=.35
    sc.render.filepath='//frames/'
    if args.save:
        bpy.context.preferences.filepaths.save_version=0
        sc.frame_set(1)
        bpy.ops.wm.save_as_mainfile(filepath=fn,compress=True)
    dest=root/args.dest;dest.mkdir(exist_ok=True,parents=True)
    clock=time.time()
    for i in (range(1,217) if args.all else args.frames):
        frame=dest/f'{i:04d}.png'
        if args.all and frame.exists():continue
        sc.frame_set(i);sc.render.filepath=str(frame)
        bpy.ops.render.render(write_still=True)
        print('frame',i,'elapsed',round(time.time()-clock,2),flush=True)
main()
