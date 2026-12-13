import numpy as np,bpy,math
from numpy import sin,cos,sqrt,abs,arctan2,pi,maximum
from mathutils import Vector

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
    if attr is not None:grid.attributes.new('pack','FLOAT','POINT').data.foreach_set('value',attr.astype('f4').ravel())
    grid.materials.append(mat)
    ob=bpy.data.objects.new(label,grid);bpy.context.collection.objects.link(ob)
    return ob

from pathlib import Path
def axis(y):return .18*sin(y*.58)+.39*sin(y*.18)
def terrain(x,y,h):
    r=sqrt(x*x+y*y)
    i=x/16.+2047.5;j=y/16.+2047.5
    u=np.floor(i).astype('i4');v=np.floor(j).astype('i4')
    height=mix(mix(h[v,u],h[v,u+1],i-u),mix(h[v+1,u],h[v+1,u+1],i-u),j-v)
    far=(height-8270.)*1.26
    bend=17.*noise(x*.0112,y*.0133)
    far+=28.*fb((x+bend)/109.,(y+bend)/132.,5,True)+7.41*fb(x/14.,y/18.,4,True)
    far-=np.minimum(446.,abs(x)*1.65)*np.exp(-.00131*r)
    close=x-axis(y)
    ax=abs(close)
    u=1.+.113*abs(y)
    steps=.78*y+1.55*smooth((y-3.)/3.56)+2.1*smooth((y-6.3)/3.1)+1.35*sin(.33*y)-1.73*smooth((-y-2.)/5.9)
    steps=steps+.097*smooth(ax/.33)-.038*sin(y*14.96+noise(y*.89,x*1.23)*.68)+.038*noise(y*5.313,x*3.47)
    jag=smooth((ax/u-.196)/1.11)
    rib=fb(close/u*.713,y/u*.874,5,True)
    slab=fb(x*1.33,y*1.03,4,True)
    lip=.618+.063*abs(y)+.104*noise(x*.964,y*.879)+.08*rib
    face=maximum(ax-lip,0.)
    cliff=face*np.where(x>.0,3.625,2.51)
    block=u*(rib*.384+.214*slab)
    ridge=steps-cliff-.117*ax+block*(jag*2.08+.139)
    ridge+=jag*maximum(0.,1.-abs(close/u+1.13))*(.798+u*.725)
    ridge+=jag*.193*fb(x*2.71,y*2.1,4)
    near=mix(ridge,far,smooth((r-17.)/347.))
    # Irregular, staggered boot impressions and a wind lip
    k=np.floor(y/.42)
    qx=close-.094*(2.*np.mod(k,2.)-1.)-.033*noise(k,3.)
    qy=np.mod(y,.42)-.211
    w=np.hypot((qx+.021*sin(k*6.03))/.078,qy/.134)
    near+=.022*noise(12.*x,y*17.)+.021*fine(x,y)
    near-=.042*(1-smooth((w-.64)/.56))
    near+=.012*np.exp(-((w-1.24)*5.64)**2)
    packed=(1.-smooth((ax-.288)/.324))*(1.-smooth((r-6.)/10.))
    return near,packed
def fine(x,y):return fb(x*16.2,y*24.61,3)
def surface():
    import shading
    # Variable resolution. Near sampling ~1 cm, terrain height data at 16 m
    x=np.r_[np.linspace(.0,1.31,132),np.geomspace(1.327,35.,168),np.geomspace(35.8,32000.,298)]
    y=np.r_[np.linspace(.0,3.16,220),np.geomspace(3.194,41.,119),np.geomspace(42.,32000.,304)]
    x=np.r_[-x[:0:-1],x];y=np.r_[-y[:0:-1],y]
    h=np.load('summit.npy')
    parts=[terrain(x[None,:],section[:,None],h) for section in np.array_split(y,20)]
    z=np.vstack([a[0] for a in parts]);cover=np.vstack([a[1] for a in parts])
    mesh('Khumbu • southeast ridge',x[None,:],y[:,None],z,shading.ground(),cover)
    def f(px,py):
        i=np.searchsorted(x,px)-1;j=np.searchsorted(y,py)-1
        a=(px-x[i])/(x[i+1]-x[i]);b=(py-y[j])/(y[j+1]-y[j])
        return z[j,i]*(1-np.maximum(a,b))+z[j+1,i+1]*np.minimum(a,b)+z[j,i+1]*np.maximum(a-b,0.)+z[j+1,i]*np.maximum(b-a,0.)
    return f
