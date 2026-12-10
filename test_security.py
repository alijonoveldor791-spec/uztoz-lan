import unittest
import hashlib
import http.cookiejar
import socket
import ssl
import threading
import urllib.error
import urllib.request
import json
import server
from bridge import create_bridge
from pairing import key_for, signature, valid_join_code
from werkzeug.security import generate_password_hash


class SecurityTests(unittest.TestCase):
    def setUp(self):
        server.clients.clear()
        server.attempts.clear()
        server.app.config['TESTING'] = True
        server.app.config['JOIN_HASH'] = generate_password_hash('ab1234')
        self.client = server.app.test_client()

    def login(self, role, password, address='127.0.0.1', origin='http://localhost'):
        return self.client.post('/login', data={'role': role, 'pin': password, 'name': 'Test'},
                                headers={'Origin': origin}, environ_overrides={'REMOTE_ADDR': address})

    def test_student_password_does_not_grant_teacher(self):
        self.assertEqual(self.login('Teacher', 'ab1234').status_code, 403)
        self.assertEqual(self.login('Student', 'ab1234').status_code, 302)
        self.assertEqual(self.client.get('/state').json['clients'][0]['role'], 'Student')

    def test_code_length_boundaries(self):
        for code in ('12', 'abc', '1234', 'abc12', 'ab1234'):
            with self.subTest(code=code):
                self.assertTrue(valid_join_code(code))
                server.app.config['JOIN_HASH'] = generate_password_hash(code)
                self.assertEqual(self.login('Student', code).status_code, 302)
        for code in ('', '1', '1234567', 'old-long-password'):
            with self.subTest(code=code):
                self.assertFalse(valid_join_code(code))
                server.app.config['JOIN_HASH'] = generate_password_hash(code)
                self.assertEqual(self.login('Student', code).status_code, 403)
        self.assertEqual(len(server.PIN), 6)

    def test_teacher_is_local_only(self):
        self.assertEqual(self.login('Teacher', server.PIN, '192.168.1.4').status_code, 403)
        self.assertEqual(self.login('Teacher', server.PIN).status_code, 302)

    def test_cross_origin_login_blocked(self):
        self.assertEqual(self.login('Student', 'ab1234', origin='https://evil.example').status_code, 403)

    def test_failed_passwords_are_rate_limited(self):
        for _ in range(5):
            self.assertEqual(self.login('Student', 'wrong').status_code, 403)
        self.assertEqual(self.login('Student', 'ab1234').status_code, 429)

    def test_discovery_authenticates_certificate_and_nonce(self):
        key = key_for('ab1234')
        body = {'nonce': 'one', 'fingerprint': 'certificate'}
        signed = signature(key, body)
        self.assertNotEqual(signed, signature(key, {**body, 'nonce': 'two'}))
        self.assertNotEqual(signed, signature(key, {**body, 'fingerprint': 'fake'}))
        self.assertNotEqual(signed, signature(key_for('wrong-password'), body))

    def test_tls_bridge_autologin_and_rejects_wrong_certificate(self):
        from werkzeug.serving import make_server
        upstream = make_server('127.0.0.1', 0, server.app, threaded=True, ssl_context='adhoc')
        threading.Thread(target=upstream.serve_forever, daemon=True).start()
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        try:
            with socket.create_connection(('127.0.0.1', upstream.server_port)) as raw:
                with context.wrap_socket(raw, server_hostname='localhost') as tls:
                    fingerprint = hashlib.sha256(tls.getpeercert(binary_form=True)).hexdigest()
            for pin, expected in ((fingerprint, 200), ('0' * 64, 502)):
                bridge, url = create_bridge('127.0.0.1', upstream.server_port, pin, 'ab1234')
                threading.Thread(target=bridge.serve_forever, daemon=True).start()
                try:
                    browser = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
                    if expected == 200:
                        with browser.open(url) as response:
                            self.assertEqual(response.status, 200)
                            self.assertIn(b'Student', response.read())
                        base = url.split('/_connect/')[0]
                        with browser.open(base + '/state') as response:
                            self.assertIn(b'Student', response.read())
                        origin = {'Origin': base, 'Content-Type': 'application/json'}
                        with browser.open(urllib.request.Request(base+'/camera/start',data=b'{}',headers=origin)) as response:
                            camera_token = json.load(response)['token']
                        with browser.open(urllib.request.Request(base+'/camera',data=b'\xff\xd8synthetic-camera',
                                headers={**origin,'Content-Type':'image/jpeg','X-Camera-Token':camera_token})) as response:
                            self.assertEqual(response.status,200)
                        self.assertTrue(server.cameras)
                        with browser.open(urllib.request.Request(base+'/camera/stop',data=b'{}',headers=origin)) as response:
                            self.assertEqual(response.status,200)
                    else:
                        with self.assertRaises(urllib.error.HTTPError) as result:
                            browser.open(url)
                        self.assertEqual(result.exception.code, 502)
                finally:
                    bridge.shutdown()
                    bridge.server_close()
        finally:
            upstream.shutdown()
            upstream.server_close()


if __name__ == '__main__':
    unittest.main()
