"""Shared D5 historical mineral trace over real photographed surfaces."""
import json

import bpy

from d5 import ortak


GROUP = "D5_FloodTrace"
LEVEL = "L4"
# The plan's highest stage entirely below the upper storey. This is the
# illustrative old stain, not the current lake or a surveyed 1974 water level.
STRENGTH = {
    "stone": (.90, .32),
    "flags": (.85, .40),
    "lime": (.80, .24),
    "inside_plaster": (.82, .25),
    "joinery": (.76, .19),
    "boards": (.76, .19),
    "earth": (.65, .22),
    "road": (.65, .20),
    "iron": (.65, .15),
}
FACADE_ROLES = {
    "D5_Facade_Lime": "lime",
    "D5_Facade_Earth": "earth",
    "D5_Facade_Hatil": "joinery",
}


def make_group(level, catalog):
    row = catalog["white_rough_plaster"]
    paths = {key: ortak.ROOT / row["maps"][key]["path"]
             for key in ("base", "height")}
    if not all(p.is_file() for p in paths.values()):
        raise RuntimeError("Indexed CC0 mineral surface is missing")
    tree = bpy.data.node_groups.new(GROUP, "ShaderNodeTree")
    state = bpy.app.driver_namespace[ortak.JOB]
    state["undo"].append(lambda: bpy.data.node_groups.remove(tree))
    for name, kind in (("Base Color", "NodeSocketColor"),
                       ("Roughness", "NodeSocketFloat"),
                       ("Metallic", "NodeSocketFloat"),
                       ("Band Strength", "NodeSocketFloat"),
                       ("Below Strength", "NodeSocketFloat")):
        tree.interface.new_socket(name=name, in_out="INPUT", socket_type=kind)
    for name, kind in (("Base Color", "NodeSocketColor"),
                       ("Roughness", "NodeSocketFloat"),
                       ("Metallic", "NodeSocketFloat")):
        tree.interface.new_socket(name=name, in_out="OUTPUT", socket_type=kind)

    def node(kind, label, x, y):
        n = tree.nodes.new(kind)
        n.label = label
        n.location = (x, y)
        return n

    def assign(value, target):
        if isinstance(value, (float, int)):
            target.default_value = value
        else:
            tree.links.new(value, target)

    def math_node(op, a, b, label, x, y):
        n = node("ShaderNodeMath", label, x, y)
        n.operation = op
        assign(a, n.inputs[0])
        if b is not None:
            assign(b, n.inputs[1])
        return n.outputs[0]

    source = node("NodeGroupInput", "Original photographic surface", -800, -500)
    output = node("NodeGroupOutput", "Mineral-stained surface", 1600, 200)
    geometry = node("ShaderNodeNewGeometry", "World position, metres", -1300, 300)
    separate = node("ShaderNodeSeparateXYZ", "One height in the entire house", -1080, 500)
    tree.links.new(geometry.outputs["Position"], separate.inputs[0])
    datum = node("ShaderNodeValue", "Historical L4 flood datum (m)", -1080, 720)
    datum.outputs[0].default_value = level
    delta = math_node("SUBTRACT", separate.outputs["Z"], datum.outputs[0],
                      "Height relative to flood datum", -850, 500)
    distance = math_node("ABSOLUTE", delta, None, "Distance to water line", -650, 610)

    # Real scan drives the irregular mineral edge; the centre remains exactly
    # horizontal. Full physical width is 20-40 mm, not a wavy painted stripe.
    color = node("ShaderNodeTexImage", "CC0 photographed mineral surface", -1050, -100)
    color.image = bpy.data.images.load(str(paths["base"]), check_existing=True)
    height = node("ShaderNodeTexImage", "CC0 photographed surface relief", -1050, -400)
    height.image = bpy.data.images.load(str(paths["height"]), check_existing=True)
    height.image.colorspace_settings.name = "Non-Color"
    for n in (color, height):
        n.projection = "BOX"
        n.projection_blend = .25
        tree.links.new(geometry.outputs["Position"], n.inputs["Vector"])
    intensity = node("ShaderNodeRGBToBW", "Photographed deposit variation", -810, -160)
    tree.links.new(height.outputs["Color"], intensity.inputs["Color"])
    grain = intensity.outputs[0]
    width = math_node("ADD", math_node("MULTIPLY", grain, .010,
                                       "Scan relief modulation", -800, 140), .010,
                      "10-20 mm each side", -600, 140)
    normalized = math_node("DIVIDE", distance, width, "Relative edge", -430, 610)
    edge = math_node("MAXIMUM", math_node("SUBTRACT", 1., normalized,
                                          "Feather within band", -230, 610), 0.,
                     "Zero outside the band", -30, 610)
    interrupted = math_node("MAXIMUM",
                           math_node("SUBTRACT", grain, .20, "Real breaks", -580, -120),
                           0., "Deposit gaps", -380, -120)
    broken = math_node("MINIMUM", math_node("MULTIPLY", interrupted, 2.0,
                                            "Partial coverage", -180, -120),
                       1., "Coverage limit", 20, -120)
    band = math_node("MULTIPLY",
                     math_node("MULTIPLY", edge, broken, "Irregular thin crust", 180, 550),
                     source.outputs["Band Strength"], "Material adhesion", 380, 550)
    lower = math_node("LESS_THAN", delta, 0., "Only below historical water level", -430, 300)
    below = math_node("MULTIPLY",
                      math_node("MULTIPLY", lower, broken, "Uneven pale deposits", 180, 300),
                      source.outputs["Below Strength"], "Submerged surface", 380, 300)
    alpha = math_node("MINIMUM",
                      math_node("ADD", band, below, "Total deposit", 580, 500),
                      .95, "Keep original grain", 780, 500)
    mix = node("ShaderNodeMixRGB", "Real mineral over original texture", 990, 500)
    tree.links.new(alpha, mix.inputs[0])
    tree.links.new(source.outputs["Base Color"], mix.inputs[1])
    tree.links.new(color.outputs["Color"], mix.inputs[2])
    tree.links.new(mix.outputs[0], output.inputs["Base Color"])
    remaining = math_node("SUBTRACT", 1., alpha, "Exposed original material", 970, 250)
    rough = math_node("ADD",
                      math_node("MULTIPLY", source.outputs["Roughness"], remaining,
                                "Original roughness", 1160, 250),
                      math_node("MULTIPLY", alpha, .91, "Powdery lime", 1160, 50),
                      "Matte where mineral remains", 1370, 250)
    metal = math_node("MULTIPLY", source.outputs["Metallic"], remaining,
                      "Dull covered iron", 1370, -100)
    tree.links.new(rough, output.inputs["Roughness"])
    tree.links.new(metal, output.inputs["Metallic"])
    tree["d5_level"] = LEVEL
    tree["d5_datum_m"] = level
    return tree


