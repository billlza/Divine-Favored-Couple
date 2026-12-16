"""Fit the openwork diadem to the combed knot and bind the folded silk beneath it."""

import math

import bpy
import numpy as np
from lib import scene, texture
from lib.paths import require
from surface_image import glaze
from wanqing_lacquer import centre_grid, field
from workshop import MAT

from . import knot
from .binding import positions
from .geometry import unit
from .gestures import attach
from .loom import smooth

NAME = "Celadon knot ribbon"
SEGMENTS = knot.MERIDIANS
ROWS = 16
SILK = "River gauze"


def gauze():
    """Woven lozenges and two silver couching threads in one continuous 22 cm blue silk band."""
    u, v = centre_grid(2048, 128)
    rng = np.random.default_rng(624)
    warp = np.sin(744 * math.tau * u + .43 * np.cos(math.tau * 6 * v))
    weft = np.sin(44 * math.tau * v + .23 * np.cos(math.tau * 73 * u))
    cloud = field(rng, u, v, 17, 4)
    cross = .44 * warp + .33 * weft + .24 * warp * weft
    twist = .5 - .5 * np.cos(math.tau * (202 * u + 11 * v))
    edge = np.minimum(v, 1. - v)
    centre = np.abs((u * 16 + .5) % 1. - .5)
    diamond = centre * 1.41 + np.abs(v - .5)
    thread = np.exp(-np.square((diamond - .229) * 47)) + .54 * np.exp(-np.square((diamond - .303) * 54))
    thread += .826 * np.exp(-np.square((edge - .144) * 86))
    sprig = np.exp(-np.square((np.hypot(centre * 1.3, v - .5) - .064) * 36))
    thread = np.minimum(thread + sprig, 1.) * (.728 + .272 * twist)
    body = (.103, .328, .443) * (1 + .073 * cross + .136 * cloud)[:, :, None]
    body *= (.57 + .43 * smooth(.044, .153, edge))[:, :, None]
    body += ((.646, .761, .749) - body) * (.717 * thread)[:, :, None]
    height = .077 * cross + .211 * thread + .05 * cloud
    rough = .473 + .041 * cross - .156 * thread
    glaze(SILK, texture.srgb(body), rough, height=height)


def tie(coil, rig):
    gauze()
    # Sample the measured meridians of the existing wrap. Subdivide only along the gather.
    ring = positions(coil)[1:-1].reshape(knot.RINGS - 1, SEGMENTS, 3)
    theta = np.arange(SEGMENTS)[None] * (math.tau / SEGMENTS)
    t = np.linspace(0., 1., ROWS)[:, None]
    narrow = .5 + .5 * np.cos(theta - 3.49)
    offset = .72 * np.sin(theta + .24) - .29 * np.cos(2 * theta)
    s = 19.61 + offset + t * (4.61 + 1.23 * narrow)
    j = np.floor(s).astype(int)
    k = np.arange(SEGMENTS)[None]
    start, end = ring[j, k], ring[j + 1, k]
    support = start + (s - j)[:, :, None] * (end - start)
    across = np.roll(support, -1, axis=1) - np.roll(support, 1, axis=1)
    normal = unit(np.cross(np.gradient(support, axis=0), across))
    cord = np.exp(-np.square((t - .071) * 24)) + np.exp(-np.square((t - .929) * 24))
    fold = t * 2.4 + .092 * np.sin(4 * theta + 3 * t) + .13 * np.cos(theta - 2.2 * t)
    swell = .00122 + .00031 * np.sin(math.tau * fold) + .00028 * cord
    # Turn the two hems into the hair. The remaining rows must clear the wrap and the silver comb.
    swell[[0, -1]] = -.00049
    xyz = support + normal * swell[:, :, None]
    index = np.arange(ROWS * SEGMENTS).reshape(ROWS, SEGMENTS)
    next_index = np.roll(index, -1, axis=1)
    faces = np.stack((index[:-1], index[1:], next_index[1:], next_index[:-1]), axis=2)
    u = (index[:-1] % SEGMENTS)[:, :, None] + np.array((0, 0, 1, 1))
    v = faces // SEGMENTS
    uv = np.stack((u / SEGMENTS, 1. - v / (ROWS - 1)), axis=-1)
    collection, = coil.users_collection
    band = scene.mesh_object(NAME, xyz.reshape(-1, 3), faces.ravel(), np.arange(faces.size // 4) * 4,
                             collection, uv=uv.reshape(-1, 2))
    scene.assign(band, MAT[SILK])
    band.data.materials.append(bpy.data.materials["Silk Peacock"])
    stripe = np.isin(v[:, :, 0], [1, ROWS - 3])
    band.data.polygons.foreach_set("material_index", stripe.astype(np.int32).ravel())
    attach(band, rig, "head")


def verify(stage):
    obj = stage.objects[NAME]
    require(len(obj.vertex_groups) == 1 and obj.vertex_groups[0].name == "head", "Loose silk ribbon")
    band = knot.solid(obj)
    for name in ("Crown", "Hairpin", "Combed crown", "HairCards_LOD0_crown", "Silhouette Knot"):
        require(not band.overlap(knot.solid(stage.objects[name])), f"Ribbon intersects {name}")
    hem = band.overlap(knot.solid(stage.objects[knot.NAME]))
    require({i for i, _ in hem} == {edge + j for edge in (0, (ROWS - 2) * SEGMENTS) for j in range(SEGMENTS)},
            "Only the two turned seams of the ribbon should enter the hair")
    faces = [set(f.vertices) for f in obj.data.polygons]
    require(all(faces[i] & faces[j] for i, j in band.overlap(band)), "Folded knot ribbon")
    print("Verified both turned hems of the knot ribbon and its clearance from the silver")
