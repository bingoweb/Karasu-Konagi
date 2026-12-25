"""Lal's face, made more beautiful (the user: "özgün yüzü istemiyorum daha güzel bir kadın istiyorum").

The model's face read as a generic, slightly flat face: a low bridge, small eyes under a heavy lid, a flat midface and a
long, wide lower face with a chin that sat back. She is a very beautiful Anatolian woman, so on her own bones the face is
moved, never redrawn: a higher, straighter, narrower nose; larger almond eyes; cheekbones that stand forward; a finer jaw;
a shorter lower face and a chin that comes forward; a fuller upper lip. Every change is a smooth field in the upright
head (the frame of lal_yuz.npz), the same on both halves, a few millimetres at most; the eyeballs grow with their lids.

    uv run --no-project --with numpy python blender/sahne/varlik/lal_guzel_yap.py <lal_ag.npz> <lal_yuz.npz> <lal_guzel.npz>

lal_puruz.npz is read from beside lal_ag.npz (relax).
"""
import sys
from pathlib import Path

import numpy as np

MM = 0.001
EYE = np.array((-0.03116459, -0.12067774, 1.5298367))  # the right eyeball's middle, as the file has it (lal.py prints it)
EYE_GROWS = 1.12
# the eyeball's radius before it grows: it grows about its front, back into the socket, so its front and the lids on
# it stay where they were (grown about its middle, they stood 1.5 mm out of the face and a ridge ran round them, goggles)
EYE_R = 0.0117
EYE_IN = 3.0  # mm each eye moves towards the nose: the pupils 60 mm apart, the inner corners some 34 mm
RELAX = 200  # rounds of smoothing under the eyes (relax); 60 left half the step, y alone dragged the nose's side


def gauss(v, mid, width):
    return np.exp(-0.5 * ((v - mid) / width) ** 2)


