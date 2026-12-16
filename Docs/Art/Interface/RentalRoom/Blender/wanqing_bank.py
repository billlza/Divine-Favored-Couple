"""Add the willow shallows to the packed riverbank, keeping the stream bed and camera registration."""

import math
import random
from pathlib import Path
from tempfile import TemporaryDirectory

import bmesh
import bpy
import numpy as np
import wanqing_grove
import wanqing_reeds
import wanqing_rockwork as rocks
import wanqing_sward
import wanqing_willow
from flute_bank import MUSICIAN_MARK
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from riverbank import Riverbank
from surface_image import chart
from wanqing_glaze import bake_material, field
from wanqing_mesh import points as mesh_points
from wanqing_tide import Current, shallows
from workshop import MAT, light, mesh, metric_uv

SOURCE = Path(__file__).resolve().with_name("FluteBank.blend")
WATER = "Current around shoals"


class Bank:
    """Place roots and stones on the reopened surface, including the overhanging cutbanks."""

    def __init__(self, stage):
        self.river = Riverbank(MUSICIAN_MARK)
        graph = bpy.context.evaluated_depsgraph_get()
        parts = [obj for obj in stage.objects if obj.name.startswith(("Scoured banks", "Undercut alluvial shelf"))]
        if len(parts) != 4:
            raise ValueError("Incomplete bed or cutbanks")
        parts.sort(key=lambda obj: obj.name)
        self.soil = []
        for obj in parts:
            source = obj.evaluated_get(graph)
            vertices = [source.matrix_world @ vertex.co for vertex in source.data.vertices]
            self.soil.append(BVHTree.FromPolygons(vertices, [p.vertices[:] for p in source.data.polygons]))

        water = mesh_points(stage.objects[WATER].data)
        self.tide = Current(water, self.river.origin, self.river.across)

    def height(self, x, y):
        samples = [ground.ray_cast((x, y, 2.8), (0, 0, -1), 5)[0] for ground in self.soil]
        if samples[0] is None:
            raise ValueError("A reed bed has fallen off the terrain")
        return max(hit.z for hit in samples if hit is not None)

    def at(self, u, setback):
        _, far = self.river.margins(u)
        x, y, _ = self.river.point(u, far + setback, 2.8)
        return Vector((x, y, self.height(x, y)))


def escarpment(river, index):
    """Sample the analytic watershed more closely near the crest and the opposite bank."""
    x = np.linspace(-1., 1., 421)
    y = np.linspace(-1., 1., 67)
    along, t = np.meshgrid(12 * x + 25 * x ** 3 + 14 * x ** 9, .43 * y + .57 * y ** 3)
    cross = t * river.ridgeline[index][2]
    height = river.ridge_z(index, along, t)
    vein = along * 1.925 + cross * .87 + .47 * np.sin(3.9 * along + index * .68)
    crags = np.abs(np.sin(vein + .84 * index)) ** .87 + .129 * np.sin(4.36 * along - cross * .22)
    ravine = 4.82 * (along + .33 * cross) + index + .75 * np.sin(vein * 2)
    shelves = .122 * (np.abs(np.sin(ravine)) - .6) + .042 * np.cos(3.17 * ravine + .54 * cross)
    uplift = (.452 + .099 * index) * (crags - .556) + .36 * np.cos(.69 * along + index)
    height += np.clip((height - .23) / 2.7, 0., 1.) * (uplift + shelves)
    inland = river.ridge_axis(index, along) + cross
    return river.locations(along, inland, height).astype(np.float32), river.grid(*along.shape)


