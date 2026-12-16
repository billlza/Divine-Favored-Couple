"""Blender scene helpers shared by the hero stages. Import only inside Blender."""
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import views
from .paths import require

# What Cycles is run on: the local GPU through Metal, which renders every picture, or the CPU, which bakes (journal,
# 2026-11-22, section 83; ``lib/baking.py``).
DEVICES = ("METAL", "CPU")


def new_scene(name):
    """Start from an empty file so nothing from a previous build can leak in."""
    require(bpy.app.background, "Hero stages run in a background Blender process")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = name
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    return scene


def collection(name, parent=None):
    result = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(result)
    return result


def mesh_object(name, points, loop_vertices, loop_starts, destination, uv=None, smooth=True):
    """Create a mesh from flat polygon arrays. ``uv`` is per-loop (L, 2). Every face is shaded smooth, or flat if not
    ``smooth``; either is set, as Blender 5.2 makes the faces of a new mesh smooth."""
    points = np.asarray(points, dtype=np.float32)
    loop_vertices = np.asarray(loop_vertices, dtype=np.int32)
    loop_starts = np.asarray(loop_starts, dtype=np.int32)
    loop_totals = np.diff(np.append(loop_starts, len(loop_vertices))).astype(np.int32)
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(points))
    mesh.vertices.foreach_set("co", points.ravel())
    mesh.loops.add(len(loop_vertices))
    mesh.loops.foreach_set("vertex_index", loop_vertices)
    mesh.polygons.add(len(loop_starts))
    mesh.polygons.foreach_set("loop_start", loop_starts)
    mesh.polygons.foreach_set("loop_total", loop_totals)
    if uv is not None:
        layer = mesh.uv_layers.new(name="UVMap")
        layer.uv.foreach_set("vector", np.asarray(uv, dtype=np.float32).ravel())
    mesh.update(calc_edges=True)
    problems = mesh.validate(verbose=False)
    require(not problems, f"Mesh {name} needed repair; the source arrays are inconsistent")
    mesh.polygons.foreach_set("use_smooth", np.full(len(loop_starts), smooth, dtype=bool))
    result = bpy.data.objects.new(name, mesh)
    destination.objects.link(result)
    return result


def set_points(obj, points):
    """Write vertex positions to the mesh."""
    points = np.asarray(points, dtype=np.float32)
    target = obj.data.vertices
    require(len(target) == len(points), f"{obj.name} expects {len(target)} points, got {len(points)}")
    target.foreach_set("co", points.ravel())
    obj.data.update()


def principled(name, color, roughness=0.5, **inputs):
    # A new material holds a node tree with a Principled BSDF and its output; Blender 5 deprecates ``use_nodes``.
    material = bpy.data.materials.new(name)
    shader = material.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*color, 1.0)
    shader.inputs["Roughness"].default_value = roughness
    for key, value in inputs.items():
        shader.inputs[key].default_value = value
    return material


def assign(obj, material):
    obj.data.materials.clear()
    obj.data.materials.append(material)


def look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def camera(name, location, target, destination, lens=85.0, roll=0.0):
    """A camera at ``location`` looking at ``target``, its ``lens`` on a sensor ``views.SENSOR`` high; ``roll`` radians
    turn the picture clockwise about its centre.

    Its picture has the axes that ``views.axes`` gives, so what is worked out from those numbers is what it renders.
    """
    data = bpy.data.cameras.new(name)
    result = bpy.data.objects.new(name, data)
    destination.objects.link(result)
    _aim(result, location, target, roll)
    data.sensor_fit = "VERTICAL"
    data.sensor_height = views.SENSOR
    data.lens = lens
    data.clip_start, data.clip_end = 0.01, 50.0
    return result


