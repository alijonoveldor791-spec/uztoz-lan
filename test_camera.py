import unittest
import server
from werkzeug.security import generate_password_hash


class CameraSharingTests(unittest.TestCase):
    def setUp(self):
        for storage in (server.clients,server.frames,server.activities,server.activity_history,server.attempts,server.cameras,server.camera_tokens):
            storage.clear()
        server.app.config.update(TESTING=True, JOIN_HASH=generate_password_hash('1234'))
        self.student = server.app.test_client()
        self.teacher = server.app.test_client()
        self.other = server.app.test_client()
        for client, role, code in ((self.student,'Student','1234'),(self.teacher,'Teacher',server.PIN),(self.other,'Student','1234')):
            self.assertEqual(self.post(client,'/login',data={'role':role,'pin':code,'name':'PC-01'}).status_code,302)
        with self.student.session_transaction() as session:
            self.uid = session['uid']

    def post(self, client, path, **kwargs):
        headers = {'Origin':'http://localhost', **kwargs.pop('headers',{})}
        return client.post(path,headers=headers,**kwargs)

    def image(self, token, data=b'\xff\xd8synthetic-camera'):
        return self.post(self.student,'/camera',data=data,headers={'X-Camera-Token':token})

    def test_camera_is_off_until_student_starts_and_only_teacher_can_view(self):
        self.assertEqual(self.image('invalid').status_code,403)
        self.assertFalse(self.teacher.get('/state').json['students'][0]['camera'])
        self.assertEqual(self.post(self.teacher,'/camera/start').status_code,403)
        token = self.post(self.student,'/camera/start').json['token']
        self.assertEqual(self.image(token).status_code,200)
        self.assertEqual(self.teacher.get('/camera/'+self.uid).status_code,200)
        self.assertEqual(self.other.get('/camera/'+self.uid).status_code,404)
        self.assertEqual(server.app.test_client().get('/camera/'+self.uid).status_code,401)
        self.assertNotIn('students',self.other.get('/state').json)

    def test_stop_rejects_inflight_uploads_and_restart_changes_token(self):
        token = self.post(self.student,'/camera/start').json['token']
        self.image(token)
        self.post(self.student,'/camera/stop')
        self.assertNotIn(self.uid,server.cameras)
        self.assertEqual(self.image(token).status_code,403)
        self.assertEqual(self.teacher.get('/camera/'+self.uid).status_code,404)
        next_token = self.post(self.student,'/camera/start').json['token']
        self.assertNotEqual(next_token,token)
        self.assertEqual(self.image(token).status_code,403)
        self.assertEqual(self.image(next_token).status_code,200)

    def test_expiry_limits_and_logout_cleanup(self):
        token = self.post(self.student,'/camera/start').json['token']
        self.assertEqual(self.image(token,b'not-an-image').status_code,400)
        self.assertEqual(self.image(token,b'\xff\xd8'+b'x'*500000).status_code,413)
        self.image(token)
        at, data = server.cameras[self.uid]
        server.cameras[self.uid] = (at-6,data)
        self.assertEqual(self.teacher.get('/camera/'+self.uid).status_code,404)
        self.assertFalse(next(s for s in self.teacher.get('/state').json['students'] if s['id']==self.uid)['camera'])
        self.student.get('/logout')
        self.assertNotIn(self.uid,server.cameras)
        self.assertNotIn(self.uid,server.camera_tokens)

    def test_student_name_is_self_reported_and_bounded(self):
        self.assertEqual(self.post(self.student,'/student-name',json={'name':'Ali Valiyev'}).status_code,200)
        card = next(s for s in self.teacher.get('/state').json['students'] if s['id']==self.uid)
        self.assertEqual(card['display_name'],'Ali Valiyev')
        self.assertEqual(card['name'],'PC-01')
        self.assertNotIn('identity_verified',card)
        self.assertEqual(self.post(self.student,'/student-name',json={'name':' '}).status_code,400)
        self.assertEqual(self.post(self.student,'/student-name',json={'name':'a'*81}).status_code,400)


if __name__ == '__main__':
    unittest.main()
