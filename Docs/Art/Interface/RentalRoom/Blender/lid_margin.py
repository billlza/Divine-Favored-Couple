"""Model the rounded upper and lower lid rims and the medial tear tissue on the rig."""

import bpy
import numpy as np

from illustration_strands import surface


def ordered_rims(points, ids, right, parameter):
    curves = []
    for vertices in ids:
        path = points[vertices]
        uv = path @ right
        order = np.argsort(uv)
        uv, path = uv[order], path[order]
        along = (uv - uv[0]) / (uv[-1] - uv[0])
        curves.append(np.stack([np.interp(parameter, along, c) for c in path.T], axis=1))
    return curves


class LidMargins:
    # Exclude the single coincident rim vertex at the canthi.
    along = np.linspace(0.012, 0.988, 49)
    across = np.array([0.0, 0.27, 0.69, 1.0])

    def __init__(self, head, seats):
        self.seats = seats
        self.rims = [
            [np.array(head[f"portrait_{side}_{key}"]) for key in ("upper", "lower")] for side in (0, 1)
        ]

    def coordinates(self, block):
        points = np.array([v.co[:] for v in block.data])
        groups = []
        for side, (seat, ids) in enumerate(zip(self.seats, self.rims)):
            upper, lower = ordered_rims(points, ids, seat.frame[0], self.along)
            # The medial end meets the nose. Its fleshy corner occludes the wedge
            # of exposed sclera at an oblique angle as well as in the fitted view.
            medial = self.along if side == 0 else 1 - self.along
            arch = np.sin(np.pi * self.along)
            inner = np.exp(-(((1 - medial) / 0.18) ** 2))
            for start, other, fraction in ((upper, lower, 0.068), (lower, upper, 0.032)):
                width = fraction * arch**0.55 + 0.25 * inner
                section = []
                for fraction_across in self.across:
                    row = start + (other - start) * (fraction_across * width[:, None])
                    relief = (0.00024 * np.sin(np.pi * fraction_across) - 0.00020 * fraction_across) * arch
                    row = row + relief[:, None] * seat.frame[2]
                    section.append(seat.wrap_lid(row, 0.00024))
                groups.append(np.stack(section, axis=1).reshape(-1, 3))
        return np.vstack(groups)

    def topology(self):
        faces, slots = [], []
        per_rim = len(self.along) * len(self.across)
        for rim in range(4):
            lower = rim % 2
            for i, t in enumerate(self.along[:-1]):
                medial = t if rim < 2 else 1 - t
                for j in range(len(self.across) - 1):
                    a = rim * per_rim + i * len(self.across) + j
                    face = (a, a + 1, a + 1 + len(self.across), a + len(self.across))
                    faces.append(face[::-1] if lower else face)
                    slots.append(2 if medial > 0.84 else lower)
        return faces, slots


def build(head, seats):
    model = LidMargins(head, seats)
    keys = head.data.shape_keys.key_blocks
    rest = model.coordinates(keys["Basis"])
    faces, slots = model.topology()
    mesh = bpy.data.meshes.new("Palpebral margins")
    mesh.from_pydata(rest, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(mesh.name, mesh)
    head.users_collection[0].objects.link(obj)
    obj.parent = head.parent
    obj["group"] = "face"
    for name, color, rough in [
        ("Upper lid margin", (0.181, 0.085, 0.064), 0.53),
        ("Lower lid margin", (0.46, 0.253, 0.207), 0.39),
        ("Medial conjunctiva", (0.42, 0.191, 0.165), 0.36),
    ]:
        mesh.materials.append(surface(name, color, rough, "skin"))
    mesh.polygons.foreach_set("material_index", slots)
    mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
    bind = obj.vertex_groups.new(name="head")
    bind.add(list(range(len(rest))), 1.0, "REPLACE")
    obj.modifiers.new("Head binding", "ARMATURE").object = head.parent
    obj.shape_key_add(name="Basis")
    blink = obj.shape_key_add(name="Blink")
    blink.data.foreach_set("co", model.coordinates(keys["Blink"]).astype("f").ravel())
