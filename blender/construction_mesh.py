"""Build reusable metre-based mesh components in an explicit scene."""
import bpy
from mathutils import Vector


def link_part(scene, name, vertices, faces, material=None, *, location=(0,0,0), rotation=(0,0,0), scan_meters=(1,1)):
    if len(scan_meters) != 2 or min(scan_meters) <= 0:
        raise ValueError("Positive physical scan dimensions required")
    mesh = bpy.data.meshes.new(name)
    try:
        mesh.from_pydata(vertices, [], faces)
        if mesh.validate(verbose=False):
            raise ValueError(f"Invalid source geometry: {name}")
        mesh.update()
        uv = mesh.uv_layers.new(name="MetricUV")
        sx,sy = scan_meters
        for polygon in mesh.polygons:
            # Project the actual component coordinates, never the normalized bounding box.
            axis = max(range(3), key=lambda i:abs(polygon.normal[i]))
            u,v = ((1,2),(0,2),(0,1))[axis]
            for index in polygon.loop_indices:
                point = mesh.vertices[mesh.loops[index].vertex_index].co
                uv.data[index].uv = (point[u]/sx,point[v]/sy)
        if material is not None:
            material.use_fake_user = True
            mesh.materials.append(material)
        obj = bpy.data.objects.new(name,mesh)
        scene.collection.objects.link(obj)
        obj.location = Vector(location)
        obj.rotation_euler = rotation
        return obj
    except Exception:
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
        raise
