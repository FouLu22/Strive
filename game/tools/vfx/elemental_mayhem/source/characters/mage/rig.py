"""Move cut-out parts of a sprite while keeping its own pixels: every output pixel is one source pixel, never a blend."""
from PIL import Image, ImageDraw
import numpy as np
W,H=384,416          # the drawings are 400 high; the rest is room for a toe pointing down
Y,X=np.mgrid[0:H,0:W].astype(float)
def load(p): a=np.asarray(Image.open(p).convert('RGBA')); return np.pad(a,((0,H-a.shape[0]),(0,0),(0,0)))

#          her eyes in each drawing that shows them: left, right, top and bottom
EYES = {'east': [(195, 210, 99, 114)], 'south-east': [(188, 206, 100, 114), (213, 223, 101, 114)], 'south': [(171, 187, 107, 124), (198, 213, 106, 124)],
        'south-west': [(162, 173, 109, 124), (183, 204, 107, 125)], 'west': [(172, 188, 106, 122)]}


def asleep(img, name):
    """The same drawing with her eyes shut: skin over the eye, and the lashes resting along the lower lid."""
    y, x = np.mgrid[0:img.shape[0], 0:img.shape[1]]; img = img.copy(); on = img[..., 3] > 0
    for x0, x1, y0, y1 in EYES.get(name, ()):
        u = (x-(x0+x1)/2)/((x1-x0)/2); t = (y-y0)/(y1-y0); R, G, B = (img[..., i].astype(int) for i in range(3)); skin = (R > 180) & (G > 110) & (B < 190) & (R > B+45)
        eye = on & (abs(u) < 1) & (t >= 0) & (t < 1) & ~skin; img[eye] = (250, 183, 132, 255); img[eye & (t < .2-.14*u*u)] = (238, 164, 119, 255)
        lid = y0+(y1-y0)*(.72-.2*u*u); img[on & (abs(u) < .98) & (abs(y-lid) < 1.6-.5*abs(u))] = (22, 13, 28, 255)
    return img

def poly(pts):
    k=4; im=Image.new('L',(W*k,H*k)); ImageDraw.Draw(im).polygon([((x+.5)*k,(y+.5)*k) for x,y in pts],fill=255)
    return np.asarray(im).reshape(H,k,W,k).mean((1,3))>127
def cut(a,m): b=a.copy(); b[~m]=0; return b
def tint(a,f,add=(0,0,0)): b=a.astype(float); b[...,:3]=np.clip(b[...,:3]*np.array(f)+add,0,255); b[a[...,3]==0]=0; return b.round().astype(np.uint8)
_o=(np.arange(3)-1)/3.
def warp(a,f,rank=None):
    """Forward map: f(x,y)->(x,y). Each target pixel takes the source sample that lands nearest its centre.
    Where the part folds over itself, `rank(x,y)` says which layer lies on top (whole numbers, higher in front)."""
    yy,xx=np.nonzero(a[...,3]); 
    sx=(xx[:,None]+np.tile(_o,3)).ravel(); sy=(yy[:,None]+np.repeat(_o,3)).ravel(); col=np.repeat(a[yy,xx],9,0)
    dx,dy=f(sx,sy); ix=np.floor(dx+.5).astype(int); iy=np.floor(dy+.5).astype(int)
    ok=(ix>=0)&(ix<W)&(iy>=0)&(iy<H); d=np.maximum(abs(dx-ix),abs(dy-iy)); o=np.argsort(-d[ok],kind='stable') if rank is None else np.lexsort((-d[ok],rank(sx,sy)[ok]))
    out=np.zeros_like(a); out[iy[ok][o],ix[ok][o]]=col[ok][o]; return out
def over(b,a): m=a[...,3]>0; b[m]=a[m]; return b
def smooth(t): t=np.clip(t,0,1); return t*t*(3-2*t)
def rot(x,y,c,ang,to=None):
    """Turn about c by ang degrees (positive swings a hanging limb toward +x), then place c at `to`."""
    a=np.radians(ang); u,v=x-c[0],y-c[1]; to=c if to is None else to
    return to[0]+u*np.cos(a)+v*np.sin(a), to[1]-u*np.sin(a)+v*np.cos(a)
def outline(a,col=(6,5,12),where=None):
    m=a[...,3]>0; p=np.pad(m,1); e=m&~(p[:-2,1:-1]&p[2:,1:-1]&p[1:-1,:-2]&p[1:-1,2:])
    p2=np.pad(m&~e,1); e2=(m&~e)&~(p2[:-2,1:-1]&p2[2:,1:-1]&p2[1:-1,:-2]&p2[1:-1,2:]); e|=e2
    if where is not None: e&=where
    a[e]=(*col,255); return a
def ik(h,a,l1,l2,bend=1):
    """Knee angles for a hip at h and ankle at a. Returns thigh and shin swing in degrees."""
    d=np.array(a,float)-h; r=min(np.hypot(*d),(l1+l2)*.9995); base=np.degrees(np.arctan2(d[0],d[1]))
    k=np.degrees(np.arccos(np.clip((l1*l1+r*r-l2*l2)/(2*l1*r),-1,1))); th=base+bend*k
    kn=np.array(h)+l1*np.array([np.sin(np.radians(th)),np.cos(np.radians(th))]); e=np.array(a)-kn
    return th,np.degrees(np.arctan2(e[0],e[1])),kn
def save(frames,name,ms,box=None,bg=(99,137,154),scale=2,keep=None):
    fs=[]
    for f in frames:
        i=Image.fromarray(f); b=Image.new('RGBA',i.size,(*bg,255)); b.alpha_composite(i); b=b.crop(box) if box else b
        fs.append(b.resize((b.width*scale,b.height*scale),0).convert('RGB'))
    # one shared palette, no dithering, so colours do not flicker between frames
    st=Image.new('RGB',(fs[0].width,fs[0].height*len(fs))); [st.paste(f,(0,i*f.height)) for i,f in enumerate(fs)]
    pal=st.resize((st.width//scale,st.height//scale),0).quantize(255,method=Image.Quantize.MEDIANCUT)
    if keep:  # (x0,y0,x1,y1) in cell pixels: reserve 40 colours for a small detail such as the eye
        eye=np.vstack([f[keep[1]:keep[3],keep[0]:keep[2]] for f in frames]); eye=eye[eye[...,3]>0][:,:3]
        r,g,b=eye.astype(int).T; eye=eye[(b-g>28)|((b>150)&(b>=r-25))]  # iris and eye white only, not skin or lashes
        a=Image.fromarray(eye[None]).quantize(40,method=Image.Quantize.MEDIANCUT).getpalette()[:120]
        b=st.resize((st.width//scale,st.height//scale),0).quantize(215,method=Image.Quantize.MEDIANCUT).getpalette()[:645]
        pal=Image.new('P',(1,1)); c=b+a; pal.putpalette(c+c[:3]*(256-len(c)//3))
    q=[f.quantize(palette=pal,dither=0) for f in fs]; q[0].save(name,save_all=True,append_images=q[1:],duration=ms,loop=0,disposal=1)
