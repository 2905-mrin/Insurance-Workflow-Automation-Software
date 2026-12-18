# testing/tests/test_policy_browse_and_buy.py
import unittest
from app import app, db, User, Policy, UserPolicy
from testing.base_test import BaseTestCase

class TestPolicyBrowseAndBuy(BaseTestCase):

    def setUp(self):
        super().setUp()
        self.client = app.test_client()

        self.user = User(username="buyuser", email="buy@mail.com", password="123456", kyc_status="Verified")
        db.session.add(self.user)
        db.session.add(Policy(name="Health", description="desc", premium=5000, coverage_amount=200000))
        db.session.commit()

        with self.client.session_transaction() as sess:
            sess['user_id'] = self.user.id

    def test_policies_page_loads(self):
        response = self.client.get('/policies')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Health', response.data)

    def test_buy_policy_page(self):
        policy = Policy.query.first()
        response = self.client.get(f'/buy/{policy.id}')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Buy', response.data)

    def test_pay_policy_creates_userpolicy(self):
        policy = Policy.query.first()
        response = self.client.post(f'/pay/{policy.id}', follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Payment successful', response.data)
        self.assertTrue(UserPolicy.query.filter_by(user_id=self.user.id).first())

    def test_my_policies_shows_purchases(self):
        policy = Policy.query.first()
        purchase = UserPolicy(user_id=self.user.id, policy_id=policy.id)
        db.session.add(purchase)
        db.session.commit()

        response = self.client.get('/my-policies')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Health', response.data)