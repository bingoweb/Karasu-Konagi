"""Dead bracken (Pteridium aquilinum), the fern of these woods: no free scan of it exists (looked 2026-12-19).

Built the way it grows: a tall bare stalk, the blade a triangle of paired pinnae, each a smaller triangle of paired
pinnules with lobed edges. In autumn it rusts, its tips curl under, and the stalk buckles half way.
detail 2 has the lobes (near the visitor), 1 plain leaflets, 0 whole pinnae for the fog.
"""
import math

import bpy
import numpy as np


def bracken_material():
    m = bpy.data.materials.get("EGRELTI_olu")
    if m:
        return m
    m = bpy.data.materials.new("EGRELTI_olu")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    out, b, thin, both = N("ShaderNodeOutputMaterial"), N("ShaderNodeBsdfPrincipled"), N("ShaderNodeBsdfTranslucent"), N("ShaderNodeMixShader")
    noise, ramp, info, add = N("ShaderNodeTexNoise"), N("ShaderNodeValToRGB"), N("ShaderNodeObjectInfo"), N("ShaderNodeMath")
    coord = N("ShaderNodeTexCoord")
    L(coord.outputs["Object"], noise.inputs["Vector"])
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 26.0, 8.0
    spread = N("ShaderNodeMath")
    spread.operation, spread.inputs[1].default_value = "MULTIPLY_ADD", 0.36
    spread.inputs[2].default_value = -0.18
    L(info.outputs["Random"], spread.inputs[0])
    L(noise.outputs[0], add.inputs[0])
    L(spread.outputs[0], add.inputs[1])
    L(add.outputs[0], ramp.inputs[0])
    r = ramp.color_ramp
    r.elements[0].position, r.elements[0].color = 0.28, (0.018, 0.011, 0.007, 1)  # rotted black
    r.elements[1].position, r.elements[1].color = 0.78, (0.15, 0.105, 0.060, 1)   # straw
    e = r.elements.new(0.52)
    e.color = (0.066, 0.036, 0.018, 1)  # rust
    L(ramp.outputs[0], b.inputs["Base Color"])
    L(ramp.outputs[0], thin.inputs["Color"])
    b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = 0.72, 0.25  # wet from the fog
    both.inputs[0].default_value = 0.32
    L(b.outputs[0], both.inputs[1])
    L(thin.outputs[0], both.inputs[2])
    L(both.outputs[0], out.inputs[0])
    return m


def _unit(a):
    return a / max(np.linalg.norm(a), 1e-9)


