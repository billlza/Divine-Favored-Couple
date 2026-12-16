"""What the hair rests on when the heroine is dressed: the head's fields over her outfit (``lib/garments.py``), as
``bust.fields`` gives them over the stand-in torso of the head's renders; and the groom laid over the garments
(``groom_laid_over``, by ``lib/laying.py``). Import only inside Blender.

``groom.HeadField.dressed`` reads anything with ``radius`` and ``floor``, as an ``outline.Outline`` has. This is not in
lib/dress.py, which ``s60_outfit`` runs: the outfit would then be made from the hair's modules, and go out of date with
every change to the hair.
"""
from dataclasses import replace

from . import bust, groom, laying


def fields(model, points, scale, ears, eyes, outfit):
    """The fields of the head whose vertices ``points`` holds, ``scale`` times life size (``Subject.sizes["head"]``),
    its ears' weights ``ears`` and its eyes ``eyes`` as for ``bust.fields``, dressed in ``outfit`` (``garments.Outfit``),
    which lies in the head's frame as the head does: ``body`` with the body's outline under the neck, which the garments
    were made on, and ``cloth`` with that of the body, the garments and the sleeves together, which the hair rests on.
    Both are measured again about the head's own axis."""
    head = groom.HeadField(model, points, scale, ears, eyes)
    return bust.Fields(head=head, body=head.dressed(outfit.body.about(head.axis_y), 0.0),
                       cloth=head.dressed(outfit.cloth.about(head.axis_y), 0.0))


def groom_laid_over(groomed, cloth, jaw, scale):
    """``groomed`` (``groom.Groom``) with every strand set's points laid over ``cloth`` (``laying.Cloth``) below ``jaw``,
    the head ``scale`` times life size (``laying.strands``), and what laying each set did (``laying.Laid``), by name."""
    strands, laid = {}, {}
    for name, (positions, radii) in groomed.strands.items():
        positions, _, laid[name] = laying.strands(positions, cloth, jaw, scale)
        strands[name] = (positions, radii)
    return replace(groomed, strands=strands), laid
