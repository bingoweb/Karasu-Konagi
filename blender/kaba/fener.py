"""The oil lantern of those who carry the dead (Poly Haven, Lantern_01), burning: on the last grave's spade, among the little graves, on the first stone of
the chapel path, on the trunk that holds the car, on the road ahead of the visitor, and in his own hand; and the candles that burn down in two windows. One flame
is one lamp, as strong as such a flame really is, and it is always seen where it burns."""
import math

import bpy
import numpy as np
from kaba import otur
from mathutils import Matrix, Vector
from sahne.ayakkabilar import Nodes

RENK = (1.0, 0.62, 0.30)  # what such a flame's light looks like


def material(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    return m, Nodes(m.node_tree)


def burning(col, name, where, size=1.0):
    """A flame: blue at the wick, white in the belly, orange where it ends."""
    for data in (bpy.data.objects, bpy.data.meshes):
        if name in data:
            data.remove(data[name])
    m, n = material("MEZAR_alev")
    ramp = n.add("ValToRGB", Fac=n.attribute("boy"))
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.0, (0.10, 0.12, 0.30, 1)
    el[1].position, el[1].color = 1.0, (1.0, 0.22, 0.03, 1)
    for at, rgb in ((0.18, (1.0, 0.45, 0.12, 1)), (0.45, (1.0, 0.62, 0.26, 1))):
        el.new(at).color = rgb
    n.put(n.add("OutputMaterial").inputs[0], n.add("Emission", Color=ramp.outputs[0], Strength=16.0).outputs[0])
    up = np.linspace(0, 1, 18)  # broad over the flat wick, thin from the side, and drawn out to a point
    wide = np.interp(up, (0, 0.06, 0.15, 0.28, 0.45, 0.62, 0.80, 0.93, 1), (0.0, 0.0048, 0.0066, 0.0072, 0.0062, 0.0044, 0.0022, 0.0008, 0.0))
    wide = np.convolve(np.pad(wide, 1, "edge"), (0.25, 0.5, 0.25), "valid")
    me = bpy.data.meshes.new(name)
    me.from_pydata([(1.15 * w * math.cos(a) + 0.0022 * t ** 2, 0.65 * w * math.sin(a), 0.035 * t) for w, t in zip(wide, up, strict=True) for a in np.linspace(0, 6.2832, 16, endpoint=False)],
                   [], [(16 * i + k, 16 * i + (k + 1) % 16, 16 * i + 16 + (k + 1) % 16, 16 * i + 16 + k) for i in range(len(up) - 1) for k in range(16)])
    me.attributes.new("boy", "FLOAT", "POINT").data.foreach_set("value", np.repeat(up, 16).astype(np.float32))
    me.shade_smooth()
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    ob.matrix_world = where @ Matrix.Scale(size, 4)
    ob.visible_shadow = False
    col.objects.link(ob)
    return ob


def sooty_glass():
    """The scanned glass came with a solid skin, and the flame was never seen behind it. Clear, black with soot towards the
    chimney, shining only where it turns away, and glowing a little of what burns inside."""
    m, n = material("fener_cami")
    at = n.add("TexCoord").outputs["Object"]
    high = n.calc("ADD", n.calc("MULTIPLY", n.add("TexNoise", Vector=at, Scale=60.0).outputs[0], 0.030), n.add("SeparateXYZ", Vector=at).outputs[2])  # the smoke reaches down unevenly
    soot = n.add("MapRange", Value=high, From_Min=0.112, From_Max=0.146, To_Min=0.90, To_Max=0.12).outputs[0]
    tint = n.add("CombineColor", Red=soot, Green=n.calc("MULTIPLY", soot, 0.93), Blue=n.calc("MULTIPLY", soot, 0.80)).outputs[0]
    mix, both = n.add("MixShader", Fac=n.add("Fresnel", IOR=1.35).outputs[0]), n.add("AddShader")
    n.put(mix.inputs[1], n.add("BsdfTransparent", Color=tint).outputs[0])
    n.put(mix.inputs[2], n.add("BsdfAnisotropic", Roughness=0.12).outputs[0])
    n.put(both.inputs[0], mix.outputs[0])
    n.put(both.inputs[1], n.add("Emission", Color=(1.0, 0.42, 0.10), Strength=0.10).outputs[0])
    n.put(n.add("OutputMaterial").inputs[0], both.outputs[0])
    m.surface_render_method = "BLENDED"
    return m


def light_only(lamp, objects, state, what="receiver"):
    """What a lamp falls on, or as "blocker" what throws a shadow in its light: INCLUDE, these alone; EXCLUDE, all but these."""
    name = lamp.name if what == "receiver" else f"{lamp.name}_golge"
    of = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    for o in list(of.objects):
        of.objects.unlink(o)
    for k, o in enumerate(objects):
        of.objects.link(o)
        of.collection_objects[k].light_linking.link_state = state
    setattr(lamp.light_linking, f"{what}_collection", of)


def lantern(col, name, place, does, scans, own):
    """scans: its two meshes, brass and glass. The light it throws comes from the caller and spares the
    lantern, which it would burn out white from a hand's breadth; a faint one of its own (`own` watts) shows the sooty glass and the brass."""
    itself = []
    for me in scans:
        glass = any("glass" in m.name for m in me.materials)
        ob = bpy.data.objects.new(f"{name}_fener_" + ("cam" if glass else "govde"), me.copy() if glass else me)
        if glass:
            ob.data.pop("kiyi_tarama", None)  # it is the scan no longer (kiyi.scanned), or the next lantern gets two
            ob.data.materials.clear()
            ob.data.materials.append(sooty_glass())
        ob.matrix_world, ob.visible_shadow = place, False  # the lamp sits inside it
        ob["hareket"] = does
        col.objects.link(ob)
        itself.append(ob)
    itself.append(burning(col, f"{name}_alev", place @ Matrix.Translation((0, 0, 0.074)), 1.35))
    lamp = bpy.data.lights.new(f"{name}_fener_cami", "POINT")
    lamp.energy, lamp.color, lamp.shadow_soft_size, lamp.volume_factor = own, (1.0, 0.58, 0.25), 0.01, 0.0
    ob = bpy.data.objects.new(lamp.name, lamp)
    ob.location = place @ Vector((0, 0, 0.10))
    col.objects.link(ob)
    light_only(ob, itself, "INCLUDE")
    light_only(ob, itself, "EXCLUDE", "blocker")
    return itself


def put_out(name):
    """Takes a lantern away again with its lamps: the next of this name would be called something else."""
    for data in (bpy.data.objects, bpy.data.lights):
        for part in ("fener_govde", "fener_cam", "alev", "fener_cami", "isik"):
            old = data.get(f"{name}_{part}")
            if old:
                data.remove(old)


def lit(col, name, place, does, scans, watts, own=3.0):
    """One of their lanterns with the light it throws: its tank keeps the ground under it dark, its two pipes throw their shadows far out."""
    put_out(name)
    itself = lantern(col, name, place, does, scans, own)
    itself[0 if itself[0].name.endswith("govde") else 1].visible_shadow = True
    light = bpy.data.lights.new(f"{name}_isik", "POINT")
    light.energy, light.color, light.shadow_soft_size, light.volume_factor = watts, RENK, 0.010, 0.0
    ob = bpy.data.objects.new(light.name, light)
    ob.location, ob.visible_glossy = place @ Vector((0, 0, 0.098)), False  # still water mirrors its flame, not a ball of light
    col.objects.link(ob)
    light_only(ob, itself, "EXCLUDE")


def candle(col, name, at, wax, does):
    """A candle on a window's sill: a scanned stump (`wax`; mum_yap.py has written into it how deep its cup lies), its wick, its flame, and the light of one candela."""
    stump = bpy.data.objects.new(f"{name}_mumu", wax)
    stump.location, stump["hareket"] = at, does
    col.objects.link(stump)
    cup = Vector(at) + Vector((0, 0, wax["dip"]))
    me = bpy.data.meshes.new(f"{name}_fitili")
    me.from_pydata([cup + Vector((aside + 0.0011 * math.cos(k * math.pi / 3), 0.0011 * math.sin(k * math.pi / 3), up)) for aside, up in ((0, -0.002), (0, 0.006), (0.001, 0.011)) for k in range(6)],
                   [], [(6 * i + k, 6 * i + (k + 1) % 6, 6 * i + 6 + (k + 1) % 6, 6 * i + 6 + k) for i in range(2) for k in range(6)] + [(12, 13, 14, 15, 16, 17)])
    m, n = material("MUM_fitili")
    n.put(n.add("OutputMaterial").inputs[0], n.add("BsdfDiffuse", Color=(0.012, 0.009, 0.007, 1)).outputs[0])
    me.materials.append(m)
    col.objects.link(bpy.data.objects.new(me.name, me))
    burning(col, f"{name}_alevi", Matrix.Translation(cup + Vector((0, 0, 0.007))), 0.95)
    light = bpy.data.lights.new(f"{name}_isik", "POINT")
    light.energy, light.color, light.shadow_soft_size, light.volume_factor = 78.0, (1.0, 0.55, 0.24), 0.008, 0.0
    ob = bpy.data.objects.new(light.name, light)
    ob.location, ob.visible_glossy = cup + Vector((0, 0, 0.022)), False
    col.objects.link(ob)


def brass(scans):
    return next(me for me in scans if not any("glass" in m.name for m in me.materials))


def stands(scans, spot, turns, ground, most=6.0, size=1.0):
    """How it stands where somebody has put it down (ground: otur.Ground), by its own weight: of these turns, in degrees, the one at which it leans least. Gives
    back its place and how far it leans; where it would lean more than `most` degrees, nobody would have put it."""
    body, best = otur.Body(*otur.skin(brass(scans)), 1000.0), None
    body.kg = 1.3  # with its paraffin
    for turn in turns:
        how, at, left, _, _ = body.rest(np.array(Matrix.Rotation(math.radians(turn), 3, "Z")), size, np.array(spot, float), ground)
        tilt = math.degrees(math.acos(min(how[2, 2], 1.0)))
        if left < 0.02 and (best is None or tilt < best[0]):
            best = tilt, how, at
    if best is None or best[0] > most:
        raise SystemExit(f"FENER burada durmuyor: {[round(float(c), 2) for c in spot]} ({best and round(best[0], 1)} derece)")
    tilt, how, at = best
    place = Matrix(how.tolist()).to_4x4()
    place.translation = Vector(at - how @ (size * body.middle))
    return place @ Matrix.Scale(size, 4), tilt
