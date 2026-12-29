"""agac_ek.py: the wood goes on toward the lake's far bend, where the rise stood bare against the fog. Run after agac_otur.py, once (it leaves alone a list that already has them)."""
import os
import json,numpy as np
from scipy.spatial import cKDTree
S=os.environ["KARASU_CALISMA"] + "/"; Y=S+"canli/public/yol/"; J=json.load(open(Y+"agac.json"))
if len(J["yerler"])>1241: raise SystemExit("zaten var")
G=np.load(S+"orman/dis_toprak.npz")["G"]; r=np.random.default_rng(31); A=np.array([x[:2] for x in J["yerler"]]); al=[]
for x,y in np.c_[r.uniform(-235,-84,4000),r.uniform(3,96,4000)]:
    T=np.array(al+A.tolist()) if al else A
    if np.min(np.hypot(*(T-[x,y]).T))<4.6: continue
    al.append([x,y])
    if len(al)>=210: break
for x,y in al:
    a,b=(x+250)/5,(y+40)/5; i,j=int(a),int(b); a-=i; b-=j; z=(G[j,i]*(1-a)+G[j,i+1]*a)*(1-b)+(G[j+1,i]*(1-a)+G[j+1,i+1]*a)*b; w=r.uniform(0,6.283); J["yerler"].append([round(x,3),round(y,3),round(float(z)-0.24,3),round(float(np.cos(w)),4),round(float(np.sin(w)),4),round(float(r.uniform(0.85,1.34)),3),int(r.choice(5,p=[.18,.20,.16,.34,.12]))])
json.dump(J,open(Y+"agac.json","w")); print("AGAC",len(al),len(J["yerler"]))
