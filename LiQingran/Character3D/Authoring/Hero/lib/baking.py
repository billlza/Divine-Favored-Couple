"""How Blender bakes the figure's skin and its iris (``stages/s40_bake.py``): the images a bake writes into and reads
back, the material each face bakes each map with, the frame its normal maps are baked in, the square the iris is baked
on, and the bake itself, on Cycles as ``scene.use_cycles`` sets it up. What is baked, at what size and in what colour
space, and how it is stored and described, is ``lib/bake.py``'s, in numpy. Import only inside Blender.
"""
import bpy
import numpy as np

from . import shading, skin, skinatlas, tangents
from . import scene as stage
from .paths import require

# What a face bakes into for a map that its texture set does not have (``bake_sets``): an image this many pixels
# square, which nothing reads.
SPARE = 8
# The attribute of the skin's vertices that holds the curvature mask (``bake.curvature_mask``), which its material
# (``mask_materials``) bakes.
CURVATURE = "curvature"


def material_for(map_, shader, masks):
    """The material a face bakes ``map_`` (``bake.MAPS``) with, from its slot's ``shader`` in its bake mode
    (``skin.worn``): the light its colour or its roughness gives, or its normal in the frame its mesh holds
    (``bake_frame``, ``shading.emitted_normal``); or, for a mask, a copy of that mask's own material of ``masks``
    (``mask_materials``), the same for every slot. A copy, which the bake is pointed at its texture from
    (``bake_into``)."""
    if map_.name == "base_color":
        return shading.emitted(shader, "Base Color")
    if map_.name == "roughness":
        return shading.emitted(shader, "Roughness")
    if map_.name == "normal":
        return shading.emitted_normal(shader)
    return masks[map_.name].copy()


def mask_materials(scale):
    """The materials the masks of ``bake.MAPS`` are baked with, by the map's name, for a face ``scale`` times life size
    (``Subject.sizes``): the occlusion within the folds (``skin.cavity_material``), the skin's thickness
    (``skin.thickness_material``) and the curvature the skin's vertices hold as CURVATURE."""
    curvature = shading.Graph("Curvature")
    return {"cavity": skin.cavity_material(scale), "thickness": skin.thickness_material(scale),
            "curvature": curvature.surface(curvature.emission(curvature.attribute(CURVATURE)))}


def bake_target(name, size, fill=(0.0, 0.0, 0.0)):
    """A float image ``size`` pixels square for a bake to write into, its values kept as they are baked (Non-Color), and
    the colour ``fill`` where nothing is baked."""
    image = bpy.data.images.new(name, size, size, alpha=False, float_buffer=True)
    image.colorspace_settings.name = "Non-Color"
    image.pixels.foreach_set(np.tile(np.array([*fill, 1.0], dtype=np.float32), size * size))
    return image


def bake_into(material, image):
    """Makes ``image`` what ``material`` bakes into: the active node of its tree, an Image Texture node of it."""
    node = material.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = image
    material.node_tree.nodes.active = node


def bake(scene, obj, margin, samples):
    """Bakes the light ``obj`` gives, alone, on Cycles as ``scene.use_cycles`` set it up, into what each of its materials bakes
    into (``bake_into``), which keeps what it held wherever nothing is baked (``bake_target``). A normal is baked so too,
    as light, in a frame of the bake's own (``bake_frame``, ``shading.emitted_normal``): Blender's bake of the normal
    takes it into a tangent frame it works out afresh each time, which is not the same to the bit, so that two bakes of
    one figure's normal maps differ in some pixel (journal, section 99). Each pixel takes ``samples`` samples spread over
    it, which smooth what varies within it, and every pixel within ``margin`` pixels of a face is filled by extending the
    pixels at the face's edge. Filled from the faces beside them across the edge instead, as Blender also can, some of
    those pixels come out a blend with the cleared image, a third as bright, which a mipmap would draw as a dark rim
    round every island: on the body's set at 512 pixels, 1,497 of them against 46 so (journal, section 98). An object
    with modifiers is refused: Cycles would bake the mesh they make, not the one its frame (``bake_frame``) and its mesh
    file are of. A bake that does not finish is an error."""
    require(not obj.modifiers, f"{obj.name} has the modifiers {[modifier.name for modifier in obj.modifiers]}: Cycles would bake "
                               "the mesh they make, not its own")
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = False
    settings = scene.render.bake
    settings.target, settings.margin, settings.margin_type, settings.use_clear = "IMAGE_TEXTURES", margin, "EXTEND", False
    settings.use_selected_to_active = False
    for other in scene.objects:
        other.select_set(other == obj)
    bpy.context.view_layer.objects.active = obj
    result = bpy.ops.object.bake(type="EMIT", uv_layer="UVMap")
    require(result == {"FINISHED"}, f"The bake of {obj.name} did not finish ({sorted(result)})")


