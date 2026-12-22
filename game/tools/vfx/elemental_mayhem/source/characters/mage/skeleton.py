"""Joint positions and the side-view foot path shared by every view."""
import numpy as np
from rig import rot, smooth
N=16; ST=.6; STEP=38.; HIP=np.array([186.,238.]); KNEE=np.array([186.,304.]); ANK=np.array([183.,362.]); BALL=np.array([206.,385.]); HEEL=np.array([171.,386.])
L1=np.hypot(*(KNEE-HIP)); L2=np.hypot(*(ANK-KNEE))
TH0=np.degrees(np.arctan2(*(KNEE-HIP))); SH0=np.degrees(np.arctan2(*(ANK-KNEE)))
def planted(p):
    g=STEP*(1-2*p/ST); a=0.
    if p<.10: a=11*(1-smooth(p/.10)); c=HEEL
    elif p>.36: a=-40*smooth((p-.36)/.30)/smooth((ST-.36)/.30)*.93; c=BALL
    else: c=ANK
    x,y=rot(ANK[0],ANK[1],c,a); return np.array([x+g,y]),a
def foot(p):
    p%=1
    if p<=ST: return planted(p)
    s=(p-ST)/(1-ST); (A,a0),(B,a1)=planted(ST),planted(0.); v=-2*STEP/ST*(1-ST)
    h=lambda q0,q1,m0,m1:(2*s**3-3*s*s+1)*q0+(s**3-2*s*s+s)*m0+(-2*s**3+3*s*s)*q1+(s**3-s*s)*m1
    return np.array([h(A[0],B[0],v*.7,v*.5), h(A[1],B[1],-14,8)-5*np.sin(np.pi*s)**2]), a0+(a1-a0)*smooth(s*1.12)-6*np.sin(np.pi*s)*(1-s)
SHO=np.array([181.,160.]); ELB=np.array([182.,207.])
