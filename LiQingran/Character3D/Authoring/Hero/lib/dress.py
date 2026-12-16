"""The outfit (``lib/garments.py``) in Blender: its pieces as objects. Import only inside Blender.

``s60_outfit`` makes the sleeves and what they hang against into objects for the cloth, and ``s61_outfit_review`` makes
every piece to render it. What the hair rests on is in lib/clothed.py, which brings in the hair's modules: were it here,
the outfit would be made from them, and go out of date with every change to the hair.
"""
import numpy as np

from . import scene
from .garments import MATERIALS
from .paths import require


def piece_object(piece, destination, materials=None):
    """An object of the garment ``piece`` (``garments.Piece``) in the collection ``destination``, its UVs in metres as
    the map "UVMap". With ``materials``, one for each of ``garments.MATERIALS`` in that order, each face takes the one
    its piece names; the slots are the same on every piece, so that a material's slot is its place in that list."""
    made = scene.mesh_object(piece.name, piece.points, piece.corners, piece.starts[:-1], destination, uv=piece.uv)
    if materials is not None:
        require(len(materials) == len(MATERIALS), f"A piece takes a material for each of {MATERIALS}")
        for material in materials:
            made.data.materials.append(material)
        made.data.polygons.foreach_set("material_index", piece.material.astype(np.int32))
    return made
