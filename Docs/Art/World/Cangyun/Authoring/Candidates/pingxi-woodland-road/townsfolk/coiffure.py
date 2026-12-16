"""Combed and knotted hair, wrapped linen and a woven bamboo shade."""

import numpy as np
from mathutils import Vector

from .forms import TAU, Cords, smooth, unit


def scalp_distance(scalp, centre, direction):
    ray = Vector(direction)
    hit = scalp.ray_cast(Vector(centre) + .23 * ray, -ray, .23)[0]
    if hit is None:
        raise ValueError(f"Missing skull on radial guide {direction}")
    return np.linalg.norm(np.asarray(hit) - centre)


def hairline_strokes(rng, scalp, centre, shell, radial, place, strands, dye):
    """Fan short roots over the forehead, grouped into longer strands at the temples."""
    count = shell.shape[1]
    t = np.arange(11)

    def interpolate(values, at):
        column = np.floor(at).astype(int)
        near = values[t, column % count]
        return near + (at % 1)[:, None] * (values[t, (column + 1) % count] - near)

    for i in range(count):
        front = np.cos(TAU * i / count) > -.08
        for k in range(4 if front else 1):
            slant = -.83 * np.sin(TAU * i / count * 3) + rng.uniform(-.41, .41)
            shift = (k + rng.uniform(.02, .98)) / 4 + slant * np.sin(t * .23)
            axis = unit(interpolate(radial, i + shift))
            guide = interpolate(shell, i + shift)
            guide += axis * rng.uniform(.00015, .00043)
            start = unit(axis[0] + rng.uniform(.4, 3.1) * (axis[0] - axis[1]))
            length = scalp_distance(scalp, centre, start)
            segment = np.vstack((centre + (length + .000097) * start, guide))
            # Fine roots thicken in the comb and disappear under the wrap.
            width = rng.uniform(.00013, .00036) * np.array([.08, .31, .56, .71, 1., .98, .95, .96, .81, .62, .45, .15])
            strands.length(place(segment), width, dye * rng.uniform(.72, 1.36))


def hairline(person, theta):
    front = np.maximum(0, np.cos(theta))
    back = np.maximum(0, -np.cos(theta))
    arc = 1.585 - .53 * front**3 + .64 * back + .017 * np.sin(11 * theta)
    return arc + .025 * np.cos(5 * theta + .7) + (.044 if person.older else .005) * front


def roots(person, centre, points):
    x, y, z = (points - centre).T
    pitch = np.arctan2(np.hypot(x, y), z)
    return smooth(.119, -.048, pitch - hairline(person, np.arctan2(x, -y)))


