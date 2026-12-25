"""Lal, the seventh village's most beautiful girl, who lay in the lake on her left cheek (docs/HIKAYE.md, docs/ODALAR.md D7).

The figure is the user's own file, kept as it is: kaynak/models/lal_rig/Lal_Rig.blend, sculpted on Blender Studio's CC0 woman.
It came as grey clay; here it gets real surfaces: a photographed skin (MakeHuman, CC0) laid on it through lal_uv.npz
(varlik/lal_ag_yap.py), pores and lips from macro photographs, flesh from a scan where the lake ate her, a photographed iris.
Her beauty comes first: cold, pale, whole on the side the water did not reach.

    blender -b <kaynak>/models/lal_rig/Lal_Rig.blend --disable-autoexec -P blender/sahne/lal.py -- giydir <out.blend>
    blender -b <out.blend> -P blender/sahne/lal.py -- cek <folder> portre=name [--olcek=100] [--ornek=48] [--motor=eevee|cycles]
"""
import math
import os
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sahne.kursu import _math, _mix, _nodes, _ramp, _tone
from sahne.tarama import MEAT, source

SKINS = Path.home() / "AppData/Roaming/Blender Foundation/Blender/5.3/extensions/.user/user_default/mpfb/data"
PHOTO = SKINS / "skins/young_caucasian_female/young_lightskinned_female_diffuse.png"
IRIS = SKINS / "eyes/materials/brown_eye.png"  # an Anatolian girl: dark eyes (the user)
BODY, EYE, TEETH, FIBRES = "01 | Anatomi", "02 | Sag goz", "07 | Disler", "08 | Acik lifler"
HAIR, BROWS = ("09 | Toplu sac", "10 | Dagilan tutamlar"), "11 | Kas ve kirpik"
LANTERN = (-0.008, -0.33, 1.14)  # the visitor's lantern under her face, in the file (light())
CLOTH = ("03 | Drape", "04 | Kivrim kenarlari", "05 | Capraz sargi", "06 | Kalca drapesi")


def image(path, colour=True):
    im = bpy.data.images.load(str(path), check_existing=True)
    if not colour:
        im.colorspace_settings.name = "Non-Color"
    return im


def edges_of(me):
    e = np.empty(len(me.edges) * 2, np.int32)
    me.edges.foreach_get("vertices", e)
    return e.reshape(-1, 2)


def eased(x, e, rounds):
    """x spread over the mesh, so many steps."""
    n = len(x)
    count = np.maximum(np.bincount(e.ravel(), minlength=n), 1)
    x = x.reshape(n, -1).astype(np.float64)
    for _ in range(rounds):
        x = np.stack([(np.bincount(e[:, 0], x[e[:, 1], k], n) + np.bincount(e[:, 1], x[e[:, 0], k], n)) / count * 0.5 + x[:, k] * 0.5 for k in range(x.shape[1])], 1)
    return x


def eaten(me):
    """Where the sculptor broke the surface: 0 whole skin, 1 eaten. The flesh is rough over millimetres, skin is not."""
    e, n = edges_of(me), np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("normal", n)
    n = n.reshape(-1, 3)
    flat = eased(n, e, 14)
    rough = 1 - np.einsum("ij,ij->i", flat, flat) ** 0.5
    here = eased(np.clip((rough - 0.030) / 0.09, 0, 1), e, 10)[:, 0]
    much = eased(here, e, 260)[:, 0]  # a lone flake is not a wound: as a dark dot it was a mole
    return rough, here * np.clip((much - 0.10) / 0.16, 0, 1), e


def skin_material():
    mat = bpy.data.materials.new("LAL_ten")
    nt, make = _nodes(mat)
    uv = make("UVMap", uv_map="ten").outputs["UV"]
    lib = source() / "materials" / "human_materials_1"

    def laid(k):
        return make("VectorMath", {0: uv, 1: (k, k, k)}, operation="MULTIPLY").outputs[0]

    def fac(name):
        return make("Attribute", attribute_name=name).outputs["Fac"]

    photo = make("TexImage", {"Vector": uv}, image=image(PHOTO), interpolation="Cubic").outputs["Color"]
    lips = fac("dudak")
    photo = _mix(make, fac("leke"), photo, make("Attribute", attribute_name="dolgu").outputs["Color"])
    # an Anatolian girl's wheat-coloured skin, the blood gone out of it, greyer than it looks by day: the lantern gives it
    # its warmth back, and at half its own colour she was alive and well; the lips a deep, dull rose
    pale = _tone(make, make("HueSaturation", {"Saturation": 0.26, "Value": 0.92, "Color": photo}).outputs["Color"], (0.66, 0.72, 0.74))  # wheat, a little olive; lighter, the lantern bleached her to a doll
    # dusky mauve-rose gone cold: under the lantern's warmth the livelier one read as a living girl's peach
    rose = _tone(make, make("HueSaturation", {"Saturation": 0.32, "Value": 0.56, "Color": photo}).outputs["Color"], (0.50, 0.38, 0.52))  # a deep
    # rose with the blue of cold in it: paler than her skin and lilac, they had only been dead, and no longer hers
    skin = _mix(make, lips, pale, rose)
    skin = _mix(make, _math(make, "MULTIPLY", fac("cukur"), 0.45), skin, _tone(make, skin, (0.72, 0.60, 0.58)))
    skin = _mix(make, _math(make, "MULTIPLY", fac("kas"), 0.50), skin, _tone(make, skin, (0.40, 0.33, 0.29)))
    skin = _mix(make, _math(make, "MULTIPLY", fac("sacli"), 0.88), skin, (0.010, 0.008, 0.007, 1))  # roots under the hair
    # the half that lay towards the water: the blood has left it, the cold has come in
    lake = fac("su")
    # ivory gone grey-olive: under the fog's blue a greyer one read as ash; in the lantern's shadow a darker one did not
    # show at all; lit by the lantern a warm, brighter one read only as the lit side of her face, and one a little olive
    # was lost in the lantern's orange
    cold = _tone(make, make("HueSaturation", {"Saturation": 0.28, "Value": 1.12, "Color": skin}).outputs["Color"], (0.90, 0.95, 0.90))
    skin = _mix(make, _math(make, "MULTIPLY", lake, 0.85), skin, cold)
    skin = _mix(make, _math(make, "MULTIPLY", lake, _math(make, "MULTIPLY", lips, 0.30)), skin, _tone(make, skin, (0.90, 0.85, 0.86)))
    # the parting of the lips is shadow, not a pale line
    skin = _mix(make, _math(make, "MULTIPLY", lips, _math(make, "MULTIPLY", _ramp(make, fac("derin"), 0.25, 0.80), 0.85)), skin, (0.045, 0.020, 0.018, 1))
    # the inner corner of each eye: the pink, wet caruncle
    eye_marks = make("Attribute", attribute_name="gozizi")
    marks = make("SeparateColor", {"Color": eye_marks.outputs["Color"]}).outputs
    # the dead under the eyes: a cool grey-violet hollow
    skin = _mix(make, _math(make, "MULTIPLY", eye_marks.outputs["Alpha"], 0.50), skin, _tone(make, skin, (0.72, 0.67, 0.80)))
    pink = marks["Red"]
    skin = _mix(make, _math(make, "MULTIPLY", pink, 0.85), skin, (0.60, 0.30, 0.29, 1))
    # kohl: along both lids and smudged under them; down her cheeks the runs the water drew (traced on her face: runs())
    blot = make("TexNoise", {"Vector": make("Attribute", attribute_name="yer").outputs["Vector"], "Scale": 180.0, "Detail": 2.0}).outputs["Fac"]
    track = make("SeparateXYZ", {"Vector": make("Attribute", attribute_name="iz").outputs["Vector"]}).outputs
    rag = make("TexNoise", {"Vector": make("Attribute", attribute_name="yer").outputs["Vector"], "Scale": 420.0, "Detail": 3.0}).outputs["Fac"]
    off = _math(make, "ABSOLUTE", _math(make, "ADD", track["X"], _math(make, "MULTIPLY_ADD", rag, 1.9, -0.95)))  # in half widths, its edge ragged
    ran = _math(make, "MULTIPLY", _math(make, "SUBTRACT", 1.0, _ramp(make, off, 0.25, 1.35)), _math(make, "MULTIPLY", track["Y"], _math(make, "MULTIPLY_ADD", blot, 1.1, 0.35)))
    ran = _math(make, "MAXIMUM", ran, marks["Blue"])  # and the grey wash round it
    soot = _math(make, "MAXIMUM", _math(make, "MULTIPLY", marks["Green"], _math(make, "MULTIPLY_ADD", blot, 0.6, 0.58)), ran)  # the smudge in blots
    skin = _mix(make, soot, skin, (0.011, 0.012, 0.016, 1))  # blue-black, as kohl is
    # no living warmth evens her out: the blood has settled in faint cool blotches, over a paler ground
    blotch = make("TexNoise", {"Vector": make("Attribute", attribute_name="yer").outputs["Vector"], "Scale": 34.0, "Detail": 5.0, "Roughness": 0.62, "Distortion": 0.8}).outputs["Fac"]
    skin = _mix(make, _math(make, "MULTIPLY", _ramp(make, blotch, 0.46, 0.66), _math(make, "MULTIPLY_ADD", lips, -0.42, 0.42)), skin, _tone(make, skin, (0.80, 0.70, 0.76)))
    # henna, darker where it lay thickest and worn at its edge
    dyed = _ramp(make, _math(make, "MULTIPLY_ADD", blot, 0.7, _math(make, "SUBTRACT", fac("kina"), 0.85)), -0.05, 0.25)
    skin = _mix(make, _math(make, "MULTIPLY", dyed, 0.90), skin, _tone(make, skin, (0.40, 0.125, 0.065)))
    # pores: what a macro photograph has over its own soft colour
    # laid by their place on her and not by the photograph's own map: along her jaw that is stretched threefold, and they
    # were drawn out into dark strokes there
    spot = make("VectorMath", {0: make("Attribute", attribute_name="yer").outputs["Vector"], 1: (9.0, 9.0, 9.0)}, operation="MULTIPLY").outputs[0]
    fine = make("TexImage", {"Vector": spot}, image=image(lib / "ten_ince.png", False), interpolation="Cubic", projection="BOX", projection_blend=0.35).outputs["Color"]
    lipfine = make("TexImage", {"Vector": laid(20.0)}, image=image(lib / "dudak_ince.png", False), interpolation="Cubic").outputs["Color"]
    grain = make("RGBToBW", {"Color": _mix(make, lips, fine, lipfine)}).outputs["Val"]
    much = _mix(make, lips, _math(make, "MULTIPLY_ADD", grain, 0.9, 0.55), _math(make, "MULTIPLY_ADD", grain, 2.2, -0.10))
    skin = make("VectorMath", {0: skin, "Scale": much}, operation="SCALE").outputs[0]
    # the lake's work: bruised skin round the edge, then flesh
    eat = fac("curuk")
    place = make("Attribute", attribute_name="yer").outputs["Vector"]
    near = make("VectorMath", {0: place, 1: (7.0, 7.0, 7.0)}, operation="MULTIPLY").outputs[0]
    folder = source() / "materials" / MEAT
    meat, meat_rough = (make("TexImage", {"Vector": near}, image=image(next(folder.glob(f"*_{k}.jpg")), k == "BaseColor"), projection="BOX", projection_blend=0.35).outputs["Color"] for k in ("BaseColor", "Roughness"))
    bruise = _ramp(make, eat, 0.02, 0.30)
    skin = _mix(make, _math(make, "MULTIPLY", bruise, 0.85), skin, _tone(make, skin, (0.46, 0.30, 0.36)))
    flesh = _tone(make, meat, (0.34, 0.17, 0.15))
    deep = _ramp(make, fac("derin"), 0.0, 1.0)
    flesh = _mix(make, deep, flesh, _tone(make, flesh, (0.18, 0.12, 0.12)))
    open_ = _ramp(make, eat, 0.24, 0.46)
    colour = _mix(make, open_, skin, flesh)
    # she came out of the water a moment ago: it stands on her only where it runs, in the paths and drops of a real
    # leak (ambientCG Leaking012A, CC0: its height map, at another scale than the kohl's), raised a little
    runs = make("TexImage", {"Vector": make("VectorMath", {0: make("VectorMath", {0: place, 1: (0.37, 0.11, 0.53)}, operation="ADD").outputs[0], 1: (4.2, 4.2, 2.4)}, operation="MULTIPLY").outputs[0]},
                image=image(source() / "materials/leaking_012a/Leaking012A_2K-JPG_Displacement.jpg", False), projection="BOX", projection_blend=0.2).outputs["Color"]
    height = make("RGBToBW", {"Color": runs}).outputs["Val"]
    wet = _ramp(make, height, 0.003, 0.020)
    patchy = make("TexNoise", {"Vector": make("VectorMath", {0: place, 1: (260.0, 260.0, 260.0)}, operation="MULTIPLY").outputs[0], "Detail": 3.0}).outputs["Fac"]
    # the water lies in sheets with dry skin between them, not as one thin gloss over all of her (that read as oil; over
    # half of her, still as cling film): about a third of her skin
    sheets = make("TexNoise", {"Vector": make("VectorMath", {0: place, 1: (70.0, 70.0, 45.0)}, operation="MULTIPLY").outputs[0], "Detail": 4.0, "Distortion": 0.6}).outputs["Fac"]
    sheet = _ramp(make, sheets, 0.53, 0.59)
    rough = _mix(make, lips, _math(make, "MULTIPLY_ADD", patchy, 0.10, 0.37), _math(make, "MULTIPLY_ADD", grain, 0.25, 0.30))
    rough = _mix(make, open_, rough, _tone(make, meat_rough, (0.75, 0.75, 0.75)))
    pores = make("TexImage", {"Vector": laid(8.2)}, image=image(lib / "ten_normal.png", False), interpolation="Cubic").outputs["Color"]
    # the lantern grazes her forehead from below: at 0.45 its pores stood out a millimetre wide, as stucco. This is the
    # broad unevenness; the pores themselves are the photograph's own dark points, sunk in (bump, below)
    bent = make("NormalMap", {"Color": pores, "Strength": 0.22}, uv_map="ten").outputs["Normal"]
    # the water lying on her fills the pores: its own face is smoother than the skin under it (on the pores it read as stucco)
    film = make("NormalMap", {"Color": pores, "Strength": 0.15}, uv_map="ten").outputs["Normal"]
    lipbent = make("NormalMap", {"Color": make("TexImage", {"Vector": laid(20.0)}, image=image(lib / "dudak_normal.png", False), interpolation="Cubic").outputs["Color"], "Strength": 0.95}, uv_map="ten").outputs["Normal"]
    normal = make("VectorMath", {0: _mix(make, lips, bent, lipbent)}, operation="NORMALIZE").outputs[0]
    normal = make("Bump", {"Height": make("RGBToBW", {"Color": fine}).outputs["Val"], "Strength": _math(make, "MULTIPLY", _math(make, "SUBTRACT", 1.0, lips), 0.55), "Distance": 0.0005, "Normal": normal}).outputs["Normal"]
    normal = make("Bump", {"Height": height, "Strength": 0.12, "Distance": 0.0006, "Normal": normal}).outputs["Normal"]
    bsdf = make("BsdfPrincipled", {
        "Base Color": colour, "Roughness": rough, "Normal": normal, "Specular IOR Level": 0.38,
        # the blood has gone out of her: light carries less far under her skin and no longer comes back red (a living
        # girl's 3 mm glowed rust in every shadow and made her wax)
        "Subsurface Weight": _mix(make, open_, _math(make, "MULTIPLY_ADD", lake, -0.10, 0.42), (0.15, 0.15, 0.15, 1)), "Subsurface Radius": (1.0, 0.62, 0.52), "Subsurface Scale": 0.0021,
        "Coat Weight": _math(make, "MAXIMUM", _math(make, "MAXIMUM", _math(make, "MAXIMUM", _math(make, "MULTIPLY_ADD", sheet, 0.65, 0.20), _math(make, "MULTIPLY", wet, 0.45)), _math(make, "MULTIPLY", ran, 0.08)), _math(make, "MULTIPLY", lips, 0.16)),
        "Coat Roughness": _math(make, "MULTIPLY_ADD", patchy, 0.14, 0.08), "Coat IOR": 1.33, "Coat Normal": film})
    nt.links.new(bsdf.outputs["BSDF"], make("OutputMaterial").inputs["Surface"])
    return mat


