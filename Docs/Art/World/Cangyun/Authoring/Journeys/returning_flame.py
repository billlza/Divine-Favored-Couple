"""The same shoreline during the impact and the urgent jade call.
A bend in the water leaves a raised bank opposite the walking causeway.
"""

from math import cos, sin
from random import Random

from mathutils import Vector
from mathutils.bvhtree import BVHTree

from craft import stone_lamp
from garden import blades
from garment import smooth
from geometry import Model, light, track
from inspections import examine
from mountains import watershed, wooded_peak
from movement import clip
from one_blow import AT, END, SHORE, STRIKE, TURN, crossing, line
from replay_camera import dolly, moves
from river_pass import RIVER, overlook
from stonework import boulder
from windward import pine_group


def rim(rng):
    watershed(
        rng, centre=(47, 13), base=-12.13, heights=(77, 163, 246), radii=(197, 317, 491), columns=379, rows=43
    )
    m = Model("Bank | folded hills")
    for x, y, w, h in (
        (-63, -33, 47, 73),
        (-47, 37, 33, 79),
        (-71, 91, 39, 131),
        (-31, 147, 43, 73),
        (13, -119, 43, 81),
        (73, -91, 39, 117),
        (33, 111, 37, 71),
        (83, 133, 47, 101),
        (127, 71, 41, 97),
        (153, 23, 33, 71),
        (167, -57, 51, 123),
        (111, -71, 37, 117),
    ):
        wooded_peak(m, (x, y, RIVER + 0.67 * h), (w, w * 1.11, h * 1.37), h * 0.137, rng, 27, resolution=28)
    m.build()


