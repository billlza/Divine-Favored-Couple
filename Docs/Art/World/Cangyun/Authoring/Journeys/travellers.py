"""Foot plants measured in scene metres, on the same timeline as the moving body."""

from math import atan2, sin, pi, hypot

from movement import joint, FPS


def footfalls(name, start, end, begin, arrive, steps, *, heave=0.031, lift=0.096, ground=None, plant=None,
              lead_frames=(), gather=True):
    """Alternate fixed stance and swing; the last half-step gathers both feet.

    With gather=False the leading foot reaches the destination and
    the weight stays between the two planted feet until the next cue.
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
    transfers = steps + int(gather)
    # A step over a sill can take longer than the following strides.
    # Reserve a whole number of frames for each lead step. The remaining
    # transfers, including the final gather, keep a common cadence.
    if (len(lead_frames) >= transfers or any(type(n) is not int or n < 4 for n in lead_frames)
            or last - first - sum(lead_frames) < 4 * (steps - len(lead_frames))):
        raise ValueError(f"{name}: not enough time for the first steps")

    def cadence(tick):
        start = first
        for i, frames in enumerate(lead_frames):
            if tick < start + frames:
                return i + (tick - start) / frames
            start += frames
        if start >= last:
            raise ValueError(f"{name}: no time to gather the feet")
        return len(lead_frames) + (tick - start) / (last - start) * (transfers - len(lead_frames))

    hip = []
    feet = {-1: [], 1: []}
    yaw = atan2(dx, -dy)
    for frame in range(first, last + 1):
        time = frame / FPS
        # The stride shortens as the figure departs and comes to rest.
        beat = cadence(frame)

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
        weight = min(1.0, beat, transfers - beat)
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
