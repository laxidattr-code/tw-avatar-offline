import socket
import tempfile
import tkinter as tk
import unittest
from unittest.mock import patch

from avatar_app import AvatarApp


class TestAvatarWindow(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.addCleanup(self.root.destroy)
        self.root.withdraw()
        for name in ('create_connection', 'getaddrinfo', 'socket'):
            guard = patch.object(socket, name, side_effect=AssertionError('Unexpected network access'))
            guard.start()
            self.addCleanup(guard.stop)
        self.app = AvatarApp(self.root)

    def image_pixels(self):
        items = self.app.canvas.find_all()
        self.assertEqual(len(items), 1)
        image = self.app.canvas.itemcget(items[0], 'image')
        original_drawn_image = self.app._image
        self.assertEqual(str(original_drawn_image), image)
        w, h = original_drawn_image.width(), original_drawn_image.height()
        return tuple(original_drawn_image.get(x, y) for y in range(h) for x in range(w))

    def test_switches_two_hats_and_returns_to_character(self):
        self.assertEqual(len(self.app.hat_buttons), 3)
        initial = self.image_pixels()
        self.app.hat_buttons[1].invoke()
        hat_a = self.image_pixels()
        self.app.hat_buttons[2].invoke()
        hat_b = self.image_pixels()
        self.app.hat_buttons[0].invoke()
        self.assertEqual(len({initial, hat_a, hat_b}), 3)
        self.assertEqual(self.image_pixels(), initial)

    def test_invalid_import_keeps_the_existing_preview(self):
        self.app.hat_buttons[1].invoke()
        before = self.image_pixels()
        with tempfile.TemporaryDirectory() as empty_pack:
            self.app.set_pack_path(empty_pack)
        self.assertIn('pack.json', self.app.status.cget('text'))
        self.assertEqual(self.image_pixels(), before)
        self.assertEqual(len(self.app.hat_buttons), 3)
