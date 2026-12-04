"""Reusable scanned surface and prop materials; catalogue previews do not alter source files."""
import bpy


def scanned_material(name, maps, *, bump_distance=0.006, preview_limit=None, metallic=0.0, normal=False, box_meters=None):
    if box_meters is not None and (box_meters <= 0 or normal):
        raise ValueError("Box projection requires a positive scan width and height-based bump")
    material = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    material.use_fake_user = True
    tree = material.node_tree
    nodes, links = tree.nodes, tree.links
    principled = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
    # Rebuilding a named scan must not accumulate obsolete texture or bump nodes.
    for node in list(nodes):
        if node.type not in {"BSDF_PRINCIPLED", "OUTPUT_MATERIAL"}:
            nodes.remove(node)
    coordinate = None
    if box_meters is not None:
        geometry = nodes.new("ShaderNodeNewGeometry")
        scale = nodes.new("ShaderNodeVectorMath")
        scale.operation = "SCALE"
        scale.inputs["Scale"].default_value = 1.0 / box_meters
        links.new(geometry.outputs["Position"], scale.inputs[0])
        coordinate = scale.outputs["Vector"]
    principled.inputs["Metallic"].default_value = metallic
    principled.inputs["Roughness"].default_value = 0.8

    def tex(key):
        if key not in maps:
            return None
        image = bpy.data.images.load(str(maps[key]), check_existing=False)
        image.colorspace_settings.name = "sRGB" if key == "base" else "Non-Color"
        limit = max(preview_limit, 2048) if preview_limit and key == "opacity" else preview_limit
        if limit and max(image.size) > limit:
            scale = limit / max(image.size)
            image.scale(max(1, round(image.size[0]*scale)), max(1, round(image.size[1]*scale)))
        node = nodes.new("ShaderNodeTexImage")
        node.image = image
        node.label = key
        if coordinate is not None:
            node.projection = "BOX"
            node.projection_blend = 0.25
            links.new(coordinate, node.inputs["Vector"])
        return node

    if "base" not in maps:
        raise ValueError(f"Missing base colour for {name}")
    base = tex("base")
    links.new(base.outputs["Color"], principled.inputs["Base Color"])
    for key, socket in (("roughness", "Roughness"), ("metalness", "Metallic"), ("opacity", "Alpha")):
        node = tex(key)
        if node is not None:
            links.new(node.outputs["Color"], principled.inputs[socket])
    current_normal = None
    if normal and "normal" in maps:
        texture = tex("normal")
        node = nodes.new("ShaderNodeNormalMap")
        node.inputs["Strength"].default_value = 0.8
        links.new(texture.outputs["Color"], node.inputs["Color"])
        current_normal = node.outputs["Normal"]
    else:
        key = "bump" if "bump" in maps else "height"
        texture = tex(key)
        if texture is not None:
            node = nodes.new("ShaderNodeBump")
            node.inputs["Strength"].default_value = 0.8
            node.inputs["Distance"].default_value = bump_distance
            links.new(texture.outputs["Color"], node.inputs["Height"])
            current_normal = node.outputs["Normal"]
    if current_normal is not None:
        links.new(current_normal, principled.inputs["Normal"])
    return material