def eye_material(middle, gaze, radius, milk=0.0):
    """The photographed eye, looked at along its own axis (bakis: the direction from its middle, at rest).
    milk: the film a drowned eye takes on; the iris still shows through it."""
    mat = bpy.data.materials.new("LAL_goz_sut" if milk else "LAL_goz")
    nt, make = _nodes(mat)
    uv = make("UVMap", uv_map="goz").outputs["UV"]
    photo = make("TexImage", {"Vector": uv}, image=image(IRIS), interpolation="Cubic", extension="EXTEND").outputs["Color"]
    far = make("Attribute", attribute_name="acik").outputs["Fac"]  # 0 at the pupil, 1 at the iris's edge
    # the limbal ring, half a millimetre at the iris's edge (from three quarters of the way out, with the wide pupil, the
    # iris read as a target: black, a red-brown band, black)
    ring = _math(make, "MULTIPLY", _ramp(make, far, 0.86, 0.98), _ramp(make, far, 1.10, 1.01))
    # a dark Anatolian brown (at 0.85, under a lantern held out before her, it read hazel; under one held below her face,
    # at 0.62-0.74, a black hole in which the wide pupil was lost; half drained of its colour, at 1.15, it was grey from
    # where the visitor stands)
    iris = _tone(make, make("HueSaturation", {"Saturation": 0.60, "Value": 0.80, "Color": photo}).outputs["Color"], (0.90, 0.85, 0.45))
    # its fibres, which run out from the pupil, and the crypts between them: at this size the photograph is one soft
    # ring, and lit it read as a doll's painted eye. Noise laid round the pupil (on a circle, so it has no seam) and
    # stretched along the radius
    round_ = make("SeparateXYZ", {"Vector": make("VectorMath", {0: make("VectorMath", {0: uv, 1: (300.4 / 1024, 1 - 718.5 / 1024, 0.0)}, operation="SUBTRACT").outputs[0]}, operation="NORMALIZE").outputs[0]}).outputs
    laid_ = make("CombineXYZ", {"X": _math(make, "MULTIPLY", round_["X"], 9.0), "Y": _math(make, "MULTIPLY", round_["Y"], 9.0), "Z": _math(make, "MULTIPLY", far, 0.9)}).outputs["Vector"]
    fibre = make("TexNoise", {"Vector": laid_, "Scale": 1.0, "Detail": 8.0, "Roughness": 0.62}).outputs["Fac"]
    iris = make("VectorMath", {0: iris, "Scale": _math(make, "MULTIPLY_ADD", fibre, 1.1, 0.45)}, operation="SCALE").outputs[0]
    white = _tone(make, photo, (1.08, 1.02, 0.97))  # a living white, warm: darker, it read as a doll's brown glass
    white = _mix(make, _math(make, "MULTIPLY", _ramp(make, far, 1.5, 2.5), 0.55), white, _tone(make, white, (0.92, 0.66, 0.62)))  # pinker towards the corners
    # the drowned: the fine red points of burst vessels in the white (petechiae), few and small
    spots = make("TexVoronoi", {"Vector": make("VectorMath", {0: uv, 1: (70.0, 70.0, 70.0)}, operation="MULTIPLY").outputs[0], "Randomness": 1.0}).outputs
    dot = _math(make, "MULTIPLY", _math(make, "MULTIPLY", _ramp(make, spots["Distance"], 0.09, 0.04), _ramp(make, spots["Color"], 0.72, 0.80)), _ramp(make, far, 1.2, 1.5))
    white = _mix(make, _math(make, "MULTIPLY", dot, 0.75), white, (0.42, 0.04, 0.035, 1))
    colour = _mix(make, _ramp(make, far, 0.96, 1.08), iris, white)
    colour = _mix(make, _math(make, "MULTIPLY", ring, 0.70), colour, (0.010, 0.014, 0.018, 1))
    # dead and in the dark, her pupils stand wide and do not move: some 7.5 mm of the iris's 12 (the photograph's, 4 mm,
    # is a living eye's in daylight; at 6 they read as a living eye's in a dim room, at 7 still alive)
    colour = _mix(make, _ramp(make, far, 0.68, 0.64), colour, (0.006, 0.006, 0.007, 1))
    if milk:
        film = _math(make, "MULTIPLY", _ramp(make, far, 0.28, 0.50), _ramp(make, far, 1.15, 0.90))  # the pupil stays dark
        colour = _mix(make, _math(make, "MULTIPLY", film, milk), colour, (0.20, 0.215, 0.23, 1))
    under = make("AmbientOcclusion", {"Distance": 0.005}, samples=16).outputs["AO"]  # the lid and its lashes shade it
    colour = _mix(make, _ramp(make, under, 0.95, 0.35), colour, _tone(make, colour, (0.42, 0.36, 0.35)))
    # the iris is a hollow behind the cornea: light from below falls through the cornea onto its upper half, as in a real
    # eye (painted on the ball, it took the light on the side the light came from, its upper half black and the pupil
    # lost in it). So its normal leans in towards the pupil, further than a flat iris's would, along the "goz" UV laid
    # round the pupil, which turns with the eye; the cornea's gloss (the coat) keeps the ball's own normal
    way = make("VectorMath", {0: make("VectorMath", {0: uv, 1: (300.4 / 1024, 1 - 718.5 / 1024, 0.0)}, operation="SUBTRACT").outputs[0]}, operation="NORMALIZE").outputs[0]
    xy = make("SeparateXYZ", {"Vector": way}).outputs
    tilt = _math(make, "MULTIPLY", _math(make, "MULTIPLY", far, 1.6 * math.radians(26.5)), _ramp(make, far, 1.05, 0.95))
    lean = _math(make, "MULTIPLY", _math(make, "SINE", tilt), -0.5)
    hollow = make("CombineXYZ", {"X": _math(make, "MULTIPLY_ADD", lean, xy["X"], 0.5), "Y": _math(make, "MULTIPLY_ADD", lean, xy["Y"], 0.5),
                                 "Z": _math(make, "MULTIPLY_ADD", _math(make, "COSINE", tilt), 0.5, 0.5)}).outputs["Vector"]
    hollow = make("NormalMap", {"Color": hollow, "Strength": 1.0}, space="TANGENT", uv_map="goz").outputs["Normal"]
    # the gloss is the cornea's alone, sharp: with the ball's own under it, the lantern lay over the pupil as a grey haze
    bsdf = make("BsdfPrincipled", {"Base Color": colour, "Roughness": 0.30, "Specular IOR Level": 0.0, "Subsurface Weight": 0.25, "Subsurface Radius": (1.0, 0.6, 0.5), "Subsurface Scale": 0.002,
                                   "Normal": hollow, "Coat Weight": 1.0, "Coat Roughness": 0.015 + milk * 0.10, "Coat IOR": 1.376})
    nt.links.new(bsdf.outputs["BSDF"], make("OutputMaterial").inputs["Surface"])
    return mat


