"""dal_al.py x,y,z length: takes one broken-looking spur off the wish tree, from its end back to where it leaves its branch."""
import os
import json,sys,numpy as np
from pathlib import Path
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
S=os.environ["KARASU_CALISMA"] + "/"; src=open(os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/dilek/uc_yap.py",encoding="utf-8").read(); g={}; exec(src[:src.index("def uclar")].replace('E0=S+"orman/dilek/once2032/"','E0=S+"canli/public/yol/"'),g)
H=g["H"]; H.OUT=S+"canli/public/yol/"; U=np.array(list(map(float,sys.argv[1].split(",")))); L=float(sys.argv[2]); m_=json.load(open(S+'canli/public/yol/yerler.json'))['dilek_agac'][0]; m_=np.array([x for x in m_ if not isinstance(x,str)],float).reshape(3,4); U=np.linalg.solve(m_[:,:3],U-m_[:,3]); print('kendi yerinde',U.round(2)); D,h=g["ac"]("dilek_agac"); Y=[]
for p,n,uv,t in D:
    u,ne=np.unique(np.round(p/1e-4).astype(np.int64),axis=0,return_inverse=True); ne=ne.ravel(); T=ne[t]; P=np.zeros((len(u),3)); P[ne]=p; a=np.r_[T[:,0],T[:,1],T[:,2]]; b=np.r_[T[:,1],T[:,2],T[:,0]]; G=csr_matrix((np.linalg.norm(P[a]-P[b],axis=1)+1e-6,(a,b)),(len(u),len(u))); G=G.maximum(G.T)
    d0=np.linalg.norm(P-U,axis=1); v=int(np.argmin(d0)); s=dijkstra(G,False,v,limit=L+0.1); cik=s[T].max(1)<L; print("en yakin",round(float(d0[v]),3),"cikan",int(cik.sum())); Y.append((p,n,uv,t[~cik] if d0[v]<0.08 else t))
H.paketle("dilek_agac",Y,h)
