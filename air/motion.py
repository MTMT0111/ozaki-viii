import numpy as np
from math import sin,cos,pi,exp
focal=12.54
def ramp(t,a,b):
    u=min(1,max(0,(t-a)/(b-a)));return u*u*(3-2*u)
def pose(t):
    R=lambda a,b:ramp(t,a,b)
    vib=.008*(1-R(2.54,3.5))+.006
    dt=max(t-2.73,0.)
    # In aircraft coordinates the slipstream moves aft. In freefall we are beneath an inflating canopy.
    x=.29-.24*R(.27,2.44)+dt*dt*3.57
    y=-1.64+.77*R(.28,1.98)+.36*R(2.09,2.61)+.52*R(2.55,2.98)+dt*2.37
    z=1.42-.16*R(.72,1.57)+.107*R(1.67,2.29)-.186*R(2.32,2.64)+.184*R(2.62,2.88)-4.904*dt*dt
    bank=-.042+.156*R(.6,2.1)-.35*R(2.29,3.38)+1.061*R(3.29,4.67)-1.316*R(4.85,7.52)+.829*R(7.16,9.6)-.523*R(9.51,10.94)+.157*R(10.91,12.12)
    yaw=-.49+.42*R(.91,1.98)-1.205*R(2.29,3.36)+1.691*R(3.36,5.12)-.607*R(5.85,8.62)+.264*R(8.81,10.15)
    pitch=-.034-.626*R(.92,2.56)+.862*R(2.65,3.35)-1.515*R(3.41,4.74)+.387*R(5.63,7.23)-.338*R(7.71,9.26)
    pitch+=2.554*R(9.31,10.34)-1.686*R(10.62,11.85)
    pitch+=.336*R(9.75,10.45)*(1.-R(10.63,11.13))
    bank+=.104*R(9.75,10.45)*(1.-R(10.63,11.13))*sin(13.3*t)
    yaw+=vib*sin(7.72*t);pitch+=vib*sin(t*12.1)+.014*cos(t*3.7);bank+=.018*sin(t*4.93)
    if t>9:
        # The pilot is stationary in harness coordinates for the second rig
        p=np.array([500.,400.,-.16*exp(-((t-9.96)/.17)**2)])
        yaw+=R(9.06,10.43)*(.051+.064*sin(t*3.7))
    else:p=np.array([x+.008*sin(12.*t),y,z+.011*cos(t*8.82)])
    f=np.array([sin(yaw)*cos(pitch),cos(yaw)*cos(pitch),sin(pitch)])
    a=np.array([cos(yaw),-sin(yaw),0.])
    b=np.cross(a,f)
    basis=np.stack([a*cos(bank)+b*sin(bank),b*cos(bank)-a*sin(bank),-f],1)
    return p,basis
