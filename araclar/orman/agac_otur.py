"""agac_otur.py: every far tree stands with its foot a hand deep in the floor that lies under it (reads agac_2239.json, can be run again)."""
import os
import json,numpy as np
from scipy.spatial import cKDTree
S=os.environ["KARASU_CALISMA"] + "/"; Y=S+"canli/public/yol/"
p=np.fromfile(Y+"toprak_p.bin",np.float32).reshape(-1,3).astype(float); t=np.fromfile(Y+"toprak_t.bin",np.uint32).reshape(-1,3); a,b,c=(p[t[:,i]] for i in range(3)); T=cKDTree(((a+b+c)/3)[:,:2]); J=json.load(open(S+"orman/agac_2239.json")); q=np.array([x[:3] for x in J["yerler"]]); _,i=T.query(q[:,:2],k=40); o=np.full(len(q),-1e9)
for j in range(40):  # where two floors lie over each other the upper one counts
    g=i[:,j]; A,B,C=a[g,:2],b[g,:2],c[g,:2]; d=(B[:,0]-A[:,0])*(C[:,1]-A[:,1])-(C[:,0]-A[:,0])*(B[:,1]-A[:,1]); d[np.abs(d)<1e-9]=1e-9; r=((q[:,0]-A[:,0])*(C[:,1]-A[:,1])-(C[:,0]-A[:,0])*(q[:,1]-A[:,1]))/d; v=((B[:,0]-A[:,0])*(q[:,1]-A[:,1])-(q[:,0]-A[:,0])*(B[:,1]-A[:,1]))/d; ic=(r>=-1e-4)&(v>=-1e-4)&(r+v<=1.0001); h=a[g,2]*(1-r-v)+b[g,2]*r+c[g,2]*v; o[ic]=np.maximum(o[ic],h[ic])
f=q[:,2]-o; oynat=(o>-1e8)&((f>-0.10)|(f<-0.5))
for k in np.flatnonzero(oynat): J["yerler"][k][2]=round(float(o[k]-0.24),3)
json.dump(J,open(Y+"agac.json","w")); print("OTURAN",int(oynat.sum()),"zeminsiz",int((o<-1e8).sum()),"/",len(q))
