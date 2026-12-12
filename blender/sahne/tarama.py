"""Real scans for Claude's critical scenes: blood, flesh and mud are photographs, never painted.

The rule (user, 2026-12-12): nothing visible in a critical scene is drawn by code. Code only
places, cuts, turns, ages and blends scans. A Canvas is a sheet in metres; scans are stamped on
it at their real size, with their own colour, opacity, roughness and relief, and the result is
packed into images the builder lays on ChatGPT's geometry.

The scans live in kaynak/materials/<name> (git-ignored, docs/FAB-KONAK.md): a 4K Megascans set
each. KARASU_KAYNAK names the folder if it is not beside this checkout.
"""
import os
from functools import lru_cache
from pathlib import Path

import bpy
import numpy as np

from sahne.ortak import blended, blur, fbm, smooth_step

HAND = "hand_smear_se0wefxp"          # a bloody hand dragged down a wall, 0.25 m
DRIP = "blood_stain_shemcaac"         # a splash and its two long runs, 0.25 m
RUN = "blood_stain_sg2lfbxc"          # one long run, its drop and loose drops, 0.25 m
DROPS = "blood_stain_sheadaac"        # fallen drops and their specks, 0.25 m
SPRAY = "high_velocity_blood_spatter_sfhuaivp"  # a soaked core in dense spatter, 1 m
SMEAR = "high_velocity_blood_spatter_se1ueh1p"  # a broad band, 1 m
CLOUD = "high_velocity_blood_spatter_sgeoahup"  # a thin band, 1 m
MEAT = "meat_steak_rmuhwqp2"          # raw flesh with its sinew, 0.25 m


def source():
    """The folder that holds the scans: KARASU_KAYNAK, or kaynak/ in this checkout or, for a
    worktree, in the checkout it belongs to."""
    given = os.environ.get("KARASU_KAYNAK")
    places = [Path(given)] if given else [p / "kaynak" for p in Path(__file__).resolve().parents]
    for place in places:
        if (place / "materials").is_dir():
            return place
    raise FileNotFoundError("kaynak/materials not found: set KARASU_KAYNAK (docs/FAB-KONAK.md)")


def linear(px):
    return np.where(px <= 0.04045, px / 12.92, ((px + 0.055) / 1.055) ** 2.4)


def encoded(px):
    px = np.clip(px, 0.0, 1.0)
    return np.where(px <= 0.0031308, 12.92 * px, 1.055 * px ** (1.0 / 2.4) - 0.055)


def _read(path, size):
    image = bpy.data.images.load(str(path), check_existing=False)
    image.scale(size, size)
    px = np.empty(size * size * 4, np.float32)
    image.pixels.foreach_get(px)
    bpy.data.images.remove(image)
    return px.reshape(size, size, 4)[..., :3]  # row 0 is the bottom


@lru_cache(maxsize=16)
def scan(name, size=2048):
    """A scan as arrays, row 0 at its bottom: colour (linear), opacity, rough, normal."""
    folder = source() / "materials" / name

    def one(kind):
        found = sorted(folder.glob(f"*_{kind}.jpg"))
        if not found:
            raise FileNotFoundError(f"{folder}: no {kind} map")
        return _read(found[0], size)

    return {"colour": linear(one("BaseColor")).astype(np.float32), "opacity": one("Opacity")[..., 0],
            "rough": one("Roughness")[..., 0], "normal": one("Normal") * 2.0 - 1.0}


def _take(field, x, y):
    """Bilinear samples of a map at pixel positions x, y (inside the map)."""
    h, w = field.shape[:2]
    i, j = np.clip(np.floor(x).astype(np.int32), 0, w - 2), np.clip(np.floor(y).astype(np.int32), 0, h - 2)
    fx, fy = (x - i).astype(np.float32), (y - j).astype(np.float32)
    if field.ndim == 3:
        fx, fy = fx[..., None], fy[..., None]
    return (field[j, i] * (1 - fx) + field[j, i + 1] * fx) * (1 - fy) + (
        field[j + 1, i] * (1 - fx) + field[j + 1, i + 1] * fx) * fy


