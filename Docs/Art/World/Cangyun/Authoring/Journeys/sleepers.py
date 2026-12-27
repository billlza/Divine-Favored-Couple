"""Repose on a floor or an open terrace. Preserve the contour of the
collar, close the eyes, settle the sleeve and spread the heavy outer hem.
"""

from math import cos, sin, pi
from mathutils import Vector
from company import attendant
from garment import smooth


def fallen(
    name,
    xyz,
    yaw,
    rng,
    *,
    role,
    coat,
    trim,
    turn=0.23,
    fold=0.0,
    together=False,
    plain=False,
    waist=None,
    belt="ink",
    dress=None,
    separate_arms=False,
):
    """Local Y runs heel to crown. A lazy S-curve through hip and knee
    lets three fallen figures read differently even in the far view.
    """
    layers = attendant(
        name,
        xyz,
        yaw,
        rng,
        role=role,
        coat=coat,
        trim=trim,
        height=1.69,
        together=together,
        asleep=True,
        plain=plain,
        waist=waist,
        belt=belt,
        separate_arms=separate_arms,
    )
    if dress is not None:
        dress(layers)
    for obj in layers:
        for vert in obj.data.vertices:
            x, y, h = vert.co
            # Independent neck rotation fades behind the two lapels.
            shoulder = smooth(0.87, 1.32, h)
            head = smooth(1.368, 1.46, h)
            twist = turn * (0.65 * head + 0.35 * shoulder) + 0.137 * fold * (1 - shoulder)
            a = x * cos(twist) - y * sin(twist)
            b = x * sin(twist) + y * cos(twist)
            boot = 1 - smooth(0.13, 0.79, h)
            bend = fold * 0.38 * (1 - smooth(0.0, 0.931, h))
            hang = smooth(0.17, 0.309, abs(x)) * smooth(0.65, 0.736, h) * (1 - smooth(1.172, 1.324, h))
            wave = 1 - smooth(0.109, 0.857, h)
            reach = h + 0.073 * fold * a - 0.154 * boot * abs(fold)
            centre = -0.791 + reach
            depth = 0.116 - b + 0.015 * shoulder - 0.031 * head - 0.053 * boot
            depth += 0.122 * abs(fold) * sin(pi * min(1, h / 0.932))
            depth -= 0.122 * hang
            # Compress the final centimetres smoothly. A hard cut at the
            # boards gives zero-area faces in the gathered hem.
            floor = 0.002 + 0.00081 * (cos(9 * a) + sin(13 * h)) * 0.43
            z = floor + 0.5 * (depth + (depth * depth + 0.000052) ** 0.5)
            a += wave * 0.041 * sin(h * 4.627 + fold) * sin(a * 8.941) + bend
            vert.co = Vector((a, centre, z))
        obj.data.update()
    return layers
