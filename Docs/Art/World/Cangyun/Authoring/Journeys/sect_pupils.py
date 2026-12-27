"""Three returning disciples. Preserve the same fittings and damage to
the cloth in the cells and on the cliff. Their names aren't established
by these passages, so identify them by costume and order only.
"""

from dataclasses import dataclass
from math import sin, cos, exp
from random import Random
import numpy as np
from mathutils import Vector
from company import attendant
from geometry import OVERLAY
from garment import smooth
from movement import FPS, joint
from sleepers import fallen
from travellers import footfalls

ZERO = (0, 0, 0)


@dataclass(frozen=True)
class Robe:
    seed: str
    dye: str
    binding: str
    belt: str
    bruise: float

    def dress(self, layers):
        """Apply the same marks in the unbent garment's coordinates.
        Wear is concentrated at the knees, hems and edges of the sleeves.
        """
        for obj in layers:
            mesh = obj.data
            paint = mesh.color_attributes.get(OVERLAY)
            if obj.name.endswith(" | visage"):
                if not paint or paint.domain != "POINT":
                    raise ValueError("No fitted face colours")
                for v, tint in zip(mesh.vertices, paint.data, strict=True):
                    x, y, z = v.co
                    if y > -0.063 or z < 1.45 or z > 1.638:
                        continue
                    stain = exp(-(((x - self.bruise) / 0.016) ** 2) - ((z - 1.529) / 0.013) ** 2)
                    cheek = tint.color
                    tint.color = (
                        cheek[0] * (0.93 - 0.071 * stain),
                        cheek[1] * (0.91 - 0.311 * stain),
                        cheek[2] * (0.942 - 0.144 * stain),
                        cheek[3],
                    )
                continue
            woven = {self.dye, self.binding, self.belt}
            ids = {i for f in mesh.polygons if mesh.materials[f.material_index].name in woven for i in f.vertices}
            if not ids:
                continue
            if not paint:
                paint = mesh.color_attributes.new(name=OVERLAY, domain="POINT", type="FLOAT_COLOR")
                # Blender creates fully covered points. Unpainted skin,
                # garment lining and belt must retain the material below.
                paint.data.foreach_set("color", np.zeros(len(paint.data) * 4, dtype=np.float32))
            for i in ids:
                vertex = mesh.vertices[i]
                x, y, z = vertex.co
                ripple = sin(61 * x + 32 * z - 13 * y) * sin(17 * x - 31 * y + 27 * z)
                foot = smooth(0.449, 0.12, z)
                sleeve = smooth(0.217, 0.297, abs(x)) * smooth(1.23, 1.016, z)
                stain = 0.41 * exp(-(((z - 0.592) / 0.151) ** 2) - ((x + 0.136) / 0.063) ** 2)
                dust = (0.46 * foot + 0.56 * sleeve + stain) * (0.74 + 0.26 * ripple)
                if dust > 0.01:
                    paint.data[i].color = (0.226, 0.173, 0.092, min(0.69, dust))
                if z < 0.145:
                    vertex.co.z += 0.024 * ripple + 0.013 * sin(37 * y - 17 * x)
            mesh.update()


PUPILS = (
    Robe("River0", "riverFlax", "deepBand", "teal", -0.041),
    Robe("Snow3", "iceSilk", "mulberry", "indigo", 0.038),
    Robe("Blue4", "sectSilk", "silkHem", "deepBand", -0.033),
)


def label(index):
    return "Wounded | " + PUPILS[index].seed


