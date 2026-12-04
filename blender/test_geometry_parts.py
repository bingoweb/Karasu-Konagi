"""Check physical construction geometry, not rendered images."""
from collections import Counter
import math
import unittest

from geometry_parts import rubble_stone, curved_tile


def edge_counts(faces):
    directed = Counter()
    for face in faces:
        for a, b in zip(face, face[1:] + face[:1]):
            directed[(a,b)] += 1
    return directed


class ConstructionPartTests(unittest.TestCase):
    def check_closed(self, vertices, faces):
        self.assertTrue(all(math.isfinite(value) for vertex in vertices for value in vertex))
        edges = edge_counts(faces)
        self.assertTrue(all(count == 1 and edges[(b,a)] == 1 for (a,b),count in edges.items()))
        self.assertTrue(all(len(set(face)) == len(face) and all(0 <= i < len(vertices) for i in face) for face in faces))

    def test_stone_varies_by_seed_but_preserves_dimensions(self):
        a, faces = rubble_stone(0.42, 0.24, 0.20, seed=6)
        b, _ = rubble_stone(0.42, 0.24, 0.20, seed=7)
        self.assertNotEqual(a,b)
        self.assertEqual((a,faces), rubble_stone(0.42,0.24,0.20,seed=6))
        self.check_closed(a,faces)
        for axis, dimension in enumerate((0.42,0.24,0.20)):
            values = [v[axis] for v in a]
            self.assertLessEqual(max(values)-min(values),dimension+1e-9)

    def test_tile_is_closed_tapered_and_has_real_thickness(self):
        vertices, faces = curved_tile(0.40,0.23,0.18,0.012,0.055,segments=10)
        self.check_closed(vertices, faces)
        layer = len(vertices)//2
        for top,bottom in zip(vertices[:layer],vertices[layer:]):
            self.assertAlmostEqual(top[2]-bottom[2],0.012)
        self.assertAlmostEqual(max(v[1] for v in vertices)-min(v[1] for v in vertices),0.4)
        self.assertGreater(max(v[2] for v in vertices),0.04)

    def test_invalid_geometry_is_rejected(self):
        with self.assertRaises(ValueError):
            rubble_stone(0,0.2,0.2,seed=1)
        with self.assertRaises(ValueError):
            curved_tile(0.4,0.23,0.18,0.0,0.05)
        with self.assertRaises(ValueError):
            curved_tile(0.4,0.23,0.18,0.02,0.12)
