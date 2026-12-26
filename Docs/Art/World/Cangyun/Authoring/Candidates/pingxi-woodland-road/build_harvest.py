"""Author the editable harvest collection against the canonical Pingxi terrain.

Invoke in a background Blender process with the base .blend already open.
The walk exporter appends this collection before baking shade and probes.
"""

import hashlib
import json
import math
import random
import sys
from itertools import pairwise
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import harvest_field as field
import harvest_props as props
import harvest_verge
import pingxi_pavilion
import pingxi_valley
from harvest_mesh import LAYER, Mesh, overlapping_house, verify_clearance
from pingxi_layout import HOUSES


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


class Farm:
    def __init__(self, street, route):
        self.route = json.loads(route.read_text())
        self.layer = bpy.data.collections.new(LAYER)
        self.layer["base"] = digest(Path(bpy.data.filepath))
        self.layer["route"] = digest(route)
        self.prototypes = {}
        self.ground = []
        for name in ("Continuous woodland, footpath and town street", "Terraced ridge 1"):
            obj = street.objects[name]
            self.ground.append(BVHTree.FromObject(obj, bpy.context.evaluated_depsgraph_get()))

    def elevation(self, x, y):
        values = []
        for tree in self.ground:
            p, _, _, _ = tree.ray_cast((x, y, 80.0), (0.0, 0.0, -1.0), 160.0)
            if p is not None:
                values.append(p.z)
        if not values:
            raise ValueError(f"No ground under {x} / {y}")
        return max(values)

    def limits(self, y):
        stations = self.route["stations"]
        for a, b in pairwise(stations):
            if a["distance"] <= y <= b["distance"]:
                t = (y - a["distance"]) / (b["distance"] - a["distance"])
                return tuple((1.0 - t) * a[key] + t * b[key] for key in ("left", "right", "height"))
        raise ValueError(f"Outside the walking profile {y}")

    def put(self, design, x, y, z=None, *, yaw=0.0, scale=1.0, tilt=0.0):
        if design not in self.prototypes:
            self.prototypes[design] = design()
        source = self.prototypes[design]
        if z is None:
            z = self.elevation(x, y)
        placement = bpy.data.objects.new(source.name.removesuffix(" master"), None)
        self.layer.objects.link(placement)
        placement.instance_type = "COLLECTION"
        placement.instance_collection = source
        placement.location = x, y, z
        placement.rotation_euler = tilt, 0.0, yaw
        placement.scale = (scale,) * 3
        placement.empty_display_size = 0.08
        return placement


def shops(farm):
    def stall(x, y, angle, size):
        c, s = math.cos(angle), math.sin(angle)
        z = farm.elevation(x, y)

        def set_out(item, dx, dy, h, scale=1.0, turn=0.0):
            u = x + size * (c * dx - s * dy)
            v = y + size * (s * dx + c * dy)
            base = z + h * size if h is not None else farm.elevation(u, v)
            farm.put(item, u, v, base, yaw=angle + turn, scale=scale * size)

        set_out(props.canopy, 0, 0, 0)
        set_out(props.frame, 0, 0.098, 0)
        for sign in (-1, 1):
            set_out(props.sieve, 0.437 * sign, 0.068, 0.784, 1.0, 0.34 * sign)
            set_out(props.lantern, 1.011 * sign, -0.02, 2.051, 0.74)
        set_out(props.sack, -0.34, 0.046, None, 0.94, 0.45)
        set_out(props.sack, 0.27, 0.09, None, 0.76, -0.09)
        set_out(props.sack, 1.54, 0.185, None, 1.07, 0.31)
        set_out(props.sack, 1.843, -0.13, None, 0.72, -0.05)
        set_out(props.sheaf, -1.56, 0.114, None, 1.18, 0.62)

    stall(7.46, 39.45, -1.27, 0.98)
    stall(-2.55, 46.815, 0.16, 0.95)
    farm.put(props.drying_rack, -0.42, 37.08, yaw=1.17)
    farm.put(props.timber_stack, 0.55, 32.59, yaw=1.61, scale=0.87)
    farm.put(props.timber_stack, -0.312, 48.04, yaw=0.16, scale=0.76)
    farm.put(props.timber_stack, 10.61, 51.43, yaw=-0.35)
    farm.put(props.drying_rack, 8.06, 51.44, yaw=-0.35, scale=0.86)
    farm.put(props.drying_rack, -6.37, 55.43, yaw=0.44, scale=1.15)
    farm.put(props.frame, 8.42, 60.5, yaw=0.36)
    for x, y, angle in ((-0.36, 40.72, 0.4), (6.71, 49.0, 0.25), (-0.78, 55.0, 0.15), (6.31, 60.02, -0.25)):
        for index in range(2 if x > 0 else 3):
            farm.put(
                props.sheaf,
                x - 0.72 * math.sin(angle) * index + 0.137 * math.cos(17 * index),
                y + 0.62 * math.cos(angle) * index,
                scale=0.72 + 0.176 * math.cos(index * 3.4 + y),
                yaw=angle + 0.4 * index,
            )
    # The brackets are seated under the street-facing eave, away from entrances.
    for lot in HOUSES:
        if lot.name not in {
            "Plastered grain shed",
            "Deep lane cottage",
            "Inner street corner",
            "Lower croft above the lane",
            "Far roof behind the bend",
        }:
            continue
        x, y, rotation, dz = lot.x, lot.y, lot.yaw, lot.wall
        for u in (-1.87, 1.87):
            px = x + math.cos(rotation) * u + 0.41 * math.sin(rotation)
            py = y + math.sin(rotation) * u - 0.41 * math.cos(rotation)
            farm.put(props.lantern, px, py, farm.limits(y)[2] + dz + 0.04, scale=0.74)


