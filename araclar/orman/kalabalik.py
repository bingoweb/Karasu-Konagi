"""kalabalik.py: where the washed dead of seven villages stand at the road's end: shoulder to shoulder, in rows; every one set by its own outline, so that cloth rests against cloth and nobody stands in another. Writes src/orman/oluler.ts."""
import os
import json,sys,numpy as np
from scipy.spatial import ConvexHull
S=os.environ["KARASU_CALISMA"] + "/"; Y=S+"canli/public/yol/"; E=json.load(open(Y+"esya.json"))
def ana(ad):
    J=E["olu_"+ad]; d=J["duzeyler"][0]; h=open(Y+f"e_olu_{ad}.bin","rb").read(); p=np.array(J["kose"])+np.frombuffer(h,np.uint16,d["nokta"]*6,d["yer"]).reshape(-1,6)[:,:3]/65535*np.array(J["boy"]); return p
P={a:ana(a) for a in("iri","kadin","kambur","bagli","nine")}; P.update({a+"_es":p*np.array([-1,1,1]) for a,p in list(P.items())})
for a,p in P.items(): print(a,"boy",p[:,2].max().round(2),"etek en",np.ptp(p[p[:,2]<0.3],0)[:2].round(2),"omuz en",np.ptp(p[(p[:,2]>1.0)],0)[:2].round(2))
# in dursun(): the model looks along -y; turned by (looks at + 90 degrees). In road measures: x' = across to the left, y' = along the road; 0 = he looks along the road, his back to the visitor
def dis(ad,aci,boy):  # outline seen from above in (left, along), hem trimmed: rags on the ground may lie over each other
    p=P[ad]; p=p[p[:,2]>0.12][:,:2]*boy; a=aci+np.pi  # model looks -y -> along +y means turned by 180 degrees
    c,s=np.cos(a),np.sin(a); q=np.c_[p[:,0]*c-p[:,1]*s,p[:,0]*s+p[:,1]*c]; q=np.c_[-q[:,0],q[:,1]]; return q[ConvexHull(q).vertices]
def ayrik(A,B):  # separation of two convex outlines (negative: they overlap)
    en=-9
    for K in(A,B):
        e=np.roll(K,-1,0)-K; n=np.c_[e[:,1],-e[:,0]]; n/=np.linalg.norm(n,axis=1,keepdims=True); m=K.mean(0); n*=np.sign(((K-m)*n).sum(1))[:,None]
        O=B if K is A else A; en=max(en,float(((O@n.T).min(0)-(K*n).sum(1)).max()))
    return en
r=np.random.default_rng(1986)
# no body twice in the front row; a number after the name turns that one so far out of the line. "*" looks back at him: the old woman
SIRA=[(99.2,-3.3,["kambur_es","iri:0.38","nine_es:-0.2","kadin","*","iri_es:-0.42","kambur:0.3","kadin_es:0.25","bagli:-0.35","nine:0.45"]),(100.4,-3.6,["iri_es","kadin_es:0.4","bagli_es","nine","iri","kambur","bagli:0.5","kadin:-0.4","iri_es:0.3","nine_es","kambur_es:-0.4","kadin:0.2"]),(101.6,-3.3,["kadin","iri:-0.5","kambur_es","bagli","kadin_es","iri_es:0.4","nine","iri","kambur:-0.3","kadin:0.5","bagli_es"])]
D=[]; KAY=[]
for s0,u0,kim in SIRA:
    u=u0
    for ad in kim:
        yuzu=ad=="*"; ad="nine" if yuzu else ad; ad,don=(ad.split(":")+["0"])[:2]; don=float(don); boy=round(float(r.choice((r.uniform(0.93,0.985),r.uniform(1.015,1.06)))),3); aci=round(float(np.pi+0.06 if yuzu else don+r.normal(0,0.08)),3); s=s0+float(r.normal(0,0.13))-(0.10 if yuzu else 0); O=dis(ad,aci,boy); ara=0.16 if yuzu else float(r.uniform(0.0,0.05))
        while True:
            K=O+np.array([-u,s]); en=min((ayrik(K,q) for *_,q in D),default=9)
            if en>=(ara if not yuzu else 0.16): break
            u+=0.01
        D.append([ad,s,-u,aci,boy,K]); u+=0.35
    yeni=D[len(D)-len(kim):]; kay=-(min(d[5][:,0].min() for d in yeni)+max(d[5][:,0].max() for d in yeni))/2
    KAY.append(kay)
kay=float(np.mean(KAY))
for d in D: d[2]+=kay; d[5]=d[5]+np.array([kay,0])
en=min(ayrik(D[i][5],D[j][5]) for i in range(len(D)) for j in range(i)); print("kac",len(D),"en yakin ara m",round(en,3),"yolun solu",[round(d[2],2) for d in D])
sat=",\n".join(f"  ['olu_{ad}', {s:.2f}, {u:.2f}, {aci:.2f}, {boy:.3f}]" for ad,s,u,aci,boy,_ in D)
open(os.environ["KARASU_DEPO"] + "/src/orman/oluler.ts","w",encoding="utf-8",newline="\n").write('''/**
 * The washed dead of seven villages where the road ends: who, how many metres along the road, how far to the left of its middle, how far turned away from looking along it (0 = his back to the visitor), how tall.
 * Set by their own outlines, shoulder to shoulder: cloth rests against cloth, nobody stands in another. One of them looks back.
 */
export type Duran = [ad: string, metre: number, solda: number, donuk: number, boy: number];
export const KALABALIK: Duran[] = [
'''+sat+",\n];\n")
