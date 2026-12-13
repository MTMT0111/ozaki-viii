import numpy as np,bpy,math
from numpy import sin,cos,sqrt,abs,arctan2,pi,maximum
from mathutils import Vector
import matter
rng=np.random.default_rng(259)
lut=rng.random((512,512))*2.-1.
def smooth(a):
    p=np.clip(a,0.,1.);return p*p*(3.-2.*p)
def mix(a,b,q):return a+(b-a)*q
def noise(x,y):
    i=np.floor(x).astype('i4');j=np.floor(y).astype('i4')
    s=smooth(x-i);t=smooth(y-j)
    return mix(mix(lut[j&511,i&511],lut[j&511,(i+1)&511],s),mix(lut[(j+1)&511,i&511],lut[(j+1)&511,(i+1)&511],s),t)
def fb(x,y,octaves=5,ridge=False):
    s=0;w=1.
    for i in range(octaves):
        a=noise(x,y);s+=w*(.5-abs(a) if ridge else a);w*=.545
        x,y=1.541*x+1.337*y+63.71,-1.337*x+1.541*y-18.113
    return s
def mesh(label,x,y,z,mat,attr=None,flip=False):
    x,y,z=np.broadcast_arrays(x,y,z)
    m,n=z.shape
    a=np.arange(m*n,dtype='i4').reshape((m,n))[:-1,:-1]
    tri=np.stack((a,a+1,a+n+1,a,a+n+1,a+n),-1).reshape((-1,3))
    if flip:tri=tri[:,::-1]
    grid=bpy.data.meshes.new(label)
    grid.vertices.add(m*n);grid.vertices.foreach_set('co',np.stack((x,y,z),axis=2).astype('f4').ravel())
    grid.loops.add(tri.size);grid.loops.foreach_set('vertex_index',tri.ravel())
    grid.polygons.add(len(tri));grid.polygons.foreach_set('loop_start',np.arange(0,tri.size,3,dtype='i4'))
    grid.polygons.foreach_set('use_smooth',np.ones(len(tri),bool))
    grid.update(calc_edges=True)
    if attr is not None:grid.attributes.new('coast','FLOAT','POINT').data.foreach_set('value',attr.astype('f4').ravel())
    grid.materials.append(mat)
    ob=bpy.data.objects.new(label,grid);bpy.context.collection.objects.link(ob)
    return ob
