"""iz_yuk.py: the heights he walks on and things stand on: over the crawl trace its own ground, not the wood's coarse floor that lies under it. Run after yol_yuk.py."""
import os
import json,numpy as np
from scipy.interpolate import LinearNDInterpolator
S=os.environ["KARASU_CALISMA"] + "/"; Y=S+"canli/public/yol/"
q=json.load(open(Y+"yol_yuk.json"))["yuk"]; ham=np.fromfile(S+"orman/yol_yuk_once.bin",np.int16); H=ham[:q["en"]*q["boy"]].reshape(q["boy"],q["en"]).copy(); G=np.load(S+"orman/iz_G.npy").astype(float)[::5]; P=G.reshape(-1,3)[~np.load(S+"orman/iz_batik.npy")[::5].ravel()]
i0,i1=[int((v-q["kose"][0])/q["adim"]) for v in (P[:,0].min(),P[:,0].max())]; j0,j1=[int((v-q["kose"][1])/q["adim"]) for v in (P[:,1].min(),P[:,1].max())]
X,Z=np.meshgrid(q["kose"][0]+np.arange(i0,i1+2)*q["adim"],q["kose"][1]+np.arange(j0,j1+2)*q["adim"]); f=LinearNDInterpolator(P[:,:2],P[:,2]); z=f(X,Z); eski=H[j0:j1+2,i0:i1+2]
from scipy.spatial import cKDTree
d,_=cKDTree(P[:,:2]).query(np.c_[X.ravel(),Z.ravel()]); v=np.isfinite(z)&(d.reshape(z.shape)<0.2); fark=(z*1000-eski)[v]; print("hucre",int(v.sum()),"fark mm",np.percentile(fark,[0,5,50,95,100]).round(0)); eski[v]=np.maximum(np.round(z[v]*1000),eski[v]-60).astype(np.int16)
H[j0:j1+2,i0:i1+2]=eski; out=ham.copy(); out[:q["en"]*q["boy"]]=H.ravel(); out.tofile(Y+"yol_yuk.bin")
