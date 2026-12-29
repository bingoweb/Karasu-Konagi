"""uc_yap.py: the wish tree's branches end thin and bend round (they ended in square cuts and bent in angles); its painted ribbons that hung like rods are taken away, their knots stay."""
import os
import json,sys,numpy as np
from pathlib import Path
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra, connected_components
from scipy.spatial import cKDTree
S=os.environ["KARASU_CALISMA"] + "/"; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import agac_ham as H
E0=S+"orman/dilek/once2032/"; Y=S+"canli/public/yol/"; J=json.load(open(E0+"esya.json"))
def ac(ad):
    j=J[ad]; ham=Path(E0+f"e_{ad}.bin").read_bytes(); lo,boy=np.array(j["kose"]),np.array(j["boy"]); D=[]
    for d in j["duzeyler"]:
        k=d["nokta"]; x=np.frombuffer(ham,np.uint16,k*6,d["yer"]).reshape(k,6).astype(float); t=np.frombuffer(ham,np.uint16 if d["kisa"] else np.uint32,d["ucgen"]*3,d["yer"]+k*12).reshape(-1,3).astype(np.int64)
        q=x[:,3].astype(int); e=np.stack([(q&255)/255*2-1,(q>>8)/255*2-1],-1); no=np.c_[e,1-np.abs(e).sum(1)]; al=no[:,2]<0; ex,ey=no[al,0].copy(),no[al,1].copy(); no[al,0]=(1-np.abs(ey))*np.where(ex>=0,1,-1); no[al,1]=(1-np.abs(ex))*np.where(ey>=0,1,-1); no/=np.linalg.norm(no,axis=1,keepdims=True)
        D.append([lo+x[:,:3]/65535*boy,no,x[:,4:]/65535,t])
    return D,[d["hata"] for d in j["duzeyler"]]
def uclar(p,t,ad):
    u,ne=np.unique(np.round(p/1e-4).astype(np.int64),axis=0,return_inverse=True); ne=ne.ravel(); n=len(u); P=np.zeros((n,3)); np.add.at(P,ne,p); P/=np.bincount(ne,minlength=n)[:,None]; T=ne[t]
    a=np.r_[T[:,0],T[:,1],T[:,2]]; b=np.r_[T[:,1],T[:,2],T[:,0]]; w=np.linalg.norm(P[a]-P[b],axis=1)+1e-6; G=csr_matrix((w,(a,b)),(n,n)); G=G.maximum(G.T); par,et=connected_components(G,False); buy=np.bincount(et)
    yeni=P.copy(); say=0; boylar=[]
    for c in np.flatnonzero(buy>=12):
        i=np.flatnonzero(et==c); kok=i[np.argmin(P[i,2]+0.0*P[i,0])] if buy[c]<buy.max() else i[np.argmin(P[i,2])]
        g=dijkstra(G[i][:,i],False,int(np.flatnonzero(i==kok)[0])); Pi=P[i]; ag=cKDTree(Pi)
        # an end: nothing near it lies farther from the root
        ad_=np.argsort(-g); kapali=np.zeros(len(i),bool)
        for v in ad_:
            if kapali[v] or not np.isfinite(g[v]): continue
            yk=ag.query_ball_point(Pi[v],0.05)
            if g[yk].max()>g[v]+1e-9: continue
            kapali[yk]=True
            # the last stretch before it, as one piece of the net
            ALT=0.55; bol=np.flatnonzero((g>g[v]-ALT)&(np.linalg.norm(Pi-Pi[v],axis=1)<ALT*1.02))
            if len(bol)<8: continue
            alt=G[i[bol]][:,i[bol]]; _,e2=connected_components(alt,False); bol=bol[e2==e2[np.flatnonzero(bol==v)[0]]]; s=g[v]-g[bol]
            # rings: centre and width by distance from the end
            nb=16; kn=np.linspace(0,ALT,nb+1); C=np.full((nb,3),np.nan); R=np.full(nb,np.nan)
            for k in range(nb):
                m=(s>=kn[k])&(s<kn[k+1]+0.01)
                if m.sum()>=3: C[k]=Pi[bol[m]].mean(0); R[k]=np.median(np.linalg.norm(Pi[bol[m]]-C[k],axis=1))
            iyi=np.flatnonzero(np.isfinite(R)&(R<0.035))
            if len(iyi)<3: continue
            # it stops where another branch joins: there the ring grows wide of a sudden
            son=iyi[-1]
            for a_,b_ in zip(iyi[:-1],iyi[1:]):
                if R[b_]>max(R[a_]*2.2,R[iyi[:2]].min()*3+0.004): son=a_; break
            m_=(kn[:-1]+kn[1:])/2; L=m_[son]
            if L<0.06: continue
            iy=iyi[iyi<=son]; Cx=np.stack([np.interp(m_,m_[iy],C[iy,k]) for k in range(3)],1); Cy=Cx.copy()
            for _ in range(5): Cy[1:son]=0.5*Cy[1:son]+0.25*(Cy[:son-1]+Cy[2:son+1]) if son>=2 else Cy[1:son]
            m=s<L; q=bol[m]; sq=s[m]; mer=np.stack([np.interp(sq,m_,Cx[:,k]) for k in range(3)],1); mey=np.stack([np.interp(sq,m_,Cy[:,k]) for k in range(3)],1); uz=min(L,0.40); in_=np.clip(sq/uz,0,1); olc=0.10+0.90*in_**0.75; gec=np.clip((L-sq)/(0.35*L),0,1)
            kay_=(mey-mer)*gec[:,None]+(Pi[q]-mer)*(olc-1)[:,None]*np.where(sq<uz,1,0)[:,None]
            if np.linalg.norm(kay_,axis=1).max()>max(0.035,1.6*np.nanmax(R[iy])) or np.linalg.norm(yeni[i[q]]-P[i[q]],axis=1).max()>1e-9: continue  # twigs beside it were counted in, or another end has it
            yeni[i[q]]=Pi[q]+kay_; say+=1; boylar.append(L)
    print(ad,"uc",say,"ort boy",round(float(np.mean(boylar)),3) if boylar else 0,"en cok kayma",round(float(np.linalg.norm(yeni-P,axis=1).max()),3)); return p+(yeni-P)[ne]
H.OUT=Y
if "agac" in sys.argv:
    D,h=ac("dilek_agac"); H.paketle("dilek_agac",[(uclar(p,t,k),n,uv,t) for k,(p,n,uv,t) in enumerate(D)],h)
if "bez" in sys.argv:
    D,h=ac("dilek_bez"); O=np.fromfile(E0+"e_dilek_bez_orta.bin",np.float32).reshape(-1,4); b=0; Dy=[]; Oy=[]
    for p,n,uv,t in D:
        o=O[b:b+len(p)]; b+=len(p); uz=(o[:,2]-p[:,2])>0.07; t=t[~uz[t].any(1)]; k=np.unique(t); y=np.full(len(p),-1); y[k]=np.arange(len(k)); Dy.append((p[k],n[k],uv[k],y[t])); Oy.append(o[k]); print("bez",len(p),"->",len(k),"ucgen",len(t))
    H.paketle("dilek_bez",Dy,h); np.concatenate(Oy).astype(np.float32).tofile(Y+"e_dilek_bez_orta.bin")
