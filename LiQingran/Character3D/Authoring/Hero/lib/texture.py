"""Texture files: baked values encoded to eight bits and written as PNG, and read back, in numpy and zlib alone.

The bake (``stages/s40_bake.py``) bakes everything twice and refuses unless the two give the same bytes, so a texture's
file is a function of its values alone: the PNG holds its header and its pixels and nothing else, no time, no colour
profile and no text, each row filtered the one way (Paeth) and the whole compressed at one level.

A base colour is a colour to be seen: it is encoded with the sRGB transfer function (IEC 61966-2-1), which the runtime's
loader decodes. Everything else - normals, roughness and the other masks - is data, Non-Color: it is encoded linearly,
a normal's components from -1 to 1 and the rest from 0 to 1. Rows are written top first, as PNG has them; the top row
is the one where v is 1.
"""
import struct
import zlib

import numpy as np

from .paths import require

SIGNATURE = b"\x89PNG\r\n\x1a\n"
# Bits per sample, and the PNG colour type for each number of channels: grey, and red, green and blue (and alpha, which
# is only read: Blender writes its renders with it).
DEPTH = 8
COLOUR_TYPES = {1: 0, 3: 2, 4: 6}
CHANNELS = {kind: count for count, kind in COLOUR_TYPES.items()}
LEVEL = 9                   # zlib's level: the smallest files, and the same bytes for the same pixels
PAETH = 4                   # the filter every row is written with
# The widest and the highest picture read (``read``), eight times the largest texture or render here, so that how much a
# file's pixels inflate to is bounded by what is read before anything is inflated.
MAX_SIDE = 1 << 15
# How far outside its range a baked value may lie and still be taken for its end: Cycles bakes in single precision, and
# a unit normal along an axis came out of Blender's own bake of the normal as up to 1.00001 long (journal,
# section 96), a tenth of what this allows, and comes out of the bake as light (``shading.emitted_normal``) as up to
# 1.0000002 (section 99).
SLACK = 1e-4
UNIT = 1e-4                 # how far from unit length a normal to be encoded may be


def srgb(linear):
    """Linear values in [0, 1], encoded with the sRGB transfer function."""
    linear = _within(linear, 0.0, 1.0)
    return np.where(linear <= 0.0031308, 12.92 * linear, 1.055 * np.power(linear, 1.0 / 2.4) - 0.055)


def linear(encoded):
    """Values in [0, 1] encoded with the sRGB transfer function, decoded: the inverse of ``srgb``."""
    encoded = _within(encoded, 0.0, 1.0)
    return np.where(encoded <= 0.04045, encoded / 12.92, np.power((encoded + 0.055) / 1.055, 2.4))


def _within(values, low, high):
    """``values`` as floats, refused unless every one is finite and within [low, high] give or take SLACK, and then
    clipped to it."""
    values = np.asarray(values, dtype=np.float64)
    require(bool(np.all(np.isfinite(values))), "A texture's values are finite")
    if not np.all((values >= low - SLACK) & (values <= high + SLACK)):
        raise RuntimeError(f"A texture's values lie in [{low}, {high}], not in [{values.min()}, {values.max()}]")
    return np.clip(values, low, high)


def quantized(values):
    """Values in [0, 1] as eight-bit samples, each the nearest of the 256 levels (ties to the even level)."""
    return np.rint(_within(values, 0.0, 1.0) * 255.0).astype(np.uint8)


def normals(vectors):
    """Unit tangent-space normals (..., 3) as eight-bit samples: each component from [-1, 1] to [0, 1]."""
    vectors = np.asarray(vectors, dtype=np.float64)
    require(vectors.shape[-1] == 3 and bool(np.all(np.abs(np.linalg.norm(vectors, axis=-1) - 1.0) <= UNIT)),
            "Normals to encode are unit vectors")
    return quantized(0.5 * (vectors + 1.0))


def _chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


def _paeth_filtered(rows, step):
    """Every one of ``rows`` (height, bytes in a row) filtered with the Paeth predictor, ``step`` bytes to a pixel."""
    raw = rows.astype(np.int16)
    left = np.zeros_like(raw)
    left[:, step:] = raw[:, :-step]
    up = np.zeros_like(raw)
    up[1:] = raw[:-1]
    corner = np.zeros_like(raw)
    corner[1:, step:] = raw[:-1, :-step]
    estimate = left + up - corner
    to_left, to_up, to_corner = np.abs(estimate - left), np.abs(estimate - up), np.abs(estimate - corner)
    predicted = np.where((to_left <= to_up) & (to_left <= to_corner), left, np.where(to_up <= to_corner, up, corner))
    return ((raw - predicted) % 256).astype(np.uint8)


def png(pixels):
    """The PNG file of the eight-bit ``pixels``: (height, width) for grey, or (height, width, 3) for colour, the top row
    first."""
    pixels = np.asarray(pixels)
    require(pixels.dtype == np.uint8 and pixels.ndim in (2, 3) and pixels.shape[0] > 0 and pixels.shape[1] > 0,
            f"Eight-bit pixels in rows and columns, not {pixels.dtype} {pixels.shape}")
    channels = 1 if pixels.ndim == 2 else pixels.shape[2]
    require(channels in (1, 3), f"A texture is grey or colour, not {channels} channels")
    height, width = pixels.shape[:2]
    rows = pixels.reshape(height, width * channels)
    filtered = _paeth_filtered(rows, channels)
    scanlines = np.concatenate([np.full((height, 1), PAETH, dtype=np.uint8), filtered], axis=1)
    header = struct.pack(">IIBBBBB", width, height, DEPTH, COLOUR_TYPES[channels], 0, 0, 0)
    return (SIGNATURE + _chunk(b"IHDR", header) + _chunk(b"IDAT", zlib.compress(scanlines.tobytes(), LEVEL))
            + _chunk(b"IEND", b""))


