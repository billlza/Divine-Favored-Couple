"""A small wood store beside the eaves. Author in the hut's Z-up metre frame.

For an independent rebuild run Blender in the background with this script
and pass -- --output /path/to/new/staging-directory.
"""
import argparse
import math
import random
import sys
from pathlib import Path

import bpy


def logs(root):
    """Packed roundwood with uneven bark, split edges and cut annual rings."""
    from workshop import mesh, metric_uv

    rng = random.Random(1729)
    parts = {name: ([], []) for name in ("Rain bark", "Sapwood", "Earlywood", "Heartwood")}
    count = 13

    def surface(name, vertices, faces):
        points, polygons = parts[name]
        start = len(points)
        points.extend(vertices)
        polygons.extend(tuple(start + k for k in face) for face in faces)

    for row, length in enumerate((8, 7, 6, 5, 4, 3, 2)):
        for item in range(length):
            y = -1.67 - (item + row * .5) * .159
            z = .259 + row * .138
            x = rng.uniform(2.73, 2.82)
            radius = rng.uniform(.078, .080)
            angle = rng.uniform(0, math.tau)
            ring = []
            for i in range(count):
                theta = angle + math.tau * i / count
                r = radius * rng.uniform(.968, 1.015)
                ring.append((r * math.cos(theta), r * math.sin(theta)))

            def loop(at, scale, ring=ring, y=y, z=z):
                return [(at, y + a * scale, z + b * scale) for a, b in ring]

            edges = [(i, (i + 1) % count, (i + 1) % count + count, i + count) for i in range(count)]
            surface("Rain bark", loop(2.238, 1) + loop(x, 1), [*edges, tuple(reversed(range(count)))])
            outer = 1
            for core, finish in ((.884, "Rain bark"), (.736, "Sapwood"), (.68, "Earlywood"),
                                 (.47, "Sapwood"), (.415, "Earlywood"), (.25, "Heartwood")):
                surface(finish, loop(x, outer) + loop(x, core), edges)
                outer = core
            surface("Earlywood", loop(x, outer), [tuple(range(count))])
    for finish, (vertices, polygons) in parts.items():
        obj = mesh("Stack " + finish, vertices, polygons, finish, root)
        metric_uv(obj)


def hillside(root):
    """Extend the original trail on both sides of the reverse angles.

    The near edges dip into the clay. Both banks share a mesh so the roots
    can be planted against the final triangles instead of an idealised slope.
    """
    from mathutils.bvhtree import BVHTree
    from wanqing_woodland import Cedars
    from workshop import material, mesh, metric_uv

    material("Ridge", (.075, .104, .069), .93, texture="rock_01_diff_2k.jpg")
    vertices, faces = [], []
    indices = {}

    def corner(i, j):
        if (i, j) not in indices:
            x, y = i * .25, j * .25
            offset = max(0., -x - 2.72, x - 7.94, -y - 1.79)
            ridge = .18 * math.cos(2.3 * y + x) + .13 * math.sin(3.35 * x - y)
            rough = .036 * math.sin(7.17 * x + 3.23 * y) * math.cos(5.2 * y)
            z = -.131 + .154 * offset + min(1., max(0., offset - 1.26) * .52) * ridge + rough
            indices[i, j] = len(vertices)
            vertices.append((x, y, z))
        return indices[i, j]

    # The trail stops at y = -3 and x = -4. The innermost course sits
    # below it, with no duplicate surface inside the hut or under the pool.
    for j in range(-36, 30):
        for i in range(-41, 60):
            if j < -7 or i < -11 or i >= 31:
                faces.append((corner(i, j), corner(i + 1, j), corner(i + 1, j + 1), corner(i, j + 1)))
    bank = mesh("Rocky banks", vertices, faces, "Ridge", root, smooth=True)
    metric_uv(bank)
    cedars = Cedars(BVHTree.FromObject(bank, bpy.context.evaluated_depsgraph_get()))
    rng = random.Random(723)
    # Leave the path from the door open. Two depths of trees break the
    # skyline behind the pouncing wolves and along the last one's escape.
    for x, y in ((-4.44, .18), (-5.12, -.74), (-5.28, 1.43), (-5.84, .67),
                 (-6.55, -1.57), (-6.84, .1), (-6.65, 2.33), (-7.46, 1.27),
                 (9.37, -.56), (9.56, 2.44), (9.22, 3.65), (10.2, 1.04), (10.94, 4.15),
                 (10.92, -.96), (11.21, 2.18), (11.74, .43), (11.97, 3.12), (12.31, 1.14),
                 (9.07, -2.82), (9.86, -1.92), (10.38, -3.16), (10.79, -4.46),
                 (8.11, -4.41), (6.32, -4.05), (4.91, -5.43), (3.11, -4.46),
                 (2.49, -5.75), (1.47, -4.92), (-.4, -6.34)):
        cedars.tree(x, y, rng.uniform(4.78, 6.42), rng.uniform(-.46, .47), rng.uniform(.075, .151))
    cedars.finish(root, prefix="Ridge ", timber="Rain bark")


