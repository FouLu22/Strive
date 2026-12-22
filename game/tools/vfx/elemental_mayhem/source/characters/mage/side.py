from keys import BOB,SWING
from rig import *
import sys as _s
S=globals().get('SHEET') if globals().get('SHEET') is not None else None
# The west drawing sits a little lower and further back than the east one: masks are written for east and looked up through this map.
WEST=bool(globals().get('WEST'))
if WEST:
    X0,Y0=X,Y; Y=np.interp(Y0,[0,7,195,227,272,300,330,400],[0,0,188,221,267,298,330,400]); X=X0+np.interp(Y0,[0,272,310,400],[2,2,FOOT,FOOT])
    _p=poly
    def poly(pts):
        q=np.zeros(X.shape,bool)
        for (xa,ya),(xb,yb) in zip(pts,pts[1:]+pts[:1]):
            c=(ya>Y+.01)!=(yb>Y+.01)
            if ya!=yb: q^=c&(X<(xb-xa)*(Y+.01-ya)/(yb-ya)+xa)
        return q
    row=lambda y:int(round(np.interp(y,[0,188,221,267,298,330,400],[0,195,227,272,300,330,400]))); DX=-2
else: _p=poly; row=lambda y:y; DX=0; X0,Y0=X,Y
NAVY=np.array([62,62,112,255]); NAVD=np.array([42,41,78,255]); INK=np.array([6,5,12,255])
# ---- parts -------------------------------------------------------------
ARM=poly([(166,160),(172,154),(188,154),(195,162),(197,178),(196,189),(191,191),(191,213),(195,215),(195,237),(199,243),(198,259),(194,266),(186,270),(177,268),(172,261),(172,245),(175,239),(172,227),(171,214),(173,213),(173,190),(167,190),(165,182),(167,170)])
COL=poly([(151,134),(190,134),(206,157),(204,163),(196,160),(188,155),(180,153),(172,155),(166,162),(161,170),(149,166)])
STR=poly([(196,132),(204,132),(211,135),(220,143),(229,156),(231,172),(226,186),(216,187),(217,177),(219,168),(213,155),(204,145),(194,136)])
if WEST:
    COL|=_p([(186,131),(193,131),(200,146),(207,159),(208,178),(202,183),(198,174),(196,161),(190,150)]); STR=_p([(209,140),(216,141),(222,150),(234,160),(241,172),(241,190),(230,199),(225,197),(231,186),(230,174),(221,163),(212,154),(208,147)])
SASH=poly([(211,221),(216,221),(222,235),(231,268),(235,297),(229,306),(223,316),(219,312),(219,303),(211,316),(206,313),(208,296),(212,280),(214,250)])
HEM=[(133,317),(140,313),(150,307),(163,300),(180,293),(196,286),(206,274),(212,258),(214,240),(214,221)]
COAT=poly([(172,221)]+[(214,221)]+HEM[::-1]+[(133,298),(142,274),(155,245)])
LIN=poly([(140,314),(150,308),(160,301),(158,318),(154,330),(147,328),(139,319)])
TAIL=(S[...,3]>0)&(((X<139)&(Y<152))|((X<152)&(Y>=152)&(Y<262)&~COAT))      # ponytail and scarf ends, bent by one continuous field
LEG=(S[...,3]>0)&(Y>=296)&((X<212)|(Y>340))&~LIN&~COAT&~SASH
BODY=(S[...,3]>0)&~LEG&~SASH&~COAT&~LIN&~STR&~ARM&~((Y>222)&(X>150))

arm=cut(S,ARM); col=cut(S,COL&(S[...,3]>0)&~ARM|(COL&(S[...,0]>S[...,2]+25))); strand=cut(S,STR); sash=cut(S,SASH); lin=cut(S,LIN)
B_R=S[...,2].astype(int)-S[...,0]
arm[(B_R>10)&(Y>192)]=0
def specks(a,n=14):
    from scipy import ndimage as nd
    l,k=nd.label(a[...,3]>0,np.ones((3,3))); z=nd.sum(a[...,3]>0,l,range(1,k+1)); a[np.isin(l,[i+1 for i in range(k) if z[i]<n])]=0; return a
