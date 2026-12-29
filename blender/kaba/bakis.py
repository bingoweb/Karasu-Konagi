"""A place on the visitor's way as he sees it, drawn by Cycles in the one night that began at the lake: the same sky and moon and the same measure of light
(78 W are one candela), so that nobody walks out of one film into another. Whatever lights it can be seen, or he holds it himself: the moon between the crowns,
the lantern he carries, those that the dead's people have left burning (fener.py), the headlight that still shines up the road after him where it begins, and
the lantern that stands far ahead on it and that he never reaches. A thin haze parts near trees from far ones, over the ground creeps a fog that runs into every
pit and fills it, and round the far lantern stands a bank of it, into which trunks and dead throw their shadows. The night's air carries it on (esinti.py).

blender -b <scene> -P blender/kaba/bakis.py -- <folder> KAM_x=name ... [--olcek= --ornek= --alan=x0,x1,y0,y1]
"""
import contextlib
import functools
import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from kaba import duman, esinti, fener, kiyi, otur, sis

from sahne import ayakkabilar as ay

# metres from his eye to the flame in his hand: ahead, to the left, down. The arm half stretched out, at the height of his hip; where the view would show the
# lantern there, the arm hangs beside him: his hand is not drawn, and a lantern without one would float
HAND, HANGS = (0.55, 0.42, 0.62), (0.22, 0.42, 1.05)
CARRIED = 420.0  # watts of the lantern he carries: 5.4 candela, a wick turned up
NEAR = ((-9.0, 9.0), (-3.0, 21.0), (-1.8, 4.5)), (0.075, 0.075, 0.075)  # round him; +y is where he looks, z 0 the ground he stands on; down to the floor of his own grave
AFAR = ((-32.0, 32.0), (-3.0, 77.0), (-4.0, 6.0)), (0.2, 0.2, 0.2)  # the rest of the ground he can see
ROUND, FINE = (11.2, 13.6, 7.2), 0.10  # round the far lantern: so far aside, along and up; its cells
OVER = (*sis.WIDE[0][:2], (-6.0, 30.0)), sis.WIDE[1]  # the haze over all of it, also where the ground falls away from him
CREEP = 0.030, 0.42  # the fog over the ground, per metre (as in sis.py: next to drops that throw as much to every side); how high it reaches: a man's knee
SHEET = 0.22, 6.0, 24.0  # and that which has sunk to his knees at the lake: it still lies on the road and thins out, so many metres from the water. The road shows through
BANK = 0.045, 9.5, 3.4  # the bank round the far lantern: per metre, so far about it, so high
# a view's exposure in stops; the watts he carries and in which hand (1 the left, -1 the right); how thick the creeping fog is against CREEP; which moment of the
# air; how far ahead on the road the other lantern stands and how far left of its middle (None: not to be seen from here)
PLAIN = {"poz": 0.6, "fener": CARRIED, "el": 1, "yer": 1.0, "an": 20.0, "onde": None}
INSIDE = "KAM_ic_", "KAM_dehliz", "KAM_kemiklik"  # rooms and passages under the ground: no wood's fog comes in there
VIEWS = {
    "KAM_yol_fener": {"fener": 200.0, "poz": -0.6},  # three views bent down over what a lantern on the ground shows
    "KAM_taban_fener": {"fener": 200.0},
    "KAM_iz_fener": {"fener": 85.0, "poz": -0.6},
    "KAM_dilek_fener": {"fener": 200.0, "poz": -0.4},  # an arm's length from the child's cap
    "KAM_yol": {"onde": (31.5, 0.7)},  # behind the lone one (oluler.py), who stands dark before its glow
    "KAM_mezar_bas": {"el": -1, "poz": 1.0},  # on his left stands the tower's corner, that burnt white
    # hers alone shines out of the grave and into it, his stands behind him
    "KAM_mezar_son": {"fener": 0.0, "poz": 0.6},
    "KAM_mezar_dip_fener": {"fener": 0.0, "poz": 0.0},
    "KAM_sapel_lal": {"fener": 35.0, "poz": 0.45, "yer": 0.35},  # turned down when it fell: brighter it burnt her face white and hung as a ball in the fog
    "KAM_mezar_ust": {"fener": 0.0},  # it burns down there, and in his hand behind the wall
    "KAM_sapel_tas_fener": {"fener": 110.0, "poz": 0.8},  # he has put it down on the stone: brighter it burnt a hole into it
    "KAM_sapel_geri": {"poz": 1.3},
    "KAM_sapel_son": {"poz": 1.3},
}