def relief(stage, bank, folder):
    """Carve the three distant ridges on the packed source. Set every pine on the new crest."""
    rng = np.random.default_rng(541)
    ground = bank.soil.copy()
    for i in range(3):
        ridge = stage.objects[f"Wooded ridge {i + 1}"]
        model = ridge.data
        xyz, grid = escarpment(bank.river, i)
        model.clear_geometry()
        model.from_pydata(xyz, [], grid, shade_flat=False)
        model.update()
        name = f"Ridge {i}"
        size = 512
        stone = .54 * field(rng, 8, size) + .32 * field(rng, 24, size) + .14 * field(rng, 103, size)
        fissure = np.clip(.5 + 1.16 * stone, 0, 1)
        color = np.array((.057, .124, .111)) + np.array((.084, .145, .135)) * i * .65
        color = color * (1.01 + .42 * stone[:, :, None]) + (.121, .111, .087) * fissure[:, :, None] ** 3
        bake_material(folder, name, color, .98 * stone + .35 * fissure, 6.22)
        metric_uv(ridge)
        ground.append(BVHTree.FromPolygons(xyz.tolist(), [face.vertices[:] for face in model.polygons]))
    for obj in stage.objects:
        if not obj.name.startswith(("Lower hillside pine", "Pine on ridge")):
            continue
        x, y, _ = obj.location
        hits = [tree.ray_cast((x, y, 15), (0, 0, -1), 20)[0] for tree in ground]
        obj.location.z = max(hit.z for hit in hits if hit is not None) - .064


def foothills(stage, bank, rng):
    """Low groups of pines staggered across the valley. Keep a patch of sky behind her head."""
    models = sorted([m for m in bpy.data.meshes if m.name.startswith("Distant pine ")], key=lambda m: m.name)
    if len(models) != 2:
        raise ValueError("Missing both distant pine variants")
    for u0, v0, count in ((-2.84, 10.7, 6), (3.51, 9.2, 7), (-1.6, 16.2, 6), (1.4, 14.3, 6)):
        for _ in range(count):
            u, v = u0 + rng.uniform(-1.33, 1.33), v0 + rng.uniform(-1.24, 1.42)
            pine = bpy.data.objects.new("Pine on ridge", rng.choice(models))
            stage.collection.objects.link(pine)
            pine.location = bank.river.point(u, v, bank.river.planting_height(u, v) - .102)
            size = rng.uniform(.093, .193)
            pine.rotation_euler.z = rng.random() * math.tau
            pine.scale = (size, size, size * rng.uniform(.88, 1.29))


def stones(stage, bank, rng):
    """Fractured low shelves and shingle carry a common waterline on individual UV charts."""
    shape = bmesh.new()
    try:
        bmesh.ops.create_icosphere(shape, subdivisions=3, radius=1)
        shape.verts.index_update()
        sphere = np.asarray([v.co[:] for v in shape.verts])
        triangles = np.array([[v.index for v in face.verts] for face in shape.faces])
    finally:
        shape.free()
    verts, polygons = [], []
    for centre, setback, height in ((-2.15, -.16, .279), (-1.61, .18, .195), (-.74, -.12, .129),
                                    (.51, .13, .147), (1.78, -.063, .27), (2.05, .09, .197), (3.33, -.36, .328)):
        for i in range(16):
            origin = bank.at(centre + rng.gauss(0, .291), setback + rng.gauss(0, .224))
            scale = height * (.119 + .973 * rng.random() ** 2.26)
            points = sphere.copy()
            x, y, z = points.T
            z[:] = np.clip(z, -.73, .711) + .082 * np.sin(11 * x + 3 * y)
            x[:] += .18 * y - .23 * z
            y[:] += .07 * np.cos(7 * z + x)
            points *= scale * np.array((1.61, 1., rng.uniform(.48, .94)))
            points += np.array(origin) - (0, 0, .046 * scale)
            polygons.extend(triangles + len(verts))
            verts.extend(points)
    obj = mesh(rocks.LEDGES, verts, polygons, "Riverstone 2", smooth=True)
    metric_uv(obj)
    rocks.settle(bank, obj.data)
    rocks.round_shoals(stage.objects[rocks.SHINGLE])
    rocks.settle(bank, stage.objects[rocks.SHINGLE].data)
    rocks.paint(stage, bank.tide, sphere, triangles)


def stream(stage, bank, wet):
    """Cast to the bed at the centre of each texel and measure proximity to the final stones."""
    obj = stage.objects[WATER]
    points = bank.tide.sample(2048, 512)
    depth = np.empty(points.shape[:2])
    stone = np.empty_like(depth)
    # No foam is generated beyond this radius. The BVH can reject entire empty reaches.
    radius = .265
    for i, point in enumerate(points.reshape(-1, 3)):
        depth.flat[i] = point[2] - bank.height(*point[:2])
        distance = wet.find_nearest(point, radius)[3]
        stone.flat[i] = radius if distance is None else distance
    xy = (points[:, :, :2] - bank.tide.origin) @ bank.tide.axes.T
    rocks.refinish((obj,), "Silt green water", *shallows(xy, depth, stone))
    chart(obj, bank.tide.texture_coordinates(), "Shallows")
    print(f"Water chart has {np.count_nonzero(stone < .05):,} samples within 5 cm of stone", flush=True)


