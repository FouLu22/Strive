"""Finished full-size pose -> game cell. Exactly one game pixel per 4x4 block (128 px cell) or 2x2 block (256 px cell),
chosen by majority material rather than blurred."""
import numpy as np
def blocks(a,dx=0,dy=0,s=4):
    """Pad so that sheet centre (192,388) lands on the cell's foot point (64,108)."""
    big=np.zeros((512,512,4),np.uint8); y0,x0=44+dy,64+dx            # 388+44=432=108*4, 192+64=256=64*4
    big[y0:y0+a.shape[0],x0:x0+a.shape[1]]=a[:512-y0,:512-x0]; return big.reshape(512//s,s,512//s,s,4).transpose(0,2,1,3,4).reshape(512//s,512//s,s*s,4)
def shrink(a,mode='crisp',dx=0,dy=0,s=4):
    b=blocks(a,dx,dy,s); on=b[...,3]>0; n=on.sum(2); c=b[...,:3].astype(float); mean=lambda m:(c*m[...,None]).sum(2)/np.maximum(m.sum(2),1)[...,None]
    out=np.zeros((512//s,512//s,4),np.uint8); vis=n*2>=s*s
    if mode=='box': col=mean(on)
    else:
        R,G,B=c[...,0],c[...,1],c[...,2]; dark=on&(c.max(3)<56); lit=on&~dark; gold=on&(R>165)&(G>95)&(B<110)&(R-B>85)
        nd_,ng=dark.sum(2),gold.sum(2); col=mean(lit)*.86+mean(on)*.14
        m=nd_>=n*.5; col[m]=(mean(dark)*.8+mean(on)*.2)[m]
        m=(ng>=n*.38)&(nd_<n*.6); col[m]=mean(gold)[m]
    out[...,:3]=np.clip(np.round(col),0,255); out[...,3]=vis*255; out[~vis]=0; return out
