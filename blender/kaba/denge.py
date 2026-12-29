"""How the drowned car really stands: weights, springs, tyres, water and mud brought to rest, in newtons and metres (numpy only).

The lake's surface, its bed and the trunk are given. Unknown are the car's pitch and roll, how far each of its four springs is pressed in, how
deep the trunk is pushed into the mud and how it tilts and rolls, and the two things that were free to choose: how thick the trunk is and how far out it
lies. They are found so that nothing is left over of what would lift, sink, pitch or roll the car, of what acts on each wheel along its spring, and of
what would lift, tilt or roll the trunk; the car wants to roll neither into the lake nor out of it, and its burning headlight stands where the picture
needs it. What pushes sideways or would turn car and trunk like a compass needle is not brought to nought but told (`held`): friction has to hold it.
And as a pencil on its tip is at rest too, `comes_back` asks whether every small push would be undone.
"""
import math

import numpy as np

G, WATER = 9.81, 1000.0
# Murat 124: 950 kg empty, 2.42 m between the axles; the nose looks along its own -y, its left is +x
AXLES, TRACK, HUB, TYRE, HALF = (-1.405, 1.011), 0.675, 0.286, 0.286, 0.066
SPRUNG = {"front": (20000.0, 2100.0), "rear": (20000.0, 1750.0)}  # stiffness at the wheel in N/m, the load at which it stands as drawn
STOP, STRAP = 0.070, 0.085  # how far a wheel can rise into its arch and drop out of it
RUBBER = 1.4e7  # N/m3: 2.5 kN press a tyre 12 mm flat on the road, deeper on a round trunk
MUD = 4.0e5  # N/m3: soft lake mud; 2 kN on a tyre's tread sink 12 cm
# what the mud holds without anything moving: the locked rear wheels stand in it with 3 kN and drag by a quarter of that; round the trunk 1.5 m2 of it
# with a shear strength of 4 kPa stick at an arm of 0.28 m, and three quarters of that are asked at most
HOLD = np.array((750.0, 1250.0))
SHEARS = 0.02  # radians the trunk turns until that mud bears all it can: its skin has gone a hundredth of its thickness then (piles in clay, API RP 2GEO)
GRIP, STICKS = 0.4, 6000.0  # wet rubber on bark or in mud, against the load on it; and the newtons which that mud round the trunk holds in any direction
WOOD = 1080.0  # kg/m3 of a trunk that has lain in the water for decades
PARTS = (  # what weighs in it: kilograms, its density, the middle, how tall it is
    (120, 5500, (0.0, -1.33, 0.50), 0.45), (36, 5000, (0.0, -0.62, 0.32), 0.25), (26, 3000, (0.1, -1.68, 0.48), 0.35),  # engine, gearbox, radiator and battery
    (50, 1050, (0.0, 0.05, 0.42), 0.45), (36, 2500, (0.0, 0.15, 1.04), 0.40), (55, 1400, (0.0, -0.1, 0.55), 0.50),  # soaked seats, glass, lining and wires
    (22, 550, (0.35, 1.60, 0.42), 0.25), (15, 420, (-0.40, 1.50, 0.42), 0.25), (30, 7850, (0.0, 1.0, 0.28), 0.12))  # tank half full, spare wheel, rear axle
WHEEL, WHEEL_VOLUME, WEIGHT = 33.0, 0.030, 950.0  # one wheel with brake and hub; the air in its tyre lifts


def turned(axis, angle):
    c, s = math.cos(angle), math.sin(angle)
    return np.array({"x": ((1, 0, 0), (0, c, -s), (0, s, c)), "y": ((c, 0, s), (0, 1, 0), (-s, 0, c)), "z": ((c, -s, 0), (s, c, 0), (0, 0, 1))}[axis], float)


def faces(v, t):
    """Middle, outward normal and area of every triangle."""
    a, b, c = (v[t[:, k]].astype(float) for k in range(3))
    n = np.cross(b - a, c - a)
    size = np.maximum(np.linalg.norm(n, axis=1), 1e-12)
    return (a + b + c) / 3, n / size[:, None], size / 2


