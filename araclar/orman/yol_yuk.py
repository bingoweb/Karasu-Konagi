"""How high one stands on the road and beside it, every ten centimetres; the second lantern's place in the list of things; the dead's first places."""
import os
import json, numpy as np
from scipy.interpolate import LinearNDInterpolator
S=os.environ["KARASU_CALISMA"]; O=S+"/canli/public/yol/"
z=np.load(S+"/orman/v/ara.npz"); print({k:(z[k].shape,str(z[k].dtype)) for k in z.files}); Y=z["yer"]; C=z["C"]
x0,y0,d=-62.0,-14.0,0.10; w,h=(Y.shape[1]//2,Y.shape[0]//2) if Y.shape[1]<Y.shape[0] else (Y.shape[1]//2,Y.shape[0]//2)
q=Y[:2*h,:2*w].reshape(h,2,w,2).mean((1,3)); L=z["land"]
gx=x0+(np.arange(w)+.5)*d; gy=y0+(np.arange(h)+.5)*d
if not np.isfinite(q).all():
    GX,GY=np.meshgrid(gx,gy); f=LinearNDInterpolator(L[:,:2],L[:,2]); b=~np.isfinite(q); q[b]=f(GX[b],GY[b])
print("sonsuz",(~np.isfinite(q)).mean(),q.min(),q.max()); q=np.nan_to_num(q,nan=float(np.nanmedian(q)))
np.clip(np.round(q*1000),-32767,32767).astype(np.int16).tofile(O+"yol_yuk.bin"); json.dump({"yuk":{"kose":[x0+d/2,y0+d/2],"adim":d,"en":w,"boy":h}},open(O+"yol_yuk.json","w"))
for s in (0,16,30,60,100): c=C[int(s/0.06)]; print(s,c.round(2),"yer",q[int((c[1]-y0)/d),int((c[0]-x0)/d)].round(2))
J=json.load(open(O+"yerler.json")); bir=[1,0,0,0, 0,1,0,0, 0,0,1,-50]
for ad in ("fener","fener_cam","fener_kulp","fener_halka"): J[ad]=[bir,bir]
json.dump(J,open(O+"yerler.json","w"))
