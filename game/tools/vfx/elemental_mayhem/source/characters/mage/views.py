"""Walk for the diagonal and back views. Same eight key poses as the front walk, turned to face (fx, fz)."""
from rig import *
import boots, sys
from pathlib import Path
import skeleton as E
from turn import turned
from keys import *
from scipy import ndimage as nd
SRC=str(Path(__file__).parent/'views')+'/'
CP,SP=np.cos(np.radians(17)),np.sin(np.radians(17)); INKC=(6,5,12,255); q7=.7071
V={
 'south':dict(edge=([(172,222),(158,236),(146,252),(135,268),(127,282),(116,302)],[(212,222),(225,236),(237,252),(248,268),(256,282),(266,302)]),f=(0.,1.),cx=191.5,yb=222,split=192,rf=297,
  arms=[[(141,188),(167,192),(163,214),(152,238),(146,249),(144,256),(143,268),(137,275),(115,275),(113,240),(127,212)],[(216,192),(243,188),(253,212),(267,240),(267,275),(246,275),(240,268),(239,256),(238,249),(231,238),(219,212)]],
  sash=[(189,221),(204,221),(206,238),(212,262),(214,286),(207,292),(199,290),(194,293),(184,287),(185,262),(190,244)],
  tails=[('x',146,94,-1,122,260,1.),('x',230,58,1,30,215,1.)]),
 'south-east':dict(bootsrc=1,edge=([(174,219),(160,234),(150,247),(142,258),(133,276),(116,303)],[(219,219),(228,238),(236,252),(243,268),(256,300)]),f=(q7,q7),cx=196,yb=219,split=192,rf=297,
  arms=[[(150,186),(168,190),(165,202),(159,216),(158,222),(150,240),(146,250),(146,262),(142,269),(119,269),(118,250),(124,240),(133,214),(146,194)],[(220,189),(232,186),(234,198),(239,214),(247,240),(256,247),(258,262),(252,270),(238,269),(236,250),(231,238),(221,222),(218,214),(219,200)]],
  sash=[(203,216),(212,216),(214,234),(218,244),(222,258),(225,278),(216,291),(200,281),(201,256),(206,232)],
  tails=[('x',142,100,-1,0,250,1.),('x',228,26,1,118,182,.45)]),
 'south-west':{'bootsrc': -1, 'edge': ([(162, 225), (152, 240), (146, 258), (139, 274), (127, 300)], [(208, 225), (224, 240), (234, 252), (242, 266), (250, 282), (261, 302)]), 'f': (-q7,q7), 'cx': 187, 'yb': 225, 'split': 192, 'rf': 297, 'arms': [[(165, 197), (151, 192), (149, 205), (143, 218), (137, 236), (125, 250), (123, 264), (130, 274), (144, 273), (146, 254), (153, 240), (161, 228), (165, 218), (166, 204)], [(232, 193), (215, 197), (218, 208), (223, 222), (224, 230), (232, 246), (236, 256), (236, 266), (240, 274), (261, 274), (262, 256), (256, 248), (247, 222), (236, 202)]], 'sash': [(181, 224), (172, 224), (170, 238), (166, 250), (162, 264), (160, 281), (170, 294), (186, 286), (185, 262), (181, 240)], 'tails': [('x', 232, 95, 1, 30, 250, 1.0)]},
 'north-east':dict(hid=-1,bootsrc=1,edge=([(174,221),(162,238),(152,254),(142,270),(130,286),(121,298)],[(217,221),(226,238),(234,252),(240,266),(247,280),(252,292)]),f=(q7,-q7),cx=194,yb=221,split=184,rf=307,
  arms=[[(150,193),(170,194),(169,204),(164,216),(163,226),(156,240),(154,252),(152,262),(144,270),(130,263),(130,248),(136,238),(140,222),(141,212),(149,200)],[(211,190),(231,185),(233,198),(238,209),(245,224),(251,240),(256,247),(256,262),(244,270),(231,265),(230,250),(229,240),(221,224),(217,214),(213,200)]],
  sash=None,tails=[('x',164,90,-1,0,250,.9),('x',234,24,1,120,182,.45)]),
 'north-west':dict(hid=1,bootsrc=-1,edge=([(172,228),(165,240),(158,254),(152,266),(146,280)],[(214,228),(224,242),(234,258),(243,272),(250,286),(257,298)]),f=(-q7,-q7),cx=195,yb=228,split=200,rf=311,
  arms=[[(158,194),(178,198),(177,210),(171,224),(168,232),(161,246),(160,256),(159,266),(150,274),(135,271),(133,256),(138,246),(145,226),(147,218),(155,204)],[(217,200),(231,199),(235,208),(241,218),(244,232),(245,248),(249,254),(249,264),(242,272),(233,265),(231,250),(225,236),(220,224),(216,212)]],
  sash=None,tails=[('x',236,90,1,0,270,1.),('x',154,16,-1,120,202,.45)]),
 'north':dict(hid=-1,edge=([(170,223),(156,240),(146,254),(136,272),(126,286)],[(218,223),(230,240),(240,256),(248,270),(255,284),(263,296)]),f=(0.,-1.),cx=193,yb=223,split=192,rf=309,
  arms=[[(146,190),(165,192),(164,204),(159,218),(158,226),(150,240),(148,250),(147,264),(138,270),(125,267),(122,250),(128,238),(133,216),(141,202)],[(219,191),(239,186),(241,200),(247,212),(253,222),(257,238),(263,250),(263,262),(252,270),(239,265),(237,250),(235,240),(229,226),(225,216),(221,204)]],
  sash=None,tails=[('x',148,100,-1,124,250,1.),('x',222,30,1,40,110,.4)],
  pony=[(160,62),(205,60),(212,90),(216,118),(217,145),(207,160),(197,166),(191,181),(187,204),(176,201),(167,188),(158,179),(152,166),(154,151),(145,153),(138,140),(141,125),(148,112),(136,104),(134,84),(150,91),(158,78)]),
}
def near(img,hole,good=None):
    """Fill hole with the closest clean pixel around it; where that is empty, it becomes empty."""
    ok=~hole&((img[...,3]==0)|(img[...,:3].max(2)>40)); ok=ok if good is None else ok&good
    idx=nd.distance_transform_edt(~ok,return_distances=False,return_indices=True); o=img.copy(); o[hole]=img[idx[0][hole],idx[1][hole]]; return o
