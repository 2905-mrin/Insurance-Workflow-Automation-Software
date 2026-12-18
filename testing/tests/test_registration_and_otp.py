from testing.base_test import BaseTestCase
from unittest.mock import patch
from flask import session
from datetime import datetime, timedelta


class TestRegistrationAndOTP(BaseTestCase):
    def test_register_user_mail_fail(self):
        """Simulate mail failure during registration"""
        with patch("app.mail.send", side_effect=Exception("SMTP error")):
            resp = self.app.post("/register", data={
                "email": "fail@example.com",
                "username": "failuser",
                "password": "testpass"
            }, follow_redirects=True)
            self.assertIn(b"Failed to send OTP", resp.data)

    def test_invalid_otp_entry(self):
        """User enters wrong OTP"""
        with self.app.session_transaction() as sess:
            sess["pending_registration"] = {
                "email": "u@a.com", "username": "u1", "password": "p1"
            }
            sess["registration_otp"] = "999999"
            sess["registration_otp_expiry"] = (datetime.utcnow() + timedelta(minutes=5)).isoformat()

        resp = self.app.post("/verify-otp", data={"otp": "123456"}, follow_redirects=True)
        self.assertIn(b"Invalid OTP", resp.data)

    def test_expired_otp_entry(self):
        """Expired OTP handling"""
        with self.app.session_transaction() as sess:
            sess["pending_registration"] = {
                "email": "test@x.com", "username": "testx", "password": "pass"
            }
            sess["registration_otp"] = "123456"
            sess["registration_otp_expiry"] = (datetime.utcnow() - timedelta(minutes=1)).isoformat()

        resp = self.app.post("/verify-otp", data={"otp": "123456"}, follow_redirects=True)
        self.assertIn(b"OTP expired", resp.data)