"""A continuous silk-black coil fitted to the original sculpt's knot and silver comb."""

import math
from itertools import pairwise

import numpy as np
from lib import scene, texture
from lib.paths import require
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from wanqing_mesh import components

from . import silver, tassels, winding
from .binding import positions
from .feather import check_folds
from .fringe import rolled_knot
from .geometry import unit
from .loom import slope, smooth
from .surfaces import surface_maps, write_data

NAME = "Coiled hair"
PIN = ("Hairpin", "Hairpin_Bead", "Hairpin_Tassel silk")
RINGS, MERIDIANS = 47, 64
EYELET_VERTICES = 132


def maps(folder, size=1024):
    """U crosses the twists. V follows one turn, with value and tangent continuous at the back."""
    axis = math.tau * (np.arange(size, dtype=np.float32) + .5) / size
    u, v = axis[None, :], -axis[:, None]
    colour, height, roughness = winding.dye(u, v)
    write_data(folder / "Coil.png", texture.srgb(colour))
    surface_maps(folder, "Coil", slope(height), roughness)


def coil(collection, shape, material):
    """Draw one closed surface around the measured knot. Poles are single shared vertices."""
    rings, segments = RINGS, MERIDIANS
    axis = unit(shape.axis)
    across = unit(np.cross(axis, np.array([0., 1., 0.])))
    other = np.cross(axis, across)
    polar = np.arange(1, rings)[:, None] * (np.pi / rings)
    theta = np.arange(segments)[None, :] * (math.tau / segments)
    circle = np.cos(theta)[..., None] * across + np.sin(theta)[..., None] * other
    radial = np.sin(polar)[..., None] * circle
    vertical = np.cos(polar)[..., None] * axis
    # Cross the hair over the crest while keeping the lower rings in the
    # same order for the narrow ribbon worn beside the river.
    cross, flow = winding.directions(rings, segments)
    lift = winding.relief(cross, flow)
    free = smooth(-.23, .74, np.cos(polar))
    depth = lift[1:-1, :-1] * (.23 + .77 * free)
    depth += .0023 * smooth(.49, .86, np.cos(polar))
    points = (shape.centre + shape.radius * radial + shape.height * vertical + depth[..., None] * (radial + vertical))
    top = shape.centre + (shape.height + .0023 + lift[0, 0]) * axis
    foot = shape.centre - (shape.height + .23 * lift[-1, 0]) * axis
    points = rolled_knot(np.vstack((top, points.reshape(-1, 3), foot)))

    grid = np.arange(1, len(points) - 1).reshape(rings - 1, segments)
    grid = np.vstack((np.zeros(segments, int), grid, np.full(segments, len(points) - 1)))
    corners, starts, uv = [], [], []
    for row in range(rings):
        for col in range(segments):
            starts.append(len(corners))
            # Follow increasing polar angle before going around the axis. Only triangles meet a pole.
            face = [(row, col), (row + 1, col), (row + 1, col + 1), (row, col + 1)]
            if row == 0:
                face.pop()
            elif row == rings - 1:
                face.pop(2)
            rows, columns = np.asarray(face).T
            corners.extend(grid[rows, columns % segments])
            uv.extend(winding.chart(cross[rows, columns], flow[rows, columns], front=col < segments // 2))
    obj = scene.mesh_object(NAME, points, corners, starts, collection, uv=np.asarray(uv))
    scene.assign(obj, material)
    obj.data.calc_loop_triangles()
    require(all(face.area > 1.e-11 for face in obj.data.loop_triangles), "Collapsed twist in the topknot")
    return obj


def arch(comb):
    """Stand off the upper rim along the tilt of the pin, keeping the eyelets around the shaft.

    In the fitted head's rest space the filigree runs from 1.689 to 1.706 m. Its front is
    towards -Y. Turn the sides outward in X at the eyelets instead of pulling them forward.
    """
    p = positions(comb)
    x, _, z = p.T
    lift = smooth(1.689, 1.706, z - tassels.PIN_SLOPE * x)
    height = .00051 + .00367 * lift
    rim = smooth(.015, .034, np.abs(x))
    p[:, 1] -= height * (1 - rim)
    p[:, 0] += (.00038 + .00117 * lift) * np.sign(x) * rim
    edges = components(comb.data)
    require(len(edges) == 13 and np.count_nonzero(np.diff(edges) == EYELET_VERTICES) == 2,
            "Missing silver strips or eyelets in the H crown")
    for index, (lo, hi) in enumerate(pairwise(edges)):
        if hi - lo != EYELET_VERTICES:
            silver.openwork(p[lo:hi], index, tassels.PIN_SLOPE)
    comb.data.vertices.foreach_set("co", p.astype("f").ravel())
    comb.data.update()


def scrolls(pin):
    """The first and third components are the two curled ends of the pin."""
    bounds = components(pin.data)
    require(len(bounds) == 11, "Broken pin assembly")
    points = positions(pin)
    for i in (0, 2):
        silver.finial(points[bounds[i]:bounds[i + 1]], tassels.PIN_SLOPE)
    pin.data.vertices.foreach_set("co", points.astype("f").ravel())
    pin.data.update()


def bind_strays(fibres, coil):
    """Draw the free arc of each sculpted strand on the upper wrap, burying both ends.

    The same fourteen sections now cover the exposed turn above the band. Sampling the
    whole spiral leaves most of these sections inside the bun and facets its silhouette.
    """
    data = fibres.data
    xyz = positions(fibres).reshape(-1, 14, 2, 3)
    source = xyz.mean(axis=2)
    radii = .5 * np.linalg.norm(xyz[:, :, 1] - xyz[:, :, 0], axis=2)
    origin = positions(coil).mean(axis=0)
    surface = solid(coil)
    rng = np.random.default_rng(449)
    t = np.linspace(0., 1., source.shape[1])
    for index, guide in enumerate(source):
        start = rng.uniform(6.61, 8.54)
        progress = np.linspace(start, rng.uniform(11.31, 13.), len(t))
        arc = np.column_stack([np.interp(progress, np.arange(len(t)), column) for column in guide.T])
        for _ in range(3):
            arc[1:-1] = (arc[:-2] + arc[2:] + 2. * arc[1:-1]) * .25
        direction = unit(arc - origin)
        crest = rng.uniform(.00086, .00191)
        raised = crest * np.sin(math.pi * t) ** .76 - .00065 * np.abs(2 * t - 1) ** 4
        for j, ray in enumerate(direction):
            hit = surface.ray_cast(origin, ray, .075)[0]
            require(hit is not None, f"Missing knot behind lock {index}")
            guide[j] = np.asarray(hit) + ray * raised[j]
        for _ in range(4):
            guide[1:-1] = (guide[:-2] + guide[2:] + 2. * guide[1:-1]) * .25
    tangent = unit(np.gradient(source, axis=1))
    across = unit(np.cross(tangent, source - origin))
    new = source[:, :, None] + across[:, :, None] * radii[:, :, None, None] * np.array([-1., 1.])[None, None, :, None]
    data.vertices.foreach_set("co", new.astype("f").ravel())
    flow = np.repeat(tangent, 2, axis=1)
    data.attributes["Strand direction"].data.foreach_set("vector", flow.astype("f").ravel())
    data.update()


def move_drop(collection):
    """The flute illustration wears the drop on the low, windward scroll."""
    pin, bead, silk = (collection.objects[name] for name in PIN)
    ribbons = positions(silk).reshape(-1, tassels.SECTIONS, 2, 3)
    silver, jade, strands = tassels.change_hook(positions(pin), components(pin.data), positions(bead), ribbons)
    flow = unit(np.gradient(strands.mean(axis=2), axis=1))
    silk.data.attributes["Strand direction"].data.foreach_set("vector", np.repeat(flow, 2, axis=1).astype("f").ravel())
    for obj, coords in ((pin, silver), (bead, jade), (silk, strands)):
        obj.data.vertices.foreach_set("co", coords.astype("f").ravel())
        obj.data.update()


def solid(obj):
    return BVHTree.FromPolygons(positions(obj).tolist(), [p.vertices[:] for p in obj.data.polygons])


def verify_drop(stage, river):
    """Measure the two moving joints independently of the placement calculation."""
    pin, bead, silk = (stage.objects[name] for name in PIN)
    for obj in (bead, silk):
        require(len(obj.vertex_groups) == 1 and obj.vertex_groups[0].name == "head", f"Loose {obj.name}")
    points, bounds = positions(pin), components(pin.data)
    require(len(bounds) == 11, "Broken pin assembly")
    face_ids = [p.vertices[0] for p in pin.data.polygons]
    parts = np.searchsorted(bounds, face_ids, side="right") - 1

    def region(part):
        lo, hi = bounds[part:part + 2]
        vertices = points[lo:hi]
        faces = [tuple(i - int(lo) for i in pin.data.polygons[j].vertices) for j in np.flatnonzero(parts == part)]
        return vertices, BVHTree.FromPolygons(vertices.tolist(), faces)

    _, scroll = region(0 if river else 2)
    top, first = region(tassels.UPPER_LINK)
    bottom, second = region(tassels.LOWER_LINK)
    require(not (first.overlap(scroll) or second.overlap(scroll) or first.overlap(second)), "Pin links intersect")
    for samples, surface in ((top, scroll), (bottom, first)):
        require(min(surface.find_nearest(p)[3] for p in samples) < .00015, "Detached hairpin ring")
    cap = points[bounds[-2]:]
    stone = positions(bead).mean(axis=0)
    locks = positions(silk).reshape(-1, tassels.SECTIONS, 2, 3).mean(axis=2)
    require(np.linalg.norm(cap.mean(axis=0) - stone) < .0055, "Detached hairpin bead")
    require(np.max(np.linalg.norm(locks[:, 0] - cap.mean(axis=0), axis=1)) < .0021, "Tassel outside the cap")
    if river:
        require(locks[:, -1, 0].max() < -.113, "Tassel does not follow the breeze")
    else:
        require(locks[:, -1, 0].min() > .08, "Missing high drop")
    hanging = (solid(silk), solid(bead))
    for name in ("Combed crown", "Temple sweep", "Temple wisps", "HairCards_LOD0_crown",
                 "Swept forelocks", "Loose bangs", "Falling sidelocks", "Silhouette Crown"):
        hair = solid(stage.objects[name])
        require(not any(hair.overlap(drop) for drop in hanging), f"Hairpin drop crosses {name}")
    print("Both links held clear of the silver scroll, jade and tassel seated")


def verify(stage, *, river=False):
    """Check the bind geometry. The crown, knot and pin share one rigid head transform."""
    pieces = [stage.objects[name] for name in (NAME, "Crown", "Hairpin")]
    for obj in pieces:
        require(len(obj.vertex_groups) == 1 and obj.vertex_groups[0].name == "head", f"Loose {obj.name}")
    hair, metal, pin = map(solid, pieces)
    # Soldered strips meet one another, but each individual scroll must
    # remain free of folds at the tighter return.
    for piece in pieces[1:]:
        piece.data.calc_loop_triangles()
        triangles = np.asarray([tuple(face.vertices) for face in piece.data.loop_triangles])
        check_folds(positions(piece), triangles, components(piece.data), piece.name)
    require(pin.overlap(hair) and not metal.overlap(hair) and not metal.overlap(pin), "Bent or buried hair ornament")
    # The two small closed rings are the final strokes on either side of the openwork.
    bounds = components(pieces[1].data)
    eyes = np.flatnonzero(np.diff(bounds) == EYELET_VERTICES)
    require(len(eyes) == 2, "Missing eyelet in the crown")
    comb = positions(pieces[1])
    gap = min(hair.find_nearest(point)[3] for point in comb)
    require(gap > .00025, f"Silverwork too close to the coil ({gap * 1.e3:.3f} mm)")
    for i in eyes:
        eye = comb[bounds[i]:bounds[i + 1]]
        centre = eye.mean(axis=0)
        require(pin.find_nearest(centre)[3] < .00165, "Hairpin has slipped outside an eyelet")
    verify_drop(stage, river)
    crown = solid(stage.objects["Silhouette Crown"])
    require(not crown.overlap(metal) and not crown.overlap(pin), "A crown strand crosses the silverwork")
    strays = stage.objects["Silhouette Knot"]
    tips = solid(strays)
    require(not tips.overlap(metal) and not tips.overlap(pin), "A fine strand crosses the pin")
    curls = positions(strays).reshape(46, 14, 2, 3).mean(axis=2)
    for index, lock in enumerate(curls):
        depth = []
        for p in lock:
            hit, normal, _, _ = hair.find_nearest(p)
            depth.append((Vector(p) - hit).dot(normal))
        require(max(depth[0], depth[-1]) < -.0002 and .00015 < max(depth) < .0021, f"Loose topknot hair {index}")
    tangent = unit(np.diff(curls, axis=1))
    require(np.min(np.sum(tangent[:, :-1] * tangent[:, 1:], axis=2)) > math.cos(math.radians(21)), "Angular hair above knot")
    print(f"Crown clearance {gap * 1.e3:.3f} mm at vertices, both eyelets around pin, 46 curved strands anchored")
