"""Moonlit stone bridge and the Yueying mountain entrance."""

import math
import random

import numpy as np

from architecture import flagstone, lantern
from landscape import (
    LONG_CREST, SADDLE_CREST, Ridge, area, axis, grid, ground_at, group, mesh_object, mix,
    mountains, noise, rock_mass, smooth, stone_fragments, surface, terrain, terrain_tree,
)
from mountain_light import ClearAir, CloudBand, set_views, setup_scene, sky
from mountain_materials import material_set
from vegetation import WoodlandPatch, grove, woodland_sites
from yueying_flora import bank_cover, willow
from yueying_gate import BRIDGE_END, BRIDGE_START, bank_pavilion, bridge, gallery, mountain_gate

VIEWS = {
    "Yueying_moonlit_gate": ((.30, -38.4, 2.68), (.28, 15.2, 5.56), 40, (1672, 941)),
}
RIDGES = (
    Ridge((-81, 136), 56, 71, 87, -.22, LONG_CREST),
    Ridge((92, 157), 61, 76, 93, .24),
    Ridge((-141, 246), 78, 96, 126, -.15, LONG_CREST),
    Ridge((146, 278), 77, 107, 134, .18, SADDLE_CREST),
    Ridge((-146, 355), 94, 115, 147, .20),
    Ridge((216, 451), 124, 134, 190, -.21, LONG_CREST),
    Ridge((-191, 526), 136, 190, 208, -.19, SADDLE_CREST),
    Ridge((163, 591), 129, 166, 201, .29),
    Ridge((-54, 760), 106, 157, 207, -.20, LONG_CREST),
    Ridge((156, 938), 217, 197, 286, .26, SADDLE_CREST),
    Ridge((-241, 1150), 224, 248, 403, -.24),
    Ridge((236, 1640), 321, 287, 484, .13, LONG_CREST),
)
FORESTS = (
    WoodlandPatch((-54, 62), (35, 43), 290), WoodlandPatch((58, 57), (41, 48), 320),
    WoodlandPatch((-82, 134), (52, 61), 475), WoodlandPatch((81, 126), (49, 54), 405),
    WoodlandPatch((-133, 215), (88, 87), 423), WoodlandPatch((103, 244), (61, 89), 441),
    WoodlandPatch((-98, 291), (57, 66), 270), WoodlandPatch((214, 363), (94, 91), 283),
)


def path_mask(x, y):
    return (1 - smooth(2.27, 4.15, abs(x - .30 * np.sin(y * .26)))) * (1 - smooth(8, 16, y))


def field(x, y):
    wild = mountains(x, y, RIDGES, -34 + .037 * np.maximum(y, 0), 512)
    valley = (1 - smooth(40, 87, abs(x))) * smooth(-100, -62, y) * (1 - smooth(38, 125, y))
    water_edge = ((x + 1.25) / 31.0) ** 2 + ((y + 8.55 + .89 * np.sin(x * .18)) / 15.4) ** 2
    pool = 1 - smooth(.71, 1.16, water_edge + .13 * noise(x, y, 6.1, 520))
    below_bridge = smooth(BRIDGE_START, BRIDGE_START + 3, y) * (1 - smooth(BRIDGE_END - 3, BRIDGE_END, y))
    pool *= mix(1, below_bridge, 1 - smooth(2.56, 4.3, abs(x)))
    pool *= smooth(1.8, 4.1, np.hypot(x + 8.05, y + 22.55))
    bank = .92 + 1.63 * smooth(5.0, 12.0, y) + .52 * noise(x, y, 5.9, 278)
    bank = mix(bank, .93 + 1.49 * smooth(5.3, 12.1, y), path_mask(x, y) * .89)
    return mix(wild, mix(bank, -1.92 + .29 * noise(x, y, 7.0, 502), pool), valley)


