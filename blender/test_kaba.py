"""The reckoning behind the shore, asked where the answer is known beforehand. Blender is not needed: its modules are only names here."""
import math
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock

import numpy as np

for name in ("bpy", "bmesh", "bpy_extras", "bpy_extras.object_utils", "mathutils", "mathutils.bvhtree", "mathutils.geometry", "mathutils.kdtree", "openvdb"):
    sys.modules.setdefault(name, MagicMock())
from kaba import bakis, dosya, esinti, kiyi, otur, sis, yatik


def box(x, y, z):
    """A closed box with one corner in 0: points and triangles, every side looking out."""
    v = np.array([(a, b, c) for a in (0, x) for b in (0, y) for c in (0, z)], float)
    sides = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))
    return v, np.array([t for a, b, c, d in sides for t in ((a, b, c), (a, c, d))])


def finer(v, t, times):
    """The same skin with every triangle cut into four, so many times over."""
    for _ in range(times):
        a, b, c = (v[t[:, k]] for k in range(3))
        n = len(v) + np.arange(3 * len(t)).reshape(3, -1)
        v = np.concatenate([v, (a + b) / 2, (b + c) / 2, (c + a) / 2])
        t = np.concatenate([np.stack(k, 1) for k in ((t[:, 0], n[0], n[2]), (n[0], t[:, 1], n[1]), (n[2], n[1], t[:, 2]), (n[0], n[1], n[2]))])
    return v, t