def world():
    """What the files of the road know, asked as cek.py asks them: in one common space."""
    g = {"KABA_KOK": str(HERE), "KABA_TEK": False, "__name__": "kaba"}
    for f in ("dis", "gece", "orman", "yol"):
        exec(compile((HERE / f"{f}.py").read_text(encoding="utf-8"), f, "exec"), g)  # noqa: S102
    return g


ROUND_ABOUT = [(Vector(d), 1.0) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]


def reaches(faces, dx, dy, dz):
    """The share of a lamp's light that comes so far from it, along the world's axes. faces: what it sees (far_off). What stands before a place is asked in a few
    points round about, so that a shadow is as soft as a grid is coarse."""
    dx, dy, dz = np.broadcast_arrays(dx, dy, dz)
    res = np.ones(dx.shape, np.float32)
    for turn, wide, z in faces:
        x, y, back = (dx * turn[0, k] + dy * turn[1, k] + dz * turn[2, k] for k in range(3))
        # a hair wider than the picture: a place just between two of them belonged to neither, and there the light went through walls
        here, size = (back < -1e-3) & (np.maximum(np.abs(x), np.abs(y)) <= -(wide + 1e-5) * back), len(z)
        if not here.any():
            continue
        far = -back[here]
        u, v = ((c[here] / far / wide + 1) / 2 * size - 0.5 for c in (x, y))
        free = np.zeros(u.shape, np.float32)
        for du, dv in ((0, 0), (1.5, 0.5), (-0.5, 1.5), (-1.5, -0.5), (0.5, -1.5)):
            i, j = np.clip(np.rint(v + dv).astype(int), 0, size - 1), np.clip(np.rint(u + du).astype(int), 0, size - 1)
            free += z[i, j] > far - 0.03  # Blender's depth goes straight ahead, not along the ray (measured)
        res[here] = free / 5
    return res


@contextlib.contextmanager
def far_off(sc, size=512, spared=()):
    """For as long as it is open the night has no air, and take(lamp, ways) tells how far that lamp's light goes to every side before it meets something: from six
    pictures of what it sees, or for a beam from one (ways: where to, and how far aside the picture reaches at one metre). spared: what throws no shadow in it."""
    with sis.depths(sc, size, [o for o in sc.objects if (o.type == "VOLUME" or o in spared) and not o.hide_render]) as take:
        def shines(lamp, ways=ROUND_ABOUT):
            faces = []
            for d, wide in ways:
                place = Matrix.Translation(lamp) @ d.to_track_quat("-Z", "Y").to_matrix().to_4x4()
                # so near, because a lantern's own cap, tank and pipes stand in its light, and a candle's wax
                faces.append((np.array(place.to_3x3()), wide, np.minimum(take(place, angle=2 * math.atan(wide), clip_start=0.006, clip_end=200.0), 1e3)))
            return functools.partial(reaches, faces)
        yield shines


def fog_before(g, thick, lamp, steps=14):
    """How much fog the lamp's light has gone through when it comes to each point of the grid."""
    out, at = np.zeros(g.shape, np.float32), [v - np.float32(c) for v, c in zip((g.x, g.y, g.z), lamp, strict=True)]
    long = np.sqrt(at[0] ** 2 + at[1] ** 2 + at[2] ** 2)
    for k in range(steps):
        way = [(np.float32(c - q[0]) + v * np.float32((k + 0.5) / steps)) / np.float32(d) for v, c, q, d in zip(at, lamp, g.axes, g.cell, strict=True)]
        out += esinti.sample(thick, np.broadcast_arrays(*way), (False, False, False))
    return out / steps * long


