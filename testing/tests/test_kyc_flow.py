# testing/tests/test_kyc_flow.py

import unittest
from io import BytesIO
from testing.base_test import BaseTestCase
from app import db, User


class TestKYCFlow(BaseTestCase):

    def setUp(self):
        super().setUp()
        u = User(email="kyc@test.com", username="user1", password="pass")
        db.session.add(u)
        db.session.commit()

        with self.client.session_transaction() as sess:
            sess["user_id"] = u.id
            sess["username"] = u.username

        self.user_id = u.id

    def test_user_upload_kyc_sets_pending(self):
        """Uploading valid KYC should move user to pending status."""

        resp = self.client.post(
            "/kyc-upload",
            data={
                "aadhar_number": "123456789012",
                "pan_number": "ABCDE1234F",
                "kyc_document": (BytesIO(b"fakefile"), "test.png")
            },
            content_type="multipart/form-data",
            follow_redirects=True
        )

        # Flash message after redirect to dashboard
        self.assertIn(b"pending", resp.data.lower())

        # Confirm in DB
        u = User.query.get(self.user_id)
        self.assertEqual(u.kyc_status, "Pending")
