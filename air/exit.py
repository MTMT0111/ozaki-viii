"""Clear to jump. Procedurally built high-wing jump ship and a nine-cell canopy with eighteen chambers."""
import os,sys,bpy,random,numpy as np
from pathlib import Path
from math import sin,cos,pi,radians
from mathutils import Matrix,Vector
here=Path(__file__).resolve().parent
os.chdir(here);sys.path[:0]=[str(here),str(here.parent)]
from studio import *
from motion import pose,focal
sc,eye=init('Side door',focal)
sc.frame_end=288
world(sc,(.53,.741,1.),.63)
sc.view_settings.exposure=.24
emit('Solar key',(1.,.751,.507),5.43,(0,0,9),'SUN',.044,(.552,-.719,-.418))
emit('Rear bounce',(.29,.545,.793),45,(-1.9,-1.74,2.09),'AREA',1.2,(.4,1,-.8))
emit('Practical',(.966,.482,.23),32,(1.88,-1.59,1.89),'AREA',1.6,(-1.,1.,-.9))
red=material('Signal red',(.49,.022,.009),.34)
hull=material('Porcelain enamel',(.775,.769,.734),.33,.348,(17.,.00041))
inner=material('Airframe • zinc chromate',(.148,.194,.188),.58,.371,(24.,.0029))
rail=material('Brushed alloy',(.454,.49,.526),.824,.291,(49.,.0008))
graphite=material('Non-skid',(.067,.078,.085),.42,.624,(88.,.0028))
black=material('Graphite',(.019,.027,.034),.33,.414)
belt=material('Webbing',(.024,.028,.03),.01,.8,(173.,.002))
brass=material('Latches',(.517,.311,.128),.7,.32)
warn=material('Door markings',(.93,.423,.042),.08,.441,(35.,.0012))
ink=material('Stencil',(.93,.887,.788),0.,.41)
navy=material('Livery',(.034,.06,.131),.44,.339)
def box(name,p,d,m,r=0,rot=None):
    x,y,z=[v/2 for v in d]
    vs=[(i*x,j*y,k*z) for k in (-1,1) for j in (-1,1) for i in (-1,1)]
    ob=geo(name,vs,[(0,2,3,1),(4,5,7,6),(0,1,5,4),(3,2,6,7),(1,3,7,5),(2,0,4,6)],m)
    ob.location=p
    if r:
        mod=ob.modifiers.new('Edge roll','BEVEL');mod.width=r;mod.segments=3
    if rot:ob.rotation_euler=rot
    return ob
def rod(p,q,r,m,n=12):
    a,b=Vector(p),Vector(q)
    z=(b-a).length*.5
    vs=[(r*cos(i*pi*2/n),r*sin(i*pi*2/n),k*z) for k in (-1,1) for i in range(n)]
    fs=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
    fs+=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    ob=geo(m.name,vs,fs,m)
    ob.location=(a+b)*.5;ob.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler()
    for i in range(n):ob.data.polygons[i].use_smooth=True
    return ob
def text3(s,p,scale,m,flat=False):
    c=bpy.data.curves.new('Placard','FONT');c.body=s;c.size=scale;c.align_x='CENTER';c.align_y='CENTER'
    c.extrude=.00023
    ob=obj(s,c);ob.location=p;c.materials.append(m)
    if not flat:ob.rotation_euler=(pi/2,0,0)
def wing(y1,y2,x,chord,z,thick,mat):
    vs=[];n=46
    for y in (y1,y2):
        for j in range(n):
            a=2*pi*j/n
            vs.append((x-chord*.5*cos(a),y,z+thick*sin(a)*(1.+.36*cos(a))+.004*(y-y1)))
    fs=[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]
    fs+=[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]
    return geo('Aerofoil',vs,fs,mat,True)
