"""Lily perf: static server for a web root + /api/osm proxied to the live worker (threaded), so local loads see the
same map-data path as lifecraft.world. Usage: python tools/perf/serve_with_osm.py <root> <port> [upstream]"""
import sys, urllib.request, functools
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
root, port = sys.argv[1], int(sys.argv[2]); UP = sys.argv[3] if len(sys.argv) > 3 else 'https://lifecraft.world'
class H(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path.startswith('/api/osm'):
            try:
                with urllib.request.urlopen(urllib.request.Request(UP + self.path, headers={'User-Agent': 'lc-perf'}), timeout=60) as f:
                    b = f.read(); self.send_response(f.status); self.send_header('Content-Type', f.headers.get('Content-Type', 'application/json')); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
            except Exception as e: self.send_response(502); self.end_headers()
            return
        return super().do_GET()
ThreadingHTTPServer(('', port), functools.partial(H, directory=root)).serve_forever()
