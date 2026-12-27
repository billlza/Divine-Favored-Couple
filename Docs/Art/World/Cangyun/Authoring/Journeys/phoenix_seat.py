"""An upholstered seat under a carved sun wheel. The forward edge
of the cushion carries the folded skirt as the pelvis turns forward.
"""

from math import cos, sin, tau

from geometry import Model
from phoenix_exit import FLOOR as Z0
from phoenix_exit import X as X0
from phoenix_exit import Y as Y0


def chair():
    m = Model("Phoenix | high seat")

    def at(x, y, z):
        return (X0 + x, Y0 + y, Z0 + z)

    m.box("ebony", at(0, 0.693, 0.346), (0.894, 0.478, 0.096))
    m.box("gold", at(0, 0.693, 0.374), (0.901, 0.482, 0.011))
    m.box("mulberry", at(0, 0.642, 0.41896), (0.83, 0.494, 0.067))
    for s in (-1, 1):
        for y in (0.526, 0.878):
            x = s * 0.393
            m.pole(
                "lacquer", at(x * 1.13, y, 0), at(x, y, 0.497), 0.041, 0.031, sides=16
            )
            m.hoop("bronze", at(x * 1.11, y, 0.057), 0.04, 0.007, sides=18)
        m.pole(
            "elm",
            at(s * 0.421, 0.897, 0.377),
            at(s * 0.381, 0.967, 1.446),
            0.039,
            0.026,
            sides=19,
        )
        m.cable(
            "gold",
            [
                at(s * (0.41 - 0.091 * sin(i * 0.233)), 0.834, 0.483 + i * 0.043)
                for i in range(21)
            ],
            0.009,
            sides=9,
        )
    m.box("ebony", at(0, 0.923, 0.929), (0.777, 0.067, 0.964))
    m.box("lacquer", at(0, 0.879, 0.921), (0.697, 0.034, 0.879))
    for r in (0.281, 0.311):
        m.rim("gold", at(0, 0.852, 1.043), r, 0.007, sides=57)
    for i in range(19):
        a = tau * i / 19
        edge = []
        for k in range(16):
            r = 0.084 + 0.173 * sin(tau * k / 30)
            turn = a + 0.112 * sin(tau * k / 15)
            edge.append(at(r * cos(turn), 0.854, 1.043 + r * sin(turn)))
        m.cable("brassThread", edge, 0.0061, sides=6)
    m.cushion("jade", at(0, 0.853, 1.043), (0.083, 0.024, 0.083), loops=13, sides=28)
    m.build()