def plane():
    # Forward bulkhead and emergency kit
    box('Bulkhead',(-4.74,-1.43,1.11),(.22,3.51,2.41),graphite,.03)
    for h in range(7):
        box('Bulkhead rail',(-4.606,-1.61,.19+h*.305),(.069,3.13,.045),rail,.009)
    box('Seat frame',(-3.13,-.491,.402),(2.83,.51,.39),black,.045)
    box('Belt bench',(-3.13,-.484,.638),(2.83,.51,.146),belt,.046)
    for j in range(5):
        x=-2.01-.53*j
        box('Seat sling',(x,-.262,1.02),(.434,.08,.684),navy,.024)
        for k in [-1,1]:
            box('Harness',(x+k*.094,-.314,1.116),(.043,.018,.861),belt,.004,(0,.091*k,0))
            box('Buckle',(x+k*.109,-.343,1.032),(.084,.042,.065),rail,.01)
        box('Overhead rail',(x,-1.33,2.16),(.051,2.64,.093),graphite,.008)
    box('Air kit',(-4.51,-.689,1.37),(.288,.551,.542),red,.052)
    box('Cross',(-4.362,-.689,1.37),(.011,.319,.087),ink)
    box('Cross',(-4.361,-.689,1.37),(.011,.089,.31),ink)
    # Floor decks, recessed fastening rails, traction steps
    for i in range(7):
        y=-.235-i*.376
        box('Honeycomb floor',(0,y,-.069),(9.7,.371,.128),graphite,.008)
        for k in range(-8,9):
            rod((k*.19,y,-.006),(k*.19,y,.001),.012,rail,8)
    for i in range(-4,5):
        x=i*.431
        box('Cargo rail',(x,-1.31,.003),(.076,2.295,.014),rail,.0034)
        box('Channel',(x,-1.31,.012),(.021,2.294,.007),black)
        for j in range(18):
            rod((x,-.264-.112*j,.011),(x,-.264-.112*j,.016),.0215,black)
    box('Door sill',(0,-.076,.003),(2.41,.177,.073),rail,.008)
    box('Caution',(0,-.08,.041),(2.36,.098,.004),warn)
    for i in range(-7,8):
        x=i*.149
        geo('Hatch stripe',[(x-.033,-.128,.044),(x+.032,-.128,.044),(x+.104,-.032,.044),(x+.039,-.032,.044)],[(0,1,2,3)],black)
    box('Jump platform',(0,.174,-.143),(2.17,.345,.064),rail,.014)
    for i in range(5):
        box('Tread',(0,.045+i*.066,-.106),(2.12,.042,.019),graphite,.004)
    box('Fuselage',(0,-1.15,-.242),(10,2.38,.277),hull,.085)
    box('Headliner',(0,-1.18,2.328),(11.,2.64,.22),inner,.08)
    box('Head rail',(0,-.10,2.13),(2.62,.217,.228),black,.03)
    for s in [-1,1]:
        box('Shell',(s*3.129,-.018,1.12),(4.,.11,2.27),hull,.04)
        box('Gunwale',(s*3.129,.035,.326),(4.,.019,.245),navy,.005)
        box('Pinstripe',(s*3.129,.035,.525),(4.,.018,.044),red)
        for j in range(5):
            x=(1.5+j*.712)*s
            box('Wall panel',(x,-.093,1.046),(.7,.065,2.11),inner,.023)
            for k in range(4):
                box('Bead',(x,-.129,.32+.443*k),(.52,.036,.044),inner,.012)
            box('Flange',(x-.348,-.146,1.12),(.045,.055,2.26),rail,.005)
            for z in range(12):
                rod((x-.35,-.17,.145*z+.122),(x-.35,-.188,.145*z+.122),.0097,rail,7)
        x=s*1.118
        box('Sealed jamb',(x,-.094,1.016),(.154,.231,2.217),black,.024)
        box('Slide',(x,-.219,1.03),(.091,.053,2.15),rail,.014)
        for i in range(15):
            rod((x,-.242,.124*i+.137),(x,-.252,.124*i+.137),.012,black,6)
        for i in range(3):
            z=.348+i*.578
            box('Latch plate',(s*1.26,-.172,z),(.117,.065,.167),black,.016)
            rod((s*1.26,-.172,z),(s*1.26,-.321,z),.027,rail)
        rod((s*1.26,-.323,.33),(s*1.26,-.323,1.53),.023,brass)
        rod((s*1.26,-.323,.59),(s*1.26,-.323,1.32),.026,warn)
        for j in range(3):
            curve('Air line',[(s*(1.9+.034*j),-.162,.32),(s*(1.91+.034*j),-.17,1.67),(s*(1.713+.034*j),-.17,1.871),(s*1.471,-.171,1.871)],.0121,black)
    rod((-1.25,-.25,1.99),(1.25,-.25,1.99),.028,rail)
    for x in [-.89,-.427,.427,.89]:rod((x-.146,-.25,1.99),(x+.146,-.25,1.99),.032,belt)
    box('Label',(-1.544,-.188,1.055),(.429,.041,.246),red,.015)
    text3('EXIT  >',(-1.544,-.211,1.085),.093,ink)
    text3('CLEAR  OF  DOOR',(-1.544,-.211,.996),.031,ink)
    box('Cue unit',(-1.534,-.178,1.529),(.311,.17,.546),black,.026)
    for j,col in enumerate([(.985,.023,.004),(.018,1.,.176)]):
        z=1.636-.211*j;x=-1.535
        rod((x,-.24,z),(x,-.301,z),.095,rail,36)
        light=material('Jump signal',col,.13,.198)
        sh=light.node_tree.nodes.get('Principled BSDF')
        sh.inputs['Emission Color'].default_value=(*col,1.)
        led=emit('Go' if j else 'Hold',col,11.,(x,-.431,z),'POINT',.125)
        for f in (1,26,27):
            w=1 if j==(f>26) else 0
            sh.inputs['Emission Strength'].default_value=18.*w+.011;sh.inputs['Emission Strength'].keyframe_insert('default_value',frame=f)
            led.data.energy=16.*w;led.data.keyframe_insert('energy',frame=f)
        rod((x,-.296,z),(x,-.326,z),.078,light,40)
        for k in range(-3,4):
            rod((x-.057,-.329,z+.017*k),(x+.057,-.329,z+.017*k),.0024,black)
    box('Fore deck',(-5.09,-1.16,1.19),(.715,2.36,2.37),hull,.308)
    for s in (-1,1):
        box('Side light',(-3.622+s*.65,.061,1.27),(.908,.047,.761),navy,.019)
    box('Lower skin',(-.38,-1.16,-.37),(10.17,2.266,.555),hull,.145)
    # High wing, roll control surfaces, strut and port engine
    wing(-1.22,8.72,-2.28,2.72,2.42,.157,hull)
    wing(8.72,9.45,-2.28,2.69,2.456,.156,red)
    for j in range(11):
        y=.24+j*.827
        rod((-3.34,y,2.294),(-1.24,y,2.367),.008,rail)
    for x,z in [(-1.52,2.312),(-1.29,2.346),(-2.45,2.246)]:rod((x,0,z),(x,8.72,z+.037),.009,rail)
    rod((-1.76,.04,.169),(-2.07,5.67,2.305),.077,hull,24)
    rod((-1.739,.048,.212),(-1.84,2.59,1.168),.026,rail)
    rod((-4.2,2.76,1.734),(-2.17,2.76,1.734),.489,hull,44)
    rod((-4.301,2.76,1.734),(-4.155,2.76,1.734),.506,navy,44)
    rod((-4.711,2.76,1.734),(-4.155,2.76,1.734),.187,rail,32)
    rotor=obj('Propeller',None);rotor.location=(-4.456,2.76,1.734)
    for i in range(3):
        a=i*pi*2/3
        for r,h,l,m in [(.764,1.266,.138,black),(1.385,.105,.132,warn)]:
            o=box('Spinner',(0,-r*sin(a),r*cos(a)),(.044,l,h),m,.019,(a,0,0));o.parent=rotor
    for f in (0,288):
        rotor.rotation_euler[0]=5.17*f;rotor.keyframe_insert('rotation_euler',frame=f)
    rod((-.808,.194,-.463),(-.808,.194,-.114),.035,rail)
    rod((.808,.194,-.463),(.808,.194,-.114),.035,rail)

