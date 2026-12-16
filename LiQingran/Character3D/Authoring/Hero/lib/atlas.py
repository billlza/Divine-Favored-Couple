"""The hair cards' texture atlas, rasterised from strands in plain numpy: where each zone's slots lie, the strands drawn
into each slot, and the pictures they make.

Every card samples one slot of its zone (``lib/cards.py``). A slot is drawn from the strands of one clump of the groom,
laid flat in that clump's card: across the card from one edge to the other, and along it from the tip at the bottom of
the slot to the root at its top, as hair hangs. The pictures are made here rather than rendered in Cycles, so that the
same strands make the same atlas bit for bit: 2048 pixels square for the coverage, the depth, the strand number and the
root-to-tip position, and 1024 square for the flow. Pixel rows run from the top of a picture, as PNG stores them; slots
and cards are placed in texture space, whose second axis runs up from the bottom.
"""
import math
import struct
import zlib
from dataclasses import dataclass

import numpy as np

from .paths import require

# The atlas's side, and the flow map's (plan B.3).
SIZE = 2048
FLOW_SIZE = 1024
# The zones of the atlas (plan B.3), in the order they are listed: the opaque cap over the scalp, the crown's layer close
# to the head, the knot's body with its wound strands, the fine hair of the hairline and the temples, the locks beside
# the face, the layered back hair and the flyaways.
ZONES = ("cap", "crown", "knot", "hairline", "locks", "back", "flyaways")
# Strands are drawn this many pixels thick at the least (a radius), however fine they are at the slot's scale: an
# alpha-tested card keeps a texel whose coverage reaches one half (``COVERED``), and a hair a few tenths of a pixel wide
# would reach that nowhere. They are drawn no thicker than this either, so that each sample's coverage falls within the
# 3 x 3 pixels round it (``_splat``).
THINNEST = 0.55
THICKEST = 1.0
# Samples are laid along each strand no further apart than this many pixels, so that a strand drawn THINNEST is covered
# along its whole length without beads.
STEP = 0.35
# A texel at least this well covered is drawn by an alpha-tested card (plan B.3: the runtime's test is at 0.5).
COVERED = 0.5
# What a texel no strand covers holds: no coverage, the depth of the back of the card, no strand, the root, and a flow
# from the root to the tip, down the slot, so that a filtered read next to a strand finds what is there.
EMPTY_DEPTH = 1.0
DOWN = (0.0, -1.0)
# A slot's texture coordinates, and the strands drawn into it, run from this many pixels inside one edge to as far
# inside the other, so that a filtered read at a card's edge takes in this slot's texels alone - the flow map's too,
# half as fine - and not the next slot's: read at the slots' very edges, a card's edge showed a line of its neighbour's
# strands and the knot's body a dark seam of the cap's texels (journal, 2026-11-23, hair cards). A slot that wraps
# copies the columns inside each edge into the pixels outside the other, so that the read across its seam is seamless.
INSET = 1


@dataclass(frozen=True)
class Slot:
    """A rectangle of the atlas in pixels, in texture space (``left`` and ``bottom`` from the atlas's lower left corner),
    in a zone. A ``wrap`` slot repeats across, as the knot's body does round its axis; an ``opaque`` one is covered all
    over, as the cap and the knot's body are, whatever the strands drawn in it leave bare."""
    zone: str
    left: int
    bottom: int
    width: int
    height: int
    wrap: bool = False
    opaque: bool = False

    @property
    def span(self):
        """How many pixels across the slot its texture coordinates run over, from 0 to 1 (INSET)."""
        return self.width - 2 * INSET

    def uv(self, across, along):
        """Texture coordinates of the points ``across`` and ``along`` the slot, each from 0 to 1: across from INSET
        inside one edge to as far inside the other, along from the tip at the bottom of the slot to the root at its top."""
        return np.stack([(self.left + INSET + np.asarray(across) * self.span) / SIZE,
                         (self.bottom + INSET + np.asarray(along) * (self.height - 2 * INSET)) / SIZE], axis=-1)


def _row(zone, count, left, bottom, width, height, **kind):
    """``count`` slots of ``zone`` side by side, from ``left`` rightwards."""
    return tuple(Slot(zone, left + index * width, bottom, width, height, **kind) for index in range(count))


