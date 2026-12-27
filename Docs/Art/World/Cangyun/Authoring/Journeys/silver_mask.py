"""One chased silver shell, in the native heroine's neutral head coordinates.

The scene carries it as a fitting, not as a second static face in the arena.
Two open eye rims and the lower edge have a physical turned return.
"""

from math import sin, cos, pi, exp
import numpy as np
from book import ASSETS, BASIS

TITLE = "Magic Tower | thirteen, silver face"


def arch(points, count):
    # Equal increments on the traced contour, including both seam ends.
    lengths = np.linalg.norm(np.diff(points, axis=0), axis=1)
    knots = np.r_[0, lengths.cumsum()]
    t = np.linspace(0, knots[-1], count)
    return np.array([np.interp(t, knots, values) for values in np.asarray(points).T]).T


def front(u, h):
    # Millimetres. The bridge stands proud of the sculpted nose. The
    # upper ridge clears the individual swept locks above the brow.
    tip = 5.96 * exp(-(((h - 1525) / 18) ** 2) - (u / 13.7) ** 2)
    slope = 4.1 * max(0.0, min(1.0, (1547 - h) / 38))
    curve = (u / 75) ** 2
    socket = 7.7 * exp(-(((u - 31.4) / 17.97) ** 2) - ((h - 1552) / 14.32) ** 2)
    # Leave the lower seam against the chin and lift the brow over
    # the swept fibres. Roll out the temple before the paired clips.
    brow = 2.22 * exp(-(((h - 1579) / 22) ** 2) - ((u - 34) / 22) ** 2)
    turn = 4.0 * exp(-(((u - 75) / 14) ** 2) - ((h - 1554) / 36) ** 2)
    return 127.39 - 9.11 * curve - 11.77 * curve**3 + tip - slope - socket + brow + turn


def temple_bridge(shell, side):
    """A folded strap with bound edges, captured under a rolled end ferrule."""
    # x, depth and height on the curve to the ear, plus half the strap width.
    path = (
        np.array(
            [
                (74.1, 109.3, 1563, 9.1),
                (78, 107.3, 1563, 7.1),
                (85.1, 101.3, 1563, 5.1),
                (92.1, 90.3, 1565, 3.5),
                (93.3, 64.2, 1567, 3.3),
            ]
        )
        * 0.001
    )
    path[:, 0] *= side
    rails = []
    for sign in (-1, 1):
        rail = path[:, :3].copy()
        rail[:, 2] += sign * path[:, 3]
        shell.cable("silver", rail.tolist(), 0.00184, end_radius=0.00133, sides=7)
        rails.append([shell.point(p) for p in rail])
    shell.band("silver", *rails, smooth=True)
    x, y, z, half = path[-1]
    shell.cable("silver", [(x, y, z - half), (x, y, z + half)], 0.00141, sides=10)
    for row in (1, 3):
        x, y, z, half = path[row]
        shell.cushion("silver", (x, y, z), (0.0021, 0.00232, 0.00239), loops=5, sides=9)


