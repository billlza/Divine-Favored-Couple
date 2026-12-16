"""The head as look development shows it: its skin, eyes, brows and lashes (``build``), the groom grown on the cloth it
wears (``grow``) and the strands and ornaments that groom is given (``dress``). The stages that show the head build it
here (``stages/s30_lookdev.py``, ``stages/s62_hair_review.py``), so that none of them reads another as a module. Import
only inside Blender.
"""
import numpy as np

from . import bust, groom, head, ict, jewellery, ornaments, skinatlas, strands


def build(sitter, points, globes, destination, hair=True, bare=False):
    """Head objects with skin and eyes. ``points`` and ``globes`` are ``sitter``'s posed vertices and eyes, in metres.

    The head is the one every stage builds (``lib/head.py``): its skin, smoothed for the render, and what is shown with
    it. ``bare`` leaves out brows, lashes, hair, ornaments and the stand-in collar; ``hair`` alone leaves out the groom
    and the ornaments, whose pin passes through the hair's top knot.
    """
    model, sizes = sitter.base.model, sitter.sizes
    parts = head.build(model, points, destination, parts={"Skin": ict.PARTS["Skin"]})
    skin_object, used = parts["Skin"]
    # Every face of the head's own skin is the head's.
    worn = head.dress(skin_object, used, np.zeros(len(skin_object.data.polygons), dtype=bool), sitter, points)
    head.smooth(skin_object)
    parts.update(head.features(sitter, points, globes, destination, worn[skinatlas.MOUTH], bare))
    if bare:
        return parts
    # The bust wears a stand-in collar, and the hair rests on its cloth rather than hanging past a cut-off neck.
    fields = bust.fields(model, points, sizes["head"], sitter.base.ears, globes)
    parts.update(bust.build(fields.body, destination))
    if hair:
        parts.update(dress(grow(sitter, points, globes, fields.cloth), sitter, points, destination))
    return parts


def grow(sitter, points, globes, field):
    """The groom the stage grows on ``sitter``'s posed vertices ``points`` and eyes ``globes``, lying on ``field``; what
    moving its strands off the head and the eyes came to is printed."""
    eye_level = 0.5 * (globes["L"].centre[2] + globes["R"].centre[2])
    groomed = groom.build(sitter.base.model, points, sitter.sizes["head"], sitter.base.region("scalp"), field, eye_level, groom.Style())
    for name, moved in groomed.off_head.items():
        print(f"HAIR {name}: {moved.points} points moved back out of the head, by up to {1000.0 * moved.furthest:.2f} mm")
    for name, moved in groomed.off_eyes.items():
        print(f"HAIR {name}: {moved.points} points moved off the eyes, by up to {1000.0 * moved.furthest:.3f} mm")
    return groomed


def dress(groomed, sitter, points, destination):
    """The strands of ``groomed`` as hair curves, and the ornaments its knot and ``sitter``'s ear lobes, on the posed
    vertices ``points``, hold. Returns ``{name: (object, None)}``."""
    # Black hair that lights up dark brown, as in both paintings.
    fibre = strands.hair_material("Hair", melanin=0.93, redness=0.06, roughness=0.28, radial_roughness=0.45, variation=0.05)
    parts = {f"Hair_{name}": (strands.curves_object(f"Hair_{name}", positions, radii, destination, fibre), None)
             for name, (positions, radii) in groomed.strands.items()}
    # The silver pin and crown through the knot the hair is wound into, and an earring from each lobe, as in both paintings.
    parts.update(ornaments.build(groomed.knot, jewellery.lobes(points, sitter.base.ears), destination, sitter.sizes["head"]))
    return parts
