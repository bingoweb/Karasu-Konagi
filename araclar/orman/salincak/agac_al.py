"""agac_al.py: trees taken out for good, near mesh and far card alike: one that rose out of the follower's head where he first sees her. Can be run again."""
import os
import json, numpy as np
Y = os.environ["KARASU_CALISMA"] + "/canli/public/yol/"; YOK = [(23.48, -13.15)]; n = 0
uzak = lambda x, y: min(np.hypot(x - a, y - b) for a, b in YOK) > 0.05
L = json.load(open(Y + "yerler.json")); A = json.load(open(Y + "agac.json"))
for ad, x in L.items():
    if ad.startswith(("cam_", "goknar_")): k = len(x); L[ad] = [v for v in x if uzak(v[-9], v[-5])]; n += k - len(L[ad])
k = len(A["yerler"]); A["yerler"] = [v for v in A["yerler"] if uzak(v[0], v[1])]; json.dump(L, open(Y + "yerler.json", "w")); json.dump(A, open(Y + "agac.json", "w")); print("AGAC cikan", n, k - len(A["yerler"]))
