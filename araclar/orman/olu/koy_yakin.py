"""koy_yakin.py: the one who stands close, body and wrapped head, goes among the road's things; one of each waits under the ground. Can be run again."""
import os
import json,shutil
from pathlib import Path
S=Path(os.environ["KARASU_CALISMA"]); O=S/"canli/public/yol"
E=json.load(open(O/"esya.json")); Y=json.load(open(O/"yerler.json"))
for k in ("yakin","bas"):
    ad=f"olu_{k}"; P=S/f"orman/olu5/paket_{k}"; E[ad]=json.load(open(P/"esya.json"))[ad]; Y[ad]=[[1,0,0,0,0,1,0,0,0,0,1,-50]]
    for f in P.glob(f"e_{ad}*"): shutil.copy2(f,O/f.name); print(f.name,f.stat().st_size)
# where the head's cloth goes under the cord: none of its corners stands out from its neighbours, and what the body has left above the cord ends inside that cloth
import numpy as np
M=np.array([0.009,-0.074]); BOL=6
def ac(ad,d): e=E[ad]; n=np.frombuffer(B[ad],np.uint16,d["nokta"]*6,d["yer"]).reshape(-1,6); p=n[:,:3]/65535*np.array(e["boy"])+np.array(e["kose"]); v=p[:,:2]-M; return n,p,v,np.hypot(*v.T),(np.degrees(np.arctan2(v[:,1],v[:,0]))%360//BOL).astype(int)
def yaz(ad,n,p): e=E[ad]; n[:,:3]=np.round(np.clip((p-np.array(e["kose"]))/np.array(e["boy"]),0,1)*65535)
def halka(r,k,q): o=np.array([np.percentile(r[k==i],q) if (k==i).any() else np.nan for i in range(360//BOL)]); g=np.flatnonzero(~np.isnan(o)); o=np.interp(np.arange(len(o)),g,o[g],period=len(o)); return sum(w*np.roll(o,j) for j,w in zip((-2,-1,0,1,2),(.1,.2,.4,.2,.1)))
B={ad:bytearray((O/f"e_{ad}.bin").read_bytes()) for ad in ("olu_bas","olu_yakin")}; n,p,v,r,k=ac("olu_bas",E["olu_bas"]["duzeyler"][0]); d_=p[:,2]<1.530; ETEK=halka(r[d_],k[d_],60)
for d in E["olu_bas"]["duzeyler"]: n,p,v,r,k=ac("olu_bas",d); w=np.clip((1.536-p[:,2])/0.012,0,1); h=ETEK[k]+0.007; f=1+(np.minimum(h/r,1)-1)*w; p[:,:2]=M+v*f[:,None]; yaz("olu_bas",n,p); print("KENAR bas",int((f<1).sum()),round(float((r*(1-f)).max())*1000,1),"mm")
for d in E["olu_yakin"]["duzeyler"]: n,p,v,r,k=ac("olu_yakin",d); w=np.clip((p[:,2]-1.502)/0.005,0,1); h=ETEK[k]-0.014; f=1+(np.minimum(h/np.maximum(r,1e-6),1)-1)*w; p[:,:2]=M+v*f[:,None]; yaz("olu_yakin",n,p); print("KENAR govde",int((f<1).sum()),round(float((r*(1-f)).max())*1000,1),"mm")
for ad,b in B.items(): (O/f"e_{ad}.bin").write_bytes(b)
json.dump(E,open(O/"esya.json","w")); json.dump(Y,open(O/"yerler.json","w")); print("KOY",E["olu_bas"]["kose"],E["olu_bas"]["boy"])
