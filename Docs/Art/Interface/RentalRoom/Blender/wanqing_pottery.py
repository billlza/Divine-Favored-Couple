"""Meridian of the bowls and platters, hand-painted in the same coordinate system.

Local dimensions are metres before scaling under the dish's transform. Each
station gives a radius, height and position on the unrolled porcelain chart.
"""

import math

import numpy as np
from wanqing_lacquer import centre_grid, field, smooth

SEGMENTS = 96
FLAT = .36
# Start below the raised base, run round the unglazed foot and up to the lip.
OUTSIDE = ((.014, .008, .034), (.024, .006, .065), (.026, .003, .081), (.0268, .0006, .092),
           (.0275, .0, .097), (.0313, .0, .11), (.032, .00035, .114), (.0324, .0016, .122),
           (.033, .004, .13), (.031, .008, .146), (.043, .015, .202), (.055, .02373, .262),
           (.065, .031, .312), (.072, .04194, .37), (.078, .05131, .426), (.081, .056, .453),
           (.0834, .0656, .493), (.084, .068, .504), (.08383, .0691, .511), (.083, .07, .518),
           (.081, .07024, .527), (.080, .070, .532), (.0793, .06934, .538))
INSIDE = ((.07891, .066, .552), (.077, .059, .582), (.0722, .051, .625), (.065, .039, .685),
          (.054, .03183, .742), (.042, .024, .805), (.032, .0207, .848), (.018, .018, .918), (.007, .0176, .966))
PROFILE = OUTSIDE + INSIDE
BANDS = ((.055, .02373), (.07972, .054), (.076, .05733))
SIZE = 1024


def base(x, y):
    """Height of the inside of a shallow plate, accounting for the facets between meridians."""
    angle = np.arctan2(y, x)
    step = math.tau / SEGMENTS
    radius = np.hypot(x, y) * np.cos(angle % step - .5 * step) / math.cos(step / 2)
    r, z, _ = np.asarray((*INSIDE, (0., .0176, 1.)))[::-1].T
    if not np.isfinite(radius).all() or np.max(radius) > r[-1]:
        raise ValueError("Contents extend beyond the inner wall of the platter")
    return FLAT * np.interp(radius, r, z)


def leaves(u, v):
    """Brush the underglaze before firing. Interrupted willow sprays alternate with three ripples."""
    # A few lanes round the circumference. Shift the inner decoration by half a spray.
    phase = u * 7 + .5 * (v > .54)
    x = (phase + .5) % 1 - .5
    y = np.where(v > .54, (.736 - v) / .108, (v - .325) / .102)
    width = .036 + .014 * np.sin(17 * v + math.tau * phase)
    bough = y - (.025 - 1.48 * x + .38 * np.sin(6.4 * x))
    ink = np.exp(-((bough / width) ** 2)) * smooth((.43 - abs(x)) * 9) * .82
    for root, tip, bend, thick in [((-.32, .16), (-.106, .787), -.041, .045), ((-.235, .005), (.071, .536), .068, .053),
                                   ((-.16, -.06), (.164, .24), .053, .054), ((-.112, -.054), (.059, -.766), -.052, .055),
                                   ((.021, .02), (.286, -.534), .017, .042), ((.141, .109), (.371, .533), .034, .045)]:
        dx, dy = tip[0] - root[0], (tip[1] - root[1]) * .263
        s, t = x - root[0], (y - root[1]) * .263
        length = math.hypot(dx, dy)
        amount = np.clip((s * dx + t * dy) / length ** 2, 0, 1)
        envelope = np.sin(math.pi * amount)
        distance = (s * dy - t * dx) / length - bend * envelope
        # Pooling at the shoulder of each stroke, taper to a dry brush tip.
        stroke = smooth(.52 + (thick * envelope - abs(distance)) * 92) * smooth(envelope * 8)
        ink = np.maximum(ink, stroke * (.56 + .37 * (1 - amount)))
    for offset in (.55, .70, .80):
        ripple = y + offset + .08 * np.cos(x * 18 - offset * 6.)
        ink = np.maximum(ink, .55 * np.exp(-((ripple / .038) ** 2)) * smooth((.14 - abs(x + .262)) * 12))
    return ink


def pigment(u, v):
    rng = np.random.default_rng(446)
    wash = field(rng, u, v, 20, 15)
    grit = field(rng, u, v, 277, 157)
    slip = field(rng, u, v, 91, 31)
    rim = v + .003 * wash + .0012 * slip
    brush = leaves(u + .0018 * wash, rim)
    dark = np.maximum.reduce([np.exp(-((rim - line) / thickness) ** 2) for line, thickness in
                              ((.205, .004), (.219, .005), (.433, .005), (.522, .012), (.585, .004), (.613, .005), (.838, .005))])
    depth = np.clip((dark + .726 * brush) * (1.02 + .14 * slip + .21 * wash), 0, 1)
    foot = smooth((.149 - rim) * 119)
    wheel = np.sin(math.tau * 87 * v + wash * 2.2 + .243 * slip)
    body = np.array((.558, .742, .696)) + smooth(7 * (v - .46))[..., None] * (.259, .127, .084)
    body = body + (.037 * wash + .016 * wheel + .037 * grit + .027 * slip)[..., None]
    clay = np.array((.595, .462, .327)) + (.105 * grit + .053 * slip)[..., None]
    blue = np.array((.071, .215, .28)) + (.044 * wash + .023 * grit)[..., None]
    body += (blue - body) * depth[..., None]
    colour = body + (clay - body) * foot[..., None]
    height = .052 * wheel + .12 * depth + .08 * slip + (.044 + .35 * foot) * grit
    roughness = .26 - .064 * depth + .07 * slip + .05 * grit + .047 * wash + .45 * foot
    return np.clip(colour, 0, 1), height, roughness


def kiln():
    return pigment(*centre_grid(SIZE, SIZE))
