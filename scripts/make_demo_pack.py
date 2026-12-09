"""Generate the demo pack: original simple pixel artwork (transparent PNG) + pack.json.

Uses only the Python standard library (zlib/struct). Run with:
    python scripts/make_demo_pack.py
It overwrites demo_pack/ in place.
"""
import json
import os
import struct
import zlib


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


def blank(w, h):
    return [[(0, 0, 0, 0) for _ in range(w)] for _ in range(h)]


def fill(grid, y0, y1, x0, x1, color):
    """Fill rectangle [y0,y1) x [x0,x1) with color."""
    for y in range(y0, y1):
        for x in range(x0, x1):
            grid[y][x] = color


def make_character():
    """64x64 generic character: brown hair, skin face, eyes, blue body."""
    w, h = 64, 64
    g = blank(w, h)
    fill(g, 20, 27, 21, 43, (100, 70, 40, 255))   # hair
    fill(g, 27, 40, 21, 43, (255, 215, 150, 255))  # face (skin)
    fill(g, 31, 33, 26, 28, (30, 30, 30, 255))     # left eye
    fill(g, 31, 33, 36, 38, (30, 30, 30, 255))     # right eye
    fill(g, 40, 64, 19, 45, (60, 100, 200, 255))   # body (blue)
    return g


def make_hat_a():
    """32x32 red cap with a wide brim and a white button."""
    w, h = 32, 32
    g = blank(w, h)
    fill(g, 0, 17, 5, 27, (200, 30, 30, 255))      # dome (red)
    fill(g, 17, 25, 0, 32, (150, 20, 20, 255))     # brim (dark red), wider
    fill(g, 0, 2, 15, 17, (255, 255, 255, 255))    # button (white)
    return g


def make_hat_b():
    """32x32 green beanie with a white pom and a dark rib."""
    w, h = 32, 32
    g = blank(w, h)
    fill(g, 1, 25, 4, 28, (40, 160, 60, 255))      # beanie (green)
    fill(g, 22, 25, 4, 28, (30, 120, 45, 255))     # rib (dark green)
    fill(g, 0, 2, 15, 17, (255, 255, 255, 255))    # pom (white)
    return g


def main():
    base = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "demo_pack"))
    img = os.path.join(base, "images")
    os.makedirs(img, exist_ok=True)
    write_rgba_png(os.path.join(img, "character.png"), 64, 64, make_character())
    write_rgba_png(os.path.join(img, "hat_a.png"), 32, 32, make_hat_a())
    write_rgba_png(os.path.join(img, "hat_b.png"), 32, 32, make_hat_b())

    pack = {
        "schema_version": 1,
        "canvas_size": [128, 128],
        "character": {
            "id": "char-001",
            "name": "キャラクター",
            "image_path": "images/character.png",
            "position": [32, 32],
            "head_anchor": [32, 20],
        },
        "hats": [
            {
                "id": "hat-a",
                "name": "帽子A",
                "image_path": "images/hat_a.png",
                "attachment_anchor": [16, 24],
            },
            {
                "id": "hat-b",
                "name": "帽子B",
                "image_path": "images/hat_b.png",
                "attachment_anchor": [16, 24],
            },
        ],
    }
    with open(os.path.join(base, "pack.json"), "w", encoding="utf-8") as f:
        json.dump(pack, f, ensure_ascii=False, indent=2)
    print("generated demo_pack at", base)


if __name__ == "__main__":
    main()