def ramp(v, lo, hi):
    t = np.clip((v - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def fields(u, eye):
    """How far each point of the upright head moves, in metres."""
    x, y, z = u[:, 0], u[:, 1], u[:, 2]
    ax, side = np.abs(x), np.sign(x)
    out = np.zeros_like(u)
    front = ramp(-y, 0.10, 0.12)  # the face, not the inside of the head
    ones = np.ones_like(x)
    # the bridge of the nose starts high between the eyes and runs straight to the tip
    bridge = np.interp(z, (1.493, 1.503, 1.513, 1.523, 1.533, 1.543, 1.552, 1.561), (0.0, 1.4, 3.0, 3.6, 4.2, 4.4, 2.8, 0.8)) * MM
    out[:, 1] -= bridge * gauss(x, 0, 0.0070) * front
    # a narrower nose: its sides, its tip and its wings come in; the tip turns a little down. Each half comes in towards
    # the middle line, so there the push fades smoothly to nothing (with sign(x) the two halves crossed over it by 0.4 mm,
    # and down the tip of her nose the fold read as a crack)
    inward = np.tanh(x / 0.0015)
    out[:, 0] -= inward * (1.4 * MM * gauss(ax, 0.010, 0.004) * gauss(z, 1.515, 0.012)
                         + 1.1 * MM * gauss(ax, 0.006, 0.003) * gauss(z, 1.500, 0.006)
                         + 1.0 * MM * gauss(ax, 0.0065, 0.0025) * gauss(z, 1.530, 0.010)
                         + 3.0 * MM * gauss(ax, 0.016, 0.005) * gauss(z, 1.490, 0.008)) * front
    out[:, 2] -= 2.0 * MM * gauss(x, 0, 0.007) * gauss(z, 1.492, 0.005) * front
    # a finer tip, not a girl's button and not a round one: its lobes come in, it stays where it is (turned down further,
    # the nose read long and the midface with it)
    out[:, 0] -= inward * 1.5 * MM * gauss(ax, 0.008, 0.004) * gauss(z, 1.498, 0.006) * front
    # cheekbones high and forward; under them the cheek stays full, as a young woman's does, and curves down to the chin
    # (pushed out to the sides, over a hollow of four millimetres and a jaw drawn in, they made her gaunt and a man)
    cheek = gauss(ax, 0.054, 0.012) * gauss(z, 1.508, 0.009) * ramp(-y, 0.08, 0.10)
    out += np.stack([side * 0.32, -0.75 * ones, 0.35 * ones], 1) * (7.0 * MM * cheek)[:, None]  # 5.5: the cheek read flat
    under = gauss(ax, 0.048, 0.016) * gauss(z, 1.472, 0.017) * ramp(-y, 0.08, 0.10)
    out += np.stack([-side * 0.5, 0.5 * ones, 0 * ones], 1) * (0.8 * MM * under)[:, None]  # filled out instead, a blank plane
    # her face is not as wide as her skull at her ears, and these lie close
    wide = ramp(ax, 0.052, 0.068) * gauss(z, 1.508, 0.024) * ramp(-y, 0.01, 0.05)
    out[:, 0] -= side * 3.0 * MM * wide
    ear = ramp(ax, 0.070, 0.082) * gauss(z, 1.505, 0.030) * ramp(0.035 + y, -0.03, 0.01) * ramp(0.06 - y, 0, 0.02)
    out[:, 0] -= side * 6.0 * MM * ear
    narrow = ramp(ax, 0.030, 0.055) * gauss(z, 1.462, 0.022) * ramp(-y, 0.04, 0.07)
    out[:, 0] -= side * 0.8 * MM * narrow
    # a finer jaw, but a woman's, with its angle: pulled further in, the lower face became a girl's V and from the side
    # a flat, pinched plane from cheekbone to chin
    jaw = ramp(ax, 0.016, 0.040) * gauss(z, 1.438, 0.020) * ramp(-y, 0.05, 0.07)
    out[:, 0] -= side * 2.8 * MM * jaw
    angle = gauss(ax, 0.052, 0.010) * gauss(z, 1.432, 0.016) * ramp(-y, 0.0, 0.03)
    out[:, 0] -= side * 1.0 * MM * angle
    short = ramp(1.448 - z, 0, 0.016) * ramp(z, 1.385, 1.400) * gauss(x, 0, 0.030) * ramp(-y, 0.05, 0.08)
    out[:, 2] += 1.2 * MM * short
    # the chin forward, as far as the lower lip nearly, a little narrower and finer
    chin = gauss(x, 0, 0.018) * ramp(1.452 - z, 0, 0.022) * ramp(z, 1.395, 1.412) * ramp(-y, 0.085, 0.105)
    # measured on her profile: the chin 3 mm behind the lower lip, the lips 5 and 2 mm behind the line from nose to chin
    out[:, 1] -= 6.0 * MM * chin
    out[:, 2] += 0.6 * MM * chin
    out[:, 0] -= x * 0.18 * chin
    # and its point stands out from the fold under the lip: from the nose's tip to it the lips lie behind one line
    out[:, 1] -= 5.0 * MM * gauss(x, 0, 0.018) * gauss(z, 1.428, 0.010) * ramp(-y, 0.10, 0.12)  # narrow and strong it was a knob
    # under it the line to the neck is drawn up tight
    throat = gauss(x, 0, 0.028) * gauss(z, 1.412, 0.008) * ramp(-y, 0.080, 0.095) * ramp(0.125 + y, 0, 0.012)
    out[:, 2] += 3.5 * MM * throat
    out[:, 1] -= 2.0 * MM * throat
    # and her neck is slender under it, so that the line of her jaw stands clear of it from in front and from the side
    neck = ramp(ax, 0.012, 0.040) * ramp(z, 1.345, 1.385) * ramp(1.430 - z, 0, 0.018)
    out[:, 0] -= side * 5.0 * MM * neck
    out[:, 1] += 2.5 * MM * neck * ramp(-y, 0.02, 0.05)
    # a wider mouth with full lips and a drawn bow
    corner = gauss(ax, 0.022, 0.006) * gauss(z, 1.4635, 0.005) * front
    out[:, 0] += side * 2.8 * MM * corner
    out[:, 2] += 0.1 * MM * corner  # raised 1.6 mm, with her right corner filled, the mouth read as a smirk
    # the corners filled, so they end in the cheek and not in a dark pocket (the critic: a 15 mm pocket read as a smirk)
    out[:, 1] -= 1.2 * MM * gauss(ax, 0.025, 0.005) * gauss(z, 1.463, 0.005) * front
    mouth = gauss(x, 0, 0.015) * front
    # the lower lip as full as the upper and level with it: set back under it, the upper lip overhung like a lid
    out[:, 1] -= (-0.6 * MM * gauss(z, 1.472, 0.0042) + 1.5 * MM * gauss(z, 1.456, 0.0042)) * mouth
    out[:, 2] += 1.0 * MM * gauss(z, 1.475, 0.0030) * mouth
    bow = gauss(z, 1.4780, 0.0024) * front * (gauss(ax, 0.0042, 0.0022) - 0.7 * gauss(ax, 0.0, 0.0018))
    out[:, 2] += 1.3 * MM * bow  # at 0.8 mm, seen from above, the upper lip read as one thin line
    # a taller upper lip: its red stretches 1.5 mm up from the parting, the philtrum above gives way to it
    taper = np.clip(1 - (ax / 0.024) ** 2, 0, 1) * front
    rise = np.where(z <= 1.4770, np.clip((z - 1.4640) / 0.0130, 0, 1), np.clip((1.4850 - z) / 0.0080, 0, 1))
    out[:, 2] += 2.3 * MM * rise * taper
    fall = np.where(z >= 1.4520, np.clip((1.4635 - z) / 0.0115, 0, 1), np.clip((z - 1.4400) / 0.0120, 0, 1))
    out[:, 2] -= 2.2 * MM * fall * taper
    # larger eyes: lids and socket grow round each eyeball, and the ball with them (lal.py); the brow does not move
    for c in (eye, eye * (-1, 1, 1)):
        d = u - c
        inner = np.sqrt((d[:, 0] / 0.016) ** 2 + (d[:, 1] / 0.020) ** 2 + (d[:, 2] / 0.0105) ** 2)
        outer = np.sqrt((d[:, 0] / 0.028) ** 2 + (d[:, 1] / 0.030) ** 2 + (d[:, 2] / 0.021) ** 2)
        w = np.where(inner <= 1, 1.0, 1 - ramp(inner - 1, 0, np.maximum(inner / np.maximum(outer, 1e-9) - 1, 1e-6)))
        w = w * w * (3 - 2 * w) * (outer < 1)  # eased out over a wide ring: a narrow one pressed a crease round the eye, goggles
        out += (d - (0, -EYE_R, 0)) * ((EYE_GROWS - 1) * w)[:, None]
        # almond: the outer corner rises
        out[:, 2] += 1.0 * MM * gauss(np.abs(d[:, 0]), 0.0150, 0.0065) * (np.abs(u[:, 0]) > np.abs(c[0])) * gauss(d[:, 2], 0, 0.008) * (outer < 1)
    # heavy lids: the upper lid comes down 1.2 mm and the lower one up 0.6 mm over the iris (more pushed a bag up under
    # the eye, a hard oval ridge); each turns about the
    # eyeball's middle, so it stays on the ball. Measured on her: the lid margins lie some 4.5 mm above and below it.
    for c in (eye, eye * (-1, 1, 1)):
        d = u + out - (c + (0, (EYE_GROWS - 1) * EYE_R, 0))  # about the grown ball's middle
        far = np.linalg.norm(d, axis=1)
        dz, dy = d[:, 2] / MM, d[:, 1] / MM
        gate = ramp(-dy, 2.0, 6.0) * ramp(0.0225 - far, 0, 0.006) * gauss(d[:, 0], 0, 0.0095)
        turn = (0.100 * ramp(dz, 1.0, 3.5) * (1 - ramp(dz, 7.5, 13.0)) - 0.050 * ramp(-dz, 1.0, 3.0) * (1 - ramp(-dz, 4.5, 8.5))) * gate
        cos, sin = np.cos(turn), np.sin(turn)
        y2 = d[:, 1] * cos - d[:, 2] * sin
        z2 = d[:, 1] * sin + d[:, 2] * cos
        out[:, 1] += y2 - d[:, 1]
        out[:, 2] += z2 - d[:, 2]
    # under each eye the fold between lid and cheek filled (measured on her: the lid stood 1.45 mm out of it, a roll
    # round the eye that read as goggles); the lid then runs smoothly into the cheek, as on a young woman
    for c in (eye, eye * (-1, 1, 1)):
        d = u - c
        ring = np.sqrt((d[:, 0] / 0.024) ** 2 + (d[:, 2] / 0.0128) ** 2)
        # measured down from the lid: it lay flat from 6 to 12 mm, then broke into the cheek's slope; lit from below the
        # flat read as a bag and the break as a crease. Now it falls evenly: filled at 11-15 mm, 6-8 mm a little back
        front_ = ramp(-d[:, 2], 0.002, 0.007) * ramp(-d[:, 1], 0.004, 0.008)
        out[:, 1] -= 1.2 * MM * gauss(ring, 1.0, 0.20) * front_
        out[:, 1] += 0.6 * MM * gauss(ring, 0.55, 0.12) * front_
    # the eyes sit closer: each socket, its lids and the ball in it (lal.py) move towards the nose; the middle stays
    for c in (eye, eye * (-1, 1, 1)):
        d = u - c
        inner = np.sqrt((d[:, 0] / 0.017) ** 2 + (d[:, 1] / 0.020) ** 2 + (d[:, 2] / 0.012) ** 2)
        outer = np.sqrt((d[:, 0] / 0.027) ** 2 + (d[:, 1] / 0.026) ** 2 + (d[:, 2] / 0.020) ** 2)
        w = np.where(inner <= 1, 1.0, 1 - ramp(inner - 1, 0, np.maximum(inner / np.maximum(outer, 1e-9) - 1, 1e-6))) * (outer < 1)
        out[:, 0] -= np.sign(c[0]) * EYE_IN * MM * w
    return out


def relax(u, move, eye, quads, lump):
    """Under each eye the band from the lower lid to the cheek smoothed in depth. The model's own bag stood there; the
    fields above made it smaller but left its lower edge a step 13 mm under the eye (measured on her: 0.9 mm in one
    millimetre, then flat), and lit from below the step read as a crease and the flat above it as a bag. Smoothed, it
    falls evenly from the lid to the cheek; the lid's rim and the cheek stay where they are. It is the skin as lal.py
    leaves it that is smoothed: there a shape key takes the model's fine lumps away (lal_puruz.npz, `lump` here in the
    upright frame), the old crease among them, and on a band smoothed without it that put a ridge 0.6 mm high back."""
    v = u + move - lump
    w = np.zeros(len(u))
    for c in (eye, eye * (-1, 1, 1)):
        d = v - (c - (np.sign(c[0]) * EYE_IN * MM, 0, 0))  # from where the eye now sits
        ring = np.sqrt((d[:, 0] / 0.020) ** 2 + (d[:, 2] / 0.0135) ** 2)
        w = np.maximum(w, ramp(ring, 0.50, 0.65) * (1 - ramp(ring, 1.30, 1.50)) * ramp(-d[:, 2], 0.003, 0.006) * (d[:, 1] < 0))
    e = np.concatenate([quads[:, [0, 1]], quads[:, [1, 2]], quads[:, [2, 3]], quads[:, [3, 0]]])
    e = e[e[:, 0] != e[:, 1]]
    n = len(u)
    count = np.maximum(np.bincount(e.ravel(), minlength=n), 1)
    p = v.copy()
    for k in range(RELAX):
        if k % 10 == 0:  # along the skin's normal only, so it does not slide under its texture
            nq = np.cross(p[quads[:, 2]] - p[quads[:, 0]], p[quads[:, 3]] - p[quads[:, 1]])
            nv = np.stack([np.bincount(quads[:, i], nq[:, q], n) for i in range(4) for q in range(3)]).reshape(4, 3, n).sum(0).T
            nv /= np.maximum(np.linalg.norm(nv, axis=1, keepdims=True), 1e-12)
        mean = np.stack([(np.bincount(e[:, 0], p[e[:, 1], q], n) + np.bincount(e[:, 1], p[e[:, 0], q], n)) / count for q in range(3)], 1)
        p += (0.5 * w * np.einsum("ij,ij->i", mean - p, nv))[:, None] * nv
    return move + (p - v)


def main(ag, yuz, to):
    d, f = np.load(ag), np.load(yuz)
    co = d["co"].astype(np.float64)
    co[f["yer"]] = f["co"]
    rot, pc, qc = f["don"], f["pc"], f["qc"]
    u = (co - qc) @ rot + pc
    eye = (EYE - qc) @ rot + pc
    # the lumps as lal.py takes them away: not where the face was rebuilt (lal_yuz.npz "dol"), its flesh aside
    built = np.zeros(len(co))
    built[f["yer"]] = f["dol"]
    lump = np.load(Path(ag).with_name("lal_puruz.npz"))["mm"].astype(np.float64) / 1000 * (1 - built)[:, None]
    move = relax(u, fields(u, eye), eye, d["dortgen"], lump @ rot)
    moved = np.flatnonzero(np.linalg.norm(move, axis=1) > 1e-6)
    # a mistyped height once left her chin alone and moved her thigh and foot instead, and nothing showed it
    assert co[moved, 2].min() > 1.30, f"the face's fields reach down to {co[moved, 2].min():.2f} m"
    new = co[moved] + move[moved] @ rot.T
    size = np.linalg.norm(move[moved], axis=1) / MM
    print("tasinan kose", len(moved), "mm p50/p95/max", np.round(np.percentile(size, (50, 95, 100)), 2))
    shift = (np.array((EYE_IN * MM, 0, 0)) @ rot.T).astype(np.float32)  # the right eye's move, in the file's frame
    front = (np.array((0, -EYE_R, 0)) @ rot.T).astype(np.float32)  # from the ball's middle to the front it grows about
    np.savez(to, yer=moved.astype(np.int32), co=new.astype(np.float32), goz_buyur=np.float32(EYE_GROWS), goz_kay=shift, goz_on=front, goz_u=eye.astype(np.float32))


if __name__ == "__main__":
    main(*sys.argv[1:4])
