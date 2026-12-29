"""cali_boy.py <largest scale>: no shrub larger than it grows: whoever was blown up beyond that goes back to it, standing where it stood."""
import os
import json, sys, numpy as np
Y = os.environ["KARASU_CALISMA"] + "/canli/public/yol/yerler.json"; P = json.load(open(Y)); EN = float(sys.argv[1]); n = 0
for ad in P:
    if not ad.startswith("cali_"): continue
    ks = []
    for m in P[ad]:
        o = len(m) - 12; k = float(np.linalg.norm([m[o], m[o + 4], m[o + 8]])); ks.append(k)
        if k > EN:
            f = EN * (0.82 + 0.18 * ((k * 97.3) % 1)) / k; n += 1
            for j in (0, 1, 2, 4, 5, 6, 8, 9, 10): m[o + j] *= f
    print(ad, len(ks), "olcek", np.percentile(ks, [0, 50, 90, 100]).round(2))
json.dump(P, open(Y, "w")); print("kucultulen", n)
