"""The light of the one burning headlight in the fog of the shore, reckoned on grids instead of thrown by chance in every picture, and the fog itself, which the
night's air carries on (esinti.py): it drifts out of the wood down to the lake, is drawn out and curled by the whirls, and over the warm water steam rises.

For every point of the air: how much of the lamp reaches it past the dead, through their shirts and through the fog before it, how much of the moon through the
crowns of the wood, how much of the sky, and what the fog round it throws back to it, again and again. Cycles then only has to look through the grids, so a
shadow in the fog has the edge it really has; the game can read the same grids.
Everything is in metres in the frame of the Empty KIYI: +y from the water up the road, z 0 where the shore begins.

One thing here is not nature's: the curtain in which the dead stand is far thicker than any fog, as steam is over a kettle, and what it throws to the eye at the
first stroke is counted at the strength real drops have, but swallowed only as much as the light that goes astray. So their hands and hair stay readable in it.

`lay()` is called by kiyi.py before each view: who stands in the light and how depends on where the picture is taken from, and on the time.
"""
import atexit
import contextlib
import functools
import math
import shutil
import tempfile
from pathlib import Path

import bpy
import numpy as np
import openvdb
from kaba import esinti
from mathutils import Matrix, Vector

WOOD = ((-13.0, 13.0), (-1.6, 17.0), (-0.3, 7.3)), (0.10, 0.10, 0.10)
LAKE = ((-13.0, 13.0), (-12.0, -1.0), (-0.3, 3.3)), (0.10, 0.10, 0.10)  # from the lamp to the shore
BEAM = ((-2.9, 1.8), (-11.2, -6.25), (-0.1, 2.2)), (0.02, 0.02, 0.02)  # where the light leaves the lamp, no broader than a hand
SPREAD = ((-4.4, 4.4), (-6.7, -0.6), (-0.1, 3.3)), (0.05, 0.05, 0.05)  # and from there to the shore. The first ends over EDGE metres where this one begins
FINE = ((-4.4, 4.4), (0.1, 4.9), (-0.1, 3.4)), (0.0125, 0.04, 0.0125)  # where the dead throw their shadows
WHOLE = ((-13.0, 13.0), (-12.0, 17.0), (-0.3, 7.3)), (0.20, 0.20, 0.20)  # lake and wood together, for the light that wanders from drop to drop
WIDE = ((-60.0, 60.0), (-75.0, 75.0), (0.0, 30.0)), (0.60, 0.60, 0.60)  # everything one can see
HAZE = 0.006, 14.0, 0.5  # the thin mist in all of it: per metre at the ground, over how many metres it thins to a third, how uneven. It parts near trees from far ones
EDGE = 0.45   # metres over which one grid takes over from another
LUMPS = 0.55  # how uneven the fog is: the spread of the logarithm of its thickness
STEAM = 0.0110, 0.55, 1.10  # the steam at the water, per metre; over how many metres it thins to a third; how uneven it is
ORDERS = 6    # how often light is followed from drop to drop
ONWARD = 0.864  # what such drops throw on the whole keeps so much of its way: a fog that throws to all sides alike does the same with the rest of its drops
RING = 5.0    # degrees round one's own shadow in which the drops throw the light straight back
SPAN, SEEN = 160.0, 1024  # metres of the wood that a picture of it from the sky shows, and its points
TURN = 8.0    # seconds after which a lump of fog has been drawn out so far that a new one takes its place
DRIFT = (0.09, -0.21, 0.0)  # metres a second: what the breeze does on the whole; its whirls are followed one by one
SHADES = {}   # what draw_masks() has drawn, by who stands there and how
WAVE = 1.8    # metres: larger lumps are carried, smaller ones also grow and go
WHIRL = 0.7, 0.08, 0.07  # metres: the widest and the smallest whirl that is not followed by itself, and how far on the whole they have carried the fog aside
MIRROR = 0.0606  # metres: half as broad as the beam is where it leaves the lamp's mirror of fourteen centimetres, that round taken as a square
# what stands in the beam does not see all of that mirror equally bright: it is a deep bowl, its wire 25 mm before its bottom, and most of the light leaves near the middle,
# as 1 / (1 + (r / 50 mm)^2)^2. Reckoned as squares one in the other: metres from the middle to the side, and the share of the light
BOWL = (0.013, 0.030), (0.025, 0.135), (0.038, 0.245), (0.054, 0.254), (MIRROR, 0.336)


@functools.cache
def workshop():
    """A folder of this run's own for the grids, gone when Blender closes."""
    folder = Path(tempfile.mkdtemp(prefix="karasu_sis_"))
    atexit.register(shutil.rmtree, folder, ignore_errors=True)
    return folder


def read(path):
    """A picture that Blender has just written, as numbers [up, aside, channel]. Not through its own list of pictures: one more or one less in that, and it
    reads the whole wood again before the next one."""
    import OpenImageIO as oiio
    f = oiio.ImageInput.open(str(path))
    if not f:
        raise SystemExit(f"SIS: {path} okunamadı")
    spec = f.spec()
    px = f.read_image(0, 0, 0, spec.nchannels, "float")
    f.close()
    return np.asarray(px, np.float32).reshape(spec.height, spec.width, spec.nchannels)[::-1]


