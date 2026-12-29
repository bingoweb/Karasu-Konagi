"""cevre_ek.py: round the crawl trace: trees along the lake's bend where the land ended in a bare line, bracken in the gap at the right, and the plants that stood in the lantern's flame gone. Once (key _cevre)."""
import os
import json,numpy as np
from scipy.spatial import cKDTree
S=os.environ["KARASU_CALISMA"] + "/"; Y=S+"canli/public/yol/"; L=json.load(open(Y+"yerler.json"))
if "_cevre" in L: raise SystemExit("zaten var")
p=np.fromfile(Y+"toprak_p.bin",np.float32).reshape(-1,3).astype(float); TT=cKDTree(p[:,:2])
def yer(x,y): d,i=TT.query([x,y],k=6); w=1/np.maximum(d,0.05)**2; return float((p[i,2]*w).sum()/w.sum()),float(d[0])
r=np.random.default_rng(12); J=json.load(open(Y+"agac.json")); A=[x[:2] for x in J["yerler"]]; W=json.load(open(Y+"yol_ham.json")); C=cKDTree(np.array(W["C"])[:,:2]); n=0
for x,y in np.c_[r.uniform(-150,-28,9000),r.uniform(1,44,9000)]:
    if n>=150: break
    z,d=yer(x,y)
    if d>4.5 or C.query([x,y])[0]<16 or np.min(np.hypot(*(np.array(A)-[x,y]).T))<3.4: continue
    a=r.uniform(0,6.283); J["yerler"].append([round(x,3),round(y,3),round(z-0.25,3),round(float(np.cos(a)),4),round(float(np.sin(a)),4),round(float(r.uniform(0.8,1.3)),3),int(r.choice(5,p=[.16,.18,.14,.38,.14]))]); A.append([x,y]); n+=1
json.dump(J,open(Y+"agac.json","w")); print("AGAC",n,len(J["yerler"]))
yok=[("egrelti_2_4",-18.76,64.12),("egrelti_1_0",-18.94,63.61),("egrelti_1_0",-19.03,63.92),("egrelti_1_4",-18.05,63.78)]; s=0
for ad,x,y in yok:
    k=[m for m in L[ad] if not (abs(m[-9]-x)<0.02 and abs(m[-5]-y)<0.02)]; s+=len(L[ad])-len(k); L[ad]=k
G=np.load(S+"orman/iz_G.npy").astype(float); g2=G[::4,::6].reshape(-1,3); GT=cKDTree(g2[:,:2])
def zemin(x,y): d,i=GT.query([x,y]); return float(g2[i,2]) if d<0.2 else yer(x,y)[0]
def ek(ad,x,y,o):
    a=r.uniform(0,6.283); c,t=float(np.cos(a)*o),float(np.sin(a)*o); L[ad].append([round(v,5) for v in (c,-t,0,x,t,c,0,y,0,0,o,zemin(x,y)-0.03)])
g=np.array([-12.2,64.1,4.6]); f=np.array([-17.2,63.0,3.42])-g; f/=np.linalg.norm(f); sa=np.cross(f,[0,0,1]); sa/=np.linalg.norm(sa); us=np.cross(sa,f); T=18/26
for fx,fy,d in ((0.93,0.45,8.8),(0.945,0.47,8.4),(0.915,0.44,8.0),(0.96,0.45,8.6),(0.90,0.46,8.9),(0.935,0.42,9.8),(0.965,0.43,9.6),(0.91,0.42,9.7)):
    v=f+sa*(fx*2-1)*T-us*(fy*2-1)*T*800/1920; v/=np.linalg.norm(v); q=g+v*d; ek(f"egrelti_1_{r.integers(0,8)}",float(q[0]),float(q[1]),float(r.uniform(0.55,0.85)))
for ad,x,y,o in (("egrelti_2_5",-19.45,63.62,0.55),("egrelti_2_7",-19.55,64.05,0.6),("egrelti_2_1",-18.55,64.30,0.5),("egrelti_2_3",-19.15,64.45,0.62)): ek(ad,x,y,o)
L["_cevre"]=1; json.dump(L,open(Y+"yerler.json","w")); print("cikan",s)