def unsteady(index, base, mark, end):
    """A short, irregular walk. Heavier steps are answered by a delayed
    dip at the waist. Both soles are independent of the upper garment.
    """
    design = PUPILS[index]
    name = label(index)
    base = Vector(base)
    # Align support changes to exact frame boundaries. Otherwise two
    # different feet can be interpolating their swing during one step.
    begin = (69 + 10 * index) / FPS
    strides_count = 10
    finish = begin + (strides_count + 1) * (10 + index) / FPS
    # Short, even supports keep the planted shin behind the robe. Gather
    # the ankle edge before walking, leaving the same wear and binding.
    hip, strides, yaw = footfalls(name, base, mark, begin, finish, strides_count, lift=0.039, heave=0.009)
    root = joint(name + " | crossing", base, hip)
    shoes = {s: joint(f"{name} | plant {s:+}", base, keys) for s, keys in strides.items()}
    torso = []
    gaze = []
    for i in range(1 + round(end * FPS)):
        t = i / FPS
        exert = smooth(begin, begin + 0.741, t) * (1 - smooth(finish - 0.493, finish, t))
        sag = smooth(finish - 0.32, finish + 0.861, t)
        tremor = 0.014 * sin(4.811 * t + 1.63 * index) + 0.037 * exert * sin(8.461 * t - index)
        pitch = 0.19 + 0.037 * index + tremor + 0.094 * sag
        turns = 0.071 * sin(1.37 * t + 0.641 * index)
        torso.append((t, ZERO, (pitch * cos(yaw), pitch * sin(yaw), turns)))
        nod = 0.184 - 0.156 * smooth(8.83, 10.376, t) + 0.043 * sin(2.89 * t - index)
        gaze.append((t, ZERO, (nod * cos(yaw), nod * sin(yaw), -0.074 + 0.179 * index)))
    chest = joint(name + " | sway", base + Vector((0, 0, 0.978)), torso, parent=root)
    head = joint(name + " | bowed", base + Vector((0, -0.009, 1.43)), gaze, parent=chest)
    pieces = attendant(
        name,
        base,
        yaw,
        Random(design.seed),
        height=1.69,
        role="porter",
        coat=design.dye,
        belt=design.belt,
        trim=design.binding,
        feet=shoes,
        waist=chest,
        neck=head,
        hem=root,
        together=False,
        gesture="rest" if index != 1 else None,
    )
    for s in (-1, 1):
        foot = next(o for o in pieces if o.name == f"{name} | boot {s}")
        foot["sole_marks"] = (0.107 * s, -0.052 + 0.046 * s, 0.006, 0.133 * s)
    design.dress(pieces)
    hem = next(o.data for o in pieces if o.name == name + " | hem and shoes")
    for v in hem.vertices:
        x, y, z = v.co
        fullness = smooth(0.811, 0.34, z)
        v.co = (x * (1.0 + 0.121 * fullness), y * (1.0 + 0.541 * fullness), z + 0.093 * smooth(0.47, 0.143, z))
    hem.update()


def recline(index, xyz, yaw, end):
    """The hip and hem rest on the stone. Breath lifts the breast and
    chin a few millimetres. Each chest has a different recovery rhythm.
    """
    outfit = PUPILS[index]
    name = label(index)
    breath = []
    for i in range(1 + round(end * FPS)):
        t = i / FPS
        rate = (1.636, 2.147, 1.431)[index]
        wave = rate * t + index + 0.171 * sin(0.813 * t + index)
        height = (0.007, 0.009, 0.0061)[index] * (0.5 - 0.5 * cos(wave)) ** 1.76
        breath.append((t, ZERO, (height * cos(yaw), height * sin(yaw), 0)))
    seat = Vector(xyz) + Vector((-0.076 * sin(yaw), 0.076 * cos(yaw), 0.021))
    chest = joint(name + " | breath", seat, breath)
    from resting_arm import lay_arms

    pieces = fallen(
        name,
        xyz,
        yaw,
        Random(outfit.seed),
        role="porter",
        coat=outfit.dye,
        trim=outfit.binding,
        belt=outfit.belt,
        waist=chest,
        dress=outfit.dress,
        turn=(0.319, -0.263, 0.191)[index],
        fold=(-0.261, 0.143, 0.284)[index],
        separate_arms=True,
    )
    coat = next(o for o in pieces if o.name == name)
    lay_arms(index, outfit, coat, xyz, yaw, chest)
    return pieces
