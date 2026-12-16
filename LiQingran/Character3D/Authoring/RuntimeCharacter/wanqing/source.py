"""Assemble the agreed H figure from the verified Hero products, before game-specific binding."""

from dataclasses import dataclass

import numpy as np
from lib import (
    bake,
    figure,
    garments,
    heroine,
    products,
    props,
    skeleton,
    skinning,
    subject,
)
from lib.paths import PARAMS, require


def arrays(stage, name):
    with np.load(products.load(stage)[name], allow_pickle=False) as archive:
        return dict(archive)


@dataclass(frozen=True)
class Source:
    sitter: subject.Subject
    figure: figure.Figure
    outfit: garments.Outfit
    rig: skeleton.Skeleton
    weights: dict
    maps: dict
    bake: bake.Mesh
    blend_vertices: np.ndarray
    blend_offsets: np.ndarray

    @classmethod
    def load(cls):
        made, vertices, offsets = figure.read(products.load("s13_hero_figure")["figure.npz"])
        sitter = subject.Subject.styled(subject.Base.load(), PARAMS / "styles" / "h.json")
        figure.blended(sitter.posed()[0], made, vertices, offsets)
        outfit = garments.Outfit.of(arrays("s60_outfit", "outfit.npz"))
        rig = skeleton.Skeleton.read(arrays("s70_rig", "rig.npz"))
        names, weights = skinning.read(arrays("s71_skin", "skin.npz"))
        require(names == tuple(rig.names), "Skin and skeleton have different bone orders")
        sizes = {"figure": len(made.points), **{name: len(piece.points) for name, piece in outfit.pieces.items()}}
        failures = skinning.checks(weights, sizes, len(rig.names))
        require(not failures, f"Invalid skin binding: {failures}")
        maps = products.load("s40_bake")
        baked = bake.read_mesh(maps["mesh.npz"])
        require(all(np.array_equal(getattr(made, attr), getattr(baked, attr)) for attr in ("points", "corners", "starts")),
                "Skin bake does not cover this figure")
        return cls(sitter, made, outfit, rig, weights, maps, baked, vertices, offsets)

    def dress(self, destination, atlas):
        """Use the full-length review's fitting, cloth collision, pendant random stream and hair layout."""
        tassel = np.random.default_rng(np.random.SeedSequence(props.SEED).spawn(4)[3])
        worn = heroine.build(self.figure, self.blend_vertices, self.blend_offsets, self.sitter, self.outfit,
                             props.pendant(tassel), destination)
        return heroine.with_cards(worn, self.sitter, atlas)
