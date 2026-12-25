"""The one hour of the whole game: night, half-way between bright and black (user, 2026-12-19). The moon never works like a
lamp; a soft, even light from sky and fog keeps trunks, path, stones and roofs readable as shapes, and the visitor's oil
lamp, a lantern or a candle shows the detail."""
from pathlib import Path

LIB = Path(globals().get("KAYNAK_KOK") or r"C:\Users\tayla\Repos\Karasu-Konagi\kaynak")  # the one library, for this file and every one read after it
MOON_AZ, MOON_EL = 85.0, 23.5  # degrees: just right of the house as the visitor comes up, low in a break of the cloud
MOON, NIGHT, DEPTH, FOG_GLOW = 1.0, 0.11, 1.5, 18000.0  # the moon's own light, the sky's, how black the cloud is between its lit edges, the pale fog where the road goes in


def night_sky(sc):
    """A real overcast sky (Poly Haven kloofendal_overcast, 8K) taken down to night. A day photograph has
    no stars to hide; its brightest break in the cloud becomes the moon behind it."""
    nt = sc.world.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    turn = nt.nodes.new("ShaderNodeMapping")
    turn.inputs["Rotation"].default_value = (0, 0, math.radians(-29.5 - MOON_AZ))  # the break sits at u 0.582
    nt.links.new(tc.outputs["Generated"], turn.inputs[0])
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(
        str(LIB / "materials" / "kloofendal_overcast_puresky" / "kloofendal_overcast_puresky_8k.hdr"), check_existing=True)
    nt.links.new(turn.outputs[0], env.inputs[0])
    grey = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(env.outputs[0], grey.inputs[0])
    deep = nt.nodes.new("ShaderNodeMath")  # day cloud is flat (0.8 to 3): the power digs black between the lit edges
    deep.operation = "POWER"
    deep.inputs[1].default_value = DEPTH
    cap = nt.nodes.new("ShaderNodeMath")  # the sun's own pixels, raised to a power, whited out the whole frame
    cap.operation = "MINIMUM"
    cap.inputs[1].default_value = 6.5
    nt.links.new(grey.outputs[0], cap.inputs[0])
    nt.links.new(cap.outputs[0], deep.inputs[0])
    tint = nt.nodes.new("ShaderNodeMixRGB")
    tint.blend_type = "MULTIPLY"
    tint.inputs[0].default_value = 1.0
    tint.inputs[2].default_value = (0.62, 0.78, 1.0, 1)
    nt.links.new(deep.outputs[0], tint.inputs[1])
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = NIGHT
    nt.links.new(tint.outputs[0], bg.inputs[0])
    nt.links.new(bg.outputs[0], nt.nodes.new("ShaderNodeOutputWorld").inputs[0])
    moon = bpy.data.objects.get("AY")
    if moon:  # the light comes from where the sky is bright
        el, az = math.radians(MOON_EL + 5), math.radians(MOON_AZ)
        d = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
        moon.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        moon.data.energy = MOON
        moon.data.specular_factor = 0.15  # a clouded moon has no hard glint: it drew white lines along every wet edge
        moon.data.angle = math.radians(4)  # seen through cloud: soft edges


def build_night():
    """The night alone; on a scene that is already built it sets every strength anew."""
    night_sky(bpy.context.scene)
    glow = bpy.data.objects.get("SIS_aydinligi")
    if glow:
        glow.data.energy = FOG_GLOW


def moon_break(col, name, aim, power, wide, away=8.5, el=62):
    """Where the crowns leave a hole the night is a little paler on the ground: no round of light, only less dark."""
    az, el = math.radians(MOON_AZ), math.radians(el)
    light = bpy.data.lights.new(name, "SPOT")
    light.energy, light.color = power, (0.80, 0.885, 1.0)  # against a sky of (0.51, 0.69, 1): measured on four night photographs (docs/KAYNAKLAR.md)
    light.spot_size, light.spot_blend, light.shadow_soft_size = math.radians(wide), 1.0, 1.4
    light.specular_factor, light.volume_factor = 0.35, 0.0
    ob = bpy.data.objects.new(name, light)
    ob.location = Vector(aim) + Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))) * away
    ob.rotation_euler = (ob.location - Vector(aim)).to_track_quat("Z", "Y").to_euler()
    col.objects.link(ob)
    return ob


def hand_lamp(eye, to, watts=1800.0, ahead=0.5, aside=0.1, down=0.1):
    """The oil lamp the visitor holds up beside the eye, never in the picture itself: every shadow runs away from whoever
    looks. For cam["fener"]: place, strength against the lamp's own 30 W, colour, share of the fog (none: in this
    engine a lamp so close drew the fog's grid over the ferns)."""
    eye, to = Vector(eye), Vector(to)
    d = Vector((to.x - eye.x, to.y - eye.y, 0)).normalized()
    at = eye + d * ahead + Vector((d.y, -d.x, 0)) * aside - Vector((0, 0, down))
    return [*at, watts / 30.0, 1.0, 0.66, 0.38, 0.0]