def bake_sets(scene, obj, found, worn, targets, margin, samples):
    """Bakes the skin ``obj``, laid out in texture sets as ``found`` says (``skinatlas.bake_slots``), as ``bake`` bakes it:
    each face with a copy of the material ``worn`` makes for its slot (``worn(slot)``), into the image ``targets`` holds
    for its texture set, or into a SPARE image where ``targets`` holds none for it. The materials ``obj`` wore are taken
    off it."""
    pairs, index = skinatlas.bake_slots(found)
    spare = bake_target("Spare", SPARE)
    obj.data.materials.clear()
    for slot, texture_set in pairs:
        material = worn(slot)
        bake_into(material, targets.get(texture_set, spare))
        obj.data.materials.append(material)
    # Clearing the materials sets every face's to the first, so each face is given its own again.
    obj.data.polygons.foreach_set("material_index", index)
    bake(scene, obj, margin, samples)


def bake_square(scene, name, half, material, size, destination, margin, samples):
    """What ``material`` gives as light on a square ``2 * half`` across in the plane y = 0 of an object of its own, named
    ``name`` in ``destination``, centred on the object's origin and facing its -y, baked as ``bake`` bakes into an image
    ``size`` pixels square that the square fills: u along the object's +x and v along its +z. The iris is so baked
    across its eye's own frame, the eye's -y its optical axis (``eyes.build``, ``bake.description``). Returns what the
    image holds (``baked``)."""
    square = stage.mesh_object(name, [(-half, 0.0, -half), (half, 0.0, -half), (half, 0.0, half), (-half, 0.0, half)],
                               [0, 1, 2, 3], [0], destination, uv=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    image = bake_target(name, size)
    bake_into(material, image)
    square.data.materials.append(material)
    bake(scene, square, margin, samples)
    return baked(image)


def bake_frame(mesh):
    """The frame the normal maps of ``mesh`` are baked in, stored in its corners (``shading.corner_frame``): the
    triangles Blender splits its faces into, on which Cycles bakes and draws it, the normal it shades each corner with,
    and the tangent frame MikkTSpace gives them on its UV map (``tangents.frame``), from its points and UVs as Blender
    holds them. Returns the triangles, the normals and the frame, for the file the mesh is written to
    (``bake.write_mesh``)."""
    require("UVMap" in mesh.uv_layers, f"{mesh.name} has no UV map to frame its normal maps on")
    count = len(mesh.loops)
    points, corners = np.empty(3 * len(mesh.vertices), np.float32), np.empty(count, np.int32)
    uv, normal = np.empty(2 * count, np.float32), np.empty(3 * count, np.float32)
    mesh.vertices.foreach_get("co", points)
    mesh.loops.foreach_get("vertex_index", corners)
    mesh.uv_layers["UVMap"].uv.foreach_get("vector", uv)
    mesh.corner_normals.foreach_get("vector", normal)
    triangles = np.empty(3 * len(mesh.loop_triangles), np.int32)
    mesh.loop_triangles.foreach_get("loops", triangles)
    normal, triangles = normal.reshape(count, 3), triangles.reshape(-1, 3)
    frame = tangents.frame(points.reshape(-1, 3), corners, uv.reshape(count, 2), normal, triangles)
    shading.corner_frame(mesh, frame.tangent, normal, frame.sign)
    return triangles, normal, frame


def baked(image):
    """The values ``image`` holds, as floats (rows, columns, 4), the top row first: Blender keeps the bottom row first."""
    values = np.empty(image.size[0] * image.size[1] * 4, dtype=np.float32)
    image.pixels.foreach_get(values)
    return values.reshape(image.size[1], image.size[0], 4)[::-1].astype(np.float64)
