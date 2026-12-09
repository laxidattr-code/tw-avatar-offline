"""Shared test helpers: stdlib-only PNG writer and pack fixtures."""
import json
import os
import struct
import sys
import tempfile
import zlib

# Make the project root importable (avatar_app lives one level up from tests/).
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def crc32(data):
    return zlib.crc32(data) & 0xFFFFFFFF


def _chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc32(tag + data))


def write_rgba_png(path, width, height, pixels):
    """Write an 8-bit RGBA PNG (filter 0). pixels: rows of (r,g,b,a)."""
    raw = b""
    for y in range(height):
        raw += bytes([0])  # filter None
        for x in range(width):
            r, g, b, a = pixels[y][x]
            raw += bytes([r, g, b, a])
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(raw)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", idat) + _chunk(b"IEND", b""))


def write_solid_png(path, width, height, color=(0, 0, 0, 255)):
    pixels = [[color for _ in range(width)] for _ in range(height)]
    write_rgba_png(path, width, height, pixels)


def create_valid_pack(pack_dir):
    """Create a minimal valid pack (1 character, 1 hat) under pack_dir."""
    img_dir = os.path.join(pack_dir, "images")
    os.makedirs(img_dir, exist_ok=True)
    write_solid_png(os.path.join(img_dir, "character.png"), 8, 8, (10, 20, 30, 255))
    write_solid_png(os.path.join(img_dir, "hat_a.png"), 8, 8, (200, 10, 10, 255))
    pack = {
        "schema_version": 1,
        "canvas_size": [16, 16],
        "character": {
            "id": "char-001",
            "name": "キャラクター",
            "image_path": "images/character.png",
            "position": [0, 0],
            "head_anchor": [4, 4],
        },
        "hats": [
            {
                "id": "hat-a",
                "name": "帽子A",
                "image_path": "images/hat_a.png",
                "attachment_anchor": [4, 4],
            },
        ],
    }
    with open(os.path.join(pack_dir, "pack.json"), "w", encoding="utf-8") as f:
        json.dump(pack, f, ensure_ascii=False)
    return pack


def tmp_pack_dir():
    return tempfile.TemporaryDirectory()
