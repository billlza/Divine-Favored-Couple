"""Identity coefficients: where they come from and how they become a head shape.

An identity is one coefficient vector per head segment (``segments.NAMES``) in
the mirror-symmetric basis of the scan population's shape modes. A labelled
anchor is a single vector used by every segment.
"""
import math
from dataclasses import dataclass

import numpy as np

from . import document, fit, segments
from .paths import ANCHORS, require

# Every identity starts from this labelled anchor; a brief blends the others in relative to it.
BASE_ANCHOR = "female_asian"
BOUND = fit.BOUND
# Size of an adult head relative to the head base.
HEAD_SCALE = (0.85, 1.1)


def region(name, count, path=ANCHORS):
    """Per-vertex weight of a body region ("scalp", "ears") carried over by the head correspondence.

    The head base is mirror-symmetric and the correspondence is not quite, so every vertex takes the mean
    of its own weight and its mirror partner's.
    """
    require(path.is_file(), f"{path} is missing. Run stages/s15_anchors.py first.")
    with np.load(path, allow_pickle=False) as pack:
        require(name in pack.files, f"The head correspondence has no {name} region")
        pairs = pack["pairs"]
        require(pairs.shape == (count,), "The mirror pairing does not cover every vertex")
        weights = np.zeros(count)
        weights[pack["selection"]] = pack[name]
    return 0.5 * (weights + weights[pairs])


@dataclass(frozen=True)
class Space:
    """The mirror-symmetric identity basis, the segment masks, and the labelled anchors."""
    modes: np.ndarray            # source mode index of each basis vector
    basis: np.ndarray            # (K, V, 3)
    masks: np.ndarray            # (S, V), columns summing to one
    anchors: dict                # name -> (K,) coefficients

    @staticmethod
    def load(model, path=ANCHORS):
        """The space of ``model`` with the mirror pairing, the modes and the anchors stored at ``path`` by s15_anchors."""
        require(path.is_file(), f"{path} is missing. Run stages/s15_anchors.py first.")
        with np.load(path, allow_pickle=False) as pack:
            modes, pairs = pack["modes"], pack["pairs"]
            anchors = {str(name): pack[f"w_{name}"] for name in pack["variant_names"]}
        require(pairs.shape == (len(model.neutral),), f"{path}: the mirror pairing does not cover every vertex of the head base")
        basis, kept = fit.symmetric_basis(model.identity, pairs)
        require(np.array_equal(kept, modes),
                f"{path} was made for other identity modes than this head base has; run stages/s15_anchors.py again")
        for name, vector in anchors.items():
            require(vector.shape == (len(modes),), f"{path}: anchor {name} does not have one coefficient per mode")
        masks = segments.masks(model, region("ears", len(model.neutral), path))
        return Space(modes=modes, basis=basis, masks=masks, anchors=anchors)

    def uniform(self, vector):
        """The same coefficients in every segment: ``(S, K)``."""
        vector = np.asarray(vector, dtype=np.float64)
        require(vector.shape == (len(self.basis),), f"An anchor needs {len(self.basis)} coefficients")
        return np.tile(vector, (len(self.masks), 1))

    def offsets(self, coefficients):
        """How far per-segment coefficients ``(S, K)`` move each vertex from the neutral head."""
        coefficients = np.asarray(coefficients, dtype=np.float64)
        require(coefficients.shape == (len(self.masks), len(self.basis)),
                f"Identity needs {len(self.masks)} x {len(self.basis)} coefficients")
        # Blending the segments' shapes equals giving each vertex its own blend of the coefficients.
        return np.einsum("vk,kvd->vd", self.masks.T @ coefficients, self.basis)

    def shape(self, model, coefficients):
        """Vertex positions for per-segment coefficients ``(S, K)``."""
        return model.neutral + self.offsets(coefficients)


def read(path, space):
    """Load a ``hero.identity`` file: per-segment coefficients keyed by source mode, plus the head scale.

    Every segment must give every mode of ``space`` exactly once; a mode left out is refused, not read as zero.
    """
    loaded = document.load(path, "hero.identity", 1, required=("head_scale", "segments"), optional=("notes",))
    by_segment = document.fields(path, "segments", loaded["segments"], segments.NAMES)
    modes = [str(int(mode)) for mode in space.modes]
    rows = []
    for name in segments.NAMES:
        by_mode = document.fields(path, f"segment {name}", by_segment[name], modes)
        rows.append([document.number(path, f"segment {name}, mode {mode}", by_mode[mode], -BOUND, BOUND) for mode in modes])
    return np.array(rows), document.number(path, "head_scale", loaded["head_scale"], *HEAD_SCALE)


def write(path, space, coefficients, scale, notes):
    """Store an identity as ``read`` takes it back, replacing any earlier file at ``path`` in one step.

    Values are kept to six decimals. What ``read`` would refuse is not written.
    """
    coefficients = np.asarray(coefficients, dtype=np.float64)
    require(coefficients.shape == (len(segments.NAMES), len(space.modes)),
            f"Identity needs {len(segments.NAMES)} x {len(space.modes)} coefficients, not {coefficients.shape}")
    stored = {
        name: {str(int(mode)): round(float(value), 6) for mode, value in zip(space.modes, row)}
        for name, row in zip(segments.NAMES, coefficients)
    }
    require(all(math.isfinite(value) and abs(value) <= BOUND for row in stored.values() for value in row.values()),
            f"Identity coefficients must be finite and within +/-{BOUND}")
    head_scale = round(float(scale), 6)
    require(HEAD_SCALE[0] <= head_scale <= HEAD_SCALE[1],
            f"Head scale {head_scale} is outside the adult range {HEAD_SCALE[0]} to {HEAD_SCALE[1]}")
    document.write(path, {"format": "hero.identity", "version": 1, "head_scale": head_scale, "segments": stored, "notes": notes})