def make():
    from geometry import Model

    shell = Model(TITLE)
    n = 36
    jaw = arch(
        [(0, 1557), (0, 1476), (0, 1463), (9, 1461), (31, 1475), (47, 1491), (63, 1518), (74, 1542), (77, 1566)],
        n + 1,
    )
    # Retain the bottom of the centre line rather than rounding the
    # innermost sample back up one entire step at the join.
    jaw[np.where(jaw[:, 0] < 0.0001)[0][-1], 1] = 1459.9
    # The closed centre seam joins the two independent eye openings.
    brow = arch([(77, 1566), (74, 1587), (56, 1582), (33, 1584), (18, 1581), (0, 1597), (0, 1557)], n + 1)
    # Trace from the nose to the temple below each eye and back over the brow.
    aperture = []
    for j in range(2 * n):
        a = pi * j / n
        u = 32.53 - 24.13 * cos(a)
        h = 1559.03 - 12.67 * sin(a) + 0.102 * (u - 32.53)
        aperture.append((u, h))
    rim = np.concatenate([jaw[:-1], brow[:-1]])
    seam = {}

    def point(u, h, rise, s):
        d = front(u, h) + rise
        xyz = (s * u * 0.001, d * 0.001, h * 0.001)
        if abs(u) > 1e-5:
            return shell.point(xyz)
        key = round(h, 4), round(d, 4)
        if key not in seam:
            seam[key] = shell.point(xyz)
        return seam[key]

    # Only the outermost contour shares points with the other half.
    for side in (1, -1):
        previous = None
        for k, rise in (
            (0, -1.8),
            (0, 0.09),
            (0.026, 1.37),
            (0.061, 1.61),
            (0.081, 0.31),
            (0.15, 0.38),
            (0.26, 1.04),
            (0.39, 1.83),
            (0.5, 1.89),
            (0.619, 1.57),
            (0.73, 0.82),
            (0.81, 0.36),
            (0.89, 1.34),
            (0.932, 1.67),
            (0.97, 0.41),
            (1, 0),
        ):
            row = []
            for j, ((x, h), (u, v)) in enumerate(zip(aperture, rim, strict=True)):
                a = x + (u - x) * k
                b = h + (v - h) * k
                line = sin(2 * pi * j / n + k * 1.362)
                # A central arris and softly fluted cheeks.
                relief = 0.746 * sin(pi * k) * line * line + 2.341 * exp(
                    -((a / 3.67) ** 2) - ((b - 1546) / 38) ** 2
                )
                row.append(point(a, b, rise + relief, side))
            if previous:
                for j in range(len(row)):
                    quad = (previous[j - 1], previous[j], row[j], row[j - 1])
                    shell.smooth.append(len(shell.faces))
                    shell.face("silver", *(quad if side > 0 else reversed(quad)))
            previous = row
        # The turned edge stops where the left and right cheeks join.
        turn = [point(u, v, -1.63, side) for u, v in rim]
        for j in range(len(rim)):
            if max(rim[j - 1, 0], rim[j, 0]) < 0.0001:
                continue
            quad = previous[j - 1], previous[j], turn[j], turn[j - 1]
            shell.face("silver", *(quad if side > 0 else reversed(quad)))
    from mathutils.bvhtree import BVHTree

    # Transfer the chase to the actual fluted relief. A constant offset
    # from the underlying cheek plane would dive through the high ridges.
    cheeks = BVHTree.FromPolygons(shell.points, shell.faces)

    def chase(side, lateral, height, rise):
        origin = (side * lateral * 0.001, 0.167, height * 0.001)
        p, _, _, _ = cheeks.ray_cast(origin, (0, -1, 0), 0.076)
        if p is None:
            raise ValueError(f"Chase misses the shell at {(lateral, height)}")
        return (p.x, p.y + 0.001 * rise, p.z)

    # Chasing follows the slope of each cheek. These raised ribbons are
    # picked up by raking light in both the colour and the shadow pass.
    for s in (-1, 1):
        for sign in (-1, 1):
            path = []
            for j in range(27):
                t = j / 26
                u = 12 + 41 * t + sign * 2.83 * sin(9 * t)
                v = 1490 + 39 * t + 7.41 * sin(pi * t) + sign * 5 * sin(2 * pi * t)
                path.append(chase(s, u, v, 0.12))
            shell.cable("silver", path, 0.00081, end_radius=0.00029, sides=8)
        # A narrow undercut follows the arch and ends in two folded
        # temple clips. Keep the return behind the rim outside the aperture.
        path = []
        for j in range(41):
            t = j / 40
            u = 9.41 + 50.63 * t
            h = 1561.41 + 13.82 * sin(pi * t) ** 0.67 + 1.71 * t
            path.append((s * u * 0.001, (front(u, h) + 1.147) * 0.001, h * 0.001))
        shell.cable("silver", path, 0.00083, end_radius=0.00116, sides=7)
        temple_bridge(shell, s)
        for j in range(8):
            h = 1487 + 3.871 * j
            u = 19.73 + j * 3.1
            shell.cushion(
                "silver",
                chase(s, u, h, -0.12),
                (0.0011, 0.00137, 0.0017),
                loops=4,
                sides=7,
            )
    shell.cushion("silver", (0, 0.13, 1.583), (0.00491, 0.0043, 0.0091), loops=10, sides=16)
    obj = shell.build()
    obj.hide_render = True
    obj["socket"] = "head"
    obj["bind_space"] = "liqingran"
    return obj


def mesh(scene):
    obj = scene.objects.get(TITLE)
    if obj is None or not obj.hide_render or obj.get("socket") != "head" or obj.get("bind_space") != "liqingran":
        raise ValueError("The silver face must be a head fitting")
    if not np.allclose(np.array(obj.matrix_world), np.eye(4)):
        raise ValueError("Apply head fitting transforms before packing")
    data = obj.data
    data.calc_loop_triangles()
    pos = np.asarray([v.co[:] for v in data.vertices]) @ BASIS.T
    normals = np.asarray([v.normal[:] for v in data.vertices]) @ BASIS.T
    tri = np.asarray([face.vertices[:] for face in data.loop_triangles])
    return dict(points=pos.round(7).tolist(), normals=normals.round(6).tolist(), indices=tri.ravel().tolist())


def fitting(scene, lighting):
    from arena_reflection import bake

    return dict(mesh(scene), reflection=bake(scene, lighting))


def check(scene, doc):
    from mathutils.bvhtree import BVHTree
    from arena_clearance import Head, check_wind

    metal = fitting(scene, doc["lighting"])
    if metal != doc.get("faceGuard"):
        raise ValueError("The arena is using an out-of-date head fitting")
    points = np.asarray(metal["points"])
    triangles = np.asarray(metal["indices"]).reshape(-1, 3)
    shield = BVHTree.FromPolygons(points, triangles, all_triangles=True)
    head = Head.read(ASSETS / "LiQingran3D")
    check_wind(points[triangles], head)
    for closure, xyz, faces in head.blinks():
        face = BVHTree.FromPolygons(xyz, faces, all_triangles=True)
        hits = shield.overlap(face)
        if hits:
            raise ValueError(f"Silver intersects face at closure {closure}: {points[triangles[hits[0][0]]]}")
    for s in (-1, 1):
        for x in (0.023, 0.0325, 0.0419):
            if shield.ray_cast((x * s, 1.558, -0.21), (0, 0, 1), 0.185)[0] is not None:
                raise ValueError("Metal covers a pupil")
        for direction in (-0.418, 0, 0.418):
            for tilt in (-0.191, 0.191):
                if shield.ray_cast((s * 0.0325, 1.558, -0.1016), (direction, tilt, -1), 0.121)[0] is not None:
                    raise ValueError("The pupil is occluded in the inspection cone")
    for h in (1.49, 1.537, 1.581):
        if not shield.ray_cast((0.003, h, -0.211), (0, 0, 1), 0.186)[0]:
            raise ValueError("An open seam in the face guard")
    print(f"Final | {len(triangles)} triangles, open eye rims and nine closure samples clear", flush=True)
