import unittest
from app import app, db, User, Policy, UserPolicy
from testing.base_test import BaseTestCase


class TestClaimRestrictions(BaseTestCase):

    def setUp(self):
        super().setUp()

        # Create one user
        u = User(email="user1@test.com", username="user1", password="pass123")
        db.session.add(u)
        db.session.commit()
        self.user_id = u.id

        # Create two policies
        p1 = Policy(name="ValidPolicy", description="desc", premium=100, coverage_amount=1000)
        p2 = Policy(name="OtherPolicy", description="desc", premium=200, coverage_amount=2000)
        db.session.add_all([p1, p2])
        db.session.commit()

        # Assign only p1 to the user
        up = UserPolicy(user_id=u.id, policy_id=p1.id)
        db.session.add(up)
        db.session.commit()

        self.valid_policy_id = p1.id
        self.invalid_policy_id = p2.id  # user did NOT purchase this

        # Log in the user for all tests
        with self.client.session_transaction() as sess:
            sess["user_id"] = self.user_id
            sess["username"] = "user1"

        # Fake KYC verified so claim submission is allowed
        u.kyc_status = "Verified"
        db.session.commit()

    # -------------------------------------------------------------
    # Test 1: User cannot view claim page without purchasing policy
    # -------------------------------------------------------------
    def test_claim_page_loads_only_purchased_policies(self):
        resp = self.client.get("/submit-claim")
        self.assertEqual(resp.status_code, 200)

        # Dropdown should contain valid purchased policy
        self.assertIn(b"ValidPolicy", resp.data)

        # Should NOT contain unpurchased policy
        self.assertNotIn(b"OtherPolicy", resp.data)

    # --------------------------------------------------------------------
    # Test 2: Posting a claim for an unpurchased policy should be rejected
    # --------------------------------------------------------------------
    def test_cannot_claim_unpurchased_policy(self):
        resp = self.client.post(
            "/submit-claim",
            data={
                "policy_type": str(self.invalid_policy_id),  # Not owned
                "claim_amount": "100",
                "description": "desc valid"
            },
            follow_redirects=True
        )

        # WTForms validation catches invalid dropdown value -> "Not a valid choice"
        self.assertIn(b"Not a valid choice", resp.data)

    # -------------------------------------------------------------
    # Test 3: Valid purchased-policy claim should pass validation
    # -------------------------------------------------------------
    def test_can_claim_purchased_policy(self):
        resp = self.client.post(
            "/submit-claim",
            data={
                "policy_type": str(self.valid_policy_id),
                "claim_amount": "200",
                "description": "Valid description 12345"
            },
            follow_redirects=True
        )

        # Should redirect to dashboard after success
        self.assertIn(b"Claim submitted successfully", resp.data)