# The slots, zone by zone, in a grid of 256-pixel cells. The back hair's slots are as tall as the atlas allows a slot of
# its zone, the side locks' too, and the flyaways' as tall and narrow, since all three hang straight down from the
# head; the short fringe and crown hair take shorter slots, and the knot's body one twice as wide as it is tall, round
# its axis and from its top to where it meets the head.
LAYOUT = (_row("back", 8, 0, 1024, 128, 1024) + _row("locks", 4, 1024, 1024, 128, 1024)
          + _row("flyaways", 4, 1536, 1024, 64, 1024) + _row("knot", 4, 1792, 1024, 64, 512) + _row("knot", 4, 1792, 1536, 64, 512)
          + _row("hairline", 8, 0, 768, 128, 256) + _row("hairline", 8, 1024, 768, 128, 256)
          + _row("crown", 8, 0, 512, 128, 256) + _row("crown", 8, 1024, 512, 128, 256)
          + _row("cap", 1, 0, 0, 512, 512, opaque=True) + _row("knot", 1, 512, 256, 512, 256, wrap=True, opaque=True))


def slots(zone):
    """The slots of ``zone``, by their place in LAYOUT."""
    require(zone in ZONES, f"No zone of the atlas is called {zone!r}: the zones are {list(ZONES)}")
    return [index for index, slot in enumerate(LAYOUT) if slot.zone == zone]


@dataclass(frozen=True, eq=False)
class Drawn:
    """The strands drawn into one slot of LAYOUT (``slot``, by its place there).

    ``points`` (N, 2) lie across and along the slot (``Slot.uv``), each strand's in a run of its own: ``starts`` holds
    where each run begins, and the last one ends at N. Each point has a ``depth`` from 0, the front of the card, to 1,
    its back, and a ``root_tip`` position from 0 at the strand's root to 1 at its tip; each strand has a ``number`` from
    0 to 1 that tells it from its neighbours, and a ``radius`` in metres. ``scale`` is how many pixels of the slot a
    metre spans across it (of its ``Slot.span``), which sets how thick a strand is drawn (THINNEST, THICKEST).
    """
    slot: int
    points: np.ndarray
    starts: np.ndarray
    depth: np.ndarray
    root_tip: np.ndarray
    number: np.ndarray
    radius: np.ndarray
    scale: float

    def __post_init__(self):
        require(0 <= self.slot < len(LAYOUT), f"There is no slot {self.slot} in the atlas")
        count, strands = len(self.points), len(self.starts)
        require(self.points.shape == (count, 2) and self.depth.shape == self.root_tip.shape == (count,),
                "Each point drawn into a slot needs two coordinates, a depth and a root-to-tip position")
        require(strands >= 1 and self.number.shape == self.radius.shape == (strands,), "Each strand drawn needs a number and a radius")
        require(np.issubdtype(self.starts.dtype, np.integer), "The runs of the strands drawn into a slot start at whole points")
        require(self.starts[0] == 0 and bool(np.all(np.diff(np.append(self.starts, count)) >= 2)),
                "Each strand drawn into a slot needs a run of two points at least, the first beginning at point 0")
        for name, values in (("points", self.points), ("depth", self.depth), ("root_tip", self.root_tip), ("number", self.number),
                             ("radius", self.radius)):
            require(bool(np.isfinite(values).all()), f"The strands drawn into slot {self.slot} have {name} that are not finite")
        for name, values in (("depth", self.depth), ("root_tip", self.root_tip), ("number", self.number)):
            require(bool(np.all((values >= 0.0) & (values <= 1.0))), f"The strands drawn into slot {self.slot} have {name} outside 0 to 1")
        require(bool(np.all(self.radius > 0.0)), f"The strands drawn into slot {self.slot} have radii that are not positive")
        require(math.isfinite(self.scale) and self.scale > 0.0, f"A slot's scale must be positive and finite, not {self.scale!r}")


@dataclass(frozen=True, eq=False)
class Atlas:
    """The pictures, rows from the top: ``coverage``, ``depth``, ``number`` and ``root_tip`` SIZE square, and ``flow``
    FLOW_SIZE square with two components, across and along the slot, a unit vector from root to tip in texture space."""
    coverage: np.ndarray
    depth: np.ndarray
    number: np.ndarray
    root_tip: np.ndarray
    flow: np.ndarray

    def fill(self):
        """The share of the atlas an alpha-tested card draws (``COVERED``), and the share its slots take up."""
        taken = sum(slot.width * slot.height for slot in LAYOUT)
        return float((self.coverage >= COVERED).mean()), taken / float(SIZE * SIZE)


