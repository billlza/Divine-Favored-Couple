"""Inspect the reopened street joinery, not the paths used to generate it."""

import bpy
import numpy as np
from landscape import ground_at, require
from mathutils import Vector
from mathutils.geometry import convex_hull_2d
from pingxi_wicker import NAME, SPAN, UV, stripped
from townsfolk.check import Surface


def grain():
    """Compare both borders and a displaced repeat of the five unquantised fields."""
    scale = np.arange(1025) / 1024
    u, v = np.meshgrid(scale, scale)
    fields = stripped(u, v)
    require(np.array_equal(fields[0], fields[-1]) and np.array_equal(fields[:, 0], fields[:, -1])
            and np.array_equal(fields, stripped(u - 2, v + 1)), "Visible join in the fibre pattern")
    # A metre of travel across the grain must vary more than a metre along it,
    # including roughness. A directionless dust layer can drown out the ribs.
    across = np.diff(fields, axis=1).std(axis=(0, 1)) / SPAN[0]
    along = np.diff(fields, axis=0).std(axis=(0, 1)) / SPAN[1]
    require(np.all(along > 0) and np.all(across > 4 * along), "Missing longitudinal grain")


def lengths(part):
    """Recover capped pieces in mesh order and verify the continuous lengthwise charts."""
    part.unfolded()
    mesh = part.obj.data
    require(mesh.materials[0].get("scan_sources") == NAME, f"Missing grain on {part.obj.name}")
    chart = mesh.uv_layers[UV].uv
    uv = np.empty((len(chart), 2), np.float32)
    chart.foreach_get("vector", uv.ravel())
    caps = [p for p in mesh.polygons if p.loop_total != 4]
    require(len(caps) > 0 and len(caps) % 2 == 0, "An open wicker end")
    first = 0
    for bottom, top in zip(caps[::2], caps[1::2], strict=True):
        sides = bottom.loop_total
        begin, end = min(bottom.vertices), max(top.vertices) + 1
        points = part.points[begin:end].reshape(-1, sides, 3)
        require(top.index == bottom.index + 1 and top.loop_total == sides, "Mismatched end caps")
        course = uv[first:bottom.loop_start].reshape(len(points) - 1, sides, 4, 2)
        require(np.allclose(course[:, -1, 1, 0] - course[:, 0, 0, 0], SPAN[0])
                and np.array_equal(course[:, 1:, 0], course[:, :-1, 1])
                and np.array_equal(course[1:, :, 0], course[:-1, :, 3])
                and np.all(course[:, :, 2] > course[:, :, 0]), "Split or folded stem UV")
        first = top.loop_start + sides
        yield points
    require(first == len(uv), "Incomplete wicker charts")


def crossing(part, point, direction):
    """Find both skins from opposite sides of the opening."""
    faces = []
    for sign in (-1, 1):
        hit = part.tree.ray_cast(point + direction * (.32 * sign), -sign * direction, .64)[0]
        require(hit is not None, f"Missing contact on {part.obj.name}")
        faces.append((hit - point).dot(direction))
    require(faces[0] < faces[1], "No thickness across a willow crossing")
    return faces


def woven_window(opening, wall):
    parts = {p.get("asset_role"): p for p in opening.children}
    rods, strips = (Surface(parts[label]) for label in ("wattle_uprights", "wattle_strips"))
    rods.separate(strips)
    for part in (rods, strips):
        wall.separate(part)
    uprights = [p.mean(axis=(0, 1)) for p in lengths(rods)]
    weft = [p.mean(axis=1) for p in lengths(strips)]
    require(len(uprights) == 13 and len(weft) == 22, "Incomplete weave")
    # Probe through the actual intersections in the house's world frame. Neither
    # the two standing gable screens nor the rotated cottages are axis aligned.
    axes = opening.matrix_world.to_3x3()
    direction = axes @ Vector((0., 1., 0.))
    shifts = np.empty((len(weft), len(uprights)))
    for row, strip in enumerate(weft):
        for column, pole in enumerate(uprights):
            k = np.argmin(np.linalg.norm(strip[:, :2] - pole[:2], axis=1))
            # The centre line lies on a mesh edge. Probe on the adjacent
            # triangle, 40 microns across the 15–19 mm diameter of the post.
            point = Vector((*pole[:2], strip[k, 2])) + axes @ Vector((.00004, 0., 0.))
            require(wall.tree.ray_cast(point - direction * .32, direction, .64)[0] is None, "Plaster behind the woven opening")
            front, back = crossing(rods, point, direction)
            low, high = crossing(strips, point, direction)
            shifts[row, column] = low - back if low > back else high - front
    require(np.all(shifts[:, 1:] * shifts[:, :-1] < 0) and np.all(shifts[1:] * shifts[:-1] < 0),
            "Missed an over-under turn in the weave")
    gaps = np.abs(shifts)
    require(.00022 < gaps.min() and gaps.max() < .00056, f"Loose willow on {opening.name}")
    return gaps


def brace_seats(brace):
    """Both end centres must lie within solid timber, clear of the corner bevels."""
    feet = Surface(brace).points.reshape(2, -1, 3).mean(axis=1)
    for point, label in zip(feet, ("Exposed hewn post", "Rain-dark bargeboard"), strict=True):
        wood = [o for o in brace.parent.children if o.name.startswith(label)]
        for obj in wood:
            local = np.asarray(obj.matrix_world.inverted() @ Vector(point))
            if np.all(local > np.min(obj.bound_box, axis=0) + .018) and np.all(local < np.max(obj.bound_box, axis=0) - .018):
                break
        else:
            raise ValueError(f"{brace.name} misses its {label}")


