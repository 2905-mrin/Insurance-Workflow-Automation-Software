# testing/tests/test_claim_submission_flows.py

import unittest
from testing.base_test import BaseTestCase
from app import db, User, Policy, UserPolicy


class TestClaimSubmissionFlows(BaseTestCase):

    def setUp(self):
        super().setUp()

        # Create user
        u = User(email="u@test.com", username="user1", password="pass")
        u.kyc_status = "NotSubmitted"
        db.session.add(u)
        db.session.commit()

        # Login user
        with self.client.session_transaction() as sess:
            sess["user_id"] = u.id
            sess["username"] = u.username

        # Create one policy
        p = Policy(name="Health", description="desc", premium=100, coverage_amount=500)
        db.session.add(p)
        db.session.commit()
        self.policy_id = p.id
        self.user_id = u.id

    def test_redirect_if_kyc_not_verified(self):
        """User without verified KYC must be redirected to KYC upload page."""
        # User has purchased the policy
        db.session.add(UserPolicy(user_id=self.user_id, policy_id=self.policy_id))
        db.session.commit()

        resp = self.client.get("/submit-claim", follow_redirects=True)

        # Should go to KYC upload page
        self.assertIn(b"kyc", resp.data.lower())
        self.assertIn(b"upload", resp.data.lower())

    def test_invalid_amount_in_claim(self):
        """Invalid float conversion -> should show proper message."""
        # Setup verified KYC so we reach claim logic
        u = User.query.get(self.user_id)
        u.kyc_status = "Verified"
        db.session.commit()

        db.session.add(UserPolicy(user_id=self.user_id, policy_id=self.policy_id))
        db.session.commit()

        resp = self.client.post(
            "/submit-claim",
            data={
                "policy_type": str(self.policy_id),
                "claim_amount": "NOT_A_NUMBER",
                "description": "Some description"
            },
            follow_redirects=True
        )

        # New correct expected flash message:
        self.assertIn(b"Invalid claim amount", resp.data)

    def test_redirect_if_no_policies_purchased(self):
        """User must be redirected to browse policies page if no UserPolicy exists."""
        resp = self.client.get("/submit-claim", follow_redirects=True)
        self.assertIn(b"purchase a policy", resp.data.lower())
        self.assertIn(b"available insurance policies", resp.data.lower())
