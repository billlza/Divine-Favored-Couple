"""Small, instanced roadside props. Coordinates are Blender metres, Z up."""

import math
from itertools import pairwise

import bpy
import numpy as np
from mathutils import Vector
from pingxi_layout import HOUSES

# Reuse the existing scans at their original metre scale, including relief.
# The standalone collection stores only swatches, never duplicate photographs.
SCANS = {
    "timber": "Hand-hewn and worn timber",
    "beam": "Dark weathered timber",
    "stone": "Moss-dark field stone",
    "sack": "Handsewn jute grain sacking",
    "hemp": "Faded hemp",
    "indigo": "Faded indigo",
    "iron": "Forged iron and worn pins",
}
SWATCHES = {
    "timber": (0.28, 0.19, 0.115),
    "beam": (0.17, 0.12, 0.079),
    "stone": (0.26, 0.27, 0.20),
    "sack": (0.54, 0.38, 0.19),
    "hemp": (0.48, 0.40, 0.26),
    "indigo": (0.066, 0.15, 0.18),
    "iron": (0.068, 0.061, 0.052),
    "cane": (0.34, 0.184, 0.061),
    "bamboo": (0.268, 0.157, 0.046),
    "cord": (0.62, 0.44, 0.22),
    "straw": (0.27, 0.13, 0.024),
    "chaff": (0.487, 0.302, 0.092),
    "seed": (0.49, 0.202, 0.028),
    "leaf": (0.067, 0.128, 0.034),
    "bronze": (0.264, 0.146, 0.042),
    "lacquer": (0.216, 0.038, 0.014),
    "amber": (0.876, 0.486, 0.172),
    "tea": (0.066, 0.112, 0.098),
    "grain": (0.467, 0.29, 0.063),
    "silk": (0.49, 0.381, 0.242),
    "reed": (0.116, 0.16, 0.047),
    "ochre": (0.336, 0.159, 0.019),
    "fruit": (0.449, 0.076, 0.011),
    "grass": (0.245, 0.295, 0.072),
    "flag": (0.023, 0.072, 0.078),
    "rust": (0.247, 0.042, 0.021),
    "linen": (0.459, 0.373, 0.242),
}
FLEXIBLE = frozenset(("grain", "silk", "reed", "ochre", "leaf", "grass", "flag", "rust", "linen"))
PIN = "Harvest attachment"
LAYER = "Pingxi | harvest and ridge"


def material(key):
    label = "Pingxi | " + key
    existing = bpy.data.materials.get(label)
    if existing is not None:
        return existing
    m = bpy.data.materials.new(label)
    m.use_nodes = True
    shader = m.node_tree.nodes["Principled BSDF"]
    colour = (*SWATCHES[key], 1.0)
    m.diffuse_color = colour
    shader.inputs["Base Color"].default_value = colour
    shader.inputs["Roughness"].default_value = 0.34 if key in ("bronze", "tea") else 0.75
    if key in SCANS:
        m["harvest_scan"] = SCANS[key]
    if key in FLEXIBLE:
        m["walk_attachment"] = PIN
    return m


def overlapping_house(x, y, radius=0.0):
    """Project a planting patch or a finished mesh into each house's local axes."""
    # The gable uprights extend .112 m past the wall line. The extra
    # allowance covers panel trim, branch movement and wind at the verge.
    margin = 0.18 + radius
    for lot in HOUSES:
        c, s = math.cos(lot.yaw), math.sin(lot.yaw)
        u = (x - lot.x) * c + (y - lot.y) * s
        if np.min(u) >= lot.width * 0.5 + margin or np.max(u) <= -lot.width * 0.5 - margin:
            continue
        v = (y - lot.y) * c - (x - lot.x) * s
        if np.max(v) > -margin and np.min(v) < lot.depth + margin:
            return lot
    return None


