from testing.base_test import BaseTestCase
from app import db, User, Policy

class TestPaymentSystem(BaseTestCase):
    def setUp(self):
        super().setUp()
        user = User(username="user1", email="user1@test.com", password="123456", kyc_status="Verified")
        db.session.add(user)
        db.session.add(Policy(name="Test Policy", description="Policy Desc", premium=100, coverage_amount=1000))
        db.session.commit()

    def login_user(self):
        with self.client as c:
            c.post('/login', data={'username': 'user1', 'password': '123456'}, follow_redirects=True)
            return c

    def test_buy_policy_page_loads(self):
        c = self.login_user()
        policy = Policy.query.first()
        resp = c.get(f'/buy/{policy.id}', follow_redirects=True)
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'Test Policy', resp.data)

    def test_pay_policy_success(self):
        c = self.login_user()
        policy = Policy.query.first()
        resp = c.post(f'/pay/{policy.id}', follow_redirects=True)
        self.assertEqual(resp.status_code, 200)
        self.assertRegex(resp.data, br'(Payment successful|Payment completed)')