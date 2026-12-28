"""Fitted, silent dialogue acting. All weights and facial keys are saved in the Blender source."""

from dataclasses import dataclass
from math import exp
from garment import sculpt, smooth
from movement import FPS, joint, bind


def beats(phrases, tick):
    t = tick / FPS
    a = b = 0
    for onset, duration, opening in phrases:
        strength = 1 - smooth(0, duration, abs(t - onset))
        a += strength * opening
        b += strength * (1 - opening)
    total = max(a + b, 1)
    return a / total, b / total


def expression(x, y, z, *, eyes=1.568, smile=False):
    h = z - eyes
    front = smooth(-0.036, -0.108, y)
    jaw = smooth(-0.065, -0.081, h) * (1 - smooth(-0.113, -0.153, h)) * front
    lip = exp(-(((h + 0.072) / 0.023) ** 2) - (x / 0.041) ** 4) * front
    corner = lip * smooth(0, 0.024, abs(x))
    cheek = exp(-(((h + 0.041) / 0.028) ** 2) - ((abs(x) - 0.039) / 0.026) ** 2) * front
    speak = (x * (1 - 0.072 * lip), y + 0.0026 * jaw - 0.0021 * lip, z - 0.0114 * jaw + 0.0011 * corner)
    if smile:
        second = (
            x * (1 + 0.135 * lip),
            y - 0.0024 * cheek + 0.0011 * corner,
            z + 0.0056 * corner + 0.0019 * cheek - 0.0011 * jaw,
        )
    else:
        second = (
            x * (1 + 0.076 * lip),
            y - 0.0013 * cheek + 0.0024 * corner,
            z - 0.0047 * corner + 0.0011 * cheek + 0.0005 * jaw,
        )
    return speak, second


@dataclass(frozen=True)
class MouthFit:
    """Centre seam and depth of the inner roll in each workshop head,
    measured after the lip finish. Use the same offset for the jaw,
    enamel, tongue, and the recessed pigment on the insides of the lips.
    """

    height: float
    depth: float
    lower: float


MOUTHS = {
    "porter": MouthFit(0, 0, .00177),
    "dyer": MouthFit(.010338, .00489, .00131),
    "mender": MouthFit(.009931, .00447, .00154),
}


def lip_rims(mesh, height, fit):
    """Follow each vermilion loop from the central lower lip to its
    upper counterpart. A height threshold alone crosses the seam several
    times on either side, leaving notches when the jaw opens."""
    angles = {}
    for face in mesh.polygons:
        ring = tuple(face.vertices)
        for i, j in enumerate(ring):
            before = ring[i - 1]
            after = ring[(i + 1) % len(ring)]
            for a, b in ((before, after), (after, before)):
                angles.setdefault(j, {}).setdefault(a, set()).add(b)
    centre = height + fit.height - 0.073418

    def point(i):
        return mesh.vertices[i].co

    seeds = [
        v.index
        for v in mesh.vertices
        if abs(v.co.x) < 0.00005
        and -0.1323 < v.co.y - fit.depth < -0.1277
        and centre - fit.lower < v.co.z < centre
    ]
    if len(seeds) != 4:
        raise ValueError(f"Ambiguous inner lip rolls: {len(seeds)}")
    rims = {}
    for layer, first in enumerate(sorted(seeds, key=lambda k: point(k).z, reverse=True)):
        for side in (-1, 1):
            chain = [first]
            choices = [n for n in angles[first] if side * point(n).x > 0.00001]
            if len(choices) != 1:
                raise ValueError("Missing horizontal seam")
            chain.append(choices[0])
            while side * point(chain[-1]).x > 0.00001:
                old, last = chain[-2:]
                onward = angles[last].keys() - angles[last][old] - {old}
                if len(onward) != 1 or len(chain) > 42:
                    raise ValueError("Interrupted lip topology")
                chain.append(next(iter(onward)))
            if abs(point(chain[-1]).x) > 0.00001 or point(chain[-1]).z <= centre:
                raise ValueError("Unclosed roll")
            corner = max(range(len(chain)), key=lambda i: abs(point(chain[i]).x))
            for k, j in enumerate(chain):
                # Both sides of the roll merge at the lateral commissure.
                pos = point(j)
                weight = 0.5 + (0.5 if k < corner else -0.5) * (1 - smooth(0.008, 0.019, abs(pos.x)))
                rims[tuple(pos)] = (layer, weight)
    return rims


