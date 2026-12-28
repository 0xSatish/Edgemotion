"""Build reusable solid profiles. Run in Blender's Python, never in the render loop."""

import sys
from pathlib import Path

import bpy
import numpy as np

out = Path(sys.argv[-1])
bpy.ops.wm.read_factory_settings(use_empty=True)
profiles = {}


def solid(name, width, height, depth, corner, edge):
    # Round the silhouette independently of the much tighter edge break.
    v = []
    for angle in range(4):
        t = np.linspace(angle * np.pi / 2, (angle + 1) * np.pi / 2, 13)
        x = np.sign(np.cos(t[6])) * (width / 2 - corner)
        y = np.sign(np.sin(t[6])) * (height / 2 - corner)
        v.extend(zip(x + corner * np.cos(t), y + corner * np.sin(t)))
    n = len(v)
    pts = [(x, y, z) for z in (-depth / 2, depth / 2) for x, y in v]
    faces = [list(reversed(range(n))), list(range(n, 2 * n))]
    faces.extend((i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(pts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    for p in mesh.polygons:
        p.use_smooth = True
    m = obj.modifiers.new("Machined chamfer", "BEVEL")
    m.width = edge
    m.segments = 8
    m.limit_method = "ANGLE"
    m.angle_limit = 0.4
    m.harden_normals = True
    obj.modifiers.new("Surface continuity", "WEIGHTED_NORMAL")
    obj.location.x = 7 * len(profiles)
    deps = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(deps)
    geo = evaluated.to_mesh()
    geo.calc_loop_triangles()
    data = []
    for tri in geo.loop_triangles:
        for loop in tri.loops:
            p = geo.vertices[geo.loops[loop].vertex_index].co
            normal = geo.corner_normals[loop].vector
            data.append((*p, *normal, 0.5 + p.x / width, 0.5 - p.y / height))
    profiles[name] = np.array(data, dtype="f4")
    evaluated.to_mesh_clear()


solid("key", 1.54, 1.54, 0.44, 0.28, 0.105)
solid("flap", 1.34, 1.92, 0.20, 0.145, 0.048)
solid("case", 5.96, 2.51, 0.56, 0.32, 0.107)
solid("panel", 5.95, 3.94, 0.28, 0.26, 0.074)
solid("blade", 3.26, 6.7, 0.28, 0.22, 0.078)
solid("slip", 3.57, 4.44, 0.047, 0.065, 0.018)
solid("rail", 4.04, 0.56, 0.47, 0.19, 0.072)
np.savez_compressed(out, **profiles)
bpy.ops.wm.save_as_mainfile(filepath=str(out.with_suffix(".blend")), compress=True)