def south_wall(root):
    """Inside face of the cedar store, seen as the camera follows the aisle.

    The face sits behind the last floor plank. Keep the front of the
    rack at the west end so the camera can clear the centre of the room.
    """
    from workshop import Blocks, empty, tube

    wall = empty("SouthBoards", parent=root)
    frame = Blocks()
    frame.brick((0, -2.165, 1.31), (4.32, .076, 2.68), "Rain bark")
    for i in range(31):
        x = (i - 15) * .138
        frame.brick((x, -2.097 + .003 * math.sin(4.5 * i), 1.305), (.134, .068, 2.646), "Cedar slats")
    for x in (-1.93, -.71, .70, 1.94):
        frame.brick((x, -2.056, 1.33), (.112, .1, 2.62), "Rain bark")
        frame.brick((x, -2.054, .112), (.161, .133, .196), "Fieldstone")
        for z in (.236, 2.24):
            frame.brick((x, -2.056, z), (.128, .114, .034), "Wrought iron")
    for z in (.161, 1.49, 2.355):
        frame.brick((0, -2.054, z), (4.202, .081, .091), "Cedar slats")
    # An empty peg rail and the coiled tie for the split firewood.
    for i in range(4):
        frame.brick((-1.71 + .23 * i, -1.964, 1.49), (.03, .146, .029), "Sapwood")
    frame.build(wall, prefix="Partition ", bevel=.003)
    for i in range(4):
        loop = []
        for j in range(57):
            theta = math.tau * j / 56
            radius = .084 + .003 * math.cos(3 * theta + i)
            loop.append((-1.48 + radius * math.sin(theta), -1.982 + .013 * i + .01 * math.sin(2 * theta),
                         1.354 + (.153 + .002 * i) * math.cos(theta)))
        tube("Cedar tie", loop, .006, "Earlywood", wall, 7, guide=(0, 1, 0))


def build(art, rain):
    from actor import export_usdz
    from blender_packing import index_textures
    from workshop import Blocks, box, camera, empty, light, material, start

    start()
    root = empty("WoodStore")
    material("Cedar slats", (.21, .101, .045), .71, texture="rough_wood_diff_2k.jpg")
    material("Rain bark", (.068, .046, .026), .85, texture="chinese_cedar_bark_diff_2k.jpg")
    material("Sapwood", (.311, .181, .078))
    material("Earlywood", (.189, .101, .049))
    material("Heartwood", (.247, .116, .061))
    material("Fieldstone", (.096, .093, .084), .87)
    material("Wrought iron", (.039, .037, .038), .37, .58)
    timber = Blocks()
    timber.brick((1.982, -2.895, 1.176), (.10, 1.841, 2.382), "Rain bark")
    for i in range(14):
        timber.brick((2.058, -2.058 - .132 * i, 1.14), (.075, .129, 2.36), "Cedar slats")
    for y in (-1.49, -3.014, -3.784):
        timber.brick((2.544, y, .08), (.249, .22, .2), "Fieldstone")
        timber.brick((2.544, y, 1.11), (.113, .107, 1.919), "Cedar slats")
        for z in (.253, 1.737):
            timber.brick((2.544, y, z), (.12, .114, .039), "Wrought iron")
    timber.brick((2.544, -2.637, 2.092), (.19, 2.498, .154), "Cedar slats")
    timber.brick((2.501, -2.259, .142), (.569, 1.618, .074), "Cedar slats")
    for y in (-1.65, -2.25, -2.84):
        timber.brick((2.497, y, .037), (.498, .145, .136), "Fieldstone")
    for z in (1.41, 1.875):
        timber.brick((2.221, -2.688, z), (.101, 2.254, .077), "Cedar slats")
    timber.build(root, prefix="Store ", bevel=.004)
    for i in range(7):
        board = box("Drip board", (1.865 + i * .166, -2.677, 2.351 - .032 * i),
                    (.193, 2.634, .041), "Rain bark", .005, root)
        board.rotation_euler.y = .20
    logs(root)
    hillside(root)
    south_wall(root)
    if bpy.ops.file.pack_all() != {"FINISHED"}:
        raise RuntimeError("Unpacked shed materials")
    index_textures("WoodStore")
    stage = bpy.context.scene
    stage.camera = camera("Stack", (4.92, -1.69, 1.28), (2.43, -2.53, 1.12), 28)
    light("Porch", (3.64, -.94, 1.66), (2.54, -2.42, .93), 95, (1, .56, .24), 1.23)
    light("Rain", (3.84, -3.68, 4.33), (2.05, -2.66, 1.33), 128, (.45, .68, 1), 3.5)
    stage.render.engine = "CYCLES"
    stage.cycles.transparent_max_bounces = 64
    stage.cycles.samples = 16
    stage.frame_start = stage.frame_end = 1
    stage.render.fps = 24
    stage.render.resolution_x, stage.render.resolution_y = 1240, 912
    if bpy.ops.wm.save_as_mainfile(filepath=str(art / "WoodStore.blend"), compress=True,
                                   relative_remap=False) != {"FINISHED"}:
        raise RuntimeError("Could not save the wood store")
    export_usdz("WoodStore", output=rain, texture_limit=512)


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    here = Path(__file__).resolve().parent
    sys.path[:0] = [str(here), str(here.parents[4] / "Scripts")]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    output = parser.parse_args(sys.argv[sys.argv.index("--") + 1:]).output.resolve()
    output.mkdir()
    build(output, output)