def verify_clearance(layer, route):
    """The runtime already reserves the pavilion. Leave the whole road outside it clear."""
    line = np.asarray([[p[key] for key in ("distance", "left", "right")] for p in route["stations"]]).T
    terrace = route["terrace"]
    meshes = {}
    for obj in layer.objects:
        source = obj.instance_collection
        if obj.instance_type != "COLLECTION" or source is None or len(source.objects) != 1 or source.children:
            raise ValueError(f"Expected one mesh per harvest placement at {obj.name}")
        prop = source.objects[0]
        if prop.type != "MESH" or prop.hide_render or obj.hide_render or any(source.instance_offset):
            raise ValueError(f"Missing or displaced harvest mesh at {obj.name}")
        if prop not in meshes:
            data = np.empty((len(prop.data.vertices), 3), np.float32)
            prop.data.vertices.foreach_get("co", data.ravel())
            if not len(data) or not np.isfinite(data).all() or prop.modifiers:
                raise ValueError(f"Expected finished mesh at {obj.name}")
            meshes[prop] = data
        transform = np.asarray(obj.matrix_world @ prop.matrix_world)
        x, y, _ = (meshes[prop] @ transform[:3, :3].T + transform[:3, 3]).T
        if not np.isfinite(transform).all() or y.min() < line[0, 0] or y.max() > line[0, -1]:
            raise ValueError(f"Invalid route position at {obj.name}")
        lot = overlapping_house(x, y)
        if lot is not None:
            raise ValueError(f"{obj.name} cuts into {lot.name} at {obj.location[:]}")
        # A complete mesh fits the plinth or stays on one side of the lane.
        # Evaluate the full swept width of the asset against each break in
        # the interpolated profile so even an edge spanning a bend stays out.
        if (
            x.min() >= terrace["left"]
            and x.max() <= terrace["right"]
            and y.min() >= terrace["near"]
            and y.max() <= terrace["far"]
        ):
            continue
        # Pinned wind offsets have a maximum length of .028 m.
        samples = np.clip(line[0], y.min() - 0.03, y.max() + 0.03)
        left, right = (np.interp(samples, line[0], side) for side in line[1:])
        if x.max() + 0.03 > left.min() and x.min() - 0.03 < right.max():
            raise ValueError(f"Road obstructed at {obj.name}, {obj.location[:]}")

    return set(meshes)


def shade_prop(parts):
    """Bake once per prototype, including neighbouring surfaces of other materials."""
    from blender_occlusion import occlusion
    from mathutils.bvhtree import BVHTree

    blocks = [block for _, block in parts]
    samples, lookup = np.unique(np.concatenate(blocks)[:, [0, 1, 2, 6, 7, 8]], axis=0, return_inverse=True)
    tree = BVHTree.FromPolygons(samples[:, :3].tolist(), lookup.reshape(-1, 3).tolist(), all_triangles=True)
    values = occlusion(tree, samples[:, :3], samples[:, 3:], radius=0.39, offset=0.0015, count=28)
    offset = 0
    for block in blocks:
        end = offset + len(block)
        block[:, 3] = values[lookup.ravel()[offset:end]]
        offset = end


def connect(layer, scene):
    """Append one editable, hash-paired collection before the normal scene export."""
    if LAYER in scene.collection.children:
        raise ValueError("The harvest layer was attached twice")
    with bpy.data.libraries.load(str(layer.resolve()), link=False) as (available, items):
        if LAYER not in available.collections:
            raise ValueError(f"Missing harvest collection in {layer}")
        items.collections = [LAYER]
    group = items.collections[0]
    if not group or not group.objects:
        raise ValueError("Empty harvest layer")
    scene.collection.children.link(group)
    for key, target in SCANS.items():
        swatch = bpy.data.materials.get("Pingxi | " + key)
        if swatch:
            if swatch.get("harvest_scan") != target or target not in bpy.data.materials:
                raise ValueError(f"Cannot resolve the {key} surface")
            swatch.user_remap(bpy.data.materials[target])
    bpy.context.view_layer.update()
    return group


