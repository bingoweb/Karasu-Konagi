"""Render six neutral, diagnostic D5 stills in the visible Blender session."""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
for module in ("live_view","live_render"):
    sys.modules.pop(module,None)
from live_render import LiveRender

OUT=ROOT/"uretim/D5"
SCENE=bpy.context.scene


def measure_sky():
    path=ROOT/"kaynak/materials/qwantani_dusk_2_puresky/qwantani_dusk_2_puresky_4k.hdr"
    image=bpy.data.images.load(str(path),check_existing=False)
    try:
        w,h=image.size
        pixels=np.empty(w*h*4,dtype=np.float32)
        image.pixels.foreach_get(pixels)
        rgb=pixels.reshape(h,w,4)[:,:,:3]
        intensity=rgb[:,:,0]*0.2126+rgb[:,:,1]*0.7152+rgb[:,:,2]*0.0722
        y,x=np.unravel_index(intensity.argmax(),intensity.shape)
        u=(x+0.5)/w
        v=(y+0.5)/h
        azimuth=(270+(u-0.5)*360)%360
        elevation=(v-0.5)*180
        line=f"{w}x{h} peak azimuth={azimuth:.2f} elevation={elevation:.2f} luma={intensity[y,x]:.6f}"
        (ROOT/"var/agent/D5-sky-measure.txt").write_text(line+"\n",encoding="utf-8")
        print(line)
    finally:
        bpy.data.images.remove(image)


def light(name,kind):
    obj=SCENE.objects.get(name)
    if obj is None:
        data=bpy.data.lights.new(name,kind)
        obj=bpy.data.objects.new(name,data)
        SCENE.collection.objects.link(obj)
    return obj


def start():
    if bpy.app.background or SCENE.blendermcp_port!=9877 or SCENE.name!="D5_MeasuredClay":
        raise RuntimeError("The visible D5 measured scene is required")
    if any(bpy.app.is_job_running(j) for j in ("RENDER","OBJECT_BAKE")):
        raise RuntimeError("Another heavy job is running")
    round_number=json.loads((ROOT/"var/agent/blender-is.json").read_text(encoding="utf-8-sig"))["tur"]
    if type(round_number) is not int or round_number not in (1,2):
        raise RuntimeError("The D5 grey gate uses rounds 1 and 2 only")
    if SCENE.world is None:
        SCENE.world=bpy.data.worlds.new("D5_clay_diagnostic_world")
    bg=next(n for n in SCENE.world.node_tree.nodes if n.type=="BACKGROUND")
    bg.inputs["Color"].default_value=(0.48,0.48,0.48,1)
    bg.inputs["Strength"].default_value=0.65
    sun=light("D5_diagnostic_sun","SUN")
    sun.data.energy=1.4
    sun.data.angle=math.radians(18)
    sun.rotation_euler=Vector((0.65,0.50,-0.7)).to_track_quat("-Z","Y").to_euler()
    fill=light("D5_diagnostic_camera_fill","AREA")
    fill.data.shape="DISK"
    fill.data.size=0.8
    fill.data.energy=90
    SCENE.cycles.device="CPU"
    SCENE.cycles.use_denoising=True
    SCENE.cycles.adaptive_threshold=0.05
    SCENE.cycles.max_bounces=5
    SCENE.view_settings.view_transform="AgX"
    names=["01_avlu","02_taslik","03_sofa","04_basoda","05_lohusa","06_cihannuma"]
    def prepare(name):
        prefix="D5_"+name
        cameras=[o for o in SCENE.objects if o.type=="CAMERA"
                 and (o.name==prefix or o.name.startswith(prefix+"."))]
        if len(cameras)!=1:
            raise RuntimeError(f"Expected one active-scene camera for {name}: {len(cameras)}")
        cam=cameras[0]
        SCENE.camera=cam
        # Shape-only diagnostic illumination, not motivated production lighting.
        sun.hide_render=name!="01_avlu"
        fill.hide_render=name=="01_avlu"
        fill.location=cam.location+cam.rotation_euler.to_matrix()@Vector((0,0.08,0.07))
        fill.rotation_euler=cam.rotation_euler
        bpy.context.view_layer.update()
    prepare(names[0])
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"konak-kareler.blend"))
    tag=f"r{round_number}"
    frames=[(f"{tag}-{name.replace('_','-')}.png",1920,1080,12,name) for name in names]
    controller=LiveRender(SCENE,ROOT,"D5-"+tag,frames,prepare,
                          output_dir=OUT,label_prefix="D5")
    controller.start()
    return None


bpy.app.timers.register(start,first_interval=0.2)
print("D5 neutral preview series queued")
