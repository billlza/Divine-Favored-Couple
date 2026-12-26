"""A continuous road surface, rooted trees, raised field edges and woodland litter."""

import math
import random

import numpy as np
import pingxi_canopy
import pingxi_cartway
from architecture import dressed_stone
from build_valley import axis, prism
from build_wanqing_region_study import scatter_object
from landscape import (
    grid,
    ground_at,
    mesh_object,
    noise,
    smooth,
    stone_fragments,
    terrain_tree,
)
from mathutils import Matrix, Vector
from pingxi_coppices import roadside
from pingxi_foliage import fallen, standing
from pingxi_layout import MORNING_SUN, OLD_TREES, ROUTE, STATIONS, WOODLAND, road
from pingxi_materials import SURFACE_UV, silt
from pingxi_pools import basins, fill, refine
from pingxi_verge import ivies, shingle, tufts

PAVING_END = STATIONS[-1, 0] + 1.


def terrain_height(x, y):
    left, right, height = road(y)
    fringe = np.maximum(left - x, x - right)
    # Carry the exact walking profile beyond the collision line before the verge rises.
    shoulder = smooth(.38, 2.4, fringe)
    falloff = 1 - smooth(5.0, 58.0, y)
    turf = .34 * noise(x, y, 3.66, 565) + .095 * noise(x, y, .98, 509)
    banks = .32 * falloff + .38 * np.exp(-((x + 7.3) / 7.1) ** 2) * falloff
    # Hold a level shoulder through the coarse-grid bend, then drop to the fields.
    field = smooth(63., 95., y)
    ledge = smooth(.5, 6.8, fringe)
    ditch = .54 * smooth(.4, 1.35, fringe) + 1.12 * ledge
    rise = banks + turf
    surface = height + shoulder * ((1 - field) * rise + field * (turf * .85 - ditch - 4 * ledge))
    # Bury the outer skirt inside the overlapping ridge mesh, also beyond the parapet.
    skirt = np.maximum(smooth(9., 19., fringe), smooth(166.3, 168., y))
    return surface - 23 * skirt * field


def road_materials(mesh, palette, x, y):
    """Keep the actual walking strip aligned with the two footfall surfaces."""
    mid_x = .5 * (x[:-1, :-1] + x[1:, 1:])
    mid_y = .5 * (y[:-1, :-1] + y[1:, 1:])
    left, right, _ = road(mid_y)
    crossing = ROUTE["townEntrance"]
    verge = np.maximum(left - mid_x, mid_x - right)
    approach = (mid_y < crossing) & (mid_y > -12) & (verge < .19 + .105 * noise(mid_x, mid_y, .57, 1006))
    paved = (mid_y >= crossing) & (mid_y < PAVING_END) & (verge < .108 + .053 * noise(mid_x, mid_y, .38, 122))
    slots = np.select([approach, paved], [0, 1], 2).astype(np.int32)
    mesh.materials.append(palette["paving"])
    mesh.materials.append(palette["ground"])
    mesh.polygons.foreach_set("material_index", slots.ravel())
    return slots


def street_coordinates(mesh, x, y, slots, offset):
    """Bend the cart ruts with the centre line. Use a separate stone bond inside the town."""
    u = x - .074 * y + .148 * noise(x, y, 3.62, 333)
    v = y + .085 * x + .133 * noise(x, y, 2.28, 347)
    dirt = offset + .5 * pingxi_cartway.SPAN[0]
    travel = y + .21 * noise(x, y, 2.1, 1007) + .058 * noise(x, y, .92, 1008)
    corners = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get("vertex_index", corners)
    slot = np.repeat(slots.ravel(), 4)
    uv = np.column_stack((x.ravel(), y.ravel()))[corners]
    for index, chart in enumerate(((dirt, travel), (u, v))):
        use = slot == index
        uv[use] = np.column_stack((chart[0].ravel(), chart[1].ravel()))[corners[use]]
    mesh.uv_layers.new(name=SURFACE_UV).uv.foreach_set("vector", uv.astype(np.float32).ravel())

    # Every material on a shared edge must finish at the same silt colour.
    groups = np.zeros(len(mesh.vertices), np.uint8)
    np.bitwise_or.at(groups, corners, (1 << slot).astype(np.uint8))
    return ((groups & (groups - 1)) != 0).reshape(x.shape)