strand[(Y>183)&(not WEST)]=0; specks(arm); specks(strand)
AR=ARM.copy()
for _ in range(5): p_=np.pad(AR,1); AR=p_[:-2,1:-1]|p_[2:,1:-1]|p_[1:-1,:-2]|p_[1:-1,2:]|AR
# body behind the arm: cloth, then the two gold belts carried round the back
body=cut(S,BODY)
back=poly([(164,158),(200,158),(203,190),(198,223),(172,223),(174,207),(170,196),(163,186)])
body[(Y>191)&(X<176)&(X>160)&(S[...,0]<S[...,2]+30)]=0; body[(X>(226 if WEST else 216))&(Y>172)]=0; body[(X>211)&(Y>132)&(Y<153)&(not WEST)]=0
f=back&(ARM|(AR&(S[...,:3].max(2)<75)&(Y<192)&(X>180)&(X<203)&(Y>164))); body[f]=NAVD; body[f&(X>190-(Y-160)*.12+np.sin(Y*.4)*1.2)&(Y<188)]=NAVY
for y in range(row(193),row(224)):
    for x in range(168+DX,201+DX):
        body[y,x]=S[y,min(201+DX+(200+DX-x)//3,209+DX)]
body[(Y>190)&(Y<193)&(X>166)&(X<201)]=INK
bk_=np.interp(Y,[186,192,199,208,216,225],[163,167.5,171.5,173,172,169])                        # the small of her back, a soft curve instead of a straight cut
z_=(Y>=190)&(Y<224.5)&(X>158)&(X<190)&(S[...,0].astype(int)<S[...,2]+60)|((Y>=190)&(Y<224.5)&(X>164)&(X<190)); body[z_&(X<bk_-2)]=0; body[z_&(X>=bk_-2)&(X<bk_)]=INK
specks(body,30)
# coat behind the arm
coat=cut(S,COAT&(S[...,3]>0))
hole=COAT&(ARM|(AR&(S[...,0]<S[...,2]+18)&(S[...,:3].max(2)<96)&(X>166)&poly([(166,218),(208,218),(206,240),(200,262),(192,271),(166,276)])))
for y in range(row(221),row(272)):
    xs=np.nonzero(hole[y])[0]
    if len(xs)==0: continue
    a,b=xs.min(),xs.max(); la=S[y,max(a-5,0)]; rb=S[y,min(b+4,W-1)]
    if la[3]==0 or la[:3].max()<45: la=NAVD
    if rb[0]>rb[2] or rb[:3].max()<45: rb=NAVY
    m=187+DX-(y-row(221))*.55+np.sin(y*.45)*1.2
    for x in xs: coat[y,x]=la if x<m else rb
coat[hole&(coat[...,3]>0)&(np.abs(coat[...,:3].astype(int)-NAVY[:3]).max(2)<14)]=NAVY
coat[(X>166)&(X<204)&(Y>255)&(Y<277)&(coat[...,3]>0)&(coat[...,0]>coat[...,2].astype(int)+6)&(coat[...,0]<150)&(coat[...,0]>50)]=NAVY
# inside of the coat, seen when the legs part
inner=np.zeros_like(S); m=poly([(176,224),(214,224),(222,270),(224,292),(210,300),(196,309),(180,312),(160,318),(150,316),(146,300),(158,262)])
inner[m]=(74,36,88,255); inner[m&poly([(176,224),(214,224),(222,268),(200,290),(170,296),(146,300),(158,262)])]=(46,26,62,255); outline(inner,where=Y>270)
# one complete leg: the sheet shows it from mid-thigh down, the hidden upper part repeats the cloth above the knee
leg=np.zeros_like(S)
K=LEG&((X>=166)|(Y<328))&((X>=168.5)|(Y<330)); leg[K]=S[K]
for y in range(row(226),300):
    t=(y-226)/74.; lo,hi=170-8*t,203+5*t
    for x in range(int(lo),int(hi)+1):
        u=(x-lo)/(hi-lo); sx=int(162+u*46); q=S[301+(y%4),np.clip(sx,163,205)]; leg[y,x]=q
leg=cut(leg,leg[...,3]>0); specks(leg,40); outline(leg,where=(Y<328)); outline(leg,where=(X<174)&(Y>326))
leg_far=tint(leg,(.66,.64,.74)); arm_far=tint(arm,(.68,.64,.74))

