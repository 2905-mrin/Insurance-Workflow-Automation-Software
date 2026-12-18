# testing/tests/test_claim_extra_paths.py
import unittest
from testing.base_test import BaseTestCase
from app import db, User, Policy, UserPolicy

class TestClaimExtraPaths(BaseTestCase):

    def setUp(self):
        super().setUp()

        # Create test user and mark KYC verified (submit_claim requires Verified)
        u = User(
            email="u@u.com",
            username="usr",
            password="pass123",
            kyc_status="Verified"
        )
        db.session.add(u)
        db.session.commit()
        self.user = u

        # log in
        self.client.post("/login", data={"username": "usr", "password": "pass123"})

    def setup_purchase(self):
        p = Policy(name="P1", description="D", premium=100, coverage_amount=1000)
        db.session.add(p)
        db.session.commit()

        db.session.add(UserPolicy(user_id=self.user.id, policy_id=p.id))
        db.session.commit()

        return p

    def test_claim_invalid_claim_amount(self):
        p = self.setup_purchase()

        resp = self.client.post("/submit-claim", data={
            "policy_type": str(p.id),
            "claim_amount": "notanumber",
            "description": "valid description"
        }, follow_redirects=True)

        # app flashes 'Invalid claim amount' when float() raises ValueError
        self.assertIn(b'Invalid claim amount', resp.data)

    def test_claim_policy_not_in_purchased_list(self):
        """
        User posts a policy_id they do NOT own.
        App may show a WTForms field error ("Not a valid choice.") if the value is not
        among form.choice options, OR it may pass WTForms and then flash our server message:
        'You can only submit claims for purchased policies.'
        Accept either result.
        """
        p_owned = self.setup_purchase()

        # create another policy that user does NOT own
        p_not_owned = Policy(name="NotOwned", description="D", premium=100, coverage_amount=1000)
        db.session.add(p_not_owned)
        db.session.commit()

        resp = self.client.post("/submit-claim", data={
            "policy_type": str(p_not_owned.id),
            "claim_amount": "100",
            "description": "valid description"
        }, follow_redirects=True)

        body = resp.data

        self.assertTrue(
            (b'only submit claims for purchased policies' in body) or
            (b'Not a valid choice.' in body),
            msg="Expected either flash about only purchased policies or WTForms 'Not a valid choice.' field error."
        )

    def test_submit_claim_prefilled_policy(self):
        p = self.setup_purchase()
        resp = self.client.get(f"/submit-claim?policy_id={p.id}", follow_redirects=True)
        # form should show the purchased policy name
        self.assertIn(p.name.encode(), resp.data)
