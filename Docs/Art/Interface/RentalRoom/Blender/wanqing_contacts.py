"""Small contact shadows for real-time playback. Fit outdoor receivers to the actual mud mesh."""

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from wanqing_layout import BED_HIDE, FLOOR, TABLE_LEVEL
from wanqing_rubble import NAME as RUBBLE
from wanqing_seepage import FLOOR as CLAY_LEVEL
from wanqing_wolves import paw_centres
from workshop import MAT, material, mesh


def vignette(folder):
    """A compact alpha falloff to keep the unshadowed corners clear, even through the fog."""
    name = "Soft contact"
    material(name, (1, 1, 1))
    tree = MAT[name].node_tree
    size = 128
    line = (np.arange(size, dtype=np.float32) + .5) / size * 2 - 1
    radius_squared = line[None, :] ** 2 + line[:, None] ** 2
    opacity = .79 * np.clip(1 - radius_squared, 0, 1) ** 2
    rgba = np.ones((size, size, 4), np.float32)
    rgba[:, :, :3] = (.004, .005, .006)
    rgba[:, :, 3] = opacity
    image = bpy.data.images.new("WanqingContact.png", size, size, alpha=True)
    image.alpha_mode = "STRAIGHT"
    image.pixels.foreach_set(rgba.ravel())
    image.filepath_raw = str(folder / image.name)
    image.file_format = "PNG"
    image.save()
    image.pack()
    base = tree.nodes.new("ShaderNodeTexImage")
    base.image = image
    shader = tree.nodes["Principled BSDF"]
    tree.links.new(base.outputs["Color"], shader.inputs["Base Color"])
    tree.links.new(base.outputs["Alpha"], shader.inputs["Alpha"])


def receiver(parent, centre, radius, *, height=None):
    """All arguments are parent-relative. A sloping surface needs more than the four corners."""
    n = 1 if height is None else 8
    verts, faces, uv = [], [], []
    for j in range(n + 1):
        for i in range(n + 1):
            x = centre[0] + radius[0] * (2 * i / n - 1)
            y = centre[1] + radius[1] * (2 * j / n - 1)
            z = centre[2] if height is None else height(x, y)
            verts.append((x, y, z))
            uv.append((i / n, j / n))
            if i and j:
                k = len(verts) - 1
                faces.append((k - n - 2, k - n - 1, k, k - 1))
    obj = mesh("Contact falloff", verts, faces, "Soft contact", parent)
    layer = obj.data.uv_layers.new(name="Contact")
    layer.uv.foreach_set("vector", np.asarray(uv, np.float32)[np.ravel(faces)].ravel())
    return obj


def footprint(parent, centre, size, feather):
    """Extend the centre of the same radial shadow across a rectangular object's footprint."""
    from surface_image import chart

    def axis(length):
        if not 0 < feather < length:
            raise ValueError("Contact falloff must be smaller than the footprint")
        inside = length / 2 - .34 * feather
        outside = inside + feather
        return ((-outside, 0), (-inside, .5), (inside, .5), (outside, 1))

    points, faces, uv = [], [], []
    for j, (y, v) in enumerate(axis(size[1])):
        for i, (x, u) in enumerate(axis(size[0])):
            points.append((x, y, 0))
            uv.append((u, v))
            if i and j:
                k = len(points) - 1
                faces.append((k - 5, k - 4, k, k - 1))
    return chart(mesh("Contact falloff", points, faces, "Soft contact", parent, loc=centre), uv, "Contact")


def paws(root, terrain):
    """Each planted foot has a soft contact, with a broader falloff below the whole animal."""
    world = root.matrix_world
    inverse = world.inverted()

    def level(x, y):
        p = world @ Vector((x, y, 1.25))
        hit = terrain.ray_cast(p, Vector((0, 0, -1)), 3.0)[0]
        if hit is None:
            raise ValueError(f"{root.name} stands beyond the forest floor")
        return (inverse @ hit).z + .005

    receiver(root, (0, 0, 0), (.431, .761), height=level)
    for pad in paw_centres(root):
        receiver(root, pad, (.126, .181), height=level)


def place_settings(stage):
    from wanqing_chopsticks import CHANNEL, LENGTH

    meal = stage.objects["HotMeal"]
    if abs(meal.location.z - TABLE_LEVEL) > .00001:
        raise ValueError("Meal contact plane missed the tabletop")
    for dish in ("Rice bowl", "Small bowl", "Duck plate", "Chicken plate", "Fish platter"):
        plate = stage.objects[dish]
        reach = .116 if "bowl" in dish else .103
        shade = receiver(meal, (0, 0, 0), (reach * plate.scale.x, reach * plate.scale.y))
        shade.location = plate.location + Vector((0, 0, .00051))
        shade.rotation_euler = plate.rotation_euler
    cloth = stage.objects["Square napkin"]
    shadow = footprint(meal, (cloth.location.x, cloth.location.y, .00036), (.152, .153), .019)
    shadow.rotation_euler = cloth.rotation_euler
    cradle = stage.objects["Chopstick rest"]
    footprint(meal, (cradle.location.x, cradle.location.y, .00021), (.016, .047), .011)
    # Both shadows leave the wood with the sticks when she reaches for the rice.
    sticks = stage.objects["MealChopsticks"]
    for offset in (-CHANNEL, CHANNEL):
        receiver(sticks, (LENGTH * .468, offset, .00028 - sticks.location.z), (.155, .010))


def chips(leaking):
    """One draw for all the penumbrae on the dry edge of the pool."""
    from surface_image import chart

    points, faces, uv = [], [], []
    for part in leaking.children:
        if not part.name.startswith(RUBBLE):
            continue
        start = len(points)
        x, y = part.location.xy
        width, length = part.dimensions.xy
        for u, v in ((0., 0.), (1., 0.), (1., 1.), (0., 1.)):
            local = Vector(((u - .5) * width * 1.71, (v - .5) * length * 1.82, 0.))
            local.rotate(part.rotation_euler)
            points.append((x + local.x, y + local.y, CLAY_LEVEL + .00026))
            uv.append((u, v))
        faces.append((start, start + 1, start + 2, start + 3))
    chart(mesh("Contact falloff", points, faces, "Soft contact", leaking), uv, "Contact")


def contacts(folder, leaking, mended):
    vignette(folder)
    bpy.context.view_layer.update()
    stage = bpy.context.scene
    terrain = BVHTree.FromObject(stage.objects["Saturated trail"], bpy.context.evaluated_depsgraph_get())
    for i in range(5):
        paws(stage.objects[f"Wolf{i}"], terrain)
    # Keep the floor clear once she sits at the table. These receivers and the pose change together.
    from workshop import empty

    # Two travelling patches use the same measured falloff as the wolf paws.
    for side in "LR":
        step = empty("Footfall_" + side, parent=mended)
        receiver(step, (0, 0, 0), (.131, .204))
    corner = empty("UnderBedContact", parent=mended)
    receiver(corner, (BED_HIDE[0], .932, FLOOR + .0013), (.714, .63))
    receiver(corner, (.264, 1.063, FLOOR + .0016), (.305, .321))
    chips(leaking)
    core = stage.objects["Rush core"]
    footprint(leaking, (*core.location.xy, CLAY_LEVEL + .00037), core.dimensions.xy, .051)
    receiver(leaking, (.483, .841, .045), (.45, .547))
    place_settings(stage)
