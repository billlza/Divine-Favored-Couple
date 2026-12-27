"""The old Yaochi road. Stone to the bend, then two lines of rare herbs
and a guest house overlooking the water.
"""

from geometry import Model, track


def hill_path(p, rng):
    m = Model("Yaochi | hill path")
    track(
        m,
        p,
        -66,
        -28,
        keys=("old", "grey", "pale", "quartz"),
        columns=5,
        span=0.911,
        apron=0.61,
        bed="shale",
        rng=rng,
    )
    track(m, p, -11, 4, keys=("pale", "quartz", "shingle"), columns=5, span=0.767, apron=0.67, bed="brick", rng=rng)
    for a, b in p.bands(-28, -11, 0.813):

        def band(d):
            # Enlarge the east side of the path for the encounter. Build
            # both grades and the flat landing with shared station heights.
            u = p.edge(d, -1) - 0.61
            v = p.edge(d, 1) + 0.67
            if d < -26:
                v += (6.914 - v) * (d + 28) / 2
            elif d > -12:
                v += (6.914 - v) * (-11 - d)
            else:
                v = 6.914
            return u, v, p.elevation(d)

        x, y, h = band(a)
        u, v, k = band(b)
        m.slab("grey", [(x, a, h), (y, a, h), (v, b, k), (u, b, k)], min(h, k) - 0.586, bevel=0.003)
        for s in (-1, 1):
            corners = (
                [(t, d, z) for t, d, z in ((x, a, h), (x - 0.148, a, h), (u - 0.148, b, k), (u, b, k))]
                if s < 0
                else [(y, a, h), (y + 0.148, a, h), (v + 0.148, b, k), (v, b, k)]
            )
            if s < 0:
                corners.reverse()
            m.slab("celadon", corners, min(h, k) - 0.591, bevel=0.008)
    m.build()
