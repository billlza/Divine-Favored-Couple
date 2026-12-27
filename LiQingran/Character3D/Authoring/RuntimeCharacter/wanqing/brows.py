"""Follow the expressive brow ridge with both the painted base and the individual hair roots."""

import numpy as np
from lib import scene, skinning
from lib.paths import require

from . import expression, geometry, sable
from .binding import positions
from .loom import smooth


def dress(collection, binding, palette, surface, strands, radius):
    """Carry the two projected brows and their raised strands together through the frown."""
    require(strands.ndim == 3 and strands.shape[-1] == 3 and radius.shape == strands.shape[:2], "Invalid eyebrow guides")
    roots = strands[:, 0]
    # Relax the lifted inner ends. Both the painted strokes and raised
    # roots follow this same surface query in the frown and idle poses.
    span = np.abs(roots[:, 0])
    arch = np.exp(-((span - .038) / .009) ** 2)
    height = roots[:, 2] - .00124 - .00069 * smooth(.043, .023, span) + .00091 * arch
    fitted = surface.from_front(roots[:, 0], height)
    guides = strands + (fitted - roots)[:, None]
    ridges, (hairs, widths), fields = sable.bake(guides, radius)
    under_brow(collection, binding, palette.brow_strokes(*fields), surface, ridges)

    hairs = sable.seat(surface, guides[::sable.STRIDE], hairs)
    # The camera approaches these short, fine fibres more closely than the long hair.
    fibres = geometry.fibres(expression.BROW_HAIRS, collection, hairs, widths,
                             palette.materials["Soft sable brow"], (0, 0, 1), padding=.000331)
    fibres["points_per_hair"] = hairs.shape[1]
    binding.attach(fibres, "face", "head")
    follow(collection)


def under_brow(collection, binding, material, surface, ridges):
    """Sample both shoulders as well as the edges of the convex brow."""
    for ridge, name in zip(ridges, expression.BROW_BASES, strict=True):
        x, z = ridge.x, ridge.z
        coords = surface.from_front(x, z)
        coords[:, 1] -= .00061
        uv = ridge.coordinates(x, z)
        grid = np.arange(len(x)).reshape(sable.COLUMNS, sable.ROWS)
        first = grid[:-1, :-1].ravel()
        loops = (first[:, None] + [0, sable.ROWS, sable.ROWS + 1, 1]).ravel()
        obj = scene.mesh_object(name, coords, loops, np.arange(0, len(loops), 4),
                                collection, uv=uv[loops])
        scene.assign(obj, material)
        binding.attach(obj, "face", "head")


def follow(collection):
    """Transfer the frown in bind space. Nearest skin triangles are shared across expressions."""
    face = collection.objects[expression.FACE]
    rest = positions(face, shape="Basis")
    offset = positions(face, shape="Pain") - rest
    triangles = np.array([tuple(p.vertices) for p in face.data.polygons])
    require(triangles.shape[1:] == (3,), "Expected triangular skin under the brows")
    ridge = skinning.Surface.of(rest, triangles, offset)
    for name in expression.BROWS:
        brow = collection.objects[name]
        points = positions(brow)
        # The two edges of a single hair share one attachment so the strip
        # cannot stretch across two different skin triangles when she frowns.
        anchors = points.reshape(-1, 2, 3).mean(axis=1) if name == expression.BROW_HAIRS else points
        motion, distance = ridge.at(anchors)
        require(distance.max() < .0025, f"Detached eyebrow on {name}")
        if name == expression.BROW_HAIRS:
            motion = np.repeat(motion, 2, axis=0)
        geometry.shape(brow, "Pain", points + motion)