def windows(scene):
    graph = bpy.context.evaluated_depsgraph_get()
    panels = [o for o in scene.objects if o.get("asset_role") == "window_wall"]
    braces = [o for o in scene.objects if o.name.startswith("Diagonal eave brace")]
    require(len(panels) == 13 and len(braces) == 24, "Missing clay returns or eave braces")
    for brace in braces:
        brace_seats(brace)
    woven, shut = [], 0
    for panel in panels:
        wall = Surface(panel.evaluated_get(graph))
        for opening in panel.parent.children:
            if opening == panel:
                continue
            boards = [obj for obj in opening.children if obj.name.startswith("Worn vertical shutter board")]
            if boards:
                require(len(boards) == 7, "Broken shutter")
                for board in boards:
                    wall.separate(Surface(board.evaluated_get(graph)))
                shut += 1
            else:
                woven.append(woven_window(opening, wall))
    require(len(woven) == 9 and shut == 5, "Unexpected window count")
    return {"woven": len(woven), "shutters": shut, "braces": len(braces), "crossings": int(np.size(woven)),
            "clearance_mm": [round(float(test(woven) * 1000), 4) for test in (np.min, np.max)]}


def cord_chart(obj):
    """A closed ply can wind around both axes of the texture, but it cannot break the pattern."""
    mesh = obj.data
    uv = np.empty((len(mesh.loops), 2), np.float32)
    mesh.uv_layers[UV].uv.foreach_get("vector", uv.ravel())
    indices = np.empty(len(uv), np.int32)
    mesh.loops.foreach_get("vertex_index", indices)
    _, first, inverse = np.unique(indices, return_index=True, return_inverse=True)
    offset = (uv - uv[first][inverse.ravel()]) / SPAN[:2]
    require(np.max(np.abs(offset - np.rint(offset))) < 2e-6, f"Loose thread at UV seam on {obj.name}")
    a, b, c, d = uv.reshape(-1, 4, 2).transpose(1, 0, 2)
    require(np.all(b[:, 0] > a[:, 0]) and np.all(d[:, 1] > a[:, 1]) and np.allclose(b - a, c - d, atol=1.e-7),
            f"Folded cord chart on {obj.name}")


def support_margin(stalks, feet):
    """Uniform thin reed walls. Project their area centroid onto the cut ends."""
    a, b, c = stalks.points[stalks.triangles].transpose(1, 0, 2)
    areas = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    centre = np.average((a + b + c) / 3, axis=0, weights=areas)[:2]
    hull = feet[convex_hull_2d([Vector(p) for p in feet])]
    edge = np.roll(hull, -1, axis=0) - hull
    dx, dy = (centre - hull).T
    distances = (edge[:, 0] * dy - edge[:, 1] * dx) / np.linalg.norm(edge, axis=1)
    margin = min(distances * np.sign(distances.mean()))
    require(margin > 0, f"Leaning beyond the footprint of {stalks.obj.name}")
    return round(1000 * float(margin), 2)


def sheaf(obj, support):
    graph = bpy.context.evaluated_depsgraph_get()
    stalks = Surface(obj)
    cords = [Surface(p) for p in obj.parent.children if p.get("asset_role") == "sheaf_cord"]
    require(len(cords) == 2, f"Missing lashings on {obj.name}")
    cords[0].separate(cords[1])
    gaps = []
    for cord in cords:
        cord.unfolded()
        cord.separate(stalks)
        for turn in cord.points.reshape(2, -1, 3):
            gap = min(stalks.tree.find_nearest(p)[3] for p in turn)
            require(0 < gap < .0012, f"Loose lashing on {obj.name}")
            gaps.append(gap)
    roof, = (p for p in obj.parent.children if p.get("asset_role") == "tiled_roof")
    tiles = Surface(roof.evaluated_get(graph))
    stalks.separate(tiles)
    for neighbour in obj.parent.children_recursive:
        if neighbour.type == "MESH" and neighbour != obj and neighbour != roof and neighbour.get("asset_role") != "sheaf_cord":
            other = Surface(neighbour.evaluated_get(graph))
            for bundle in (stalks, *cords):
                bundle.separate(other)
    depths, clearance, feet = [], [], []
    for reed in lengths(stalks):
        x, y, z = reed[0].mean(axis=0)
        feet.append(reed[0, :, :2])
        depths.append(ground_at(support, x, y) - z)
        outside, inside, hollow = reed[-3:]
        wall = np.linalg.norm(outside - inside, axis=1)
        require(.0009 < wall.min() and wall.max() < .0032 and np.min(inside[:, 2] - hollow[:, 2]) > .009,
                f"Broken cut end on {obj.name}")
        for point in outside:
            hit = tiles.tree.ray_cast(point, (0., 0., 1.), 3.)[3]
            require(hit is not None and hit > .12, f"Insufficient headroom above {obj.name}")
            clearance.append(hit)
    require(len(depths) == 54 and min(depths) > .01 and max(depths) < .024, f"Floating or buried reeds on {obj.name}")
    return {"reeds": len(depths), "support_margin_mm": support_margin(stalks, np.concatenate(feet)),
            "headroom_mm": round(1000 * min(clearance), 2),
            "cord_gaps_mm": [round(1000 * d, 3) for d in gaps]}


def check(scene, support):
    grain()
    sheaves = [sheaf(o, support) for o in scene.objects if o.get("asset_role") == "sheaf"]
    ropes = [o for o in scene.objects if o.get("asset_role") == "sheaf_cord" or o.name.startswith("Rope on rain jar")]
    require(len(sheaves) == 4 and len(ropes) == 12, "Missing thatching material or bindings")
    for rope in ropes:
        cord_chart(rope)
    return {"windows": windows(scene), "sheaves": sheaves, "bindings": len(ropes)}