class Mesh:
    """A single mesh per design, sharing one vertex at every joined profile."""

    def __init__(self):
        self.points = []
        self.pin = []
        self.faces = []
        self.slots = []
        self.keys = []
        self.smooth = []

    def point(self, p, pin=1.0):
        self.points.append(tuple(p))
        self.pin.append(pin)
        return len(self.points) - 1

    def face(self, key, *ids):
        if key not in self.keys:
            self.keys.append(key)
        self.faces.append(ids)
        self.slots.append(self.keys.index(key))

    def box(self, key, centre, size, angle=0.0):
        c, s = math.cos(angle), math.sin(angle)
        x, y, z = centre
        w, d, h = (v * 0.5 for v in size)
        rings = []
        for dz in (-h, h):
            rings.append(
                [
                    self.point((x + u * c - v * s, y + u * s + v * c, z + dz))
                    for u, v in ((-w, -d), (w, -d), (w, d), (-w, d))
                ]
            )
        self.face(key, *reversed(rings[0]))
        self.face(key, *rings[1])
        self.join(key, *rings)

    def join(self, key, first, second):
        for i in range(len(first)):
            self.face(key, first[i - 1], first[i], second[i], second[i - 1])

    def pole(self, key, start, end, radius, tip=None, sides=7, *, pins=(1.0, 1.0)):
        delta = Vector(end) - Vector(start)
        if delta.length < 1e-5:
            raise ValueError("Collapsed stalk")
        axial = delta.normalized()
        base = Vector((1.0, 0.0, 0.0)) if abs(axial.x) < 0.9 else Vector((0.0, 1.0, 0.0))
        v = axial.cross(base).normalized()
        u = v.cross(axial)
        radial = [math.cos(i * math.tau / sides) * u + math.sin(i * math.tau / sides) * v for i in range(sides)]
        a = [self.point(Vector(start) + r * radius, pins[0]) for r in radial]
        b = [self.point(Vector(end) + r * (radius if tip is None else tip), pins[1]) for r in radial]
        self.smooth.extend(range(len(self.faces), len(self.faces) + sides))
        self.join(key, a, b)
        self.face(key, *reversed(a))
        self.face(key, *b)

    def lathe(self, key, centre, profile, *, sides=14, oval=1.0, irregular=0.0, closed=False):
        """A meridian from base through lip. Reverse the inner wall for hollow pots."""
        x, y, z = centre
        rings = []
        for r, dz in profile:
            row = []
            for j in range(sides):
                a = j * math.tau / sides
                width = r * (1.0 + irregular * math.sin(5 * a + dz * 4.0))
                row.append(self.point((x + width * math.cos(a), y + width * math.sin(a) * oval, z + dz)))
            rings.append(row)
        for a, b in pairwise(rings):
            self.smooth.extend(range(len(self.faces), len(self.faces) + sides))
            self.join(key, a, b)
        if closed:
            self.join(key, rings[-1], rings[0])
        else:
            self.face(key, *reversed(rings[0]))
            self.face(key, *rings[-1])

    def hoop(self, key, centre, radius, tube, *, sides=14, oval=1.0):
        self.lathe(
            key,
            centre,
            [(radius - tube, 0.0), (radius, -tube), (radius + tube, 0.0), (radius, tube)],
            sides=sides,
            oval=oval,
            closed=True,
        )

    def finish(self, name):
        used = {index for face in self.faces for index in face}
        if len(used) != len(self.points):
            raise ValueError(f"Disconnected profile on {name}")
        if not self.faces:
            raise ValueError("Empty prop")
        data = bpy.data.meshes.new(name)
        data.from_pydata(self.points, [], self.faces)
        if data.validate(verbose=True):
            raise ValueError(f"Invalid polygons on {name}")
        for key in self.keys:
            data.materials.append(material(key))
        for index in self.smooth:
            data.polygons[index].use_smooth = True
        data.polygons.foreach_set("material_index", self.slots)
        if FLEXIBLE.intersection(self.keys):
            link = data.attributes.new(PIN, "FLOAT", "POINT")
            link.data.foreach_set("value", self.pin)
        if SCANS.keys() & set(self.keys):
            # Box projection in local metres keeps texture density consistent on rotated props.
            uv = data.uv_layers.new(name="Surface metres")
            for face in data.polygons:
                drop = max(range(3), key=lambda k: abs(face.normal[k]))
                u, v = ((1, 2), (0, 2), (0, 1))[drop]
                for i in face.loop_indices:
                    p = self.points[data.loops[i].vertex_index]
                    uv.uv[i].vector = p[u], p[v]
        data.update()
        collection = bpy.data.collections.new(name + " master")
        collection.objects.link(bpy.data.objects.new(name, data))
        return collection
