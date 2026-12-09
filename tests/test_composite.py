"""Slice 2: PNG decode, alpha blending, and composite (red -> green)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import avatar_app  # noqa: E402
from helpers import write_rgba_png, write_solid_png  # noqa: E402


class TestDecodePng(unittest.TestCase):
    def test_decode_rgba(self):
        tmp = tempfile.TemporaryDirectory()
        try:
            path = os.path.join(tmp.name, "a.png")
            pixels = [
                [(0, 0, 0, 255), (255, 0, 0, 255)],
                [(0, 255, 0, 128), (0, 0, 255, 0)],
            ]
            write_rgba_png(path, 2, 2, pixels)
            w, h, decoded = avatar_app.decode_png(path)
            self.assertEqual((w, h), (2, 2))
            self.assertEqual(decoded[0][0], (0, 0, 0, 255))
            self.assertEqual(decoded[0][1], (255, 0, 0, 255))
            self.assertEqual(decoded[1][0], (0, 255, 0, 128))
            self.assertEqual(decoded[1][1], (0, 0, 255, 0))
        finally:
            tmp.cleanup()

    def test_decode_rgb(self):
        tmp = tempfile.TemporaryDirectory()
        try:
            path = os.path.join(tmp.name, "b.png")
            # 8-bit RGB (color type 2)
            import struct
            import zlib
            raw = b""
            for y in range(1):
                raw += bytes([0])
                raw += bytes([10, 20, 30])
            ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
            with open(path, "wb") as f:
                f.write(b"\x89PNG\r\n\x1a\n")
                f.write(struct.pack(">I", 13) + b"IHDR" + ihdr + struct.pack(">I", zlib.crc32(b"IHDR" + ihdr) & 0xFFFFFFFF))
                idat = zlib.compress(raw)
                f.write(struct.pack(">I", len(idat)) + b"IDAT" + idat + struct.pack(">I", zlib.crc32(b"IDAT" + idat) & 0xFFFFFFFF))
                f.write(struct.pack(">I", 0) + b"IEND" + struct.pack(">I", zlib.crc32(b"IEND") & 0xFFFFFFFF))
            w, h, decoded = avatar_app.decode_png(path)
            self.assertEqual((w, h), (1, 1))
            self.assertEqual(decoded[0][0], (10, 20, 30, 255))  # RGB gets alpha=255
        finally:
            tmp.cleanup()

    def test_decode_invalid(self):
        tmp = tempfile.TemporaryDirectory()
        try:
            path = os.path.join(tmp.name, "bad.png")
            with open(path, "wb") as f:
                f.write(b"not a png")
            with self.assertRaises(avatar_app.PackError):
                avatar_app.decode_png(path)
        finally:
            tmp.cleanup()


class TestBlendPixel(unittest.TestCase):
    def test_fully_opaque(self):
        self.assertEqual(avatar_app.blend_pixel((200, 10, 10, 255), (10, 20, 30)), (200, 10, 10))

    def test_fully_transparent(self):
        self.assertEqual(avatar_app.blend_pixel((200, 10, 10, 0), (10, 20, 30)), (10, 20, 30))

    def test_semi_transparent(self):
        self.assertEqual(avatar_app.blend_pixel((255, 255, 255, 128), (0, 0, 0)), (128, 128, 128))


class TestCompose(unittest.TestCase):
    def _character(self, w, h, color, position, head_anchor):
        return {
            "pixels": [[color for _ in range(w)] for _ in range(h)],
            "width": w,
            "height": h,
            "position": position,
            "head_anchor": head_anchor,
        }

    def _hat(self, w, h, color, attachment_anchor):
        return {
            "pixels": [[color for _ in range(w)] for _ in range(h)],
            "width": w,
            "height": h,
            "attachment_anchor": attachment_anchor,
        }

    def test_compose_with_hat(self):
        background = (232, 232, 232)
        character = self._character(4, 4, (10, 20, 30, 255), (0, 0), (1, 1))
        hat = self._hat(2, 2, (200, 10, 10, 255), (0, 0))
        buffer = avatar_app.compose(8, 8, background, character, hat)
        # (0,0): character only
        self.assertEqual(buffer[0][0], (10, 20, 30))
        # (1,1): hat on top of character
        self.assertEqual(buffer[1][1], (200, 10, 10))
        # (3,3): character
        self.assertEqual(buffer[3][3], (10, 20, 30))
        # (5,5): outside character -> background
        self.assertEqual(buffer[5][5], (232, 232, 232))

    def test_compose_without_hat(self):
        background = (232, 232, 232)
        character = self._character(4, 4, (10, 20, 30, 255), (0, 0), (1, 1))
        buffer = avatar_app.compose(8, 8, background, character, None)
        # (1,1): no hat now, so character
        self.assertEqual(buffer[1][1], (10, 20, 30))
        self.assertEqual(buffer[5][5], (232, 232, 232))

    def test_compose_semi_transparent_hat(self):
        background = (232, 232, 232)
        character = self._character(2, 2, (0, 0, 0, 255), (0, 0), (0, 0))
        hat = self._hat(1, 1, (255, 255, 255, 128), (0, 0))
        buffer = avatar_app.compose(2, 2, background, character, hat)
        self.assertEqual(buffer[0][0], (128, 128, 128))

    def test_compose_clip_out_of_bounds(self):
        background = (232, 232, 232)
        # character placed partially off-canvas (negative offset)
        character = self._character(2, 2, (10, 20, 30, 255), (-1, -1), (0, 0))
        buffer = avatar_app.compose(2, 2, background, character, None)
        # (0,0) is the only canvas pixel that the character covers
        self.assertEqual(buffer[0][0], (10, 20, 30))
        self.assertEqual(buffer[1][1], (232, 232, 232))


if __name__ == "__main__":
    unittest.main()
