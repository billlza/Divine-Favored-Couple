"""Faces of the three adults. Local coordinates are relative to the midpoint of the eyes."""

import numpy as np
import pingxi_skin
from mathutils import Euler
from mathutils.bvhtree import BVHTree

from .coiffure import hair, knot, roots, straw_hat
from .eyelids import lids
from .forms import TAU, Cords, smooth


def expression(person, points):
    """Settle the mouth, open the eyes slightly, and keep a continuous transition into the cheeks."""
    x, y, z = (points * 1000).T
    front = smooth(5, -13, y)
    lips = person.parts["lips"]
    middle = np.median(z[lips])
    width = np.max(np.abs(x[lips]))
    corner = np.abs(x) / width
    around = np.exp(-((z - middle) / 20) ** 4 - (x / (width * 1.24)) ** 4) * front
    intensity = .33 if person.man else .43
    points[:, 2] += .001 * (intensity * (middle - z) + (1.24 if person.older else 2.51) * corner ** 2) * around
    points[:, 1] += .0026 * around
    points[:, 0] *= 1 - around * (.03 if person.man else .087)
    offset = np.abs(x) - person.parts["eyes"][0, 0] * 1000
    eye = np.exp(-(offset / 19)**4 - (z / 10)**4) * smooth(10, -4, y)
    points[:, 2] += .001 * eye * ((.24 if person.older else .367) * z + .063 * offset)
    points[:, 0] += .000087 * np.sign(x) * eye * offset
    # The neutral samples overlap inside the lip corners. Ease this short
    # ring of the vermilion only. Keep the opening and the cheeks anchored.
    faces = person.parts["quads"]
    start, end = faces.ravel(), np.roll(faces, -1, axis=1).ravel()
    weight = (np.abs(points[:, 0]) > .014) & (np.abs(points[:, 0]) < .023) & lips & (points[:, 1] < -.006)
    count = np.bincount(start)
    for _ in range(4):
        mean = np.column_stack([np.bincount(start, points[end, axis]) / count for axis in range(3)])
        points[weight] += .28 * (mean[weight] - points[weight])
    if person.older:
        fold = np.exp(-((np.abs(x) - 17 + .39 * (z + 43)) / 3.3)**2 - ((z + 52) / 16)**2)
        points[:, 1] += .00198 * front * fold


def facial_hair(person, scalp, place):
    """The beard follows the upper lip and chin. Fine wrinkles live in the relief map."""
    rng = np.random.default_rng(803)
    if not person.man:
        return
    beard = Cords(4)
    for i in range(1040):
        x = rng.uniform(-1, 1)
        below = i > 320
        start = .027 * x
        z = (-.085 - rng.uniform(0, .020) + .003 * x**2 if below else
             -.060 - .0074 * abs(x) + rng.uniform(-.0006, .0071))
        point, normal, _, _ = scalp.ray_cast((start, -.09, z), (0, 1, 0))
        if point is None:
            raise ValueError("Beard origin outside face")
        way = np.asarray((x * (.007 if below else .012), -.004, -.008))
        if below:
            way[2] -= .017 * (1 - x * x)
        t = np.array([0., .17, .5, .8, 1.])[:, None]
        root = np.array(point) + .000049 * np.array(normal)
        length = rng.uniform(.22, 1.06) * (1 - .48 * x**4)
        line = root + way * length * t + np.sin(t * 2.8) * (rng.uniform(-.0009, .0009), -.0015, .0002)
        line[:, 0] += t[:, 0] * rng.uniform(-.0023, .0023)
        dye = rng.uniform(.016, .052) * np.array((1., .792, .637))
        beard.length(place(line), rng.uniform(.00029, .00052) * np.array([.32, .96, .91, .56, .081]), dye)
    beard.emit(person, "Short sun-browned beard", "hair")


def pigment(person, points, *, beard=True):
    x, y, z = (points * 1000).T
    dye = np.array(person.pattern.skin)
    grain = .027 * np.sin(x * 5 + .27 * z) + .028 * np.cos(.36 * z - .42 * x)
    shade = .85 + .13 * smooth(65, 0, y) + grain + .023 * np.sin(z * .42)
    rgb = dye * shade[:, None]
    cheek = np.exp(-((np.abs(x) - 38) / 19) ** 2 - ((z + 24) / 17) ** 2)
    socket = np.exp(-((np.abs(x) - 27) / 19) ** 2 - ((z + 3) / 11) ** 2)
    front = smooth(38, 0, y)
    rgb += (cheek * front)[:, None] * (.061, -.024, -.016)
    rgb -= (socket * front)[:, None] * (.091, .079, .043)
    rgb[person.parts["ears"]] *= (.97, .81, .74)
    rgb[person.parts["lips"]] *= (.88, .62, .66)
    upper = np.exp(-((np.abs(x) - 29) / 14)**4 - ((z - 4.4) / 2.6)**2)
    rgb *= 1 - (.43 * upper * front)[:, None]
    if person.man and beard:
        lower = smooth(-49, -81, z) * smooth(29, 2, y)
        rgb *= (1 - .46 * lower)[:, None]
        moustache = np.exp(-((z + 58 + .24 * np.abs(x)) / 6)**2)
        chin = np.exp(-((z + 96) / 14)**2)
        growth = smooth(8, -12, y) * smooth(33, 16, np.abs(x)) * (moustache + chin)
        rgb *= (1 - .49 * growth)[:, None]
    if person.older:
        weather = np.exp(-((z - 26) / 9) ** 2) * (.44 + .47 * np.cos(.87 * z - .0023 * x**2))
        rgb *= (1 - .148 * weather * front)[:, None]
    return np.clip(rgb, .009, .9)