def alluvium(rng):
    """Interlock wet shelves, eroded clay and turf. Leave the return
    flight and the view from the west causeway clear of all trunks."""
    m = Model("Bank | across the water")
    last = None
    samples = []
    for j in range(205):
        y = -111.31 + 1.231 * j
        x = 56.17 + 4.73 * sin(y * 0.083) + 4.31 * sin(y * 0.133) + 0.71 * sin(y * 0.853)
        # Erosion cuts a shallow notch under the opponent. Keep the
        # flat of the ledge above the lip when seen from the west.
        open_view = 1.0 - smooth(3.71, 13.71, abs(y - SHORE.y))
        x = min(63.91, x - 1.73 * open_view)
        h = AT.z + (sin(0.071 * y) * 0.67 + 0.371 * sin(0.513 * y)) * (1 - 0.81 * open_view) - 0.73 * open_view
        step = rng.uniform(-0.57, 0.57)
        row = []
        for a, z in (
            (-137.0, RIVER - 5.0),
            (-61.0, RIVER - 4.0),
            (-17.0, RIVER - 4.73),
            (-16.7, RIVER - 1.73),
            (-16.1, RIVER),
            (x - 0.31, RIVER),
            (x + 0.73, RIVER - 0.31),
            (x + 1.83 + step, RIVER + 0.173 + step),
            (x + 2.731, RIVER + 1.31 + step),
            (x + 3.71 + step, h - 1.37),
            (x + 4.71, h - 0.73 + step),
            (x + 6.13, h - 0.37),
            (70.713, AT.z - 0.417),
            (78.113, AT.z - 0.413),
            (83.31, h - 0.391),
            (89.37, h + 1.31 + step),
            (97.13, h + 3.17 + sin(y * 0.31)),
            (161.31, 1.713),
        ):
            row.append(m.point((a, y, z)))
        if last:
            for k in range(len(row) - 1):
                material = "pond" if 3 <= k <= 5 else "moss" if k > 9 else "basalt" if k > 7 else "wet"
                m.face(material, last[k], last[k + 1], row[k + 1], row[k])
        last = row
        samples.append((x, y, h))
    soil = BVHTree.FromPolygons(m.points, m.faces)
    for j, (x, y, h) in enumerate(samples):
        if j % 2 == 0:
            r = rng.uniform(0.33, 1.971)
            boulder(
                m,
                "wet" if j % 3 else "basalt",
                (x + 1.71, y, RIVER + 0.41),
                (1.371 * r, 1.819 * r, r),
                rng,
                sides=9,
            )
        if j % 3 == 0:
            for k in range(3):
                r = rng.uniform(0.33, 1.371)
                shelf = (x + 3.33 + 0.91 * k, y + rng.uniform(-1.41, 1.41), h - 1.97 + 0.33 * k)
                start = len(m.faces)
                boulder(
                    m,
                    "wet" if k == 0 else "basalt" if j % 4 else "moss",
                    shelf,
                    (r * 1.137, r * rng.uniform(1.37, 2.93), r * 0.61),
                    rng,
                    sides=13,
                    fracture=0.337,
                    lean=0.317,
                )
                m.smooth.extend(range(start + 1, len(m.faces) - 1))
        if j % 2 == 1:
            for k in range(4):
                tx = x + rng.uniform(4.51, 6.17)
                ty = y + rng.uniform(-0.41, 0.41)
                bank = soil.ray_cast((tx, ty, h + 7.0), (0, 0, -1))[0]
                if bank is None:
                    raise ValueError("Missing earth under bank grass")
                blades(m, bank, rng.uniform(0.17, 0.63), rng, stems=9)
        # Leave one maximum crown radius beside the ends of the bank.
        if j < 8 or j >= len(samples) - 8:
            continue
        if j % 5 == 0 and abs(y - SHORE.y) > 7.91:
            pine_group(m, (x + 8.91, y, h), rng.uniform(3.73, 6.71), rng, 3, ground=soil, sign=-1)
        if j % 6 == 1:
            pine_group(
                m,
                (88.33 + rng.uniform(-1.71, 2.913), y, h),
                rng.uniform(5.317, 10.31),
                rng,
                4,
                ground=soil,
                sign=-1 if j % 4 == 1 else 1,
                verge=abs(y - SHORE.y) < 13.31,
            )
    x, y, z = SHORE
    m.panel("stoneSteps", (x, y, z - 0.713), (5.31, 5.73, 1.426), spacing=0.47)
    for k in range(23):
        a = 6.283 * k / 23.0
        h = 0.97 + 0.37 * sin(3 * a + 0.417)
        boulder(
            m,
            "grey" if k % 3 else "basalt",
            (x + 3.11 * cos(a), y + 3.73 * sin(a), z - 0.947),
            (0.91, 1.173, h),
            rng,
            sides=10,
        )
    m.build()


def causeway(p, rng):
    m = Model("Bank | slate spillway")
    track(
        m,
        p,
        -69,
        89,
        rng=rng,
        span=0.91,
        apron=0.371,
        columns=9,
        split=0.0097,
        keys=("stoneSteps", "grey", "shingle", "stoneWalk"),
        bed="basalt",
    )
    for j in p.islands.values():
        y = (j.near + j.far) * 0.5
        m.panel(
            "grey",
            ((j.left + j.right) * 0.5, y, p.elevation(y) - 0.051),
            (j.right - j.left, j.far - j.near, 0.102),
            spacing=0.211,
        )
    for sign in (-1, 1):
        last = None
        for lo, hi in p.bands(-69, 89, 1.13):
            for y in (lo, hi) if not last else (hi,):
                x = p.edge(y, sign)
                z = p.elevation(y)
                row = []
                for off, h in (
                    (0.171, z - 0.117),
                    (0.493, z - 0.231),
                    (0.561, z - 0.471),
                    (1.13, RIVER - 0.23),
                    (3.13, RIVER - 4.87),
                ):
                    row.append(m.point((x + sign * off, y, h)))
                if last:
                    m.band("basalt", *((last, row) if sign < 0 else (row, last)))
                last = row
        for i in range(69):
            y = -65.31 + i * 2.137
            if sign > 0 and 2.3 < y < 25.0:
                continue
            x = p.edge(y, sign) + sign * 0.97
            z = p.elevation(y)
            boulder(
                m,
                "wet" if i % 3 == 0 else "basalt",
                (x, y, (z + RIVER) * 0.5 - 0.617),
                (0.837, 1.73, (z - RIVER) * 0.53 + 0.37),
                rng,
                lean=0.023,
                sides=8,
            )
        for y in (-54.73, -43.31, -23.31, -7.13, 2.17, 27.317, 41.31, 55.13, 67.17, 81.17):
            x = p.edge(y, sign) + sign * 0.73
            z = p.elevation(y)
            m.box("stoneSteps", (x, y, z - 0.417), (0.917, 1.117, 1.137))
            stone_lamp(m, x, y, z + 0.137, 0.93)
    m.build()