@lru_cache(maxsize=4)
def _light(name, size=1024):
    folder = source() / "materials" / name
    light = _read(next(folder.glob("*_BaseColor.jpg")), size).mean(axis=-1)
    return light / np.maximum(blur(light, size / 40), 1e-3)


def _relief(name, x0, y0, shape, texel, tile):
    """A tiling scan's light against its surroundings (1: even) over a window of a canvas,
    the scan laid tile metres wide: its cracks and hollows are below 1."""
    light = _light(name)
    n = light.shape[0]
    i = ((np.arange(shape[1]) + x0) * texel / tile * n).astype(np.int64) % n
    j = ((np.arange(shape[0]) + y0) * texel / tile * n).astype(np.int64) % n
    return light[np.ix_(j, i)]


def aged(colour, age):
    """Old blood: the scan's own light and dark kept, its red gone to a brown-black. age 0: as
    scanned (fresh); 1: decades."""
    light = colour @ np.array((0.5, 0.35, 0.15), np.float32)
    old = light[..., None] * np.array((0.44, 0.17, 0.115), np.float32) + np.array((0.004, 0.0022, 0.0018), np.float32)
    return colour * (1.0 - age) + old * age


class Canvas:
    """A sheet of size (width, height) metres that scans are stamped on."""

    def __init__(self, size, texel=0.001):
        self.texel = texel
        self.w, self.h = round(size[0] / texel), round(size[1] / texel)
        self.colour = np.zeros((self.h, self.w, 3), np.float32)
        self.normal = np.zeros((self.h, self.w, 3), np.float32)
        self.normal[..., 2] = 1.0
        self.opacity = np.zeros((self.h, self.w), np.float32)
        self.rough = np.full((self.h, self.w), 0.9, np.float32)
        self._track = None

    def stamp(self, name, centre, size, angle=0.0, crop=(0.0, 0.0, 1.0, 1.0), flip=False, age=0.8,
              strength=1.0, pool=False, spread=0.0, grain=0.0):
        """Lays the part crop (left, bottom, right, top; 0..1 of the scan) of a scan with its
        middle at centre, size metres wide and high, turned by angle radians. strength above 1
        thickens thin blood, below 1 thins it. pool: the part is a cut out of solid blood, so it
        is given an uneven outline that breaks up into the scan's own spatter, and it dried in
        cracks (the mud scan's). spread: widens the marks by this share of the scan's width (a
        hand pressed harder). grain: 0..1, how much a rough plaster's hollows stayed clean."""
        maps = scan(name)
        n = maps["opacity"].shape[0]
        half = 0.5 * float(np.hypot(*size))
        x0, x1 = (int(np.clip((centre[0] + s * half) / self.texel, 0, self.w)) for s in (-1, 1))
        y0, y1 = (int(np.clip((centre[1] + s * half) / self.texel, 0, self.h)) for s in (-1, 1))
        if x1 <= x0 or y1 <= y0:
            return
        X, Y = np.meshgrid((np.arange(x0, x1) + 0.5) * self.texel - centre[0],
                           (np.arange(y0, y1) + 0.5) * self.texel - centre[1])
        c, s = np.cos(angle), np.sin(angle)
        u, v = (X * c + Y * s) / size[0] + 0.5, (-X * s + Y * c) / size[1] + 0.5
        inside = (u >= 0) & (u <= 1) & (v >= 0) & (v <= 1)
        su = 1.0 - u if flip else u
        px = np.clip(crop[0] + su * (crop[2] - crop[0]), 0, 1) * (n - 1)
        py = np.clip(crop[1] + v * (crop[3] - crop[1]), 0, 1) * (n - 1)
        edge = np.clip(np.minimum.reduce([u, 1 - u, v, 1 - v]) / 0.04, 0.0, 1.0)  # no cut line
        solid = _take(maps["opacity"], px, py)
        for shift in (-spread, spread) if spread else ():
            solid = np.maximum(solid, _take(maps["opacity"], np.clip(px + shift * n, 0, n - 1), py))
        if crop != (0.0, 0.0, 1.0, 1.0) and not pool:  # a cut part tears off, it does not end in a line
            edge = np.clip(np.minimum.reduce([u, 1 - u, v, 1 - v]) / 0.10
                           - 1.6 * fbm(X * 45.0 + centre[0], Y * 45.0 + centre[1], 5, 3) + 0.35, 0.0, 1.0)
        alpha = np.where(inside, np.clip(solid * strength, 0.0, 1.0) * edge, 0.0)
        if grain:
            rough = _relief("old_muddy_plaster_ufvhai2lw", x0, y0, X.shape, self.texel, 0.6)
            alpha = alpha * (1.0 - grain * np.clip((rough - 1.0) / 0.12 + 0.2, 0.0, 1.0))
        if pool:
            out = 2.0 * np.hypot(u - 0.5, v - 0.5)
            wave = fbm(X * 9.0 + centre[0] * 7.0, Y * 9.0 + centre[1] * 7.0, 3, 4) - 0.5
            fray = _take(maps["opacity"], (px * 2.7) % (n - 2), (py * 2.7) % (n - 2)) - 0.5
            alpha = alpha * np.clip((0.80 - out + 0.75 * wave + 0.16 * fray) / 0.07, 0.0, 1.0)
        alpha = alpha.astype(np.float32)
        colour = aged(_take(maps["colour"], px, py), age)
        if pool:  # the scan's thin pale drops do not float in a solid pool
            thick = colour[alpha > 0.5]
            colour = np.minimum(colour, np.median(thick, axis=0) * 1.15) if len(thick) else colour
            crack = np.clip((0.93 - _relief("dry_cracked_mud_vdynded", x0, y0, X.shape, self.texel, 0.45)) / 0.12, 0.0, 1.0)
            alpha = (alpha * (1.0 - 0.55 * crack)).astype(np.float32)
        self._lay((slice(y0, y1), slice(x0, x1)), alpha, colour, maps, px, py, (c, s), (-s, c), flip)

    def _lay(self, here, alpha, colour, maps, px, py, across, along, flip):
        """Puts a scan's samples on the part here of the sheet; across and along: where the
        scan's own x and y point on it."""
        normal = _take(maps["normal"], px, py)
        nx = normal[..., 0] * (-1.0 if flip else 1.0)
        turned = np.stack([nx * across[0] + normal[..., 1] * along[0], nx * across[1] + normal[..., 1] * along[1],
                           normal[..., 2]], axis=-1)
        a = alpha[..., None]
        # Blood over blood darkens: what lies under shows through the new layer.
        under = self.opacity[here][..., None]
        both = np.minimum(colour, np.where(under > 0.05, self.colour[here], 1.0)) * 0.9 + colour * 0.1
        self.colour[here] = self.colour[here] * (1 - a) + both * a
        self.normal[here] = self.normal[here] * (1 - a) + turned * a
        self.rough[here] = self.rough[here] * (1 - alpha) + _take(maps["rough"], px, py) * alpha
        self.opacity[here] = 1.0 - (1.0 - self.opacity[here]) * (1.0 - alpha)

    def drag(self, name, path, start, length, width, offset=0.0, crop=(0.0, 0.0, 1.0, 1.0), flip=False,
             age=0.9, strength=1.0, dry=0.0):
        """Lays a scan bent along a path (points in the sheet's metres): from start metres down it
        for length metres, width wide, offset to its side. The scan's own -y runs down the path,
        so a dragged hand's streaks follow every curve. dry: 0..1, how much the wood's grain
        (the rotten-wood scan's) keeps clean where little blood was left."""
        if self._track is None or self._track[0] is not path:
            x, y = np.meshgrid((np.arange(self.w) + 0.5) * self.texel, (np.arange(self.h) + 0.5) * self.texel)
            s, t, run = along_path(x, y, [np.array(p, np.float64) for p in path], 0.8)
            t = np.where((s <= 0.0) | (s >= run - 1e-3), 1e4, t)  # nothing curls round its ends
            dy, dx = np.gradient(blur(s, 6.0))
            size = np.maximum(np.hypot(dx, dy), 1e-6)
            self._track = (path, s, t, dx / size, dy / size)
        _, s, t, dx, dy = self._track
        u, v = (t - offset) / width + 0.5, 1.0 - (s - start) / length
        inside = (u >= 0) & (u <= 1) & (v >= 0) & (v <= 1)
        rows, cols = np.flatnonzero(inside.any(axis=1)), np.flatnonzero(inside.any(axis=0))
        if not len(rows):
            return
        here = (slice(rows[0], rows[-1] + 1), slice(cols[0], cols[-1] + 1))
        u, v, inside, dx, dy = u[here], v[here], inside[here], dx[here], dy[here]
        maps = scan(name)
        n = maps["opacity"].shape[0]
        px = np.clip(crop[0] + (1.0 - u if flip else u) * (crop[2] - crop[0]), 0, 1) * (n - 1)
        py = np.clip(crop[1] + v * (crop[3] - crop[1]), 0, 1) * (n - 1)
        edge = np.clip(np.minimum(u, 1 - u) / 0.06, 0, 1) * np.clip(np.minimum(v, 1 - v) / 0.16, 0, 1)
        alpha = np.where(inside, np.clip(_take(maps["opacity"], px, py) * strength, 0.0, 1.0) * edge, 0.0).astype(np.float32)
        if dry:
            wood = _relief("old_rotten_wood_vlzhfekn", here[1].start, here[0].start, alpha.shape, self.texel, 0.9)
            patch = fbm((u + offset) * width * 5.0 + length, (v * length + start) * 2.2, 9, 3)
            alpha = alpha * (1.0 - np.clip(dry * ((wood - 0.97) / 0.07 + 5.0 * (patch - 0.42)), 0.0, 1.0)).astype(np.float32)
        colour = aged(_take(maps["colour"], px, py), age)
        self._lay(here, alpha, colour, maps, px, py, (dy, -dx), (-dx, -dy), flip)

    def images(self, name):
        """(colour, data, normal) packed images; data: opacity, roughness, the halo of what
        soaked out round the blood."""
        soft = np.clip(1.3 * blur(self.opacity, 0.004 / self.texel), 0.0, 1.0)
        # Colour spreads past the edge, so a filtered texel never mixes with black.
        seen = np.maximum(self.opacity, 1e-3)[..., None]
        near = np.stack([blur(self.colour[..., k] * seen[..., 0], 3.0) for k in range(3)], axis=-1) / np.maximum(
            blur(seen[..., 0], 3.0), 1e-3)[..., None]
        colour = np.where(self.opacity[..., None] > 0.02, self.colour, near)
        return (_pack(f"{name}_renk", encoded(colour), "sRGB"),
                _pack(f"{name}_veri", np.stack([self.opacity, self.rough, soft], axis=-1), "Non-Color"),
                _pack(f"{name}_normal", self.normal * 0.5 + 0.5, "Non-Color"))