def river(output, library):
    from actor import export_usdz
    from blender_packing import index_textures
    from wanqing_layout import camera_travel, on_set

    if bpy.ops.wm.open_mainfile(filepath=str(SOURCE), load_ui=False, use_scripts=False) != {"FINISHED"}:
        raise OSError("Cannot load the registered riverbank")
    stage = bpy.context.scene
    MAT.clear()
    camera_travel(stage)
    MAT.update((m.name, m) for m in bpy.data.materials)
    if not np.allclose(stage.objects["ActorMark"].location, MUSICIAN_MARK):
        raise ValueError("The stream bank registration has changed")
    bank = Bank(stage)
    foothills(stage, bank, random.Random(9023))
    wanqing_grove.grow(stage)
    stones(stage, bank, random.Random(221))
    boulders = rocks.stone_tree(stage)
    stream(stage, bank, boulders)
    wanqing_reeds.plant(stage, bank, boulders)
    wanqing_willow.sprout(stage)
    wanqing_sward.meadow(stage, bank, boulders)
    with TemporaryDirectory() as folder:
        relief(stage, bank, Path(folder))
        bpy.data.orphans_purge(do_recursive=True)
        export_usdz("FluteBank", output=output)
    index_textures("Riverside")
    water = MAT["Silt green water"].node_tree.nodes["Principled BSDF"]
    water.inputs["IOR"].default_value = 1.333
    water.inputs["Transmission Weight"].default_value = .53
    on_set(library, name="Qingran at the stream", location=MUSICIAN_MARK)
    stage.camera.data.sensor_fit = "HORIZONTAL"
    stage.camera.data.sensor_width = 36
    stage.render.fps = 24
    from rental_melody import LOOP_SECONDS
    stage.frame_end = 1 + stage.render.fps * LOOP_SECONDS
    stage.frame_set(1)
    stage.render.engine = "CYCLES"
    stage.render.resolution_x, stage.render.resolution_y = 1600, 960
    stage.render.resolution_percentage = 100
    stage.cycles.samples = 64
    stage.cycles.transparent_max_bounces = 64
    stage.cycles.use_denoising = True
    world = stage.world.node_tree
    world.nodes["Background"].inputs["Color"].default_value = (.788, .907, .992, 1.)
    world.nodes["Background"].inputs["Strength"].default_value = .82
    # The finite layer starts behind the performer. A world volume would absorb the entire sky.
    bpy.ops.mesh.primitive_cube_add(location=bank.river.point(0, 22.0, 4.0))
    veil = bpy.context.object
    veil.name = "Mist over the far bank"
    veil.scale = (30, 19.1, 13)
    veil.rotation_euler.z = math.atan2(bank.river.across[1], bank.river.across[0])
    veil.display_type = "WIRE"
    fog = bpy.data.materials.new("River mist")
    tree = fog.node_tree
    tree.nodes.remove(tree.nodes["Principled BSDF"])
    mist = tree.nodes.new("ShaderNodeVolumeScatter")
    mist.inputs["Density"].default_value = .034
    mist.inputs["Color"].default_value = (.807, .941, .988, 1.)
    tree.links.new(mist.outputs["Volume"], tree.nodes["Material Output"].inputs["Volume"])
    veil.data.materials.append(fog)
    sun = light("Hazy sun", (3.8, 4.7, 7.2), (0, 0, 0), 2.17, (1., .927, .78))
    sun.data.type = "SUN"
    sun.data.energy = 2.17
    sun.data.angle = .174
    light("Morning light", (1.34, .83, 3.04), (.01, .13, 1.29), 168, (1., .89, .712), 1.33)
    light("Skylight", (-1.82, -1.84, 2.15), (0, .18, 1.3), 65, (.85, .936, 1.), 2.4)
    bpy.context.preferences.filepaths.save_version = 0
    path = library.with_name("Riverside.blend")
    if bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True, relative_remap=False) != {"FINISHED"}:
        raise OSError("Cannot save the playable stream and linked actor")