def eyes(person, scalp, place):
    """A closed globe, limbus and warm iris for each eye. Centre the iris on the opening of the lids."""
    azimuth = np.arange(32) * (TAU / 32)
    angle = np.array([.006, .078, .131, .176, .199, .245, .31, .39, .438, .457, .484, .513, .6, .78, 1.1, 1.6, 2.3, 3.09])
    rim = np.sin(angle[:, None])
    sphere = np.stack(np.broadcast_arrays(rim * np.cos(azimuth), -np.cos(angle[:, None]), -rim * np.sin(azimuth)), axis=2)
    radius = .0136 if person.man else .01245
    for centre in person.parts["eyes"]:
        radius_at = np.hypot(sphere[:, :, 0], sphere[:, :, 2])
        fleck = .61 + .29 * np.sin(29 * azimuth) + .09 * np.cos(8 * azimuth)
        band = smooth(.209, .297, radius_at) * smooth(.45, .32, radius_at)
        iris = np.array([.018, .009, .006]) + (.097 * fleck[None, :] * band)[:, :, None] * (1, .54, .27)
        iris *= (.34 + .66 * smooth(.174, .2, radius_at))[:, :, None]
        white = smooth(.456, .486, radius_at)[:, :, None]
        # Only the pigment is fixed to the eye. The sky reflection moves with the camera.
        color = (1 - white) * iris + white * (.504, .422, .342)
        look = centre + (-.00027 * np.sign(centre[0]), -.00105, .00028)
        person.cloth("Hazel eye", place(look + radius * sphere), "eye", cap=True, tint=color.reshape(-1, 3))
        lids(person, scalp, look, radius, place)


def brows(person, scalp, place):
    """Taper both ends and lay short strokes across the arch in the direction of growth."""
    hair = np.array(person.pattern.hair)
    strokes = Cords(4)
    rng = np.random.default_rng(981)
    for side in (-1, 1):
        def comb(u, track, side=side):
            arch, width = pingxi_skin.brow(person.pattern.role, side, u)
            z = arch + track * width + .00018 * np.sin(11.32 * u + track)
            line = []
            for x, h in zip(side * (.0092 + .041 * u), z, strict=True):
                point, normal, _, _ = scalp.ray_cast((x, -.09, h), (0, 1, 0))
                if point is None:
                    raise ValueError("Brow outside the face")
                line.append(point + normal * .00024)
            return place(line)

        for track in np.linspace(-.79, .79, 5):
            u = np.linspace(rng.uniform(0, .07), rng.uniform(.93, 1.), 26)
            width = .00004 + (.00026 if person.man else .00017) * np.sin(np.pi * u) ** .52
            strokes.length(comb(u, track), width, hair * rng.uniform(.87, 1.69))
        for _ in range(54):
            start = rng.uniform(.002, .846)
            u = np.linspace(start, min(.996, start + rng.uniform(.128, .334)), 7)
            angle = rng.uniform(.54, 1.24) * (.91 - start * 1.65)
            track = rng.uniform(-.81, .81) + angle * np.linspace(-.53, .79, len(u))
            width = rng.uniform(.000109, .000222) * np.array([.3, .7, 1., .93, .71, .51, .15])
            strokes.length(comb(u, track), width, hair * rng.uniform(.62, 1.35))
    strokes.emit(person, "Eyebrows", "hair")


def build(person, *, beard=True, headwear=True, shaven=False):
    """Fit the bare head as well as the village costume used on the road."""
    pattern, parts = person.pattern, person.parts
    axes = np.array(Euler((pattern.pitch, 0, pattern.look), "XYZ").to_matrix())
    pivot = np.array((0, -.107, person.h))

    def place(coords):
        return np.asarray(coords) @ axes.T + pivot

    points = parts["head"].astype(float)
    expression(person, points)
    posed = place(points)
    # Bring the base of the neck back onto the centre line of the coat.
    # Preserve the jaw and the width of the throat. Only the shoulder
    # cut retreats into the standing collar.
    x, y, z = points.T
    collar = np.column_stack((.054 * np.tanh(x / .062), -.014 + .046 * np.tanh((y - .101) / .057),
                              person.h + z - .007))
    tuck = smooth(-.062, -.143, z) * smooth(.002, .061, y)
    posed += (collar - posed) * tuck[:, None]
    head = person.make("Face and neck", posed, parts["quads"].tolist(), "face", tint=pigment(person, points, beard=beard))
    scalp = BVHTree.FromPolygons(points.tolist(), parts["quads"].tolist())
    eyes(person, scalp, place)
    brows(person, scalp, place)
    if beard:
        facial_hair(person, scalp, place)
    if shaven:
        if headwear:
            raise ValueError("The bare scalp has no support for the hair ornaments")
        # Keep the whole scanned cranium. The comb's shadow mask must
        # be omitted with it or a painted hairline will remain behind.
        hair_mask = np.zeros(len(points))
    else:
        shell, centre = hair(person, scalp, place)
        hair_mask = roots(person, centre, points)
    pingxi_skin.place(head, person, points, hair_mask)
    if headwear:
        if person.man:
            straw_hat(person, place)
        else:
            knot(person, shell, centre, place, axes)
    return BVHTree.FromPolygons(posed.tolist(), parts["quads"].tolist())