def _pack(name, px, space):
    old = bpy.data.images.get(name)
    if old:
        bpy.data.images.remove(old)
    h, w = px.shape[:2]
    image = bpy.data.images.new(name, w, h, alpha=False)
    image.colorspace_settings.name = space
    rgba = np.ones((h, w, 4), np.float32)
    rgba[..., :3] = np.clip(px, 0.0, 1.0)
    image.pixels.foreach_set(rgba.ravel())
    image.pack()
    return image


def decal_material(name, colour, data, normal, soaked=0.6, dull=0.35, tint=(0.20, 0.095, 0.065)):
    """Old blood on a surface: where it is thick the scan covers it; soaked of it sinks in, so
    the wood or plaster under it shows through, darkened by tint. dull: raises the scan's
    roughness towards matte (dried blood)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    def node(kind, **props):
        made = nt.nodes.new("ShaderNode" + kind)
        for key, value in props.items():
            setattr(made, key, value)
        return made

    out, bsdf, coord = node("OutputMaterial"), node("BsdfPrincipled"), node("TexCoord")
    tex = []
    for image in (colour, data, normal):
        t = node("TexImage", image=image, extension="CLIP")
        nt.links.new(coord.outputs["UV"], t.inputs["Vector"])
        tex.append(t)
    split = node("SeparateColor")
    nt.links.new(tex[1].outputs["Color"], split.inputs["Color"])
    nt.links.new(tex[0].outputs["Color"], bsdf.inputs["Base Color"])
    rough = node("MapRange")
    rough.inputs["To Min"].default_value = dull
    nt.links.new(split.outputs["Green"], rough.inputs["Value"])
    nt.links.new(rough.outputs["Result"], bsdf.inputs["Roughness"])
    bsdf.inputs["Specular IOR Level"].default_value = 0.15
    bend = node("NormalMap")
    nt.links.new(tex[2].outputs["Color"], bend.inputs["Color"])
    nt.links.new(bend.outputs["Normal"], bsdf.inputs["Normal"])
    stain = node("Mix", data_type="RGBA")
    stain.inputs["A"].default_value = (1.0, 1.0, 1.0, 1.0)
    stain.inputs["B"].default_value = (*tint, 1.0)
    nt.links.new(split.outputs["Blue"], stain.inputs["Factor"])
    clear = node("BsdfTransparent")
    nt.links.new(stain.outputs["Result"], clear.inputs["Color"])
    cover = node("MapRange")
    cover.inputs["From Min"].default_value = 0.15
    cover.inputs["To Max"].default_value = 1.0 - 0.5 * soaked
    nt.links.new(split.outputs["Red"], cover.inputs["Value"])
    mix = node("MixShader")
    nt.links.new(cover.outputs["Result"], mix.inputs["Fac"])
    nt.links.new(clear.outputs["BSDF"], mix.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    mat.diffuse_color = (0.05, 0.015, 0.01, 1.0)
    return blended(mat)


def flesh_material(name="Sahne_Gercek_Et", dark=0.4):
    """Raw flesh from the scan, read through the mesh's UVs; dark: how far it has dried."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    folder = source() / "materials" / MEAT
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    got = {}
    for kind in ("BaseColor", "Roughness", "Normal"):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(next(folder.glob(f"*_{kind}.jpg"))), check_existing=True)
        t.image.colorspace_settings.name = "sRGB" if kind == "BaseColor" else "Non-Color"
        got[kind] = t
    tone = nt.nodes.new("ShaderNodeMix")
    tone.data_type, tone.blend_type = "RGBA", "MULTIPLY"
    tone.inputs["Factor"].default_value = 1.0
    tone.inputs["B"].default_value = (1.0 - 0.5 * dark, 1.0 - 0.8 * dark, 1.0 - 0.8 * dark, 1.0)
    nt.links.new(got["BaseColor"].outputs["Color"], tone.inputs["A"])
    nt.links.new(tone.outputs["Result"], bsdf.inputs["Base Color"])
    wet = nt.nodes.new("ShaderNodeMath")
    wet.operation = "MULTIPLY"
    wet.inputs[1].default_value = 0.6
    nt.links.new(got["Roughness"].outputs["Color"], wet.inputs[0])
    nt.links.new(wet.outputs[0], bsdf.inputs["Roughness"])
    bsdf.inputs["Coat Weight"].default_value = 0.35  # still wet, after all these years
    bsdf.inputs["Coat Roughness"].default_value = 0.18
    bend = nt.nodes.new("ShaderNodeNormalMap")
    bend.inputs["Strength"].default_value = 1.3
    nt.links.new(got["Normal"].outputs["Color"], bend.inputs["Color"])
    nt.links.new(bend.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Subsurface Weight"].default_value = 0.08
    bsdf.inputs["Subsurface Radius"].default_value = (0.01, 0.002, 0.001)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = (0.12, 0.02, 0.02, 1.0)
    return mat


def fly_mesh():
    """The housefly model (Florian 5000, CC BY, Fab) as one mesh a metre long, lying along y
    with its feet at z 0; an object scaled to 0.008 is a real one. Read once, then shared."""
    mesh = bpy.data.meshes.get("Karasinek")
    if mesh:
        return mesh
    folder = source() / "models" / "housefly_florian5000" / "source" / "acik"
    before = {id(o) for o in bpy.data.objects}
    bpy.ops.import_scene.fbx(filepath=str(folder / "Fly.fbx"), use_image_search=False)
    new = [o for o in bpy.data.objects if id(o) not in before]
    body = max((o for o in new if o.type == "MESH"), key=lambda o: len(o.data.polygons))
    mesh = body.data
    mesh.transform(body.matrix_world)
    co = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    low, high = co.min(axis=0), co.max(axis=0)
    middle = (low + high) / 2
    middle[2] = low[2]
    mesh.vertices.foreach_set("co", ((co - middle) / (high[1] - low[1])).ravel())
    mesh.update()
    for o in new:
        bpy.data.objects.remove(o)
    mesh.name = "Karasinek"
    mesh.use_fake_user = True
    mesh.materials.clear()
    mesh.materials.append(_fly_material(folder))
    mesh.polygons.foreach_set("material_index", np.zeros(len(mesh.polygons), np.int32))
    mesh.shade_smooth()
    return mesh


def _fly_material(folder):
    mat = bpy.data.materials.new("Sahne_Karasinek")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    for file, space, socket in (("FlyDiff.png", "sRGB", "Base Color"), ("FlyR.png", "Non-Color", "Roughness")):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(folder / file), check_existing=True)
        t.image.colorspace_settings.name = space
        if socket == "Roughness":
            nt.links.new(t.outputs["Color"], bsdf.inputs[socket])
        else:
            dark = nt.nodes.new("ShaderNodeMix")  # the model's own map is too pale for dead flies
            dark.data_type, dark.blend_type = "RGBA", "MULTIPLY"
            dark.inputs["Factor"].default_value = 1.0
            dark.inputs["B"].default_value = (0.4, 0.4, 0.4, 1.0)
            nt.links.new(t.outputs["Color"], dark.inputs["A"])
            nt.links.new(dark.outputs["Result"], bsdf.inputs[socket])
            nt.links.new(t.outputs["Alpha"], bsdf.inputs["Alpha"])
    return mat


