from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
import os
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path not in ('/','/index.html'):return self.send_error(404)
        data=Path('index.html').read_bytes()
        self.send_response(200)
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)
server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
print(os.getpid(),Path.cwd(),server.server_port,flush=True)
server.serve_forever()
