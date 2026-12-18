# testing/tests/test_kyc_validation.py

import unittest
from io import BytesIO
from testing.base_test import BaseTestCase
from app import db, User


class TestKYCValidation(BaseTestCase):

    def setUp(self):
        super().setUp()
        u = User(email="kyc2@test.com", username="testkyc", password="pass")
        db.session.add(u)
        db.session.commit()

        with self.client.session_transaction() as sess:
            sess["user_id"] = u.id
            sess["username"] = u.username

    def test_invalid_aadhar(self):
        resp = self.client.post(
            "/kyc-upload",
            data={
                "aadhar_number": "12345",  # invalid
                "pan_number": "ABCDE1234F",
                "kyc_document": (BytesIO(b"fake"), "doc.png")
            },
            content_type="multipart/form-data"
        )

        self.assertIn(b"Aadhaar must be exactly 12 digits", resp.data)

    def test_invalid_pan(self):
        resp = self.client.post(
            "/kyc-upload",
            data={
                "aadhar_number": "123456789012",
                "pan_number": "WRONG123",  # invalid
                "kyc_document": (BytesIO(b"fake"), "doc.png")
            },
            content_type="multipart/form-data"
        )

        # Updated to match exact Jinja template error text
        self.assertIn(
            b"PAN must be 5 letters, 4 digits, and 1 letter",
            resp.data
        )
