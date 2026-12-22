"""One solid boot, sized to the sheet's, for every tipped view. Flat steps use the sheet's own pixels instead."""
import numpy as np
from functools import lru_cache
from rig import smooth
H_=21.; P=np.radians(8); CB,SB=np.cos(P),np.sin(P)
LIGHT=np.array([-.45,.66,.60]); LIGHT/=np.linalg.norm(LIGHT); VIEW=np.array([0,-SB,-CB])                 # screen x, up, toward the viewer
UPPER=np.array([(48,28,34),(60,36,41),(88,54,54),(112,69,64),(128,80,72)]); RIM=np.array([(26,16,22),(37,22,28),(48,30,35)]); UNDER=np.array([(58,37,41),(76,50,50),(92,62,57)])
def ell(p,c,r,R=None):
    q=p-np.array(c); q=q if R is None else q@R.T; r=np.array(r); k0=np.linalg.norm(q/r,axis=-1); k1=np.linalg.norm(q/r**2,axis=-1); return k0*(k0-1)/np.maximum(k1,1e-6)
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b*(1-h)+a*h-k*h*(1-h)
def cap(p,a,b,r): a,b=np.array(a,float),np.array(b,float); ab=b-a; h=np.clip((p-a)@ab/(ab@ab),0,1); return np.linalg.norm(p-a-h[...,None]*ab,axis=-1)-r
@lru_cache(None)
def boot3(fx,fz,pitch,toe,side):
    """fx, fz: where she faces (screen right, toward viewer). pitch: + toe up. Returns a patch whose ankle sits at (60,40)."""
    n=np.hypot(fx,fz); yaw=np.arctan2(fx,fz)/1.+np.radians(12)*side; f=np.array([np.sin(yaw),0,np.cos(yaw)]); up=np.array([0,1.,0]); lat=np.cross(up,f)
    def fr(a): return np.stack([lat,up*np.cos(a)-f*np.sin(a),f*np.cos(a)+up*np.sin(a)])
    a=np.radians(pitch); R=fr(a); Rt=fr(a*toe) if pitch<0 else R; ball=np.array([0,-H_,17.])@R
    def sdf(w):
        q=w@R.T; t=(w-ball)@Rt.T                                      # heel frame and toe frame
        d=np.minimum(cap(q,(0,8,-2),(0,-8,-2),11.2),9e3); shaft=cap(w,(0,9,0),(0,-3,0),11.2)
        d=smin(np.maximum(d,q[...,1]-3),shaft,3.); d=smin(d,ell(q,(0,-12,-4),(12.,14,13.5)),4.); d=smin(d,ell(q,(0,-14,8),(12.6,11.5,15)),4.); d=smin(d,ell(t,(0,3.,4),(15.3,12.6,16.5)),4.5)
        d=np.maximum(d,w[...,1]-3.); low=np.where(q[...,2]>17,-t[...,1],-(q[...,1]+H_)); d=np.maximum(d,low); return d,low,q,t
    yy,xx=np.mgrid[0:90,0:120]; o=(xx-60.)[...,None]*np.array([1.,0,0])-(yy-40.)[...,None]*np.array([0,CB,-SB])-VIEW*70; o=o.reshape(-1,3); s=np.zeros(len(o)); hit=np.zeros(len(o),bool); live=np.arange(len(o))
    for _ in range(60):
        d=sdf(o[live]+VIEW*s[live,None])[0]; s[live]+=d*.85; h=d<.05; hit[live[h]]=True; live=live[~h&(s[live]<150)]
        if not len(live): break
    ix=np.nonzero(hit)[0]; w=o[ix]+VIEW*s[ix,None]; d,low,q,t=sdf(w); e=.5; g=np.stack([sdf(w+e*np.eye(3)[i])[0]-sdf(w-e*np.eye(3)[i])[0] for i in range(3)],-1); g/=np.linalg.norm(g,axis=-1)[:,None]+1e-9
    lam=.5+.5*g@LIGHT; rim=np.clip(-(g@VIEW),0,1); v=.52*lam+.80*rim**2-.32; under=(low>-.35); band=(low>-4.2)&~under
    c=UPPER[np.clip((v*5).astype(int),0,4)]; seam=np.abs(t[:,2]+5-.02*q[:,0]**2)<.75; c=np.where((seam&(not (pitch>0 and fz>.9))&(t[:,1]>3)&(q[:,1]<-7)&(q[:,2]>4))[:,None],UPPER[0],c); c=np.where(band[:,None],RIM[np.clip((v*3).astype(int),0,2)],c)
    edge=np.minimum(15.3*np.sqrt(np.clip(1-((q[:,2]-20)/17.)**2,0,1)),99); step=np.abs(q[:,2]-1.5)<1.3; heel=q[:,2]<1.5
    uc=UNDER[np.where(heel,1,2)]; uc=np.where(step[:,None],RIM[1],uc); c=np.where(under[:,None],uc,c)
    col=np.zeros((len(o),4),np.uint8); col[ix,:3]=c; col[ix,3]=255; kind=np.full(len(o),-1); kind[ix]=np.where(under,1,0); C=col.reshape(90,120,4); K=kind.reshape(90,120); on=K>=0
    from scipy import ndimage as nd
    hl=nd.binary_fill_holes(on)&~on; ii=nd.distance_transform_edt(~on,return_distances=False,return_indices=True); C[hl]=C[ii[0][hl],ii[1][hl]]; K[hl]=K[ii[0][hl],ii[1][hl]]; on=K>=0
    for k_,cl in ((1,UPPER[1]),(0,UNDER[2])):                          # no stray specks of sole in the leather or leather in the sole
        l,m=nd.label(K==k_); z=nd.sum(K==k_,l,range(1,m+1)) if m else []; sm=np.isin(l,[i+1 for i in range(m) if z[i]<14]); C[sm,:3]=cl; K[sm]=1-k_
    M=np.stack([nd.median_filter(C[...,i],5) for i in range(3)],-1); dk=(K==0)&(C[...,:3].max(2)<M.max(2)-26)&nd.binary_erosion(on,iterations=3); C[dk,:3]=M[dk]
    for sg,ax in ((1,0),(-1,0),(1,1),(-1,1)): b=np.roll(K,sg,ax); C[(K==1)&(b==0),:3]=(20,12,18)
    nr=lambda m:np.roll(m,1,0)|np.roll(m,-1,0)|np.roll(m,1,1)|np.roll(m,-1,1); inn=on&nr(~on); out=~on&nr(on); C[inn|out]=(6,5,12,255); return C
