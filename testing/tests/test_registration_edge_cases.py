import unittest
from datetime import datetime, timedelta
from testing.base_test import BaseTestCase
from app import db, User


class TestRegistrationEdgeCases(BaseTestCase):

    def test_verify_otp_no_pending_registration(self):
        """Covers branch: pending registration missing."""
        resp = self.client.post("/verify-otp", data={"otp": "123456"}, follow_redirects=True)
        self.assertIn(b'No pending registration', resp.data)

    def test_verify_otp_mismatch(self):
        """Covers branch: OTP incorrect."""
        # add fake pending registration
        with self.client.session_transaction() as sess:
            sess["pending_registration"] = {
                "email": "x@y.com", "username": "xyz", "password": "pass123"
            }
            sess["registration_otp"] = "999999"  # saved
            sess["registration_otp_expiry"] = (datetime.utcnow() + timedelta(minutes=5)).isoformat()

        resp = self.client.post("/verify-otp", data={"otp": "111111"}, follow_redirects=True)
        self.assertIn(b'Invalid OTP', resp.data)

    def test_verify_otp_expired(self):
        """Covers branch: OTP expired."""
        with self.client.session_transaction() as sess:
            sess["pending_registration"] = {
                "email": "x@y.com", "username": "xyz", "password": "pass123"
            }
            sess["registration_otp"] = "222222"
            sess["registration_otp_expiry"] = (datetime.utcnow() - timedelta(minutes=1)).isoformat()

        resp = self.client.post("/verify-otp", data={"otp": "222222"}, follow_redirects=True)
        self.assertIn(b'OTP expired', resp.data)