def hair(person, scalp, place):
    """Comb from the actual surface of the head to a tied coil, with a darker layer between the locks."""
    count = 104
    theta = np.arange(count) * TAU / count
    t = np.r_[0., .011, .023, .037, np.linspace(1 / 19, 1, 19)][:, None]
    pitch = (1 - t) * hairline(person, theta) + .105 * t
    turn = theta + .133 * np.sin(t * np.pi) * np.sin(2 * theta) + .143 * t
    centre = np.array((0, .073 if person.man else .062, -.003))
    radial = np.stack((np.sin(pitch) * np.sin(turn), -np.sin(pitch) * np.cos(turn), np.cos(pitch)), axis=2)
    length = np.zeros_like(pitch)
    for j, i in np.ndindex(length.shape):
        length[j, i] = scalp_distance(scalp, centre, radial[j, i])
    # Average only the surplus volume. Do not thin through the fitted scalp.
    smooth_radius = length.copy()
    for _ in range(3):
        smooth_radius = .5 * smooth_radius + .25 * (np.roll(smooth_radius, 1, 1) + np.roll(smooth_radius, -1, 1))
    wave = .0011 * np.cos(18 * theta + 1.5 * t) + .001 * np.sin(9 * theta - t)
    full = np.maximum(length, smooth_radius) + .0043 + .0067 * np.sin(t * np.pi) + wave
    r = length + .00034 + smooth(0., .17, t) * (full - length)
    shaped = centre + radial * r[:, :, None]
    dye = np.array(person.pattern.hair)
    color = .71 + .15 * np.cos(18 * theta + 1.5 * t) + .15 * t
    person.cloth("Combed hair", place(shaped), "hair", tint=(color[:, :, None] * dye).reshape(-1, 3))
    strands = Cords(4)
    rng = np.random.default_rng(821)
    hairline_strokes(rng, scalp, centre, shaped, radial, place, strands, dye)
    for i in range(count):
        u = rng.uniform(.1, .45)
        guide = (1 - u) * shaped[6:, i] + u * shaped[6:, (i + 1) % count]
        guide += radial[6:, i] * .00028
        strand = dye * rng.uniform(.72, 1.54)
        strands.length(place(guide[::2]), np.linspace(.00054, .00018, len(guide[::2])), strand)
    for side in (-1., 1.):
        i = int(side * 20)
        u = np.linspace(0, 1, 13)
        for k in range(11):
            start = shaped[5, i + int(side * (k // 4))]
            end = np.array((side * .067, .023 + .002 * k, -.041 - rng.uniform(.002, .025)))
            path = start + u[:, None] * (end - start)
            path[:, 0] += side * (.009 + .00086 * k) * np.sin(np.pi * u)
            path[:, 1] += .005 * np.sin(TAU * u) - .0006 * k
            strands.length(place(path), rng.uniform(.00041, .00078) * (1 - .93 * u), dye)
    strands.emit(person, "Swept locks and side hair", "hair")
    return shaped[6:12].copy(), centre


def knot(person, strands, centre, place, axes):
    low = person.older
    y, z = (.151, .076) if low else (.114, .087)
    knot = np.array((0, y, z))
    person.bead("Tied hair", place(knot), (.059, .042, .052), "hair", axes=axes, tint=person.pattern.hair)
    loops = Cords(7)
    for i in range(7):
        turn = np.linspace(0, TAU, 42, endpoint=False)
        amount = .047 + .008 * np.cos(i * .55)
        loop = np.stack((amount * np.sin(turn), .005 * (i - 3) + .021 * np.sin(turn + .176 * i),
                         amount * .87 * np.cos(turn)), axis=1)
        loops.length(place(loop + knot), .0065, np.array(person.pattern.hair) * (.74 + .083 * i), closed=True)
    loops.emit(person, "Coiled locks", "hair")
    cloth = "reed" if low else "madder"
    # Respect the larger radius at the nape. Smooth the length of the wrap
    # without letting it cut across the hair beneath either rolled edge.
    axis = unit(strands - centre)
    reach = np.linalg.norm(strands - centre, axis=2)
    radius = reach.copy()
    for _ in range(6):
        radius = .5 * radius + .25 * (np.roll(radius, -1, 1) + np.roll(radius, 1, 1))
    scarf = centre + axis * (np.maximum(radius, reach) + .00253)[:, :, None]
    normals = unit(np.cross(np.roll(scarf, -1, 1) - np.roll(scarf, 1, 1), np.gradient(scarf, axis=0)))
    folds = np.array([.00052, .0018, .0013, .00036, .00093, .00056])
    scarf += normals * folds[:, None, None]
    person.cloth("Wrapped hair band", place(scarf), cloth, ease=True)
    edge = Cords(6)
    stitches = Cords(4)
    for i, j in ((0, 1), (-1, -2)):
        edge.length(place(scarf[i]), .00083, closed=True)
        seam = place(.58 * scarf[i] + .42 * scarf[j] + .0003 * normals[i])
        for a, b in zip(seam, np.roll(seam, -1, 0), strict=True):
            stitches.length((a, .46 * a + .54 * b), .000296)
    edge.emit(person, "Rolled headband edge", cloth)
    stitches.emit(person, "Running headband stitches", cloth)
    person.bead("Cloth tie", place(knot + (0, -.019, .034)), (.063, .019, .014), cloth, axes=axes)


def straw_hat(person, place):
    angle = np.linspace(0, TAU, 96, endpoint=False)
    sections = []
    fiber = np.array((.291, .178, .068))
    tint = []
    for h, r in ((.051, .256), (.048, .269), (.053, .274), (.067, .244), (.111, .136),
                 (.148, .048), (.153, .037), (.161, .031), (.166, .004)):
        z = h + (.009 * np.sin(2 * angle) + .004 * np.cos(17 * angle)) * r / .274
        ring = np.column_stack((r * np.sin(angle), .075 - r * np.cos(angle), z))
        sections.append(ring)
        tint.append(fiber * (.91 + .19 * np.cos(46 * angle) + .07 * np.cos(11 * angle))[:, None])
    person.cloth("Woven sun hat", place(sections), "straw", tint=np.concatenate(tint))
    cord = Cords(5)
    for ring in (1, 2, 5):
        cord.length(place(sections[ring]), .00255, fiber * .63, closed=True)
    for i in range(0, 96, 2):
        rib = np.array(sections[2:-1])[:, i]
        rib[:, 2] += .00092
        cord.length(place(rib), .00165 if i % 8 == 0 else .00084, fiber * (1.33 if i % 4 else .72))
    for side in (-1, 1):
        cord.length(place([(side * .143, .036, .103), (side * .075, .035, -.021), (side * .056, .022, -.080),
                           (side * .014, .003, -.114), (0, .002, -.117)]), .00185, fiber * .47)
    cord.emit(person, "Bamboo hat ribs", "straw")
    # Each row passes over the odd spokes and under the even ones, then reverses.
    weft = Cords(4)
    weave = np.cos(24 * angle)
    row = 0
    for i, rows in ((2, 4), (3, 16), (4, 13)):
        for t in (np.arange(rows) + .5) / rows:
            line = sections[i] * (1 - t) + sections[i + 1] * t
            line[:, 2] += .00119 + .00131 * weave * (-1) ** row
            shade = .87 + .175 * np.sin(5 * angle + .65 * row) + .115 * np.cos(1.89 * row)
            if row in (1, 3, 21, 23):
                shade *= .52
            weft.length(place(line), .00131, np.repeat(shade[:, None] * fiber, weft.sides, axis=0), closed=True)
            row += 1
    weft.emit(person, "Woven strips of bamboo", "straw")
