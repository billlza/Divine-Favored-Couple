"""A quilt to mend, a willow carrying basket and lengths of recently dyed cloth."""

import numpy as np

from .forms import TAU, Cords, smooth, unit


def quilt(person):
    """A thick roll of faded flax around which the mender folds both arms."""
    t = np.linspace(-1, 1, 44)[:, None]
    angle = np.linspace(0., TAU, 56, endpoint=False)
    loose = .0023 * np.cos(7 * angle + 2.5 * t) + .0014 * np.sin(11 * angle - t)
    cinch = np.exp(-((np.abs(t) - .592) / .107)**2)
    width = .075 - .018 * t**2 + loose - .0046 * cinch
    tall = .101 + .011 * np.sin(2.1 * t) + loose - .0055 * cinch
    # Ease the lobes out at both ends. A single non-planar cap on a rippled
    # ring makes long diagonals that can cut back through the rolled cloth.
    x = t * (.111 + .0029 * np.cos(6 * angle) * smooth(1., .926, np.abs(t)))
    z = 1.014 + .014 * t + tall * np.sin(angle)
    # Compress the soft back of the quilt where it rests on the bodice.
    indent = .013 * np.maximum(0., -np.cos(angle)) ** 2
    cloth = np.stack((x, -.226 - width * np.cos(angle) - indent, z), axis=-1)
    ends = cloth[[0, -1]]
    centres = ends.mean(axis=1, keepdims=True)
    lip = centres + .963 * (ends - centres)
    lip[:, :, 0] = np.array([-.1131, .1131])[:, None]
    person.cloth("Cloth parcel", np.concatenate((lip[:1], cloth, lip[1:])), "flax", cap=True, flip=True)
    # Use the measured cross section at the point of each binding.
    ties = Cords(6)
    centre = cloth.mean(axis=1)
    for i in (8, 34):
        for j in (i, i + 1):
            loop = centre[j] + (cloth[j] - centre[j]) * (1.0, 1.018, 1.017)
            ties.length(loop, .002, closed=True)
    ties.emit(person, "Quilt bindings", "walnut")
    stitch = Cords(5)
    stitch.length(cloth[:, 9] + (0, -.0011, .0011), .0015)
    for sign in (-1, 1):
        a = np.linspace(0, 5.8 * TAU, 170)
        r = np.linspace(.067, .97, len(a))
        spiral = np.column_stack((sign * (.1142 + .00031 * r), -.226 + r * .052 * np.cos(a),
                                  1.014 + sign * .014 + r * (.099 + sign * .008) * np.sin(a)))
        stitch.length(spiral, .0018)
    stitch.emit(person, "Rolled fabric edges", "reed")


def dyed_linen(person):
    u = np.arange(64) * (TAU / 64)
    x = np.sin(u)
    y = -np.cos(u)
    for i, dye in enumerate(("slate", "flax", "madder")):
        rings = []
        for radius, h in ((.23, .001), (.72, .001), (.945, .002), (1, .006), (1, .015), (.963, .019), (.68, .020), (.21, .020)):
            sway = .0011 * np.cos(8 * u + .67 * i) + .00038 * np.sin(19 * u + .43 * i)
            across = (.141 * radius + sway) * np.sign(x) * abs(x) ** .58
            along = (.077 * radius + sway) * np.sign(y) * abs(y) ** .58
            drop = -.0063 * (across / .144) ** 2 + .0025 * np.sin(28 * along)
            rings.append(np.stack((across + .003 * (i - 1), -.263 + along, .983 + h + drop + .0209 * i), axis=1))
        person.cloth("Cloth parcel", rings, dye, cap=True)
        thread = Cords(5)
        thread.length(rings[4], .00114, closed=True)
        thread.emit(person, "Folded cloth selvedge", "reed")


def seat_strap(line, coat):
    """Tension the shoulder over the actual cloth. Keep both ends and the grip fixed."""
    line = line.copy()
    # Line indices 16..24 pass over the top of the shoulder. Project each
    # rolled edge independently to follow the outward slope of the yoke.
    for i in range(9, 37):
        point = line[i]
        toward = np.array([0., -.016 - point[1], 1.242 - point[2]])
        direction = toward / np.linalg.norm(toward)
        depth = coat.ray_cast(point, direction, .12)[3]
        if depth is None:
            raise ValueError("Unseated shoulder strap")
        low, high = 0., depth
        for _ in range(16):
            mid = .5 * (low + high)
            if coat.find_nearest(point + mid * direction)[3] < .00689:
                high = mid
            else:
                low = mid
        line[i] += low * direction * smooth(8, 16, i) * smooth(37, 27, i)
    return line