coast=[]
def stack(mat,x0,y0,r,aspect,height,quality,seed):
    coast.append((x0,y0,r*1.1,r*aspect*1.1))
    a,v=np.meshgrid(np.linspace(0,2*pi,quality+1),np.r_[np.linspace(-.111,.975,quality),np.linspace(.978,1.,max(5,quality//6))])
    h=np.minimum(v,.978)
    u=np.maximum(0.,v-.978)/.022
    xx=cos(a)*r;yy=sin(a)*r
    sc=min(1.,18./r)
    t=x0*.27+y0*.17
    blade=fb(xx*.157*sc+t,yy*.159*sc+seed,4,True)
    z=height*h+height*(.067*fb(xx*.062*sc,yy*.052*sc+seed,3)+.083*sin(a+seed))*smooth((v-.46)/.44)*(1.-u)
    strat=fb((xx*.26+yy*.17)*sc+seed,(z*.387+.137*xx)*sc,5,True)
    rift=fb((xx*.25+.51*yy)*sc+t,z*.094*sc+t,5)
    taper=1.058-.457*h+.072*sin(h*8.+t)+.075*blade
    contour=taper+.095*blade+.119*rift+.094*strat+noise(z*1.72,yy*.44)*.015
    radius=contour*(1.-u)*mix(1.-h**2*.376,1.,sc)
    x=x0+radius*xx+r*h*.186*sin(seed*2.)
    y=y0+radius*yy*aspect+r*h*.21*cos(seed)
    z-=smooth(-h/.085)*4.21
    z+=smooth((v-.921)/.06)*(.044*height*fb(x/np.maximum(.09,.35*r),y/np.maximum(.1,.42*r),4))
    mesh('Wave-cut stack',x,y,z,mat)
def arch(mat):
    # swept vertical squared oval making a single eroded bridge
    a,t=np.meshgrid(np.linspace(0.,2*pi,211),np.linspace(-.087,pi+.087,320))
    sx=np.sign(cos(t))*abs(cos(t))**.772;sy=np.sign(sin(t))*abs(sin(t))**.563
    R=12.5+2.82*sin(t*4.+1.44)+2.51*cos(8.*t)
    p=a*2.3+2.*sin(t*7.)
    strata=fb(6.*cos(a)+t*18.,sy*32.+.42*sin(a),5,True)
    rough=fb(3.*sin(a)+t*7.3,cos(a)*6.4+sy*4.13,5)
    rho=R*(1.+.083*rough+.082*strata)
    xx=sx*(51.+rho*cos(a));yy=-1.27*rho*sin(a)
    x=-31.+xx*.902+yy*.432
    y=83.+yy*.902-xx*.432
    z=sy*(113.+rho*cos(a))+.13*xx+strata*.941
    mesh('The great vault',x,y,z,mat,flip=True)
    for s in [1,-1]:coast.append((-31.+s*.902*51,83.-s*.432*51,16.,19.))
def lip(mat):
    # close bare rim, textured at centimetre scale
    x,v=np.meshgrid(np.sinh(np.linspace(-4.,4.,568)),np.r_[np.linspace(-15,-.76,76),np.linspace(-.742,0.,129),np.linspace(.01,.281,39),np.linspace(.31,3.,56),np.linspace(3.08,15.,55),np.linspace(15.6,168.,113)])
    y=np.minimum(v,0.)
    down=np.maximum(v,0.)
    ripple=fb(x*.22+14.,down*.192+3.1)+.811*fb(x*.11+7.,down*.067)
    edge=.881*fb(x*.78,down*.35,5,True)+.15*noise(x*6.,down*4.)-.1
    edge+=.43*fb(x*.173,down*.378,5)
    edge*=.43+3.*smooth(abs(x)/16.)+1.32*smooth(down/5.)
    edge+=1.68*smooth(down/26.)*ripple
    y+=edge*(.32+.68*smooth((v+1.84)/1.84))
    z=147.852-down+.034*fb(x*3.72,y*4.53)+.028*fb(9.*x+3.,y*7.45,4,True)+.012*fb(19.*x,23.*y,4,True)
    z+=.436*smooth(abs(x)/3.65)*fb(x*.41,y*.38)+.108*fb(.632*x,.88*y)
    mesh('Departure ledge',x,y,z,mat)
def water():
    u=np.r_[np.linspace(0.,29.,157),np.geomspace(29.35,131.,111),np.geomspace(135.,8100.,92)]
    v=np.r_[np.linspace(-102.,-13.,86),np.linspace(-12.74,65.,419),np.geomspace(65.6,351.,109),np.geomspace(363.,9300.,93)]
    x,y=np.meshgrid(np.r_[-u[:0:-1],u],v)
    dist=y+1.32
    for px,py,rx,ry in coast:dist=np.minimum(dist,(np.hypot((x-px)/rx,(y-py)/ry)-1.)*rx)
    z=.17*sin(y*.87+.92*noise(x*.238,y*.139)+.369*x)+.47*fb(x*.148, y*.196,5)
    z+=.122*fb(.88*x+.79*y,y*1.25,4,True)+.23*sin(.432*x-.167*y)
    z+=smooth((12.-dist)/13.)*.662*fb(x*.358,y*.54,4)
    mesh('Sea • surface elevations',x,y,z,matter.sea(),dist)
def build():
    mat=matter.limestone()
    lip(mat);arch(mat)
    for i,(x,y,r,k,h,q) in enumerate([
        (-26.,6.,12.,1.2,109.,155),(26.,7.,14.,.96,95.,179),
        (-24.,42.,6.,.93,35.,106),(14.,35.,5.,1.18,31.,94),
        (-11.,23.,3.,1.18,8.,41),(10.,13.,2.5,1.26,8.,49),
        (-35.,51.,9.2,1.27,18.,106),(54.,61.,17.,1.28,124.,193),
        (37.,56.,8.,1.08,51.,85),(68.,23.,23.,1.13,177.,103),
        (-63.,39.,20.,.81,119.,148),
        (74.,127.,25.,1.18,131.,121),(58.,119.,11.,1.4,74.,74),
        (73.,216.,21.,1.4,74.,91),(-46.,287.,32.,1.18,81.,74),
        (104.,428.,24.,1.8,61.,61),(253.,492.,46.,1.01,42.,85),(236.,866.,153.,1.6,143.,76),(-255.,616.,112.,1.12,116.,96),(-443.,513.,91.,1.12,136.,94),(-114.,218.,54.,1.15,121.,91)
    ]):stack(mat,x,y,r,k,h,q,12.+i*.772)
    for i in range(39):
        a=1 if i%2==1 else -1
        stack(mat,a*rng.uniform(9.,41.),rng.uniform(5.,79.),rng.uniform(.38,2.81),rng.uniform(.5,1.47),rng.uniform(.51,6.3),20,rng.random()*99.)
    water()
