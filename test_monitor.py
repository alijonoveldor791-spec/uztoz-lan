import time
import unittest
import hashlib
import http.cookiejar
import socket
import ssl
import threading
import urllib.request

import server
from activity import clean_url
from monitor import EXTENSION_PORT, StudentMonitor
from werkzeug.security import generate_password_hash
from bridge import create_bridge


class ClassroomActivityTests(unittest.TestCase):
    def setUp(self):
        for storage in (server.clients, server.frames, server.activities, server.activity_history, server.attempts):
            storage.clear()
        server.app.config.update(TESTING=True, JOIN_HASH=generate_password_hash('1234'))
        self.teacher = server.app.test_client()
        self.student = server.app.test_client()
        self.other = server.app.test_client()
        self.login(self.teacher, 'Teacher', server.PIN)
        self.login(self.student, 'Student', '1234')
        self.login(self.other, 'Student', '1234')
        with self.student.session_transaction() as session:
            self.uid = session['uid']

    def login(self, client, role, code):
        response = client.post('/login', data={'role': role, 'pin': code, 'name': role}, headers={'Origin': 'http://localhost'})
        self.assertEqual(response.status_code, 302)

    def post(self, client, path, **kwargs):
        return client.post(path, headers={'Origin': 'http://localhost'}, **kwargs)

    def test_only_teacher_sees_student_activity_and_screen(self):
        details = {'enabled': True, 'app': 'chrome.exe', 'title': 'Dars',
                   'url': 'https://user:password@example.com/lesson?token=private#secret'}
        self.assertEqual(self.post(self.student, '/activity', json=details).status_code, 200)
        self.assertEqual(self.post(self.student, '/frame', data=b'\xff\xd8test').status_code, 200)
        card = next(c for c in self.teacher.get('/state').json['students'] if c['id'] == self.uid)
        self.assertTrue(card['sharing'])
        self.assertEqual(card['activity']['app'], 'chrome.exe')
        self.assertEqual(card['activity']['url'], 'https://example.com/lesson')
        self.assertEqual(self.teacher.get('/frame/' + self.uid).status_code, 200)
        self.assertNotIn('students', self.other.get('/state').json)
        self.assertEqual(self.other.get('/frame/' + self.uid).status_code, 404)
        self.assertEqual(self.post(self.teacher, '/activity', json=details).status_code, 403)

    def test_stop_and_stale_data_are_not_shown_as_live(self):
        self.post(self.student, '/activity', json={'enabled': True, 'app': 'notepad.exe'})
        self.post(self.student, '/frame', data=b'\xff\xd8test')
        server.activities[self.uid]['at'] -= 9
        stamp, data = server.frames[self.uid]
        server.frames[self.uid] = (stamp - 6, data)
        card = next(c for c in self.teacher.get('/state').json['students'] if c['id'] == self.uid)
        self.assertFalse(card['activity']['enabled'])
        self.assertFalse(card['sharing'])
        self.post(self.student, '/activity', json={'enabled': False})
        self.assertNotIn(self.uid, server.frames)
        self.assertEqual(self.teacher.get('/frame/' + self.uid).status_code, 404)

    def test_history_is_bounded_and_deduplicated(self):
        for index in range(55):
            payload = {'enabled': True, 'app': 'chrome.exe', 'title': str(index), 'url': f'https://example.com/{index}'}
            self.post(self.student, '/activity', json=payload)
        self.post(self.student, '/activity', json=payload)
        self.assertEqual(len(server.activity_history[self.uid]), 50)
        self.assertEqual(server.activity_history[self.uid][0]['title'], '5')
        self.assertEqual(self.post(self.student, '/activity', json={'enabled': 'false'}).status_code, 400)

    def test_url_validation(self):
        for url in ('javascript:alert(1)', 'file:///C:/private.txt', 'chrome://settings', 'https://[invalid', 'https://x:bad/', None):
            self.assertEqual(clean_url(url), '')
        self.assertEqual(clean_url('https://example.com/path?q=secret#fragment'), 'https://example.com/path')


