# testing/tests/test_user_claims.py

import unittest
from testing.base_test import BaseTestCase
from app import db, User, Policy, UserPolicy, Claim


class TestUserClaims(BaseTestCase):

    def setUp(self):
        super().setUp()

        # test user
        u = User(email="user@test.com", username="user1", password="pass", kyc_status="Verified")
        db.session.add(u)
        db.session.commit()

        # login session
        with self.client.session_transaction() as sess:
            sess["user_id"] = u.id
            sess["username"] = u.username

        # one policy
        p = Policy(name="Test Policy", description="Test Desc", premium=100, coverage_amount=1000)
        db.session.add(p)
        db.session.commit()
        self.policy_id = p.id
        self.user_id = u.id

        # user purchased the policy
        db.session.add(UserPolicy(user_id=u.id, policy_id=p.id))
        db.session.commit()

    def test_submit_claim_success(self):
        """Successful claim submission should show success flash message."""
        resp = self.client.post(
            "/submit-claim",
            data={
                "policy_type": str(self.policy_id),
                "claim_amount": "500",
                "description": "Valid claim description"
            },
            follow_redirects=True
        )

        # New correct success message:
        self.assertIn(b"Claim submitted successfully!", resp.data)

    def test_submit_claim_invalid_amount(self):
        """Should show invalid amount error if non-numeric."""
        resp = self.client.post(
            "/submit-claim",
            data={
                "policy_type": str(self.policy_id),
                "claim_amount": "invalid_number",
                "description": "Valid description"
            },
            follow_redirects=True
        )

        self.assertIn(b"Invalid claim amount", resp.data)