def voiced(x, y, z, level, rims):
    # The lip rolls turn inward at the seam. Their corners move less
    # than the chin and the lower lip drops before rolling back.
    a = abs(x)
    h = z - level
    mid = -0.073423 + 0.00053 * smooth(0.003, 0.011, a) - 0.00031 * smooth(0.013, 0.02, a)
    radius = 0.000107 + 0.0037 * smooth(0.005, 0.024, a)
    lower = 1 - smooth(mid - radius, mid + radius, h)
    if (x, y, z) in rims:
        lower = rims[(x, y, z)][1]
    open_hinge = (1 - smooth(-0.052, -0.013, y)) * smooth(-0.153, -0.105, h)
    lip = exp(-(((h - mid) / 0.018) ** 2))
    free = (1 - smooth(0.003, 0.027, a)) * open_hinge
    chin = (1 - smooth(0.011, 0.061, a)) * open_hinge
    swing = lower * (0.0091 * chin + 0.0054 * free)
    raised = 0.00113 * lip * free * (1 - lower)
    slip = 0.127 * swing + 0.00126 * lip * free
    return (x * (1 - 0.118 * free * lip), y + slip, z - swing + raised)


def oral_cavity(head, neck, end, phrases, fit):
    """The portrait has an opening behind the inner lips. Support the
    opening with a recessed palate, upper dental arcade and moving tongue.
    """
    from math import sin, cos
    from mathutils import Vector
    from geometry import Model
    from felines import rigid

    z = head.h + fit.height - 0.07345
    basepoint = head.origin + Vector((0, fit.depth, 0))
    palate = Model(head.name + " | palate")
    palate.cushion("throat", (0, -0.097, z - 0.0014), (0.033, 0.012, 0.022), loops=13, sides=30)
    for side in (-1, 1):
        for k in range(4):
            a = side * (0.1193 + 0.221 * k)
            centre = (0.031 * sin(a), -0.085 - 0.03141 * cos(a), z - 0.00015 + 0.0016 * k / 3)
            palate.cushion("incisor", centre, (0.00383, 0.00261, 0.00281), loops=10, sides=15, yaw=a)
    rigid(palate, basepoint, 0, 1, neck)
    tip = Model(head.name + " | tongue")
    tip.cushion("tongue", (0, -0.101, z - 0.0052), (0.0177, 0.0123, 0.00473), loops=11, sides=27)
    keys = []
    for frame in range(1 + round(end * FPS)):
        wide, _ = beats(phrases, frame)
        keys.append((frame / FPS, (0, 0.00133 * wide, -0.00796 * wide), (0.163 * wide, 0, 0)))
    base = joint(head.name + " | tongue base", basepoint + Vector((0, -0.093, z - 0.003)), keys, parent=neck)
    rigid(tip, basepoint, 0, 1, base)


def stain_lips(face, level, depth):
    """The paired inner rolls lie behind the vermilion. Darken only
    that recessed strip, which opens with the two actual lip surfaces."""
    channel = face.data.color_attributes.active_color
    if not channel or channel.domain != "POINT":
        raise ValueError(f"{face.name} needs its lip pigmentation")
    for vertex, sample in zip(face.data.vertices, channel.data, strict=True):
        x, y, z = vertex.co
        h = z - level
        start = depth - 0.12868 + 0.00421 * (abs(x) / 0.016) ** 1.8
        rim = smooth(start - 0.00046, start + 0.00141, y) * smooth(-0.111, -0.117, y - depth)
        close = 1 - smooth(0.00043, 0.00397, abs(h + 0.0734))
        amount = rim * close * (1 - smooth(0.011, 0.018, abs(x)))
        if amount:
            r, g, b, a = sample.color
            sample.color = (r * (1 - 0.917 * amount), g * (1 - 0.983 * amount), b * (1 - 0.934 * amount), a)


def act(head, neck, end, label, phrases, arches, *, smile=False, astonished=False, mouth=None):
    if mouth is not None and not astonished:
        raise ValueError("A custom mouth fit requires the open-jaw rig")
    face = next(m for m in head.pieces if m.name.endswith(" | visage"))
    eyebrows = next(m for m in head.pieces if m.name.endswith(" | Eyebrows"))
    brow = joint(
        label + " | eyebrows",
        head.origin,
        [(t, (0, -0.0006 * h, 0.0043 * h), (0, 0, 0)) for t, h in arches],
        parent=neck,
    )
    jaw = joint(label + " | expression", head.origin, [(t, (0, 0, 0), (0, 0, 0)) for t in (0, end)], parent=neck)
    for mesh, binding in ((face, jaw), (eyebrows, brow)):
        head.pieces.remove(mesh)
        bind(mesh, binding)
    level = head.h
    if astonished:
        fit = MOUTHS[head.pattern.role] if mouth is None else mouth
        level += fit.height
        stain_lips(face, level, fit.depth)
        rims = lip_rims(face.data, head.h, fit)
        oral_cavity(head, neck, end, phrases, fit)

    def deform(x, y, z):
        first, second = expression(x, y, z, eyes=level, smile=smile)
        return (voiced(x, y, z, level, rims) if astonished else first), second

    sculpt(
        face,
        deform,
        lambda tick: beats(phrases, tick),
        1 + round(end * FPS),
        names=("Speak", "Smile" if smile else "Resolve"),
    )
    return face