def lace(rolls, thread, fibre):
    """Four short lashings keep each pair of rolled straps together around the turn."""
    a, b = rolls
    middle = (a + b) * .5
    arc = np.r_[0., np.cumsum(np.linalg.norm(np.diff(middle, axis=0), axis=1))]
    theta = (np.arange(24) + .5) * (TAU / 24)
    x, y = np.cos(theta)[:, None], np.sin(theta)[:, None]
    for station in (5, 38, 61, 85):
        tangent = unit(middle[station + 1] - middle[station - 1])
        for k in range(6):
            along = arc[station] + (k - 2.5) * .00225
            near, far = (np.array([np.interp(along, arc, coordinate) for coordinate in strand.T]) for strand in rolls)
            width = (far - near) * .5
            width -= tangent * np.dot(width, tangent)
            direction = unit(width)
            point = (near + far) * .5 + np.sign(x) * width
            section = point + .00704 * (x * direction + y * np.cross(tangent, direction))
            thread.length(section, .00087, fibre * (.49 if k in (0, 5) else .85), closed=True)


def basket(person, coat):
    """Weave the basket in alternating rows around the upright willow stakes."""
    def hoop(t, theta, lip=0):
        height = .937 + .403 * t
        span = .156 + .051 * t - .009 * t**3
        depth = .093 + .021 * t
        return np.stack(np.broadcast_arrays((span + lip) * np.sin(theta),
                                            .244 + .034 * t - (depth + lip) * np.cos(theta), height), axis=-1)

    tan = np.array((.329, .193, .087))
    around = np.linspace(0, TAU, 96, endpoint=False)
    t = np.linspace(0, 1, 17)[:, None]
    liner = hoop(t, around, -.005)
    person.cloth("Lined willow pannier", liner, "walnut", cap=True)
    stakes = Cords(5)
    for n, a in enumerate(around[::4]):
        stakes.length(hoop(np.linspace(0, 1, 9), a), .0043, tan * (.831 + .121 * np.sin(n)))
    for lift in (.014, .036, .946, .97, 1.0):
        stakes.length(hoop(lift, around, .004), .0064, tan * .79, closed=True)
    stakes.emit(person, "Willow stakes and rolled rim", "straw")
    rng = np.random.default_rng(1009)
    bands, faces, dye = [], [], []
    for j in range(19):
        bend = .0052 * np.cos(12 * around + j * np.pi)
        first = len(bands)
        for step in (.039, .384, .965):
            row = .042 + .901 * (j + step) / 19
            bands.extend(hoop(row, around, bend + .00063 * np.sin(step * np.pi)))
            dye.extend(rng.uniform(.817, 1.123, size=(len(around), 1)) * tan)
        for k in range(2):
            for i in range(len(around)):
                a = first + i + k * len(around)
                b = first + (i + 1) % len(around) + k * len(around)
                faces.append((a, b, b + len(around), a + len(around)))
    person.make("Willow weave", bands, faces, "straw", tint=dye)
    # Two looped ropes pass over the shoulders and return under the armpits.
    cords, lashings = Cords(8), Cords(5)
    for side in (-1, 1):
        line = np.array([
            (.149, .209, 1.309), (.159, .109, 1.36), (.143, .043, 1.424), (.136, -.034, 1.432),
            (.127, -.114, 1.402), (.119, -.15, 1.349), (.135, -.163, 1.291), (.142, -.168, 1.243),
            (.156, -.154, 1.145), (.210, -.082, 1.096), (.227, .028, 1.091), (.163, .251, 1.019)])
        for _ in range(3):
            mid = (line[:-1] + line[1:]) * .5
            next_line = np.empty((len(mid) * 2 + 1, 3))
            next_line[1::2] = mid
            next_line[::2] = line
            next_line[2:-2:2] = .5 * (line[1:-1] + .5 * (mid[:-1] + mid[1:]))
            line = next_line
        # At the front the rolled edges lie side by side. As the band turns
        # beneath the arm measure the width perpendicular to its tangent.
        tangent = unit(np.gradient(line, axis=0))
        across = unit((1, 0, 0) - tangent[:, :1] * tangent)
        turn = smooth(54, 61, np.arange(len(line)))[:, None]
        lateral = (1 - turn) * (1, 0, 0) + turn * (1.066 * across)
        rolls = []
        for offset in (-.00665, .00665):
            line0 = line + offset * lateral
            line0[:, 0] *= side
            rolls.append(seat_strap(line0, coat))
            cords.length(rolls[-1], .0066, tan * (.93 + offset * 27))
        lace(rolls, lashings, tan)
    cords.emit(person, "Load straps", "straw")
    lashings.emit(person, "Strap lashings", "straw")
    roots = Cords(6)
    for i in range(29):
        a = rng.uniform(0, TAU)
        r = rng.uniform(0, .805)
        start = np.array([.155 * r * np.sin(a), .28 + .088 * r * np.cos(a), 1.328])
        lift = rng.uniform(.071, .154)
        roots.length(np.stack((start, start + (.011, .014, lift * .58), start + (.021, .022, lift))),
                     (.006, .0056, .0048), tan * rng.uniform(.51, .98))
    roots.emit(person, "Bound young cane", "straw")


def build(person, coat):
    if person.man:
        basket(person, coat)
    else:
        {"mender": quilt, "dyer": dyed_linen}[person.pattern.role](person)