def steps(scene, log):
    if scene.get("d5_floodtrace") or bpy.data.node_groups.get(GROUP):
        raise RuntimeError("Historical flood group already present; do not stack it")
    if not scene.get("d5_texture_preview"):
        raise RuntimeError("Photographic surface draft required")
    if not (scene.get("d5_ground_contact") and scene.get("d5_shore_contact")
            and scene.get("d5_shore_refined")):
        raise RuntimeError("Saved shore refinement required")
    plan = ortak.read_plan()
    level = float(plan["su"]["seviyeler"][LEVEL])
    upper = min(float(r["doseme"]) for r in plan["mekanlar"] if r["kat"] == "ust")
    if not 0 < level < upper:
        raise RuntimeError("Historical trace must cross ground floor only")
    catalog = {r["id"]: r for r in json.loads(
        (ortak.ROOT / "kaynak/material-index.json").read_text(encoding="utf-8-sig"))}
    state = bpy.app.driver_namespace[ortak.JOB]
    state["view"].focus_camera("D5_02_taslik")
    yield "Taşlık · Su izinin ortak dünya kotu belirleniyor", None
    group = make_group(level, catalog)
    used = {slot.material for o in scene.objects if o.type == "MESH"
            for slot in o.material_slots if slot.material is not None}
    materials = []
    for mat in sorted(used, key=lambda m: m.name):
        role = mat.get("d5_surface_role") or FACADE_ROLES.get(mat.name)
        if role in STRENGTH:
            materials.append((mat, role))
    if not {"stone", "joinery", "flags"} <= {role for _, role in materials}:
        raise RuntimeError("Stone, floor and door materials must all use the datum")
    for i, (mat, role) in enumerate(materials):
        tree = mat.node_tree
        shaders = [n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"]
        if len(shaders) != 1:
            raise RuntimeError(f"Expected one Principled shader for {mat.name}")
        shader = shaders[0]
        active = tree.nodes.active
        group_node = tree.nodes.new("ShaderNodeGroup")
        group_node.node_tree = group
        group_node.label = "1974 su izi · ortak kot"
        group_node.location = (shader.location.x - 240, shader.location.y + 260)
        before = []
        def undo_material(t=tree, node=group_node, original=before, active_node=active):
            t.nodes.remove(node)
            for socket, values, sources in original:
                socket.default_value = values
                for link in sources:
                    t.links.new(link, socket)
            t.nodes.active = active_node
        state["undo"].append(undo_material)
        for key in ("Base Color", "Roughness", "Metallic"):
            target = shader.inputs[key]
            default = tuple(target.default_value) if key == "Base Color" else target.default_value
            original = tuple(link.from_socket for link in target.links)
            before.append((target, default, original))
            incoming = group_node.inputs[key]
            incoming.default_value = default
            for socket in original:
                tree.links.new(socket, incoming)
            tree.links.new(group_node.outputs[key], target)
        band, below = STRENGTH[role]
        group_node.inputs["Band Strength"].default_value = band
        group_node.inputs["Below Strength"].default_value = below
        tree.nodes.active = active
        log(f"FLOOD_MATERIAL {mat.name} role={role} band={band} below={below}")
        yield f"Taşlık · Mineral izi, gerçek malzeme {i+1}/{len(materials)}", None

    # Check the actual saved connections, not just the names of the nodes.
    for mat, role in materials:
        nodes = [n for n in mat.node_tree.nodes if n.type == "GROUP" and n.node_tree == group]
        if len(nodes) != 1 or not all(nodes[0].outputs[k].is_linked
                                      for k in ("Base Color", "Roughness", "Metallic")):
            raise RuntimeError(f"Missing shared connections: {mat.name}")
    scene["d5_floodtrace"] = json.dumps({
        "level": LEVEL, "datum_m": level, "band_width_m": [.02, .04],
        "materials": [m.name for m, _ in materials], "source": "white_rough_plaster",
        "status": "surface only; physical flakes, silt and moss remain",
    })
    state["undo"].append(lambda: scene.pop("d5_floodtrace", None))
    log(f"FLOOD_DATUM level={LEVEL} world_z={level:.3f} upper_floor={upper:.3f} "
        f"materials={len(materials)} full_width=0.020..0.040 m")
    yield "Taşlık · Taş, kapı ve döşemede tek kot; yüzey taslağı hazır", None
