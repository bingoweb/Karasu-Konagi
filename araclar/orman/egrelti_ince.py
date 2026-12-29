"""egrelti_ince.py: the small ferns that stand in hundreds were drawn as a few big flat blades. They take the shape of the better family now, thinned leaflet by leaflet; that family gets the same step between its second and its last fineness. Reads the copies in once2220/, so it can be run again."""
import os
import json,sys,numpy as np
S=os.environ["KARASU_CALISMA"] + "/"; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import agac_ham as H
Y=S+"canli/public/yol/"; H.OUT=Y; O=S+"orman/once2220/"; E=json.load(open(O+"esya.json"))
def al(ad,k):
    J=E[ad]; h=open(O+f"e_{ad}.bin","rb").read(); d=J["duzeyler"][k]; x=np.frombuffer(h,np.uint16,d["nokta"]*6,d["yer"]).reshape(-1,6); p=np.array(J["kose"])+x[:,:3]/65535*np.array(J["boy"]); t=np.frombuffer(h,np.uint16 if d["kisa"] else np.uint32,d["ucgen"]*3,d["yer"]+d["nokta"]*12).reshape(-1,3).astype(int)
    e=np.c_[(x[:,3]&255)/255*2-1,(x[:,3]>>8)/255*2-1]; z=1-np.abs(e).sum(1); f=np.clip(-z,0,None); n=np.c_[e-np.sign(e+1e-9)*f[:,None],z]; n/=np.linalg.norm(n,axis=1,keepdims=True); return p,n,x[:,4:]/65535,t
for k in range(8):
    a,b=f"egrelti_0_{k}",f"egrelti_1_{k}"; L0,L1,L2=al(b,0),al(b,1),al(b,2); yol_=lambda c:np.hypot(c[:,0],c[:,1]); orta=H.seyrelt(*L1,[0.36],capa=yol_,enbuyuk=1.4,tut=0.008)[0]; uzak=H.seyrelt(*L1,[0.17],capa=yol_,enbuyuk=1.9)[0]; o=E[a]["boy"][2]/E[b]["boy"][2]; olc=lambda l:(l[0]*o,l[1],l[2],l[3])
    H.paketle(a,[olc(orta),olc(uzak)],[0.0,0.018]); H.paketle(b,[L0,L1,orta,uzak],[0.0,0.012,0.019,0.036])