def along_path(x, y, pts, reach):
    """For every (x, y) within reach of the polyline: arc length of its nearest point and the
    signed distance from it (positive on the side d x UP). Further away the distance is 1e4."""
    best = np.full(x.shape, 1e8, np.float32)
    s = np.zeros(x.shape, np.float32)
    sign = np.ones(x.shape, np.float32)
    xs, ys = x[0], y[:, 0]
    run = 0.0
    for a, b in zip(pts, pts[1:]):
        length = float(np.hypot(*(b - a)))
        if length < 1e-9:
            continue
        c0, c1 = np.searchsorted(xs, (min(a[0], b[0]) - reach, max(a[0], b[0]) + reach))
        r0, r1 = np.searchsorted(ys, (min(a[1], b[1]) - reach, max(a[1], b[1]) + reach))
        box = (slice(r0, r1), slice(c0, c1))
        ux, uy = (b - a) / length
        px, py = x[box] - a[0], y[box] - a[1]
        f = np.clip(px * ux + py * uy, 0.0, length)
        d2 = (px - f * ux) ** 2 + (py - f * uy) ** 2
        m = d2 < best[box]
        best[box][m] = d2[m]
        s[box][m] = (run + f)[m]
        sign[box][m] = np.where(px * uy - py * ux >= 0.0, 1.0, -1.0)[m]
        run += length
    return s, sign * np.sqrt(best), run


