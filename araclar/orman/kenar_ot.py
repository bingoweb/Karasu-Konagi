"""kenar_ot.py: the grass of the two verges, from where the bearers walked to the first ferns: tufts that thicken and thin out, never on the crawl trace. Run after orta_ot.py; does nothing twice."""
import os
import json, numpy as np
from scipy.spatial import cKDTree
S=os.environ["KARASU_CALISMA"] + "/"; O=S+"canli/public/yol/"
Y=json.load(open(O+"yerler.json")); D=json.load(open(O+"yol_ham.json")); C,T=np.array(D["C"]),np.array(D["T"]); her=D["her"]
q=json.load(open(O+"yol_yuk.json"))["yuk"]; H=np.fromfile(O+"yol_yuk.bin",np.int16)[:q["en"]*q["boy"]].reshape(q["boy"],q["en"])/1000
def yuk(x,y):
    u,v=(x-q["kose"][0])/q["adim"],(y-q["kose"][1])/q["adim"]; i,j=int(u),int(v); a,b=u-i,v-j
    return (H[j,i]*(1-a)+H[j,i+1]*a)*(1-b)+(H[j+1,i]*(1-a)+H[j+1,i+1]*a)*b
G=np.load(S+"orman/iz_G.npy"); M=np.load(S+"orman/tam/SURUNME_toprak.npz")["a_camur"].reshape(1496,291); iz=cKDTree(G[M>0.4][:,:2][::5]); r=np.random.default_rng(77); say={"cim":0,"ot":0}
if Y.get("_kenar"):
    for ad,n in Y["_kenar"].items(): Y[ad]=Y[ad][:n]
Y["_kenar"]={ad:len(Y[ad]) for ad in Y if ad.startswith(("cim_","ot_"))}
def koy(ad,x,y,b):
    a=r.uniform(0,2*np.pi); e=r.normal(0,0.10,2); c,s=np.cos(a)*b,np.sin(a)*b
    Y[ad].append([round(float(v),5) for v in (c,-s,e[0]*b,x, s,c,e[1]*b,y, -(c*e[0]+s*e[1]),(s*e[0]-c*e[1]),b,yuk(x,y)-0.015)])
def obek(x,y): return 0.5+0.25*np.sin(x*1.9+y*0.7+0.6)+0.25*np.sin(y*2.3-x*1.1)+0.22*np.sin(x*4.7+1.3)*np.sin(y*5.1)
for _ in range(9000):
    s=r.uniform(4,150); yan=r.choice((-1,1)); u=yan*(1.55+abs(r.normal(0,1.5))); 
    if abs(u)>5.5: continue
    i=min(int(s/her),len(C)-1); x,y=C[i,0]-T[i,1]*u,C[i,1]+T[i,0]*u
    if r.random()>np.clip(obek(x,y)*1.5-0.42,0,1) or iz.query((x,y))[0]<0.32: continue
    if r.random()<0.70: koy(f"cim_{r.integers(6)}",x,y,r.uniform(0.9,1.8)); say["cim"]+=1
    else: koy(f"ot_{r.integers(9)}",x,y,r.uniform(0.25,0.75)); say["ot"]+=1
for _ in range(1500):  # and along both shoulders of the crown, where the wheels have left its edge standing: so that it does not end in a cut line
    s=r.uniform(6,150); u=r.choice((-1,1))*np.clip(r.normal(0.42,0.07),0.28,0.58); i=min(int(s/her),len(C)-1); x,y=C[i,0]-T[i,1]*u,C[i,1]+T[i,0]*u; sirt=obek(x,y)*1.6-0.35
    if r.random()>np.clip(sirt,0,1) or 64<s<71.5: continue
    koy(f"cim_{r.integers(6)}",x,y,r.uniform(0.7,1.4)); say["cim"]+=1
json.dump(Y,open(O+"yerler.json","w")); print("KENAR",say)