def crops_a():
    return field.seed_heads(81)


def crops_b():
    return field.seed_heads(613)


def sow(farm):
    rng = random.Random(583)
    # The roots follow the highest of the two overlapping ground meshes.
    # Sample the centre and four corners. Reject steep or broken ground.
    for side in (-1, 1):
        edge = 0 if side < 0 else 1
        for start, end, rows in [(65.4, 78.4, 5), (81.1, 91.2, 4), (93.4, 103.1, 3), (108.0, 120.0, 2)]:
            for row in range(rows):
                offset = 0.93 + 0.857 * row
                for step in range(round((end - start) / 0.883)):
                    y = start + step * 0.883 + 0.16 * (row % 2)
                    x = farm.limits(y)[edge] + side * offset + rng.uniform(-0.041, 0.041)
                    z = farm.elevation(x, y)
                    dz = farm.elevation(x, y + 0.44) - farm.elevation(x, y - 0.44)
                    tilt = math.atan2(dz, 0.88)
                    if abs(tilt) > 0.5:
                        continue
                    deviation = max(
                        abs(farm.elevation(x + u, y + v) - z - dz * v / 0.88)
                        for u in (-0.477, 0.477)
                        for v in (-0.447, 0.447)
                    )
                    if deviation > 0.181:
                        continue
                    # Consume this patch's variation even when the wall excludes
                    # it, so editing a house cannot reshuffle the rest of the field.
                    seed = crops_a if rng.random() < 0.56 else crops_b
                    yaw = rng.uniform(-0.057, 0.057)
                    size = rng.uniform(0.935, 1.043)
                    if overlapping_house(x, y, 0.94) is not None:
                        continue
                    farm.put(
                        seed,
                        x,
                        y,
                        z,
                        tilt=tilt,
                        yaw=yaw,
                        scale=size,
                    )
        for y in (64.44, 66.22, 68.0, 69.78, 71.56, 73.34, 75.12, 93.58, 95.36, 97.14):
            x = farm.limits(y)[edge] + side * 0.45
            if overlapping_house(x, y, 0.98) is not None:
                continue
            slope = (farm.elevation(x, y + 0.85) - farm.elevation(x, y - 0.85)) / 1.7
            angle = math.atan2(farm.limits(y - 0.85)[edge] - farm.limits(y + 0.85)[edge], 1.7)
            farm.put(field.hurdle, x, y, yaw=angle, tilt=math.atan(slope))
    for x, y, yaw in ((-2.055, 71.1, 0.55), (4.36, 82.05, -0.38), (1.07, 98.72, -0.85)):
        farm.put(field.scarecrow, x, y, yaw=yaw, scale=0.923)
    # Interrupted clusters, with longer stretches of bare stone at the switchbacks.
    for side in (-1, 1):
        edge = 0 if side < 0 else 1
        for y in (
            1.1,
            4.24,
            34.3,
            43.7,
            56.5,
            61.7,
            67.6,
            77.3,
            88.4,
            97.83,
            108.6,
            117.5,
            126.4,
            138.0,
            145.0,
            150.0,
            158.3,
            162.0,
        ):
            for _ in range(rng.randint(2, 5)):
                d = y + rng.uniform(-1.45, 1.45)
                x = farm.limits(d)[edge] + side * rng.uniform(0.57, 1.23)
                yaw, size = rng.uniform(0.0, math.tau), rng.uniform(0.65, 1.09)
                if overlapping_house(x, d, 0.49) is None:
                    farm.put(field.flowers, x, d, yaw=yaw, scale=size)


