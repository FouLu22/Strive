import numpy as np
# ---- the eight key poses of Senad's example, read for one leg from its own contact ------------------------------
from scipy.interpolate import PchipInterpolator
def keys(v):
    v=np.array(v,float); f=PchipInterpolator(np.arange(-8,17)/8.,np.r_[v,v,v,v[:1]]); return lambda p:f(p%1)
#            contact down pass  rise | trail  lift  hang  through
FZ  =keys([   46,   17,    0,  -18,   -36,  -37,  -15,   28])            # where the foot is, front to back
FH  =keys([   -4,   -1,    0,    0,     0,    3,    9,    5])            # how high it is off the ground
FP  =keys([   50,    2,    0,   -8,   -42,  -60,  -58,   24])            # foot angle: + toe up, - toe down
TOE =keys([    1,    1,   .1,   .1,    .45,  .9,    1,    1])            # how much of that the toes follow
FX  =keys([    5,    5,    6,   10,    15,   16,   14,    9])            # distance from the centre line
BOB =keys([   5.4,  5.0,  2.6,  3.4,  5.4,  5.0,  2.6,  3.4])
TILT=keys([    1,   .93,  .45,   0,   -1,  -.93, -.45,    0])            # hips against shoulders; + lifts the leading side
SWING=keys([  -1,  -.55,    0,  .5,    1,   .55,    0,  -.5])            # same-side arm: back while its leg leads
