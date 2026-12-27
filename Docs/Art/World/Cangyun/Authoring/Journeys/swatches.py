"""Share an identical swatch across articulated meshes without merging any poses."""

import json

SLOTS = 256
PLACEMENTS = 12000


def signature(swatch):
    # Include every sampling parameter, texture, shader, emissive colour
    # and pigment coefficient. A name alone is not material identity.
    return json.dumps(swatch, sort_keys=True, allow_nan=False, separators=(",", ":"))


def palette(materials):
    table = []
    lookup = {}
    slots = []
    for swatch in materials:
        token = signature(swatch)
        if token not in lookup:
            if len(table) == SLOTS:
                raise ValueError("Too many distinct materials")
            lookup[token] = len(table)
            table.append(swatch)
        slots.append(lookup[token])
    if not slots or len(slots) > PLACEMENTS:
        raise ValueError("Invalid number of material assignments")
    return table, slots
