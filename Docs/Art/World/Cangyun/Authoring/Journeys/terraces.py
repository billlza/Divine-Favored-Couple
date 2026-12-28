"""Shared edge between an accessible floor and a protected courtyard island."""


def dais(m, bounds, floor, height, *, key="stoneWalk", curb="stoneSteps", fillet="old"):
    x = (bounds.right + bounds.left) * 0.5
    y = (bounds.near + bounds.far) * 0.5
    width = bounds.right - bounds.left
    length = bounds.far - bounds.near
    if not height > floor + 0.06:
        raise ValueError("Plinth has no room for a dressed lip")
    m.box(curb, (x, y, (floor + height) * 0.5 - 0.051), (width, length, height - floor + 0.033))
    m.box(fillet, (x, y, height - 0.041), (width - 0.031, length - 0.031, 0.017))
    m.box(key, (x, y, height - 0.017), (width - 0.017, length - 0.017, 0.034))
    return x, y
