"""Shared mountain heightfields and surface sampling."""

from dataclasses import dataclass
import math
from pathlib import Path
import sys

from mathutils import Vector
import numpy as np

HERE = Path(__file__).resolve().parent
AUTHORING = HERE.parents[1]
sys.path[:0] = [str(AUTHORING), str(HERE.parent / "wanqing-valley-2026-11-12")]
from build_wanqing_hut_study import area, camera, surface
from build_wanqing_region_study import group, mesh_object, require, terrain_tree
from build_valley import axis, grid, mix, noise, rock_mass, smooth, surface_material, vertex_tint


FOLDED_CREST = (0, .22, .46, .76, .94, .93, 1, .90, .73, .35, 0)
SADDLE_CREST = (0, .30, .64, .90, .98, .74, .86, 1, .76, .38, 0)
LONG_CREST = (0, .29, .67, .89, .97, 1, .98, .92, .81, .49, 0)


@dataclass(frozen=True)
class Ridge:
    center: tuple[float, float]
    half_width: float
    half_depth: float
    rise: float
    lean: float
    crest: tuple[float, ...] = FOLDED_CREST


def terrain(name, xs, ys, height, path, materials, collection, *, trail_rock=0):
    x, y = np.meshgrid(xs, ys)
    z = height(x, y)
    gx = np.gradient(z, xs, axis=1)
    gy = np.gradient(z, ys, axis=0)
    steep = smooth(.43, 1.15, np.hypot(gx, gy) + noise(x,y,8.5,135)*.22)
    dust = .5 + .24*noise(x,y,35,44) + .22*noise(x,y,7.7,54) + .07*noise(x,y,2.2,78)
    soil = mix(np.array((.032,.054,.027)),np.array((.132,.158,.079)),dust[...,None])
    strata = .48 + .27 * noise(x + y * .33, z * 2.1, 21, 22)
    strata += .18 * noise(x - y * .19, z * 3.7, 8.3, 25)
    stone = mix(np.array((.040,.059,.077)),np.array((.246,.257,.265)),strata[...,None])
    tint = mix(soil,stone,steep[...,None])
    trail = mix(np.array((.104,.097,.072)),np.array((.238,.193,.131)),dust[...,None])
    wear = path(x, y)
    tint = mix(tint, trail, wear[..., None])
    obj = grid(name,x,y,z,collection,materials["ground"],"heightfield")
    vertex_tint(obj,tint.reshape(-1,3),"TerrainTint")
    exposure = obj.data.attributes.new("Exposed rock", "FLOAT", "POINT")
    exposed = steep * (1 - .71 * wear) + trail_rock * wear * (.77 + .23 * noise(x, y, 2.6, 124))
    exposure.data.foreach_set("value", np.asarray(np.clip(exposed, 0, 1), dtype=np.float32).ravel())
    return obj


def mountains(x, y, ridges, baseline, seed):
    """Join asymmetric rock faces, shoulders, and saddles into one heightfield."""
    wx = x + 24 * noise(x, y, 133, seed) + 6 * noise(x, y, 31, seed + 1)
    wy = y + 23 * noise(x, y, 157, seed + 2)
    uplift = np.zeros_like(wx)
    flank = np.zeros_like(wx)
    for ridge in ridges:
        cx, cy = ridge.center
        along = (wx - cx + (wy - cy) * ridge.lean) / ridge.half_width
        across = (wy - cy) / ridge.half_depth - .14 * np.sin(3.2 * along)
        # A steep valley face opens out into a wider foot and a gentler back slope.
        along /= 1 + .28 * smooth(.20, 1.18, abs(across))
        crown = np.interp(along, np.linspace(-1, 1, len(ridge.crest)), ridge.crest)
        face = np.interp(across, (-1.42, -.91, -.57, -.34, -.19, -.02, .18, .41, .8, 1.37),
                         (0, .12, .30, .51, .77, .95, 1, .88, .50, 0))
        profile = crown * face
        candidate = ridge.rise * profile
        gap = candidate - uplift
        flank = mix(flank, 1 - smooth(.65, .96, profile), smooth(-14, 14, gap))
        # Low passes join adjacent masses without adding height to the valley floor.
        join = 1 - smooth(0, 18, abs(gap))
        foot = smooth(7, 25, np.minimum(uplift, candidate))
        uplift = np.maximum(uplift, candidate) + 5 * foot * join
    exposed = smooth(12, 96, uplift)
    ribs = 1 - abs(noise(wx + wy * .51, wy * .32, 46, seed + 7))
    clefts = noise(wx - wy * .33, wy * .41, 24, seed + 6)
    chips = noise(x + y * .18, y, 12.9, seed + 4)
    # Faults cut the flanks more deeply than the crest and keep the summit broad.
    faults = (.29 + .71 * flank) * (.114 * ribs**2 + .069 * clefts + .028 * chips)
    relief = uplift * (.95 + exposed * faults)
    bedding = (relief + .14 * wx - .078 * wy + 12 * clefts) * .113
    ledges = np.sin(bedding) + .24 * np.sin(2 * bedding)
    return baseline + relief + (2 + 1.4 * abs(clefts)) * exposed * ledges


def ground_at(ground, x, y):
    p,_,_,_ = ground.ray_cast(Vector((x,y,2200)),Vector((0,0,-1)),4000)
    require(p is not None,f"Ground is missing at {x},{y}")
    return p.z


def stone_fragments(name, sites, collection, materials, rng):
    """Combine individually oriented, chipped stones into one editable mesh."""
    vertices, faces, indices = [], [], []
    sides = 6
    for x, y, z, size in sites:
        angle = rng.uniform(0, math.tau)
        width = rng.uniform(.51, 1.18) * size
        rims = []
        for side in range(sides):
            t = angle + side * math.tau / sides + rng.uniform(-.19, .19)
            radius = rng.uniform(.63, 1.08)
            rims.append((math.cos(t) * size * radius, math.sin(t) * width * radius))
        start = len(vertices)
        vertices.extend((x + u, y + v, z - .21 * size) for u, v in rims)
        vertices.extend((x + .76 * u, y + .76 * v, z + size * rng.uniform(.21, .66)) for u, v in rims)
        peak = len(vertices)
        vertices.append((x + .12 * size, y, z + .69 * size))
        faces.append(tuple(start + i for i in reversed(range(sides))))
        section = rng.randrange(len(materials))
        indices.append(section)
        for i in range(sides):
            j = (i + 1) % sides
            faces.extend(((start + i, start + j, start + j + sides, start + i + sides),
                          (start + i + sides, start + j + sides, peak)))
            indices.extend((section, section))
    require(bool(faces), f"No stone fragments defined for {name}")
    obj = mesh_object(name, vertices, faces, collection, materials[0], "rock_fragments")
    for material in materials[1:]:
        obj.data.materials.append(material)
    obj.data.polygons.foreach_set("material_index", indices)
    return obj