def water():
    mat = bpy.data.materials.new("LAL_su")
    nt, make = _nodes(mat)
    bsdf = make("BsdfPrincipled", {"Base Color": (1, 1, 1, 1), "Roughness": 0.03, "IOR": 1.33, "Transmission Weight": 1.0})
    nt.links.new(bsdf.outputs["BSDF"], make("OutputMaterial").inputs["Surface"])
    mat.surface_render_method = "DITHERED"
    mat.use_raytrace_refraction = True
    return mat


def plain(name, colour, rough, coat=0.0, sss=0.0):
    mat = bpy.data.materials.new(name)
    nt, make = _nodes(mat)
    bsdf = make("BsdfPrincipled", {"Base Color": (*colour, 1), "Roughness": rough, "Coat Weight": coat, "Coat Roughness": 0.12, "Subsurface Weight": sss, "Subsurface Scale": 0.002})
    nt.links.new(bsdf.outputs["BSDF"], make("OutputMaterial").inputs["Surface"])
    return mat


def hair_material():
    """Black, wet hair. The body of it is shaded as hair (Principled Hair; EEVEE reads only its colour); over it lies the
    water: a clear, slightly rough gloss that the lantern draws along the locks in streaks. The tone of each strand varies
    its colour and its gloss a little. Under water's film a hair throws back far less than a dry one (as for a dry one, the
    ends on her breast shone grey as straw beside the lantern)."""
    mat = bpy.data.materials.new("LAL_kil")
    nt, make = _nodes(mat)
    tone = make("Attribute", attribute_name="ton").outputs["Fac"]
    color = _mix(make, tone, (0.0034, 0.0027, 0.0024, 1), (0.0075, 0.0056, 0.0046, 1))
    hair = make("BsdfHairPrincipled", {"Color": color, "Roughness": _math(make, "MULTIPLY_ADD", tone, 0.08, 0.12), "Radial Roughness": 0.30, "Coat": 0.0, "IOR": 1.27},
                parametrization="COLOR")
    wet = make("BsdfPrincipled", {"Base Color": color, "Roughness": _math(make, "MULTIPLY_ADD", tone, 0.06, 0.09), "Specular IOR Level": 0.30, "IOR": 1.40})
    both = make("MixShader", {"Fac": 0.20})
    nt.links.new(hair.outputs["BSDF"], both.inputs[1])
    nt.links.new(wet.outputs["BSDF"], both.inputs[2])
    nt.links.new(both.outputs["Shader"], make("OutputMaterial").inputs["Surface"])
    return mat


def fine_hair_material(name="LAL_kil_ince", dark=(0.0016, 0.0013, 0.0012, 1), light=(0.0060, 0.0042, 0.0032, 1), rough=0.50):
    """Brows and lashes: finer than the hair of the head, and without its shine."""
    mat = bpy.data.materials.new(name)
    nt, make = _nodes(mat)
    colour = _mix(make, make("Attribute", attribute_name="ton").outputs["Fac"], dark, light)
    bsdf = make("BsdfPrincipled", {"Base Color": colour, "Roughness": rough, "Specular IOR Level": 0.22, "IOR": 1.55})
    nt.links.new(bsdf.outputs["BSDF"], make("OutputMaterial").inputs["Surface"])
    return mat


def strands(name, paths, thick, mat, bone, tone=None):
    """Hairs as hairs: paths (k, n, 3) in the figure's rest pose, thick (k, n) radii in metres; they ride on a bone."""
    paths, thick = np.asarray(paths, np.float32), np.asarray(thick, np.float32)
    data = bpy.data.hair_curves.new(name)
    data.add_curves([paths.shape[1]] * len(paths))
    data.points.foreach_set("position", paths.ravel())
    data.points.foreach_set("radius", thick.ravel())
    data.attributes.new("ton", "FLOAT", "CURVE").data.foreach_set("value", np.asarray(tone if tone is not None else np.zeros(len(paths)), np.float32))
    data.materials.append(mat)
    ob = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(ob)
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    b = rig.data.bones[bone]
    ob.parent, ob.parent_type, ob.parent_bone = rig, "BONE", bone
    ob.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted() @ rig.matrix_world.inverted()
    return ob


def islands(me):
    e, lab = edges_of(me), np.arange(len(me.vertices))
    while True:
        m, new = np.minimum(lab[e[:, 0]], lab[e[:, 1]]), lab.copy()
        np.minimum.at(new, e[:, 0], m)
        np.minimum.at(new, e[:, 1], m)
        new = new[new]
        if (new == lab).all():
            return lab
        lab = new


def tubes(ob, per_ring=None):
    """The sculptor's strands are tubes: their middle lines, one array of points each, and how thick they are."""
    me, out = ob.data, []
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co, e, lab = co.reshape(-1, 3), edges_of(me), islands(me)
    for k in np.unique(lab):
        q = co[lab == k]
        if len(q) > 2000:
            continue  # the cap under the hair
        step = per_ring
        if step is None:  # along a tube the next vertex lies one ring further on
            first = np.flatnonzero(lab == k)[0]
            mine = e[lab[e[:, 0]] == k] - first
            gaps = np.abs(mine[:, 0] - mine[:, 1])
            step = int(np.bincount(gaps[gaps > 2]).argmax())
        if len(q) % step == 0:
            ring = q.reshape(-1, step, 3)
            mid = ring.mean(1)
            out.append((mid, np.linalg.norm(ring - mid[:, None], axis=2).mean(1)))
    return out


def along(path, s):
    """Points at the shares s (0 to 1) of a path's length."""
    step = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    return np.stack([np.interp(np.asarray(s) * step[-1], step, path[:, k]) for k in range(3)], -1)


def face_tree(me, co):
    """The skin round her face, to set hairs on."""
    me.calc_loop_triangles()
    tri = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", tri)
    tri = tri.reshape(-1, 3)
    used, index = np.unique(tri[(np.linalg.norm(co - (0, -0.10, 1.53), axis=1) < 0.14)[tri].all(1)], return_inverse=True)
    return BVHTree.FromPolygons(co[used].tolist(), index.reshape(-1, 3).tolist())


def brow_line():
    """The middle of the nine long cords the sculptor laid for the brow, nose to temple, as one clean curve."""
    allp = np.concatenate([c for c, _ in tubes(bpy.data.objects[BROWS], 1) if len(c) >= 190])
    # longer at both ends than he laid it: short, it set her eyes wide apart
    x = np.linspace(allp[:, 0].max() + 0.0035, allp[:, 0].min() - 0.0045, 40)
    return np.stack([x, np.polyval(np.polyfit(allp[:, 0], allp[:, 1], 3), x), np.polyval(np.polyfit(allp[:, 0], allp[:, 2], 3), x)], 1)


def shade_of_brow(co, line):
    out = np.zeros(len(co), np.float32)
    near = np.flatnonzero((np.abs(co - line.mean(0)) < (0.032, 0.03, 0.016)).all(1))
    s = np.interp(-co[near, 0], -line[:, 0], np.linspace(0, 1, len(line)))
    off = np.abs(co[near, 2] - np.interp(-co[near, 0], -line[:, 0], line[:, 2])) / (np.interp(s, *BROW_HIGH) * 0.62)
    ends = np.clip((line[0, 0] + 0.001 - co[near, 0]) / 0.006, 0, 1) * np.clip((co[near, 0] - line[-1, 0] + 0.002) / 0.005, 0, 1)
    out[near] = np.exp(-off ** 2 * 1.4) * ends
    return out


BROW_HIGH = ((0, 0.10, 0.45, 0.75, 1), (0.0066, 0.0090, 0.0086, 0.0060, 0.0020))


def brow(tree, mat, rng):
    """One brow: four hundred short hairs. At the nose they stand, along the arch they lie outwards, the lower ones
    climbing and the upper ones coming down to meet them; at both ends they thin out."""
    line = brow_line()
    paths, thick, tone = [], [], []
    while len(paths) < 1150:
        s, u = rng.random(), rng.normal(0, 0.52)  # u: -1 the lower edge, 1 the upper; past them a few single ones
        # (gathered up at the edges, they drew each brow a hard outline)
        if abs(u) > 1.25 or rng.random() > np.interp(s, (0, 0.10, 0.25, 0.8, 1), (0.07, 0.40, 1, 0.95, 0.50)) * (0.6 if abs(u) > 0.55 else 1) * (np.interp(s, *BROW_HIGH) / 0.0090) ** 0.9:
            continue  # single hairs at its head and along its edges: dense to them, it read as drawn on; and as many to
            # the millimetre in its narrow tail as elsewhere, where they had run together to a stroke of ink
        high = np.interp(s, *BROW_HIGH)
        here, out = along(line, [s])[0], along(line, [min(1, s + 0.08)])[0] - along(line, [max(0, s - 0.08)])[0]
        near, n, _, _ = tree.find_nearest(Vector(here + np.array((0, 0, u * high / 2))))
        q, n = np.array(near), np.array(n)
        out -= n * (out @ n)
        out /= np.linalg.norm(out)
        up = np.cross(n, out)
        up *= np.sign(up[2])
        rise = np.interp(s, (0, 0.10, 0.28, 0.55, 1), (52, 42, 27, 14, 5)) - u * np.interp(s, (0, 0.25, 1), (3, 15, 12)) + rng.normal(0, 9)
        long = np.interp(s, (0, 0.2, 0.65, 1), (0.0054, 0.0076, 0.0082, 0.0052)) * rng.uniform(0.7, 1.12)
        pts, high_at = [], rng.uniform(0.00010, 0.00032)
        for k in range(8):
            a = math.radians(rise * (1 - 0.45 * k / 7))  # a hair bends over towards the temple
            near, m, _, _ = tree.find_nearest(Vector(q))
            near, m = np.array(near), np.array(m)
            pts.append(near + m * (high_at * math.sin(math.pi * (0.15 + 0.75 * k / 7)) if k else -0.00015))
            way = out * math.cos(a) + up * math.sin(a)
            q = near + (way - m * (way @ m)) * long / 7
        paths.append(pts)
        thick.append(rng.uniform(0.000030, 0.000046) * (1 - np.linspace(0, 1, 8) ** 2 * 0.80))
        tone.append(rng.random())
    strands("LAL_kas", paths, thick, mat, "brow.R", tone)


