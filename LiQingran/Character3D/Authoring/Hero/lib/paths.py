"""Fixed locations of the hero authoring tree.

Source files live under ``LiQingran/Character3D/Authoring/Hero``. Large,
regenerable intermediates live under ``.build/hero`` and are never committed.
"""
from dataclasses import dataclass
from pathlib import Path

HERO = Path(__file__).resolve().parents[1]
REPO = HERO.parents[3]
BUILD = REPO / ".build" / "hero"

SOURCES = HERO / "sources"
PARAMS = HERO / "params"

ICT_CHECKOUT = BUILD / "sources" / "ict-facekit"
ICT_PACK = BUILD / "ict" / "ict_model.npz"
GENERATOR_BODIES = BUILD / "mpfb" / "variants.npz"     # the labelled bodies sampled from the body generator (s11_body_base)
ANCHORS = BUILD / "s15_anchors" / "anchors.npz"         # the labelled heads and the head's regions, from those bodies (s15_anchors)

TOOLING = REPO / ".build" / "tooling"
MPFB_PROFILE = TOOLING / "character-blender-profile"

BLENDER = Path("/Applications/Blender.app/Contents/MacOS/Blender")

# What a product's folder holds besides the files its stage made (lib/products.py): the manifest that names them, and
# what Blender printed while it made them.
MANIFEST = "manifest.json"
LOG = "log.txt"


@dataclass(frozen=True)
class Product:
    """What one stage makes for the stages after it: its files, in a folder of their own under BUILD that tools/produce.py
    puts in place whole. lib/products.py says what a product is made from and how a stage that reads one knows that it is
    current."""
    stage: str                  # the stage script stages/<stage>.py, which makes the folder BUILD/<stage>
    limit: int                  # seconds a run may take; one that has not ended by then has hung, and is stopped
    reads: tuple = ()           # files it is made from besides its stage, the modules under lib that imports, and products
    products: tuple = ()        # the products it reads, by stage
    generator: bool = False     # whether it runs the body generator, from the generator's isolated profile
    # The threads Blender runs the stage with, for a stage whose result depends on how many there are, as Blender's cloth
    # does (journal, s60_outfit); 0, as Blender's own --threads 0, leaves them to Blender, which takes one per processor.
    threads: int = 0

    @property
    def script(self):
        return HERO / "stages" / f"{self.stage}.py"

    @property
    def folder(self):
        return BUILD / self.stage

    @property
    def manifest(self):
        return self.folder / MANIFEST


# Every product, by the stage that makes it.
PRODUCTS = {product.stage: product for product in (
    # The hero's body under head H, which runs the body generator; the identity is the one style h names.
    Product("s12_hero_body", limit=600, generator=True,
            reads=(ICT_PACK, ANCHORS, PARAMS / "styles" / "h.json", PARAMS / "identities" / "e.json",
                   SOURCES / "generator_sources.json")),
    # Head H joined to that body at the neck, one surface.
    Product("s13_hero_figure", limit=300, products=("s12_hero_body",),
            reads=(ICT_PACK, ANCHORS, PARAMS / "styles" / "h.json", PARAMS / "identities" / "e.json")),
    # The textures of that figure's skin and of the iris, baked twice to the same bytes, and the mesh they are baked for.
    Product("s40_bake", limit=3600, products=("s13_hero_figure",),
            reads=(ICT_PACK, ANCHORS, PARAMS / "styles" / "h.json", PARAMS / "identities" / "e.json")),
    # Her garments on that figure. Blender's cloth settles the sleeves, and gives the same bits run after run only on the
    # same number of threads: at 1, 4 and 10 they differed by up to 3.2 mm (journal, s60_outfit).
    Product("s60_outfit", limit=1200, products=("s12_hero_body", "s13_hero_figure"), threads=4),
    # Her skeleton (plan, appendix B.5), laid out on her figure, her outfit and her hair as the figure's review builds
    # her: the hair is grown and laid over the garments in Blender.
    Product("s70_rig", limit=1200, products=("s12_hero_body", "s13_hero_figure", "s60_outfit"),
            reads=(ICT_PACK, ANCHORS, PARAMS / "styles" / "h.json", PARAMS / "identities" / "e.json")),
    # Her skin weights (plan, appendix B.5): her figure and her garments bound to that skeleton.
    Product("s71_skin", limit=1200, products=("s12_hero_body", "s13_hero_figure", "s60_outfit", "s70_rig")),
)}


def require(condition, message):
    """Stop the stage with a readable reason. Stages never continue past a failed check."""
    if not condition:
        raise RuntimeError(message)