def orthographic(name, flat, destination):
    """An orthographic camera made from ``flat`` (``views.Flat``): where it stands, looking at its target, with its
    picture upright and as many metres high as it holds, whatever the picture's shape, as ``views.flat_projected``
    draws it.

    Its picture has the axes that ``views.axes`` gives, as ``camera``'s has. Fitted to the sensor's height, Blender's
    orthographic scale is the picture's height, in a picture wider than tall as in one taller than wide.
    """
    data = bpy.data.cameras.new(name)
    result = bpy.data.objects.new(name, data)
    destination.objects.link(result)
    _aim(result, flat.position, flat.target, 0.0)
    data.type = "ORTHO"
    data.sensor_fit = "VERTICAL"
    data.ortho_scale = flat.height
    data.clip_start, data.clip_end = 0.01, 50.0
    return result


def _aim(camera, location, target, roll):
    """Stands ``camera`` at ``location`` looking at ``target``, its picture turned ``roll`` radians clockwise, with the
    axes ``views.axes`` gives."""
    right, up, forward = views.axes(location, target, roll)
    camera.location = location
    # A camera looks along its own -Z, with +Y up in its picture and +X to its right.
    camera.rotation_euler = Matrix(np.stack([right, up, -forward], axis=1).tolist()).to_euler()


def cameras(scale, destination, table):
    """A camera for each view of ``table`` (``views.VIEWS`` or ``views.FIGURE``), by its name, for a head ``scale`` times
    life size (``views.placed``)."""
    made = {}
    for name, view in table.items():
        position, target = views.placed(view, scale)
        made[name] = camera(name, tuple(position), tuple(target), destination, lens=view.lens, roll=math.radians(view.roll))
    return made


def area_light(name, location, target, destination, power, size, color=(1.0, 1.0, 1.0), spread=math.pi):
    data = bpy.data.lights.new(name, "AREA")
    data.shape = "DISK"
    data.size = size
    data.energy = power
    data.color = color
    data.spread = spread
    result = bpy.data.objects.new(name, data)
    destination.objects.link(result)
    result.location = location
    look_at(result, target)
    return result


def world_color(scene, color, strength=1.0):
    # A new world holds a node tree with a Background and its output.
    world = bpy.data.worlds.new("Backdrop")
    background = world.node_tree.nodes["Background"]
    background.inputs["Color"].default_value = (*color, 1.0)
    background.inputs["Strength"].default_value = strength
    scene.world = world
    return world


def use_cycles(scene, device, samples=96, width=900, height=1100, threshold=0.02):
    """Cycles on ``device``, one of DEVICES, with the denoiser on: "METAL" the local GPU, every device of it and nothing
    else, and "CPU" the processor, which Cycles uses without asking the preferences. Any other device is refused.

    Every image is read whole, as the file holds it, and nothing is written beside it: Blender 5.2's texture cache, on
    for a new scene, would read an image's tiles at the resolution a render asks for from a tiled copy of it, which it
    can be set to make beside the image, in a product's folder among others (journal, section 103)."""
    require(device in DEVICES, f"Cycles is run on {' or '.join(DEVICES)}, not on {device!r}")
    if device == "METAL":
        preferences = bpy.context.preferences.addons["cycles"].preferences
        preferences.compute_device_type = "METAL"
        preferences.refresh_devices()
        for found in preferences.devices:
            found.use = found.type == "METAL"
        require(any(found.use for found in preferences.devices), "Cycles Metal device is unavailable")
    scene.render.engine = "CYCLES"
    scene.render.use_texture_cache, scene.render.use_auto_generate_texture_cache = False, False
    scene.cycles.device = "GPU" if device == "METAL" else "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = threshold
    scene.cycles.use_denoising = True
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"


def clay(objects):
    """Replaces every material of each of ``objects`` with one matt grey, to judge the form alone."""
    material = principled("Clay", (0.55, 0.55, 0.55), roughness=0.6)
    for obj in objects:
        obj.data.materials.clear()
        obj.data.materials.append(material)


def render(scene, view, path):
    """Render ``view`` to the image ``path``, replacing any image there. A render that writes nothing is an error."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # An image left by an earlier run must not pass for this one's.
    path.unlink(missing_ok=True)
    scene.camera = view
    scene.render.filepath = str(path)
    result = bpy.ops.render.render(write_still=True)
    require(result == {"FINISHED"} and path.is_file(), f"Render did not produce {path} ({sorted(result)})")
    return path
