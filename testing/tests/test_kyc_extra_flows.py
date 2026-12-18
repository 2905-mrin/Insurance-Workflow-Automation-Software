# testing/tests/test_kyc_extra_flows.py
from testing.base_test import BaseTestCase
from app import db, User

class TestKYCExtraFlows(BaseTestCase):

    def setUp(self):
        super().setUp()

        # Create and login a simple user
        u = User(email="u@u.com", username="usr", password="pass123", kyc_status="NotSubmitted")
        db.session.add(u)
        db.session.commit()
        self.user = u

        self.client.post("/login", data={"username": "usr", "password": "pass123"})

    def test_kyc_invalid_aadhar_server_validation(self):
        # Provide an invalid aadhar (too short) - should trigger either WTForms error or server-side flash
        resp = self.client.post("/kyc-upload", data={
            "aadhar_number": "1234",
            "pan_number": "ABCDE1234F"
        }, follow_redirects=True)

        body = resp.data
        # accept either the WTForms validator message or the server-side flash
        self.assertTrue(
            (b'Aadhaar must be exactly 12 digits' in body) or
            (b'Aadhaar must be exactly 12 digits.' in body) or
            (b'This field is required' in body)  # fallback if validators differ
        )

    def test_kyc_invalid_pan_server_validation(self):
        # Provide an invalid PAN - should trigger either WTForms field error or server-side flash
        resp = self.client.post("/kyc-upload", data={
            "aadhar_number": "123456789012",
            "pan_number": "BAD111"  # invalid format
        }, follow_redirects=True)

        body = resp.data
        # WTForms error text (from form) is "PAN must be 5 letters, 4 digits, and 1 letter..."
        # server-side flash uses similar wording "PAN must be in format: 5 letters, 4 digits, 1 letter..."
        self.assertTrue(
            (b'PAN must be 5 letters, 4 digits, and 1 letter' in body) or
            (b'PAN must be in format' in body),
            msg="Expected PAN validation message in response body."
        )

    def test_kyc_prefill_existing_data(self):
        self.user.aadhar_number = "123456789012"
        self.user.pan_number = "ABCDE1234F"
        db.session.commit()

        resp = self.client.get("/kyc-upload")
        self.assertIn(b'123456789012', resp.data)
        self.assertIn(b'ABCDE1234F', resp.data)
