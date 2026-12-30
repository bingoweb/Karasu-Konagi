"""ip_ucu.py -- run after yer.py: the four ropes of the coffin that nobody carries: how far from its knot each point lies along the rope, and which rope it is; by that they stir (e_havada_ip_orta.bin)."""
import json, os, sys
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
S = os.environ["KARASU_CALISMA"]; O = Path(S + "/canli/public/sapel"); k = json.load(open(O / "esya.json"))["havada_ip"]; D = json.load(open(S + "/sapel/ham/yer.json")); N = {n[0]: np.array(n[2]).reshape(3, 4)[:, 3] for n in D["nesne"] if n[0].startswith("SAPEL_havada_ip_")}; M = np.array(json.load(open(O / "yerler.json"))["havada_ip"][0]).reshape(3, 4)[:, 3]
dugum = np.array([N[f"SAPEL_havada_ip_{i}"] - M for i in range(1, 5)]); ham = (O / "e_havada_ip.bin").read_bytes(); d = k["duzeyler"]; p = []; ucg = []; bas = 0
for q in d: p.append(np.frombuffer(ham[q["yer"]:q["yer"] + 12 * q["nokta"]], np.uint16).reshape(-1, 6)[:, :3] / 65535 * np.array(k["boy"]) + np.array(k["kose"])); n = q["ucgen"] * 3; b = q["yer"] + 12 * q["nokta"]; ucg.append(np.frombuffer(ham[b:b + n * (2 if q["kisa"] else 4)], np.uint16 if q["kisa"] else np.uint32).astype(int) + bas); bas += q["nokta"]
P = np.vstack(p); T = np.concatenate(ucg).reshape(-1, 3); _, ay = np.unique(np.round(P * 1e4).astype(int), axis=0, return_inverse=True); ay = ay.ravel(); t = ay[T]; kac, et = connected_components(coo_matrix((np.ones(2 * len(t)), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), shape=(ay.max() + 1,) * 2), directed=False); et = et[ay]; uz = np.linalg.norm(P[:, None] - dugum[None], axis=2); ip = np.zeros(len(P), int); kim = {}
buyuk = [e for e in range(kac) if (et == e).sum() > 60]
for e in range(kac): kim[e] = int(uz[et == e].min(0).argmin())
from scipy.spatial import cKDTree
b = np.isin(et, buyuk); ag = cKDTree(P[b]); eb = et[b]
for e in range(kac):
    if e not in buyuk: q = np.flatnonzero(et == e); kim[e] = kim[eb[ag.query(P[q])[1][0]]]
ip = np.array([kim[e] for e in et]); w = uz[np.arange(len(P)), ip]; w = np.clip((w - 0.03) / 0.85, 0, 1.2)
np.c_[w, ip * 1.9 + 0.4, np.where(ip % 2, 1.0, -1.0), np.zeros(len(P))].astype(np.float32).tofile(O / "e_havada_ip_orta.bin"); print("IPUCU", kac, "parca", np.bincount(ip), "en uzak", round(float(w.max()), 2))
