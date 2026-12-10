"""Loopback browser bridge with a pinned upstream TLS certificate."""
import hashlib
import http.client
import secrets
import ssl
import socket
from urllib.parse import urlencode

from flask import Flask, Response, abort, request
from werkzeug.serving import make_server


def create_bridge(host, port, fingerprint, join_password=None, on_login=None):
    app = Flask(__name__)
    app.config['MAX_CONTENT_LENGTH'] = 256 * 1024 * 1024
    token = secrets.token_urlsafe(32)
    cookie = 'ustoz_bridge_' + secrets.token_hex(6)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE

    class PinnedConnection(http.client.HTTPSConnection):
        def connect(self):
            super().connect()
            if hashlib.sha256(self.sock.getpeercert(binary_form=True)).hexdigest() != fingerprint:
                self.close()
                raise ssl.SSLError('Teacher certificate mismatch')

    @app.route('/_connect/<value>')
    def connect(value):
        if not secrets.compare_digest(value, token):
            abort(403)
        response = Response(status=302, headers={'Location': '/'})
        if join_password is not None:
            connection = PinnedConnection(host, port, context=context, timeout=15)
            try:
                body = urlencode({'role': 'Student', 'name': socket.gethostname(), 'pin': join_password})
                connection.request('POST', '/login', body=body, headers={
                    'Host': f'{host}:{port}', 'Origin': f'https://{host}:{port}',
                    'Content-Type': 'application/x-www-form-urlencoded'})
                upstream = connection.getresponse()
                upstream.read()
                if upstream.status != 302:
                    return Response('Kirish amalga oshmadi. Student dasturini qayta oching.', status=upstream.status)
                session_cookies = []
                for name, value in upstream.getheaders():
                    if name.lower() == 'set-cookie':
                        response.headers.add(name, value)
                        session_cookies.append(value.split(';', 1)[0])
                if on_login:
                    on_login('; '.join(session_cookies), lambda: PinnedConnection(host, port, context=context, timeout=5))
            except (OSError, http.client.HTTPException):
                return Response('Teacher bilan xavfsiz aloqa uzildi.', status=502)
            finally:
                connection.close()
        response.set_cookie(cookie, token, httponly=True, samesite='Strict')
        response.headers['Referrer-Policy'] = 'no-referrer'
        return response

    @app.route('/', defaults={'path': ''}, methods=['GET', 'POST'])
    @app.route('/<path:path>', methods=['GET', 'POST'])
    def proxy(path):
        if request.host != f'127.0.0.1:{httpd.server_port}':
            abort(403)
        if not secrets.compare_digest(request.cookies.get(cookie, ''), token):
            abort(403)
        if request.method == 'POST' and request.headers.get('Origin') != f'http://{request.host}':
            abort(403)
        connection = PinnedConnection(host, port, context=context, timeout=30)
        headers = {'Host': f'{host}:{port}', 'Origin': f'https://{host}:{port}'}
        for name in ('Content-Type', 'Cookie', 'X-Camera-Token'):
            if name in request.headers:
                headers[name] = request.headers[name]
        # The private bridge token must never leave the local machine.
        headers['Cookie'] = '; '.join(f'{k}={v}' for k, v in request.cookies.items() if k != cookie)
        try:
            target = '/' + path
            if request.query_string:
                target += '?' + request.query_string.decode('ascii')
            connection.request(request.method, target, body=request.get_data(), headers=headers)
            upstream = connection.getresponse()
            response = Response(upstream.read(), status=upstream.status)
            for name, value in upstream.getheaders():
                if name.lower() in ('content-type', 'content-disposition', 'set-cookie', 'location', 'cache-control', 'x-content-type-options', 'x-frame-options'):
                    if name.lower() == 'set-cookie':
                        response.headers.add(name, value)
                    else:
                        response.headers[name] = value
            return response
        except (OSError, http.client.HTTPException):
            return Response('Teacher bilan xavfsiz aloqa uzildi. Student dasturini qayta oching.', status=502)
        finally:
            connection.close()

    httpd = make_server('127.0.0.1', 0, app, threaded=True)
    return httpd, f'http://127.0.0.1:{httpd.server_port}/_connect/{token}'
