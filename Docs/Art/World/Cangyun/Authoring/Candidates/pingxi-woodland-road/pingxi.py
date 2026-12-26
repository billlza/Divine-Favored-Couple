"""The woodland landing, field cottages and street of Pingxi."""

import math
import random

import bpy
import numpy as np
from blender_packing import index_textures
from build_valley import tree_template
from build_wanqing_region_study import scatter_object
from landscape import area, ground_at, group, noise, smooth, terrain_tree
from mathutils import Vector
from mountain_light import ClearAir, CloudBand, cloud_volume, set_views, setup_scene
from pingxi_coppices import (
    crown_templates,
    field_edges,
    hillside_copses,
    leafy_material,
)
from pingxi_houses import houses
from pingxi_land import ground, trees, verge
from pingxi_layout import MORNING_SUN, ROOT, VIEWS, road
from pingxi_materials import materials, metric_uvs, sackcloth
from pingxi_ridges import ridge, shale, sink_roots, windbreak
from pingxi_summit import lookout, mountain_backdrop
from surface_scans import packed_image
from townsfolk import street
from workshop_props import fibre_palette, finish, village_cart


def dawn(scene, air):
    sky_path = ROOT.parent / "cangbo-gorge-2026-11-17/Textures/approaching_storm_4k.hdr"
    world = bpy.data.worlds.new("Thin morning cloud above the fields")
    scene.world = world
    nodes, links = world.node_tree.nodes, world.node_tree.links
    env = nodes.new("ShaderNodeTexEnvironment")
    env.image = packed_image(sky_path, (4096, 2048))
    vector = nodes.new("ShaderNodeTexCoord")
    rotate = nodes.new("ShaderNodeVectorRotate")
    rotate.rotation_type = "EULER_XYZ"
    rotate.inputs["Rotation"].default_value = (.33, -.20, 2.70)
    links.new(vector.outputs["Generated"], rotate.inputs["Vector"])
    links.new(rotate.outputs[0], env.inputs["Vector"])
    links.new(env.outputs["Color"], nodes["Background"].inputs["Color"])
    nodes["Background"].inputs["Strength"].default_value = .94
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = .31
    light = bpy.data.lights.new("Early light on the damp village eaves", type="SUN")
    light.angle, light.energy, light.color = math.radians(8.0), 2.63, (1.0, .84, .68)
    sun = bpy.data.objects.new(light.name, light)
    air.objects.link(sun)
    sun.rotation_euler = (-Vector(MORNING_SUN)).to_track_quat("-Z", "Y").to_euler()
    area("Soft opening in the tree cover", (1.7, -7, 10), (0, 9, 0), 3100, (.96, .97, 1), 14.5, air)
    area("Diffuse daylight reaching the end of the lane", (0, 61, 28), (2, 74, -1),
         23000, (.92, .95, 1), 82, air)
    cloud_volume(air, (0, 688, -70), (
        CloudBand(16, 14, .0026, 85), CloudBand(36, 11, .0018, 159), CloudBand(63, 17, .0013, 307)
    ), ClearAir((0, 1), 23, 69), (.92, .91, .82), haze_strength=.94, dimensions=(1500, 1860, 369))