def _samples(drawn):
    """Points along every strand of ``drawn`` no more than STEP pixels apart, in the atlas's pixels (x from the left, y
    from the top), with what each carries: depth, root-to-tip, the strand's number, its radius in pixels and the unit
    direction of its run, root to tip, in texture space."""
    slot = LAYOUT[drawn.slot]
    place = slot.uv(drawn.points[:, 0], drawn.points[:, 1]) * SIZE
    x, y = place[:, 0], SIZE - place[:, 1]
    ends = np.append(drawn.starts[1:], len(x)) - 1
    strand = np.repeat(np.arange(len(drawn.starts)), np.diff(np.append(drawn.starts, len(x))))
    # A segment joins each point to the next of its own strand.
    first = np.ones(len(x), dtype=bool)
    first[ends] = False
    a = np.nonzero(first)[0]
    dx, dy = x[a + 1] - x[a], y[a + 1] - y[a]
    length = np.hypot(dx, dy)
    pieces = np.maximum(np.ceil(length / STEP).astype(np.int64), 1)
    segment = np.repeat(np.arange(len(a)), pieces)
    within = np.arange(len(segment)) - np.repeat(np.cumsum(pieces) - pieces, pieces)
    t = within / pieces[segment]
    start = a[segment]
    # Each strand's last point too, so that it is drawn to its end.
    segment_strand = strand[start]
    tips = ends
    xs = np.concatenate([x[start] + t * dx[segment], x[tips]])
    ys = np.concatenate([y[start] + t * dy[segment], y[tips]])

    def along(values):
        return np.concatenate([values[start] + t * (values[start + 1] - values[start]), values[tips]])

    owner = np.concatenate([segment_strand, strand[tips]])
    # The direction of each run in texture space: y in pixels runs down, texture space's second axis up.
    heading = np.stack([dx, -dy], axis=1) / np.maximum(length, 1e-12)[:, None]
    last = np.searchsorted(a, tips - 1)
    directions = np.concatenate([heading[segment], heading[last]])
    radius = np.clip(drawn.radius * drawn.scale, THINNEST, THICKEST)[owner]
    return xs, ys, along(drawn.depth), along(drawn.root_tip), drawn.number[owner], radius, directions, slot


def _splat(xs, ys, radius, slot):
    """The pixels round each sample that it covers and how well: a disc of ``radius`` pixels, its edge smoothed over one
    pixel, read at each pixel's centre. Returns the samples' and the pixels' indices (rows from the top, in the whole
    atlas) and the coverage; pixels outside the slot are dropped, or for a ``wrap`` slot wrapped round the span its
    texture coordinates run over (``Slot.span``)."""
    column, row = np.floor(xs).astype(np.int64), np.floor(ys).astype(np.int64)
    sample, pixel, cover = [], [], []
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            at_x, at_y = column + dx, row + dy
            covered = np.clip(radius + 0.5 - np.hypot(at_x + 0.5 - xs, at_y + 0.5 - ys), 0.0, 1.0)
            if slot.wrap:
                at_x = slot.left + INSET + np.mod(at_x - slot.left - INSET, slot.span)
            top = SIZE - (slot.bottom + slot.height)
            keep = ((covered > 0.0) & (at_x >= slot.left) & (at_x < slot.left + slot.width) & (at_y >= top)
                    & (at_y < top + slot.height))
            sample.append(np.nonzero(keep)[0])
            pixel.append(at_y[keep] * SIZE + at_x[keep])
            cover.append(covered[keep])
    return np.concatenate(sample), np.concatenate(pixel), np.concatenate(cover)


