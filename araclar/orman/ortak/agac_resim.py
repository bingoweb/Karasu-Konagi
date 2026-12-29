"""Trees far off are pictures: each kind seen from twelve sides, level, without perspective, all in one drawing.
blender -b --factory-startup -P agac_resim.py -- <scene.blend> <out folder> <mesh name>=<short name> …
Writes <short>.json (radius, foot, top) and <short>_a.png (colour, how much of the spot is tree) and <short>_b.png (which way it faces: aside, up; how far before the axis; how much sky it sees)"""
import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
import OpenImageIO as oiio

scene, out, *kinds = sys.argv[sys.argv.index("--") + 1:]
out = Path(out)
out.mkdir(parents=True, exist_ok=True)
SIDES, W, H, SAMPLES = 12, 384, 768, 48


def picture(kind, short):
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(scene) as (there, here):
        if kind not in there.meshes:
            raise SystemExit("AGAC yok: " + kind)
        here.meshes = [kind]
    me, sc = here.meshes[0], bpy.context.scene
    co = np.zeros(3 * len(me.vertices), np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    r, z0, z1 = float(np.hypot(co[:, 0], co[:, 1]).max()) * 1.01, float(co[:, 2].min()) - 0.05, float(co[:, 2].max()) + 0.05
    z0 = max(z0, -0.6)
    for k in range(SIDES):
        o = bpy.data.objects.new(f"{short}_{k}", me)
        o.location, o.rotation_euler = ((2 * k + 1) * r, 0, 0), (0, 0, math.radians(-90 - 360 * k / SIDES))
        sc.collection.objects.link(o)
    cam = bpy.data.cameras.new("goz")
    eye = bpy.data.objects.new("goz", cam)
    sc.collection.objects.link(eye)
    sc.camera = eye
    cam.type, cam.clip_start, cam.clip_end = "ORTHO", 0.1, 500
    eye.location, eye.rotation_euler = (SIDES * r, -100, (z0 + z1) / 2), (math.pi / 2, 0, 0)
    # one point of the picture is as broad as this and as high as that
    broad, high = 2 * r / W, (z1 - z0) / H
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = SIDES * W, H, 100
    sc.render.pixel_aspect_x, sc.render.pixel_aspect_y = (1, high / broad) if high > broad else (broad / high, 1)
    cam.sensor_fit, cam.ortho_scale = "HORIZONTAL", SIDES * 2 * r
    w = sc.world = bpy.data.worlds.new("gok")
    w.use_nodes = True
    nt = w.node_tree
    bg, tc, up = next(n for n in nt.nodes if n.type == "BACKGROUND"), nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    over = nt.nodes.new("ShaderNodeMath")
    over.operation, over.inputs[1].default_value = "GREATER_THAN", 0.0
    nt.links.new(tc.outputs["Generated"], up.inputs[0])
    nt.links.new(up.outputs["Z"], over.inputs[0])
    nt.links.new(over.outputs[0], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0
    w.mist_settings.start, w.mist_settings.depth, w.mist_settings.falloff = 100 - r, 2 * r, "LINEAR"
    sc.render.engine, sc.render.film_transparent = "CYCLES", True
    c = sc.cycles
    c.device, c.samples, c.use_denoising, c.use_adaptive_sampling, c.max_bounces, c.diffuse_bounces, c.transparent_max_bounces, c.filter_width = "CPU", SAMPLES, False, False, 1, 1, 96, 1.0
    sc.render.use_persistent_data = False
    v = sc.view_layers[0]
    v.use_pass_normal = v.use_pass_mist = v.use_pass_diffuse_color = v.use_pass_diffuse_direct = v.use_pass_diffuse_indirect = True
    s = sc.render.image_settings
    if hasattr(s, "media_type"):
        s.media_type = "MULTI_LAYER_IMAGE"
    s.file_format, s.color_depth = "OPEN_EXR_MULTILAYER", "32"
    path = out / f"{short}.exr"
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    got, i = {}, oiio.ImageInput.open(str(path))
    part = 0
    while i.seek_subimage(part, 0):
        sp = i.spec()
        a = i.read_image(part, 0, 0, sp.nchannels, "float").reshape(sp.height, sp.width, sp.nchannels)
        for j, name in enumerate(sp.channelnames):
            got[name.split(".", 1)[-1] if name.count(".") > 1 else name] = a[..., j]
        part += 1
    i.close()
    print("AGAC katmanlar", sorted(got), flush=True)
    pick = lambda name, axes: np.stack([next(a for k, a in got.items() if k.endswith(f"{name}.{x}")) for x in axes], -1)
    alpha = next(a for k, a in got.items() if k.endswith("Combined.A"))
    share = np.maximum(alpha, 1e-4)[..., None]
    colour = pick("Diffuse Color", "RGB") / share if any("Diffuse Color" in k for k in got) else pick("DiffCol", "RGB") / share
    names = ("Diffuse Direct", "Diffuse Indirect") if any("Diffuse Direct" in k for k in got) else ("DiffDir", "DiffInd")
    light = sum(pick(n, "RGB").mean(-1) for n in names) / share[..., 0]
    no = pick("Normal", "XYZ")
    mist = next(a for k, a in got.items() if k.endswith(("Mist.Z", "Mist.X", "Mist.V", "Mist.Y")))
    far = np.clip((mist - (1 - alpha)) / share[..., 0], 0, 1)
    no /= np.maximum(np.linalg.norm(no, axis=-1, keepdims=True), 1e-5)
    data = np.concatenate([colour, no[..., :1], no[..., 2:3], (1 - far)[..., None], light[..., None]], -1)
    sure = (alpha > 0.15).astype(np.float32)[..., None]
    f = np.concatenate([data * sure, sure], -1)
    for _ in range(24):  # beyond the leaves the nearest leaf goes on, so that no dark rim is seen from far away; each side for itself
        g = f.reshape(H, SIDES, W, -1)
        near = sum(np.roll(g, s_, a_) for s_ in (-1, 1) for a_ in (0, 2))
        near = near.reshape(f.shape)
        new = f[..., -1:] < 0.5
        full = near[..., -1:] > 0.5
        f = np.where(new & full, near / np.maximum(near[..., -1:], 1e-6), f)
    mean = (data * sure).sum((0, 1)) / sure.sum()
    f = np.where(f[..., -1:] > 0.5, f[..., :-1], mean)
    srgb = lambda x: np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-6) ** (1 / 2.4) - 0.055)
    byte = lambda x: np.clip(x * 255 + 0.5, 0, 255).astype(np.uint8)
    a8 = np.concatenate([byte(srgb(np.clip(f[..., :3], 0, 1))), byte(alpha)[..., None]], -1)
    b8 = np.concatenate([byte(f[..., 3:5] * 0.5 + 0.5), byte(f[..., 5:6]), byte(f[..., 6:7])], -1)
    for name, px in (("a", a8), ("b", b8)):
        o_ = oiio.ImageOutput.create(str(out / f"{short}_{name}.png"))
        sp = oiio.ImageSpec(px.shape[1], px.shape[0], 4, "uint8")
        sp.attribute("oiio:UnassociatedAlpha", 1)
        o_.open(str(out / f"{short}_{name}.png"), sp)
        o_.write_image(px.copy())
        o_.close()
    (out / f"{short}.json").write_text(json.dumps({"r": r, "z0": z0, "z1": z1, "yan": SIDES, "en": W, "boy": H}), encoding="utf-8")
    print("AGAC", short, f"r {r:.2f} z {z0:.2f} {z1:.2f} örtü {alpha.mean():.3f} renk", mean[:3].round(3), "gök", mean[6].round(3), f"{time.time() - t0:.0f} s", flush=True)
    path.unlink()


for k in kinds:
    picture(*k.split("="))