@functools.cache
def turbulence(seed, metres, n=160):
    """A block of air as wind leaves it, `metres` long: lumps within lumps, as strong at every size as Kolmogorov's law has it. It goes on over its edges.
    Given back in two parts: lumps larger than WAVE, and the smaller ones."""
    k, kz = np.fft.fftfreq(n) * n, np.fft.rfftfreq(n) * n
    size = np.sqrt(k[:, None, None] ** 2 + k[None, :, None] ** 2 + kz[None, None] ** 2)
    size[0, 0, 0] = 1.0
    block = np.fft.rfftn(np.random.default_rng(seed).normal(0, 1, (n, n, n))) * np.where(size < 2.5, 0.0, size ** (-11 / 6))
    large, small = (np.fft.irfftn(block * part, (n, n, n)) for part in (size < metres / WAVE, size >= metres / WAVE))
    spread = (large + small).std()
    return (large / spread).astype(np.float32), (small / spread).astype(np.float32)


@functools.cache
def whirls(metres=2.0, n=128):
    """Where the fog has been carried by the whirls that are too small for the reckoned air (esinti.py follows them down to half a metre): each turns what is
    in it by about half its own width. A block of air `metres` long: the way along x, y and z at each of its points. None of it is pressed together."""
    k = [f(n, metres / n).astype(np.float32) for f in (np.fft.fftfreq, np.fft.fftfreq, np.fft.rfftfreq)]
    k = [v.reshape([-1 if i == j else 1 for j in range(3)]) for i, v in enumerate(k)]
    size = np.sqrt(k[0] ** 2 + k[1] ** 2 + k[2] ** 2)
    size[0, 0, 0] = 1.0
    keeps, rnd = np.where((size > 1 / WHIRL[0]) & (size < 1 / WHIRL[1]), size ** -3.5, 0.0), np.random.default_rng(73)
    a = [np.fft.rfftn(rnd.normal(0, 1, (n, n, n))) * keeps for _ in range(3)]
    f = [np.fft.irfftn(1j * (k[i] * a[j] - k[j] * a[i]), (n, n, n)) for i, j in ((1, 2), (2, 0), (0, 1))]
    return [(v * (WHIRL[2] / math.sqrt(sum(q.var() for q in f) / 3))).astype(np.float32) for v in f]


def along(f, at, axis, wrap=False):
    """The grid f read between its points along one axis; `at` counts in points. Outside it goes on as at its edge, or from the other side."""
    n = f.shape[axis]
    low = np.floor(at).astype(np.int64)
    share = (at - low).astype(np.float32).reshape([-1 if k == axis else 1 for k in range(f.ndim)])
    one, two = ((low % n, (low + 1) % n) if wrap else (np.clip(low, 0, n - 1), np.clip(low + 1, 0, n - 1)))
    return np.take(f, one, axis) * (1 - share) + np.take(f, two, axis) * share


class Grid:
    """A box of air: the places of its points along x, y and z."""

    def __init__(self, box, cell):
        self.box, self.cell = box, cell
        self.axes = [np.arange(a + c / 2, b, c) for (a, b), c in zip(box, cell, strict=True)]
        self.x, self.y, self.z = (v.astype(np.float32).reshape([-1 if k == i else 1 for i in range(3)]) for k, v in enumerate(self.axes))
        self.shape = tuple(len(v) for v in self.axes)

    def take_from(self, other, f):
        for k, v in enumerate(self.axes):
            f = along(f, (v - other.axes[k][0]) / other.cell[k], k)
        return f


class Carried:
    """The fog's lumps at the time t. Each point asks where its air was a while ago and finds the lump it had there; as nothing can be drawn out for ever, two
    such askings run half a turn apart, and each fades out before it begins again."""

    def __init__(self, air, t):
        self.t, self.ways, self.grid = t, [], Grid(((-13.0, 13.0), (-12.0, 17.0), (-0.3, 7.5)), (0.3, 0.3, 0.3))
        own = np.meshgrid(*(v.astype(np.float32) for v in self.grid.axes), indexing="ij")
        for k in (0, 1):
            turns, age = divmod(t + k * TURN / 2, TURN)
            was = esinti.came_from(air, own, t, age, 0.8)
            astray = [a - b + d * age for a, b, d in zip(was, own, DRIFT, strict=True)]  # beyond what the breeze does on the whole
            self.ways.append((1 - abs(2 * age / TURN - 1), 3.7 * (2 * turns + k), astray))

    def on(self, grid):
        ways = []
        for share, jump, astray in self.ways:
            astray = [grid.take_from(self.grid, f) for f in astray]
            at = [(v + a - d * self.t + jump) * np.float32(64) for v, a, d in zip((grid.x, grid.y, grid.z), astray, DRIFT, strict=True)]  # 128 points on two metres
            ways.append((share, jump, [a + esinti.sample(f, at) for a, f in zip(astray, whirls(), strict=True)]))
        both = math.hypot(*(share for share, _, _ in ways))

        def lumps(metres, stretch=(1.0, 1.0, 1.0), shift=0.0, fine=True):
            large, small = turbulence(71, metres)
            out = np.zeros(grid.shape, np.float32)
            for share, jump, astray in ways:
                at = [((v + a - d * self.t) * s + shift) * (len(large) / metres) for v, a, d, s in zip((grid.x, grid.y, grid.z), astray, DRIFT, stretch, strict=True)]
                out += share * esinti.sample(large, at)
                if fine and share > 0:
                    out += share / both * esinti.sample(small, [v + np.float32(jump * len(large) / metres) for v in at])
            return out
        return lumps