class Files(unittest.TestCase):
    def test_a_run_that_breaks_off_leaves_the_old_file(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "su" / "a.npz"
            dosya.whole(path, lambda to: to.write_bytes(b"old"))

            def breaks_off(to):
                to.write_bytes(b"ne")
                raise OSError

            with self.assertRaises(OSError):
                dosya.whole(path, breaks_off)
            self.assertEqual(path.read_bytes(), b"old")
            dosya.whole(path, lambda to: to.write_bytes(b"new"))
            self.assertEqual(path.read_bytes(), b"new")
            self.assertEqual([p.name for p in path.parent.iterdir()], ["a.npz"])


class Fog(unittest.TestCase):
    """In a fog as thick everywhere, what light has gone through is its thickness times the way."""
    THICK = 0.2

    def setUp(self):
        self.lamp = (0.1, -5.0, 0.8)
        self.near = sis.Grid(((-2.0, 2.0), (-4.9, -1.0), (0.0, 2.0)), (0.1, 0.1, 0.1))
        self.far = sis.Grid(((-2.0, 2.0), (-1.0, 3.0), (0.0, 2.0)), (0.1, 0.1, 0.1))

    def way(self, g):
        return np.sqrt((g.x - self.lamp[0]) ** 2 + (g.y - self.lamp[1]) ** 2 + (g.z - self.lamp[2]) ** 2)

    def even(self, g):
        return np.full(g.shape, self.THICK, np.float32)

    def test_from_the_lamp_on(self):
        x, y, z = (v - c for v, c in zip(self.near.axes, self.lamp, strict=True))
        first = self.THICK * np.sqrt(x[:, None] ** 2 + y[0] ** 2 + z[None] ** 2).astype(np.float32)
        gone = sis.through_the_fog(self.near, self.even(self.near), self.lamp, first)
        inside = (np.abs(self.near.x - self.lamp[0]) < 0.3 * (self.near.y - self.lamp[1])) & (np.abs(self.near.z - self.lamp[2]) < 0.15 * (self.near.y - self.lamp[1]))
        off = np.abs(gone - self.THICK * self.way(self.near))[np.broadcast_to(inside, gone.shape)]
        self.assertLess(off.max(), self.THICK * 0.06)  # to six centimetres of fog, half a cell

    def test_one_grid_hands_over_to_the_next(self):
        """Without what the light went through before, the second grid would begin as if the lamp stood at its edge."""
        near = sis.through_the_fog(self.near, self.even(self.near), self.lamp)
        gone = sis.through_the_fog(self.far, self.even(self.far), self.lamp, near[:, -1])
        bare = sis.through_the_fog(self.far, self.even(self.far), self.lamp)
        i, k = 20, 8  # straight before the lamp
        self.assertAlmostEqual(float(gone[i, -1, k]), self.THICK * 7.95, delta=0.05)
        self.assertAlmostEqual(float(gone[i, -1, k] - bare[i, -1, k]), self.THICK * 3.9, delta=0.05)

    def test_the_whole_mirror_shines_past_nobody(self):
        """An open picture stays open however broad the lamp is: its shares make one whole."""
        for scale in (0.0, 40.0, 400.0):
            self.assertLess(np.abs(sis.softened(np.ones((60, 80), np.float32), scale) - 1).max(), 1e-6)

    def test_an_edge_grows_soft_on_both_sides_alike(self):
        half = np.ones((121, 121), np.float32)
        half[:60] = 0
        half[60] = 0.5
        soft = sis.softened(half, 300.0)[:, 60]
        self.assertAlmostEqual(float(soft[60]), 0.5, delta=1e-3)
        self.assertLess(np.abs(soft[30:60] + soft[61:91][::-1] - 1).max(), 1e-3)
        self.assertTrue((np.diff(soft[30:91]) >= -1e-6).all())


class Lantern(unittest.TestCase):
    def test_a_closed_room_keeps_all_its_light(self):
        """Walls two metres off on all six sides: inside them everything is lit, outside nothing, not even where two of its six pictures meet."""
        rnd, faces = np.random.default_rng(2), []
        for k in range(3):
            for side in (1, -1):
                turn = np.zeros((3, 3))
                turn[(k + 1) % 3, 0], turn[(k + 2) % 3, 1], turn[k, 2] = 1, -side, -side
                faces.append((turn + rnd.normal(0, 1e-7, (3, 3)), 1.0, np.full((64, 64), 2.0)))  # turned as exactly as Blender turns it
        x, y, z = np.meshgrid(*[np.arange(-4, 4.01, 0.5)] * 3, indexing="ij")
        far, light = np.maximum(np.maximum(np.abs(x), np.abs(y)), np.abs(z)), bakis.reaches(faces, x, y, z)
        self.assertEqual(light[far < 1.9].min(), 1.0)
        self.assertEqual(light[far > 2.1].max(), 0.0)


class Lamp(unittest.TestCase):
    OUT = (4.0, 4.7), (9.0, 9.8)

    def strong(self, t, out=(), left=1.0):
        return kiyi.burns(t, out, left)[0]

    def test_it_breathes_and_goes_out(self):
        full = [self.strong(k / 30) for k in range(900)]
        self.assertGreater(min(full), 0.90)
        self.assertLess(max(full), 1.10)
        self.assertEqual(self.strong(4.3, self.OUT), 0.0)
        self.assertEqual(self.strong(4.3, (), 0.0), 0.0)

    def test_a_dying_battery_dims_a_moving_picture_as_it_does_a_still(self):
        for left in (0.52, 0.8):
            mean = np.mean([self.strong(k / 30, (), left) for k in range(900)])
            self.assertAlmostEqual(mean / kiyi.dying(left)[0], 1.0, delta=0.02)

    def test_never_more_than_three_flashes_in_a_second(self):
        """More can bring on a fit. A flash: the light falls by a tenth of its most and comes back."""
        light, falls, high = [self.strong(k / 240, self.OUT) for k in range(240 * 14)], [], 0.0
        low = down = None
        for k, v in enumerate(light):
            high = max(high, v) if down is None else high
            if down is None and v < high - 0.1:
                down, low = k, v
            elif down is not None:
                low = min(low, v)
                if v > low + 0.1:
                    falls.append(down / 240)
                    down, high = None, v
        self.assertGreaterEqual(len(falls), 2)
        self.assertLessEqual(max(sum(a <= b < a + 1 for b in falls) for a in falls), 3)


class Rest(unittest.TestCase):
    """What lies has its place from its weight."""

    def test_a_block_weighs_what_it_should(self):
        b = otur.Body(*box(0.4, 0.3, 0.2), 700.0)
        self.assertAlmostEqual(b.kg, 700 * 0.024, places=6)
        np.testing.assert_allclose(b.middle, (0.2, 0.15, 0.1), atol=1e-9)

    def test_a_tilted_block_comes_to_lie_flat(self):
        a = math.radians(9)
        tilted = np.array(((1, 0, 0), (0, math.cos(a), -math.sin(a)), (0, math.sin(a), math.cos(a))))
        turn, at, left, _, _ = otur.Body(*box(0.4, 0.3, 0.2), 700.0, 4000).rest(tilted, 1.0, (0.0, 0.0), lambda p: np.zeros(len(p)))
        self.assertGreater(turn[2, 2], math.cos(math.radians(0.6)))
        self.assertAlmostEqual(at[2], 0.1, delta=0.004)
        self.assertLess(left, 0.01)

    def test_half_as_heavy_as_water_floats_half_under(self):
        slab = otur.Body(*finer(*box(1.0, 1.0, 0.2), 4), 500.0, 0)
        turn, at, left, _, _ = slab.rest(np.eye(3), 1.0, (0.0, 0.0), lambda p: np.full(len(p), -5.0), water=0.0)
        self.assertGreater(turn[2, 2], 0.999)
        self.assertAlmostEqual(at[2], 0.0, delta=0.004)
        self.assertLess(left, 0.01)

    def test_a_rod_sinks_into_the_mud_by_its_weight(self):
        z = yatik.resting(np.linspace(0, 0.1, 60), 0.02, np.full(60, 0.5), np.full(60, 0.6))
        np.testing.assert_allclose(z, np.linspace(0, 0.1, 60) - 0.6 / yatik.SOFT, atol=1e-7)

    def test_a_stiff_rod_bridges_a_gap(self):
        ground = np.zeros(80)
        ground[30:50] = -0.5
        z = yatik.resting(ground, 0.02, np.full(80, 5.0), np.full(80, 0.6))
        sag = -z[30:50].min()  # held at both ends of 0.42 m: never more than a beam on two edges, 5 q l^4 / (384 E I)
        self.assertLess(sag, 5 * 0.6 * 0.42 ** 4 / (384 * 5.0) + 1e-4)
        self.assertGreater(sag, 0)


class Air(unittest.TestCase):
    def test_between_its_points_the_block_is_straight(self):
        i, j, k = np.indices((6, 5, 4), float)
        block = (2 * i - j + 0.5 * k).astype(np.float32)
        at = np.array([1.25, 3.5]), np.array([0.75, 2.0]), np.array([2.5, 0.1])
        np.testing.assert_allclose(esinti.sample(block, at, (False, False, False)), 2 * at[0] - at[1] + 0.5 * at[2], atol=1e-5)

    def test_it_goes_on_over_its_side(self):
        block = np.arange(4.0, dtype=np.float32)[:, None, None] * np.ones((1, 2, 2), np.float32)
        self.assertAlmostEqual(float(esinti.sample(block, (np.array([3.5]), np.array([0.0]), np.array([0.0])))[0]), 1.5, places=5)
        self.assertAlmostEqual(float(esinti.sample(block, (np.array([3.5]), np.array([0.0]), np.array([0.0])), (False, True, True))[0]), 3.0, places=5)


if __name__ == "__main__":
    unittest.main()
