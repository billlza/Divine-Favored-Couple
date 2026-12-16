"""Surface marbling of the three sauces in the supper scene."""

import numpy as np
from wanqing_lacquer import centre_grid, field, smooth

SIZE = 512
POTS = {
    "Duck glaze": ((.429, .187, .055), 683),
    "Roast glaze": ((.512, .283, .103), 775),
    "Fish broth": ((.409, .231, .112), 189),
}


def oil(rng):
    """Rounded fat droplets, a brighter meniscus and the shallow ridge around each drop."""
    radii = np.zeros((SIZE, SIZE))
    for _ in range(461):
        x, y = rng.uniform(0, SIZE, 2)
        r = .91 + 6.78 * rng.random() ** 3
        a = slice(max(0, int(x - r - 3)), min(SIZE, int(x + r + 4)))
        b = slice(max(0, int(y - r - 3)), min(SIZE, int(y + r + 4)))
        row, column = np.ogrid[b, a]
        inside = .5 + (r - np.hypot(column + .5 - x, row + .5 - y)) * .52
        radii[b, a] = np.maximum(radii[b, a], smooth(inside))
    return radii


def surface(recipe, shade):
    tint, seed = POTS[recipe]
    rng = np.random.default_rng(seed)
    u, v = centre_grid(SIZE, SIZE)
    pooled = field(rng, u, v, 8, 9)
    sheen = field(rng, u, v, 27, 23)
    radius = np.hypot(u - .5, v - .5)
    rim = smooth((radius - .302) * 6.5)
    liquid = .32 * field(rng, u, v, 5, 5) + .13 * sheen + .31 * pooled
    edge = smooth((rim + liquid - .77) * 3.2)
    fat = oil(rng)
    gloss = np.maximum(fat, edge)
    # Darken the broth under the serving. The thin outer pool shows some of the warm clay through it.
    value = (1 + .162 * rim + .144 * pooled + .061 * sheen) * (1 - .72 * shade)
    hue = tint + gloss[..., None] * (.121, .086, .014)
    colour = hue * value[..., None]
    height = .091 * gloss + .103 * pooled + .018 * sheen + .22 * np.exp(-((radius - .483) / .006) ** 2)
    roughness = .209 - .084 * gloss + .043 * sheen + .044 * pooled
    return colour, height, roughness
