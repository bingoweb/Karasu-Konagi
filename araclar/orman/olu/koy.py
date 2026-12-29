"""koy.py <iri|kambur|kadin> …: a finished body goes among the road's things; sixteen of each kind wait under the ground until they are called."""
import os
import json,shutil,sys,numpy as np
from pathlib import Path
S=Path(os.environ["KARASU_CALISMA"]); O=S/"canli/public/yol"
E=json.load(open(O/"esya.json")); Y=json.load(open(O/"yerler.json"))
for k in sys.argv[1:]:
    ad=f"olu_{k}"; P=S/f"orman/olu5/paket_{k}"; e=json.load(open(P/"esya.json"))[ad]; E[ad]=e; Y.setdefault(ad,[[1,0,0,0,0,1,0,0,0,0,1,-50]]*16)
    for f in P.glob(f"e_{ad}*"): shutil.copy2(f,O/f.name)
    p=np.fromfile(S/f"orman/olu5/pis_{k}/{ad}/nokta.ham",np.float32).reshape(-1,3); en=[]
    for z in np.arange(1.0,p[:,2].max()-0.1,0.02):
        g=np.abs(p[:,2]-z)<0.02
        if g.sum()>8: a=p[g,:2]; en.append((float(np.ptp(a[:,0])),round(float(z),2),((a.min(0)+a.max(0))/2).round(3).tolist()))
    b=min(x for x in en if x[1]>0.68*p[:,2].max()); print("KOY",ad,"boyun",b,"boy",p[:,2].max().round(3),"kutu",e["kose"],e["boy"])
json.dump(E,open(O/"esya.json","w")); json.dump(Y,open(O/"yerler.json","w"))
