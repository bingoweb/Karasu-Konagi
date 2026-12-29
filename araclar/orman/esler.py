"""esler.py: beside every shrouded body stands its mirror picture as a kind of its own; sixteen of each wait under the ground. Can be run again."""
import os
import json,shutil
Y=os.environ["KARASU_CALISMA"] + "/canli/public/yol/"; E=json.load(open(Y+"esya.json")); L=json.load(open(Y+"yerler.json"))
for k in("iri","kadin","kambur","bagli","nine"):
    a=f"olu_{k}"; b=a+"_es"; E[b]=E[a]; shutil.copy2(Y+f"e_{a}.bin",Y+f"e_{b}.bin"); L[a]=[[1,0,0,0,0,1,0,0,0,0,1,-50]]*16; L[b]=[[-1,0,0,0,0,1,0,0,0,0,1,-50]]*16
json.dump(E,open(Y+"esya.json","w")); json.dump(L,open(Y+"yerler.json","w")); print("ESLER",[a for a in E if a.startswith("olu_")])
