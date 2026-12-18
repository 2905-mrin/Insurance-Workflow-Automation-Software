# testing/tests/test_dashboard_and_logout.py
import unittest
from app import app, db, User
from testing.base_test import BaseTestCase

class TestDashboardAndLogout(BaseTestCase):

    def setUp(self):
        super().setUp()
        self.client = app.test_client()

        self.user = User(username="dashuser", email="dash@mail.com", password="123456", kyc_status="Verified")
        db.session.add(self.user)
        db.session.commit()

    def test_index_redirects_to_login(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login', response.location)

    def test_dashboard_requires_login(self):
        response = self.client.get('/dashboard', follow_redirects=True)
        self.assertIn(b'Please login first', response.data)

    def test_dashboard_logged_in_user(self):
        with self.client.session_transaction() as sess:
            sess['user_id'] = self.user.id

        response = self.client.get('/dashboard')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Dashboard', response.data)

    def test_logout_clears_session(self):
        with self.client.session_transaction() as sess:
            sess['user_id'] = self.user.id

        response = self.client.get('/logout', follow_redirects=True)
        self.assertIn(b'You have been logged out', response.data)