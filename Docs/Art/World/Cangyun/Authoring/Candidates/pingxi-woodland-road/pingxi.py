"""The woodland landing, field cottages and street of Pingxi."""

import math
import random

import bpy
from mathutils import Vector
import numpy as np

from build_valley import tree_template
from build_wanqing_region_study import scatter_object
from landscape import area, grid, ground_at, group, noise, smooth, surface, terrain_tree, vertex_tint
from mountain_light import ClearAir, CloudBand, cloud_volume, set_views, setup_scene
from pingxi_coppices import crown_templates, field_edges, hillside_copses, leafy_material
from pingxi_houses import houses
from pingxi_land import ground, trees, verge
from pingxi_layout import ROOT, VIEWS
from pingxi_materials import materials, metric_uvs, sackcloth
from surface_scans import packed_image
from workshop_props import fibre_palette, finish, village_cart


def dawn(scene, air):
    sky_path = ROOT.parent / "cangbo-gorge-2026-11-17/Textures/approaching_storm_4k.hdr"
    world = bpy.data.worlds.new("Thin morning cloud above the fields")
    world.use_nodes = True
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
    sun.rotation_euler = (-Vector((-.83, -.54, .46))).to_track_quat("-Z", "Y").to_euler()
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
    records, groves = [], []
    crowns = crown_templates(m["bark"], m["elm"])
    for i, (distance, peak, spread, seed) in enumerate(((109, 24, 90, 403), (232, 50, 135, 808), (420, 84, 244, 444))):
        x, y = np.meshgrid(np.linspace(-spread * 1.82, spread * 1.83, 205), np.linspace(distance - 54, distance + 180, 155))
        dome = np.exp(-((y - distance - 52 + 20 * np.sin(x * .027)) / 84) ** 2)
        flank = .68 + .20 * np.sin(.018 * x + .7 * i) + .19 * noise(x, y, 42, seed)
        z = -1.11 + (peak * flank * dome - 3.6 + 5.6 * noise(x, y, 29, seed + 11)) * smooth(distance - 57, distance - 7, y)
        grade = z / 1.39
        ledges = (grade - np.floor(grade))
        terrace = smooth(.74, .97, ledges) - .83 * ledges
        rows = smooth(.38, .69, noise(x, y, 30.5, seed + 1) * .5 + .5)
        z += 1.21 * rows * terrace
        z += dome * (3.1 + .052 * peak) * (noise(x,y,16,seed+21) + .48*noise(x,y,7.5,seed+17))
        m_ground = surface(f"Terrace soils at depth {i + 1}", (.13, .169, .093), .85)
        hill = grid(f"Terraced ridge {i + 1}", x, y, z, collection, m_ground, "field_ridge")
        colors = np.array((.059, .089, .034)) + rows[..., None] * np.array((.072, .061, .024))
        plots = smooth(.22,.80, .5+.34*np.sin((z+.9*noise(x,y,15,seed+4))*2.83) + .30*noise(x,y,10,seed+3))
        colors *= (.53 + .72 * plots + .35 * noise(x, y, 8.2, seed + 2))[..., None]
        vertex_tint(hill, colors.reshape(-1, 3), "Fields and windbreaks")
        ns, ls = m_ground.node_tree.nodes, m_ground.node_tree.links
        colors = ns.new("ShaderNodeAttribute")
        colors.attribute_name = "Fields and windbreaks"
        ls.new(colors.outputs["Color"], ns["Principled BSDF"].inputs["Base Color"])
        terrain = terrain_tree([hill]).tree
        hillside_copses(groves, terrain, distance, spread, seed, rng)
        for _ in range(790):
            px, py = rng.uniform(-spread, spread), rng.uniform(distance - 19, distance + 145)
            if rng.random() > .29 + float(noise(px, py, 27, seed + 5)) * .41:
                continue
            height = ground_at(terrain, px, py)
            records.append({"position": (px, py, height - .20), "variant": rng.randrange(3),
                            "scale": rng.uniform(.29, .66), "rotation": rng.uniform(0, math.tau)})
    field_edges(collection,crowns,groves)
    scatter_object("Tree breaks between terraced fields", records, prototypes, collection)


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
    houses(frontage, m)
    verge(dressing, land, m)
    trees(dressing, land, m)
    terraces(distances, m)
    metric_uvs()
    dawn(scene, air)
    set_views(scene, VIEWS)
    return scene