def material():
    m = bpy.data.materials.get("SIS_hava")
    if not m:
        m, n = ay.fresh("SIS_hava")
        parts = [n.add("VolumeAbsorption", Color=(0.0, 0.0, 0.0), Density=n.attribute("density")), n.add("Emission", Color=fener.RENK, Strength=n.attribute("isik")),
                 n.add("Emission", Color=kiyi.AMPUL, Strength=n.attribute("far")), n.add("Emission", Color=kiyi.AY_RENK, Strength=n.attribute("gece"))]
        n.put(n.add("OutputMaterial").inputs["Volume"], kiyi.added(n, parts))
    return m


class Place:
    """Where he stands and looks, and everything that hangs in the air there."""

    def __init__(self, sc, cam, ground):
        self.sc, self.cam = sc, cam
        self.eye = cam.matrix_world.translation.copy()
        look = cam.matrix_world.to_quaternion() @ Vector((0, 0, -1))
        self.ahead = Vector((look.x, look.y, 0)).normalized()
        self.left = Vector((-self.ahead.y, self.ahead.x, 0))
        self.mark = bpy.data.objects.get("SIS_yer") or bpy.data.objects.new("SIS_yer", None)
        if not self.mark.users_collection:
            sc.collection.objects.link(self.mark)
        low = float(ground(np.array([self.eye[:2]]))[0])
        self.mark.matrix_world = Matrix.Translation((self.eye.x, self.eye.y, low)) @ Matrix.Rotation(math.atan2(self.ahead.y, self.ahead.x) - math.pi / 2, 4, "Z")
        bpy.context.view_layer.update()
        self.back = self.mark.matrix_world.inverted()
        self.spin = np.array(self.mark.matrix_world.to_3x3())
        self.ground = ground

    def lies(self, g, every):
        """How high the ground is under each column of the grid: once as the fog lies on it, which runs into a pit and fills it to the brim, and once how deep it goes there."""
        x, y = g.axes[0][::every], g.axes[1][::every]
        at = np.stack(np.meshgrid(x, y, indexing="ij"), -1).reshape(-1, 2)
        m = np.array(self.mark.matrix_world)
        h = self.ground(at @ m[:2, :2].T + m[:2, 3]).reshape(len(x), len(y)) - m[2, 3]
        h = np.where(h < -50, -9.0, h).astype(np.float32)

        def round_about(h, how):
            p = np.pad(h, 1, mode="edge")
            return how([p[i:i + len(x), j:j + len(y)] for i in range(3) for j in range(3)], axis=0)
        out = []
        for z in (round_about(round_about(h, np.max), np.min), round_about(h, np.min)):
            for k in (0, 1):
                z = sis.along(z, (g.axes[k] - g.axes[k][0]) / (every * g.cell[k]), k)
            out.append(z[..., None])
        return out

    def night(self):
        moon = (self.back.to_3x3() @ bpy.data.objects["AY"].matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
        return moon, kiyi.AY, kiyi.GOK_SISTE, sis.seen_from(self.sc, self.mark, moon, 1.0), sis.seen_from(self.sc, self.mark, (0.0, 0.02, 1.0), 4.0)

    def lamps(self):
        """Every flame that burns where its light can reach the fog he sees (fener.lit): its place, its watts and how far it shines to every side."""
        burning = [o for o in self.sc.objects if o.type == "LIGHT" and o.data.type == "POINT" and o.name.endswith("_isik") and not o.hide_render
                   and any(not c.hide_render for c in o.users_collection) and all(a - 6 < c < b + 6 for (a, b), c in zip(AFAR[0], self.back @ o.matrix_world.translation, strict=True))]
        if not burning:
            return []
        with far_off(self.sc, spared=[o for o in self.sc.objects if o.name.endswith(("_fener_cam", "_alev", "_alevi"))]) as take:  # glass and flame let it through
            return [(self.back @ o.matrix_world.translation, o.data.energy, take(o.matrix_world.translation)) for o in burning]

    def thickness(self, name, g, lumps, key, far):
        lump, slow = lumps(5.0, (1.0, 1.0, 2.2)), lumps(26.0, (1.0, 1.0, 1.5), 7.3, fine=False)
        brim, deep = self.lies(g, max(1, round((0.8 if name == "yerde" else 0.6) / g.cell[0])))
        above, lies = g.z - brim, key["yer"] * CREEP[0]
        if "KIYI" in bpy.data.objects:
            to = bpy.data.objects["KIYI"].matrix_world.inverted() @ self.mark.matrix_world
            lies = lies + (SHEET[0] - lies) * (1 - sis.step(*SHEET[1:], np.float32(to[1][0]) * g.x + np.float32(to[1][1]) * g.y + np.float32(to[1][3]) + 4 * slow))
        thick = lies * (1 - sis.step(0.0, 1.0, above / np.maximum(CREEP[1] * (1 + 0.5 * slow + 0.25 * lump), 0.08)))
        if far is not None:
            off = np.hypot(g.x - np.float32(far.x), g.y - np.float32(far.y)) / BANK[1]
            thick = thick + BANK[0] * (1 - sis.step(0.45, 1.0, off + 0.16 * slow)) * (1 - sis.step(0.35, 1.0, above / BANK[2] + 0.22 * slow))
        return (thick * np.exp(0.8 * np.clip(lump, -2.5, 2.0) - 0.32) * sis.step(-0.1, 0.0, g.z - deep)).astype(np.float32)

    def behind_him(self, lamp, g, key, far, carried):
        """How much fog the headlight's light has gone through when it comes to the first slice of the grid: it burns behind his back, before the grid begins."""
        (y0, _), cell = g.box[1], g.cell[1]
        if lamp.y > y0:
            raise SystemExit("BAKIS: far önünde yanıyor; ışığının sisteki yolu yalnız arkasından gelirken hesaplanır")
        back = sis.Grid((g.box[0], (y0 - math.ceil((y0 - lamp.y) / cell) * cell, y0 + cell), g.box[2]), g.cell)  # its last slice is the first one of the other
        return sis.through_the_fog(back, self.thickness("yerde", back, carried.on(back), key, far), lamp)[:, -1]

    def warmed(self, g, lamp):
        """A lantern gives two hundred watts of heat. Let down into a grave it has dried the two cubic metres of air in it within a few breaths, and what runs in over the
        edge dries as well: no fog stands there up to the brim. How much is left at each point; where the lamp burns in no pit, all of it."""
        dx, dy = np.meshgrid(g.axes[0] - lamp.x, g.axes[1] - lamp.y, indexing="ij")
        near, m = np.hypot(dx, dy) < 2.2, np.array(self.mark.matrix_world)
        if near.sum() < 60:
            return np.float32(1)
        h = self.ground(np.stack([dx[near] + lamp.x, dy[near] + lamp.y], -1) @ m[:2, :2].T + m[:2, 3]) - m[2, 3]
        side = np.minimum((np.arctan2(dy[near], dx[near]) / math.pi + 1) * 4, 7).astype(int)
        brim = min(h[side == k].max() for k in range(8))  # the lowest place of the bank all round it
        if brim < lamp.z + 0.3:
            return np.float32(1)
        left = np.ones(dx.shape, np.float32)
        left[near] = sis.step(brim - 0.5, brim - 0.15, h)
        return np.where(g.z < brim, left[..., None], np.float32(1))

    def headlight(self, percent):
        """The lamp down at the lake, where any of it still comes to him: where it is, and what of it arrives at each point of a grid, past the dead who stand
        before it, past him and past the wood, but for the fog."""
        lamp = bpy.data.objects.get("D1_far_0")
        if not lamp or lamp.hide_render or (lamp.matrix_world.translation - self.eye).length > 60:
            return None
        turn = lamp.matrix_world.to_3x3()
        aim, at = turn @ Vector((0, 0, -1)), self.back @ lamp.matrix_world.translation
        shades, to = kiyi.shadows(percent), np.array(lamp.parent.matrix_world.inverted() @ self.mark.matrix_world)
        # reed is thinner than its shadow would say (kiyi.headlight)
        with far_off(self.sc, 2048, [o for o in lamp.users_collection[0].objects if o.name.startswith(("KIYI_kamis", "D1_araba"))]) as take:
            comes = take(lamp.matrix_world.translation, ((aim, 0.70),))

        def once(g):
            r = sis.away_from(g, at)
            way = [sum(np.float32(to[k, q]) * v for q, v in enumerate((g.x, g.y, g.z))) + np.float32(to[k, 3] - kiyi.FAR[k]) for k in range(3)]  # from the lamp, in the frame of the shore
            ahead, past = np.maximum(way[1], 0.1), np.float32(1)
            for off, wide, high, picture in shades:
                w, h = picture.shape
                blur = max(1, round(g.cell[0] / float(np.median(ahead)) / (2 * wide / w)))
                p = np.pad(picture[: w // blur * blur, : h // blur * blur].reshape(w // blur, blur, h // blur, blur).mean((1, 3)), 1, constant_values=1.0)[..., None]
                seen = esinti.sample(p, ((way[0] / ahead + wide) / (2 * wide) * w / blur + 0.5, (way[2] / ahead + high) / (2 * high) * h / blur + 0.5, np.zeros((1, 1, 1), np.float32)), (False, False, False))
                past = past * (1 - sis.step(off - 0.10, off + 0.12, way[1]) * (1 - seen))
            strong = sis.beam_at(g, at, self.back.to_3x3() @ aim, 0.36, 0.17, math.cos(lamp.data.spot_size / 2)) * lamp.data.energy / (4 * math.pi) / (4 * math.pi)
            return strong * past * comes(*(sum(np.float32(self.spin[k, q]) * r[q] for q in range(3)) for k in range(3)))
        return at, once

    def smoke(self, moment, night, lamps, m):
        """Over the candles of the stone he stands by, that have gone out at his coming: a thread from each wick, leaning a little towards the chapel as the ends
        of the ropes do. Gives back what it hung."""
        own, (moon, shines, sky, crowns, roof) = self.back @ self.eye, night
        tips = [Vector(p) for o in self.sc.objects if "fitiller" in o and not o.hide_render for p in json.loads(o["fitiller"])]
        tips = [self.back @ p for p in tips if (p - self.eye).length < duman.NEAR and (p - self.eye).dot(self.ahead) > 0]
        if not tips:
            return []
        to = self.back @ Vector(json.loads(bpy.data.objects["SAPEL_YOLU"]["yol"])[-1]) - own
        leans, hung = tuple(duman.LEANS * c for c in to.xy.normalized()), []
        for k, (thick, lo) in enumerate(esinti.hands().map(lambda k: duman.smoke(k, leans, moment + 1.7 * k), range(len(tips)))):
            start = [t + c - duman.FINE / 2 for t, c in zip(tips[k], lo, strict=True)]
            g, light = sis.Grid(tuple((a, a + n * duman.FINE) for a, n in zip(start, thick.shape, strict=True)), (duman.FINE,) * 3), 0.0
            for here, watts, comes in lamps:
                r = sis.away_from(g, here)
                light = light + watts / (4 * math.pi) ** 2 / (r[0] ** 2 + r[1] ** 2 + r[2] ** 2) * sis.drops_send(g, r, tuple(own), smoke=True) * comes(
                    *(sum(np.float32(self.spin[a, q]) * r[q] for q in range(3)) for a in range(3)))
            cold = crowns(g.x, g.y, g.z) * shines / (4 * math.pi) * sis.drops_send(g, [np.float32(-v) for v in moon], tuple(own), smoke=True) + 0.5 * sky * roof(g.x, g.y, g.z)
            sis.hang(self.sc.collection, self.mark, m, f"duman_{k}", g, duman.FINE / 32, density=thick, isik=(thick * light).astype(np.float32), gece=(thick * cold).astype(np.float32))
            hung.append(f"KIYI_sis_duman_{k}")
        print("BAKIS duman", len(hung), flush=True)
        return hung

    def fill(self, key, percent, far=None):
        """far: where in the world the lamp burns that stands in its own bank."""
        own, (moon, shines, sky, crowns, roof), m, lamps, beam = self.back @ self.eye, self.night(), material(), self.lamps(), self.headlight(percent)
        sis.haze(self.sc.collection, self.mark, m, tuple(own), (moon, shines, sky, crowns, roof), OVER)
        rough = 2 if percent <= 60 else 1  # small trials reckon the fog only half as fine
        grids = {name: sis.Grid(box, tuple(rough * c for c in cell)) for name, (box, cell) in (("elde", NEAR), ("yerde", AFAR))}
        if far is not None:
            far = self.back @ far
            grids["onde"] = sis.Grid(tuple((c - w, c + w) for c, w in zip(far[:2], ROUND, strict=False)) + ((far.z - 1.2, far.z - 1.2 + ROUND[2]),), (rough * FINE,) * 3)
        carried = sis.Carried(kiyi.HAVA, kiyi.ESINTI * key["an"])
        fog = {name: self.thickness(name, g, carried.on(g), key, far) for name, g in grids.items()}
        for name, g in grids.items():
            for here, *_ in lamps:
                r = sis.away_from(g, here)
                fog[name] *= sis.dried(np.sqrt(r[0] ** 2 + r[1] ** 2 + r[2] ** 2)).astype(np.float32) * self.warmed(g, here)
        if beam:
            whole = grids["yerde"]
            gone = sis.through_the_fog(whole, fog["yerde"], beam[0], self.behind_him(beam[0], whole, key, far, carried))
            half, thin = sis.Grid(whole.box, tuple(2 * c for c in whole.cell)), sis.halved(fog["yerde"])
            wanders = sis.thrown_about(half, thin, thin * sis.halved(beam[1](whole) * np.exp(-gone)))
        hung = ["KIYI_sis_pus"]
        for name, g in grids.items():
            thick = fog[name]
            mist = np.float32(sis.HAZE[0] * (1 - sis.ONWARD)) * np.exp(-np.maximum(g.z, 0) / sis.HAZE[1])  # what of the haze counts beside such a fog; it hangs in a grid of its own
            shown = sis.within(g.box, g)
            for other in {"yerde": ("elde", "onde"), "onde": ("elde",)}.get(name, ()):  # the coarse one gives way to both fine ones, and the far one to the near one
                if other in grids:
                    shown = shown * (1 - sis.within(grids[other].box, g))
            light = {"isik": np.zeros(g.shape, np.float32)}
            for here, watts, comes in lamps:
                r = sis.away_from(g, here)
                apart = np.maximum(r[0] ** 2 + r[1] ** 2 + r[2] ** 2, (0.6 * g.cell[0]) ** 2)  # squared
                once = watts / (4 * math.pi) / (4 * math.pi) / apart * comes(*(sum(np.float32(self.spin[k, q]) * r[q] for q in range(3)) for k in range(3)))
                again = 0.0
                if name == "onde" and (here - far).length < 0.01:
                    small = sis.Grid(g.box, tuple(2 * c for c in g.cell))
                    few = sis.halved(thick)
                    once = once * np.exp(-g.take_from(small, fog_before(small, few, tuple(here))))
                    again = g.take_from(small, sis.thrown_about(small, few, few * sis.halved(once)))
                light["isik"] += (thick + mist) * (once * sis.drops_send(g, r, tuple(own))) + thick * again
            if beam:
                once = beam[1](g) * np.exp(-g.take_from(whole, gone))
                light["far"] = (thick + mist) * (once * sis.drops_send(g, sis.away_from(g, beam[0]), tuple(own))) + thick * g.take_from(half, wanders)
            moonlit = crowns(g.x, g.y, g.z)
            light["gece"] = thick * (moonlit * shines / (4 * math.pi) * sis.drops_send(g, [np.float32(-v) for v in moon], tuple(own)) + 0.5 * sky * roof(g.x, g.y, g.z))
            sis.hang(self.sc.collection, self.mark, m, name, g, {"elde": 0.02, "yerde": 0.10, "onde": 0.03}[name], density=thick * shown, **{k: (v * shown).astype(np.float32) for k, v in light.items()})
            hung.append(f"KIYI_sis_{name}")
            print("BAKIS", name, g.shape, "en kalın", round(float((thick * shown).max()), 3), "ay alan", round(float((moonlit > 0.5).mean()), 3), "alev", len(lamps),
                  *(("far", round(float(light["far"].max()), 4)) if beam else ()), flush=True)
        return hung + self.smoke(key["an"], (moon, shines, sky, crowns, roof), lamps, m)


def held(sc, place, watts, hand=1):
    """His own lantern, in his hand; or, where he needs both, put down where the view says (`konan`: x, y and, if it is not the ground, what it stands on)."""
    if not watts:
        fener.put_out("ELDE")
        return
    scans, konan = kiyi.scanned("Lantern_01", shade=None, middle=False), place.cam.get("konan")
    if konan:
        x, y, *on = json.loads(konan)
        where, _ = fener.stands(scans, (x, y), range(0, 180, 30), otur.Ground(on, np.array(((x, y),)), 0.3) if on else place.ground, 9.0)
    else:
        for ahead, aside, down in (HAND, HANGS):
            flame = place.eye + place.ahead * ahead + place.left * aside * hand - Vector((0, 0, down))
            where = Matrix.Translation(flame - Vector((0, 0, 0.098))) @ Matrix.Rotation(math.atan2(place.left.y, place.left.x), 4, "Z")  # its two pipes to the sides
            box = [world_to_camera_view(sc, place.cam, where @ Vector((x, y, z))) for x in (-0.07, 0.07) for y in (-0.06, 0.06) for z in (0.0, 0.15, 0.30, 0.42)]  # with its wire
            if not any(p.z > 0 and 0 < p.x < 1 and 0 < p.y < 1 for p in box):
                break
        print("BAKIS elindeki fener", "ileride" if down == HAND[2] else "aşağıda, kolu sarkık", flush=True)
    fener.lit(sc.collection, "ELDE", where, "ziyaretçinin elinde sallanır", scans, watts)
    him = bpy.data.objects.get("KIYI_ziyaretci")
    if him:  # his body throws its shadow in the headlight alone, and holds a lantern of its own there
        away = place.ahead
        him.matrix_world = Matrix.Translation(place.eye - 0.10 * away - Vector((0, 0, 1.66))) @ Matrix.Rotation(math.atan2(away.y, away.x) + math.pi / 2, 4, "Z")
        fener.light_only(bpy.data.objects["ELDE_isik"], [him], "EXCLUDE", "blocker")
        for name in ("D1_far_0_tutan", "D1_far_0_yol_tutan"):
            keeps = bpy.data.collections[name]
            keeps.objects.link(bpy.data.objects["ELDE_fener_govde"])
            keeps.collection_objects[-1].light_linking.link_state = "EXCLUDE"


def always_ahead(sc, spot, turn, ground):
    """The pale light at the end of the road: one of their lanterns, put down in the middle of the way. Whoever walks towards it finds it as far ahead as before."""
    scans = kiyi.scanned("Lantern_01", shade=None, middle=False)
    where, tilt = fener.stands(scans, spot, [turn + more for more in range(0, 180, 30)], ground, 9.0)
    fener.lit(sc.collection, "YOL_onde", where, "ziyaretçi yürüdükçe hep aynı uzaklıkta kalır", scans, CARRIED)
    print("BAKIS yoldaki fener", [round(c, 2) for c in where.translation], round(tilt, 1), "derece eğik", flush=True)
    return where @ Vector((0, 0, 0.098))


def who_is_there(cam, walked):
    """The dead of the shore, who have raised their heads by now, their shoes that have turned after him, and no lantern left down there: he carries it. The dead he has met since, if he is on the road;
    the coffins that have come to stand on their stones behind his back; the lantern among the little graves, that burns only while he looks down from the window,
    and the one on the first stone, that goes out behind him (`sonuk`)."""
    for c in bpy.data.collections:
        kiyi.let(c, hide_render=c.name in ("ORMAN_kutuphane", "AGAC_ornekleri", *cam.get("gizle", ())))
    for o in bpy.data.collections["D2_olular"].objects if "D2_olular" in bpy.data.collections else ():
        kiyi.let(o, hide_render=(o.parent or o).get("belirme", 0) > walked)
    kiyi.heads(True)
    kiyi.as_he_finds_it(True)
    there = {int(k) for k in cam.get("tabutlar", ())}
    for o in bpy.data.objects:
        kind, _, rest = o.name.removeprefix("SAPEL_").partition("_")
        if o.name.startswith("D1_agiz_"):
            kiyi.let(o, hide_render=True)
        elif o.name.startswith("PENCERE_"):
            kiyi.let(o, hide_render=not cam.get("pencere"))
        elif o.name in ("SAPEL_isik", "SAPEL_alev", "SAPEL_fener_cami"):
            kiyi.let(o, hide_render=bool(cam.get("sonuk")))
        elif o.name.startswith(("SAPEL_tabut_", "SAPEL_kapak_", "SAPEL_iz_")):
            kiyi.let(o, hide_render=int(rest.split("_")[0]) not in there)
        elif kind == "havada":
            kiyi.let(o, hide_render=8 not in there)


def draw(folder, wanted, percent, samples, part=None):
    sc = bpy.context.scene
    kiyi.drawing(sc, percent, samples, part)
    road = world()["road_curve"]()
    for cam, name in wanted:
        t, key = time.time(), PLAIN | VIEWS.get(cam, {})
        kiyi.all_back()
        kiyi.let(sc, camera=bpy.data.objects[cam])
        eye = sc.camera.matrix_world.translation
        c, _, walked = min(road, key=lambda c: (c[0].x - eye.x) ** 2 + (c[0].y - eye.y) ** 2)
        who_is_there(sc.camera, walked if math.hypot(c.x - eye.x, c.y - eye.y) < 6 else -1)
        spots = [eye[:2]]
        if key["onde"]:
            c, d, _ = min(road, key=lambda c: abs(c[2] - walked - key["onde"][0]))
            spots.append((c.x - d.y * key["onde"][1], c.y + d.x * key["onde"][1]))
        about = np.array([(eye.x + a, eye.y + b) for a in range(-80, 81, 2) for b in range(-80, 81, 2)] + [tuple(s) for s in spots])
        place = Place(sc, sc.camera, otur.Ground(otur.SHEETS, about, 1.5))
        held(sc, place, key["fener"], key["el"])
        far = always_ahead(sc, spots[1], math.degrees(math.atan2(d.y, d.x)), place.ground) if key["onde"] else fener.put_out("YOL_onde")
        bpy.context.view_layer.update()
        kiyi.out_of_sight(sc, sc.camera)
        hung = [] if cam.startswith(INSIDE) else place.fill(key, percent, far)
        for o in sc.objects:
            if o.type == "VOLUME":
                kiyi.let(o, hide_render=o.name not in hung)
        sc.camera["duvar"], sc.camera["perde"] = 0.0, kiyi.HALE[0]
        kiyi.lens(sc)
        kiyi.let(sc.view_settings, exposure=key["poz"])
        kiyi.develop(sc, folder, name)
        print("CEKILDI", name, round(time.time() - t), "s", flush=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    flags = dict(a[2:].split("=", 1) for a in args if a.startswith("--"))
    draw(args[0], [a.split("=", 1) for a in args[1:] if not a.startswith("--")], int(flags.get("olcek", 100)), int(flags.get("ornek", 24)),
         [float(v) for v in flags["alan"].split(",")] if "alan" in flags else None)
