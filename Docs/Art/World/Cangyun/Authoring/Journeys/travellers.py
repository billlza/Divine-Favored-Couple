"""Foot plants measured in scene metres, on the same timeline as the moving body."""

from math import atan2, sin, pi, hypot

from movement import joint, FPS


def footfalls(name, start, end, begin, arrive, steps, *, heave=0.031, lift=0.096, ground=None, plant=None):
    """Alternate fixed stance and swing; the last half-step gathers both feet.

    'end' is in the same Z-up coordinate system as the Blender meshes.
    Separate world-space feet do not inherit the vertical bob of the robe.
    A fitted outsole can return its own translation and rotation, given
    the support point and lift above that point in metres.
    """
    x, y, z = start
    dx, dy, dz = (b - a for a, b in zip(start, end))
    length = hypot(dx, dy)
    first, last = round(begin * FPS), round(arrive * FPS)
    if length < 0.03 or steps < 2 or last - first < steps * 4 or first < 0:
        raise ValueError(f"{name}: invalid approach")
    hip = []
    feet = {-1: [], 1: []}
    yaw = atan2(dx, -dy)
    for frame in range(first, last + 1):
        time = frame / FPS
        u = (frame - first) / (last - first)
        # The stride shortens as the figure departs and comes to rest.
        beat = u * (steps + 1)

        def station(f):
            t = max(0.0, min(1.0, f / steps))
            h = ground(x + dx * t, y + dy * t) - z if ground else dz * t
            return dx * t, dy * t, h

        samples = {}
        for s in feet:
            offset = 0 if s > 0 else 1
            landing = 2 * ((int(beat) - offset) // 2) + offset
            f = min(1.0, beat - landing)
            a, b = station(landing - 1), station(landing + 1)
            travel = f * f * (3 - 2 * f)
            change = 1 if a != b else 0
            arc = sin(pi * f) ** 2 * change
            pos = tuple(aa + (bb - aa) * travel for aa, bb in zip(a, b))
            samples[s] = pos
            if plant is None:
                foot = (pos[0], pos[1], pos[2] + arc * lift), (0, 0, 0)
            else:
                foot = plant(s, pos, arc * lift)
            feet[s].append((time, *foot))
        cross = sin(pi * beat)
        sway = 0.034 * cross
        base = [(a + b) * 0.5 for a, b in zip(samples[1], samples[-1])]
        weight = min(1.0, beat, steps + 1 - beat)
        hip.append(
            (
                time,
                (base[0] + sway * dy / length, base[1] - sway * dx / length, base[2] + heave * (cross * cross)),
                (-0.036 * weight, 0.019 * cross, 0.064 * sin(pi * (beat - 0.5)) * weight),
            )
        )
    return hip, feet, yaw


def approach(name, start, end, begin, arrive, steps, *, heave=0.031, lift=0.096, ground=None):
    hip, feet, yaw = footfalls(name, start, end, begin, arrive, steps, heave=heave, lift=lift, ground=ground)
    root = joint(name + " | stride", start, hip)
    contacts = {s: joint(f"{name} | sole {s:+}", start, keys) for s, keys in feet.items()}
    return root, contacts, yaw