def place(x,y,fx,fz,pitch,toe,side):
    """Full-size layer with the ankle (sheet row 362) at x, y."""
    C=boot3(round(float(fx),3),round(float(fz),3),float(np.round(pitch/2.)*2),round(float(toe),1),side); o=np.zeros((436,404,4),np.uint8); a,b=int(round(y))-40+10,int(round(x))-60+10
    o[a:a+90,b:b+120][:o.shape[0]-a]=C[:max(o.shape[0]-a,0)]; return o[10:426,10:394]          # rig.H rows
if __name__=='__main__':
    from PIL import Image
    D='/mnt/project-files/mage-from-sheet/'; views=[('south',0,1),('south-east',.707,.707),('north-east',.707,-.707),('north',0,-1),('north-west',-.707,-.707),('south-west',-.707,.707)]
    q=Image.new('RGB',(80*7,60*6),(99,137,154))
    for j,(n,fx,fz) in enumerate(views):
        i=Image.open(D+n+'.png').convert('RGBA').crop((180,345,260,400)); q.paste(i,(0,j*60),i)
        for k,(p,t) in enumerate(((0,1),(24,1),(50,1),(-40,.45),(-58,.9),(-20,.3))): i=Image.fromarray(boot3(fx,fz,float(p),t,1 if fz>=0 else 1)).crop((20,20,100,80)); q.paste(i,((k+1)*80,j*60),i)
    q.resize((1680,1080),0).save('boots.png')
