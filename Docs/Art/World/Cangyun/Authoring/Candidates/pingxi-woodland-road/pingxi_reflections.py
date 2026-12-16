"""Bake the upward view from each water surface into a single sRGB panorama atlas."""

import math
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
import numpy as np
from mathutils import Vector
from walk_surfaces import daylight, pixels, write_rgb

ATLAS = "pingxi_reflections.png"
TILE = 256
COLUMNS, ROWS = 4, 2


def locations(scene):
    """One equidistant fisheye per jar or puddle. Keep the placement of the parent cottage."""
    probes = {}
    for obj in sorted(scene.objects, key=lambda ob: ob.name):
        if "water_centre" not in obj:
            continue
        if obj.type != "MESH" or obj.hide_render or not obj.active_material or not obj.active_material.get("walk_reflections"):
            raise ValueError(f"Unexpected water surface on {obj.name}")
        centre = obj.matrix_world @ Vector(obj["water_centre"])
        up = obj.matrix_world.to_3x3() @ Vector((0, 0, 1))
        highest = max((obj.matrix_world @ v.co).z for v in obj.data.vertices)
        if abs(centre.z - highest) > .00001 or (up - Vector((0, 0, 1))).length > .00001:
            raise ValueError(f"Probe off the waterline on {obj.name}")
        row, col = divmod(len(probes), COLUMNS)
        probes[obj.name] = ((col + .5) / COLUMNS, (row + .5) / ROWS), centre
    if len(probes) != ROWS * COLUMNS:
        raise ValueError("Expected four jars and four hollows")
    return probes


def capture(scene, camera, centre, path):
    camera.location = centre + Vector((0., 0., .006))
    scene.render.filepath = str(path)
    result = bpy.ops.render.render(scene=scene.name, write_still=True)
    if "FINISHED" not in result:
        raise RuntimeError(f"Cannot render the water probe at {centre}")
    image = bpy.data.images.load(str(path), check_existing=False)
    try:
        rgb = pixels(image)[:, :, :3]
        if rgb.shape != (TILE, TILE, 3) or not np.isfinite(rgb).all() or np.std(rgb) < .001:
            raise ValueError(f"Invalid water probe at {centre}")
        return rgb
    finally:
        bpy.data.images.remove(image)


def reflect(source, probes, target):
    """Keep camera and render settings private. No actor or screen buffer is required at runtime."""
    scene = source.copy()
    optics = bpy.data.cameras.new("Hemispherical reflection capture")
    camera = bpy.data.objects.new(optics.name, optics)
    try:
        scene.collection.objects.link(camera)
        scene.camera = camera
        optics.type = "PANO"
        optics.panorama_type = "FISHEYE_EQUIDISTANT"
        # Ten extra degrees beyond the horizon on either side protect the rim at small mip levels.
        optics.fisheye_fov = math.radians(200)
        optics.clip_start, optics.clip_end = .002, 1800.
        camera.rotation_euler = (math.pi, 0., 0.)
        scene.render.engine = "CYCLES"
        scene.render.resolution_x = scene.render.resolution_y = TILE
        scene.render.resolution_percentage = 100
        scene.render.use_persistent_data = True
        scene.render.image_settings.file_format = "OPEN_EXR"
        scene.render.image_settings.color_depth = "16"
        scene.cycles.samples = 32
        scene.cycles.adaptive_threshold = .041
        scene.cycles.max_bounces = 4
        scene.cycles.diffuse_bounces = 2
        scene.cycles.glossy_bounces = 2
        atlas = np.empty((ROWS * TILE, COLUMNS * TILE, 3), np.float32)
        with TemporaryDirectory(prefix="reflection-", dir=target) as staging:
            for index, (_, centre) in enumerate(probes.values()):
                # Blender rows start at the bottom, while Metal UVs here start at the top.
                row, col = divmod(index, COLUMNS)
                y, x = (ROWS - row - 1) * TILE, col * TILE
                image = capture(scene, camera, centre, Path(staging) / f"{index}.exr")
                atlas[y:y + TILE, x:x + TILE] = image
        write_rgb(target / ATLAS, daylight(atlas))
    finally:
        bpy.data.objects.remove(camera, do_unlink=True)
        bpy.data.cameras.remove(optics)
        bpy.data.scenes.remove(scene)
