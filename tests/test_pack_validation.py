"""Slice 1: relative-path validation and pack loading (red -> green)."""
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import avatar_app  # noqa: E402
from helpers import create_valid_pack, write_solid_png  # noqa: E402


class TestSafeResolve(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.pack_root = os.path.join(self._tmp.name, "pack")
        os.makedirs(os.path.join(self.pack_root, "images"))

    def tearDown(self):
        self._tmp.cleanup()

    def test_valid_relative_path(self):
        target = os.path.join(self.pack_root, "images", "char.png")
        with open(target, "w") as f:
            f.write("x")
        resolved = avatar_app.safe_resolve(self.pack_root, "images/char.png")
        self.assertEqual(resolved, target)

    def test_rejects_absolute_path(self):
        abs_path = os.path.abspath(os.path.join(self.pack_root, "images", "char.png"))
        self.assertTrue(os.path.isabs(abs_path))
        with self.assertRaises(avatar_app.PackError):
            avatar_app.safe_resolve(self.pack_root, abs_path)

    def test_rejects_traversal(self):
        with self.assertRaises(avatar_app.PackError):
            avatar_app.safe_resolve(self.pack_root, "../outside.png")
        with self.assertRaises(avatar_app.PackError):
            avatar_app.safe_resolve(self.pack_root, "images/../outside.png")
        with self.assertRaises(avatar_app.PackError):
            avatar_app.safe_resolve(self.pack_root, "a/../../outside.png")

    def test_rejects_symlink_escaping_pack(self):
        outside = os.path.join(self._tmp.name, "outside.png")
        with open(outside, "w") as f:
            f.write("x")
        real_realpath = os.path.realpath  # capture the original before patching

        def fake_realpath(p):
            if os.path.basename(p) == "link.png":
                return outside  # simulate a symlink that resolves outside the pack
            return real_realpath(p)

        with mock.patch("os.path.realpath", side_effect=fake_realpath):
            with self.assertRaises(avatar_app.PackError):
                avatar_app.safe_resolve(self.pack_root, "images/link.png")


class TestLoadPack(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.pack_dir = os.path.join(self._tmp.name, "pack")

    def tearDown(self):
        self._tmp.cleanup()

    def test_missing_pack_json(self):
        os.makedirs(self.pack_dir, exist_ok=True)
        with self.assertRaises(avatar_app.PackError):
            avatar_app.load_pack(self.pack_dir)

    def test_missing_character_image(self):
        create_valid_pack(self.pack_dir)
        with open(os.path.join(self.pack_dir, "images", "character.png"), "w") as f:
            f.write("not a png")
        with self.assertRaises(avatar_app.PackError):
            avatar_app.load_pack(self.pack_dir)

    def test_missing_hat_image(self):
        create_valid_pack(self.pack_dir)
        os.remove(os.path.join(self.pack_dir, "images", "hat_a.png"))
        with self.assertRaises(avatar_app.PackError):
            avatar_app.load_pack(self.pack_dir)

    def test_bad_schema_version(self):
        create_valid_pack(self.pack_dir)
        with open(os.path.join(self.pack_dir, "pack.json"), "r", encoding="utf-8") as f:
            data = json.load(f)
        data["schema_version"] = 2
        with open(os.path.join(self.pack_dir, "pack.json"), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        with self.assertRaises(avatar_app.PackError):
            avatar_app.load_pack(self.pack_dir)

    def test_invalid_json(self):
        os.makedirs(self.pack_dir, exist_ok=True)
        with open(os.path.join(self.pack_dir, "pack.json"), "w", encoding="utf-8") as f:
            f.write("{ not json")
        with self.assertRaises(avatar_app.PackError):
            avatar_app.load_pack(self.pack_dir)

    def test_valid_pack(self):
        create_valid_pack(self.pack_dir)
        pack = avatar_app.load_pack(self.pack_dir)
        self.assertEqual(pack.canvas_size, [16, 16])
        self.assertEqual(len(pack.character["pixels"]), 8)
        self.assertEqual(len(pack.hats), 1)
        self.assertEqual(pack.hats[0]["id"], "hat-a")


if __name__ == "__main__":
    unittest.main()
