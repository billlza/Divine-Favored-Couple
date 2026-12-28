"""Road and recessed parking bays below the highwalk.
The chapter pauses while walking out of the shop. Street vehicles here
are parked with their tyres on the pavement, independent of its clock.
"""

from random import Random

from garden import blades, tree
from geometry import Model, light
from motorcars import AXLES, DECK, SEATS, axle, shell

PAVING = 2.4865
KERB = PAVING + 0.137


def loading(m, x, d):
    for k in (-1, 1):
        y = d + 2.97 * k
        m.box("porcelain", (x, y, PAVING + 0.002), (2.181, 0.063, 0.006))
        m.box("porcelain", (x + k * 1.081, d, PAVING + 0.002), (0.073, 5.831, 0.006))
        m.box("concrete", (x, d + k * 2.67, PAVING + 0.073), (1.611, 0.207, 0.146))
        for j in (-1, 1):
            m.box("bronze", (x + j * 0.43, d + k * 2.67, PAVING + 0.147), (0.23, 0.214, 0.007))


def planted(m, x, d, rng):
    m.box("concrete", (x, d, KERB + 0.211), (1.447, 4.17, 0.42))
    m.box("earth", (x, d, KERB + 0.414), (1.341, 3.941, 0.091))
    tree(m, (x, d, KERB + 0.413), rng.uniform(2.711, 4.137), rng, full=True, fine=False)
    for i in range(14):
        v = d + rng.uniform(-1.87, 1.87)
        blades(m, (x + rng.uniform(-0.54, 0.54), v, KERB + 0.43), rng.uniform(0.17, 0.53), rng, stems=9)


def underpass():
    rng = Random("Under the bridge")
    m = Model("City | lower street")
    cars = Model("City | bays")
    for s in (-1, 1):
        for k in range(23):
            y = 14.97 + 3.137 * k
            m.box("concrete", (s * 11.977, y, PAVING + 0.047), (4.971, 3.121, 0.18))
            m.box("stoneSteps", (s * 9.547, y, KERB - 0.031), (0.261, 3.137, 0.111))
            m.box("concrete", (s * 4.97, y, PAVING + 0.059), (1.731, 3.117, 0.153))
            m.box("porcelain", (s * 6.119, y, PAVING + 0.0017), (0.083, 1.811, 0.005))
            m.box("vinyl", (s * 9.111, y, PAVING + 0.0017), (0.097, 3.137, 0.0063))
            if k % 3 == 1:
                planted(m, 10.54 * s, y, rng)
            if k % 4 == 2:
                post = 9.717 * s
                m.pole("iron", (post, y, KERB), (post, y, KERB + 4.133), 0.061, sides=11)
                tip = 7.61 * s
                m.pole("iron", (post, y, KERB + 3.591), (tip, y, KERB + 4.73), 0.049, sides=8)
                m.box("vinyl", (tip, y, KERB + 4.697), (0.84, 0.391, 0.133))
                m.box("lamp", (tip, y, KERB + 4.61), (0.751, 0.338, 0.091))
                light("Underpass | arc light", (tip, y, KERB + 4.39), 12.41, color=(1.0, 0.536, 0.273))
                m.box("ink", (post, y + 0.77, KERB + 0.011), (0.221, 0.913, 0.037))
                for j in range(9):
                    m.box("silver", (post, y + 0.39 + 0.093 * j, KERB + 0.037), (0.219, 0.019, 0.031))
        for j in range(5):
            x = s * 7.771
            d = 22.111 + j * 11.917 + 1.9 * s
            loading(m, x, d)
            if j == (1 if s > 0 else 3):
                continue
            sign = s if j % 3 else -s
            shell(cars, x, d, sign, SEATS[(j + s) % 4], j % 3 == 1)
            for offset in AXLES:
                axle(cars, x, d + offset * sign)
        for j in range(7):
            m.box("porcelain", (s * (6.127 + 0.457 * j), 39.986, PAVING + 0.0017), (0.24, 1.811, 0.005))
        for j in range(7):
            d = 20.17 + j * 8.313
            x = s * 2.817
            m.box("brick", (x, d, PAVING + 0.31), (2.16, 6.71, 0.623))
            m.box("earth", (x, d, PAVING + 0.607), (1.997, 6.513, 0.111))
            for i in range(17):
                v = d + rng.uniform(-3.11, 3.11)
                blades(
                    m, (x + rng.uniform(-0.91, 0.91), v, PAVING + 0.617), rng.uniform(0.347, 1.391), rng, stems=11
                )
            m.box("lamp", (x + s * 1.09, d, PAVING + 0.371), (0.071, 1.613, 0.187))
    m.build()
    cars.build().location.z = PAVING - DECK