def valley(p):
    # The return flight and the call for help occur on the same bank.
    # The actors must not change the placement of trees or eroded shelves.
    rng = Random("Liyuan | upper reach")
    rim(rng)
    alluvium(rng)
    causeway(p, rng)
    light("Bank | reflected gold", (5.711, 11.731, 14.71), 2.37, color=(1.0, 0.637, 0.39), landmark=True)
    light("Bank | caustics", (3.21, 13.931, 14.37), 1.17, color=(0.37, 0.63, 1.0), landmark=True)


def framing():
    def follow(eye, t, fov):
        centre, _ = line(t)
        return overlook(eye, centre, fov)

    incoming = follow((2.31, 6.713, 13.53), 1.71, 17.31)
    parry = ((3.713, 7.413, 13.131), (6.317, 13.31, 13.97), 43.71)
    send = follow((2.71, 6.713, 13.73), 7.137, 32.71)
    fall = overlook((1.71, 10.17, 15.131), SHORE, 11.31)
    crest = overlook((0.171, 11.731, 15.841), (31.13, 13.31, 47.91), 67.31)
    guard = ((1.1, 10.17, 13.93), (6.971, 13.37, 14.731), 59.31)
    dust = ((2.917, 16.713, 13.17), (8.171, 12.43, 13.471), 43.13)
    face = ((5.713, 12.131, 13.731), (4.417, 13.41, 13.681), 13.71)
    for key, take in (
        ("fist", incoming),
        ("borrow", parry),
        ("answer", send),
        ("fall", fall),
        ("crest", crest),
        ("wall", guard),
        ("sand", dust),
        ("report", face),
    ):
        examine(key, *take)
    dolly(
        "fist",
        moves(
            (0.0, *overlook((1.131, 8.313, 14.131), SHORE, 10.31)),
            (1.713, *incoming),
            (3.17, *follow((2.71, 7.31, 13.731), 3.17, 20.17)),
            (4.51, *follow((3.113, 6.917, 13.417), 4.51, 33.31)),
            (5.917, *parry),
            (6.47, (3.713, 7.417, 13.71), (7.131, 13.41, 14.73), 47.71),
            (7.13, *send),
            (7.93, *follow((2.171, 7.913, 14.17), 7.93, 21.371)),
            (8.71, *follow((1.913, 9.31, 14.731), 8.71, 13.117)),
            (STRIKE, *fall),
            (9.773, *overlook((1.17, 10.73, 15.331), (53.0, 13.41, 23.17), 23.713)),
            (11.193, *crest),
            (12.731, *guard),
            (14.17, (2.17, 9.31, 13.171), (7.313, 14.117, 13.53), 47.37),
            (15.713, (4.73, 10.117, 13.31), (5.131, 13.31, 13.47), 31.13),
            (17.131, *face),
            (18.371, (5.47, 12.93, 13.631), (4.317, 13.41, 13.721), 13.317),
            (20.0, (5.271, 10.417, 13.713), (4.317, 13.41, 13.443), 33.13),
            turn=True,
        ),
    )


def returning_flame(p, rng):
    clip(END, AT + Vector((1.73, 0, 1.71)), 8.13, still=TURN)
    valley(p)
    crossing(rng)
    framing()
