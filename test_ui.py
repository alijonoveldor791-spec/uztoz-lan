"""Optional browser checks: pip install playwright; playwright install chromium."""
import io
import re
from pathlib import Path
import tempfile
import time
import unittest
from PIL import Image
from flask import render_template_string
import server
from monitor import StudentMonitor


class TeacherDashboardTests(unittest.TestCase):
    def test_student_camera_requires_click_and_stops_tracks(self):
        try:
            from playwright.sync_api import sync_playwright, expect
        except ImportError:
            self.skipTest('Optional playwright package is not installed')
        with server.app.test_request_context('/'):
            html = render_template_string(server.HTML,role='Student',name='PC-01',uid='student1')
        images, starts, stops = [], [], []
        with sync_playwright() as playwright:
            try:
                browser = playwright.chromium.launch(headless=True,channel='chromium',args=['--use-fake-device-for-media-stream'])
            except Exception as exc:
                if "Executable doesn't exist" in str(exc):
                    self.skipTest('Optional Chromium browser is not installed')
                raise
            context = browser.new_context(permissions=['camera'])
            page = context.new_page()

            def route(route):
                path = route.request.url.split('127.0.0.1:38770',1)[1]
                if path == '/':route.fulfill(body=html,content_type='text/html; charset=utf-8')
                elif path == '/state':route.fulfill(json={'clients':[],'messages':[],'screens':[]})
                elif path == '/camera/start':starts.append(True);route.fulfill(json={'token':'camera-test-token'})
                elif path == '/camera':images.append(route.request);route.fulfill(json={'ok':True})
                elif path == '/camera/stop':stops.append(True);route.fulfill(json={'ok':True})
                else:route.fulfill(status=404)

            page.route('http://127.0.0.1:38770/**',route)
            try:
                page.goto('http://127.0.0.1:38770/')
                expect(page.locator('#camera-preview')).not_to_be_visible()
                self.assertEqual(starts,[])
                self.assertEqual(images,[])
                page.get_by_role('button',name='Kamerani ulashish',exact=True).click()
                expect(page.locator('#camera-status')).to_contain_text('Kamera Teacher’ga ulashilmoqda')
                expect(page.locator('#camera-preview')).to_be_visible()
                deadline = time.monotonic()+6
                while not images and time.monotonic()<deadline:page.wait_for_timeout(100)
                self.assertTrue(images)
                self.assertEqual(images[0].headers['x-camera-token'],'camera-test-token')
                self.assertTrue(images[0].post_data_buffer.startswith(b'\xff\xd8'))
                page.evaluate('window.testCameraTracks = document.getElementById("camera-preview").srcObject.getTracks()')
                page.get_by_role('button',name='Kamerani to‘xtatish',exact=True).click()
                expect(page.locator('#camera-preview')).not_to_be_visible()
                expect(page.locator('#camera-status')).to_have_text('Kamera o‘chirilgan')
                self.assertTrue(page.evaluate('window.testCameraTracks.every(track => track.readyState === "ended")'))
                total = len(images)
                page.wait_for_timeout(1700)
                self.assertEqual(len(images),total)
                self.assertTrue(stops)
                page.evaluate("() => { navigator.mediaDevices.getUserMedia = async () => { throw new DOMException('denied', 'NotAllowedError'); }; }")
                page.get_by_role('button',name='Kamerani ulashish',exact=True).click()
                expect(page.locator('#camera-status')).to_have_text('Kamera ruxsati berilmadi.')
                self.assertEqual(len(starts),1)
            finally:
                browser.close()

    def test_browser_extension_reports_active_url_to_local_student(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest('Optional playwright package is not installed')
        monitor = StudentMonitor(capture=lambda: b'', foreground=lambda: {'app': 'chrome.exe', 'title': 'Dars'})
        context = None
        try:
            monitor.serve_extension()
            monitor.start()
            extension = str(Path(__file__).parent.joinpath('browser-extension').resolve())
            with tempfile.TemporaryDirectory(prefix='ustoz-browser-test-') as profile, sync_playwright() as playwright:
                try:
                    context = playwright.chromium.launch_persistent_context(profile, headless=True, channel='chromium',
                        args=[f'--disable-extensions-except={extension}', f'--load-extension={extension}'])
                except Exception as exc:
                    if "Executable doesn't exist" in str(exc):
                        self.skipTest('Optional Chromium browser is not installed')
                    raise
                try:
                    worker = context.service_workers[0] if context.service_workers else context.wait_for_event('serviceworker')
                    worker.evaluate('(token) => chrome.storage.local.set({token})', monitor.token)
                    page = context.new_page()
                    page.route('https://example.com/**', lambda route: route.fulfill(body='<title>Dars</title><h1>Dars</h1>', content_type='text/html'))
                    page.goto('https://example.com/lesson?token=private#fragment')
                    page.bring_to_front()
                    worker.evaluate('report()')
                    deadline = time.monotonic() + 5
                    while monitor.current_activity()['url'] != 'https://example.com/lesson' and time.monotonic() < deadline:
                        page.wait_for_timeout(100)
                    self.assertEqual(monitor.current_activity()['url'], 'https://example.com/lesson')
                finally:
                    context.close()
                    context = None
        finally:
            if context:
                context.close()
            monitor.close()

    def test_hover_details_live_refresh_and_large_preview(self):
        try:
            from playwright.sync_api import sync_playwright, expect
        except ImportError:
            self.skipTest('Optional playwright package is not installed')
        with server.app.test_request_context('/'):
            html = render_template_string(server.HTML, role='Teacher', name='Ustoz', uid='teacher')
        image = io.BytesIO()
        Image.new('RGB', (960, 540), '#174fa4').save(image, format='JPEG')
        fixture = {'clients': [], 'messages': [], 'screens': [], 'students': [{
            'id': 'student1', 'name': 'PC-01', 'sharing': True, 'camera': True, 'display_name': 'Ali Valiyev',
            'activity': {'enabled': True, 'app': 'chrome.exe', 'title': 'Matematika', 'url': 'https://example.com/lesson'},
            'history': [{'at': 1, 'app': 'notepad.exe', 'title': 'Dars rejasi', 'url': ''}]
        }]}
        with sync_playwright() as playwright:
            try:
                browser = playwright.chromium.launch(headless=True, channel='chromium')
            except Exception as exc:
                if "Executable doesn't exist" in str(exc):
                    self.skipTest('Optional Chromium browser is not installed')
                raise
            page = browser.new_page(viewport={'width': 1280, 'height': 1000})
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))

            def route(request):
                path = request.request.url.split('ustoz.test', 1)[1]
                if path == '/':
                    request.fulfill(body=html, content_type='text/html; charset=utf-8')
                elif path == '/state':
                    request.fulfill(json=fixture)
                elif path.startswith(('/frame/','/camera/')):
                    request.fulfill(body=image.getvalue(), content_type='image/jpeg')
                else:
                    request.fulfill(status=404)

            page.route('http://ustoz.test/**', route)
            try:
                page.goto('http://ustoz.test/')
                card = page.locator('.student-card')
                expect(card).to_have_count(1)
                expect(card.locator('.details')).not_to_be_visible()
                expect(card.locator('img')).to_be_visible()
                expect(card.locator('.placeholder')).not_to_be_visible()
                card.hover()
                expect(card.locator('.details')).to_be_visible()
                expect(card.locator('.details')).to_contain_text('chrome.exe')
                expect(card.locator('.details a')).to_have_attribute('href', 'https://example.com/lesson')
                expect(card.locator('.history')).to_contain_text('notepad.exe')
                card.evaluate('(element) => {element.dataset.stable = "yes";}')
                fixture['students'][0]['activity']['title'] = 'Yangilangan dars'
                expect(card.locator('.details')).to_contain_text('Yangilangan dars', timeout=5000)
                expect(card).to_have_attribute('data-stable', 'yes')
                card.locator('.card-head').click()
                expect(page.locator('#detail-dialog')).to_be_visible()
                expect(page.locator('#detail-info')).to_contain_text('Yangilangan dars')
                page.get_by_role('button', name='Yopish', exact=True).click()
                card.get_by_role('button',name='PC-01 kamerasini ochish',exact=True).click()
                expect(page.locator('#detail-dialog')).to_be_visible()
                expect(page.locator('#detail-name')).to_have_text('Ali Valiyev — Kamera')
                expect(page.locator('#detail-screen')).to_have_attribute('src',re.compile('/camera/student1'))
                expect(page.locator('#detail-info')).to_contain_text('shaxs avtomatik tasdiqlanmagan')
                fixture['students'][0]['camera'] = False
                expect(page.locator('#detail-media-status')).to_have_text('Student kamerani ulashmayapti',timeout=5000)
                expect(page.locator('#detail-screen')).not_to_be_visible()
                page.get_by_role('button',name='Yopish',exact=True).click()
                fixture['students'][0]['sharing'] = False
                fixture['students'][0]['activity'] = {'enabled': False}
                expect(card.locator('.placeholder')).to_be_visible(timeout=5000)
                expect(card.locator('img')).not_to_be_visible()
                self.assertEqual(errors, [])
            finally:
                browser.close()


if __name__ == '__main__':
    unittest.main()
