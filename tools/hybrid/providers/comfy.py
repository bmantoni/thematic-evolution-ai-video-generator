"""Local ComfyUI transport shared by discovery and animation."""
import json
import secrets
from http.client import HTTPConnection


class ComfyClient:
    def __init__(self, port):
        if not 1 <= port <= 65535:
            raise ValueError('Invalid local ComfyUI port')
        self.port = port

    def request(self, path, data=None, content='application/json'):
        conn = HTTPConnection('127.0.0.1', self.port, timeout=45)
        try:
            conn.request('POST' if data else 'GET', '/' + path, body=data,
                         headers={'Content-Type': content})
            res = conn.getresponse()
            body = res.read()
            if res.status != 200:
                raise ValueError(f'Local ComfyUI {res.status}: {body[:400]!r}')
            return body if path.startswith('view?') else json.loads(body)
        finally:
            conn.close()

    def upload(self, png):
        boundary = secrets.token_hex(16)
        name = 'discovery-' + secrets.token_hex(12) + '.png'
        part = (f'--{boundary}\r\nContent-Disposition: form-data; name="image"; '
                f'filename="{name}"\r\nContent-Type: image/png\r\n\r\n').encode()
        data = part + png + f'\r\n--{boundary}--\r\n'.encode()
        return self.request('upload/image', data, 'multipart/form-data; boundary='+boundary)['name']
