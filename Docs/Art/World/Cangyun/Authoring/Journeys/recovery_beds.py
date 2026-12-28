"""Fitted bolsters, carved feet, crossed collars and quilts following the
volume of the ribcage, arms and knees. Each rise has its own phase.
"""

from math import cos, exp, sin, tau

from mathutils import Vector

from bedside import COUNT, patient_visits, window
from felines import rigid
from garment import smooth
from geometry import Model
from medicine_chests import Z
from movement import FPS, joint
from reclining import HEAD, portrait

BORDERS = ("deepBand", "seaThread", "plumBorder", "indigo")


def frame(m, y, band):
    x = HEAD + 0.837
    for s in (-1, 1):
        d = y + s * 0.441
        for sign in (-1, 1):
            a = x + 0.943 * sign
            m.lathe(
                "elm",
                (a, d, Z),
                [
                    (0.061, 0),
                    (0.067, 0.031),
                    (0.047, 0.077),
                    (0.039, 0.123),
                    (0.051, 0.141),
                    (0.044, 0.373),
                    (0.073, 0.453),
                    (0.067, 0.537),
                ],
                sides=17,
            )
            for z in (0.073, 0.143, 0.407):
                m.hoop("bronze", (a, d, Z + z), 0.051, 0.0063, sides=19)
            if s < 0:
                m.box("ebony", (a, y, Z + 0.451), (0.093, 0.93, 0.117))
        m.box("walnut", (x, d, Z + 0.481), (2.101, 0.083, 0.143))
        for z in (0.439, 0.513):
            m.box("elm", (x, d + 0.043 * s, Z + z), (1.959, 0.009, 0.011))
        for k in range(11):
            a = x + 0.163 * (k - 5)
            m.rim("brassThread", (a, d + 0.047 * s, Z + 0.477), 0.024, 0.0031, vertical=True, sides=17)
            m.cushion("bronze", (a, d + 0.047 * s, Z + 0.477), (0.011, 0.009, 0.011), loops=6, sides=9)
    m.box("cedar", (x, y, Z + 0.527), (2.131, 0.983, 0.077))
    m.box("linen", (x, y, Z + 0.607), (2.097, 0.934, 0.091))
    m.box("moonFlax", (x, y, Z + 0.66), (2.093, 0.921, 0.041))
    for s in (-1, 1):
        m.box(band, (x, y + s * 0.413, Z + 0.672), (2.093, 0.06, 0.019))
        m.box("brassThread", (x, y + s * 0.397, Z + 0.681), (2.091, 0.003, 0.002))
    m.cushion("linen", (HEAD - 0.021, y, Z + 0.743), (0.211, 0.317, 0.103), loops=22, sides=39)
    for s in (-1, 1):
        d = y + s * 0.22
        m.pole(
            band, (HEAD - 0.029, d - 0.033, Z + 0.773), (HEAD - 0.029, d + 0.033, Z + 0.773), 0.103, sides=27
        )
        m.rim("gold", (HEAD - 0.029, d + 0.034 * s, Z + 0.773), 0.081, 0.0023, sides=33, vertical=True)
        m.pole(
            "brassThread",
            (HEAD - 0.029, d + 0.033 * s, Z + 0.773),
            (HEAD - 0.029, d + 0.036 * s, Z + 0.773),
            0.023,
            sides=17,
        )


def quilt(m, bed, key):
    """Long channels with transverse puckers at the knees and a deep turnback."""

    def surface(t, w):
        a = abs(w)
        y = 0.501 * sin(1.51 * w)
        x = (
            0.181
            + 1.601 * t
            + 0.09 * (1 - a) * smooth(0.213, 0, t)
            + 0.017 * sin(7 * w + bed) * smooth(0.53, 0.91, t)
        )
        centre = exp(-((y / 0.226) ** 4))
        torso = 0.197 + 0.067 * exp(-(((x - 0.33) / 0.297) ** 2))
        knees = exp(-(((x - 1.117) / 0.21) ** 2))
        legs = exp(-(((abs(y) - 0.103) / 0.083) ** 2))
        high = 0.071 + (0.077 + 0.031 * bed) * knees + 0.071 * legs
        swell = centre * (torso + (high - torso) * smooth(0.37, 0.871, x))
        swell += 0.093 * exp(-(((abs(y) - 0.247) / 0.091) ** 2)) * smooth(1.0, 0.61, x)
        ankle = 0.137 * legs * exp(-(((x - 1.483) / 0.147) ** 2))
        sag = 0.331 * smooth(0.731, 1, a) + 0.041 * smooth(0.911, 1, t)
        crease = 0.0091 * cos(47 * w + 1.37 * sin(13 * t) + bed) + 0.005 * sin(91 * y + 7 * x + cos(11 * x))
        crease += 0.011 * cos(22 * x + 3 * w) * smooth(0.41, 0.79, a)
        fold = 0.031 * exp(-(((t - 0.073) / 0.043) ** 2))
        return (x, y, 0.697 + swell + crease + ankle + fold - sag)

    last = None
    for k in range(69):
        t = k / 68
        layer = [m.point(surface(t, (j - 36) / 36)) for j in range(73)]
        if last:
            tint = key if k in (1, 5, 6, 65, 66) else "linen" if k <= 6 else "moonFlax"
            m.band(tint, layer, last, smooth=True)
        last = layer
    for t in (0.0, 4 / 68, 6 / 68, 65 / 68, 1.0):
        seam = [surface(t, (j - 36) / 36) for j in range(73)]
        m.cable("brassThread" if 0 < t < 1 else key, seam, 0.0023 if 0 < t < 1 else 0.0063, sides=7)
    for s in (-1, 1):
        for k in (31, 35, 36):
            m.cable(key, [surface(j / 68, s * k / 36) for j in range(69)], 0.0031, sides=7)


def sleeper(bed):
    visits = patient_visits(bed)
    y = visits[0].y
    label = f"Bed {bed + 1}"
    accent = BORDERS[bed]
    m = Model(label + " | frame")
    frame(m, y, accent)
    m.build()
    portrait(bed)
    keys = []
    for i in range(COUNT):
        breath = 0.0033 * sin(tau * i / (FPS * (3.37 + 0.33 * bed)) + 2.37 * bed)
        swallow = sum(window(i, v.tick + 2, v.tick + 6, v.tick + 7, v.tick + 13) for v in visits)
        keys.append((i / FPS, (0, 0, breath + 0.0043 * swallow), (0, -0.002 * swallow, 0)))
    origin = Vector((HEAD, y, Z))
    rise = joint(label + " | breath", origin, keys)
    m = Model(label + " | cover")
    m.cushion("skin", (0.134, 0, 0.841), (0.119, 0.061, 0.061), loops=17, sides=27)
    m.cushion("linen", (0.283, 0, 0.801), (0.211, 0.239, 0.131), loops=17, sides=35)
    for s in (-1, 1):
        m.cushion("linen", (0.343, s * 0.217, 0.776), (0.187, 0.083, 0.093), loops=15, sides=27)
        samples = [
            (0.117 + 0.223 * t, s * (0.067 - 0.141 * t), 0.863 + 0.071 * sin(t * 2.317) + 0.009 * s)
            for t in (j / 29 for j in range(30))
        ]
        m.cable("iceSilk", samples, 0.023, sides=13)
        m.cable(accent, [(x, y, z + 0.022) for x, y, z in samples], 0.0037, sides=8)
    quilt(m, bed, accent)
    rigid(m, origin, 0, 1, rise)
