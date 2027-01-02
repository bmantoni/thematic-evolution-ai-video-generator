"""A loopback-only review session. No generation, remote media or arbitrary file routes."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
import threading
import webbrowser
from zipfile import BadZipFile


def session(review):
    token = '/' + secrets.token_urlsafe(20) + '/'
    lock = threading.Lock()
    page = Path(__file__).with_suffix('.html').read_bytes()
    files = {token+str(i)+'.png': p for i, p in enumerate(review.files)}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, data, kind='application/json', status=200):
            self.send_response(status)
            self.send_header('Content-Type', kind)
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'private, no-store')
            self.send_header('Referrer-Policy', 'no-referrer')
            self.send_header('Content-Security-Policy',
                             "default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; "
                             "frame-ancestors 'none'; base-uri 'none'")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.headers.get('Host') != host:
                return self.send_error(403)
            if self.path == token:
                self.reply(page, 'text/html; charset=utf-8')
            elif self.path == token+'state':
                self.reply(json.dumps(review.info()).encode())
            elif self.path in files:
                self.reply(files[self.path].read_bytes(), 'image/png')
            else:
                self.send_error(404)

        def do_POST(self):
            if (self.headers.get('Host') != host or self.path != token+'save' or
                    self.headers.get('Origin') != 'http://'+host or
                    self.headers.get_content_type() != 'application/json'):
                return self.send_error(403)
            try:
                size = int(self.headers.get('Content-Length', '0'))
                if not 1 <= size <= 2048:
                    raise ValueError('Invalid request length')
                request = json.loads(self.rfile.read(size))
                with lock:
                    review.save(request['selected'], request['revision'], request.get('stop'))
                    response = review.info()
                self.reply(json.dumps(response).encode())
            except (OSError, ValueError, TypeError, KeyError, BadZipFile) as exc:
                self.reply(json.dumps(dict(error=str(exc))).encode(), status=409)

    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    host = '127.0.0.1:' + str(server.server_port)
    return server, 'http://'+host+token


def serve(review, launch=False):
    server, url = session(review)
    with server:
        print('Review locally (Ctrl+C to close):', url, flush=True)
        if launch:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
