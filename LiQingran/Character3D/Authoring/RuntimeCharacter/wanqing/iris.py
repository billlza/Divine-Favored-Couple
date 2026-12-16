"""A grey-brown iris inside the fitted H globe. All dimensions are in metres.

The fibres are beneath the tear film. They modulate only the pigment. A light or sky
catchlight belongs on the moving optical surface, never at a fixed point on this map.
"""

import numpy as np

from .loom import periodic, smooth

EYE_SPAN = .032
SIZE = 1024

# The realtime chart sits on the outer cornea. Allow for the apparent
# enlargement of the recessed iris, with a slightly wider pupil in shade.
MAGNIFICATION = 1.046
PUPIL_IN_SHADE = 1.434


def stroma(turns, radius, pupil):
    """Uneven, interlaced bundles run from the pupil towards the dark limbal border."""
    rng = np.random.default_rng(1289)
    # The collarette changes both the direction of the fibres and their pigmentation.
    # Its raised edges break up into small islands instead of forming a yellow ring.
    scallop = periodic(rng, turns, 36)
    rim = .493 + .037 * periodic(rng, turns, 17) + .023 * scallop
    across = radius - rim
    fan = turns + .0042 * periodic(rng, turns, 23) * np.sin(6.8 * across)
    spread = fan + .0014 * np.sin(21. * across + scallop)
    arc = radius + .024 * scallop + .015 * periodic(rng, turns, 49)
    bundle = periodic(rng, fan, 74)
    fine = periodic(rng, spread, 355)
    roots = periodic(rng, turns, 188)
    threads = periodic(rng, fan - .0041 * across, 218)
    loose = smooth(-.09, .14, across)
    fibres = .48 * fine + .52 * (roots + loose * (threads - roots))
    openings = smooth(.01, .72, periodic(rng, turns, 79))
    crypts = openings * np.exp(-((across - .017 * threads) / .079) ** 2)
    ridges = np.exp(-((across + .032 + .016 * fine) / .029) ** 2) * smooth(-.45, .88, scallop)
    rings = np.sin(118. * arc + 1.5 * periodic(rng, turns, 12)) * smooth(.56, .81, radius)
    weave = periodic(rng, turns + .051 * across, 131) * periodic(rng, turns - .071 * arc, 203)
    ray = periodic(rng, turns - .017 * across, 35)
    grain = (.18 * bundle + .26 * ray + .48 * fibres + .49 * ridges
             - .46 * crypts + .09 * rings + .28 * weave)
    falloff = 1. - .934 * smooth(.673, .954, radius + .047 * fibres + .037 * bundle)
    # A warm band of fibres radiates out from the pupil. Its irregular
    # edge follows the collarette and recedes into the cooler limbus.
    copper = 1. - smooth(.46, .79, radius + .068 * fibres)
    pigment = np.array([.0586, .0368, .0247]) + grain[..., None] * [.097, .061, .036]
    pigment += copper[..., None] * [.0023, .00098, -.0029]
    edge = pupil + .003 * bundle + .0036 * roots
    margin = smooth(edge - .018, edge + .045, radius)
    return .0019 + np.maximum(pigment, .001) * (falloff * margin)[..., None]


def sclera(turns, r):
    """Faint capillaries split as they approach the limbus, fading before the iris."""
    rng = np.random.default_rng(507)
    theta = turns * (2 * np.pi)
    vein = np.zeros_like(r)
    for count in (17, 29):
        curve = periodic(rng, turns, count + 2)
        lean = periodic(rng, turns, count)
        wave = .026 * np.sin(18. * r + 7. * theta) + .012 * np.sin(53. * r + 2. * theta)
        path = theta + .084 * curve + .16 * (r - 1.) * lean + wave
        trunk = np.sin(.5 * count * path)
        branch = np.sin(.5 * count * (path + .27 * (r - 1.69) * curve))
        vein += np.exp(-(trunk / .062)**2) + .53 * np.exp(-(branch / .048)**2) * smooth(1.78, 1.59, r)
    tint = smooth(1.19, 1.91, r)
    white = np.array([.519, .458, .431]) - tint[..., None] * [.104, .168, .163]
    return white - (vein * smooth(1.21, 1.87, r))[..., None] * [.011, .034, .036]


def globe(iris_diameter, pupil_diameter):
    """Project the measured iris onto the same 32 mm chart used by the animated gaze."""
    if not 0 < pupil_diameter < iris_diameter < EYE_SPAN:
        raise ValueError("Invalid iris or pupil diameter")
    axis = ((np.arange(SIZE, dtype=np.float32) + .5) / SIZE - .5) * EYE_SPAN
    x, y = axis[None, :], -axis[:, None]
    turns = np.arctan2(y, x) / (2 * np.pi)
    r = np.hypot(x, y) / (.5 * iris_diameter)
    iris = stroma(turns, r, pupil_diameter / iris_diameter)
    # Diffuse light falls off towards the upper lid. Preserve pigment in the lower iris.
    # A broad penumbra keeps the upper iris brown even under the lid.
    # The window itself is reflected by the animated cornea.
    iris *= (.245 + 1.24 * smooth(.415, -.64, y / (.5 * iris_diameter)))[..., None]
    # Warm the sclera near the corners, with a soft cool transition along the limbus.
    white = sclera(turns, r)
    # As the cornea turns away from the light, the sclera recedes into the
    # two corners. Keep the fine fibres visible through the limbal transition.
    corner = smooth(.0107, .0146, np.abs(x))
    tide = np.exp(-((r - 1.021) / .18) ** 2)
    cover = smooth(-.0015, .0044, y)
    shade = (.94 - .214 * tide) * (1. - .644 * cover) * (1. - .424 * corner)
    white *= 1. - corner[..., None] * [.044, .316, .341]
    return iris + (white * shade[..., None] - iris) * smooth(.947, 1.153, r)[..., None]
