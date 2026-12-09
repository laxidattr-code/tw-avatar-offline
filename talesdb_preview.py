"""Open the Japanese TalesDB rendering preview using a local asset folder."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import mimetypes
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
from urllib.parse import unquote, urlsplit
import webbrowser

HERE = Path(__file__).resolve().parent
DEFAULT_ASSETS = HERE.parent / 'talesdb-local-assets'
STATIC = {'/': 'index.html', '/preview.js': 'preview.js', '/preview.css': 'preview.css'}
CSP = "default-src 'none'; script-src 'self'; connect-src 'self'; img-src 'self' data:; style-src 'self'; base-uri 'none'; frame-ancestors 'none'"


def make_server(asset_root, port=0):
    asset_root = Path(asset_root).resolve()
    data_root = asset_root / '_cdn' / 'avatar-sim'

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            host, port = self.server.server_address
            if self.headers.get('Host') != f'{host}:{port}':
                self.send_error(404)
                return
            route = unquote(urlsplit(self.path).path)
            if route in STATIC:
                path, allowed = HERE / 'preview' / STATIC[route], HERE / 'preview'
            elif route == '/compose.js':
                path, allowed = asset_root / 'compose.js', asset_root
            elif route.startswith('/data/'):
                name = route.removeprefix('/data/')
                if not re.fullmatch(r'[a-zA-Z0-9_./-]+', name) or '..' in PurePosixPath(name).parts or name.startswith('/'):
                    self.send_error(404)
                    return
                path, allowed = data_root / name, data_root
            else:
                self.send_error(404)
                return
            try:
                path = path.resolve()
                if not path.is_relative_to(allowed) or not path.is_file():
                    self.send_error(404)
                    return
                payload = path.read_bytes()
            except (OSError, RuntimeError):
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header('Content-Type', mimetypes.guess_type(path.name)[0] or 'application/octet-stream')
            self.send_header('Content-Security-Policy', CSP)
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Content-Length', str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

    return ThreadingHTTPServer(('127.0.0.1', port), Handler)


def open_window(url):
    for var in ('PROGRAMFILES', 'PROGRAMFILES(X86)', 'LOCALAPPDATA'):
        base = os.environ.get(var)
        if not base:
            continue
        for relative in ('Google/Chrome/Application/chrome.exe', 'Microsoft/Edge/Application/msedge.exe'):
            browser = Path(base) / relative
            if browser.is_file():
                subprocess.Popen([str(browser), f'--app={url}'])
                return
    webbrowser.open(url)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, default=DEFAULT_ASSETS)
    parser.add_argument('--no-launch', action='store_true')
    parser.add_argument('--port', type=int, default=0)
    args = parser.parse_args()
    assets = args.assets.resolve()
    if not (assets / 'compose.js').is_file() or not (assets / '_cdn/avatar-sim/boot.json').is_file():
        parser.error(f'ローカル素材または描画エンジンがありません: {assets}')
    with make_server(assets, args.port) as server:
        host, port = server.server_address
        url = f'http://{host}:{port}/'
        print(f'TWプレビュー: {url}  (終了: Ctrl+C)', flush=True)
        if not args.no_launch:
            open_window(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    main()
