"""Three cuts of the rain-soaked robe. All maps follow the same yarn coordinates.

The first array row is v=1. Dyes are linear reflectance. The wet front follows
the warp and leaves a thin line of sediment where water has started to recede.
"""

import math
from dataclasses import dataclass

import numpy as np
from wanqing_lacquer import centre_grid, field, smooth

REPEAT = .215


@dataclass(frozen=True)
class Hemp:
    size: int
    threads: tuple[int, int]
    dye: tuple[float, float, float]
    seed: int
    saturation: float


CUTS = {
    "RainHemp": Hemp(2048, (166, 148), (.053, .128, .134), 3152, .86),
    "RainLining": Hemp(2048, (192, 174), (.187, .203, .177), 5613, .66),
    "RainPatch": Hemp(1024, (128, 118), (.084, .131, .144), 7910, .75),
}


def swatch(cut, u, v):
    """Resolve plain weave, slubs, rubbed ridges and capillary darkening on one repeat."""
    warp_count, pick_count = cut.threads
    if min(cut.threads) <= 0 or warp_count % 2 or pick_count % 2:
        raise ValueError("The over-under pattern needs an even number of threads along each axis")
    rng = np.random.default_rng(cut.seed)

    def noise(a, b):
        return field(rng, u, v, a, b).astype(np.float32)

    tension = noise(7, 9)
    grain = noise(33, 46)
    # Twist varies along a strand. Smooth decay towards the spaces between
    # strands keeps both the colour and normal continuous across a repeat.
    stem = noise(warp_count, 18)
    shuttle = noise(19, pick_count)
    a = math.pi * (u * warp_count + .27 * tension + .092 * grain + .065 * stem)
    b = math.pi * (v * pick_count + .36 * noise(12, 9) + .14 * grain + .061 * shuttle)
    across, along = np.sin(a), np.sin(b)
    warp = np.abs(across) ** (.48 - .23 * stem)
    weft = np.abs(along) ** (.55 - .19 * shuttle)
    raised = across * along
    crown = np.maximum(warp + .43 * raised, weft - .43 * raised) - 1
    nap = noise(523, 492)
    thickness = .5 * ((1 + raised) * stem + (1 - raised) * shuttle)
    yarn = .65 * crown + .32 * thickness + .14 * nap
    # Narrow folds break up into softer bands as they cross the grain.
    compression = noise(14, 4) + .44 * noise(26, 7) + .13 * grain
    crease = np.exp(-((compression - .21) / .148) ** 2) - .66 * np.exp(-(compression / .129) ** 2)
    crease *= smooth(.5 + noise(5, 4))
    worn = smooth((grain + .54 * thickness + .37 * nap + .22 * tension - .31) / .97)
    damp = noise(4, 5) + .46 * noise(13, 16) + .24 * grain + .15 * stem + .073 * nap
    wet = cut.saturation * smooth(.57 + .86 * damp)
    line = np.exp(-((damp + .237) / .136) ** 2) * smooth(.56 + tension)
    # Capillary tracks run along some of the warp threads. A broken
    # strand also raises a paler ridge in its wake on the worn cloth.
    channel = noise(18, 3) + .34 * noise(51, 6) + .113 * grain
    run = smooth(2.76 * (channel - .24)) * smooth(.53 + .92 * damp)
    slub = smooth(5. * (noise(91, 15) - .53)) * smooth(thickness + .24 * grain + .31)
    trail = smooth(3.1 * (noise(24, 7) + .16 * stem - .369)) * smooth(channel - .12)
    stain = np.exp(-((damp + .294) / .173)**2) * smooth(.21 + .88 * noise(6, 3))
    # Keep absorption, height and the width of the reflection coupled.
    value = (1 + .427 * yarn + .113 * grain + .132 * crease + .074 * tension - .117 * line) * (1 - .453 * wet)
    value *= 1. - .205 * run - .131 * trail
    dye = np.asarray(cut.dye, np.float32)
    fray = .91 * worn + .83 * slub
    colour = value[..., None] * dye + fray[..., None] * np.array([.037, .041, .033], np.float32)
    colour += (line + 1.77 * stain)[..., None] * np.array([.013, .005, .001], np.float32)
    relief = .68 * yarn + .265 * crease + .078 * worn + .15 * slub - .117 * wet - .166 * run
    roughness = .812 - .343 * wet - .099 * run - .088 * crown + .043 * nap + .076 * fray + .033 * line
    return colour, relief, np.clip(roughness, .31, .96)


def fabric(cut):
    u, v = centre_grid(cut.size, cut.size)
    return swatch(cut, u.astype(np.float32), (1 - v).astype(np.float32))
