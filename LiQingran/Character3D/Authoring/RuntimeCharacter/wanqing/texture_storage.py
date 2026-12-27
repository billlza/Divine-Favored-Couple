"""Lossless packaging of Blender's 4K RGB8 albedo inside an uncompressed USDZ."""

import struct
import zlib


def _scanlines(payload, size):
    decoder = zlib.decompressobj()
    rows = decoder.decompress(payload, size + 1)
    if len(rows) != size or not decoder.eof or decoder.unused_data:
        raise ValueError("Unexpected scanline length or trailing PNG data")
    return rows


def compact_rgb(source: bytes) -> bytes:
    """Replace only the DEFLATE stream. Preserve filters, color space and ancillary chunks."""
    if not source.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("Missing PNG signature")
    start = end = None
    cursor = 8
    blocks = []
    while True:
        if len(source) - cursor < 12:
            raise ValueError("Truncated PNG")
        size, tag = struct.unpack_from(">I4s", source, cursor)
        after = cursor + size + 12
        if after > len(source) or not tag.isalpha():
            raise ValueError("Invalid PNG chunk")
        payload = source[cursor + 8:after - 4]
        if zlib.crc32(payload, zlib.crc32(tag)) != struct.unpack_from(">I", source, after - 4)[0]:
            raise ValueError("Damaged PNG chunk")
        if cursor == 8:
            if tag != b"IHDR" or size != 13:
                raise ValueError("Missing PNG header")
            width, height, *layout = struct.unpack(">II5B", payload)
            if not (0 < width <= 4096 and 0 < height <= 4096 and layout == [8, 2, 0, 0, 0]):
                raise ValueError("Expected up to 4K non-interlaced RGB8")
        elif tag == b"IDAT":
            if start is None:
                start = cursor
            elif end != cursor:
                raise ValueError("Nonconsecutive PNG data")
            end = after
            blocks.append(payload)
        elif tag == b"IEND":
            if size or after != len(source) or start is None:
                raise ValueError("Missing or trailing PNG data")
            break
        elif tag[0:1].isupper():
            raise ValueError(f"Unexpected critical chunk {tag!r}")
        cursor = after

    rows = _scanlines(b"".join(blocks), height * (3 * width + 1))
    encoded = zlib.compress(rows, level=6)
    if _scanlines(encoded, len(rows)) != rows:
        raise ValueError("Recompression changed texture samples")
    block = b"IDAT" + encoded
    chunk = struct.pack(">I", len(encoded)) + block + struct.pack(">I", zlib.crc32(block))
    if len(chunk) >= end - start:
        return source
    return source[:start] + chunk + source[end:]


def pack_portrait(image):
    """Use identical encoded bytes in the Blender chapter and USD package."""
    if not image.packed_file or image.is_dirty or tuple(image.size) != (4096, 4096):
        raise ValueError(f"Expected a packed, unmodified 4K portrait for {image.name}")
    original = image.packed_file.data
    packed = compact_rgb(original)
    image.pack(data=packed, data_len=len(packed))
    if image.packed_file.data != packed or len(image.packed_files) != 1:
        raise ValueError(f"Packing failed for {image.name}")
    print(f"{image.name} lossless storage: {len(original):,} -> {len(packed):,} bytes")