def rasterise(drawn):
    """The atlas the strands ``drawn`` (one ``Drawn`` for each slot drawn) make.

    Each texel's coverage is the most any strand gives it, so that the order strands are drawn in changes nothing; its
    depth, strand number, root-to-tip position and flow are those of the strand nearest the front of the card there (the
    least depth, then the earliest strand drawn). A slot that wraps has the INSET columns inside each edge copied
    outside the other; an opaque slot is covered all over.
    """
    seen = [item.slot for item in drawn]
    require(len(set(seen)) == len(seen), "Each slot of the atlas is drawn once at most")
    coverage = np.zeros(SIZE * SIZE)
    depth = np.full(SIZE * SIZE, EMPTY_DEPTH)
    number = np.zeros(SIZE * SIZE)
    root_tip = np.zeros(SIZE * SIZE)
    heading = np.tile(np.array(DOWN), (SIZE * SIZE, 1))
    for item in drawn:
        xs, ys, sample_depth, sample_root_tip, sample_number, radius, directions, slot = _samples(item)
        sample, pixel, cover = _splat(xs, ys, radius, slot)
        np.maximum.at(coverage, pixel, cover)
        # The sample nearest the front at each pixel: sorted by pixel, then by depth, then by when it was drawn.
        order = np.lexsort((sample, sample_depth[sample], pixel))
        pixel, sample = pixel[order], sample[order]
        first = np.ones(len(pixel), dtype=bool)
        first[1:] = pixel[1:] != pixel[:-1]
        pixel, sample = pixel[first], sample[first]
        depth[pixel] = sample_depth[sample]
        number[pixel] = sample_number[sample]
        root_tip[pixel] = sample_root_tip[sample]
        heading[pixel] = directions[sample]
        if slot.wrap:
            top, right = SIZE - (slot.bottom + slot.height), slot.left + slot.width
            for values in (coverage, depth, number, root_tip, heading):
                picture = values.reshape(SIZE, SIZE, -1)[top:top + slot.height]
                picture[:, slot.left:slot.left + INSET] = picture[:, right - 2 * INSET:right - INSET]
                picture[:, right - INSET:right] = picture[:, slot.left + INSET:slot.left + 2 * INSET]
        if slot.opaque:
            top = SIZE - (slot.bottom + slot.height)
            rows, columns = np.meshgrid(np.arange(top, top + slot.height), np.arange(slot.left, slot.left + slot.width), indexing="ij")
            coverage[(rows * SIZE + columns).ravel()] = 1.0
    return Atlas(coverage=coverage.reshape(SIZE, SIZE), depth=depth.reshape(SIZE, SIZE), number=number.reshape(SIZE, SIZE),
                 root_tip=root_tip.reshape(SIZE, SIZE), flow=_flow(heading.reshape(SIZE, SIZE, 2), coverage.reshape(SIZE, SIZE)))


def _flow(heading, coverage):
    """The flow map: each 2 x 2 block of ``heading`` averaged, weighted by how well each texel is covered, and made unit;
    a block no strand covers flows DOWN."""
    weight = coverage.reshape(FLOW_SIZE, 2, FLOW_SIZE, 2).transpose(0, 2, 1, 3).reshape(FLOW_SIZE, FLOW_SIZE, 4)
    blocks = heading.reshape(FLOW_SIZE, 2, FLOW_SIZE, 2, 2).transpose(0, 2, 1, 3, 4).reshape(FLOW_SIZE, FLOW_SIZE, 4, 2)
    total = (blocks * weight[..., None]).sum(axis=2)
    length = np.linalg.norm(total, axis=-1)
    flow = np.tile(np.array(DOWN), (FLOW_SIZE, FLOW_SIZE, 1))
    covered = length > 1e-9
    flow[covered] = total[covered] / length[covered][:, None]
    return flow


def to_bytes(values):
    """Values from 0 to 1 as bytes from 0 to 255, rounded to the nearest; values outside are refused."""
    values = np.asarray(values, dtype=np.float64)
    require(bool(np.isfinite(values).all()) and float(values.min(initial=0.0)) >= 0.0 and float(values.max(initial=0.0)) <= 1.0,
            "A picture's values must lie between 0 and 1")
    return np.rint(values * 255.0).astype(np.uint8)


def png(values):
    """The bytes of a PNG of ``values`` (rows from the top, each from 0 to 1): grey for an (H, W) array, colour for an
    (H, W, 3) one, eight bits a channel. Every row is stored unfiltered and the whole compressed at zlib's level 9, so
    that the same values make the same file."""
    pixels = to_bytes(values)
    require(pixels.ndim in (2, 3) and (pixels.ndim == 2 or pixels.shape[2] == 3) and min(pixels.shape[:2]) >= 1,
            f"A PNG is made of an (H, W) or (H, W, 3) array, not one of shape {pixels.shape}")
    height, width = pixels.shape[:2]
    kind = 0 if pixels.ndim == 2 else 2
    rows = np.concatenate([np.zeros((height, 1), dtype=np.uint8), pixels.reshape(height, -1)], axis=1)

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    header = struct.pack(">IIBBBBB", width, height, 8, kind, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(rows.tobytes(), 9))
            + chunk(b"IEND", b""))


def pictures(atlas):
    """The atlas's pictures by file name, as PNG bytes: the flow across and along in the red and green channels, each
    mapped from -1..1 to 0..1, and blue left at 0."""
    flow = np.concatenate([0.5 + 0.5 * atlas.flow, np.zeros(atlas.flow.shape[:2] + (1,))], axis=-1)
    return {"coverage.png": png(atlas.coverage), "depth.png": png(atlas.depth), "number.png": png(atlas.number),
            "root_tip.png": png(atlas.root_tip), "flow.png": png(flow)}