def street_finish(mesh, x, y, damp, offset, margin, joints):
    """Track wear, washed-in mud and drips from the eaves all live on the support grid."""
    grain = noise(x, y, .47, 121) + .42 * noise(x, y, .194, 122)
    trample = noise(x, y, .186, 964) + .62 * noise(x, y, .087, 965)
    shoulder = smooth(.18, -.95, margin - .26 * noise(x, y, 1.29, 914))
    color = np.array((.185, .121, .075)) + shoulder[..., None] * np.array((-.058, .025, -.001))
    color *= np.maximum(.17, 1. + .226 * noise(x, y, 3.72, 846) + .192 * grain + .25 * trample)[..., None]
    marks = np.exp(-((np.abs(offset) - .5 * pingxi_cartway.GAUGE) / .175) ** 2)
    passage = smooth(4., 12., y) * smooth(52., 39., y)
    color *= (1. + .24 * marks * passage - .37 * shoulder - .18 * smooth(-4., -8., y))[..., None]
    color *= (1 - .70 * damp)[..., None]

    # Long tongues of earth follow the wheels over the first flagstones.
    edge = np.minimum(np.abs(y - ROUTE["townEntrance"]), np.abs(y - PAVING_END))
    end = np.clip(.92 + .802 * grain + .443 * noise(x, y, 1.32, 931) + .94 * marks, .187, 2.37)
    across = smooth(0., end, edge)
    bank = smooth(-.24, .36 + .25 * grain, margin)
    wash = (1 - across * bank) * smooth(-.69, -.24, margin) * smooth(PAVING_END + 3, PAVING_END, y)
    color *= (1 - .31 * wash)[..., None]
    exposure = np.where(joints, 0, (1 - .966 * wash) * (1 - .754 * damp))
    layer = mesh.color_attributes.new(name="Loam and field edges", type="BYTE_COLOR", domain="POINT")
    layer.data.foreach_set("color", np.dstack((color, exposure)).astype(np.float32).ravel())
    for material, coverage in zip(mesh.materials, (.806, .844, .62), strict=True):
        silt(material, layer.name, coverage)


def ground(collection, m):
    rows = np.unique(np.concatenate((axis(((-14, .108), (43, .74), (168, 1))), STATIONS[:, 0], [ROUTE["townEntrance"]])))
    columns = axis(((-29, .475), (-5, .098), (9, .428), (32, 1)))
    rows, columns = refine(rows, columns)
    x, y = np.meshgrid(columns, rows)
    z, damp = basins(x, y, terrain_height)
    obj = grid("Continuous woodland, footpath and town street", x, y, z, collection, m["cartway"], "walk_surface")
    left, right, _ = road(y)
    profile = y[:, :1]
    centre = .5 * (left + right) + .259 * noise(profile, profile, 4.23, 2191) + .076 * noise(profile, profile, 1.52, 515)
    slots = road_materials(obj.data, m, x, y)
    joints = street_coordinates(obj.data, x, y, slots, x - centre)
    street_finish(obj.data, x, y, damp, x - centre, np.minimum(x - left, right - x), joints)
    return obj


def dry_wall(collection, m, floor, rng):
    for i in range(23):
        y = -.92 + .325 * i
        x = -3.06 + .118 * y + .10 * math.sin(y * .77)
        for level in range(2 + (i < 17)):
            zz = ground_at(floor, x, y) + .038 + .181 * level
            stone = dressed_stone("Uneven courses in the low woodland field wall",
                                  (x - .031 * level, y + .052 * (level % 2), zz),
                                  (rng.uniform(.32, .48), rng.uniform(.27, .36), rng.uniform(.175, .225)),
                                  collection, m["stone"], rng, turn=rng.uniform(-.27, .28))
            stone["walk_obstacle"] = True


def verge(collection, land, m):
    floor = terrain_tree([land]).tree
    rng = random.Random(98422)
    herbs, chips, spare_stones = [], [], []
    for _ in range(1430):
        y = rng.uniform(-8.9, 38.5)
        left, right, _ = road(y)
        sign = rng.choice((-1, 1))
        edge = left if sign == -1 else right
        x = edge + sign * rng.uniform(.67, 2.25)
        z = ground_at(floor, x, y)
        if rng.random() < .68:
            herbs.append((x, y, z - .016, rng.uniform(.12, .46) * (.7 if y > 10 else 1)))
        if rng.random() < .25:
            chips.append((x, y, z - .023, rng.uniform(.042, .145)))
        if rng.random() < .04 and y < 5 and abs(x - edge) > .58:
            spare_stones.append((x, y, z - .067, rng.uniform(.17, .41)))
    standing("Grass blades emerging from the roadside", herbs, collection, m["herbs"], 391, broad=False)
    standing("Low broadleaf plants around the stones", herbs[::5], collection, m["herbs"], 445, broad=True)
    stone_fragments("Small chips and half-buried stones", chips + spare_stones, collection, [m["stone"]], rng)
    tufts(collection, floor, m)
    dry_wall(collection, m, floor, rng)
    fallen(collection, m["herbs"], floor, rng)
    shingle(collection, floor, m)
    fill(collection, m["water"], terrain_height)


