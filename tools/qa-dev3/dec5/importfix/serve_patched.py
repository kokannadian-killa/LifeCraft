"""Local reverse proxy: serves https://dev3.lifecraft.world/ unchanged except app.js, which gets import-validation.diff applied.
Lets tests-save-import.py check the proposed fix without deploying anything. Usage: python3 serve_patched.py [PORT]  (0/omitted = free port, printed)"""
import http.server, subprocess, sys, tempfile, urllib.request, os
UP = 'https://dev3.lifecraft.world'; HERE = os.path.dirname(os.path.abspath(__file__))
def patched_app():
    src = urllib.request.urlopen(urllib.request.Request(UP + '/app.js', headers={'User-Agent': 'qa'}), timeout=60).read()
    with tempfile.TemporaryDirectory() as d:
        open(d + '/app.js', 'wb').write(src)
        r = subprocess.run(['patch', '-s', '-p0', d + '/app.js', os.path.join(HERE, 'import-validation.diff')], capture_output=True, text=True)
        if r.returncode: raise SystemExit('patch failed: ' + r.stdout + r.stderr)
        return open(d + '/app.js', 'rb').read()
APP = patched_app()
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path.split('?')[0] == '/app.js': body, ct = APP, 'text/javascript'; code = 200
        else:
            try: r = urllib.request.urlopen(urllib.request.Request(UP + self.path, headers={'User-Agent': 'qa'}), timeout=60); body, ct, code = r.read(), r.headers.get('Content-Type', 'application/octet-stream'), 200
            except urllib.error.HTTPError as e: body, ct, code = e.read(), e.headers.get('Content-Type', 'text/plain'), e.code
        self.send_response(code); self.send_header('Content-Type', ct); self.send_header('Content-Length', str(len(body))); self.send_header('Cache-Control', 'no-store'); self.end_headers(); self.wfile.write(body)
srv = http.server.ThreadingHTTPServer(('127.0.0.1', int(sys.argv[1]) if len(sys.argv) > 1 else 0), H)
print('PORT', srv.server_address[1], flush=True); srv.serve_forever()