def bracken(name, seed, detail, broken=False):
    """broken: snapped at the foot, every stalk thrown over to +X and pressed on the ground."""
    have = bpy.data.meshes.get(name)
    if have:
        return have
    rng = np.random.default_rng(seed)
    v, f = [], []

    def stalk(line, r0, r1):
        n, k = len(v), len(line)
        for i, p in enumerate(line):
            way = _unit(np.array(line[min(i + 1, k - 1)]) - np.array(line[max(i - 1, 0)]))
            x = _unit(np.cross(way, (0.3, 0.9, 0.2)))
            y = np.cross(way, x)
            r = r0 + (r1 - r0) * i / (k - 1)
            v.extend(tuple(p + r * (math.cos(a) * x + math.sin(a) * y)) for a in (0, 2.094, 4.189))
        f.extend((n + 3 * i + j, n + 3 * i + (j + 1) % 3, n + 3 * i + 3 + (j + 1) % 3, n + 3 * i + 3 + j) for i in range(k - 1) for j in range(3))

    def leaflet(p, way, up, long, wide):
        """One pinnule: lobed, cupped, its tip curled under."""
        side = _unit(np.cross(way, up))
        n = len(v)
        lobes = 5 if detail == 2 else 1
        rim = []
        for i in range(lobes):
            t0, t1 = (i + 0.45) / (lobes + 0.2), (i + 1) / (lobes + 0.2)
            w = wide * (1 - t0) ** 0.75
            rim += [(t0, w), (t1, w * 0.42)] if detail == 2 else [(0.35, wide)]
        curl = rng.uniform(0.15, 0.75)
        def at(t, w):
            return tuple(p + way * long * t * (1 - 0.15 * curl * t) + side * w - up * (long * curl * t * t * 0.5 + abs(w) * 0.5))
        v.append(tuple(p))
        v.extend(at(t, w) for t, w in rim)
        v.append(at(1, 0))
        v.extend(at(t, -w) for t, w in reversed(rim))
        f.append(tuple(range(n, len(v))))

    def pinna(p, way, up, long):
        sag = rng.uniform(0.25, 0.8)
        way = _unit(way + rng.normal(0, 0.10, 3))
        pairs = max(3, round(long / (0.017 if detail == 2 else 0.026)))
        line = [p + way * long * t - np.array((0, 0, 1)) * long * sag * t * t * 0.6 for t in np.linspace(0, 1, 7)]
        if detail:
            stalk(line, 0.0011, 0.0003)
        side = _unit(np.cross(way, up))
        if detail == 0:
            n = len(v)
            for k, t in enumerate((0, 0.35, 0.7, 1.0)):
                c = p + way * long * t - np.array((0, 0, 1)) * long * sag * t * t * 0.6
                w = long * 0.20 * (1 - t) ** 0.8
                v.extend((tuple(c + side * w), tuple(c - side * w)))
            f.extend((n + 2 * k, n + 2 * k + 1, n + 2 * k + 3, n + 2 * k + 2) for k in range(3))
            return
        for i in range(pairs):
            t = (i + 0.6) / pairs
            c = p + way * long * t - np.array((0, 0, 1)) * long * sag * t * t * 0.6
            size = long * 0.27 * (1 - t) ** 0.8 + 0.006
            for s in (-1, 1):
                if rng.random() < 0.10:
                    continue  # broken off
                go = _unit(side * s + way * 0.42 + rng.normal(0, 0.13, 3))
                leaflet(c, go, _unit(up + side * s * 0.1), size * rng.uniform(0.8, 1.1), size * 0.17 if detail == 2 else size * 0.2)

    for _ in range(int(rng.integers(3, 6))):
        a, tall = rng.uniform(0, 6.283), rng.uniform(0.75, 1.25)
        out = np.array((math.cos(a), math.sin(a), 0))
        foot = np.array((*rng.normal(0, 0.10, 2), -0.04))
        buckled = rng.random() < 0.45
        lean = rng.uniform(0.35, 0.8)
        if broken:
            a = rng.normal(0, 0.28)
            out = np.array((math.cos(a), math.sin(a), 0))
            buckled = False
        pts, p, way = [], foot.copy(), _unit(np.array((0, 0, 1)) + out * (4.5 if broken else lean * 0.5))
        for k in range(26):
            t = k / 25
            pts.append(p.copy())
            bend = 0.10 * lean + (0.16 if t > 0.5 else 0.02)
            if buckled and 0.42 < t < 0.50:
                bend = 0.95
            way = _unit(way + (out * 0.7 - np.array((0, 0, 1)) * (1.0 if t > 0.4 else 0.2)) * bend * 0.45 + rng.normal(0, 0.018, 3))
            if p[2] < 0.05 and way[2] < 0:  # it lies on the leaf where it reaches it
                way[2] = 0.04
                way = _unit(way)
            p = p + way * tall / 25 * 1.15
        if detail:
            stalk(pts, 0.0036, 0.0009)
        else:
            stalk(pts[::5], 0.0036, 0.001)
        start, pairs = 9, (11 if detail else 8)
        for i in range(pairs):
            t = i / pairs
            q = start + t * (25 - start)
            k = int(q)
            c = pts[k] + (pts[min(k + 1, 25)] - pts[k]) * (q - k)
            along = _unit(pts[min(k + 1, 25)] - pts[max(k - 1, 0)])
            side = _unit(np.cross(along, (0, 0, 1)) + 1e-6)
            up = np.cross(side, along)
            long = tall * 0.36 * (1 - t) ** 0.85 + 0.02
            for s in (-1, 1):
                if rng.random() > 0.07:
                    pinna(c, _unit(side * s + along * 0.45), up, long * rng.uniform(0.8, 1.1))
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(float(c) for c in p) for p in v], [], f)
    me.materials.append(bracken_material())
    me.update()
    return me
