"""how deep the hanging cord lies in each board, measured on what the game draws (ip_*.bin's source rings)"""
import sys,re,numpy as np
S=sys.argv[1]; src=open(S+"/mezar/ip.py",encoding="utf-8").read(); k=src.index("# the noose, round and open"); sys.argv=["ip.py",S+"/mezar/ham",S+"/canli/public/yol",S+"/mezar/paket"]; g={}; exec(src[:k],g); c,r1,T=g["c"],g["r1"],g["tek"]
from scipy.spatial import ConvexHull
kotu=[]
for i in range(40):
    q=T[f"p_{i}"].astype(float); j0,j1=g["bagli"][i]; en=9; uz=0
    for t in np.arange(max(j0-6,0),min(j1+6,len(c)-1),0.25):  # between the rings too
        s=int(t); w=c[s]*(1-t+s)+c[s+1]*(t-s); b=q[np.abs(q[:,2]-w[2])<0.012][:,:2]
        if len(b)<4: continue
        h=ConvexHull(b); d=(h.equations[:,:2]@w[:2]+h.equations[:,2]).max(); en=min(en,d-r1); uz=max(uz,d-r1) if j0<=t<=j1 else uz
    kotu.append((round(float(en)*1000,1),round(float(uz)*1000,1)))
print("mm: en derin / en uzak",min(k[0] for k in kotu),max(k[1] for k in kotu)); print(kotu)
