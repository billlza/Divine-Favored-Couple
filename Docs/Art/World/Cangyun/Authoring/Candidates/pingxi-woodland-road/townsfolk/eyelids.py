"""Fit arched lids over the actual eye opening. Lengths are in metres, sweeps in radians."""

import numpy as np

from .forms import smooth

SWEEP = "Eyelid sweep"
CLOSED = "Closed lids"
# Seconds to the first blink, then interval. These are performance directions, not random timers.
TIMING = {"mender": (.87, 4.26), "porter": (3.27, 4.86), "dyer": (1.51, 3.67)}


def opening(scalp, centre, radius, columns):
    """Find the exposed arc of the globe, including the tilt of the corners."""
    sweep = np.linspace(-1.19, 1.19, 193)
    exposed = []
    for x, height in enumerate(np.sqrt(radius * radius - columns * columns)):
        y = centre[1] - height * np.cos(sweep)
        z = centre[2] + height * np.sin(sweep)
        hits = [scalp.ray_cast((centre[0] + columns[x], -.064, level), (0, 1, 0), .20)[0] for level in z]
        front = np.array([point.y if point is not None else .1 for point in hits])
        clear = np.flatnonzero(y < front)
        if len(clear):
            exposed.append((x, sweep[clear[0]], sweep[clear[-1]]))
    if len(exposed) < .58 * len(columns):
        raise ValueError("Not enough of the globe is exposed")
    ids, lower, upper = np.asarray(exposed).T
    limits = np.stack([np.interp(np.arange(len(columns)), ids, values) for values in (lower, upper)])
    limits[:, 1:-1] = .25 * limits[:, :-2] + .50 * limits[:, 1:-1] + .25 * limits[:, 2:]
    return limits


def lids(person, scalp, centre, radius, place):
    x = np.linspace(-.961, .961, 45) * radius
    low, high = opening(scalp, centre, radius, x)
    meeting = .71 * low + .29 * high
    # The hinge passes through both globe centres. Its axis is the local X axis,
    # unchanged by pitch. The upper rim comes down just ahead of the lower one.
    hinge = place((0, centre[1], centre[2]))
    phase = np.array([0, .018, .047, .089, .15, .23, .339, .483, .65, .82, 1.])[:, None]

    def shell(angle, reach):
        return place(centre + np.stack(np.broadcast_arrays(x, -reach * np.cos(angle), reach * np.sin(angle)), axis=2))

    for upper, rim, stop, breadth in ((True, high - .033, 1.28, .00058), (False, low + .011, -1.35, .00029)):
        reach = np.sqrt((radius + breadth)**2 - x**2)
        start = (1 - phase) * rim + phase * stop
        end = (1 - phase) * (meeting + (-.026 if upper else .026)) + phase * stop

        # The thin dark margin belongs to the moving lid, including its closed pose.
        line = np.exp(-(phase / (.036 if upper else .019))**2)
        dye = np.asarray(person.pattern.skin) * (1, .859, .79)
        colour = np.broadcast_to(dye, (*start.shape, 3)) * (.93 + .07 * smooth(.03, .18, phase))[:, :, None]
        colour *= 1 - (.903 if upper else .307) * line[:, :, None]
        orient = slice(None, None, 1 if upper else -1)
        name = "Upper eyelid" if upper else "Lower eyelid"
        lid = person.panel(name, shell(start, reach)[orient], "skin", tint=colour[orient].reshape(-1, 3))
        lid["blink_pivot"] = hinge.tolist()
        lid["blink_timing"] = TIMING[person.pattern.role]
        layer = lid.data.attributes.new(SWEEP, "FLOAT", "POINT")
        layer.data.foreach_set("value", (start - end)[orient].astype(np.float32).ravel())
        lid.shape_key_add(name="Basis", from_mix=False)
        target = lid.shape_key_add(name=CLOSED, from_mix=False)
        target.data.foreach_set("co", shell(end, reach)[orient].astype(np.float32).ravel())
        target.value = 0
