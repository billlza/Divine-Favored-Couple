"""Which of a number of things are joined to one another, through the pairs that join them: the triangles about a
vertex that make one group of MikkTSpace's (``tangents``), and the faces that make one island of a UV layout
(``skinatlas``). Pure numpy."""
import numpy as np

from .paths import require


def components(count, pairs):
    """The connected component of each of ``count`` nodes joined by ``pairs`` (P, 2), as the lowest node in it."""
    pairs = np.asarray(pairs, dtype=np.int64).reshape(-1, 2)
    require(bool(np.all((pairs >= 0) & (pairs < count))), f"Pairs of the {count} nodes")
    labels = np.arange(count)
    while True:
        lowest = np.minimum(labels[pairs[:, 0]], labels[pairs[:, 1]])
        joined = labels.copy()
        np.minimum.at(joined, pairs[:, 0], lowest)
        np.minimum.at(joined, pairs[:, 1], lowest)
        joined = joined[joined]
        if np.array_equal(joined, labels):
            return labels
        labels = joined