def step(lo, hi, v):
    t = np.clip((v - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def thickness(grid, lumps, wall, slope, first, near, grows, most, hem):
    """How thick the fog is, per metre: `near` where the first row stands, e times that every `grows` metres farther in, never more than `most`; the wood is full
    of it up to a ragged top. Up to six metres in it hangs over the ground, clear below `hem`. wall 0: it has sunk to a man's knees. Over the lake: its steam."""
    lump, slow = lumps(9.0, (1.0, 1.0, 1.9)), lumps(26.0, (1.0, 1.0, 1.5), 7.3, fine=False)
    above = grid.z - np.maximum(grid.y, 0) * slope
    bank = np.minimum(near * np.exp(np.clip((grid.y + 0.30 * slow - first) / grows, -20, 8)), most) * wall
    bank = bank * (1 - step(0.6, 4.6, above + 1.1 * slow)) ** 2
    lies = step(4.0, 6.0, grid.y + 0.5 * slow)
    bank = bank * (lies + (1 - lies) * step(*hem, above + 0.05 * lump))
    creep = 0.9 * lies * (1 - step(0.02, 0.50, above))
    out = (bank + creep) * np.exp(LUMPS * lump - LUMPS**2 / 2) * step(-0.12, -0.02, above)
    if grid.axes[1][0] < 0.9:
        thick, thins, uneven = STEAM
        shore = (1 - step(-0.6, 0.9, grid.y)) * step(-12.0, -11.0, grid.y) * (1 - step(10.0, 12.8, np.abs(grid.x)))
        wisps = lumps(5.0, (1.0, 1.0, 0.7), 2.1)  # drawn out upwards, as what rises is
        out = out + thick * shore * np.exp(-np.maximum(grid.z, 0) / thins + uneven * wisps - uneven**2 / 2) * (1 - step(2.2, 3.2, grid.z)) * step(-0.02, 0.04, grid.z)
    return out.astype(np.float32)


def masks(lamp, groups, folder):
    """How much light comes past and through each group, seen from the lamp: (how far off it stands, half width and half height of the picture at one metre,
    picture). groups: (metres from the lamp, points across their picture, [(mesh, place)]). Whoever stands as before is not drawn again: all of them are kept
    until Blender closes, two million bytes each."""
    who = [repr((round(off, 5), width, [(mesh.name, [round(v, 5) for row in place for v in row]) for mesh, place in people])) for off, width, people in groups]
    if any(w not in SHADES for w in who):
        draw_masks(lamp, [(w, *g) for w, g in zip(who, groups, strict=True) if w not in SHADES], folder)
    return [(*SHADES[w][:3], SHADES[w][3].astype(np.float32) / 255) for w in who]


def draw_masks(lamp, groups, folder):
    sc, was = bpy.data.scenes.new("SIS_maske"), bpy.context.scene
    try:
        sc.render.engine, sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.use_adaptive_sampling = "CYCLES", 12, False, False
        sc.cycles.transparent_max_bounces, sc.view_settings.view_transform = 64, "Raw"
        sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "OPEN_EXR", "RGB"
        sc.world = bpy.data.worlds.new("SIS_maske")
        sc.world.use_nodes = True
        nt = sc.world.node_tree
        nt.nodes.clear()
        white, end, ray = nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeLightPath")
        white.inputs[0].default_value = (1, 1, 1, 1)
        nt.links.new(ray.outputs["Is Camera Ray"], white.inputs[1])  # only what is looked through shows it: a body in its light would be grey, not black
        nt.links.new(white.outputs[0], end.inputs[0])
        cam = bpy.data.objects.new("SIS_maske", bpy.data.cameras.new("SIS_maske"))
        cam.location, cam.rotation_euler, cam.data.clip_start = lamp, (math.radians(90), 0, 0), 0.05
        sc.collection.objects.link(cam)
        sc.camera = cam
        for k, (who, off, width, people) in enumerate(groups):
            stand, wide, high = [], 0.0, 0.0
            for mesh, place in people:
                ob = bpy.data.objects.new("SIS_maske", mesh)
                ob.matrix_world = place
                sc.collection.objects.link(ob)
                stand.append(ob)
                for corner in ((x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)):
                    lo, hi = Vector(ob.bound_box[0]), Vector(ob.bound_box[6])
                    p = place @ Vector(hi[i] if c else lo[i] for i, c in enumerate(corner)) - Vector(lamp)
                    wide, high = max(wide, abs(p.x) / p.y), max(high, abs(p.z) / p.y)
            wide, high = 1.02 * wide, 1.02 * high
            r = sc.render
            r.resolution_x, r.resolution_y, r.resolution_percentage = width, round(width * high / wide), 100
            cam.data.sensor_fit, cam.data.angle = "HORIZONTAL", 2 * math.atan(wide)
            r.filepath = str(folder / f"maske_{k}.exr")
            bpy.ops.render.render(write_still=True, scene=sc.name)
            seen = np.clip(read(r.filepath)[..., 0].T, 0, 1)  # [aside, up]
            SHADES[who] = off, wide, high, (255 * seen + 0.5).astype(np.uint8)
            for ob in stand:
                bpy.data.objects.remove(ob)
    finally:
        if bpy.context.window:
            bpy.context.window.scene = was
        world, eye = sc.world, sc.camera
        bpy.data.scenes.remove(sc)
        if world:
            bpy.data.worlds.remove(world)
        if eye:
            data = eye.data
            bpy.data.objects.remove(eye)
            bpy.data.cameras.remove(data)


def softened(picture, scale):
    """A picture of shadows with the edges that the whole of the lamp's mirror gives them (`BOWL`); scale: how many of its points a metre of the mirror is there. What
    lies outside the picture is open."""
    squares = [(round(half * scale), share) for half, share in BOWL]
    most, (w, h) = max(n for n, _ in squares), picture.shape
    sums = np.pad(picture, (most + 1, most), constant_values=1.0).cumsum(0, dtype=np.float64).cumsum(1)
    out = np.zeros(picture.shape)
    for n, share in squares:
        a, b = most - n, most + n + 1
        out += share / (2 * n + 1) ** 2 * (sums[b:b + w, b:b + h] - sums[a:a + w, b:b + h] - sums[b:b + w, a:a + h] + sums[a:a + w, a:a + h])
    return out.astype(np.float32)


def comes_through(grid, lamp, shades):
    """The share of the lamp that gets past everybody who stands before each point. The lamp is as broad as its mirror: the farther behind a man the fog lies, the
    softer is the edge of his shadow in it."""
    out = np.ones(grid.shape, np.float32)
    x, z = grid.axes[0] - lamp[0], grid.axes[2] - lamp[2]
    for off, wide, high, picture in shades:
        w, h = picture.shape
        soft, seen_at = -1, picture
        for j, y in enumerate(grid.axes[1]):
            far = y - lamp[1]
            behind = float(step(off - 0.10, off + 0.12, far))
            if behind == 0:
                continue
            scale = max(far - off, 0) / (far * off) / (2 * wide / w)
            if abs(scale - soft) > 0.06 * scale:
                soft, seen_at = scale, softened(picture, scale)
            # one point of the grid takes in all the light round it, not a single ray
            blur = max(1, round(grid.cell[0] / far / (2 * wide / w)))
            p = seen_at if blur == 1 else seen_at[: w // blur * blur, : h // blur * blur].reshape(w // blur, blur, h // blur, blur).mean((1, 3))
            u, v = (x / far + wide) / (2 * wide) * w / blur - 0.5, (z / far + high) / (2 * high) * h / blur - 0.5
            seen = along(along(np.pad(p, 1, constant_values=1.0), u + 1, 0), v + 1, 1)
            out[:, j] *= 1 - behind * (1 - seen)
    return out


def through_the_fog(grid, thick, lamp, before=None):
    """How much fog lies between the lamp and each point, followed slice by slice along the light; `before`: what it has gone through up to the first slice."""
    x, y, z = (v - c for v, c in zip(grid.axes, lamp, strict=True))
    first = int(np.searchsorted(y, 0.0, "right"))  # nothing shines backwards
    depth, before = np.zeros(grid.shape, np.float32), np.zeros((grid.shape[0], grid.shape[2]), np.float32) if before is None else before
    depth[:, first] = before
    for j in range(first + 1, grid.shape[1]):
        back = y[j - 1] / y[j]
        u, v = (x * back - x[0]) / grid.cell[0], (z * back - z[0]) / grid.cell[2]
        here = 0.5 * (along(along(thick[:, j - 1], u, 0), v, 1) + thick[:, j])
        before = along(along(before, u, 0), v, 1) + here * grid.cell[1] * np.sqrt(1 + (x[:, None] / y[j]) ** 2 + (z[None] / y[j]) ** 2).astype(np.float32)
        depth[:, j] = before
    return depth


@contextlib.contextmanager
def depths(sc, size, away):
    """For as long as it is open, take(place, **lens) tells how far everything is that a camera sees from there: metres straight ahead, not along the ray (measured), as
    numbers [up, aside], `size` points each way. What is in `away` is not there meanwhile. Afterwards all is as it was."""
    cam = bpy.data.objects.new("SIS_derinlik", bpy.data.cameras.new("SIS_derinlik"))
    sc.collection.objects.link(cam)
    ng = bpy.data.node_groups.new("SIS_derinlik", "CompositorNodeTree")
    ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    layer, r, s, kept = sc.view_layers[0], sc.render, sc.cycles, sc.render.image_settings
    was = [(o, k, getattr(o, k)) for o, keys in (
        (sc, ("camera", "compositing_node_group")), (r, ("resolution_x", "resolution_y", "resolution_percentage", "filepath", "use_border", "use_compositing")),
        (s, ("samples", "use_denoising", "use_adaptive_sampling")), (kept, ("file_format", "color_mode", "color_depth")), (layer, ("use_pass_z",))) for k in keys]

    def take(place, **lens):
        for k, v in lens.items():
            setattr(cam.data, k, v)
        cam.matrix_world = place
        bpy.ops.render.render(write_still=True, scene=sc.name)
        return read(r.filepath)[..., 0]
    try:
        for o in away:
            o.hide_render = True
        layer.use_pass_z = True
        look, end = ng.nodes.new("CompositorNodeRLayers"), ng.nodes.new("NodeGroupOutput")
        look.scene = sc
        ng.links.new(look.outputs["Depth"], end.inputs["Image"])
        sc.camera, sc.compositing_node_group = cam, ng
        r.use_compositing, r.use_border, r.resolution_x, r.resolution_y, r.resolution_percentage = True, False, size, size, 100
        s.samples, s.use_denoising, s.use_adaptive_sampling = 1, False, False
        kept.file_format, kept.color_mode, kept.color_depth = "OPEN_EXR", "RGB", "32"
        r.filepath = str(workshop() / "derinlik.exr")
        yield take
    finally:
        for o in away:
            o.hide_render = False
        for o, k, v in was:
            setattr(o, k, v)
        data = cam.data
        bpy.data.objects.remove(cam)
        bpy.data.cameras.remove(data)
        bpy.data.node_groups.remove(ng)


def seen_from(sc, mark, there, soft):
    """The wood as it looks from a place in the sky (`there`: the way to it, in the frame of the Empty KIYI): how high over the shore each ray from it first
    meets something. Gives back what is asked of it afterwards: at(x, y, z), the share of that light that reaches a place; so many metres a shadow's edge
    has grown wide."""
    there = Vector(there).normalized()
    side = Vector((0, 0, 1)).cross(there).normalized()
    up = there.cross(side)
    eye = Vector((0.0, 4.0, 0.0)) + 90.0 * there
    air = [o for o in sc.objects if not o.hide_render and (o.type == "VOLUME" or o.name.startswith(("KIYI_su_sisi", "KIYI_pus", "KIYI_golge", "KIYI_ziyaretci", "KIYI_turba")))]
    with depths(sc, SEEN, air) as take:
        far = take(mark.matrix_world @ Matrix((*zip(side, up, there, eye, strict=True), (0, 0, 0, 1))), type="ORTHO", ortho_scale=SPAN, clip_start=0.1, clip_end=400.0).T  # [aside, up]
    v = ((np.arange(SEEN) + 0.5) / SEEN - 0.5) * SPAN
    meets = eye.z + v[None] * up.z - np.minimum(far, 1e4) * there.z

    @functools.cache
    def passes(level):
        """What gets down to half a metre times `level`, blurred twice over: [aside, up]."""
        f = (meets < 0.5 * level + 0.3).astype(np.float32)
        n = round(0.5 * soft / SPAN * SEEN)
        for axis in (0, 1, 0, 1):
            f = np.cumsum(np.pad(f, [(n + 1, n) if k == axis else (0, 0) for k in (0, 1)], mode="edge"), axis, dtype=np.float64)
            f = (np.take(f, np.arange(2 * n + 1, f.shape[axis]), axis) - np.take(f, np.arange(f.shape[axis] - 2 * n - 1), axis)) / (2 * n + 1)
        return f.astype(np.float32)

    def at(x, y, z):
        a, b = (sum(np.float32(w[k]) * (p - np.float32(eye[k])) for k, p in enumerate((x, y, z))) for w in (side, up))
        a, b = ((p / SPAN + 0.5) * SEEN - 0.5 for p in np.broadcast_arrays(a, b))
        out, z = np.zeros(a.shape, np.float32), np.broadcast_to(z, a.shape)
        low = np.floor(2 * z).astype(np.int32)
        for level in range(int(low.min()), int(low.max()) + 1):
            here = low == level
            if here.any():
                f = np.stack([passes(level), passes(level + 1)], 2)
                out[here] = esinti.sample(f, (a[here], b[here], 2 * z[here] - level), (False, False, False))
        return out
    return at


def moon_through(grid, thick, moon):
    """How much fog the moon's light has gone through when it comes to each point, followed down slice by slice."""
    out, dz = np.zeros(grid.shape, np.float32), grid.cell[2]
    long = dz / moon[2]
    a, b = (np.arange(grid.shape[i]) + moon[i] / moon[2] * dz / grid.cell[i] for i in (0, 1))
    before = np.zeros(grid.shape[:2], np.float32)
    for k in range(grid.shape[2] - 2, -1, -1):
        before = along(along(before + 0.5 * long * thick[..., k + 1], a, 0), b, 1) + 0.5 * long * thick[..., k]
        out[..., k] = before
    return out


def thrown_about(grid, thick, source, sky=None):
    """What the fog round each point sends to it, from 26 sides, drop after drop. Gives back the mean of it over all sides. sky: how bright it is over each
    point of the grid; it shines in from above wherever a way begins."""
    whole, sent = np.zeros(grid.shape, np.float32), source
    sides = [(a, b, c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) if (a, b, c) != (0, 0, 0)]
    # how much a step of one and the same length lets through, and how much of what is sent in it gets out: asked once, for the six lengths there are
    lengths = {round(math.dist((0, 0, 0), [s * c for s, c in zip(side, grid.cell, strict=True)]), 6) for side in sides}
    keeps = {long: np.exp(-thick * np.float32(long)) for long in lengths}
    gets_out = {long: np.where(thick > 1e-4, (1 - keeps[long]) / np.maximum(thick, 1e-4), np.float32(long)) for long in lengths}
    for turn in range(ORDERS):
        mean = np.zeros(grid.shape, np.float32)
        for part in esinti.hands().map(lambda side: from_one_side(grid, side, keeps, gets_out, sent, sky if turn == 0 and side[2] < 0 else None), sides):  # noqa: B023
            mean += part
        whole += mean
        sent = thick * mean
    return whole


def from_one_side(grid, side, keeps, gets_out, sent, sky):
    """One of the 26 ways of thrown_about(), walked through the whole grid, layer by layer; weighed as its share in the mean."""
    share = {1: 0.0476, 2: 0.0381, 3: 0.0321}[sum(map(abs, side))]  # Lebedev's weights for 26 directions
    axis = next(k for k in range(3) if side[k])
    long = round(math.dist((0, 0, 0), [s * c for s, c in zip(side, grid.cell, strict=True)]), 6)
    to = tuple(slice(1, None) if d > 0 else slice(None, -1) if d < 0 else slice(None) for k, d in enumerate(side) if k != axis)
    of = tuple(slice(None, -1) if d > 0 else slice(1, None) if d < 0 else slice(None) for k, d in enumerate(side) if k != axis)
    k, s, out = (np.moveaxis(v, axis, 0) for v in (keeps[long], gets_out[long] * sent, np.empty(grid.shape, np.float32)))
    above = None if sky is None else np.moveaxis(np.broadcast_to(sky, grid.shape), axis, 0)
    light = None
    for i in range(len(k)) if side[axis] > 0 else range(len(k) - 1, -1, -1):
        moved = np.zeros(k.shape[1:], np.float32) if above is None else above[i].copy()
        if light is not None:
            moved[to] = light[of]
        light = moved * k[i]
        out[i] = share * (light + 0.5 * s[i])
        light = light + s[i]
    return np.moveaxis(out, 0, axis)


def haze(col, parent, material, eye, night, box=WIDE):
    """The thin mist that stands in the whole wood and over the lake: it lets every row of trees pale a little more than the one before it. The clouded sky
    lights it from above, and the moon between the crowns: who looks towards the moon sees its light come down in broad, soft shafts, who looks away hardly
    any. It is so thin that no light is thrown about in it twice."""
    grid = Grid(*box)
    moon, shines, sky, crowns, roof = night
    moon = Vector(moon).normalized()
    thick, thins, uneven = HAZE
    high = np.maximum(grid.z, 0)
    lump = esinti.sample(turbulence(72, 60.0)[0], [v * np.float32(160 / 60.0) for v in (grid.x, grid.y, 2 * grid.z)])
    dense = np.broadcast_to(thick * np.exp(-high / thins + uneven * lump - uneven**2 / 2) * (1 - step(24.0, 30.0, grid.z)), grid.shape).astype(np.float32)
    # the phase function of drops_send() counts what drops really send next to a density that stands for far fewer of them; here the density is the real one
    onward = drops_send(grid, [np.float32(-v) for v in moon], eye) * (1 - ONWARD)
    light = dense * (0.5 * sky * roof(grid.x, grid.y, grid.z) + shines / (4 * math.pi) * crowns(grid.x, grid.y, grid.z) * onward)
    hang(col, parent, material, "pus", grid, 0.15, density=dense, gece=light).visible_shadow = False  # what it takes of a lamp's light is next to nothing


def hang(col, parent, material, name, grid, stride, **fields):
    """Writes the grids and hangs them into the scene in place of the last ones. Gives back the object. It stays the same one: when an object goes and
    another comes, Blender reads the whole wood again."""
    folder = workshop()
    turn = sum(1 for _ in folder.glob(f"{name}_*.vdb"))  # Blender keeps a grid it has read once: every new one gets a name of its own
    path = folder / f"{name}_{turn}.vdb"
    write(path, grid, **fields)
    if turn > 1:  # what the picture before the last one read is not wanted any more; its name stays taken
        (folder / f"{name}_{turn - 2}.vdb").write_bytes(b"")
    ob = bpy.data.objects.get(f"KIYI_sis_{name}")
    if ob:
        ob.data.filepath = str(path)
        if not math.isclose(ob.data.render.step_size, stride, rel_tol=1e-5):
            ob.data.render.step_size = stride
        return ob
    data = bpy.data.volumes.new(f"KIYI_sis_{name}")
    data.filepath = str(path)
    data.render.precision, data.render.clipping = "HALF", 0.0  # the thinnest mist still shines where the lamp is near: nothing of it is cut away
    data.render.space, data.render.step_size = "OBJECT", stride
    data.materials.append(material)
    ob = bpy.data.objects.new(f"KIYI_sis_{name}", data)
    ob.parent, ob.matrix_parent_inverse = parent, Matrix.Identity(4)
    col.objects.link(ob)
    return ob


def write(path, grid, **fields):
    turn = openvdb.createLinearTransform([[grid.cell[0], 0, 0, 0], [0, grid.cell[1], 0, 0], [0, 0, grid.cell[2], 0], [*(v[0] for v in grid.axes), 1]])
    out = []
    for name, f in fields.items():
        g = openvdb.FloatGrid()
        g.copyFromArray(f, tolerance=1e-5)
        g.name, g.transform, g.saveFloatAsHalf = name, turn, True
        out.append(g)
    openvdb.write(str(path), out)


def evenly(aside, spread):
    """An even light as broad as the mirror, every point of which spreads over a bell curve so wide: how strong it is that far aside, all of it together 1.
    The error function by Polya's formula, good to half a hundredth."""
    spread = np.maximum(spread, 0.006) * math.sqrt(2)
    a, b = (np.sign(x) * np.sqrt(1 - np.exp(-4 / math.pi * x * x)) for x in ((aside + MIRROR) / spread, (aside - MIRROR) / spread))
    return (a - b) / (4 * MIRROR)


def beam_at(grid, lamp, aim, wide, high, cone):
    """The strength of the headlight at each point as its reflector sends it, by the square of the distance, and dying away towards the edge of its cone (the
    cosine of half its angle); see beam() and bulb() in kiyi.py. It leaves the lamp as broad as its mirror is."""
    aim = np.array(aim) / np.linalg.norm(aim)
    side = np.cross(aim, (0, 0, 1.0))
    side /= np.linalg.norm(side)
    up = np.cross(side, aim)
    r = [v - np.float32(c) for v, c in zip((grid.x, grid.y, grid.z), lamp, strict=True)]
    ahead, a, u = (sum(np.float32(w[k]) * r[k] for k in range(3)) for w in (aim, side, up))
    far = r[0] ** 2 + r[1] ** 2 + r[2] ** 2 + np.float32(1e-6)
    beyond = np.maximum(np.sqrt(a * a + u * u) - np.float32(MIRROR), 0)  # the mirror's edge
    rim = step(cone, 1.0, ahead / np.sqrt(ahead * ahead + beyond * beyond + np.float32(1e-6)))
    ahead = np.maximum(ahead, 0)
    bright = 2 * math.pi * wide * high * evenly(a, wide * ahead) * evenly(u, high * ahead) * (ahead**2 + 0.01) / (far + 0.01)
    return ((bright + 0.012 / np.maximum(far, 0.005)) * rim).astype(np.float32)


def drops_send(grid, to, eye, smoke=False):
    """How much of a light that goes the way `to` the drops at each point send to the eye, next to drops that would send as much to every side. Water drops of a hundredth of
    a millimetre throw nearly all of it onward (Jendersie and d'Eon 2023, without the half that hardly leaves its way), little to the side, and more again
    straight back: a cloud lit from where one stands gives back 1/18 per steradian (every lidar measures it), and that brightness is a ring round one's own
    shadow, the spectre of the Brocken. The droplets of a candle's smoke are twenty times smaller and throw light aside as well."""
    on = [np.float32(c) - v for v, c in zip((grid.x, grid.y, grid.z), eye, strict=True)]
    far = np.sqrt((to[0] ** 2 + to[1] ** 2 + to[2] ** 2) * (on[0] ** 2 + on[1] ** 2 + on[2] ** 2))
    turn = np.clip((to[0] * on[0] + to[1] * on[1] + to[2] * on[2]) / np.maximum(far, 1e-4), -1, 1)
    if smoke:
        return 0.51 / (1.49 - 1.4 * turn) ** 1.5  # Henyey and Greenstein, 0.7
    g, a, share = 0.556, 22.0, 0.482
    side = share * (1 - g * g) / (1 + g * g - 2 * g * turn) ** 1.5 * (1 + a * turn**2) / (1 + a * (1 + 2 * g * g) / 3)
    straight_back = (4 * math.pi / 18 - 0.16) * np.exp(-((np.arccos(-turn) / math.radians(RING)) ** 2))
    return (side + straight_back) / (1 - ONWARD)


def dried(off):
    """How much of a cold fog is left so many metres from a burning lantern: round it the air is warm, and its drops are gone (as bugu.py reckons it at the stone mouth)."""
    return 1 - 0.92 * np.exp(-((off / 0.60) ** 2))


def halved(f):
    a, b, c = (n // 2 for n in f.shape)
    return f.reshape(a, 2, b, 2, c, 2).mean((1, 3, 5))


def away_from(grid, lamp):
    return [v - np.float32(c) for v, c in zip((grid.x, grid.y, grid.z), lamp, strict=True)]


def within(box, at):
    """How much of the fog a grid shows: all in its middle, less and less over its edges, where another takes over. Its floor lies in the lake or in the mud."""
    out = step(box[2][1], box[2][1] - EDGE, at.z)
    for (a, b), v in zip(box[:2], (at.x, at.y), strict=True):
        out = out * step(a, a + EDGE, v) * step(b, b - EDGE, v)
    return out


def lay(col, parent, material, lamp, aim, wide, high, cone, power, shades, eye, fog, night, air, t=0.0, rough=1, beside=False, held=None):
    """Works the light out and hangs the grids into the scene. shades: who stands in it, nearest first, as masks() gave them. eye: from where it is looked at.
    fog: what thickness() wants to know; there drops stand for it that send light to every side alike. night: the way to the moon, its strength on what faces
    it, the brightness of the sky, and what seen_from() gave for the moon and for the zenith. air: where esinti.py has kept the breeze; t: seconds; rough: how
    many times coarser the beam and the shadows may be, for small pictures; beside: the beam is looked at from its side, close to the lamp, and wants finer
    steps; held: where the flame in his hand burns, and its watts."""
    lake, wood, soft, whole = Grid(*LAKE), Grid(*WOOD), Grid(FINE[0], (0.05, 0.05, 0.05)), Grid(*WHOLE)
    near, beam, spread = (Grid(box, tuple(c * rough for c in cell)) for box, cell in (FINE, BEAM, SPREAD))
    carried = Carried(air, t)
    dense = {g: thickness(g, carried.on(g), **fog) for g in (lake, wood, soft, beam, spread)}
    dense[near] = near.take_from(soft, dense[soft])
    way = {lake: through_the_fog(lake, dense[lake], lamp)}
    gone = along(way[lake], np.array([(wood.axes[1][0] - lake.axes[1][0]) / lake.cell[1]]), 1)[:, 0]
    for axis, k in ((0, 0), (1, 2)):
        gone = along(gone, (wood.axes[k] - lake.axes[k][0]) / lake.cell[k], axis)
    way[wood] = through_the_fog(wood, dense[wood], lamp, gone)
    way[near] = near.take_from(wood, way[wood])
    way[beam], way[spread] = (g.take_from(lake, way[lake]) for g in (beam, spread))
    strength = power / (4 * math.pi) / (4 * math.pi)  # watts to every side, and every drop sends them on
    once = {g: beam_at(g, lamp, aim, wide, high, cone) * np.exp(-way[g]) * comes_through(g, lamp, shades) * strength for g in (lake, wood, near, beam, spread)}
    thick, source = np.zeros(whole.shape, np.float32), np.zeros(whole.shape, np.float32)
    for g in (lake, wood):
        j = round((g.box[1][0] - whole.box[1][0]) / whole.cell[1])
        for f, part in ((thick, dense[g]), (source, dense[g] * once[g])):
            small = halved(part)
            f[:, j:j + small.shape[1], :small.shape[2]] = small
    again = thrown_about(whole, thick, source)
    moon, shines, sky, crowns, roof = night
    moon = Vector(moon).normalized()
    moonlit = np.exp(-moon_through(whole, thick, moon)) * crowns(whole.x, whole.y, whole.z) * shines / (4 * math.pi)
    # of the sky each place sees what the crowns over it leave open; the horizon, which these ways leave out, gives half as much again
    late = thrown_about(whole, thick, thick * moonlit, 1.5 * sky * roof(whole.x, whole.y, np.float32(whole.axes[2][-1])))
    # one grid takes over from another inside its edges, and all together are the whole fog
    a, b = WOOD[0][1][0] + 0.05, LAKE[0][1][1] - 0.05
    inside = {near: within(FINE[0], near), wood: (1 - within(FINE[0], wood)) * step(a, b, wood.y), beam: within(BEAM[0], beam),
              spread: within(SPREAD[0], spread) * (1 - step(a, b, spread.y)), lake: (1 - within(BEAM[0], lake) - within(SPREAD[0], lake)) * (1 - step(a, b, lake.y))}
    for name, g, stride in (("uzak", wood, wood.cell[1]), ("yakin", near, FINE[1][1]), ("gol", lake, 0.015 if beside else 0.05), ("huzme", beam, 0.004 if beside else 0.010),
                            ("yayilan", spread, 0.008 if beside else 0.020)):
        light = dense[g] * (once[g] * drops_send(g, away_from(g, lamp), eye) + g.take_from(whole, again))
        cool = dense[g] * (g.take_from(whole, moonlit) * drops_send(g, [np.float32(-v) for v in moon], eye) + g.take_from(whole, late))
        more = {}
        if held:
            r = away_from(g, held[0])
            apart = np.maximum(r[0] ** 2 + r[1] ** 2 + r[2] ** 2, (0.6 * g.cell[0]) ** 2)  # squared
            more["elde"] = (dense[g] * dried(np.sqrt(apart)) * inside[g] * (held[1] / (4 * math.pi) / (4 * math.pi) / apart) * drops_send(g, r, eye)).astype(np.float32)
        hang(col, parent, material, name, g, stride, density=dense[g] * inside[g], isik=light * inside[g], gece=cool * inside[g], **more)