def read(data):
    """The eight-bit pixels of the PNG file ``data``, as ``png`` takes them: (height, width) for grey, (height, width,
    channels) for colour, with or without alpha. Only eight-bit, non-interlaced grey and colour files no wider or higher
    than MAX_SIDE are read; any other, any file whose chunks do not check, are not named by letters or come out of
    order, whose pixels are split by another chunk or do not fill its size exactly, or with anything after its end or
    after its pixels' stream, is refused."""
    require(data[:8] == SIGNATURE, "Not a PNG file")
    at, header, compressed, previous = 8, None, [], None
    while True:
        require(at + 12 <= len(data), "A PNG file that ends inside a chunk")
        length, kind = struct.unpack(">I", data[at:at + 4])[0], data[at + 4:at + 8]
        require(kind.isalpha(), f"A PNG chunk named {kind!r}, not named by four letters")
        require(at + 12 + length <= len(data), f"A PNG file that ends inside its {kind!r} chunk")
        body = data[at + 8:at + 8 + length]
        require(struct.unpack(">I", data[at + 8 + length:at + 12 + length])[0] == zlib.crc32(kind + body),
                f"The PNG chunk {kind!r} does not check")
        at += 12 + length
        require((header is None) == (kind == b"IHDR"), f"A PNG file whose header is not its first chunk alone ({kind!r})")
        if kind == b"IHDR":
            require(length == 13, "A PNG header of 13 bytes")
            header = struct.unpack(">IIBBBBB", body)
        elif kind == b"IDAT":
            require(not compressed or previous == b"IDAT", "A PNG file whose pixels are split by another chunk")
            compressed.append(body)
        elif kind == b"IEND":
            break
        else:
            # A chunk whose name begins with a capital is one a reader must understand to read the file.
            require(not kind[:1].isupper(), f"A PNG file with the chunk {kind!r}, which this reader does not read")
        previous = kind
    require(at == len(data), "A PNG file with bytes after its end")
    width, height, depth, colour, compression, filtering, interlace = header
    require(0 < width <= MAX_SIDE and 0 < height <= MAX_SIDE and depth == DEPTH and colour in CHANNELS and compression == 0
            and filtering == 0 and interlace == 0, f"An eight-bit, non-interlaced grey or colour PNG no larger than {MAX_SIDE} "
                                                   f"pixels a side, not {header}")
    step = CHANNELS[colour]
    expected = height * (1 + width * step)
    inflating = zlib.decompressobj()
    # No more than the pixels' size is inflated, so that a file which claims a small picture cannot fill the memory.
    scanlines = inflating.decompress(b"".join(compressed), expected + 1)
    require(len(scanlines) == expected and inflating.eof and not inflating.unconsumed_tail and not inflating.unused_data,
            "A PNG file whose pixels do not fill its size")
    scanlines = np.frombuffer(scanlines, dtype=np.uint8).reshape(height, 1 + width * step)
    rows = np.zeros((height, width * step), dtype=np.uint8)
    for index in range(height):
        rows[index] = _unfiltered(scanlines[index, 0], scanlines[index, 1:], rows[index - 1] if index else None, step)
    return rows.reshape(height, width) if step == 1 else rows.reshape(height, width, step)


def _unfiltered(kind, line, above, step):
    """One row of samples restored from its filtered ``line`` and the row ``above`` it (None for the first)."""
    above = np.zeros(len(line), dtype=np.int64) if above is None else above.astype(np.int64)
    line = line.astype(np.int64)
    if kind == 0:
        return line.astype(np.uint8)
    if kind == 2:
        return ((line + above) % 256).astype(np.uint8)
    if kind == 1:
        # Sub adds each byte to the restored byte a pixel to its left: a running sum along the row, channel by channel.
        return (np.cumsum(line.reshape(-1, step), axis=0) % 256).astype(np.uint8).ravel()
    require(kind in (3, PAETH), f"A PNG row filtered with the unknown filter {kind}")
    row = np.zeros(len(line), dtype=np.int64)
    # Average and Paeth predict each byte from the restored byte a pixel to its left and from the row above, so a row is
    # restored a pixel at a time, every channel at once.
    for start in range(0, len(line), step):
        left = row[start - step:start] if start else np.zeros(step, dtype=np.int64)
        up = above[start:start + step]
        corner = above[start - step:start] if start else np.zeros(step, dtype=np.int64)
        if kind == 3:
            predicted = (left + up) // 2
        else:
            estimate = left + up - corner
            to_left, to_up, to_corner = np.abs(estimate - left), np.abs(estimate - up), np.abs(estimate - corner)
            predicted = np.where((to_left <= to_up) & (to_left <= to_corner), left, np.where(to_up <= to_corner, up, corner))
        row[start:start + step] = (line[start:start + step] + predicted) % 256
    return row.astype(np.uint8)