def lookout(farm):
    terrace = farm.route["terrace"]
    x = (terrace["left"] + terrace["right"]) / 2
    y = (terrace["near"] + terrace["far"]) / 2
    h = farm.limits(y)[2]
    for sign in (-1, 1):
        for direction in (-1, 1):
            farm.put(props.bell, x + sign * 1.605, y + direction * 1.93, h + 3.122, scale=1.13)
    pingxi_pavilion.dress(farm, x, y, h)
    farm.put(rest_table, x, y, h + 0.42)
    farm.put(props.sack, x + 1.384, y + 1.29, h + 0.423, scale=0.714)


def rest_table():
    m = Mesh()
    for x in (-0.56, 0.56):
        for y in (-0.227, 0.227):
            m.box("beam", (x, y, 0.244), (0.087, 0.087, 0.61))
    m.box("timber", (0, 0, 0.544), (1.432, 0.716, 0.108))
    m.box("beam", (0, 0, 0.438), (1.25, 0.55, 0.088))
    for sign in (-1, 1):
        x = sign * 0.4
        m.lathe("tea", (x, -0.122, 0.598), [(0.064, 0), (0.112, 0.117), (0.109, 0.127), (0.099, 0.125), (0.053, 0.021)])
        m.lathe("bronze", (x, -0.122, 0.598), [(0.071, 0.074), (0.083, 0.081)])
    m.lathe(
        "tea",
        (0, 0.07, 0.598),
        [(0.124, 0), (0.166, 0.085), (0.16, 0.17), (0.107, 0.242), (0.125, 0.251), (0.119, 0.257), (0.031, 0.284)],
    )
    m.pole("bronze", (0, 0.07, 0.872), (0, 0.07, 0.918), 0.035, sides=12)
    m.pole("tea", (-0.11, 0.07, 0.69), (-0.29, 0.07, 0.841), 0.066, 0.024, 10)
    for i in range(10):

        def hook(a):
            return 0.204 + 0.097 * math.sin(a), 0.07, 0.734 + 0.099 * math.cos(a)

        m.pole("tea", hook(math.pi * i / 8 - 0.26), hook(math.pi * (i + 1) / 8 - 0.26), 0.02)
    return m.finish("Tea at the ridge")


def save_scene(layer, destination):
    """Save an editable project without copying the terrain, lights and packed scans."""
    # A library alone lacks the startup screen and opens with a warning.
    # Move just the filled collection into a clean, background-only session.
    with TemporaryDirectory(prefix="harvest-", dir=destination.parent) as tmp:
        library = str(Path(tmp) / "props.blend")
        bpy.data.libraries.write(library, {layer})
        bpy.ops.wm.read_factory_settings(use_empty=True)
        with bpy.data.libraries.load(library, link=False) as (_, data):
            data.collections = [LAYER]
        scene = bpy.context.scene
        scene.name = "Pingxi harvest"
        scene.collection.children.link(data.collections[0])
        bpy.context.view_layer.update()
        for area in bpy.context.screen.areas:
            if area.type == "VIEW_3D":
                viewport = area.spaces.active
                viewport.overlay.show_extras = False
                viewport.shading.color_type = "MATERIAL"
                view = viewport.region_3d
                view.view_perspective = "PERSP"
                view.view_rotation = (math.cos(0.68), math.sin(0.68), 0.0, 0.0)
                view.view_location = (3.4, 41.0, 0.15)
                view.view_distance = 10.8
        result = bpy.ops.wm.save_as_mainfile(filepath=str(destination.resolve()), compress=True)
        if "FINISHED" not in result:
            raise RuntimeError(f"Could not write harvest scene at {destination}")


def main(destination, route):
    if not bpy.app.background:
        raise RuntimeError("Build the harvest in a separate background Blender process")
    if destination.exists():
        raise FileExistsError(destination)
    farm = Farm(bpy.context.scene, route)
    shops(farm)
    sow(farm)
    lookout(farm)
    harvest_verge.plant(farm)
    valley = pingxi_valley.build(bpy.context.scene)
    farm.layer.children.link(valley)
    bpy.context.scene.collection.children.link(farm.layer)
    bpy.context.view_layer.update()
    verify_clearance(farm.layer, farm.route)
    pingxi_valley.verify(valley, farm.route)
    print("HARVEST", len(farm.layer.objects), "placements")
    for source in farm.prototypes.values():
        uses = sum(obj.instance_collection == source for obj in farm.layer.objects)
        print(source.name, uses, len(source.objects[0].data.vertices))
    save_scene(farm.layer, destination)


if __name__ == "__main__":
    main(*map(Path, sys.argv[sys.argv.index("--") + 1 :]))
