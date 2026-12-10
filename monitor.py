"""Visible, opt-in Student desktop sharing and foreground application metadata."""
import ctypes
from ctypes import wintypes
import io
import json
import os
from pathlib import PureWindowsPath
import secrets
import threading
import time

from flask import Flask, abort, request
from werkzeug.serving import make_server

from activity import BROWSERS, clean_url

EXTENSION_PORT = 38766


def foreground_window():
    if os.name != 'nt':
        return {'app': '', 'title': ''}
    user32 = ctypes.WinDLL('user32', use_last_error=True)
    kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return {'app': '', 'title': ''}
    title = ctypes.create_unicode_buffer(min(user32.GetWindowTextLengthW(hwnd) + 1, 1024))
    user32.GetWindowTextW(hwnd, title, len(title))
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    handle = kernel32.OpenProcess(0x1000, False, pid.value)
    app = ''
    if handle:
        try:
            path = ctypes.create_unicode_buffer(32768)
            size = wintypes.DWORD(len(path))
            if kernel32.QueryFullProcessImageNameW(handle, 0, path, ctypes.byref(size)):
                app = PureWindowsPath(path.value).name
        finally:
            kernel32.CloseHandle(handle)
    return {'app': app, 'title': title.value[:300]}


def capture_screen():
    from PIL import ImageGrab
    image = ImageGrab.grab()  # Primary display; no screenshots are saved to disk.
    try:
        image.thumbnail((960, 540))
        output = io.BytesIO()
        image.convert('RGB').save(output, format='JPEG', quality=55)
        return output.getvalue()
    finally:
        image.close()


class StudentMonitor:
    def __init__(self, on_status=lambda message: None, capture=capture_screen, foreground=foreground_window):
        self.on_status = on_status
        self.capture = capture
        self.foreground = foreground
        self.enabled = False
        self.token = secrets.token_urlsafe(32)
        self.lock = threading.Lock()
        self.wake = threading.Event()
        self.closed = threading.Event()
        self.cookie = ''
        self.connection_factory = None
        self.browser_events = {}
        self.extension_server = None
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def attach_session(self, cookie, connection_factory):
        with self.lock:
            self.cookie, self.connection_factory = cookie, connection_factory
        self.wake.set()

    def start(self):
        with self.lock:
            self.enabled = True
        self.wake.set()

    def stop(self):
        with self.lock:
            self.enabled = False
            self.browser_events.clear()
        self.wake.set()

    def browser_activity(self, data):
        with self.lock:
            if not self.enabled:
                return False
            browser = data.get('browser')
            if browser not in set(BROWSERS.values()):
                return False
            self.browser_events[browser] = {'url': clean_url(data.get('url')), 'at': time.monotonic()}
        self.wake.set()
        return True

    def current_activity(self):
        current = self.foreground()
        browser = BROWSERS.get(current['app'].lower())
        current.update(url='', url_status='Brauzer faol emas')
        if browser:
            with self.lock:
                event = dict(self.browser_events.get(browser, {}))
            if time.monotonic() - event.get('at', 0) < 75:
                current.update(url=event.get('url', ''), url_status='Kengaytma orqali')
            else:
                current['url_status'] = 'Havola uchun brauzer kengaytmasini ulang'
        return current

    def _post(self, path, body, content_type):
        with self.lock:
            factory, cookie = self.connection_factory, self.cookie
        if factory is None or not cookie:
            return False
        connection = factory()
        connection.timeout = 5
        try:
            host = f'{connection.host}:{connection.port}'
            connection.request('POST', path, body=body, headers={
                'Host': host, 'Origin': 'https://' + host,
                'Cookie': cookie, 'Content-Type': content_type})
            response = connection.getresponse()
            response.read()
            if response.status != 200:
                raise RuntimeError('Teacher sessiyasi uzildi. Student oynasida sinfni qayta oching.')
            return True
        finally:
            connection.close()

    def _run(self):
        last_disabled_cookie = None
        while not self.closed.is_set():
            self.wake.clear()
            with self.lock:
                enabled, cookie = self.enabled, self.cookie
            try:
                if not enabled:
                    if cookie:
                        if last_disabled_cookie != cookie:
                            if self._post('/activity', b'{"enabled":false}', 'application/json'):
                                last_disabled_cookie = cookie
                        else:
                            self._post('/heartbeat', b'{}', 'application/json')
                    self.on_status('Ulashish o‘chirilgan')
                else:
                    last_disabled_cookie = None
                    details = self.current_activity()
                    payload = json.dumps({'enabled': True, **details}).encode()
                    if self._post('/activity', payload, 'application/json'):
                        image = self.capture()
                        with self.lock:
                            still_enabled = self.enabled
                        if still_enabled and self._post('/frame', image, 'image/jpeg'):
                            self.on_status('● Ekran va faol dastur Teacher’ga ulashilmoqda')
            except Exception:
                self.on_status('Aloqa yoki ekran olishda xato. Teacher va Student sessiyasini tekshiring.')
            self.wake.wait(2)
        try:
            self._post('/activity', b'{"enabled":false}', 'application/json')
        except Exception:
            pass

    def close(self):
        self.stop()
        self.closed.set()
        self.wake.set()
        self.thread.join(timeout=1)
        if self.extension_server:
            self.extension_server.shutdown()
            self.extension_server.server_close()

    def create_extension_app(self):
        app = Flask('ustoz_browser_activity')
        app.config['MAX_CONTENT_LENGTH'] = 8192

        @app.before_request
        def authenticate():
            if request.host != f'127.0.0.1:{EXTENSION_PORT}':
                abort(403)
            if not secrets.compare_digest(request.headers.get('Authorization', ''), 'Bearer ' + self.token):
                abort(403)

        @app.post('/browser-activity')
        def receive():
            data = request.get_json()
            if not isinstance(data, dict):
                abort(400)
            if not self.browser_activity(data):
                return {'enabled': False}, 409
            return {'enabled': True}

        return app

    def serve_extension(self):
        self.extension_server = make_server('127.0.0.1', EXTENSION_PORT, self.create_extension_app(), threaded=True)
        threading.Thread(target=self.extension_server.serve_forever, daemon=True).start()