class Rest:
    """car: points and triangles of its body in its own frame; trunk: the same, unscaled, lying along x; bed(x, y): the height of the ground."""

    def __init__(self, car, trunk, bed, water, lamp, glass, across, yaw):
        self.bed, self.water, self.lamp, self.glass = bed, water, np.array(lamp, float), np.array(glass, float)
        self.across, self.yaw = across, yaw
        mid, _, area = faces(*car)
        rng = np.random.default_rng(3)
        pick = rng.choice(len(mid), 900, p=area / area.sum())
        tin = WEIGHT - sum(p[0] for p in PARTS) - 4 * WHEEL
        self.at = np.concatenate([mid[pick], [p[2] for p in PARTS]])
        self.kg = np.concatenate([np.full(900, tin / 900), [p[0] for p in PARTS]])
        self.litre = np.concatenate([np.full(900, tin / 900 / 7850), [p[0] / p[1] for p in PARTS]])
        self.tall = np.concatenate([np.full(900, 0.02), [p[3] for p in PARTS]])
        low = mid[:, 2] < 0.45
        cell = np.floor(mid[low][:, :2] / 0.06).astype(int)
        order = np.argsort(mid[low][:, 2])
        _, first = np.unique(cell[order], axis=0, return_index=True)
        self.belly = mid[low][order[first]]  # its underside, a point every six centimetres
        self.hubs = np.array([(x, y, HUB) for y in AXLES for x in (TRACK, -TRACK)])  # front left, front right, rear left, rear right
        self.spring = np.array([SPRUNG[k] for k in ("front", "front", "rear", "rear")])
        a, w = np.meshgrid(np.radians(np.arange(0, 360, 5.0)), np.linspace(-HALF, HALF, 6)[:-1] + HALF / 5, indexing="ij")
        self.tread = np.stack([w.ravel(), TYRE * np.sin(a).ravel(), -TYRE * np.cos(a).ravel()], -1)
        self.patch = TYRE * math.radians(5.0) * 2 * HALF / 5
        self.wood, self.bark, self.skin = faces(*trunk)
        pick = rng.choice(len(self.wood), 5000, p=self.skin / self.skin.sum())  # enough of it to lie in the mud
        self.bed_wood, self.bed_bark, self.bed_skin = self.wood[pick], self.bark[pick], self.skin.sum() / 5000
        lo, hi = trunk[0].min(0), trunk[0].max(0)
        i = np.floor((self.wood[:, :2] - lo[:2]) / 0.05).astype(int)
        shape = tuple(i.max(0) + 1)
        top, foot = np.full(shape, -np.inf), np.full(shape, np.inf)
        np.maximum.at(top, (i[:, 0], i[:, 1]), self.wood[:, 2])
        np.minimum.at(foot, (i[:, 0], i[:, 1]), self.wood[:, 2])
        p, q = np.nonzero(top - foot > 0.005)
        share = (np.arange(6) + 0.5) / 6
        self.logs = np.concatenate([np.stack([lo[0] + (p + 0.5) * 0.05, lo[1] + (q + 0.5) * 0.05, foot[p, q] + k * (top - foot)[p, q]], -1) for k in share])
        self.stere = np.tile((top - foot)[p, q] * 0.05 ** 2 / 6, 6)
        self.length = hi[0] - lo[0]

    def car(self, x):
        turn = turned("x", x[0]) @ turned("y", x[1]) @ turned("z", math.pi)
        return turn, self.lamp - turn @ self.glass

    def trunk(self, x):
        turn = turned("z", self.yaw) @ turned("y", x[7]) @ turned("x", x[10])
        return turn, np.array((self.across, x[8], x[6])), x[9]

    def under(self, z, tall):
        return np.clip((self.water - z) / tall + 0.5, 0, 1)

    def forces(self, x, tell=False, lift=0.0):
        """What is left over. x: pitch, roll, four springs, the trunk's height, tilt, place and thickness, its roll. lift: the whole car held so much higher."""
        turn, at = self.car(x)
        at = at + (0.0, 0.0, lift)
        bent, lies, thick = self.trunk(x)
        whole, about, up = np.zeros(3), np.zeros(3), turn[:, 2]
        middle = at + turn @ np.array((0, -0.25, 0.4))

        def push(p, f):
            nonlocal whole, about
            whole = whole + f.sum(0)
            about = about + np.cross(p - middle, f).sum(0)

        p = self.at @ turn.T + at
        floats = WATER * self.litre * self.under(p[:, 2], self.tall)
        push(p, np.stack([0 * floats, 0 * floats, G * (floats - self.kg)], -1))
        q = self.belly @ turn.T + at
        deep = np.maximum(self.bed(q[:, 0], q[:, 1]) - q[:, 2], 0)
        push(q, np.stack([0 * deep, 0 * deep, MUD * deep * 0.06 ** 2], -1))
        # the trunk: every little face of it in the mud is pressed back
        below = self.bed_wood * thick @ bent.T + lies
        sunk = np.maximum(self.bed(below[:, 0], below[:, 1]) - below[:, 2], 0)
        mud = -(self.bed_bark @ bent.T) * (MUD * sunk * self.bed_skin * thick ** 2)[:, None]
        logs = self.logs * thick @ bent.T + lies
        heavy = G * self.stere * thick ** 3 * (WATER * self.under(logs[:, 2], 0.05) - WOOD)
        whole_t = mud[:, 2].sum() + heavy.sum()
        about_t = np.cross(below - lies, mud).sum(0) + np.array(((logs - lies)[:, 1] @ heavy, -(logs - lies)[:, 0] @ heavy, 0))
        aside_t = mud[:, :2].sum(0)
        wheels, told = [], []
        for k, hub in enumerate(self.hubs):
            c = turn @ (hub + (0, 0, x[2 + k])) + at
            axle = turn[:, 0]
            r = self.tread @ turn.T
            tread = c + r
            deep = np.maximum(self.bed(tread[:, 0], tread[:, 1]) - tread[:, 2], 0)
            flat = r - (self.tread[:, :1] * axle)
            bed = -flat / TYRE * (MUD * deep * self.patch)[:, None]
            here = bent.T @ (c - lies) / thick
            near = np.nonzero(np.abs(self.wood - here).max(1) < 0.31 / thick)[0]
            wood, bark = self.wood[near] * thick @ bent.T + lies, self.bark[near] @ bent.T
            d = wood - c
            side = d @ axle
            d = d - side[:, None] * axle
            far = np.maximum(np.linalg.norm(d, axis=1), 1e-6)
            pressed = np.where(np.abs(side) < HALF, np.maximum(TYRE - far, 0), 0)
            facing = np.maximum(-(bark * d).sum(1) / far, 0)
            log = -d / far[:, None] * (RUBBER * pressed * self.skin[near] * thick ** 2 * facing)[:, None]
            push(tread, bed)
            push(wood, log)
            push(c[None], np.array([(0, 0, G * (WATER * WHEEL_VOLUME * self.under(c[2], 2 * TYRE) - WHEEL))]))
            whole_t -= log[:, 2].sum()
            about_t -= np.cross(wood - lies, log).sum(0)
            aside_t = aside_t - log[:, :2].sum(0)
            stiff, load = self.spring[k]
            s = x[2 + k]
            coil = max(load + stiff * s, 0) + 4e5 * max(s - STOP, 0) - 4e5 * max(-STRAP - s, 0)
            wheels.append((bed.sum(0) + log.sum(0)) @ up + G * (WATER * WHEEL_VOLUME * self.under(c[2], 2 * TYRE) - WHEEL) * up[2] - coil)
            told.append({"dip_mm": round(float(deep.max()) * 1000), "kutuk_mm": round(float(pressed.max(initial=0)) * 1000), "yuk_N": round(float(bed[:, 2].sum() + log[:, 2].sum())), "yay_mm": round(s * 1000),
                         "geri_N": round(float(bed[:, 1].sum() + log[:, 1].sum()))})
        left = np.array([whole[2], about[0], about[1], *wheels, whole_t, about_t @ np.array((-math.sin(self.yaw), math.cos(self.yaw), 0)), whole[1], about_t @ bent[:, 0]])
        if tell == "push":  # by what each small move of comes_back() is met
            there = about + np.cross(middle - self.lamp - (0, 0, lift), whole)
            return np.array([whole[2], there[0], there @ turned("x", x[0])[:, 1], *wheels, whole_t, left[8], left[10]])
        if tell:
            load, reach = sum(max(w["yuk_N"], 0) for w in told), float(np.hypot(TRACK, (AXLES[1] - AXLES[0]) / 2))
            held = {"yana_N": round(float(np.hypot(*whole[:2]))), "yana_tutar_N": round(GRIP * load), "donme_Nm": round(float(abs(about[2]))), "donmeyi_tutar_Nm": round(GRIP * load * reach),
                    "kutuk_yana_N": round(float(np.hypot(*aside_t))), "kutugu_tutar_N": round(STICKS), "kutuk_donme_Nm": round(float(abs(about_t[2]))), "kutuk_donmesini_tutar_Nm": round(STICKS * self.length * x[9] / 4)}
            return left, told, held | {"kutuk_camurda_mm": round(float(sunk.max()) * 1000), "karin_camurda_mm": round(float(np.maximum(self.bed(q[:, 0], q[:, 1]) - q[:, 2], 0).max()) * 1000)}
        return left

    def comes_back(self, x):
        """Pushed a little in any way it can go (the car up, in pitch, in roll, each wheel, the trunk up, tilted, rolled), is it pushed back? Gives the
        softest answer, in units of a car that floats on nothing: below nought it would have fallen long ago. A round trunk with a load on its back would
        roll away on ice; here the mud that sticks to it is wrung first."""
        size = np.array((0.02, 0.02, 0.02, 0.02, 0.02, 0.02, 0.02, 0.02, 0.02, 0.05))
        where = (None, 0, 1, 2, 3, 4, 5, 6, 7, 10)

        def met(k, s):
            y = np.array(x, float)
            if where[k] is None:
                return self.forces(y, "push", 0.05 * s * size[k])
            y[where[k]] += 0.05 * s * size[k]
            return self.forces(y, "push")

        stiff = -np.stack([(met(k, 1) - met(k, -1)) / 0.1 for k in range(10)], 1) * size[:, None]
        stiff[9, 9] += HOLD[1] / SHEARS * size[9] ** 2
        return float(np.linalg.eigvalsh((stiff + stiff.T) / 2)[0]) / (WEIGHT * G * 0.02)

    def settle(self, x, turns=120):
        """Newton's way with a damped step: the slope of every force by a small push at every unknown. The last two forces, the car's wish to
        roll and the trunk's to turn, weigh little: what is left of them the mud holds, as long as it is less than HOLD. Where a tyre is caught between two of the
        little faces the scanned trunk is made of, no step makes it better: a nudge by a millimetre or two, and it goes on."""
        x = np.array(x, float)
        unit = np.array((0.02, 0.02, 0.01, 0.01, 0.01, 0.01, 0.02, 0.02, 0.05, 0.05, 0.05))
        weigh = np.array((1, 1, 1, 1, 1, 1, 1, 1, 1, 0.1, 0.1))
        left, hold, rnd = self.forces(x), 1e-2, np.random.default_rng(4)
        for turn in range(turns):
            before = ((left * weigh) ** 2).sum()
            slope = np.stack([(self.forces(x + unit * 0.05 * e) - self.forces(x - unit * 0.05 * e)) / 0.1 for e in np.eye(11)], 1) * weigh[:, None]
            square, pull = slope.T @ slope, slope.T @ (left * weigh)
            for _ in range(12):
                step = np.linalg.solve(square + hold * np.diag(np.diag(square) + 1.0), -pull)
                step *= min(1.0, 1.5 / np.abs(step).max())
                new = self.forces(x + unit * step)
                if ((new * weigh) ** 2).sum() < ((left * weigh) ** 2).sum():
                    x, left, hold = x + unit * step, new, max(hold / 5, 1e-9)
                    break
                hold *= 4
            if np.abs(left[:9]).max() < 10.0 and (np.abs(left[9:]) < HOLD).all():
                break
            if ((left * weigh) ** 2).sum() > 0.95 * before:
                x = x + unit * rnd.normal(0, 0.15, 11)
                left, hold = self.forces(x), 1e-2
        return x, left, turn + 1
