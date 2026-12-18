from testing.base_test import BaseTestCase
from app import db, User

class TestUserRoutes(BaseTestCase):
    def setUp(self):
        super().setUp()
        user = User(username="user1", email="user1@test.com", password="123456", kyc_status="Verified")
        db.session.add(user)
        db.session.commit()

    def login_user(self):
        with self.client as c:
            c.post('/login', data={'username': 'user1', 'password': '123456'}, follow_redirects=True)
            return c

    def test_dashboard_authenticated(self):
        c = self.login_user()
        resp = c.get('/dashboard', follow_redirects=True)
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'Dashboard', resp.data)

    def test_kyc_upload_page(self):
        c = self.login_user()
        resp = c.get('/kyc-upload', follow_redirects=True)
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'KYC', resp.data)