def lashes(tree, ball, size, mat, rng):
    """The lashes of her one eye: in three rows along the edge of the lid, short at the nose, longest past the middle,
    curling up; wet, so they hang together in points."""
    def edge(angle):  # the first skin met going out from the pupil
        d = np.array((math.cos(angle), 0, math.sin(angle)))
        for far in np.arange(0.003, 0.021, 0.00015):
            hit = tree.ray_cast(Vector(ball + d * far + np.array((0, -0.05, 0))), Vector((0, 1, 0)), 0.06)[0]
            if hit is not None and hit.y < ball[1] - math.sqrt(max(size ** 2 - far ** 2, 0)) + 0.0006:
                return np.array(hit)

    rim = {a: q for a in range(0, 360, 3) if (q := edge(math.radians(a))) is not None}
    inner, outer = max(rim, key=lambda a: rim[a][0]), min(rim, key=lambda a: rim[a][0])

    def lid(first, last):
        return np.array([rim[a] for a in ((first + x) % 360 for x in range(0, (last - first) % 360 + 1, 3)) if a in rim])

    for line, count, reach, top in ((lid(inner, outer), 260, (0.0064, 0.0096), True), (lid(outer, inner)[::-1], 70, (0.0026, 0.0044), False)):
        paths, thick = [], []
        line = np.array([line[max(0, k - 2):k + 3].mean(0) for k in range(len(line))])
        s = np.clip(np.linspace(0.10 if top else 0.22, 0.99, count) + rng.normal(0, 0.006, count), 0, 1)
        knots = np.sort(rng.uniform(0.06, 1, 44 if top else 17))
        hold = rng.uniform(0.15, 0.80, len(knots))  # how wet each point is
        for one in s:
            base = along(line, [one])[0]
            rad = base - ball
            side = np.array((rad[0], 0, rad[2])) / math.hypot(rad[0], rad[2])
            hit = tree.ray_cast(Vector(base + side * rng.uniform(0.0001, 0.0007) + np.array((0, -0.02, 0))), Vector((0, 1, 0)), 0.03)[0]
            root = base if hit is None else np.array(hit) + np.array((0, 0.00015, 0))
            fan = np.interp(one, (0, 0.35, 0.7, 1), (0.42, 0.06, -0.42, -1.05))  # they open like a fan towards the temple
            long = np.interp(one, (0, 0.3, 0.72, 0.9, 1), (0.50, 0.80, 1.0, 0.95, 0.72)) * rng.uniform(*reach)
            knot = np.argmin(np.abs(knots - one))
            together = along(line, [knots[knot]])[0] - base
            steps, stray = [], rng.normal(0, 5)
            for k in range(12):
                f = k / 11
                if top:  # forward and a little down at first, then up
                    bend = math.radians(-18 + 88 * f + stray)
                    step = np.array((fan * (0.25 + f), -math.cos(bend), math.sin(bend)))
                else:
                    bend = math.radians(52 - 34 * f)
                    step = np.array((fan * (0.2 + 0.8 * f), -math.cos(bend), -math.sin(bend)))
                steps.append(step)
            run = np.concatenate([np.zeros((1, 3)), np.cumsum(np.array(steps[:-1]) / np.linalg.norm(np.array(steps[:-1]), axis=1)[:, None], 0)]) / 11
            f = np.linspace(0, 1, 12)[:, None]
            paths.append(root + long * run + together * f ** 1.4 * hold[knot])
            thick.append(rng.uniform(0.000052, 0.000070) * (1 if top else 0.60) * (1 - np.linspace(0, 1, 12) ** 1.7 * 0.88))
        strands("LAL_kirpik" if top else "LAL_kirpik_alt", paths, thick, mat, "lid.R" if top else "head")
        if not top:
            f = np.linspace(0, 1, 40)
            tear = along(line, f) + np.array((0, -0.00005, 0.00012))
            strands("LAL_kirpik_su", [tear], [0.00028 * np.interp(f, (0, 0.1, 0.9, 1), (0.6, 1, 1, 0.3))], bpy.data.materials.get("LAL_su") or water(), "head")


def hair():
    """Her hair is open: long, straight, black and wet (the user's word); varlik/lal_sac_yap.py combed it. The tied-back hair
    of the file is put away, not deleted."""
    for o in [o for o in bpy.data.objects if o.name.startswith("LAL_sac")]:
        bpy.data.objects.remove(o)
    mat, d = bpy.data.materials.get("LAL_kil") or hair_material(), np.load(source() / "models/lal_rig/lal_sac.npz")
    rng, long, fine = np.random.default_rng(19), d["sac"], d["ince"]
    f = np.linspace(0, 1, long.shape[1])
    strands("LAL_sac", long, np.interp(f, (0, 0.04, 0.85, 1), (0.000030, 0.000045, 0.000042, 0.000016))[None] * rng.uniform(0.8, 1.2, (len(long), 1)), mat, "head", d["ton"])
    f = np.linspace(0, 1, fine.shape[1])
    strands("LAL_sac_ince", fine, np.interp(f, (0, 0.25, 0.7, 1), (0.6, 1, 0.9, 0.25))[None] * 0.000021 * d["ince_kalin"][:, None], mat, "head", np.full(len(fine), 0.9))
    for name in HAIR:
        bpy.data.objects[name].hide_render = True
    point(bpy.data.objects[BODY].data, "sacli", d["golge"])
    print("LAL sac", len(long), len(fine), flush=True)


MIRROR = {}


def mirrored(p):
    """Across her face's middle: the clean body is symmetric, her head is turned (lal_yuz_yap.py)."""
    up = (np.asarray(p, np.float64) - MIRROR["qc"]) @ MIRROR["rot"] + MIRROR["pc"]
    up[..., 0] *= -1
    return (up - MIRROR["pc"]) @ MIRROR["rot"].T + MIRROR["qc"]


def mirror_strands(name, mat, tree=None):
    """tree: her skin; then each hair stands off it on the left as it does on the right (her face is not quite the same on
    both sides: half the left brow's tail was under the skin, in white flecks)."""
    data = bpy.data.objects[name].data
    n = len(data.points)
    p, t = np.empty(n * 3, np.float32), np.empty(n, np.float32)
    data.points.foreach_get("position", p)
    data.points.foreach_get("radius", t)
    k = len(data.curves)
    tone = np.empty(k, np.float32)
    data.attributes["ton"].data.foreach_get("value", tone)
    m = n // k
    there = mirrored(p.reshape(k, m, 3)).reshape(-1, 3)
    if tree:
        for i, (q, w) in enumerate(zip(p.reshape(-1, 3), there)):
            (a, na, _, _), (b, nb, _, _) = tree.find_nearest(Vector(q)), tree.find_nearest(Vector(w))
            there[i] = np.array(b + nb * (Vector(q) - a).dot(na))
    strands(name + "_sol", there.reshape(k, m, 3), t.reshape(k, m), mat, "head", tone)


def brows_and_lashes(tree, ball, size):
    """The sculptor gave nine long cords for the brow and twenty-two spikes for the lashes; they say where. Here grow real hairs."""
    for o in [o for o in bpy.data.objects if o.name.startswith(("LAL_kas", "LAL_kirpik"))]:
        bpy.data.objects.remove(o)
    rng, mat = np.random.default_rng(7), bpy.data.materials.get("LAL_kil_ince") or fine_hair_material()
    # her brows a very dark brown, not the lashes' black, and wet from the lake
    brow(tree, bpy.data.materials.get("LAL_kas_kil") or fine_hair_material("LAL_kas_kil", (0.013, 0.0085, 0.0058, 1), (0.038, 0.023, 0.0145, 1), 0.42), rng)
    lashes(tree, ball, size, mat, rng)
    if MIRROR:  # the left brow and lashes went with the hollow
        for name in ("LAL_kas", "LAL_kirpik", "LAL_kirpik_alt"):
            mirror_strands(name, bpy.data.objects[name].data.materials[0], tree if name == "LAL_kas" else None)
    bpy.data.objects[BROWS].hide_render = True


def wear(ob, mat):
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    ob.data.polygons.foreach_set("material_index", np.zeros(len(ob.data.polygons), np.int32))


def runs(co, mid, nose, much, reach, radius, frame, rng):
    """Where the water carried the kohl: thin runs traced down her face from the lower lash line, as tears run on an
    upright face, each its own width, length and wander, fading as it goes, with a drop of pigment at its end and a grey
    wash round it; on the lake's side one long run from the middle of the lid that curves out over her cheekbone towards her ear (her head
    leans to her left as she sits; along her nose it ran over her lip), splits once and stalls in beads of pigment, and
    two thin ones; on her whole side two, unlike in length and width (one alone read as a crack in china, four alike as
    a barcode).
    Measured across and up her upright face (frame: its axes in the file), so the runs fall straight down when she sits."""
    X, Y, Z = co @ frame[:, 0], co @ frame[:, 1], co @ frame[:, 2]
    mx, mz = float(mid @ frame[:, 0]), float(mid @ frame[:, 2])
    lid = mz - 0.0080  # where her lower lashes are: begun higher, the widest and darkest of each run was behind the lid
    near = np.flatnonzero((np.abs(X - mx) < 0.04) & (lid + 0.002 > Z) & (lid - reach - 0.012 < Z))
    cell = np.floor(np.stack([X[near], Z[near]], 1) / 0.0007).astype(np.int64)
    key = (cell[:, 0] - cell[:, 0].min()) * 100000 + cell[:, 1] - cell[:, 1].min()
    _, own = np.unique(key, return_inverse=True)
    front = np.full(own.max() + 1, np.inf)
    np.minimum.at(front, own, Y[near])
    near = near[Y[near] < front[own] + 0.002]  # only her skin as the lantern sees it, not what lies behind it
    lake = much > 0.8
    if lake:
        lines = [(-0.05, 0.85, 5.0, 0.95, -0.30), (-0.55, 0.45, 2.2, 0.60, -0.50), (0.30, 0.32, 1.8, 0.50, 0.06)]
        # paler it read as a tea stain, one wide band as a decal, four thin lines as cracks in porcelain, three that
        # leaned alike as a barcode, 3 mm half dark as war paint, 1-2 mm even as claw marks: wide where they leave the
        # lid, thin as a thread where they end; the long one curves out, the outer one short and steeper, the inner one
        # falls straight
    else:
        lines = [(-0.22, 0.95, 5.6, 0.95, -0.20), (0.34, 0.50, 3.4, 0.75, 0.05)]
    paths = []
    for at, long, wide, dark, lean in lines:
        L = reach * long * rng.uniform(0.85, 1.15)
        x0 = mx + nose * at * radius
        paths.append((x0, lid - 0.0006, L, wide * 0.001, dark, nose * lean + rng.normal(0, 0.04)))
    if lake:  # the longest run splits a little below her cheekbone
        x0, z0, L0, _, dark0, slope0 = paths[0]
        paths.append((None, 0.45, L0 * 0.28, 0.0008, dark0 * 0.75, slope0 - nose * 0.22))
    wash, most = np.zeros(len(near)), np.full(len(near), np.inf)
    side, tone_at = np.full(len(near), 9.0), np.zeros(len(near))
    trail = None
    for x0, z0, L, wide, dark, slope in paths:
        t = np.arange(0, L, 0.0002)
        if x0 is None:  # a branch: it starts on its parent's path
            k = int(z0 * len(trail[0]))
            x0, z0 = trail[0][k], trail[1][k]
        def wander(low, high, t=t):  # smooth and never repeating: three waves of unrelated lengths
            wave, phase = rng.uniform(low, high, 3), rng.uniform(0, 6.28, 3)
            return sum(np.sin(2 * np.pi * t / wave[i] + phase[i]) - np.sin(phase[i]) for i in range(3)) / 3
        # and they bend out over her cheekbone towards her ear, as her head leans (straight down they read as cracks)
        xs = x0 + slope * t + np.sign(slope) * 1.6 * t ** 2 + rng.uniform(0.0004, 0.0011) * wander(0.012, 0.040)
        zs = z0 - t
        if trail is None:
            trail = (xs, zs)
        drop = np.exp(-(((L - t) / 0.0018) ** 2))
        width = wide * (1 - 0.72 * t / L) * (1 + 0.5 * drop) * (1 + 0.25 * wander(0.008, 0.025))  # even, it read as tape
        stall = sum(np.exp(-(((t - L * f) / 0.0012) ** 2)) for f in rng.uniform(0.25, 0.75, 2 if wide > 0.002 else 0))
        width = width * (1 + 0.4 * stall)
        # dark down most of its way, then to nothing (faded from the start it read as a brown tea stain)
        tone = dark * (1 - 0.95 * (t / L) ** 1.6) * (0.82 + 0.18 * wander(0.012, 0.035)) + 0.06 * stall
        box = near[(np.abs(X[near] - xs.mean()) < np.ptp(xs) / 2 + 0.008) & (Z[near] > zs.min() - 0.008) & (Z[near] < zs.max() + 0.008)]
        if not len(box):
            continue
        d2 = (X[box, None] - xs[None]) ** 2 + (Z[box, None] - zs[None]) ** 2
        pos = np.searchsorted(near, box)
        # how far each point lies to the side of the run, in half widths, and how dark the run is there: kept so, the
        # shader draws a clean edge between the points (drawn on the points, a millimetre apart, it came out in beads)
        k = d2.argmin(1)
        away = np.sqrt(d2.min(1)) / (0.5 * width[k])
        mine = away < most[pos]
        most[pos] = np.where(mine, away, most[pos])
        side[pos] = np.where(mine, away * np.sign(X[box] - xs[k]), side[pos])
        tone_at[pos] = np.where(mine, tone[k] * np.clip(4 - away, 0, 1), tone_at[pos])
        wash[pos] = np.maximum(wash[pos], (0.70 * tone[None] * np.exp(-0.5 * d2 / 0.0046 ** 2)).max(1))
    out = np.zeros((len(co), 3), np.float32)
    out[:, 0] = 9.0
    out[near] = np.stack([np.clip(side, -9, 9), tone_at, wash], 1)
    return out