def sheet(name, collection, origin, eu, ev, normal, size, tree, paint, texel=0.001,
          step=0.01, lift=0.0012, tag="", bridge=False, **look):
    """A sheet of scans lying on a surface: a grid from origin along eu and ev (eu x ev =
    normal), raycast onto the tree's surface. paint(canvas) stamps the scans, in metres along
    eu and ev. bridge: the sheet spans the joints between boards (blood fills them) instead of
    falling into them. look: decal_material's settings."""
    cols, rows = int(size[0] / step) + 1, int(size[1] / step) + 1
    co = np.zeros((rows, cols, 3), np.float32)
    ok = np.zeros((rows, cols), bool)
    for j in range(rows):
        for i in range(cols):
            p = origin + eu * (i * step) + ev * (j * step)
            if tree:
                hit = tree.ray_cast(p + normal * 0.4, -normal, 0.8)
                if hit[0] is None:
                    continue
                p = hit[0]
            co[j, i] = p + normal * lift
            ok[j, i] = True
    if bridge:
        up = np.array(normal, np.float32)
        high = np.pad(np.where(ok, co @ up, -1e9), 2, mode="edge")
        top = np.max([high[2 + j:2 + j + rows, 2 + i:2 + i + cols] for j in range(-2, 3) for i in range(-2, 3)], axis=0)
        fall = top - np.where(ok, co @ up, -1e9)
        joint = (fall > 0.004) & (top > -1e8)
        flat = np.stack([np.array(origin + eu * (i * step) + ev * (j * step)) for j in range(rows) for i in range(cols)])
        flat = flat.reshape(rows, cols, 3)
        laid = flat + (top - flat @ up)[..., None] * up
        co[joint], ok = laid[joint], ok | joint
    n = round(step / texel)
    canvas = Canvas(((cols - 1) * step, (rows - 1) * step), texel)
    paint(canvas)
    images = canvas.images(name)
    inked = canvas.opacity.reshape(rows - 1, n, cols - 1, n).max(axis=(1, 3)) > 0.01
    inked = blur(inked.astype(np.float32), 1.0) > 0.0  # a cell round it, for the soaked halo
    depth = co @ np.array(normal, np.float32)  # no sheet hangs across a step in the surface
    corners = np.stack([depth[:-1, :-1], depth[:-1, 1:], depth[1:, 1:], depth[1:, :-1]])
    face = inked & (np.ptp(corners, axis=0) < 0.015) & ok[:-1, :-1] & ok[:-1, 1:] & ok[1:, 1:] & ok[1:, :-1]
    used = np.zeros((rows, cols), bool)
    for dj, di in ((0, 0), (0, 1), (1, 1), (1, 0)):
        used[dj:rows - 1 + dj, di:cols - 1 + di] |= face
    index = np.full((rows, cols), -1, np.int64)
    index[used] = np.arange(int(used.sum()))
    quads = np.stack([index[:-1, :-1][face], index[:-1, 1:][face], index[1:, 1:][face],
                      index[1:, :-1][face]], axis=1)
    jj, ii = np.nonzero(used)
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(jj))
    mesh.vertices.foreach_set("co", co[used].ravel())
    mesh.loops.add(quads.size)
    mesh.loops.foreach_set("vertex_index", quads.astype(np.int32).ravel())
    mesh.polygons.add(len(quads))
    mesh.polygons.foreach_set("loop_start", np.arange(len(quads), dtype=np.int32) * 4)
    mesh.update(calc_edges=True)
    mesh.validate()
    uv = np.stack([ii / (cols - 1), jj / (rows - 1)], axis=1).astype(np.float32)
    loops = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get("vertex_index", loops)
    mesh.uv_layers.new(name="UVMap").uv.foreach_set("vector", uv[loops].ravel())
    mesh.materials.append(decal_material(f"Sahne_Kan_{name}", *images, **look))
    obj = bpy.data.objects.new(name, mesh)
    obj["claude_scene"] = tag
    obj.visible_shadow = False
    collection.objects.link(obj)
    return obj


