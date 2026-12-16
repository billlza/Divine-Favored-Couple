"""The heroine's silverwork, her hair ornaments, earrings and props, as Blender objects. Import only inside Blender.

Their shapes and places come from ``lib/jewellery.py`` and ``lib/props.py``. Here every finish gets its material:
polished silver, cyan beads between glass and jade, cyan silk, polished steel, black lacquer and grey silk.
"""
import math

from . import jewellery, strands
from . import scene as stage
from .paths import require
from .shading import Graph
from .silverwork import SMOOTH, Finish, Threads


def silver_material():
    """Polished silver: a bright, slightly cool metal with a soft highlight."""
    g = Graph("Silver")
    shader = g.principled(Base_Color=(0.90, 0.90, 0.92, 1.0), Metallic=1.0, Roughness=0.16)
    return g.surface(shader.outputs[0])


def bead_material(scale):
    """A turquoise body that lets a little light in under a clear, glassy coat."""
    g = Graph("CyanBead")
    shader = g.principled(Base_Color=(0.02, 0.36, 0.40, 1.0), Roughness=0.25, Subsurface_Weight=0.4,
                          Subsurface_Radius=(0.2, 0.9, 1.0), Subsurface_Scale=0.0015 * scale, Coat_Weight=1.0, Coat_Roughness=0.03)
    return g.surface(shader.outputs[0])


def silk_material():
    """Cyan silk floss: a soft sheen along the threads."""
    g = Graph("CyanSilk")
    shader = g.principled(Base_Color=(0.01, 0.27, 0.31, 1.0), Roughness=0.35, Sheen_Weight=1.0, Sheen_Roughness=0.30,
                          Sheen_Tint=(0.6, 1.0, 1.0, 1.0))
    return g.surface(shader.outputs[0])


def steel_material():
    """Polished steel for a blade: greyer and less bright than the silver of its fittings, as the references draw it."""
    g = Graph("Steel")
    shader = g.principled(Base_Color=(0.60, 0.61, 0.63, 1.0), Metallic=1.0, Roughness=0.20)
    return g.surface(shader.outputs[0])


def lacquer_material():
    """Black lacquer: a nearly black ground under a clear, glossy coat, as the flute and the scabbard shine in the
    references. The ground has no shine of its own, which would spread the lights over it as a grey sheen: only the
    coat reflects."""
    g = Graph("BlackLacquer")
    shader = g.principled(Base_Color=(0.010, 0.010, 0.012, 1.0), Roughness=0.35, Specular_IOR_Level=0.0, Coat_Weight=1.0,
                          Coat_Roughness=0.08)
    return g.surface(shader.outputs[0])


def grey_silk_material():
    """Grey silk floss, pale as the pendant's tassel in the references, with the cyan silk's sheen."""
    g = Graph("GreySilk")
    shader = g.principled(Base_Color=(0.42, 0.43, 0.44, 1.0), Roughness=0.35, Sheen_Weight=1.0, Sheen_Roughness=0.30,
                          Sheen_Tint=(1.0, 1.0, 1.0, 1.0))
    return g.surface(shader.outputs[0])


def materials(finishes, scale):
    """A material for each of ``finishes``, made in the order given, for pieces ``scale`` times life size."""
    makers = {Finish.SILVER: silver_material, Finish.BEAD: lambda: bead_material(scale), Finish.SILK: silk_material,
              Finish.STEEL: steel_material, Finish.LACQUER: lacquer_material, Finish.GREY_SILK: grey_silk_material}
    return {finish: makers[finish]() for finish in finishes}


def objects(made, destination, worn):
    """An object in ``destination`` for every piece of ``made`` ({name: Piece}), under the piece's name and wearing the
    material ``worn`` gives its finish. Returns ``{name: (object, None)}``."""
    result = {}
    for name, piece in made.items():
        require(piece.finish in worn, f"{name} is made of {piece.finish.value}, for which no material was made")
        material = worn[piece.finish]
        if isinstance(piece.shape, Threads):
            obj = strands.curves_object(name, piece.shape.positions, piece.shape.radii, destination, material)
        else:
            obj = stage.mesh_object(name, piece.shape.points, piece.shape.loops, piece.shape.starts, destination)
            if piece.crease < SMOOTH:
                obj.data.set_sharp_from_angle(angle=math.radians(piece.crease))
            stage.assign(obj, material)
        result[name] = (obj, None)
    return result


def build(bun, lobes, destination, scale):
    """Create every ornament. Returns ``{name: (object, None)}``.

    ``bun`` is the top knot (a ``groom.Knot``), ``lobes`` the lowest point of each earlobe (``jewellery.lobes``) and
    ``scale`` the head's size relative to life size. The shapes are all made, and checked, before anything is added
    to the scene.
    """
    made = jewellery.pieces(bun, lobes, scale)
    # A material for each finish the ornaments use, made in the order the finishes first appear.
    return objects(made, destination, materials(dict.fromkeys(piece.finish for piece in made.values()), scale))
