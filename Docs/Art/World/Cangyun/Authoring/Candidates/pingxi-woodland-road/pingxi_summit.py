"""The return view down the valley and a wayside shelter on the crest."""

import math

import numpy as np
from architecture import beam, box, rail, ridge_finials, roof
from landscape import Ridge, group, mountains, noise, smooth
from pingxi_layout import ROUTE, STATIONS, road
from pingxi_ridges import ridge


def mountain_backdrop(collection, material):
    """Continue the shoulders of the valley behind the camera when looking back downhill."""
    x, y = np.meshgrid(np.linspace(-550, 550, 177), np.linspace(-503, 226, 136))
    massifs = (
        Ridge((-260, -300), 293, 108, 117, -.33),
        Ridge((73, -353), 274, 110, 123, .41),
        Ridge((298, -119), 194, 229, 148, -.21),
        Ridge((-287, -34), 179, 237, 104, .18),
        Ridge((120, -157), 149, 92, 58, .36),
        Ridge((-74, -123), 144, 63, 53, -.12),
        Ridge((149, 63), 110, 129, 61, .34),
        Ridge((-138, 96), 91, 137, 51, -.22),
    )
    peaks = mountains(x, y, massifs, -5.4, 1023)
    distance = np.maximum(abs(x), -y * .55)
    fields = noise(x, y, 14., 882)
    z = -5.4 + smooth(21, 74, distance) * (peaks + 5.4 + fields)
    ridge(3, x, y, z, fields, 151, collection, material)


def lookout(collection, m):
    """Two paths meet behind the pavilion. All solids fit inside the reserved stone plinth."""
    terrace = ROUTE["terrace"]
    x = (terrace["left"] + terrace["right"]) * .5
    y = (terrace["near"] + terrace["far"]) * .5
    z = float(road(y)[2])
    w = terrace["right"] - terrace["left"]
    d = terrace["far"] - terrace["near"]
    site = group("Pingxi • stone lookout above the lane", collection)
    for i, rise in enumerate((.14, .28, .42)):
        # Leave two centimetres between the dressed edge and a tangential body probe.
        box("Stepped fieldstone plinth", (x, y, z + rise - .092), (w - .04 - .28*i, d - .04 - .28*i, .184),
            site, m["stone"], .017)
    roofline = z + 3.19
    a, b = w / 2 - .56, d / 2 - .56
    for east in (-1, 1):
        u = x + east*a
        for north in (-1, 1):
            v = y + north*b
            for base, h, radius in ((.42, .19, .22), (.61, .062, .18)):
                beam("Dressed column foot", (u, v, z + base), (u, v, z + base + h), radius,
                     site, m["stone"], vertices=16)
            beam("Cedar column", (u, v, z+.67), (u, v, roofline), .14, site, m["wood"], vertices=16)
            for j in range(3):
                length = .44 + j*.31
                span = (length, .24) if j != 1 else (.26, length)
                box("Interlocking support block", (u, v, roofline - .48 + j*.13),
                    (*span, .135), site, m["oldwood"], .012)
            for dx, dy in ((-east*.62, 0), (0, -north*.62)):
                beam("Bracket brace", (u, v, roofline-.93), (u+dx, v+dy, roofline-.11), .072,
                     site, m["wood"], vertices=8)
        box("Cross-tie under purlins", (u, y, roofline-.10), (.19, 2*b+.58, .19), site, m["wood"], .013)
        box("Ridge bearer", (u, y, roofline+.68), (.22, .22, 1.46), site, m["oldwood"], .015)
        for sign in (-1, 1):
            beam("King-post strut", (u, y, roofline+1.16), (u, y+sign*b, roofline),
                 .085, site, m["wood"], vertices=10)
        box("Curved eave support", (x, y + east*b, roofline-.14), (2*a+.92, .21, .24),
            site, m["wood"], .018)
        box("Bench", (u, y, z+.88), (.33, 2*b, .095), site, m["oldwood"], .012)
    box("King beam", (x, y, roofline+1.33), (2*a+.73, .25, .28), site, m["oldwood"], .014)
    roof("Upturned eaves above the fields", (x, y, roofline), (5.48, 4.78), 1.54, .31,
         site, m["tile"], m["oldwood"])
    ridge_finials("Gable finial", (x, y, roofline+1.94), 2.74, site, m["tile"])

    # The parapet precisely follows the outside of the playable ridge.
    end = STATIONS[-1, 0]
    for sign in (-1, 1):
        for lo, hi in ((77., 92.), (109., 132.), (147., end)):
            ds = np.unique(np.r_[np.linspace(lo, hi, math.ceil((hi-lo)/2.3)+1),
                                 [t for t in STATIONS[:, 0] if lo < t < hi]])
            left, right, heights = road(ds)
            edge = left if sign < 0 else right
            rail("Ridge fence", list(zip(edge + sign*.23, ds, heights - .07, strict=True)),
                 site, m["oldwood"], height=.95, thickness=.055)
    left, right, h = road(end)
    rail("Lookout rail", [(u, end+.18, h-.05) for u in np.linspace(left-.23, right+.23, 9)],
         site, m["wood"], height=1.03, thickness=.067)
