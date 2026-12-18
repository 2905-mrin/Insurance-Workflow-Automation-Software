# testing/tests/test_missing_otp_session.py
from testing.base_test import BaseTestCase


class TestMissingOTPSession(BaseTestCase):
    """Covers edge cases of /verify-otp route when session keys are missing or expired."""

    def test_verify_otp_no_pending_registration(self):
        """No pending registration → should redirect back to /register."""
        resp = self.app.post("/verify-otp", data={"otp": "123456"}, follow_redirects=True)
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Please register", resp.data)

    def test_verify_otp_expired_otp(self):
        """Simulate expired OTP → should show OTP expired message."""
        with self.app.session_transaction() as sess:
            sess["pending_registration"] = {"email": "a@b.com", "username": "test", "password": "pass"}
            sess["registration_otp"] = "111111"
            sess["registration_otp_expiry"] = "2000-01-01T00:00:00"  # long expired
        resp = self.app.post("/verify-otp", data={"otp": "111111"}, follow_redirects=True)
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"OTP expired", resp.data)