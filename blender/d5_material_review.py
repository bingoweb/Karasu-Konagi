"""Visible full-HD material inspection; preserve the measured D5 film cameras."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
for module in ("live_view", "live_render"):
    sys.modules.pop(module, None)
from live_render import LiveRender
from live_view import LiveView, main_window

OUT = ROOT / "uretim/D5"
SCENE = bpy.context.scene


class MaterialReview(LiveRender):
    """Leave the verified render result visible; undo temporary light/camera."""
    def __init__(self, scene, review, view):
        self.original_camera = scene.camera
        self.original_world = scene.world
        self.original_lights = [(o, o.hide_render) for o in scene.objects if o.type == "LIGHT"]
        self.created = []
        self.review_world = None
        self.sky = None
        self.original_render = {k: getattr(scene.render, k) for k in (
            "engine", "resolution_x", "resolution_y", "resolution_percentage",
            "filepath", "use_file_extension")}
        self.original_image = (scene.render.image_settings.file_format,
                               scene.render.image_settings.color_mode)
        self.original_cycles = {k: getattr(scene.cycles, k) for k in (
            "device", "samples", "use_denoising", "adaptive_threshold", "max_bounces")}
        self.original_view = (scene.view_settings.view_transform, scene.view_settings.exposure)
        super().__init__(scene, ROOT, f"D5-materials-{review:02d}",
                         [(f"materials-{review:02d}-{view}.png", 1920, 1080, 48, view)],
                         self.prepare_review, display="SCREEN", output_dir=OUT,
                         label_prefix="D5 · Gerçek dokular")

    def prepare_review(self, view):
        scene = self.scene
        # A material-inspection camera, not one of the six fixed film frames.
        # Actual courtyard deck at z=.40; eye height 1.62 m.
        eye = Vector((-7.25, -9.85, 2.02))
        aim = Vector((6.9, -.2, 4.65))
        lens = 20.8
        if view == "cephe-detay":
            from d5 import ortak
            plan = ortak.read_plan()
            targets = ortak.plan_targets(plan)
            entry = next(e for e in ortak.ledger()["1"] if e["id"] == "K1-6")
            site = entry["patches"][0]
            wall = targets[site["wall_id"]][1]
            a, b = Vector(wall["a"]), Vector(wall["b"])
            u = (b-a).normalized()
            n = Vector((-u.y,u.x))*site["side"]
            s,z = site["offset_m"]
            c = a+u*s+n*(wall["kalinlik"]/2)
            aim = Vector((*c,z))
            eye = aim+Vector((*n,0))*1.38+Vector((*u,0))*.23+Vector((0,0,.11))
            lens = 36
        elif view == "temel-detay":
            # Diagnostic eye on the lower old road; the bank and foundation
            # are visible together without moving the six film cameras.
            eye = Vector((-6.5,-17.5,-.84))
            aim = Vector((11.,-11.4,1.6))
            lens = 20.8
        elif view == "taslik":
            # Inspect the shared flood trace from the measured second eye.
            # The dusk sky and sun enter only through the actual openings.
            original = scene.objects.get("D5_02_taslik")
            if original is None or original.type != "CAMERA":
                raise RuntimeError("Measured stone-hall camera missing")
            eye = original.matrix_world.translation.copy()
            aim = eye + original.matrix_world.to_quaternion() @ Vector((0., 0., -1.))
            lens = original.data.lens
        data = bpy.data.cameras.new("D5_MaterialReviewCamera")
        data.lens = lens
        data.sensor_height = 24
        data.sensor_fit = "VERTICAL"
        camera = bpy.data.objects.new("D5_MaterialReviewCamera", data)
        scene.collection.objects.link(camera)
        camera.location = eye
        camera.rotation_euler = (aim-eye).to_track_quat("-Z", "Y").to_euler()
        self.created.append(camera)
        scene.camera = camera
        # Use the already indexed real dusk sky and the measured direction.
        path = ROOT / "kaynak/materials/kiara_9_dusk/kiara_9_dusk_4k.hdr"
        if not path.is_file():
            raise RuntimeError("Indexed dusk sky is missing")
        self.sky = bpy.data.images.load(str(path), check_existing=False)
        world = bpy.data.worlds.new("D5_MaterialReviewWorld")
        self.review_world = world
        world.use_nodes = True
        tree = world.node_tree
        nodes = tree.nodes
        nodes.clear()
        coord = nodes.new("ShaderNodeTexCoord")
        mapping = nodes.new("ShaderNodeMapping")
        # The environment sampling vector rotates opposite the visible sky.
        mapping.inputs["Rotation"].default_value.z = math.radians(-69.6)
        env = nodes.new("ShaderNodeTexEnvironment")
        env.image = self.sky
        background = nodes.new("ShaderNodeBackground")
        background.inputs["Strength"].default_value = .8
        output = nodes.new("ShaderNodeOutputWorld")
        tree.links.new(coord.outputs["Generated"], mapping.inputs["Vector"])
        tree.links.new(mapping.outputs["Vector"], env.inputs["Vector"])
        tree.links.new(env.outputs["Color"], background.inputs["Color"])
        tree.links.new(background.outputs[0], output.inputs["Surface"])
        scene.world = world
        for obj, _hidden in self.original_lights:
            obj.hide_render = True
        sun_data = bpy.data.lights.new("D5_MaterialReviewSun", "SUN")
        sun_data.energy = 2.1
        sun_data.angle = math.radians(.7)
        sun_data.color = (1., .58, .34)
        sun = bpy.data.objects.new("D5_MaterialReviewSun", sun_data)
        scene.collection.objects.link(sun)
        self.created.append(sun)
        az, el = math.radians(240), math.radians(3)
        toward_sun = Vector((math.sin(az)*math.cos(el), math.cos(az)*math.cos(el), math.sin(el)))
        sun.rotation_euler = (-toward_sun).to_track_quat("-Z", "Y").to_euler()
        if view == "taslik":
            self.hall_apertures()
        scene.cycles.use_denoising = True
        scene.cycles.adaptive_threshold = .025
        scene.cycles.max_bounces = 7
        scene.view_settings.view_transform = "AgX"
        # Keep the aperture-only lighting unchanged. Review 11 was too dark
        # to judge surface detail, so expose the interior inspection higher.
        scene.view_settings.exposure = 2.0 if view == "taslik" else 0.25
        bpy.context.view_layer.update()
        self.log("Photographic PBR material review only; all six film camera transforms unchanged.")
        self.log(f"Eye={tuple(eye)} aim={tuple(aim)} sun=240deg/3deg")

    def hall_apertures(self):
        """Only admitted sky at the two physical apertures; no camera fill."""
        from d5 import ortak
        plan = ortak.read_plan()
        targets = ortak.plan_targets(plan)
        entry = next(e for e in ortak.ledger()["2"] if e["id"] == "K2-7")
        room_id = entry["yer"]["plan_id"]
        room = targets[room_id][1]
        openings = [o for o in plan["acikliklar"] if room_id in o["mekanlar"]
                    and any(r is None or not targets[r][1]["ic"]
                            for r in o["mekanlar"])]
        if sorted(o["tur"] for o in openings) != ["kapi", "mazgal"]:
            raise RuntimeError("Expected exactly the hall door and mazgal")
        interior = Vector(tuple(sum(p[j] for p in room["cokgen"])/len(room["cokgen"])
                                for j in range(2)))
        bpy.context.view_layer.update()
        depsgraph = bpy.context.evaluated_depsgraph_get()
        count = 0
        for aperture in openings:
            wall = targets[aperture["duvar"]][1]
            a,b = Vector(wall["a"]), Vector(wall["b"])
            u = (b-a).normalized()
            n = Vector((-u.y,u.x))
            center = a+u*aperture["merkez"]
            if n.dot(interior-center) < 0:
                n = -n
            inward = Vector((*n,0.))
            # Match the existing clay leaf slit and central iron bar.
            if aperture["tur"] == "kapi":
                rects = [(.0425,.115,aperture["yukseklik"]-.15)]
            else:
                width=(aperture["genislik"]-.07-.025)/2
                rects=[(s*(width/2+.0125),width-.008,aperture["yukseklik"]-.09)
                       for s in (-1,1)]
            for i,(offset,width,height) in enumerate(rects):
                pos = center+u*offset+n*(wall["kalinlik"]/2+.008)
                loc = Vector((*pos,aperture["esik"]+aperture["yukseklik"]/2))
                hit,_,_,_,obj,_=self.scene.ray_cast(depsgraph,loc,-inward,
                    distance=wall["kalinlik"]+.04)
                if hit:
                    self.log(f"APERTURE_BLOCKED {aperture['id']} {i} by {obj.name}")
                    continue
                data = bpy.data.lights.new(f"D5_Admitted_{aperture['id']}_{i}","AREA")
                data.shape = "RECTANGLE"
                data.size = width
                data.size_y = height
                data.energy = width*height*45.
                data.color = (.68,.81,1.)
                obj = bpy.data.objects.new(data.name,data)
                self.scene.collection.objects.link(obj)
                self.created.append(obj)
                obj.location = loc
                obj.rotation_euler = inward.to_track_quat("-Z","Y").to_euler()
                count += 1
                self.log(f"APERTURE_LIGHT {aperture['id']} {i} {width:.3f}x{height:.3f} m {data.energy:.3f} W")
        if not count:
            raise RuntimeError("Both physical light openings are obstructed")

    def next_frame(self):
        if self.current is not None and self.finished == "complete":
            self.label.update("D5 · Gerçek kaplamaların renderı tamamlandı")
            self.cleanup(0)
            return None
        return super().next_frame()

    def cleanup(self, code):
        try:
            scene = self.scene
            scene.camera = self.original_camera
            scene.world = self.original_world
            for obj, hidden in self.original_lights:
                obj.hide_render = hidden
            for obj in reversed(self.created):
                data = obj.data
                typ = obj.type
                bpy.data.objects.remove(obj, do_unlink=True)
                if data.users == 0:
                    (bpy.data.cameras if typ == "CAMERA" else bpy.data.lights).remove(data)
            if self.review_world and self.review_world.users == 0:
                bpy.data.worlds.remove(self.review_world)
            if self.sky and self.sky.users == 0:
                bpy.data.images.remove(self.sky)
            for key, value in self.original_render.items():
                setattr(scene.render, key, value)
            scene.render.image_settings.file_format, scene.render.image_settings.color_mode = self.original_image
            for key, value in self.original_cycles.items():
                setattr(scene.cycles, key, value)
            scene.view_settings.view_transform, scene.view_settings.exposure = self.original_view
            self.log("Temporary camera and light restored; saved working scene unchanged.")
        except Exception as exc:
            self.log(f"RESTORE_ERROR:{exc}")
            code = 1
        finally:
            super().cleanup(code)


def start():
    if bpy.app.background or SCENE.blendermcp_port != 9877 or SCENE.name != "D5_MeasuredClay":
        raise RuntimeError("Visible owned D5 session required")
    if not SCENE.get("d5_texture_preview"):
        raise RuntimeError("Saved real surface draft required")
    if any(bpy.app.is_job_running(j) for j in ("RENDER", "OBJECT_BAKE")):
        raise RuntimeError("Another heavy job is running")
    settings=json.loads((ROOT/"var/agent/blender-is.json").read_text(encoding="utf-8-sig"))
    review=settings.get("review",1)
    view=settings.get("view","avlu")
    if view not in {"avlu","cephe-detay","temel-detay","taslik"}:
        raise RuntimeError("Unknown material review view")
    if type(review) is not int or not 1<=review<=999:
        raise RuntimeError("Review number must be a positive integer")
    if (OUT / f"materials-{review:02d}-{view}.png").exists():
        raise RuntimeError("Review output already exists; use a new inspection identifier")
    # Save only the working model, before temporary render objects exist.
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "konak-kareler.blend"))
    MaterialReview(SCENE,review,view).start()
    return None


bpy.app.timers.register(start, first_interval=.2)
print("D5 full-HD material review queued in visible Blender")