def comps(m,n): l,k=nd.label(m,np.ones((3,3))); z=nd.sum(m,l,range(1,k+1)); return np.isin(l,[i+1 for i in range(k) if z[i]>=n])
def close(a):
    for _ in range(2):
        m=a[...,3]>0; n=sum(np.roll(m,k,ax).astype(int) for k,ax in ((1,0),(-1,0),(1,1),(-1,1))); h=~m&(n>=3); a[h]=np.where(np.roll(m,1,0)[...,None],np.roll(a,1,0),np.roll(a,-1,0))[h]
    m=a[...,3]>0; n=sum(np.roll(m,k,ax).astype(int) for k,ax in ((1,0),(-1,0),(1,1),(-1,1))); a[m&(n<=1)]=0; m=a[...,3]>0
    e=m&~(np.roll(m,1,0)&np.roll(m,-1,0)&np.roll(m,1,1)&np.roll(m,-1,1))&(a[...,:3].max(2)>48); a[e]=(12,9,18,255); return a
class Limb:
    def __init__(s,img,fx,fz,ramp):
        yy,xx=np.nonzero(img[...,3]); K=15; sub=(np.arange(K)-K//2)/K; s.fx,s.fz=fx,fz
        lo=np.array([np.nonzero(r)[0][0] if r.any() else 0 for r in img[...,3]]); hi=np.array([np.nonzero(r)[0][-1] if r.any() else 0 for r in img[...,3]]); ys=np.nonzero(hi)[0]; mid,rad=(lo+hi)/2.,(hi-lo)/2.+.5
        for v in (mid,rad): v[ys]=np.convolve(np.pad(v[ys],5,mode='edge'),np.ones(11)/11,'valid')
        s.mid=mid; u=np.clip((xx-mid[yy])/rad[yy],-1,1); w=(1-u*u)*np.minimum(rad[yy],22)*ramp; r=lambda a:np.repeat(a,K)
        s.x=r(xx.astype(float)); s.row=r(yy); s.y=s.row+np.tile(sub,len(yy)); s.w=r(w); s.z=r((xx-mid[yy])*fx+w*fz); s.c=np.repeat(img[yy,xx],K,0)
    def draw(s,pose,shift,dy=0.,sole=None):
        # below screen row `sole` the drawn foot is left out: a tipped boot takes its place, and a knee on the ground stays
        y=(s.y-386-SP*(s.w-29))/CP+386; gx,gy,g0=pose(s.z,y); d=gx-g0; sx=s.x+np.round(shift(s.row))+d*s.fx; dep=s.w+d*s.fz; sy=CP*(gy-386)+386+SP*(dep-29)+dy; nr=CP*dep-SP*gy
        ix=np.floor(sx+.5).astype(int); iy=np.floor(sy+.5).astype(int); ok=((s.row<352)|(iy<=(H if sole is None else sole)))&(ix>=0)&(ix<W)&(iy>=0)&(iy<H); o=np.lexsort((-np.maximum(np.abs(sy-iy),np.abs(sx-ix))[ok],np.round(nr[ok]/2.5))); out=np.zeros((H,W,4),np.uint8); out[iy[ok][o],ix[ok][o]]=s.c[ok][o]; return close(out)
def legpose(p,drop,tip,dn,reach):
    hip=E.HIP+[0,drop]; z,h,fa,tb=(float(f(p)) for f in (FZ,FH,FP,TOE)); fa*=tip if fa>0 else dn; z*=reach; h=max(h,0) if reach<1 else h
    a=np.array(rot(*E.ANK,E.HEEL if fa>0 else E.BALL,fa))+[z,-h]; th,sh,kn=ik(hip,a,E.L1,E.L2)
    def f(z_,y):
        hx=np.interp(y,[E.HIP[1],E.KNEE[1],E.ANK[1]],[E.HIP[0],E.KNEE[0],E.ANK[0]]); x=hx+z_; ax,ay=rot(x,y,E.HIP,th-E.TH0,hip); bx,by=rot(x,y,E.KNEE,sh-E.SH0,kn); w=smooth((y-(E.KNEE[1]-20))/34.)
        return ax*(1-w)+bx*w-E.HIP[0], ay*(1-w)+by*w, x-E.HIP[0]
    return f,z,fa,tb
def armpose(p,amp):
    s=float(SWING(p)); sh=2+17*s*amp; el=8+9*float(SWING(p-.05))*amp; e=rot(*E.ELB,E.SHO,sh)
    def f(z,y):
        x=E.SHO[0]+z; ax,ay=rot(x,y,E.SHO,sh); bx,by=rot(x,y,E.ELB,sh+el,e); w=smooth((y-(E.ELB[1]-10))/20.); return ax*(1-w)+bx*w-E.SHO[0], ay*(1-w)+by*w, z
    return f,s
class View:
    def __init__(s,name,shut=False):
        s.name=name; v=s.v=V[name]; fx,fz=s.f=v['f']; S=load(SRC+name+'.png'); S=asleep(S,name) if shut else S; S[(name=='south')&(X>222)&(X<246)&(Y>40)&(Y<70)&(S[...,:3].min(2)>62)]=0; S,scarf,front=turned(S) if name=='south-west' else (S,None,None); s.S=S; A=S[...,3]>0; R,G,B=(S[...,i].astype(int) for i in range(3)); yb,cx=v['yb'],v['cx']; s.lx=fz if fz else 0.
        # arms
        s.arms=[]; am=np.zeros((H,W),bool)
        for k,P in enumerate(v['arms']):
            m=poly(P)&A; m&=~((B-R>12)&(B>45)&(Y>P[0][1]+4)); m&=~((R>150)&(G>85)&(B<75)&(R-B>95)&(Y<P[0][1]+5)); m=comps(m,60)
            if v.get('hid',0)==(-1 if k==0 else 1): rd=comps((R>G+50)&(R>B+45)&(G<75),90); m&=~(rd|nd.binary_dilation(rd,iterations=3)&(S[...,:3].max(2)<80)&(Y<232))
            m=nd.binary_fill_holes(m)&A; am|=m; a=cut(S,m); y0=min(P[0][1],P[1][1])+9
            for y in range(y0-4,y0+16):
                xs=np.nonzero(m[y])[0]
                if len(xs)>6 and (R[y,xs]>150).mean()>.62 and not ((R-B>95)&(B<100)&(R>150))[y,xs].mean()>.12: y0=y; break
            a[:y0]=0; row=np.nonzero(a[y0,:,3])[0]
            sd=-1 if k==0 else 1
            sk=[x for x in range(row[0],row[-1]+1) if S[y0,x,0]>150]; a[y0,row[0]:row[-1]+1]=[S[y0,min(sk,key=lambda q:abs(q-x))] if row[0]+1<x<row[-1]-1 else INKC for x in range(row[0],row[-1]+1)]
            for y in range(y0-24,y0): a[y]=np.roll(a[y0],int(round(sd*(y-y0)*.3)),0)
            a=near(a,nd.binary_fill_holes(a[...,3]>0)&(a[...,3]==0)) ; s.arms.append(dict(limb=Limb(a,fx,fz,.8),sd=sd,y0=y0,x0=row[0],x1=row[-1],img=a))
        s.am=am
        # coat: everything down to the lowest gold trim of each column
        sm=poly(v['sash'])&A if v['sash'] else np.zeros((H,W),bool); gold=(R>165)&(G>88)&(B<125)&(R-B>75)&(G-B>30)&(Y>=yb)&(Y<326)&A&~sm&~am
        gold&=~((Y>318)&(np.abs(X-cx)<52)); gold=comps(gold,8); cols=np.nonzero(gold.any(0))[0]; low=np.array([np.nonzero(gold[:,x])[0][-1] for x in cols]); hem=np.interp(np.arange(W),cols,low)+3; s.hem=hem
        near_x=(X>=cols[0]-6)&(X<=cols[-1]+9); coat=A&(Y>=yb)&(Y<=hem[None])&near_x&~am&~sm; coat&=~(nd.binary_dilation(am,iterations=4)&(S[...,:3].max(2)<44)&(np.abs(X-cx)>24)); coat=comps(coat,200); 
        tail=A&(Y>=yb)&~coat&~am&~sm&~near_x&(Y<275); s.tailm=tail
        rest=A&(Y>=yb)&~coat&~am&~sm&~tail&(Y>200)
        purp=rest&(B>G+17)&(R>G+13)&(Y<345)&((R>G+22)|(B>95))&~((np.abs(X-cx)<30)&(Y>324)); purp=comps(purp,12)
        core=rest&~purp&(S[...,:3].max(2)>30)&~((B>105)&(Y<345)&(np.abs(R-B)<70)&(G<B-14)); core=comps(core&~((Y<326)&(Y>hem[None]-1)&(np.abs(X-cx)>47)),40); legm=nd.binary_dilation(core,iterations=2)&rest&~purp&~((Y<332)&(R-B>70)&(G-B>25))
        c_=cut(S,coat); s.holes=nd.binary_dilation(am,iterations=3)&(Y>=yb)&(Y<=hem[None])
        el,er=v['edge']; side=poly(el+er[::-1]); fill=side&(Y<=hem[None]-2)&(Y>=yb)&~sm&~coat&nd.binary_dilation(am,iterations=10); s.coat=np.where(fill[...,None],near(c_,fill,coat&(S[...,:3].max(2)>50)),c_).astype(np.uint8); s.coat[fill,3]=255
        rim=fill&~nd.binary_erosion((s.coat[...,3]>0)|(Y<yb+2),iterations=1); s.coat[rim]=INKC; k_=s.coat[...,3]>0; nr_=nd.binary_dilation(am,iterations=8)&(np.abs(X-cx)>26); k_=np.where(nr_,nd.binary_opening(nd.binary_closing(k_,np.ones((5,5))),np.ones((5,5))),k_); new=k_&(s.coat[...,3]==0); s.coat[new]=INKC; s.coat=cut(s.coat,comps(k_,60)); ed=nr_&k_&~nd.binary_erosion(k_|(Y<yb+2)); s.coat[ed]=INKC
        s.sash=cut(S,sm)
        # one cloth behind both legs
        wide=np.zeros((H,W),bool); ink=S[...,3]>0
        for y in range(yb+4,321):
            xs=np.nonzero((coat|purp|legm)[y])[0]; 
            if len(xs): 
                a,b=xs[0]+3,xs[-1]-3; px=np.nonzero(purp[y])[0]
                if y>300 and len(px) and px[-1]-px[0]>70: a,b=px[0],px[-1]
                elif y>300 and len(px): a,b=min(a,px[0]),max(b,px[-1])
                wide[y,a:b+1]=True
        for j in range(1,7): wide|=np.roll(purp,-j,0)&coat
        P0=cut(S,purp); idx=nd.distance_transform_edt(~purp,return_indices=True); dist,ii=idx; bk=np.zeros_like(S); m=wide|purp; bk[m]=(108,51,128,255); bk[m&(dist>5)]=(84,40,104,255); bk[m&(dist>17)]=(62,30,82,255); bk[m&(Y<hem[None]+9)&(dist>1)]=(66,32,86,255); cl=purp&(S[...,2]>70); bk[cl]=S[cl]; s.back=outline(bk)
        if fz<0:                                                         # from behind there is no lining to see, only shade inside the slit
            hull=np.zeros((H,W),bool)
            for y in range(yb+4,330):
                xs=np.nonzero(coat[y])[0]
                if len(xs): hull[y,xs[0]+2:xs[-1]-1]=True
            s.back=np.zeros_like(S); s.back[hull]=(24,22,40,255)
        # legs, with the hidden upper part repeated from the cloth above the cuff
        clean=near(S,~core,core&(Y>296)); s.legs=[]
        for k in (0,1):
            m=legm&((X<v['split']) if k==0 else (X>=v['split'])); m=comps(m,80); lg=cut(S,m&(Y<362)); bt=cut(S,m&(Y>=362)&(Y<388)); r0=312; e=lambda y:np.nonzero(m[y])[0][[0,-1]]; lo0,hi0=e(r0); sd=-1 if k==0 else 1; tex=[np.median(clean[307:316],0).astype(np.uint8)]*3; tex=[np.stack([nd.median_filter(tex[0][:,c],7) for c in range(4)],-1)]*3
            if v['rf']: lg[Y<v['rf']]=0
            for y in range(226,312):
                t=(y-226)/86.; a,b=(lo0+20*(1-t),hi0) if k==0 else (lo0,hi0-20*(1-t)); a,b=int(round(a)),int(round(b)); xs=np.arange(a,b+1); sx=np.clip(np.round(lo0+4+(xs-a)/max(b-a,1)*(hi0-lo0-8)).astype(int),lo0+4,hi0-4); fil=tex[y%3][sx]; e_=lg[y,xs,3]==0; lg[y,xs[e_]]=fil[e_]
                lg[y,:a]=0; lg[y,b+1:]=0
            lg=near(lg,nd.binary_fill_holes(lg[...,3]>0)&(lg[...,3]==0)); outline(lg,where=Y<326)
            for y in np.nonzero(lg[...,3].any(1))[0]:                      # close the outline down the wraps
                n=np.nonzero(lg[y,:,3])[0]; lg[y,[n[0],n[-1]]]=INKC
            L=Limb(lg,fx,fz,.85); mid=L.mid; ys=np.array([312,334,345,358]); my=np.array([mid[y] for y in ys]); an=np.nonzero(lg[361,:,3])[0]; my[3]=(an[0]+an[-1])/2.
            s.legs.append(dict(limb=L,boot=bt,sd=sd,ys=ys,my=my,img=lg))
        if abs(fx)>.1:
            src=s.legs[1] if v['bootsrc']>0 else s.legs[0]; b=src['boot']; an=np.nonzero(src['img'][361,:,3])[0]; c0=(an[0]+an[-1])/2.
            if v.get('flip'): b=b[:,::-1]; c0=W-1-c0
            for L in s.legs: L['boot']=np.roll(b,int(round(L['my'][3]-c0)),1)
        # everything above the belt line, plus loose ends that hang lower
        ap=np.zeros((H,W),bool)
        for P in v['arms']:
            ln_=np.interp(X,*zip(*sorted(P[:2]))); ap|=nd.binary_dilation(poly(P),iterations=2)&(Y>ln_+1)&~((Y<ln_+5)&(R>165)&(G>95)&(B<80))
        red=comps((R>G+50)&(R>B+45)&(G<75),90); red|=nd.binary_dilation(red,iterations=3)&(S[...,:3].max(2)<80)&(np.abs(X-cx)>24)&(Y<232)&(v.get('hid',0)*(X-cx)>0); bod=A&~am&((Y<yb)|tail)&~(ap&~red&~(np.abs(X-cx)<24)); bod=comps(bod,40); b=cut(S,bod); low_=bod&~np.roll(bod,-1,0)&ap&(Y<215)&(np.abs(X-cx)>24); low_|=bod&~np.roll(bod,-1,0)&np.roll(ap,-1,0)&(np.abs(X-cx)>24)&(Y<215); low_&=v.get('hid',0)*(X-cx)>0; b[low_]=INKC; s.body=b; s.pony=None
        if scarf is not None: sc=cut(scarf,~front|am); over(s.body,sc)      # over her hair, behind her shoulder
        if 'pony' in v:
            pm=poly(v['pony'])&A&~((R>G+60)&(R>B+40)); s.pony=cut(S,pm); s.body=near(b,nd.binary_erosion(pm,iterations=1),(B>=R)&A&(np.abs(X-cx)<34))
            torso=nd.binary_erosion(pm)&(Y>150)&(X>166)&(X<212)&(s.body[...,3]==0); s.body[torso]=(42,41,78,255)
    def frame(s,p,info=None):
        v=s.v; fx,fz=s.f; cx,yb=v['cx'],v['yb']; w=2*np.pi*p; d=float(BOB(p)); D=int(round(d)); out=np.zeros((H,W,4),np.uint8); lx=s.lx; T=float(TILT(p)); hipT,shT=-.125*T*lx,.075*T*lx; hips=1.6*float(TILT(p-.06))*lx; lat3=-fx     # her left side: lx across the screen, lat3 toward the viewer
        diag=abs(fx)>.1; tip,reach=(.66,.80) if diag else (.72,1.); parts=[]; al=.62 if diag else 1.
        for L in s.legs:
            left=L['sd']*np.sign(fz)>0; own=1 if left else -1; q=p if left else p+.5; f,z,fa,tb=legpose(q,d,tip,tip if fz<0 else .44,reach); lat=float(FX(q)); o=own*lx
            tx=[cx+o*16.,cx+o*14.,cx+o*max(lat-3,2),cx+o*(lat-5)] if not diag else [cx+o*17,cx+o*15,cx+o*(lat+2),cx+o*(lat+1)]
            tx=np.array(tx)+hips*np.array([1,.7,.4,0]); sh=tx-L['my']; near_=own*lat3; dy=SP*near_*lat*.8
            ln=lambda y,sh=sh,ys=L['ys']:np.interp(y,np.r_[236,ys],np.r_[sh[0]*.42,sh])
            img=L['limb'].draw(f,ln,dy); gx,gy,g0=(float(k) for k in f(np.array(9.*fz),(361.5-386-SP*(9-29.))/CP+386)); dep=9+(gx-g0)*fz; ax=tx[3]+(gx-g0)*fx; ay=CP*(gy-386)+386+SP*(dep-29)+dy
            if -13<=fa<=8: bt=np.zeros_like(img); sx,sy=int(round(sh[3]+(gx-g0)*fx)),int(round(ay-361.5)); bt=np.roll(np.roll(L['boot'],sy,0),sx,1)
            else: bt=boots.place(ax,ay,fx,fz,fa,tb,L['sd'])
            r=int(round(ay)); 
            if fa>8 and fz>0: img[r+1:]=0; img=over(img,bt)
            elif fz<0 and fa<-13: img[r+1:]=0; img=over(img,bt)
            else: img=over(bt,img)
            parts.append((z*fz+8*near_,img,own,z))
        arms=[]; sleeve=[]
        for a in s.arms:
            left=a['sd']*np.sign(fz)>0; own=1 if left else -1; f,sw=armpose(p if left else p+.5,al); near_=own*lat3
            ln=lambda y,a=a,sw=sw:-a['sd']*(8.5-7.0*sw*(1 if fz>0 else 1))*abs(lx)*np.clip((y-a['y0']+14)/76.,0,1.05)
            arms.append((sw*fz*1.+near_*.75,a['limb'].draw(f,ln,D+shT*a['sd']*36),a)); sleeve.append((f,ln,a))
        zl={o:z for _,_,o,z in parts}
        def cloth(lg=0.):
            TL=-.125*float(TILT(p-.05-lg*.05))*lx; rgt=1 if fz>0 else -1; zr,z_l=zl[rgt]/38.,zl[-rgt]/38.; fw=max(zr,z_l); bk=-min(zr,z_l)
            def g(x,y):
                t=np.clip((y-yb-6)/88.,0,1.1); e=t**1.3; u=np.clip((x-cx)/40.,-1,1); ff=np.where(u>0,zr,z_l)*np.abs(u); us=u*np.sign(fx) if diag else 0*u
                push=abs(fx)*np.sign(fx)*(np.clip(us,0,1)*5.*(fw-.25)-np.clip(-us,0,1)*5.*(bk-.25)) if diag else 0.
                return x+hips+e*(abs(fz)*u*2.0*ff*np.sign(fz)-2.0*np.sin(w+.9-lg-.5*t)*np.sign(fz)+push), y+D+TL*np.clip(x-cx,-66,66)+e*1.6*ff*fz
            return g
        def loose(x,y):
            dx=np.zeros_like(x); dy=np.zeros_like(x)
            for _,x0,wd,sg,y0,y1,k in v['tails']:
                u=np.clip(sg*(x-x0)/wd,0,1)*smooth((y-y0+4)/8.)*(1-smooth((y-y1)/8.)); lag=2.4*u+.6*(y-60)/140.; A_=u**1.4*k; dx+=A_*2.6*np.sin(w-lag+1.9); dy+=A_*6.6*np.sin(w-lag+1.6)
            return dx,dy
        def up(x,y):
            kh=smooth((y-176)/38.); ks=smooth((y-138)/26.)*(1-kh); u=np.clip(x-cx,-36,36); far=np.clip((np.abs(x-cx)-46)/20.,0,1); dx=hips*smooth((y-186)/34.)*(1-far); dy=(shT*ks+hipT*kh*(1-far))*u
            for f,ln,a in sleeve:
                y0=a['y0']-9.; k=smooth((y-(y0-26))/26.)*(y<y0+9)*smooth((x-a['x0']+8)/6.)*(1-smooth((x-a['x1']-3)/6.)); k=k*smooth((a['sd']*(x-cx)-20)/8.)
                gx,gy,g0=f(np.full_like(y,6*fz),(y-386-SP*(6-29.))/CP+386); ax=(gx-g0)*fx+ln(y); ay=CP*(gy-386)+386+SP*(6+(gx-g0)*fz-29)-y+shT*a['sd']*36; dx=dx*(1-k)+k*ax; dy=dy*(1-k)+k*ay
            lx_,ly_=loose(x,y); return x+dx+lx_, y+D+dy+ly_
        top=warp(s.body,up); top=close(top) if False else top; R_,G_,B_=(top[...,j].astype(int) for j in range(3))
        for (_,img,a) in arms:                                           # clean cuff edge, arm runs up inside the sleeve
            if a['sd']==v.get('hid',0): continue
            y0=a['y0']-9+D; zone=(R_>150)&(G_>85)&(B_<120)&(R_-B_>70)&(Y>y0-14)&(Y<y0+8)&(X>a['x0']-9)&(X<a['x1']+9)&(top[...,3]>0)&(a['sd']*(X-cx)>22); cs=np.nonzero(zone.any(0))[0]
            if len(cs)<5: continue
            lo=np.array([np.nonzero(zone[:,x])[0][-1] for x in cs]); fit=np.round(np.convolve(np.pad(lo,2,mode='edge'),np.ones(5)/5,'valid')).astype(int)
            for x,y in zip(cs,fit):
                seg=top[y+1:y0+16,x]; red=(seg[:,0].astype(int)>seg[:,2]+45)&(seg[:,1]<80); seg[~red]=0
                if not zone[y,x]: top[y,x]=top[y-1,x]
                for yy in (y+1,y+2):
                    if top[yy,x,3]==0: top[yy,x]=(10,8,16,255)
                sh_=img[y+3:y+6,x]; m_=(sh_[:,3]>0)&(sh_[:,0]>120); sh_[m_,:3]=(sh_[m_,:3]*np.array([.80,.68,.66])).astype(np.uint8)
        arms.sort(key=lambda a:a[0])
        for k,img,a in arms:
            if k<-.15: over(out,img)
        over(out,warp(s.back,cloth(.12)))
        ct=close(warp(s.coat,cloth())); cm=ct[...,3]>0; cs=np.nonzero(cm.any(0))[0]
        for (xe,sg) in ((cs[0],-1),(cs[-1],1)):
            yb_=np.nonzero(cm[:,xe-sg*2])[0][-1]
            for y in range(yb-10,yb_+1):
                q_=np.nonzero(cm[y])[0]
                if len(q_):
                    for t in parts:
                        if sg<0: t[1][y,:q_[0]+1]=0
                        else: t[1][y,q_[-1]:]=0
            for j in range(1,9):
                y=yb_+j; lim=xe+sg*int(3*j**.62)
                for t in parts:
                    im=t[1][y]
                    if im[max(min(lim,lim+sg*40),0):max(lim,lim+sg*40),3].any(): (im.__setitem__(slice(0,lim),0) if sg<0 else im.__setitem__(slice(lim+1,None),0)); im[lim]=INKC
        for k,img,o_,z in sorted(parts,key=lambda t:t[0]): dk=1-.16*np.clip(-k/34.,0,1); over(out,tint(img,(dk,dk,1-.10*np.clip(-k/34.,0,1))))
        if s.v['sash']: over(out,warp(s.sash,lambda x,y:(x+hips-np.clip((y-yb-6)/62.,0,1.1)**1.5*(3.2*np.sin(w+.6)-3*fx*abs(np.sin(w))),y+D+hipT*(x-cx))))
        over(out,ct)
        for k,img,a in arms:
            if k>=-.15: over(out,img)
        over(out,top)
        if s.pony is not None:
            def pf(x,y): t=np.clip((y-62)/140.,0,1); return x+hips*.6*t+4.2*t**1.5*np.sin(w-2.0*t+2.2), y+D+1.8*t*np.sin(2*w-1.5*t)
            over(out,warp(s.pony,pf))
        for _ in range(3): m=out[...,3]>0; g=~m&(Y>yb-14)&(Y<yb+18)&(np.abs(X-cx)<24)&np.roll(m,1,0)&(np.roll(m,-1,0)|np.roll(m,-2,0)|np.roll(m,-3,0)); out[g]=(12,9,18,255)
        out[~comps(out[...,3]>0,14)]=0
        dk=(out[...,3]>0)&(out[...,:3].max(2)<70)&(Y>184)&(Y<216)&(np.abs(X-cx)>20)&(np.abs(X-cx)<62); l,m=nd.label(dk); z=nd.sum(dk,l,range(1,m+1)) if m else []; sm=np.isin(l,[i+1 for i in range(m) if z[i]<12])
        sk=(out[...,0]>150)&(out[...,1]>70)&(out[...,3]>0); sm&=nd.uniform_filter(sk.astype(float),5)>.45; ii=nd.distance_transform_edt(~(sk&~sm),return_distances=False,return_indices=True); out[sm]=out[ii[0][sm],ii[1][sm]]
        if info is not None: info.append(dict(l=parts[0][1],r=parts[1][1],aL=arms[0][1],aR=arms[1][1]))
        return out
def sheet(F,name,box=(100,140,280,400),k=3):
    from PIL import Image
    n=len(F)//8; bw,bh=box[2]-box[0],box[3]-box[1]; o=Image.new('RGB',(bw*4,bh*2),(99,137,154))
    for j in range(8): i=Image.fromarray(F[j*n]).crop(box); o.paste(i,(j%4*bw,j//4*bh),i)
    o.resize((bw*4*k,bh*2*k),0).save(name)
if __name__=='__main__':
    n=int(sys.argv[2]) if len(sys.argv)>2 else 8
    for nm in (sys.argv[1].split(',') if len(sys.argv)>1 else V):
        v=View(nm); F=np.stack([v.frame(k/n) for k in range(n)]); np.save(nm+'.npy',F); sheet(F,f's_{nm}.png'); print(nm,F.shape)
        if n==8:
            from PIL import Image
            L=[v.body,v.coat,v.back,v.sash,v.legs[0]['img'],v.legs[1]['img'],v.arms[0]['img'],v.arms[1]['img']]; o=Image.new('RGB',(180*4,260*2),(99,137,154))
            for j,l in enumerate(L): i=Image.fromarray(l).crop((100,140,280,400)); o.paste(i,(j%4*180,j//4*260),i)
            o.resize((1440,1040),0).save(f'p_{nm}.png')
