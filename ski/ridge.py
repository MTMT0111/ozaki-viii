"""Geometry fields in metres, +Y along the chute. Everything is generated in world space."""
import numpy as np
from pathlib import Path
from math import pi
from numpy import sin,cos,exp,sqrt
def smooth(x):
    p=np.clip(x,0,1)
    return p*p*(3-2*p)
def ramp(x,a,b):return smooth((x-a)/(b-a))
def power(x):return x*x
def mix(a,b,t):return a+(b-a)*t
lut=np.random.default_rng(1982).random((512,512))*2-1
def noise(x,y):
    i=np.floor(x).astype(np.int32);j=np.floor(y).astype(np.int32)
    a=smooth(x-i);b=smooth(y-j)
    i1=(i+1)&511;j1=(j+1)&511
    i&=511;j&=511
    return mix(mix(lut[j,i],lut[j,i1],a),mix(lut[j1,i],lut[j1,i1],a),b)
def fb(x,y,n=4,ridge=False):
    z=0;w=1
    for k in range(n):
        p=noise(x,y)
        z=z+w*((.5-np.abs(p)) if ridge else p)
        x,y=1.75*x+1.144*y-33.75,-1.144*x+1.75*y-2.23
        w*=.53
    return z
def axis(y):return 1.81*sin(.079*y-.3)+.71*sin(y*.112)
def base(y):
    u=y-9.8
    return -.186*y-.286*(u+sqrt(u*u+1.55))-.48*ramp(y,9,13)+.23*sin(y*.34)+.46*sin(y*.124)+.34*sin(y*.213)
def field(x,y):
    a=x-axis(y)
    r=np.abs(a)
    # wind drifts intruding into the run and a break in grade at the lip
    w=5.8+.72*sin(.195*y+np.sign(a)*2.3)+.38*sin(.565*y)+1.35*cos(y*.077+.5)+4.5*ramp(y,81,107)
    w+=.4*noise(x*.16,y*.24)
    g=base(y)+np.minimum(.018*a*a,4.8)
    g+=.019*noise(.93*x,.39*y)+.029*noise(.62*x,.203*y)+.0054*noise(3*x,.9*y)
    g+=.0048*noise(5.*x,5.*y)+.006*noise(3.75*x+1.65*noise(x*1.4,y*.9),2.5*y)
    e=ramp(r,2.31,5.9)
    g+=e*(.29+.22*fb(x*.49,y*.16)+.45*ramp(r-w,-1.68,-.09))
    # folded rock on either side. displaced stratified ridges with slivers of snow
    cliff=np.maximum(r-w,0.)
    v=.8*fb(.13*x,.21*y,4)
    stratum=(.47*x+.718*y+1.25*v)
    n=fb(.96*x,.64*y,5,True)
    peak=fb(x*.09+8,y*.15,4)
    joint=.34*noise(stratum*3.,.43*x)+.12*noise(stratum*5.2,2*x)
    rock=cliff*(1.34+.43*sin(.21*y+np.sign(x)*.811)+.4*peak)+2.1*v+1.4*n+joint
    rock+=1.72+.73*noise(.63*x,y*.173)
    rock*=ramp(r-w,-.48,.86)
    rock=np.maximum(rock,0.)
    rock+=np.maximum(0.,.6*noise(x*1.76,y*1.68)+.36*noise(x*3.3,y*3.3))**2*ramp(r-w,-1.04,.07)
    g+=rock*(1-ramp(y,70.+np.sign(x)*6,105))*(1-ramp(r,21,39))
    g+=ramp(y,99,260)*(fb(.048*x,.044*y,5,True)*8.+fb(.33*x,.115*y)*1.25)
    return g
def near_grid():
    xx=np.r_[np.linspace(-100,-19,75,endpoint=False),np.linspace(-19,-6,86,endpoint=False),np.linspace(-6,6,193),np.linspace(6,19,87)[1:],np.linspace(19,100,76)[1:]]
    yy=np.r_[np.arange(-7.,123.,.081),np.geomspace(124,494,172)]
    z=np.vstack([field(xx[None,:],a[:,None]) for a in np.array_split(yy,12)])
    return xx,yy,z
def distance_land(path):
    dat=np.load(path)
    # Metric terrain sampled at gradually wider intervals with a continuous triangle mesh.
    ax=np.r_[np.linspace(0.,1350.,183),np.geomspace(1365.,18750.,347)]
    xx=np.r_[-ax[:0:-1],ax]
    yy=np.r_[np.linspace(-1000.,1500.,195,endpoint=False),np.geomspace(1500.,19930.,508)]
    x,y=np.meshgrid(xx,yy)
    a=np.clip(np.rint(2048+x*.109).astype(int),0,4095)
    b=np.clip(np.rint(2048+y*.106).astype(int),0,4095)
    h=dat[b,a].astype(float)
    # Exaggerated ridgelines with the natural waterline retained
    r=np.hypot(x,y)
    h=h*1.34
    h+=ramp(h,19,260)*(78*fb(.0034*x,.0045*y,5,True)+32*fb(x*.014,y*.014,4,True))
    h+=ramp(y,6900,14100)*ramp(h,10,350)*(393.+542.*fb(.00079*x,y*.00085,4,True))
    far=ramp(r,14700.,19200.)
    h+=far*(448*fb(x*.00059,y*.00087,5,True)+174*fb(x*.00092,y*.00081)+.15*y-1695.)
    z=h-1860.
    z=np.minimum(z,mix(-165-.713*y,-249.+.15*y,ramp(r,442,2300)))
    z-=393*ramp(590-r,0,332)
    return xx,yy,z
class Surface:
    # Barycentric interpolation with the exact diagonal used in the Blender mesh.
    def __init__(self,grid):self.x,self.y,self.z=grid
    def __call__(self,x,y):
        i=np.searchsorted(self.x,x)-1;j=np.searchsorted(self.y,y)-1
        a=(x-self.x[i])/(self.x[i+1]-self.x[i]);b=(y-self.y[j])/(self.y[j+1]-self.y[j])
        return self.z[j,i]*(1-np.maximum(a,b))+self.z[j+1,i+1]*np.minimum(a,b)+self.z[j,i+1]*np.maximum(a-b,0.)+self.z[j+1,i]*np.maximum(b-a,0.)
