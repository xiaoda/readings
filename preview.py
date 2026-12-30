"""仅在本机预览与 Vercel 相同的 public 目录。"""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlsplit
import os
import re

root = (Path(__file__).resolve().parent / 'public').resolve()
if not (root / 'index.html').is_file():
    raise SystemExit('请先运行 python scripts/build.py')


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        if path.endswith('/'):
            path += 'index.html'
        if re.fullmatch(r'/(?:books/[a-z0-9-]+/)?index\.html', path):
            mime = 'text/html; charset=utf-8'
        elif re.fullmatch(r'/books/[a-z0-9-]+/assets/original\.pdf', path):
            mime = 'application/pdf'
        elif re.fullmatch(r'/books/[a-z0-9-]+/assets/page-[0-9]+\.jpg', path):
            mime = 'image/jpeg'
        else:
            return self.send_error(404)
        file = (root / path[1:]).resolve()
        if not file.is_relative_to(root) or not file.is_file():
            return self.send_error(404)
        data = file.read_bytes()
        self.send_response(200)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(data)

    do_HEAD = do_GET


server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
print(os.getpid(), root, f'http://127.0.0.1:{server.server_port}/', flush=True)
server.serve_forever()
