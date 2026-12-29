"""tutam.py: the grass that stood on the hands' marks beside the crawl trace goes. Can be run again."""
import os
import json,numpy as np
S=os.environ["KARASU_CALISMA"] + "/"; Y=S+"canli/public/yol/yerler.json"; L=json.load(open(Y)); G=np.load(S+"orman/iz_G.npy").astype(float); el=np.load(S+"orman/iz_el.npy"); from scipy.spatial import cKDTree
P=G[el>0.45][:,:2]; T=cKDTree(P); n=0
for ad,l in L.items():
    if ad.split("_")[0] not in ("ot","cim","cali","yosun"): continue
    k=[]
    for m in l:
        v=[x for x in m if not isinstance(x,str)]
        if T.query([v[3],v[7]])[0]<0.24: n+=1; print(ad,round(v[3],2),round(v[7],2),end="; ") if n<14 else None
        else: k.append(m)
    L[ad]=k
json.dump(L,open(Y,"w")); print("cikan",n)