def reflective_pond(collection):
    material = surface("Deep jade pond with soft ripples", (.032, .059, .070), .10, .17)
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = nodes["Principled BSDF"]
    shader.inputs["Transmission Weight"].default_value = .31
    shader.inputs["IOR"].default_value = 1.333
    coords = nodes.new("ShaderNodeTexCoord")
    stretch = nodes.new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = (1.2, 4.2, .5)
    links.new(coords.outputs["Object"], stretch.inputs[0])
    ripples = nodes.new("ShaderNodeTexNoise")
    ripples.inputs["Scale"].default_value = 1.1
    ripples.inputs["Detail"].default_value = 2.30
    links.new(stretch.outputs["Vector"], ripples.inputs["Vector"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .27
    bump.inputs["Distance"].default_value = .025
    links.new(ripples.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    x, y = np.meshgrid(np.linspace(-44, 44, 94), np.linspace(-27, 11, 81))
    grid("Yueying pond water", x, y, np.zeros_like(x), collection, material, "pond_surface")


def moon(lights):
    material = surface("Ivory moon at blue hour", (.62, .58, .48), .74)
    shader = material.node_tree.nodes["Principled BSDF"]
    shader.inputs["Emission Color"].default_value = (.92, .81, .63, 1)
    shader.inputs["Emission Strength"].default_value = 3.7
    x, y, z, radius = 70, 309, 94, 2.20
    vertices = [(x + radius * math.cos(t), y, z + radius * math.sin(t))
                for t in np.linspace(0, math.tau, 52, endpoint=False)]
    mesh_object("Moon disk", vertices, [tuple(range(len(vertices)))], lights, material, "moon")


def paving(ground, masonry, materials):
    rng = random.Random(9022)
    for y in np.arange(-38.6, BRIDGE_START + .12, .74):
        cuts = np.array((-2.92, -1.45, .10, 1.42, 2.92))
        cuts[1:-1] += [rng.uniform(-.41, .41) for _ in cuts[1:-1]]
        for a, b in zip(cuts, cuts[1:]):
            x = (a + b) * .5 + .30 * math.sin(.20 * y)
            tile = flagstone("Approach flagstone", (x, y, ground_at(ground, x, y) + .011),
                             (b - a - .028, rng.uniform(.64, .79), .147), masonry,
                             rng.choice(materials["flagstones"]), rng)
            tile.rotation_euler.z = rng.uniform(-.14, .14)
    chips = [(x, y, ground_at(ground, x, y), rng.uniform(.04, .15))
             for x, y in ((rng.choice((-1, 1)) * rng.uniform(2.90, 4.18), rng.uniform(-37.8, -17.9))
                          for _ in range(306))]
    stone_fragments("Wet approach chips", chips, masonry, materials["flagstones"], rng)


def stone_banks(ground, rocks, m):
    rng = random.Random(4107)
    for index in range(67):
        t = rng.uniform(0, math.tau)
        x = 29.3 * math.cos(t) + rng.uniform(-3.0, 2.9)
        y = -7.45 + 12.85 * math.sin(t) + rng.uniform(-1.95, 1.59)
        if abs(x) < 4.4:
            continue
        size = rng.uniform(.34, 1.62)
        rock_mass(f"Wet bank {index + 1}", rocks, m["ledge"], (x, y, ground_at(ground, x, y) - .35 * size),
                  (size, .79 * size, 1.17 * size), rng.uniform(-.46, .43), rng, layers=9, sides=12)
    for index, (x, y, width, depth, height) in enumerate((
            (-6.1, -23.2, 2.6, 1.9, 1.84), (6.2, -21.4, 1.9, 1.4, 1.35),
            (-9.3, -11.2, 2.0, 1.81, 3.8), (-11.2, -10.2, 1.9, 1.4, 3.0),
            (10.8, -17.4, 2.1, 1.8, 1.26), (13.0, -6.4, 2.2, 1.51, 2.51))):
        rock_mass(f"Limestone rooted in the pond bank {index + 1}", rocks, m["cliff"],
                  (x, y, max(-.66, ground_at(ground, x, y)) - .55), (width, depth, height),
                  .11 * (-1) ** index, rng, layers=25, sides=18)


def build():
    scene = setup_scene("Cangyun • Yueying moonlit mountain gate")
    rocks = group("Pond banks and wooded ravines")
    masonry = group("Stone bridge, mountain gate and galleries")
    water = group("Reflecting pond")
    vegetation = group("Willow, reeds and pines")
    lights = group("Moon, evening haze and lanterns")
    m = material_set()
    for stone in m["flagstones"]:
        shader = stone.node_tree.nodes["Principled BSDF"]
        shader.inputs["Coat Weight"].default_value = .28
        shader.inputs["Coat Roughness"].default_value = .16
    xs = axis(((-1320, 14), (-530, 7.7), (-126, 3.4), (-42, .93), (42, .56), (127, 3.6), (570, 7), (1330, 14)))
    ys = axis(((-145, 6.2), (-46, 1.3), (36, .54), (141, 2.7), (510, 4.5), (1050, 7.5), (2330, 13)))
    ground = terrain("Yueying pond basin and woodland", xs, ys, field, path_mask, m, rocks, trail_rock=.73)
    tree = terrain_tree([ground]).tree
    reflective_pond(water)
    stone_banks(tree, rocks, m)
    paving(tree, masonry, m)
    bridge(0, 0, masonry, m)
    mountain_gate(masonry, lights, m)
    for x in (-19.86, 19.86):
        gallery(x, 16.08, 21.68, masonry, lights, m)
    bank_pavilion(16.8, -.25, 1.55, ground_at(tree, 16.8, -.25) - .28, masonry, lights, m)
    for x, y, scale in ((-4.2, -23.8, 1.05), (4.8, -19.4, .83), (-7.3, -14.7, .85), (-6.8, 1.4, .78)):
        lantern("Pond bank stone light", x, y, max(.10, ground_at(tree, x, y)), scale, masonry, m)
    willow(-8.05, -22.55, ground_at(tree, -8.05, -22.55), vegetation, m)
    bank_cover(tree, vegetation, m)
    heroes = ((-18.8, 9.6, 1.12, 1), (19.9, 6.8, .87, 0), (-11.8, 7.2, .81, 2), (29.5, -7.0, 1.23, 3))
    forest = (site for site in woodland_sites(FORESTS, 6623) if site[1] > 24 or abs(site[0]) > 42)
    scene["tree_instances"] = grove(tree, vegetation, m, heroes, forest, 3398)
    sky(scene, lights, (.64, .74, 1), (.34, .87, .34), (0, 820, 340), (
        CloudBand(17, 17, .0081, 71), CloudBand(81, 30, .0074, 160), CloudBand(184, 39, .0044, 350),
    ), ClearAir((0, -12), 33, 109), ambient_strength=.56, horizon=(.20, .27, .43),
        cloud_tint=(.46, .56, .76), sun_energy=1.46, sky_strength=.63)
    area("Blue light over the bridge approach", (-5.2, -24, 15.2), (0, -3, 1.4), 2310, (.68, .79, 1), 17.3, lights)
    moon(lights)
    set_views(scene, VIEWS)
    return scene
