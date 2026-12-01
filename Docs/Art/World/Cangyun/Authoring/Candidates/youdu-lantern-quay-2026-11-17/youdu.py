"""The lantern-lit outer river street of Youdu at the Yuanchu Festival."""

import numpy as np

from landscape import LONG_CREST, Ridge, axis, grid, group, mountains, surface, terrain_tree
from mountain_light import set_views, setup_scene
from vegetation import WoodlandPatch, grove, woodland_sites
from youdu_boat import build_boat
from youdu_buildings import build_street
from youdu_layout import QUAY_LEVEL, west_bank
from youdu_light import lights_for_dusk
from youdu_materials import materials
from youdu_quay import bridge, build_quay, water
from yueying_flora import willow
from workshop_props import finish, quay_creels


VIEWS = {
    "Youdu_lantern_quay": ((-.62, -10.35, 2.93), (7.06, 32.0, 2.22), 35, (1672, 941)),
}
HILLS = (
    Ridge((-68, 150), 51, 44, 19, .34, LONG_CREST),
    Ridge((54, 176), 62, 42, 19, -.16),
    Ridge((-153, 221), 81, 71, 37, -.22, LONG_CREST),
    Ridge((11, 240), 70, 67, 29, .38),
    Ridge((-69, 316), 99, 104, 43, -.20),
    Ridge((172, 389), 122, 101, 48, -.26, LONG_CREST),
    Ridge((-234, 465), 101, 122, 58, .28),
)


def hills_and_willows(ground, plants, m):
    u = axis(((-565, 8), (-191, 4.1), (-65, 2.3), (75, 2.3), (215, 4.4), (577, 8)))
    v = axis(((58, 4.3), (120, 2.5), (237, 2.9), (410, 5.2), (697, 8)))
    x, y = np.meshgrid(u, v)
    z = mountains(x, y, HILLS, -5.9, 455)
    slopes = grid("Layered wooded hinterland beyond both wards", x, y, z, ground, m["field"], "low_wooded_hills")
    for i, rgb in enumerate(((.037, .061, .050), (.064, .088, .065), (.084, .099, .062))):
        m[f"pine{i}"] = surface(f"Distant treetop shade {i + 1}", rgb, .86)
    patches = (
        WoodlandPatch((-62, 151), (35, 28), 144, (.62, 1.04)),
        WoodlandPatch((44, 189), (48, 36), 157, (.65, 1.16)),
        WoodlandPatch((-126, 242), (65, 67), 148, (.69, 1.27)),
        WoodlandPatch((-18, 236), (49, 58), 125, (.55, .93)),
    )
    sites = (site for site in woodland_sites(patches, 4877) if site[1] > 129 or abs(site[0]) > 30)
    adjoining = ((-44, 146, .95, 0), (-32, 151, .84, 3), (18, 147, 1.05, 2), (53, 139, .94, 1))
    grove(terrain_tree([slopes]).tree, plants, m, adjoining, sites, 298)
    for x, y in ((float(west_bank(31.4) - 2.43), 31.4), (float(west_bank(55.2) - 1.22), 55.2),
                 (13.74, 25.9), (11.70, 51.42), (13.82, 73.9)):
        willow(x, y, QUAY_LEVEL - .068, plants, m)


def build():
    scene = setup_scene("Cangyun • Youdu lantern quay")
    quay = group("Masonry quays, moorings and paving")
    crossing = group("Arch bridge, treads and stone railings")
    houses = group("Open street-front buildings")
    props = group("Reeds, pottery, woven baskets and shop props")
    fleet = group("Festival tower boat")
    river = group("Wet river channel")
    ground = group("Low hills beyond the city")
    vegetation = group("Overhanging willows and distant tree cover")
    lights = group("Evening sky and atmosphere")
    m = materials()
    build_quay(quay, m)
    creels = quay_creels(QUAY_LEVEL)
    finish(creels, dict(wood=m["wood"], darkwood=m["oldwood"], reed=m["cane"], rope=m["rope"]))
    bridge(crossing, m)
    water(river)
    build_street(houses, props, m)
    build_boat(fleet, quay, m)
    hills_and_willows(ground, vegetation, m)
    lights_for_dusk(scene, lights)
    set_views(scene, VIEWS)
    return scene