def landing_tree(collection, m, floor, library, x, y, radius, height, seed):
    rng = random.Random(seed)
    vertices, faces, shades = [], [], []
    z = ground_at(floor, x, y)
    origin = Vector((x, y, z))
    facing = 1 if x < 0 else -1
    trunk = [origin + Vector((facing * (-.63 * t + .30 * math.sin(t * 6)), .41 * math.sin(t * 5), height * t))
             for t in np.linspace(0, 1, 22)]
    trunk[0].z -= .16
    radii = [float(radius * (.055 + (1 - t) ** .89) * (1 + .53 * math.exp(-t * 18))) for t in np.linspace(0, 1, 22)]
    prism(vertices, faces, shades, trunk, radii, 32, 0, seed)
    ivies(collection, m, trunk, radii, seed + 137)
    for i in range(9):
        a = i * math.tau / 9 + rng.uniform(-.22, .24)
        dx, dy = math.cos(a), math.sin(a)
        length = rng.uniform(.62, 1.48)
        end_x, end_y = x + length * dx, y + length * dy
        left, right, _ = road(end_y)
        end_x = min(end_x, left - .15) if x < 0 else max(end_x, right + .15)
        root_end = Vector((end_x, end_y, ground_at(floor, end_x, end_y) - .068))
        root_high = origin.lerp(root_end, .35) + Vector((0, 0, .18))
        prism(vertices, faces, shades, (origin + Vector((0, 0, .32)), root_high, root_end),
              (.21, .111, .027), 12, 0, seed + i)
    spray_sites = []
    for index in range(18):
        start = trunk[round(7 + 9 * index / 18)]
        turn = index * 2.399963 + rng.uniform(-.44, .44)
        span = rng.uniform(1.40, 2.90)
        along = Vector((math.cos(turn), math.sin(turn), 0))
        tip = start + along * span + Vector((0, .68, rng.uniform(.07, .34)))
        bend = start.lerp(tip, .48) - Vector((0, 0, .08))
        prism(vertices, faces, shades, (start, bend, tip), (.144, .077, .012), 11, 0, turn)
        spray_sites.append((tip, along, True))
        for _ in range(8):
            spread = tip + along * rng.uniform(-.47, .56)
            spread += Vector((-along.y, along.x, .46)) * rng.uniform(-.56, .63)
            twig = bend.lerp(tip, rng.uniform(.4, .90))
            prism(vertices, faces, shades, (twig, twig.lerp(spread, .64), spread), (.022, .012, .003), 6, 0, turn)
            spray_sites.append((spread, spread - twig, False))

    pingxi_canopy.place(collection, library, spray_sites, rng)
    tree = mesh_object("Rooted old tree beside the flying-sword landing", vertices, faces, collection, m["bark"], "hero_tree")
    tree["root"] = (x, y, trunk[0].z)
    tree.data.polygons.foreach_set("material_index", shades)
    tree.data.polygons.foreach_set("use_smooth", [i == 0 for i in shades])


def clearing_edge(x, y, elm, scale, yaw):
    """Let the morning sun through the trees behind the landing.

    Retain the width of the path and the shape of every tree. If a crown
    overhangs the shaft, move the trunk along its bank before planting it.
    Project the rotated boughs, including the full width of each leaf card.
    """
    spawn = ROUTE["spawn"]
    sun = Vector((*MORNING_SUN[:2], 0)).normalized()
    base = Vector((x - spawn["x"], y - spawn["distance"], 0))
    if base.dot(sun) <= 0:
        return y
    across = Vector((-sun.y, sun.x, 0))
    if base.dot(across) < 0:
        across.negate()
    local = Matrix.Rotation(-yaw, 3, "Z") @ across
    nearest = base.dot(across) + scale * min(v.co.dot(local) for v in elm.data.vertices)
    # Half a metre for the traveller, plus the wind envelope and the edge of the shadow filter.
    return y + max(0., .65 - nearest) / across.y


def trees(collection, land, m):
    floor = terrain_tree([land]).tree
    library = [pingxi_canopy.spray(i, m) for i in range(5)]
    for item in OLD_TREES:
        landing_tree(collection, m, floor, library, *item)
    prototypes = roadside(m["bark"], m["elm"])
    rng = random.Random(11618)
    records = []
    for _ in range(180):
        y = rng.uniform(-10.5, 64.5)
        x = rng.choice((-1, 1)) * rng.uniform(4.25 if y < 4 else 12.0, 27.0)
        variant, scale, yaw = rng.randrange(3), rng.uniform(.39, .92), rng.uniform(0, math.tau)
        y = clearing_edge(x, y, prototypes.objects[variant], scale, yaw)
        z = ground_at(floor, x, y) - .07
        records.append({"position": (x, y, z), "variant": variant, "scale": scale, "rotation": yaw})
    scatter_object(WOODLAND, records, prototypes, collection)
