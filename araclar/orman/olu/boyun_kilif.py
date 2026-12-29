"""boyun_kilif.py: how far out the shroud of the one who stands close lies round her neck's axis: what hair and rope are laid on."""
import os
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter, maximum_filter
S = os.environ["KARASU_CALISMA"]
AX, AY = 0.009, -0.074; ZA, ZU, DZ = 0.60, 1.528, 0.004; NT, NZ = 360, round((ZU - ZA) / DZ) + 1


def kilif():
    """How far out the cloth stands round the neck's axis: by angle (a degree) and height (4 mm)."""
    f = S + "/orman/olu5/pis_yakin/olu_yakin/"; P = np.fromfile(f + "nokta.ham", np.float32).reshape(-1, 3); t = P[np.fromfile(f + "ucgen.ham", np.uint32).reshape(-1, 3)]
    r = np.random.default_rng(0).random((len(t), 24, 2)); s = np.sqrt(r[..., :1]); w = np.concatenate([1 - s, s * (1 - r[..., 1:]), s * r[..., 1:]], -1); q = (w[..., None] * t[:, None]).sum(2).reshape(-1, 3); q = q[(q[:, 2] > ZA) & (q[:, 2] < ZU)]
    a = np.degrees(np.arctan2(q[:, 1] - AY, q[:, 0] - AX)).astype(int) % 360; R = np.hypot(q[:, 0] - AX, q[:, 1] - AY); k = np.clip(np.round((q[:, 2] - ZA) / DZ).astype(int), 0, NZ - 1); G = np.full((NT, NZ), -1.0); np.maximum.at(G, (a, k), R)
    G3 = np.vstack([G, G, G]); G3 = G3[tuple(distance_transform_edt(G3 < 0, return_distances=False, return_indices=True))]; return gaussian_filter(maximum_filter(G3, (3, 3)), (2.0, 1.2))[NT : 2 * NT]  # what lies on it lies on its ridges


G = kilif()


def disari(a, z):
    a, b = np.degrees(a) % 360, np.clip((z - ZA) / DZ, 0, NZ - 1.001); i, j = a.astype(int) % 360, b.astype(int); f, g = a - np.floor(a), b - j; i2 = (i + 1) % 360
    return (G[i, j] * (1 - f) + G[i2, j] * f) * (1 - g) + (G[i, j + 1] * (1 - f) + G[i2, j + 1] * f) * g
