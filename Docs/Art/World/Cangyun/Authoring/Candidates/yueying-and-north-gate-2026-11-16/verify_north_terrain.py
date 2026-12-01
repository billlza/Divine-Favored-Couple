"""Check the sculpted path and which landforms the review camera actually sees."""

from collections import Counter

import bpy
from mathutils import Vector
import numpy as np

from landscape import ground_at, require, terrain_tree
from north_surfaces import SNOW_ATTR


def path_contacts(terrain, ruins):
    slabs = [obj for obj in ruins if obj.get("asset_role") == "trail_flagstone"]
    require(len(slabs) > 55, "The path lacks individually sculpted slabs")
    ground = terrain_tree([terrain]).tree
    relief, snow = [], []
    for slab in slabs:
        points = [slab.matrix_world @ vertex.co for vertex in slab.data.vertices]
        center = sum(points, Vector()) / len(points)
        x, y = center.xy
        grade = ground_at(ground, x, y)
        surface = terrain_tree([slab]).tree
        top, _, _, _ = surface.ray_cast(Vector((x, y, grade + 1)), Vector((0, 0, -1)), 2)
        buried, _, _, _ = surface.ray_cast(Vector((x, y, grade - 1)), Vector((0, 0, 1)), 2)
        require(top is not None and buried is not None and buried.z < grade - .06,
                f"Flagstone above the moraine: {slab.name}")
        require(.015 < top.z - grade < .18, f"Flagstone relief outside the worn trail: {slab.name}")
        relief.append(top.z - grade)
        snow.extend(value.value for value in slab.data.attributes[SNOW_ATTR].data)
    require(min(snow) < .31 < .62 < max(snow), "The trail lacks distinct exposed stone and snow coverage")
    gravel = bpy.data.objects["Trail scree sorted by meltwater and prevailing wind"]
    require(len(gravel.data.polygons) > 4000, "Missing chipped gravel between the pavers")
    return {"embedded_slabs": len(slabs), "median_exposed_height_m": round(float(np.median(relief)), 4),
            "scree_faces": len(gravel.data.polygons), "snow_weight_extrema": [round(min(snow), 3), round(max(snow), 3)]}


def camera_hits(scene, regions):
    camera = scene.camera
    frame = camera.data.view_frame(scene=scene)
    left, right = min(v.x for v in frame), max(v.x for v in frame)
    lower, upper = min(v.y for v in frame), max(v.y for v in frame)
    origin = camera.matrix_world.translation
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for x0, x1, y0, y1 in regions:
        for y in np.linspace(y0, y1, 64):
            for x in np.linspace(x0, x1, 79):
                p = Vector((left + (right - left) * x, upper + (lower - upper) * y, frame[0].z))
                ray = (camera.matrix_world @ p - origin).normalized()
                hit, position, _, _, obj, _ = scene.ray_cast(depsgraph, origin, ray, distance=camera.data.clip_end)
                if hit:
                    yield obj, (position - origin).length


def terrain_in_frame():
    scene = bpy.context.scene
    ranges = bpy.data.collections["Ridges at four distances beyond the gate"].objects
    require(len(ranges) == 4, "Missing a physical range beyond the gate")
    distances = {obj.name: [] for obj in ranges}
    for obj, depth in camera_hits(scene, ((.41, .62, .22, .50),)):
        if obj.name in distances:
            distances[obj.name].append(depth)
    require(all(len(hits) >= 15 for hits in distances.values()), "One or more mountain ranges are hidden in the review frame")
    mountains = sorted(
        ({"range": name, "sample_hits": len(depths), "median_distance_m": round(float(np.median(depths)), 1)}
         for name, depths in distances.items()),
        key=lambda row: row["median_distance_m"],
    )
    for front, back in zip(mountains, mountains[1:]):
        require(back["median_distance_m"] - front["median_distance_m"] > 180, "The mountain layers lack depth separation")
    cliffs = Counter(
        obj.name.split()[0] for obj, _ in camera_hits(scene, ((0, .27, .03, .48), (.73, 1, .03, .48)))
        if "cleaved escarpment ledge" in obj.name
    )
    require(cliffs["West"] >= 15 and cliffs["East"] >= 15, "An escarpment's sculpted layers are missing from the review shot")
    return {"visible_range_depths": mountains, "escarpment_camera_hits": dict(sorted(cliffs.items()))}
