# testing/tests/test_admin_user_management.py
import unittest
from app import app, db, Admin, User
from testing.base_test import BaseTestCase

class TestAdminUserManagement(BaseTestCase):

    def setUp(self):
        super().setUp()
        self.client = app.test_client()
        self.admin = Admin(username="adminx", password="admin123")
        db.session.add(self.admin)
        db.session.commit()

        self.user = User(username="testu", email="testu@mail.com", password="123456")
        db.session.add(self.user)
        db.session.commit()

        with self.client.session_transaction() as sess:
            sess['admin_id'] = self.admin.id

    def test_suspend_user(self):
        response = self.client.post(f'/admin/user/{self.user.id}/suspend', follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'User suspended', response.data)
        db.session.refresh(self.user)
        self.assertFalse(self.user.active)

    def test_activate_user(self):
        self.user.active = False
        db.session.commit()
        response = self.client.post(f'/admin/user/{self.user.id}/activate', follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        db.session.refresh(self.user)
        self.assertTrue(self.user.active)