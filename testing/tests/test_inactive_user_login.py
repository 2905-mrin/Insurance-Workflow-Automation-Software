# testing/tests/test_inactive_user_login.py
from testing.base_test import BaseTestCase
from app import db, User


class TestInactiveUserLogin(BaseTestCase):
    """Covers user login with inactive/suspended account."""

    def test_suspended_user_login(self):
        # Create a suspended user
        u = User(username="john", email="john@x.com", password="pass123", active=False)
        db.session.add(u)
        db.session.commit()

        # Try to log in
        resp = self.app.post("/login", data={
            "username": "john",
            "password": "pass123"
        }, follow_redirects=True)

        # Should not log in, should flash suspension message
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Account suspended", resp.data)
        self.assertNotIn(b"Dashboard", resp.data)