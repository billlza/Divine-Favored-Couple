"""A hand-lettered 可 floating over the dishes after the reply in chapter three."""

import math
import random

from workshop import empty, material, mesh

# Brush coordinates, measured right and down across a 100-unit square. Each
# four-number entry is a quadratic control and end. The hook turns back up.
STROKES = (
    ((4, 19), (7, 21, 16, 20), (48, 17, 82, 10), (86, 9, 91, 12),
     (101, 17, 93, 19), (65, 17, 19, 27), (12, 30, 9, 27), (5, 24, 4, 19)),
    ((15, 41), (20, 40, 24, 44), (24, 56, 26, 66), (26, 73, 23, 72),
     (19, 70, 19, 65), (18, 48, 15, 41)),
    ((20, 44), (30, 43, 44, 38), (48, 36, 51, 38), (60, 42, 56, 46),
     (52, 49, 47, 63), (41, 66), (45, 45), (44, 44, 24, 49), (20, 44)),
    ((21, 65), (34, 62, 43, 59), (49, 58, 51, 62), (54, 66, 46, 66),
     (39, 66, 24, 69), (21, 65)),
    ((63, 19), (71, 15, 77, 22), (79, 24, 76, 30), (74, 43, 76, 77),
     (77, 86, 69, 94), (65, 99, 62, 91), (59, 86, 47, 79),
     (60, 81, 64, 81), (67, 81, 67, 75), (68, 44, 66, 27), (65, 22, 63, 19)),
)


def outline(path):
    points = [path[0]]
    for segment in path[1:]:
        if len(segment) == 2:
            points.append(segment)
            continue
        x, y = points[-1]
        a, b, u, v = segment
        for step in range(1, 9):
            t = step / 8
            points.append(((1 - t) ** 2 * x + 2 * t * (1 - t) * a + t * t * u,
                           (1 - t) ** 2 * y + 2 * t * (1 - t) * b + t * t * v))
    if points[-1] != points[0]:
        raise ValueError("Unclosed brush stroke")
    return points[:-1]


def brush(index, path, parent, gold):
    profile = outline(path)
    count = len(profile)
    pairs = [(i, (i + 1) % count) for i in range(count)]
    area = sum(profile[i][0] * profile[j][1] - profile[j][0] * profile[i][1] for i, j in pairs)
    if area > 0:
        profile.reverse()
    # A slightly different depth at each overlap avoids coplanar highlights.
    points = [((x - 50) * .00152, depth - index * .00023, (51 - y) * .00152)
              for depth in (-.00165, .00165) for x, y in profile]
    faces = [tuple(range(count)), tuple(reversed(range(count, 2 * count)))]
    faces.extend((i, i + count, j + count, j) for i, j in pairs)
    stroke = mesh(f"KeStroke{index}", points, faces, gold, parent)
    rim = stroke.modifiers.new("Rounded brush edge", "BEVEL")
    rim.width = .00041
    rim.segments = 3
    rim.limit_method = "ANGLE"
    rim.angle_limit = .72


def motes(parent, gold):
    rng = random.Random(124)
    points, faces = [], []
    for i in range(48):
        t = i / 47
        theta = -1.43 + 6.05 * t
        radius = .086 + rng.uniform(-.019, .019)
        x = radius * math.cos(theta)
        y = rng.uniform(-.021, .024)
        z = .93 * radius * math.sin(theta)
        weight = .00034 + .0013 * rng.random() ** 3
        start = len(points)
        for k in range(4):
            turn = k * math.pi / 2
            points.append((x + weight * math.cos(turn), y + weight * math.sin(turn), z))
        points.extend(((x, y, z + weight * 1.8), (x, y, z - weight * 1.8)))
        for j in range(4):
            a, b = start + j, start + (j + 1) % 4
            faces.extend(((a, b, start + 4), (b, a, start + 5)))
    mesh("KeMotes", points, faces, gold, parent)


def response(table):
    mark = empty("MealConsent", (.139, -.248, .212), table)
    mark.rotation_euler = (-.235, 0, -.438)
    gold = material("Gilded ink", (1, .464, .061), .275, .41, emission=2.6)
    for index, path in enumerate(STROKES):
        brush(index, path, mark, gold)
    motes(mark, material("Golden pollen", (1, .604, .133), .36, .12, emission=3.9))
