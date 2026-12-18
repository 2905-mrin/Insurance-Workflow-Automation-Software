import unittest
from testing.base_test import BaseTestCase
from app import db, User


class TestAccessControls(BaseTestCase):

    def test_dashboard_redirects_if_not_logged_in(self):
        resp = self.client.get("/dashboard", follow_redirects=True)
        self.assertIn(b'Please login first', resp.data)

    def test_suspended_user_blocked(self):
        # Create fresh user because BaseTestCase wipes database
        u = User(email="t@t.com", username="tempuser", password="pass123")
        db.session.add(u)
        db.session.commit()

        # suspend
        u.active = False
        db.session.commit()

        resp = self.client.post(
            "/login",
            data={"username": "tempuser", "password": "pass123"},
            follow_redirects=True
        )
        self.assertIn(b'Account suspended', resp.data)
