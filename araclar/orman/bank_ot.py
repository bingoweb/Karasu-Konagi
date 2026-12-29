"""bank_ot.py: low bracken at the foot of the tall one along both banks where the road ends: the tall one's stalks are bare to the knee, and one looked in under them on to naked ground. Names itself by the last number of its place (…e-7 of the scale), so it can be run again."""
import os
import json,numpy as np
S=os.environ["KARASU_CALISMA"] + "/"; Y=S+"canli/public/yol/"; L=json.load(open(Y+"yerler.json")); eski=L.pop("_bank",None)
if eski:
    for ad,n in eski.items(): L[ad]=L[ad][:n]
q=json.load(open(Y+"yol_yuk.json"))["yuk"]; H=np.fromfile(Y+"yol_yuk.bin",np.int16)[:q["en"]*q["boy"]].reshape(q["boy"],q["en"])/1000
def z(x,y): return H[int(round((y-q["kose"][1])/q["adim"])),int(round((x-q["kose"][0])/q["adim"]))]
W=json.load(open(Y+"yol_ham.json")); C,T,her=np.array(W["C"]),np.array(W["T"]),W["her"]; r=np.random.default_rng(77)
F=np.array([[m[-9],m[-5],m[-1]] for ad,h in L.items() if ad.startswith("egrelti_") for m in h]); yakin=(F[:,0]>-26)&(F[:,0]<-10)&(F[:,1]>76)&(F[:,1]<96); f=np.array([a[2]-z(a[0],a[1]) for a in F[yakin]]); print("kok-zemin m",len(f),np.percentile(f,[0,5,50,95,100]).round(3))
A=[]; say={}; kac0={ad:len(h) for ad,h in L.items() if ad.startswith("egrelti_1_")}
for _ in range(4000):
    s=r.uniform(91,114); u=r.choice((-1,1))*(2.15+abs(r.normal(0,1.35)))
    if 97.2<s<103.4 and abs(u)<4.3: continue
    if s<97.2 and abs(u)<2.5: continue
    i=min(int(s/her),len(C)-1); p=np.array([C[i,0]-T[i,1]*u,C[i,1]+T[i,0]*u])
    if A and min(np.hypot(*(p-a)) for a in A)<0.62: continue
    A.append(p); k=int(r.integers(0,8)); o=float(r.uniform(0.42,0.74)); a=r.uniform(0,6.283); c,s_=np.cos(a)*o,np.sin(a)*o; h=float(z(*p)); L[f"egrelti_1_{k}"].append([round(float(v),5) for v in (c,-s_,0,p[0],s_,c,0,p[1],0,0,o,h-0.02)])
    if len(A)>=170: break
L["_bank"]=kac0; json.dump(L,open(Y+"yerler.json","w")); print("BANK",len(A))
