"""orta_ot.py: the low grass on the crown between the two ruts. Nobody's wheel ever ran there: it stands in tufts, thick in one stretch and worn away in the next.
Run after ot_ham.py yer; it adds its places behind those of the wood (and does nothing twice)."""
import os
import json, numpy as np
O=os.environ["KARASU_CALISMA"] + "/canli/public/yol/"
Y=json.load(open(O+"yerler.json")); D=json.load(open(O+"yol_ham.json")); C,T=np.array(D["C"]),np.array(D["T"]); her=D["her"]
q=json.load(open(O+"yol_yuk.json"))["yuk"]; H=np.fromfile(O+"yol_yuk.bin",np.int16)[:q["en"]*q["boy"]].reshape(q["boy"],q["en"])/1000
def yuk(x,y):
    u,v=(x-q["kose"][0])/q["adim"],(y-q["kose"][1])/q["adim"]; i,j=int(u),int(v); a,b=u-i,v-j
    return (H[j,i]*(1-a)+H[j,i+1]*a)*(1-b)+(H[j+1,i]*(1-a)+H[j+1,i+1]*a)*b
r=np.random.default_rng(41); say={"cim":0,"ot":0}
if Y.get("_orta"):
    for ad,n in Y["_orta"].items(): Y[ad]=Y[ad][:n]
Y["_orta"]={ad:len(Y[ad]) for ad in Y if ad.startswith(("cim_","ot_"))}
def koy(ad,x,y,b):
    a=r.uniform(0,2*np.pi); e=r.normal(0,0.10,2); c,s=np.cos(a)*b,np.sin(a)*b
    Y[ad].append([round(float(v),5) for v in (c,-s,e[0]*b,x, s,c,e[1]*b,y, -(c*e[0]+s*e[1]),(s*e[0]-c*e[1]),b,yuk(x,y)-0.012)])
s=6.0
while s<150:
    gur=0.5+0.5*np.sin(s*0.83+1.1)*np.sin(s*0.31+0.4)+0.25*np.sin(s*2.7); s+=0.035+0.15*max(0,0.75-gur)**1.5
    i=min(int(s/her),len(C)-1); u=np.clip(r.normal(0.02,0.20),-0.42,0.42); x,y=C[i,0]-T[i,1]*u,C[i,1]+T[i,0]*u
    if r.random()<0.62: koy(f"cim_{r.integers(6)}",x,y,r.uniform(0.8,1.5)); say["cim"]+=1
    else: koy(f"ot_{r.integers(9)}",x,y,r.uniform(0.12,0.26)); say["ot"]+=1
json.dump(Y,open(O+"yerler.json","w")); print("ORTA",say)
