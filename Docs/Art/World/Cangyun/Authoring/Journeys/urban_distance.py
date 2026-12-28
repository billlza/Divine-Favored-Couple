"""Low-detail residential envelopes for lines of sight beyond the nearest block."""


def distant(m, x, y, z, width, depth, floors, rng):
    """Only silhouettes and lit floors survive across the second city block."""
    h = 3.08 * floors
    m.box("cement", (x, y, z + h / 2), (width, depth, h))
    m.box("vinyl", (x, y, z + h + 0.99), (width * 0.437, depth * 0.573, 2.21))
    m.box("ink", (x, y, z + h), (width + 0.17, depth + 0.17, 0.417))
    dx = width * 0.5 - 0.071
    dy = depth * 0.5 - 0.071
    for k in range(floors):
        f = z + 1.31 + 3.08 * k
        for s in (-1, 1):
            pane = rng.choice(("blueglass", "slateGlass", "office", "slateGlass"))
            m.box(pane, (x + dx * s, y, f), (0.251, depth * 0.871, 1.53))
            m.box("slateGlass", (x, y + dy * s, f), (width * 0.831, 0.253, 1.57))
