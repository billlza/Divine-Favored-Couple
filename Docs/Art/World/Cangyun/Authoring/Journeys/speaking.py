"""Fitted, silent dialogue acting. All weights and facial keys are saved in the Blender source."""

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


def act(head, neck, end, label, phrases, arches, *, smile=False):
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
    sculpt(
        face,
        lambda x, y, z: expression(x, y, z, eyes=head.h, smile=smile),
        lambda tick: beats(phrases, tick),
        1 + round(end * FPS),
        names=("Speak", "Smile" if smile else "Resolve"),
    )
    return face