def canopy():
    # Triangular load paths distribute riser tension between the nose and aft groups.
    # The lower and upper skins join at the tail and remain open at the leading edge.
    mid=np.array([500.,400.,0.])
    fabric=[]
    for col in [(.911,.138,.021),(.776,.753,.71),(.018,.03,.047),(.909,.332,.012),(.386,.043,.009)]:
        m=material('Silicone coated ripstop',col,.01,.54)
        sh=m.node_tree.nodes['Principled BSDF']
        sh.inputs['Sheen Weight'].default_value=.18
        nt=m.node_tree
        at=nt.nodes.new('ShaderNodeAttribute');at.attribute_name='Folds';at.location=(-664,87)
        mult=nt.nodes.new('ShaderNodeVectorMath');mult.operation='MULTIPLY';mult.inputs[1].default_value=col;mult.location=(-424,85)
        nt.links.new(at.outputs['Fac'],mult.inputs[0])
        nt.links.new(mult.outputs[0],sh.inputs['Base Color'])
        nt.links.new(mult.outputs[0],sh.inputs['Emission Color'])
        sh.inputs['Emission Strength'].default_value=.285
        tx=nt.nodes.new('ShaderNodeTexNoise');tx.inputs['Scale'].default_value=28;tx.inputs['Detail'].default_value=5;tx.location=(-640,-262)
        bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.445;bp.inputs['Distance'].default_value=.042;bp.location=(-390,-274)
        nt.links.new(tx.outputs[0],bp.inputs['Height']);nt.links.new(bp.outputs[0],sh.inputs['Normal'])
        fabric.append(m)
    N=18
    seam=material('Overlock',(.261,.117,.043))
    def xyz(x,y,f,cap=0,compression=0.):
        # y=0 is the tail. Individual cells taper at the outer wing.
        k=x/4.32
        arc=6.53-1.52*k*k-.59*k**4+.073*sin(x*2.28+y*.71)-.105*k
        width=3.61-.591*k*k
        h=.527*(1-(1-y)**1.6)+.172*sin(pi*y)
        lobes=(sin(pi*f)**.61)*(.26+.74*y**.32)
        bulge=.111*lobes*(1 if cap else -1)
        tension=.018*sin(48.*f+7*y)*y**3+.012*cos(61*y+4*x)*(.19+abs(f-.5))
        pleat=.022*sin(33.*x+1.14*sin(y*17.))*sin(14.*y+.41*x)
        z=arc+.54*y-.24*(1-y)**2+h*cap+bulge+tension+pleat
        # Gather fabric towards the suspension tabs. Warp is strongest at line stretch.
        t=min(abs(y-row) for row in (.112,.34,.61,.857))
        near=min(f,1-f)
        gather=math.exp(-8.4*t-6.1*near)
        z-=gather*.174*(1.-cap*.8)
        z+=.031*sin((near+.065)/(t+.055)*8.3)*gather+.012*sin(81*x+11*sin(5*y+x))
        z-=compression*(1.41+.89*abs(k)+.26*sin(5*x)+.24*sin(x*21+5*y))
        return (x*(1.-.657*compression),(-.42+y)*width-.437*k*k+compression*.6,z)
    cols=[2,2,1,0,0,1,1,0,4,4,0,1,1,0,0,1,2,2]
    def panel(name,verts,deflated,faces,cs):
        ob=geo(name,verts,faces,None,True)
        for m in fabric:ob.data.materials.append(m)
        for poly,index in zip(ob.data.polygons,cs):poly.material_index=index
        ob.location=mid
        folds=ob.data.attributes.new('Folds','FLOAT','POINT')
        values=[]
        for n in range(len(verts)):
            u=((n//39)%15)/14
            v=(n%39)/38
            e=.62*sin(pi*u)**.59+.406
            e*=.83+.167*sin(pi*v)-.088*cos(v*32+u*2)*abs(u-.5)
            e*=.948-.274*sin(verts[n][0]*.71)
            x=verts[n][0]
            phase=.55*sin(x*16.48+v*7.91)+sin(v*53.7-2.54*x)
            e*=1.+.12*sin(23.6*u+14.*v+phase)+.084*sin(43.*u+v*19.+x*3.5)+.087*cos(53.*v+phase)
            # Doubled cloth at transverse reinforcement tapes and line anchors.
            if n%39 in [3,13,23,33,37]:e*=.72
            if n%39 in [4,13,23,33] and (u<.18 or u>.82):e*=.31
            e*=.82+.31*v+.16*sin(x*1.711+v*3.8)+.04*phase
            values.append(e if len(verts)>24 else .478)
        folds.data.foreach_set('value',np.array(values,dtype='f4'))
        ob.shape_key_add(name='Suspended');k=ob.shape_key_add(name='Snivel')
        k.data.foreach_set('co',np.asarray(deflated,dtype='f4').ravel())
        for frame,v in [(221,1.),(239,1.),(244,.656),(248,.341),(255,.009),(263,.054),(275,0.),(288,.019)]:
            k.value=v;k.keyframe_insert('value',frame=frame)
    for i in range(N):
        vs=[];vs0=[];fs=[];cs=[]
        for cap in (0,1):
            start=len(vs)
            for j in range(15):
                u=j/14;x=.48*(i-9+u)
                for k in range(39):
                    y=k/38
                    vs.append(xyz(x,y,u,cap));vs0.append(xyz(x,y,u,cap,1.))
                    if j*k:
                        a=len(vs)-1
                        fs.append((a-40,a-39,a,a-1) if cap else (a-40,a-1,a,a-39))
                        cs.append((2 if k<2 or k==36 else (3 if k>36 and (2<=i<=15) else cols[i])))
        for j in [0,14]:
            for k in range(38):
                a=j*39+k;b=a+585
                fs.append((a,a+1,b+1,b));cs.append(2 if (i in [0,17]) else 4)
        panel('Pressure cell %02d'%(i+1),vs,vs0,fs,cs)
    def line(a,b,c,d,r=0.0022):
        r1=np.array([0.,r,0.]);r2=np.array([r,0.,0.])
        def pipe(P,Q):return [v+k for v in (P,Q) for k in (r1,r2,-r1,-r2)]
        panel('Load line',pipe(a,b),pipe(c,d),[(i,(i+1)%4,4+(i+1)%4,i+4) for i in range(4)],[1]*4)
    for s in (-1,1):
        for h in [-1,1]:
            b=np.array([.412*s,.097+.079*h,-.524])
            top=np.array([.436*s,.317+.109*h,.643])
            for w,d,col in [(.046,.01,belt),(.028,.0107,graphite)]:
                strap=box('Type 8 webbing',mid+(top+b)*.5,(w,d,np.linalg.norm(top-b)),col,.004)
                strap.rotation_euler=Vector(top-b).to_track_quat('Z','Y').to_euler()
            for u in [0,.042,.089]:
                box('Stainless link',mid+top+(0.,0.,u),(.057,.024,.009),rail,.004)
            for k in range(4):
                group=[]
                for cell in [k*2+1,k*2+2]:
                    for row in ([.112,.34] if h<0 else [.61,.857]):
                        x=s*cell*.48
                        group.append((np.array(xyz(x,row,0)),np.array(xyz(x,row,0,0,1.))))
                t0=np.mean([v for v,v0 in group],0)
                t1=np.mean([v0 for v,v0 in group],0)
                a=top*.49+t0*.51;b=top*.49+t1*.51
                line(top,a,top,b,.0031)
                for p,q in group:line(a,p,b,q)
            if h<0:
                a=np.array(xyz(s*4.32,.021,0));b=np.array(xyz(s*4.32,.021,0,0,1.))
                line(top,a,top,b,.0025)
        loop=mid+np.array([s*.461,.311,.178])
        curve('Control loop',[loop,loop+np.array([s*.06,.014,-.031]),loop+np.array([s*.079,.066,-.134]),loop+np.array([0,.05,-.145]),loop],.014,warn)
        for z in [-.013,.039]:
            box('Loop keeper',loop+(0,0,z),(.074,.045,.017),brass,.0038)
plane()
# engine nacelle, inspection panels, frame bolts and cowl vents
for x,r in [(-2.16,.451),(-2.04,.398),(-1.93,.343),(-1.86,.254)]:
    rod((x-.13,2.76,1.734),(x,2.76,1.734),r,navy if r<.4 else rail,44)
rod((-1.856,2.76,1.734),(-1.846,2.76,1.734),.183,black,48)
for j in range(8):
    box('Louvre',(-1.834,2.76,1.619+.032*j),(.025,.248,.012),graphite,.004)
for i in range(28):
    x=-1.37-.131*i
    for h in [.09,.778,1.818]:
        rod((x,.024,h),(x,.049,h),.008,rail,8)
for x in (-1.74,-2.46,-3.56,-4.36):box('Lap seam',(x,.039,1.067),(.011,.014,2.08),rail)
canopy()
for i in range(0,290):key(eye,i,*pose((i-.5)/24))
args=[int(v) for v in sys.argv[sys.argv.index('--')+1:]]
execute(sc,'Green Light',args or list(range(1,98))+list(range(226,289)),bool(args),980 if args else 1920,6 if args else 17)
