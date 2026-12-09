from pathlib import Path
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import urlopen

from talesdb_preview import make_server


class TestTalesDBPreview(unittest.TestCase):
    def test_serves_only_preview_and_local_assets(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            data = root / '_cdn' / 'avatar-sim'
            data.mkdir(parents=True)
            (data / 'version.json').write_bytes(b'{"stamp": 1}')
            (root / 'compose.js').write_bytes(b'const TW = {};')
            (root / 'private.txt').write_bytes(b'not public')
            with make_server(root) as server:
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()
                host, port = server.server_address
                try:
                    self.assertEqual(host, '127.0.0.1')
                    base = f'http://{host}:{port}'
                    with urlopen(base + '/', timeout=2) as response:
                        self.assertIn("connect-src 'self'", response.headers['Content-Security-Policy'])
                        self.assertIn(b'id="view"', response.read())
                    for url, payload in [('/compose.js', b'const TW = {};'), ('/data/version.json?cg=2', b'{"stamp": 1}')]:
                        with urlopen(base + url, timeout=2) as response:
                            self.assertEqual(response.read(), payload)
                    for url in ('/private.txt', '/data/%2e%2e/%2e%2e/private.txt', '/api/login'):
                        with self.assertRaises(HTTPError) as caught:
                            urlopen(base + url, timeout=2)
                        self.assertEqual(caught.exception.code, 404)
                        caught.exception.close()
                finally:
                    server.shutdown()
                    thread.join(timeout=2)