def terraces(collection, m):
    rng = random.Random(8406)
    prototypes = bpy.data.collections.new("Far hillside broadleaf instances")
    for i in range(3):
        tree_template(f"Field windbreak {i}", prototypes, m["bark"], m["leaves"][:3],
                      654 + 83 * i, detail=False, broadleaf=True)
    records, groves, slopes = [], [], []
    crowns = crown_templates(m["bark"], m["elm"])
    material = shale()
    for i, (distance, peak, spread, seed) in enumerate(((115, 24, 90, 403), (232, 73, 135, 808), (420, 131, 244, 444))):
        # Spend the denser grid on the ridge the traveller actually crosses.
        columns, rows = ((205, 155), (167, 128), (142, 99))[i]
        x, y = np.meshgrid(np.linspace(-spread * 1.82, spread * 1.83, columns), np.linspace(distance - 54, distance + 180, rows))
        dome = np.exp(-((y - distance - 52 + 20 * np.sin(x * .027)) / 84) ** 2)
        flank = .68 + .20 * np.sin(.018 * x + .7 * i) + .19 * noise(x, y, 42, seed)
        z = -1.11 + (peak * flank * dome - 3.6 + 5.6 * noise(x, y, 29, seed + 11)) * smooth(distance - 57, distance - 7, y)
        # Rolling lateral folds break up the projected ridge above the tiled roof line.
        folds = .64 * noise(x, y, 19.4, seed + 91) + .23 * noise(x, y, 7.8, seed + 109)
        z += dome * (.13 * peak * folds + .083 * peak * np.sin(.062 * x + i))
        grade = z / 1.39
        ledges = (grade - np.floor(grade))
        terrace = smooth(.74, .97, ledges) - .83 * ledges
        rows = smooth(.38, .69, noise(x, y, 30.5, seed + 1) * .5 + .5)
        z += 1.21 * rows * terrace
        z += dome * (3.1 + .052 * peak) * (noise(x, y, 16, seed + 21) + .48 * noise(x, y, 7.5, seed + 17))
        if i == 0:
            left, right, height = road(y)
            gap = np.maximum(left - x, x - right)
            bank = height - 1.23 - 1.5 * smooth(1., 5., gap) + .34 * folds
            z += (bank - z) * (1 - smooth(4.7, 12., gap)) * (1 - smooth(169., 189., y))
        hill = ridge(i, x, y, z, rows, seed, collection, material)
        slopes.append(hill)
        terrain = terrain_tree([hill]).tree
        if i == 0:
            windbreak(terrain, groves)
        hillside_copses(groves, terrain, distance, spread, seed, rng)
        for _ in range(790):
            px, py = rng.uniform(-spread, spread), rng.uniform(distance - 19, distance + 145)
            if rng.random() > .29 + float(noise(px, py, 27, seed + 5)) * .41:
                continue
            height = ground_at(terrain, px, py)
            records.append({"position": (px, py, height - .20), "variant": rng.randrange(3),
                            "scale": rng.uniform(.29, .66), "rotation": rng.uniform(0, math.tau)})
    # Prevent branches, not just trunks, from crossing the road or the lookout roof.
    def outside_lane(plant):
        x, y, _ = plant["position"]
        left, right, _ = road(y)
        return y > 177 or max(left - x, x - right) > 4.4 + 2.2 * plant["scale"]

    records = list(filter(outside_lane, records))
    groves = list(filter(outside_lane, groves))
    surface = terrain_tree(slopes).tree
    sink_roots(records, prototypes, surface)
    sink_roots(groves, crowns, surface)
    field_edges(collection, crowns, groves, m["ground"])
    scatter_object("Tree breaks between terraced fields", records, prototypes, collection)
    mountain_backdrop(collection, material)


def build():
    scene = setup_scene("Cangyun • On foot into Pingxi")
    landscape = group("Walkable woodland and lane")
    frontage = group("Rammed earth and timber cottages")
    dressing = group("Branchwork, grass, roots and fieldstone")
    distances = group("Terraced slopes behind town")
    air = group("Early morning air")
    m = materials()
    m["elm"] = leafy_material()
    land = ground(landscape, m)
    cart = village_cart(land)
    finish(cart, dict(fibre_palette(), wood=m["wood"], darkwood=m["oldwood"], canvas=sackcloth()))
    houses(frontage, m, land)
    lookout(frontage, m)
    verge(dressing, land, m)
    trees(dressing, land, m)
    terraces(distances, m)
    street.build(land)
    metric_uvs()
    dawn(scene, air)
    set_views(scene, VIEWS)
    index_textures("Cangyun_Pingxi")
    return scene
