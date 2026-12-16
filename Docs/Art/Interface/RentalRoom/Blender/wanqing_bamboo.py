"""Longitudinal smoked bamboo, etched metal ferrules and individual silk windings."""

import math

import numpy as np
import wanqing_bore as bore
from illustration_paint import srgb
from mathutils.bvhtree import BVHTree
from surface_image import coat
from wanqing_lacquer import centre_grid, field, smooth
from wanqing_mesh import points
from workshop import MAT, empty, material, mesh

PIPE = "Hollow bamboo tube"
LENGTH = bore.LENGTH
BANDS = "Bound metal ferrule"
TURNS = "Binding turn"
STOPS = bore.STOPS


def cane():
    """The sealed culm is darkest by the nodes. Fingering polishes both grip zones."""
    rng = np.random.default_rng(9976)
    u, v = centre_grid(512, 2048)
    twist = u + .0082 * field(rng, u, v, 5, 5) + .0031 * field(rng, u, v, 13, 17)
    length = v * LENGTH
    age = field(rng, u, v, 7, 13)
    fibres = field(rng, twist, v, 91, 7)
    flecks = field(rng, twist, v, 167, 183)
    line = field(rng, twist, v, 31, 9)
    rays = np.maximum(0., fibres + .244 * flecks - .29) ** 2
    streak = .176 * line + .143 * age + .137 * fibres + .089 * flecks + .152 * rays
    offset = length + .00051 * np.cos(math.tau * 4 * u) + .00027 * line
    node = np.minimum(np.abs(offset - .091), np.abs(offset - .3375))
    scar = np.exp(-(node / .00087) ** 2)
    edge = np.exp(-((node - .0017) / .00074) ** 2)
    dark = np.exp(-(node / .0064) ** 2)
    polish = np.exp(-np.square((length - .158) / .034)) + np.exp(-np.square((length - .254) / .033))
    tint = 1.01 + streak + .107 * polish - .294 * dark - .283 * scar + .39 * edge
    colour = (.067, .026, .021) * tint[:, :, None]
    colour += (rays + .25 * edge)[:, :, None] * (.036, .014, .002)
    roughness = .351 + .047 * age + .042 * streak - .103 * polish + .114 * scar
    relief = (.146 * fibres + .067 * flecks + .21 * line) * (1 - .63 * polish) + .43 * dark + .26 * edge - .21 * scar
    return colour, roughness, relief


def silver():
    """Blued silver with a shallow chased wave, brighter lips and narrow turned grooves."""
    rng = np.random.default_rng(5618)
    u, v = centre_grid(512, 192)
    patina = field(rng, u, v, 21, 9)
    tooth = field(rng, u, v, 65, 91)
    lathe = .71 * np.cos(v * math.tau * 61 + .296 * patina) + .29 * tooth
    lip = 1 - smooth((np.minimum(v, 1 - v) - .026) * 13)
    chased = np.exp(-np.square((v - .692 - .051 * np.sin(math.tau * 12 * u)) * 87))
    engraved = np.exp(-np.square((v - .862) * 121)) + np.exp(-np.square((v - .563) * 138))
    bright = 1. + .242 * patina + .086 * tooth + .121 * lathe + 1.26 * lip - .62 * engraved
    colour = (.141, .168, .192) * bright[:, :, None] + (.152, .144, .103) * chased[:, :, None]
    roughness = .37 + .046 * tooth + .073 * patina - .13 * lip - .087 * chased
    return colour, roughness, .038 * lathe + .139 * patina - .469 * engraved - .232 * chased


def silk():
    """Lay the bias across each separately modelled binding turn."""
    u, v = centre_grid(1024, 32)
    cord = np.cos(math.tau * (189 * u + v * 1.63))
    fibre = np.sin(math.tau * (362 * u + v * 1.16))
    burnish = .5 - .5 * np.cos(math.tau * v)
    wet = .86 + .162 * cord + .073 * fibre + .217 * burnish
    colour = (.227, .118, .061) * wet[:, :, None]
    return colour, .573 + .038 * fibre - .108 * burnish, .113 * cord + .039 * fibre


def _piece(parent, name, surface, finish, offset=0.):
    obj = mesh(name, surface.vertices.tolist(), surface.faces.tolist(), finish, parent, (0., 0., offset), True)
    data = obj.data
    if name == PIPE:
        data.materials.append(MAT["Bamboo bore"])
        data.polygons.foreach_set("material_index", surface.slots)
    data.uv_layers.new(name="Grain").data.foreach_set("uv", surface.uv.astype(np.float32).ravel())
    data.update()
    return obj