def kohl(me, co, eyes, radius, frame):
    """Round each eye: the pink caruncle in its inner corner; the kohl (sürme) a bride wears on her henna night along
    both lids, smudged under them; and where the water ran it down her cheek, more on the side that lay in the lake.
    eyes: (middle, which way her nose is along x, how much ran, how far it ran)."""
    pink, line, ran, hollow = (np.zeros(len(co), np.float32) for _ in range(4))
    track = np.zeros((len(co), 3), np.float32)
    track[:, 0] = 9.0
    breaks = np.random.default_rng(29)
    for mid, nose, much, reach in eyes:
        d = co - mid
        far = np.linalg.norm(d, axis=1)
        out = d / np.maximum(far, 1e-9)[:, None]
        gap = far - radius
        ahead = np.clip((-out[:, 1] - 0.15) / 0.2, 0, 1)
        inner = np.clip((out[:, 0] * nose - 0.55) / 0.15, 0, 1)
        close = np.clip(1 - (gap - 0.0006) / 0.0022, 0, 1) * (gap > -0.0008) * ahead
        # under the eye the water has broken the line: an unbroken ring read as drawn on
        turn, phase = np.arctan2(d[:, 2], d[:, 0] * nose), breaks.uniform(0, 6, 2)
        broken = np.clip(0.55 + 0.45 * np.sin(5 * turn + phase[0]) + 0.25 * np.sin(11 * turn + phase[1]), 0.12, 1)
        close *= np.where(d[:, 2] < 0, 0.85 * np.maximum(broken, 0.55), 1)  # but the waterline keeps most of it
        pink = np.maximum(pink, np.clip(1 - gap / 0.0022, 0, 1) * (gap > -0.0008) * inner * ahead)
        side = np.clip(1 - np.abs(d[:, 0]) / (radius * 1.15), 0, 1)
        lid = mid[2] - 0.0085  # the lower lash line (five millimetres higher the black lay unseen behind the lid's edge)
        smudge = np.clip(1 - (lid - co[:, 2]) / (0.008 + 0.008 * much), 0, 1) ** 1.5 * np.clip((lid + 0.0014 - co[:, 2]) / 0.0012, 0, 1) * side * np.clip((0.011 - gap) / 0.004, 0, 1) * ahead
        # and close under the lashes the kohl itself, nearly black, a few millimetres; the grey wash beyond it
        dense = np.clip(1 - (lid - co[:, 2]) / (0.004 + 0.002 * much), 0, 1) ** 1.2 * np.clip((lid + 0.0014 - co[:, 2]) / 0.0012, 0, 1) * side * np.clip((0.011 - gap) / 0.004, 0, 1) * ahead
        # the source of the runs: black under the lashes of both eyes, a smudge below, pooled dark under the eye that lay
        # in the water (both alike, at half strength, they read as shadow and the runs came from nowhere; and laid on
        # thinner than a bride's henna night asks, from two metres off her eyes were bare)
        line = np.maximum(line, np.maximum(close * (1 - inner), np.maximum(dense, smudge * (0.55 + 0.40 * much))))
        depth = lid - co[:, 2]
        here = runs(co, mid, nose, much, reach, radius, frame, np.random.default_rng(23 + (nose > 0)))  # each eye its own draws
        ran = np.maximum(ran, here[:, 2])
        track = np.where((here[:, 1] > track[:, 1])[:, None], here, track)
        hollow = np.maximum(hollow, np.clip(1 - depth / 0.013, 0, 1) * np.clip(depth / 0.002, 0, 1) * np.exp(-0.5 * (d[:, 0] / radius) ** 2) * ahead)
    marks = np.stack([pink, line, ran, hollow], 1).astype(np.float32)  # one attribute: EEVEE reads only so many
    a = me.attributes.get("gozizi") or me.attributes.new("gozizi", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", marks.ravel())
    a = me.attributes.get("iz") or me.attributes.new("iz", "FLOAT_VECTOR", "POINT")
    a.data.foreach_set("vector", track.ravel())
    print("LAL pinar", int((pink > 0.5).sum()), "surme", int((line > 0.5).sum()), "akinti", int(((np.abs(track[:, 0]) < 1) & (track[:, 1] > 0.3)).sum()), flush=True)


def henna(ob):
    """She drowned on her henna night: a round of it lies in each palm and her fingers are dipped in it to the first joint,
    as a bride's are. Forty years of the lake have not taken it out, only worn it thin in the palm (there as dark as on her
    fingers, in the hand's own shadow, it was a hole through it)."""
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    me, bones = ob.data, rig.data.bones
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    m = np.array(rig.matrix_world.inverted() @ ob.matrix_world)
    co = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
    much = np.zeros(len(co), np.float32)
    for s in "LR":
        for name in ("thumb", "index", "middle", "ring", "pinky"):
            b = bones[f"{name}.03.{s}"]
            a, e = np.array(b.head_local), np.array(b.tail_local - b.head_local)
            t = (co - a) @ e / (e @ e)
            off = np.linalg.norm(co - a - np.clip(t, 0, 1.3)[:, None] * e, axis=1)
            much = np.maximum(much, np.clip((t - 0.02) / 0.10, 0, 1) * (t < 1.6) * (off < 0.012))
        wrist, first, last = (np.array(bones[n + s].head_local) for n in ("hand.", "index.01.", "pinky.01."))
        middle = np.array(bones["middle.01." + s].head_local)
        along, across = middle - wrist, first - last
        face = np.cross(along, across)
        face /= np.linalg.norm(face)
        if (np.array(bones["thumb.02." + s].tail_local) - wrist) @ face < 0:  # her thumb lies on the palm's side
            face = -face
        heart = wrist + 0.62 * along
        d = co - heart
        up = d @ face
        flat = d - up[:, None] * face
        turn = np.arctan2(flat @ np.cross(face, along / np.linalg.norm(along)), flat @ along / np.linalg.norm(along))
        wide = 0.0160 * (1 + 0.09 * np.sin(3 * turn + 0.7) + 0.05 * np.sin(7 * turn + 2.1))  # pressed on by hand, not stamped
        much = np.maximum(much, 0.75 * np.clip((wide - np.linalg.norm(flat, axis=1)) / 0.005, 0, 1) * (up > 0.002) * (up < 0.04))
    point(me, "kina", much)
    print("LAL kina", int((much > 0.5).sum()), "nokta", flush=True)


def point(me, name, values):
    a = me.attributes.get(name) or me.attributes.new(name, "FLOAT", "POINT")
    a.data.foreach_set("value", np.asarray(values, np.float32).ravel())


def velvet():
    """The bindallı's velvet and its gold work, from The Met's photographs of a real one (lal_bindalli_doku.py), front
    and back blended at her sides. The velvet soaked: a third darker, its pile matted, a little water held in it; it
    still catches the light at a grazing angle (sheen), purple as the pile is along its sides, unevenly where it was
    crushed (the photograph's own crush, twenty times as light: the velvet seen from in front is nearly black). The gold thread is metal, darkened in the water: only what stands highest over its padding still
    catches the lantern, the rest gone brown-black."""
    mat = bpy.data.materials.new("LAL_kadife")
    nt, make = _nodes(mat)
    where = source() / "models/lal_rig/bindalli"

    def photo(name, side, colour):
        img = bpy.data.images.load(str(where / f"86560_{side}_{name}.png"), check_existing=True)
        img.colorspace_settings.name = "sRGB" if colour else "Non-Color"
        uv = make("UVMap", uv_map="on" if side == "0" else "arka")
        return make("TexImage", {"Vector": uv.outputs["UV"]}, image=img, interpolation="Cubic").outputs["Color"]

    facing = make("Attribute", attribute_name="on_yuz", attribute_type="GEOMETRY").outputs["Fac"]
    colour = _mix(make, facing, photo("renk", "7", True), photo("renk", "0", True))
    work = make("SeparateColor", {"Color": _mix(make, facing, photo("sirma", "7", False), photo("sirma", "0", False))})
    gold, height, shade = work.outputs["Red"], work.outputs["Green"], work.outputs["Blue"]
    bump = make("Bump", {"Strength": 0.9, "Distance": 0.003, "Height": height})
    at = make("TexCoord").outputs["UV"]  # the front photograph's place, a metre and a third across
    # where the pile lies crushed and matted, in patches of a few centimetres drawn out down the cloth, and where water
    # still stands in it
    drawn = make("Mapping", {"Vector": at, "Scale": (22.0, 9.0, 1.0)}).outputs["Vector"]
    crush = _ramp(make, make("TexNoise", {"Vector": drawn, "Scale": 1.0, "Detail": 5.0, "Roughness": 0.62}).outputs["Fac"], 0.38, 0.66, 0.12, 0.9)
    runs = make("Mapping", {"Vector": at, "Scale": (75.0, 16.0, 1.0)}).outputs["Vector"]  # it runs down the cloth
    water = _ramp(make, make("TexNoise", {"Vector": runs, "Scale": 1.0, "Detail": 3.0}).outputs["Fac"], 0.56, 0.63, 0.0, 0.9)
    # how soaked it is: the water has run down to her feet and stands in the cloth there, black; higher up it has drained,
    # unevenly
    low = _math(make, "SUBTRACT", 1.0, make("SeparateXYZ", {"Vector": at}).outputs["Y"])
    stain = make("TexNoise", {"Vector": make("Mapping", {"Vector": at, "Scale": (9.0, 4.0, 1.0)}).outputs["Vector"], "Scale": 1.0, "Detail": 4.0, "Roughness": 0.55}).outputs["Fac"]
    soaked = _ramp(make, _math(make, "ADD", stain, _math(make, "MULTIPLY", low, 0.32)), 0.60, 0.78, 0.0, 1.0)
    dry = _math(make, "SUBTRACT", 1.0, _math(make, "MULTIPLY", soaked, 0.72))
    shaded = _math(make, "MULTIPLY", dry, _math(make, "SUBTRACT", 1.0, _math(make, "MULTIPLY", shade, 0.85)))
    # where it is soaked the pile lies flat under a film of water, which glints along the folds; higher up only in runs
    # in beads and threads between the matted tufts, each a small sharp glint: as an even film the whole foot of the gown
    # shone broad and grey, as satin
    beads = make("TexNoise", {"Vector": make("Mapping", {"Vector": at, "Scale": (420.0, 260.0, 1.0)}).outputs["Vector"], "Scale": 1.0, "Detail": 2.0, "Roughness": 0.5}).outputs["Fac"]
    water = _math(make, "MULTIPLY", _math(make, "MAXIMUM", soaked, water), _ramp(make, beads, 0.54, 0.64, 0.02, 1.0))
    tufts = make("Bump", {"Strength": 0.5, "Distance": 0.0012, "Height": beads, "Normal": bump.outputs["Normal"]})
    crush = _math(make, "MULTIPLY", crush, shaded)
    ground = make("MixRGB", {"Fac": 1.0, "Color1": colour, "Color2": (0.82, 0.56, 1.02, 1)}, blend_type="MULTIPLY").outputs["Color"]
    pile = make("BsdfPrincipled", {"Base Color": make("VectorMath", {0: ground, "Scale": shaded}, operation="SCALE").outputs["Vector"],
                                   "Roughness": 0.80, "Specular IOR Level": 0.10, "Sheen Weight": crush, "Sheen Roughness": 0.30, "Sheen Tint": make("VectorMath", {0: colour, "Scale": 8.0}, operation="SCALE").outputs["Vector"],
                                   # the pile swallows the light (with a plain surface's glint it was grey, not black)
                                   "Coat Weight": water, "Coat Roughness": 0.14, "Coat Normal": tufts.outputs["Normal"], "Normal": bump.outputs["Normal"]})
    # the thread is metal wound on silk, laid side by side: a soft, broad glint, never a mirror's (at a roughness of a
    # third it glittered as crumpled foil); a winter in the lake has browned it, in places to black
    old = _ramp(make, make("TexNoise", {"Vector": at, "Scale": 9.0, "Detail": 4.0, "Roughness": 0.55}).outputs["Fac"], 0.36, 0.70, 0.0, 1.0)
    # one metal all over: the photograph's faded silks, ivory beside orange beside brown, made each leaf look carved from
    # another wood. Its light and dark stay
    # and it is dull: as bright as in the museum's lamps, and even at a quarter of that, it outshone her face beside the
    # lantern, and of the velvet nothing was left to see; what glints on it is the water
    lit = make("RGBToBW", {"Color": colour}).outputs["Val"]
    gilt = make("MixRGB", {"Fac": 0.72, "Color1": colour, "Color2": make("VectorMath", {0: (1.50, 0.94, 0.33), "Scale": lit}, operation="SCALE").outputs["Vector"]}).outputs["Color"]
    bright = make("MixRGB", {"Fac": old, "Color1": (0.125, 0.135, 0.150, 1), "Color2": (0.040, 0.038, 0.036, 1)}).outputs["Color"]
    bright = make("VectorMath", {0: bright, "Scale": _math(make, "ADD", 0.05, _math(make, "MULTIPLY", dry, 0.95))}, operation="SCALE").outputs["Vector"]
    kept = _ramp(make, height, 0.15, 0.62, 0.06, 1.0)
    # its threads lie side by side, in every leaf and petal their own way: each takes the lantern at its own angle, as satin
    # does (with none, the work shone as if carved out of wood)
    lies = make("SeparateColor", {"Color": make("TexVoronoi", {"Vector": at, "Scale": 85.0}).outputs["Color"]}).outputs["Red"]
    metal = make("BsdfPrincipled", {"Anisotropic": 0.65, "Anisotropic Rotation": lies, "Base Color": make("MixRGB", {"Fac": 1.0, "Color1": gilt, "Color2": bright}, blend_type="MULTIPLY").outputs["Color"],
                                    "Metallic": 1.0, "Roughness": _math(make, "ADD", 0.46, _math(make, "MULTIPLY", old, 0.16)), "Normal": bump.outputs["Normal"],
                                    "Coat Weight": _math(make, "MULTIPLY", water, 0.4), "Coat Roughness": 0.12, "Coat Normal": tufts.outputs["Normal"]})
    black = make("BsdfDiffuse", {"Color": (0.012, 0.008, 0.005, 1), "Normal": bump.outputs["Normal"]})  # the tarnish in its hollows
    thread = make("MixShader", {"Fac": kept, 1: black.outputs["BSDF"], 2: metal.outputs["BSDF"]})
    nt.links.new(make("MixShader", {"Fac": gold, 1: pile.outputs["BSDF"], 2: thread.outputs["Shader"]}).outputs["Shader"], make("OutputMaterial").inputs["Surface"])
    return mat


CORD = 0.0016  # the gold cord's radius


def cord(me, ring=None, line=None):
    """The gold cord couched round her neckline and slit and down the front: a turned edge, not a cut one. Laid along the
    points of the cloth that carry it (given once), wherever they lie now."""
    ob = bpy.data.objects.get("LAL_kordon")
    if ring is not None:
        if ob:
            bpy.data.objects.remove(ob)
        mat = bpy.data.materials.get("LAL_kordon_sirma") or bpy.data.materials.new("LAL_kordon_sirma")
        nt, make = _nodes(mat)
        twist = make("TexWave", {"Vector": make("Mapping", {"Vector": make("TexCoord").outputs["UV"], "Scale": (160.0, 1.0, 1.0), "Rotation": (0, 0, 0.5)}).outputs["Vector"], "Scale": 1.0})
        metal = make("BsdfPrincipled", {"Base Color": (0.15, 0.105, 0.046, 1), "Metallic": 1.0, "Roughness": 0.56,
                                        "Normal": make("Bump", {"Strength": 0.6, "Distance": 0.0006, "Height": twist.outputs["Color"]}).outputs["Normal"]})
        nt.links.new(metal.outputs["BSDF"], make("OutputMaterial").inputs["Surface"])
        data = bpy.data.curves.new("LAL_kordon", "CURVE")
        data.dimensions, data.bevel_depth, data.bevel_resolution = "3D", CORD, 3
        data.materials.append(mat)
        ob = bpy.data.objects.new("LAL_kordon", data)
        ob["halka"], ob["alt"] = [int(i) for i in ring], [int(i) for i in line]
        bpy.context.scene.collection.objects.link(ob)
    ob.data.splines.clear()
    for part, closed in (("halka", True), ("alt", False)):
        pts = np.array([me.vertices[i].co + me.vertices[i].normal * (0.0032 if closed else 0.0036) for i in ob[part]])
        for _ in range(3):  # the cloth's points lie a few millimetres to either side of the line
            mid = 0.5 * pts + 0.25 * (np.roll(pts, 1, 0) + np.roll(pts, -1, 0))
            pts = mid if closed else np.concatenate([pts[:1], mid[1:-1], pts[-1:]])
        s = ob.data.splines.new("NURBS")
        s.points.add(len(pts) - 1)
        s.points.foreach_set("co", np.column_stack([pts, np.ones(len(pts))]).ravel())
        s.order_u, s.use_cyclic_u, s.use_endpoint_u = 3, closed, not closed


def gown():
    """Her bindallı, the purple velvet of her henna night (lal_bindalli_yap.py): cut from her own skin, so every point of
    it follows the bones its skin follows; the model's linen wrap is put away under it."""
    g = np.load(source() / "models/lal_rig/lal_bindalli.npz")
    body = bpy.data.objects[BODY]
    co, q = g["co"].astype(np.float32), g["dortgen"].astype(np.int32)
    me = bpy.data.meshes.new("LAL_bindalli")
    me.vertices.add(len(co))
    me.vertices.foreach_set("co", co.ravel())
    me.loops.add(q.size)
    me.loops.foreach_set("vertex_index", q.ravel())
    me.polygons.add(len(q))
    me.polygons.foreach_set("loop_start", np.arange(0, q.size, 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.shade_smooth()
    for name in ("on", "arka"):  # where each point of the cloth lies on the photographs, set before it fell
        me.uv_layers.new(name=name).data.foreach_set("uv", g["uv_" + name][q.ravel()].astype(np.float32).ravel())
    me.attributes.new("on_yuz", "FLOAT", "POINT").data.foreach_set("value", g["on_yuz"].astype(np.float32))
    ob = bpy.data.objects.new("LAL_bindalli", me)
    for c in body.users_collection:
        c.objects.link(ob)
    ob.parent, ob.matrix_parent_inverse, ob.matrix_basis = body.parent, body.matrix_parent_inverse.copy(), body.matrix_basis.copy()
    groups = [ob.vertex_groups.new(name=str(n)) for n in g["adlar"]]
    bone, level = g["kemik"], np.round(g["agirlik"].astype(np.float32) * 64).astype(np.int32)
    for j in range(bone.shape[1]):
        for b in np.unique(bone[:, j]):
            for lv in np.unique(level[bone[:, j] == b, j]):
                if lv > 0:
                    groups[b].add(np.flatnonzero((bone[:, j] == b) & (level[:, j] == lv)).tolist(), lv / 64, "ADD")
    bend = ob.modifiers.new("Kemik", "ARMATURE")
    bend.object, bend.use_deform_preserve_volume = body.parent, True  # as her skin bends
    smooth = ob.modifiers.new("Puruz", "SUBSURF")  # the cloth fell as faces of some eight millimetres
    smooth.levels, smooth.render_levels = 1, 2
    thick = ob.modifiers.new("Kalinlik", "SOLIDIFY")  # velvet with its lining
    thick.thickness, thick.offset, thick.use_rim = 0.0032, 1.0, True  # no even offset: at the slit's point it shot out a spike
    wear(ob, velvet())
    cord(me, g["kordon"], g["kordon_alt"])
    for name in CLOTH:
        bpy.data.objects[name].hide_render = True
    print("LAL bindalli", len(co), "nokta", flush=True)


def dress(out):
    t = time.time()
    bpy.context.scene.frame_set(1)
    ob = bpy.data.objects[BODY]
    me = ob.data
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    # the file's face is hollowed on its left half, the teeth showing through the cheek; she is a drowned bride, not
    # a dug-up corpse (the user), so that half is rebuilt from her whole half (lal_yuz_yap.py) and only coloured by the lake
    face = np.load(source() / "models/lal_rig/lal_yuz.npz")
    co[face["yer"]] = face["co"]
    # and her face is not the model's: on her own bones it is moved into a more beautiful one (the user; lal_guzel_yap.py)
    fair = np.load(source() / "models/lal_rig/lal_guzel.npz")
    co[fair["yer"]] = fair["co"]
    # the lid meets the cheek in a soft fold: her larger eyes sharpened the model's into a crease round each (measured
    # below the eye, a kink of 1.4 mm in a millimetre), and it read as goggles; so the skin in a band round the lids relaxes
    up = (co - face["qc"]) @ face["don"] + face["pc"]
    band = np.zeros(len(co))
    for c in (fair["goz_u"], fair["goz_u"] * (-1, 1, 1)):
        d = up - c
        far = np.linalg.norm(d, axis=1)
        t1, t2 = np.clip((far - 0.014) / 0.003, 0, 1), np.clip((0.026 - far) / 0.004, 0, 1)
        band = np.maximum(band, t1 * t1 * (3 - 2 * t1) * t2 * t2 * (3 - 2 * t2) * np.clip((-d[:, 1] - 0.002) / 0.004, 0, 1))
    co = co + band[:, None] * (eased(co, edges_of(me), 10) - co)
    grow = float(fair["goz_buyur"])
    closer = np.asarray(fair["goz_kay"], np.float64)  # her eyes sit closer together (lal_guzel_yap.py)
    front = np.asarray(fair["goz_on"], np.float64)  # and each grows about its front, back into the socket
    me.vertices.foreach_set("co", co.ravel())
    me.update()
    lake = np.zeros(len(co), np.float32)
    lake[face["yer"]] = face["su"]
    built = np.zeros(len(co), np.float32)
    built[face["yer"]] = face["dol"]
    MIRROR.update(rot=face["don"], pc=face["pc"], qc=face["qc"])
    uv = np.load(source() / "models/lal_rig/lal_uv.npz")["uv"]
    me.uv_layers.new(name="ten").data.foreach_set("uv", uv.ravel())
    a = me.attributes.new("yer", "FLOAT_VECTOR", "POINT")
    a.data.foreach_set("vector", co.ravel())
    rough, eat, e = eaten(me)
    eat *= 1 - np.clip((-0.040 - co[:, 0]) / 0.012, 0, 1) * np.clip((co[:, 2] - 1.42) / 0.02, 0, 1)
    eat *= 1 - np.clip((co[:, 2] - 1.33) / 0.02, 0, 1) * np.clip((0.075 - np.abs(co[:, 0])) / 0.01, 0, 1)  # no flesh on her face or throat
    point(me, "curuk", eat)
    lake = np.clip((eased(lake, e, 2400)[:, 0] - 0.35) / 0.6, 0, 1).astype(np.float32)  # it ends on her cheek, over some three centimetres
    ux, _, uz = ((co - face["qc"]) @ face["don"] + face["pc"]).T  # across and up her upright face, from its middle line
    lake *= np.clip((ux - 0.004) / 0.045, 0, 1) ** 1.2
    # and the whole half of her face that lay in the water has gone a little paler, fading in across her nose over four
    # centimetres: only out on her cheek, her inner cheek was the warmest skin on her face (with the lantern to her side
    # such an edge had lined up with the nose's shadow and read as a mask's; held under her nose that shadow runs up
    # between her eyes)
    half = np.zeros(len(co), np.float32)
    half[face["yer"]] = 1
    half = eased(half, e, 300)[:, 0]
    lake = np.maximum(lake, half * np.clip((ux + 0.005) / 0.040, 0, 1) ** 1.2).astype(np.float32)
    point(me, "su", lake)
    # under the hairs of a brow the skin is darker: their roots show through
    line = brow_line()
    point(me, "kas", shade_of_brow(co, line))
    # hollows: lower than the skin round about
    n = np.empty(len(co) * 3, np.float32)
    me.vertices.foreach_get("normal", n)
    n = n.reshape(-1, 3)
    low = np.einsum("ij,ij->i", eased(co, e, 60) - co, n)
    point(me, "derin", np.clip(low / 0.0012, 0, 1))
    wide = np.einsum("ij,ij->i", eased(co, e, 400) - co, n)
    point(me, "cukur", np.clip(wide / 0.004, 0, 1) * (1 - np.clip(eat * 4, 0, 1)))
    # the sculpting tool left small lumps on her whole skin (lal_puruz.npz: her surface against the CC0 woman's, the part
    # finer than a centimetre). A shape key takes them away; at 0 she is the file as given
    lump = np.load(source() / "models/lal_rig/lal_puruz.npz")["mm"].astype(np.float32) / 1000
    whole = (1 - np.clip(eased(eat, e, 40)[:, 0] * 3, 0, 1)) * (1 - built)
    shape = co - lump * whole[:, None]
    dent = np.linalg.norm((co - (-0.0152, -0.135, 1.5272)) / (0.0046, 0.02, 0.0052), axis=1) < 1
    dent &= co[:, 0] > -0.0192
    ring = np.isin(e, np.flatnonzero(dent)).any(1)
    for _ in range(500):
        shape[dent] = eased(shape, e[ring], 1)[dent]
    # and one lump under her right eye that the new face no longer has, so taking it away left a pit 4 mm wide, which
    # under the lantern read as a pimple: smoothed out, fading to nothing at 5 mm
    w = np.clip(1 - np.linalg.norm(co - (-0.0283, -0.1315, 1.5100), axis=1) / 0.005, 0, 1)[:, None]
    near = np.flatnonzero(w[:, 0] > 0)
    ring = np.isin(e, near).any(1)
    for _ in range(200):
        shape[near] += 0.5 * w[near] * (eased(shape, e[ring], 1)[near] - shape[near])
    ob.shape_key_add(name="Basis")
    key = ob.shape_key_add(name="LAL_puruzsuz")
    key.data.foreach_set("co", shape.astype(np.float32).ravel())
    key.value = 1.0
    # lips: where the photograph is red, round the mouth
    im = image(PHOTO)
    px = np.empty(im.size[0] * im.size[1] * 4, np.float32)
    im.pixels.foreach_get(px)
    px = px.reshape(im.size[1], im.size[0], 4)
    loops = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", loops)
    at = np.zeros((len(co), 2))
    at[loops] = uv.reshape(-1, 2)
    c = px[np.clip((at[:, 1] * im.size[1]).astype(int), 0, im.size[1] - 1), np.clip((at[:, 0] * im.size[0]).astype(int), 0, im.size[0] - 1), :3]
    mouth = np.linalg.norm((co - (0.002, -0.125, 1.459)) / (0.040, 0.05, 0.022), axis=1) < 1
    red = np.clip((c[:, 0] / np.maximum(c[:, 1], 1e-3) - 1.50) / 0.18, 0, 1) * mouth
    soft = eased(red, e, 2)[:, 0]
    point(me, "dudak", soft)  # a lip's edge is sharp: softer, its red ran two millimetres down her chin
    # the white roll: along the border of her upper lip a ridge a quarter of a millimetre high catches the light and draws
    # the lip (without it, lit from below, its red melted into the skin above it)
    roll = np.exp(-0.5 * ((soft - 0.45) / 0.20) ** 2) * (soft > 0.02) * np.clip((uz - 1.4660) / 0.0015, 0, 1)
    roll = eased(roll, e, 3)[:, 0]
    shape += n * (0.00025 * roll)[:, None]
    key.data.foreach_set("co", shape.astype(np.float32).ravel())
    # the photographed eye's corner lies a few millimetres beside hers: there the skin round about closes over it
    spot = np.clip(1.5 - np.linalg.norm((co - (-0.0150, -0.135, 1.5278)) / (0.0042, 0.02, 0.0046), axis=1), 0, 1) * np.clip((co[:, 0] + 0.0200) / 0.0012, 0, 1)
    spot = np.clip(spot * 2.2, 0, 1)
    near = np.flatnonzero(np.linalg.norm(co - (-0.0150, -0.135, 1.5278), axis=1) < 0.03)
    clean = near[(spot[near] < 0.02) & (co[near, 0] > -0.0195)]
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    fill = np.zeros((len(co), 4), np.float32)
    inside = np.flatnonzero(spot > 0)
    for k in inside:
        w = 1 / (np.linalg.norm(co[clean] - co[k], axis=1) + 0.0008) ** 2.5
        fill[k, :3] = (lin[clean] * w[:, None]).sum(0) / w.sum()
    fill[:, 3] = 1
    me.attributes.new("dolgu", "FLOAT_COLOR", "POINT").data.foreach_set("color", fill.ravel())
    point(me, "leke", spot)
    print("LAL goz pinari", len(inside), len(clean), flush=True)
    print("LAL curuk", round(float((eat > 0.3).mean()), 4), "dudak", int((red > 0.5).sum()), "puruz", np.round(np.percentile(rough, (50, 90, 99)), 4), "cukur", np.round(np.percentile(wide, (5, 50, 95)) * 1000, 2), flush=True)
    me.shade_smooth()
    wear(ob, skin_material())
    # the eye
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    bone = rig.data.bones["eye.R"]
    eye = bpy.data.objects[EYE]
    em = eye.data
    p = np.empty(len(em.vertices) * 3, np.float32)
    em.vertices.foreach_get("co", p)
    p = p.reshape(-1, 3)
    pivot = (p.min(0) + p.max(0)) / 2 + front
    p = pivot + (p - pivot) * grow + closer  # her larger eyes, closer together
    em.vertices.foreach_set("co", p.ravel())
    mid, look = np.array(rig.matrix_world @ bone.head_local), np.array((rig.matrix_world.to_3x3() @ (bone.tail_local - bone.head_local)).normalized())
    ball = (p.min(0) + p.max(0)) / 2
    r = np.linalg.norm(p - ball, axis=1)
    print("LAL goz", mid, ball, "yaricap", r.min(), r.max(), "bakis", look, flush=True)
    d = (p - ball) / r[:, None]
    ang = np.arccos(np.clip(d @ look, -1, 1))
    side = np.cross(look, (0, 0, 1.0))
    side /= np.linalg.norm(side)
    up = np.cross(side, look)
    a_ = np.arctan2(d @ up, d @ side)
    rim = math.radians(26.5)  # the ball grew with her eyes; the iris stays a real 11.7 mm across
    reach = np.minimum(ang / rim * 116, 285) / 1024
    euv = np.stack([300.4 / 1024 + reach * np.cos(a_), 1 - 718.5 / 1024 + reach * np.sin(a_)], 1)
    ev = np.empty(len(em.loops), np.int32)
    em.loops.foreach_get("vertex_index", ev)
    em.uv_layers.new(name="goz").data.foreach_set("uv", euv[ev].astype(np.float32).ravel())
    point(em, "acik", ang / rim)
    em.shade_smooth()
    wear(eye, eye_material(ball, look, r.max()))
    # her left eye went with the hollow; it is the right one seen in the mirror, under the lake's film
    left = eye.copy()
    left.data = em.copy()
    left.name = left.data.name = "LAL_sol_goz"
    bpy.context.scene.collection.objects.link(left)
    # seen in the mirror it would look outward by twice her head's turn: it is turned back to look where the right one looks
    lp, lc = mirrored(p), mirrored(ball[None])[0]
    g = mirrored(look[None] + ball[None])[0] - lc
    g /= np.linalg.norm(g)
    axis, cos = np.cross(g, look), float(g @ look)
    k = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    turn = np.eye(3) + k + k @ k / (1 + cos)
    left.data.vertices.foreach_set("co", (lc + (lp - lc) @ turn.T).astype(np.float32).ravel())
    print("LAL sol goz geri donus", round(math.degrees(math.acos(min(1.0, cos))), 2), "derece", flush=True)
    left.data.flip_normals()
    left.vertex_groups["eye.R"].name = "head"
    left.data.materials.clear()
    wear(left, eye_material(lc, look, r.max(), milk=0.05))  # a breath of film: more, her dark eye turned grey
    henna(bpy.data.objects[BODY])
    kohl(me, co, ((ball, 1.0, 0.62, 0.060), (lc, -1.0, 1.0, 0.095)), float(r.max()), np.asarray(face["don"], np.float64))
    bpy.data.objects[FIBRES].hide_render = True  # the open fibres belonged to the hollow
    bpy.data.objects[TEETH].hide_render = True  # they stood out through the cheek; her lips are closed (real teeth: later)
    black = plain("LAL_sac", (0.006, 0.005, 0.005), 0.34, 0.25)
    for name in HAIR:
        wear(bpy.data.objects[name], black)
    wear(bpy.data.objects[BROWS], black)
    tree = face_tree(me, shape)
    hair()
    brows_and_lashes(tree, ball, float(np.median(r[ang < math.radians(60)])))
    # No drops of water stand on her, for good: three alone read as a piercing, an earring and a scar, forty small ones under
    # one low lantern as pockmarks and flies. The sheets of water and the hair stuck to her carry the wet.
    wear(bpy.data.objects[TEETH], plain("LAL_dis", (0.46, 0.42, 0.33), 0.28, 0.5, 0.2))
    wear(bpy.data.objects[FIBRES], plain("LAL_lif", (0.10, 0.028, 0.024), 0.34, 0.5))
    linen = plain("LAL_keten", (0.20, 0.205, 0.20), 0.8)
    for name in CLOTH:
        wear(bpy.data.objects[name], linen)
    gown()
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(out).resolve()))
    print("LAL giydi", round(time.time() - t), "s", flush=True)


LEFT_EYE = {}  # her left eye as dressed, before any turn


def mood(camera=None):
    """Her eye half rests: wide open it stared. She looks into the lens, at the visitor."""
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    rig.animation_data_clear()
    rig.pose.bones["lid.R"].rotation_euler = (math.radians(-6.5), 0, 0)
    if camera is not None:
        bpy.context.view_layer.update()
        eye, aim = rig.pose.bones["eye.R"], rig.pose.bones["Look.R"]
        aim.location = (0, 0, 0)  # from where the file aims it, not from the last view
        bpy.context.view_layer.update()
        at = rig.matrix_world @ eye.head
        far = (rig.matrix_world @ aim.head - at).length
        m = aim.matrix.copy()
        rest = (rig.matrix_world @ aim.head - at).normalized()
        to = (camera.matrix_world.translation - at).normalized()
        if rest.angle(to) > math.radians(30):  # eyes turn so far; past it she looks from the corner of her eye
            to = rest.slerp(to, math.radians(30) / rest.angle(to))
        m.translation = rig.matrix_world.inverted() @ (at + to * far)
        aim.matrix = m
    # her left eye has no bone of its own: it turns as the right one turns within the head
    left = bpy.data.objects.get("LAL_sol_goz")
    if left:
        bpy.context.view_layer.update()
        eb, hb = rig.pose.bones["eye.R"], rig.pose.bones["head"]
        turn = np.array(((hb.matrix @ hb.bone.matrix_local.inverted()).inverted() @ (eb.matrix @ eb.bone.matrix_local.inverted())).to_3x3())
        if left.name not in LEFT_EYE:
            p = np.empty(len(left.data.vertices) * 3, np.float32)
            left.data.vertices.foreach_get("co", p)
            LEFT_EYE[left.name] = p.reshape(-1, 3)
        p = LEFT_EYE[left.name]
        mid = (p.min(0) + p.max(0)) / 2
        left.data.vertices.foreach_set("co", (mid + (p - mid) @ turn.T).astype(np.float32).ravel())
        left.data.update()
        print("LAL sol goz donusu", np.round(np.degrees(np.arccos(np.clip((np.trace(turn) - 1) / 2, -1, 1))), 2), "derece", flush=True)


def spark(at, to, power=1.6, size=0.16):
    """The lantern's glass as her eyes alone mirror it: a wet eye without its light is a dead doll's. The lamp itself, six
    centimetres wide and two metres off, is a tenth of a millimetre on the cornea, and lost."""
    ob = lamp("LAL_goz_isigi", at, to, power, size, (1.0, 0.84, 0.66))
    ob.visible_camera = ob.visible_diffuse = False
    eyes = bpy.data.collections.new("LAL_gozler")
    for name in (EYE, "LAL_sol_goz"):
        eyes.objects.link(bpy.data.objects[name])
    ob.light_linking.receiver_collection = eyes
    # and the wide cold lights of the fog and the sky are kept off them: mirrored whole on the cornea, they turned her
    # brown eyes blue
    but = bpy.data.collections.new("LAL_goz_disi")
    for name in (EYE, "LAL_sol_goz"):
        but.objects.link(bpy.data.objects[name])
    for c in but.collection_objects:
        c.light_linking.link_state = "EXCLUDE"
    for cold in ("LAL_gece", "LAL_sis", "LAL_sis_kenar"):
        bpy.data.objects[cold].light_linking.receiver_collection = but
    return ob


def again():
    """Only the hairs anew, in a file already dressed."""
    me = bpy.data.objects[BODY].data
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.shape_keys.key_blocks["LAL_puruzsuz"].data.foreach_get("co", co)
    p = np.empty(len(bpy.data.objects[EYE].data.vertices) * 3, np.float32)
    bpy.data.objects[EYE].data.vertices.foreach_get("co", p)
    p = p.reshape(-1, 3)
    ball = (p.min(0) + p.max(0)) / 2
    tree = face_tree(me, co.reshape(-1, 3))
    face = np.load(source() / "models/lal_rig/lal_yuz.npz")
    MIRROR.update(rot=face["don"], pc=face["pc"], qc=face["qc"])
    hair()
    brows_and_lashes(tree, ball, float(np.median(np.linalg.norm(p - ball, axis=1))))


def lamp(name, at, to, power, size, colour):
    L = bpy.data.lights.new(name, "AREA")
    L.energy, L.size, L.color, L.shape = power, size, colour, "DISK"
    ob = bpy.data.objects.new(name, L)
    ob.location = at
    ob.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(ob)
    return ob


def light():
    """The game's night: the lantern the visitor holds, low and warm on her whole cheek; behind her the cold fog."""
    sc = bpy.context.scene
    for o in [o for o in sc.objects if o.type == "LIGHT" or o.name.startswith("KAM_lal")]:
        bpy.data.objects.remove(o)
    face = (0.0, -0.10, 1.50)
    # the visitor's lantern held up close under her face, 28 cm under her chin and 20 cm before it, under the middle line
    # of her leaning face, its flame small (its glass 6 cm): it lights her from below, as no living face is lit, the
    # undersides of her brows and nose bright, her forehead falling into the dark, the nose's shadow running up between
    # her eyes. What went wrong before: at his waist, or half a metre off, her forehead stayed nearly as bright as her
    # chin (the near chin and the far forehead must differ in distance, not only in angle); 14 cm before her it rose so
    # steeply that her cheeks hid her eyes from it, the whites darker than her skin; to one side the nose's shadow fell
    # over an eye, a brow or the cheek the water lay on, and that side read wide and flat.
    # An oil flame, some 2700 K: a deeper orange made all of her one tan and her bloodless lips a living peach
    lamp("LAL_fener", LANTERN, (0.0, -0.10, 1.52), 2.0, 0.06, (1.0, 0.74, 0.50)).visible_camera = False
    # the fog's light from behind her: further round, the water down the side of her nose mirrored it as a sheet
    lamp("LAL_sis", (0.45, 1.00, 1.95), face, 18.0, 3.0, (0.55, 0.70, 1.0))
    # no fog light from her left front: on the water over her left cheek it lay as a lilac-grey sheet, ash on half her face
    # the fog behind her draws her left cheek's edge cold; wide, as fog is: small, the water at the edge of her cheek
    # mirrored it as one hard bright line, and the cheek read as cling film
    lamp("LAL_sis_kenar", (0.42, 0.60, 1.58), face, 16.0, 1.8, (0.60, 0.72, 1.0))
    # the night sky over the path, a little cool light on all she turns towards us, some 7% of the lantern's: without it
    # the shadows of her nose and cheek fell to a saturated rust, and her face read as wax
    lamp("LAL_gece", (-1.20, -1.10, 1.60), face, 2.4, 2.5, (0.62, 0.75, 1.0))
    w = sc.world or bpy.data.worlds.new("LAL")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.010, 0.016, 0.026, 1), 0.6
    for name, at, to, lens in (("KAM_lal_portre", (-0.20, -1.12, 1.52), (0.004, -0.06, 1.508), 85), ("KAM_lal_goz", (-0.16, -0.60, 1.535), (-0.022, -0.10, 1.522), 110), ("KAM_lal_boy", (-0.5, -3.4, 1.25), (0, 0, 0.86), 60), ("KAM_lal_yan", (-0.86, -0.78, 1.47), (-0.03, -0.03, 1.36), 50), ("KAM_lal_arka", (0.30, 1.15, 1.42), (0.0, 0.0, 1.33), 50), ("KAM_lal_gogus", (-0.12, -1.05, 1.30), (-0.005, -0.03, 1.20), 50)):
        c = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        c.data.lens, c.data.clip_start = lens, 0.02
        c.location = at
        c.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(c)