def gouge(canvas, nails, seed, wide_by=1.0, tone=1.0):
    """Cuts fingernail grooves into the canvas: their bared wood is the rotten-wood scan, darkest
    where they are deepest; the canvas's normals slope into them."""
    wood = bared_wood()
    n = wood.shape[0]
    U, V = np.meshgrid((np.arange(canvas.w) + 0.5) * canvas.texel, (np.arange(canvas.h) + 0.5) * canvas.texel)
    depth, low = np.zeros(U.shape, np.float32), np.zeros(U.shape, np.float32)
    for x, top_at, run, lean in nails:
        down = top_at - V
        t = np.clip(down / run, 0.0, 1.0)
        line = x + (lean + 1.6 * ((x * 431.0) % 1.0 - 0.5) * down) * down + 0.008 * (fbm(down / 0.07, 0.0 * V + x * 50.0, seed + 31, 2) - 0.5)
        wide = 0.0052 * wide_by * np.sin(np.pi * t ** 0.45) ** 0.6  # bites in wide, runs out to a scratch
        wide = wide * (0.55 + 0.9 * ((x * 977.0) % 1.0))  # each finger bit differently
        torn = 0.9 * (fbm(U / 0.004, down / 0.09, seed + 34, 2) - 0.5)  # splinters along the grain
        groove = (down > 0.0) * (down < run) * (1.0 - smooth_step(0.25, 1.0, np.abs(U - line) / np.maximum(wide, 1e-4) + torn))
        low = np.where(groove > depth, t, low)
        depth = np.maximum(depth, groove)
    i, j = (U / 0.5 * n).astype(np.int64) % n, (V / 4.0 * n).astype(np.int64) % n  # drawn out: fibres
    cut = np.clip(depth * 4.0, 0.0, 1.0).astype(np.float32)
    # The face has weathered grey; under it the wood is still warm. The scan gives its grain.
    grain = wood[j, i].mean(axis=-1, keepdims=True)
    bared = np.clip(grain / grain.mean(), 0.5, 1.5) * np.array((0.34, 0.22, 0.125), np.float32) * tone
    bared = bared * (1.0 - 0.88 * smooth_step(0.6, 1.0, depth))[..., None]
    red = (0.85 * smooth_step(0.35, 0.8, low))[..., None]  # the nails bled into the end of each
    bared = bared * (1.0 - red) + np.array((0.05, 0.012, 0.008), np.float32) * red
    canvas.colour = canvas.colour * (1.0 - cut[..., None]) + bared * cut[..., None]
    canvas.opacity = np.maximum(canvas.opacity, cut)
    gy, gx = np.gradient(blur(depth, 1.5) * 0.0015, canvas.texel)
    groove = np.stack([gx, gy, np.ones_like(gx)], axis=-1).astype(np.float32)
    groove /= np.linalg.norm(groove, axis=-1, keepdims=True)
    canvas.normal = np.where(cut[..., None] > 0.05, groove, canvas.normal)


def bared_wood():
    folder = source() / "materials" / "old_rotten_wood_vlzhfekn"
    return linear(_read(next(folder.glob("*_BaseColor.jpg")), 1024)).astype(np.float32)
