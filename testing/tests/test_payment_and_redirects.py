from testing.base_test import BaseTestCase
from app import db, User, Policy, UserPolicy


class TestPaymentAndRedirects(BaseTestCase):
    def setUp(self):
        super().setUp()
        u = User(email="u@b.com", username="user1", password="123", kyc_status="Verified")
        p = Policy(name="LifePlan", description="desc", premium=100, coverage_amount=1000)
        db.session.add_all([u, p])
        db.session.commit()
        self.user, self.policy = u, p
        with self.app.session_transaction() as sess:
            sess["user_id"] = u.id

    def test_payment_success_flow(self):
        resp = self.app.post(f"/pay/{self.policy.id}", follow_redirects=True)
        self.assertIn(b"Payment successful", resp.data)
        self.assertTrue(UserPolicy.query.filter_by(user_id=self.user.id).first())

    def test_payment_cancel_page(self):
        resp = self.app.get(f"/payment/cancel/{self.policy.id}")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Cancel", resp.data)

    def test_my_policies_view(self):
        db.session.add(UserPolicy(user_id=self.user.id, policy_id=self.policy.id))
        db.session.commit()
        resp = self.app.get("/my-policies")
        self.assertIn(b"LifePlan", resp.data)