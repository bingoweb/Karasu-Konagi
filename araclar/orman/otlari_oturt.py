"""otlari_oturt.py: grass that was set by the coarse floor under the crawl trace is set on the trace's own ground; what stood right before the visitor's lantern where he bends over the trace is taken away. Can be run again."""
import os
import json,numpy as np
from scipy.spatial import cKDTree
S=os.environ["KARASU_CALISMA"] + "/"; Y=S+"canli/public/yol/"; L=json.load(open(Y+"yerler.json")); G=np.load(S+"orman/iz_G.npy").astype(float); T=cKDTree(G[...,:2].reshape(-1,2)); Z=G[...,2].ravel(); lam=np.array([-12.5,63.45]); kalk=sil=0
for ad in list(L):
    if ad.startswith("_") or not ad.startswith(("ot_","cim_","cali_","yosun_","egrelti_")): continue
    kal=[]
    for m in L[ad]:
        o=1 if isinstance(m[0],str) else 0; x,y,z=m[o+3],m[o+7],m[o+11]; d,i=T.query((x,y)); f=np.array([x,y])-lam
        if ad.startswith(("ot_","cim_")) and np.hypot(*f)<2.3 and f[1]<0.1 and f[0]<0.75: sil+=1; continue
        if d<0.05 and abs(z-Z[i])>0.06: m=list(m); m[o+11]=round(float(Z[i])-0.015,4); kalk+=1
        kal.append(m)
    L[ad]=kal
json.dump(L,open(Y+"yerler.json","w")); print("yerine oturan",kalk,"kalkan",sil)
