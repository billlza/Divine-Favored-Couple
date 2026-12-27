"""Byte-level PNG contracts for the packed albedo. No DCC or display required."""

import struct
import unittest
import zlib

from wanqing.texture_storage import compact_rgb


def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))


class ChapterStorageTests(unittest.TestCase):
    header = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">II5B", 64, 32, 8, 2, 0, 0, 0))
    end = chunk(b"IEND", b"")
    rows = bytes(32 * (64 * 3 + 1))

    def test_only_the_deflate_stream_changes_even_with_split_input(self):
        prefix = self.header + chunk(b"sRGB", b"\x00")
        suffix = chunk(b"tEXt", b"role\0albedo") + self.end
        raw = zlib.compress(self.rows, 0)
        stream = prefix + chunk(b"IDAT", raw[:15]) + chunk(b"IDAT", raw[15:]) + suffix
        packed = compact_rgb(stream)
        self.assertLess(len(packed), len(stream))
        self.assertTrue(packed.startswith(prefix))
        self.assertTrue(packed.endswith(suffix))
        block = packed[len(prefix):-len(suffix)]
        self.assertEqual(block, chunk(b"IDAT", block[8:-4]))
        self.assertEqual(zlib.decompress(block[8:-4]), self.rows)
        self.assertEqual(compact_rgb(packed), packed)

    def test_rejects_damage_unexpected_geometry_or_unbounded_scanlines(self):
        encoded = zlib.compress(self.rows)
        valid = chunk(b"IDAT", encoded)
        for invalid in (
            valid[:-1], valid + chunk(b"tEXt", b"key\0v") + valid, valid + self.end,
            chunk(b"IDAT", encoded + encoded), chunk(b"IDAT", zlib.compress(self.rows + b"\0")),
            chunk(b"IDAT", zlib.compress(self.rows[:-1])), chunk(b"IDAT", encoded[:-1]),
            valid[:-1] + bytes([valid[-1] ^ 1]), self.header[8:] + valid,
        ):
            with self.subTest(length=len(invalid)), self.assertRaises(ValueError):
                compact_rgb(self.header + invalid + self.end)

    def test_malformed_deflate_is_not_accepted_as_a_complete_image(self):
        with self.assertRaises(zlib.error):
            compact_rgb(self.header + chunk(b"IDAT", b"invalid") + self.end)