def shoot(folder, views, percent, samples, engine="eevee"):
    """eevee for working views; cycles for the game's frames: light really passes under her skin and between the hairs."""
    sc = bpy.context.scene
    light()
    mood()
    if engine == "cycles":
        sc.render.engine = "CYCLES"
        cy = sc.cycles
        cy.device, cy.samples, cy.use_adaptive_sampling, cy.adaptive_threshold = "CPU", samples, True, 0.015
        cy.use_denoising, cy.denoiser = True, "OPENIMAGEDENOISE"
        cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transmission_bounces, cy.transparent_max_bounces = 10, 3, 4, 8, 24
        sc.cycles_curves.shape = "THICK"
    else:
        sc.render.engine = next(e for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT") if e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items or e == "BLENDER_EEVEE")
        ee = sc.eevee
        ee.taa_render_samples, ee.use_raytracing = samples, True
    sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = "AgX", "None", 0.0
    sc.render.hair_type, sc.render.hair_subdiv = os.environ.get("TEL", "STRIP"), 1
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "PNG", "RGB"
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1200, 1200, percent
    for view, name in views:
        t = time.time()
        sc.camera = bpy.data.objects["KAM_lal_" + view]
        mood(sc.camera)
        sc.render.filepath = str(Path(folder) / f"{name}.png")
        bpy.ops.render.render(write_still=True)
        print("CEKILDI", name, round(time.time() - t), "s", flush=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    if args[0] == "giydir":
        dress(args[1])
    else:
        if "--kil" in args:
            again()
            args.remove("--kil")
        flags = dict(a[2:].split("=", 1) for a in args if a.startswith("--"))
        shoot(args[1], [a.split("=", 1) for a in args[2:] if not a.startswith("--")], int(flags.get("olcek", 100)), int(flags.get("ornek", 48)), flags.get("motor", "eevee"))
