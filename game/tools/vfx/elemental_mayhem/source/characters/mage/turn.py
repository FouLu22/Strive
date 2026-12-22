"""The sheet's front-left drawing has a left-facing head on a body that is turned right. Turn that body to face left with its own pixels.
Its scarf comes off here too: turned() returns the figure, the scarf on her other side where her hair blows, and what covers the scarf."""
from rig import *
from scipy import ndimage as nd
AX=382                                                               # mirror line through the middle of the neck
def turned(S):
    R,G,B=(S[...,i].astype(int) for i in range(3)); A=S[...,3]>0; D3=np.ones((3,3))
    def big(m,n): l,k=nd.label(m,D3); z=nd.sum(m,l,range(1,k+1)); return np.isin(l,[q+1 for q in range(k) if z[q]>=n])
    near=lambda m:nd.distance_transform_edt(~m,return_distances=False,return_indices=True)
    BP=poly([(183,145),(168,145),(158,150),(153,157),(150,166),(147,178),(145,186),(146,194),(148,197),(147,205),(139,216),(128,217),(112,250),(112,395),(262,395),(262,240),(246,222),(238,212),(233,202),(231,193),(231,184),(227,172),(224,163),(218,156),(209,147),(199,144),(199,149),(195,157),(188,157),(184,151)])
    L=A&(R>B+50)&(G>55)&(B<95)&poly([(157,128),(164,128),(164,143),(158,153),(153,163),(149,172),(148,181),(150,190),(146,192),(137,184),(135,170),(140,158),(148,146),(154,136)])
    Rr=A&poly([(203,110),(212,110),(215,136),(223,149),(236,158),(248,168),(253,178),(253,190),(247,197),(239,202),(236,199),(243,190),(245,180),(240,170),(230,164),(219,157),(212,150),(206,140),(203,128)])
    L=big(L,30); Le=nd.binary_dilation(L)&A&(S[...,:3].max(2)<70); L|=Le
    body=A&BP&~L&~(Rr&(X>206)&(Y<166)&(R>B+30)&(G>62)); grey=(abs(R-G)<26)&(abs(G-B)<26)&(S[...,:3].max(2)>75)&(Y<166); body&=~(grey|((X<157)&(Y>155)&(Y<186)&(R>B+22)&(G<85))); body=big(body,400)
    b=cut(S,body); hole=(Rr|L|grey)&BP&~body&A; q=near(body&(S[...,:3].max(2)>60)); b[hole]=b[q[0][hole],q[1][hole]]; m=b[...,3]>0
    ed=m&~nd.binary_erosion(m)&(Y<200)&((X<156)|(X>204)); b[ed]=(6,5,12,255)
    f=np.zeros_like(b); xs=np.arange(max(AX-W+1,0),min(W,AX+1)); f[:,xs]=b[:,AX-xs]
    tail=A&~BP&~L&~Rr&(X<152)&((Y>140)|(X<122)&(Y>122)); tail=big(tail,200); q=near(tail&(S[...,:3].max(2)>60)); t=cut(S,tail)
    g=poly([(134,155),(148,156),(164,166),(166,180),(152,191),(141,190),(134,186)])&~tail; t[g]=(122,30,42,255); t[g&(X>151)]=(82,20,32,255); outline(t,where=(X>139)&(X<170)&(Y>150)&(Y<194))
    rest=A&~BP&~L&~Rr&~tail; rest=big(rest,30); neck=A&~BP&(Y>138)&(Y<160)&(X>180)&(X<199)&(R>150)&(G>90)
    h=cut(S,rest); q=near(neck); g=poly([(183,142),(197,142),(197,150),(195,159),(187,159),(183,150)])&(h[...,3]==0); h[g]=S[q[0][g],q[1][g]]
    out=np.zeros_like(S); over(out,h); over(out,f); over(out,cut(S,rest&(Y<144)|rest&(X>206)&(Y<175))); over(out,cut(S,L|Rr)); m=out[...,3]>0; out[~big(m,60)]=0
    sc=np.zeros_like(t); sc[:,xs]=t[:,AX-xs]; return out,sc,(f[...,3]>0)|L|Rr
if __name__=='__main__':
    from grid import *
    S=load(P+'south-west.png'); T=turned(S)[0]; Image.fromarray(T).save('sw_turned.png')
    o=Image.new('RGB',(250*2,390),(99,137,154))
    for i,a in enumerate((S,T)): c=Image.fromarray(a).crop((60,10,310,400)); o.paste(c,(i*250,0),c)
    o.resize((1500,1170),0).save('tw.png'); grid(T,(125,110,265,240),9).save('tw2.png')
