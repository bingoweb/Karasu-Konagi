"""maske_yumusat.py: the ruts' water was cut out square by square of two centimetres; its mask runs out softly instead (the shader draws the edge by depth and clods)."""
import os
import shutil,numpy as np
from pathlib import Path
from scipy import ndimage as nd
f=Path(os.environ["KARASU_CALISMA"] + "/canli/public/yol/yol_c.bin"); y=f.with_name("yol_c_kare.bak"); k=Path(os.environ["KARASU_CALISMA"] + "/orman/yol_c_kare.bin")
if not k.exists(): shutil.copy2(f,k)
c=np.fromfile(k,np.uint8).reshape(5880,608,4).copy()
for a in (0,304): m=c[:,a:a+304,1].astype(np.float32)/255; m=nd.binary_closing(m>0.5,iterations=2,structure=np.ones((3,3))).astype(np.float32); c[:,a:a+304,1]=np.round(nd.gaussian_filter(m,2.4,mode="nearest")*255)
f.write_bytes(c.tobytes()); print("maske",np.unique(c[...,1]).size)