def flute_prop():
    material("Smoked bamboo", (.072, .035, .028), .37)
    material("Bamboo bore", (.012, .008, .006), .77)
    material("Dark ferrule", (.12, .129, .148), .36, .67)
    material("Thread winding", (.122, .071, .044), .65)
    parent = empty("FlutePerformance")
    _piece(parent, PIPE, bore.tube(), "Smoked bamboo")
    for offset, length, radius in ((0., .012, .0106), (.095, .009, .0100), (.317, .012, .0094), (.482, .022, .009)):
        band = [(radius - .0007, 0.), (radius, .0012), (radius, length / 2), (radius, length - .0012),
                (radius - .0007, length), (radius - .0016, length), (radius - .0016, length / 2), (radius - .0016, 0.)]
        _piece(parent, BANDS, bore.collar(band, 72), "Dark ferrule", offset)
        # The hidden underside is seated 50 microns into the band.
        turn = [(radius - .00005, 0.), (radius + .000116, .000052), (radius + .0002, .00025),
                (radius + .000116, .000448), (radius - .00005, .0005)]
        for row in range(3):
            _piece(parent, TURNS, bore.collar(turn, 72), "Thread winding", offset + .002 + row * .0013)
    return parent


def turned(root):
    tube, = (o for o in root.children if o.name == PIPE)
    bands = [o for o in root.children if o.name.startswith(BANDS)]
    turns = [o for o in root.children if o.name.startswith(TURNS)]
    if len(bands) != 4 or len(turns) != 12 or len(root.children) != 17:
        raise ValueError("Expected a bamboo tube, four ferrules and twelve binding turns")
    return tube, bands, turns


def finish(root):
    for name, factory in (("Smoked bamboo", cane), ("Dark ferrule", silver), ("Thread winding", silk)):
        colour, roughness, relief = factory()
        coat(MAT[name], srgb(colour), roughness, height=relief)
    verify(root)


def verify(root):
    tube, bands, turns = turned(root)
    for piece in (tube, *bands, *turns):
        mesh = piece.data
        if any(face.loop_total != 4 for face in mesh.polygons):
            raise ValueError(f"Expected continuous quad rings on {piece.name}")
        corners = np.empty(len(mesh.loops), np.int32)
        mesh.loops.foreach_get("vertex_index", corners)
        bore.verify_shell(points(mesh), corners.reshape(-1, 4), openings=len(STOPS) if piece == tube else 0)
        if not all(mesh.materials) or len(mesh.uv_layers) != 1:
            raise ValueError(f"Missing finish on {piece.name}")
        uv = np.empty((len(mesh.loops), 2), np.float32)
        mesh.uv_layers.active.uv.foreach_get("vector", uv.ravel())
        if not np.isfinite(uv).all() or np.ptp(uv, axis=0).min() < .99:
            raise ValueError(f"Collapsed finish on {piece.name}")
        mesh.calc_loop_triangles()
        corners = np.empty((len(mesh.loop_triangles), 3), np.int32)
        mesh.loop_triangles.foreach_get("loops", corners.ravel())
        a, b, c = uv[corners].transpose(1, 0, 2)
        ab, ac = b - a, c - a
        area = np.abs(ab[:, 0] * ac[:, 1] - ab[:, 1] * ac[:, 0])
        if np.min(area) <= 1e-11:
            raise ValueError(f"Collapsed turned UV at triangle {np.argmin(area)} on {piece.name}")
    mesh = tube.data
    v = points(mesh)
    if [m.name for m in mesh.materials] != ["Smoked bamboo", "Bamboo bore"] or {f.material_index for f in mesh.polygons} != {0, 1}:
        raise ValueError("Incorrect attribution of bamboo and inner bore")
    if abs(np.ptp(v[:, 2]) - LENGTH) > 1e-6:
        raise ValueError("Wrong bore length or finish")
    surface = BVHTree.FromPolygons(v.tolist(), [f.vertices[:] for f in mesh.polygons])
    for hole in STOPS:
        # The hole clears the upper wall alone. Two rays immediately outside meet solid bamboo.
        for offset in (-.004, 0., .004):
            hit = surface.ray_cast((.021, 0., hole + offset), (-1., 0., 0.), .04)[0]
            if hit is None or not ((hit.x < -.006) if offset == 0. else (hit.x > .008)):
                raise ValueError(f"Blocked or misplaced tone hole at {hole}, {offset}")
    bore.contact_rims(v)
    print("Six open tone holes, four silver ferrules and twelve intact bindings", flush=True)