class StudentMonitorTests(unittest.TestCase):
    def setUp(self):
        self.captures = []
        self.monitor = StudentMonitor(capture=lambda: self.captures.append(True),
            foreground=lambda: {'app': 'chrome.exe', 'title': 'Dars'})

    def tearDown(self):
        self.monitor.close()
        self.monitor.thread.join(timeout=2)

    def test_monitor_starts_disabled_and_extension_requires_token(self):
        self.assertFalse(self.monitor.enabled)
        app = self.monitor.create_extension_app().test_client()
        data = {'browser': 'chrome', 'url': 'https://example.com/lesson?password=x'}
        base = f'http://127.0.0.1:{EXTENSION_PORT}'
        self.assertEqual(app.post('/browser-activity', base_url=base, json=data).status_code, 403)
        headers = {'Authorization': 'Bearer ' + self.monitor.token}
        self.assertEqual(app.post('/browser-activity', base_url=base, json=data, headers=headers).status_code, 409)
        self.assertEqual(self.captures, [])
        self.monitor.start()
        self.assertEqual(app.post('/browser-activity', base_url=base, json=data, headers=headers).status_code, 200)
        self.assertEqual(self.monitor.current_activity()['url'], 'https://example.com/lesson')
        self.monitor.stop()
        self.assertEqual(self.monitor.browser_events, {})
        self.assertEqual(app.post('/browser-activity', base_url=base, json=data, headers=headers).status_code, 409)

    def test_foreground_browser_and_freshness_must_match(self):
        self.monitor.start()
        self.monitor.browser_activity({'browser': 'edge', 'url': 'https://edge.example/'})
        self.assertEqual(self.monitor.current_activity()['url'], '')
        self.monitor.browser_activity({'browser': 'chrome', 'url': 'https://chrome.example/'})
        self.assertEqual(self.monitor.current_activity()['url'], 'https://chrome.example/')
        with self.monitor.lock:
            self.monitor.browser_events['chrome']['at'] = time.monotonic() - 76
        self.assertEqual(self.monitor.current_activity()['url'], '')


class NativeSharingIntegrationTests(unittest.TestCase):
    def test_pinned_session_sends_fake_screen_and_stop_clears_it(self):
        from werkzeug.serving import make_server
        server.clients.clear()
        server.frames.clear()
        server.activities.clear()
        server.attempts.clear()
        server.app.config.update(TESTING=True, JOIN_HASH=generate_password_hash('1234'))
        upstream = make_server('127.0.0.1', 0, server.app, threaded=True, ssl_context='adhoc')
        threading.Thread(target=upstream.serve_forever, daemon=True).start()
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        bridge = None
        captures = []

        def capture():
            captures.append(True)
            return b'\xff\xd8synthetic-test-screen'

        monitor = StudentMonitor(capture=capture, foreground=lambda: {'app': 'notepad.exe', 'title': 'Test lesson'})
        try:
            with socket.create_connection(('127.0.0.1', upstream.server_port)) as raw:
                with context.wrap_socket(raw, server_hostname='localhost') as tls:
                    fingerprint = hashlib.sha256(tls.getpeercert(binary_form=True)).hexdigest()
            bridge, url = create_bridge('127.0.0.1', upstream.server_port, fingerprint,
                                        join_password='1234', on_login=monitor.attach_session)
            threading.Thread(target=bridge.serve_forever, daemon=True).start()
            browser = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
            with browser.open(url) as response:
                self.assertEqual(response.status, 200)
            self.assertEqual(captures, [])
            monitor.start()
            deadline = time.monotonic() + 5
            while not server.frames and time.monotonic() < deadline:
                threading.Event().wait(0.05)
            self.assertTrue(server.frames)
            uid = next(iter(server.frames))
            self.assertEqual(server.activities[uid]['app'], 'notepad.exe')
            self.assertEqual(server.frames[uid][1], b'\xff\xd8synthetic-test-screen')
            monitor.stop()
            deadline = time.monotonic() + 5
            while server.frames and time.monotonic() < deadline:
                threading.Event().wait(0.05)
            self.assertFalse(server.frames)
            self.assertFalse(server.activities[uid]['enabled'])
        finally:
            monitor.close()
            if bridge:
                bridge.shutdown()
                bridge.server_close()
            upstream.shutdown()
            upstream.server_close()


if __name__ == '__main__':
    unittest.main()
