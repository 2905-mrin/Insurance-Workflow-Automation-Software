# testing/tests/test_policy_purchase_email_reminder.py

import unittest
from testing.base_test import BaseTestCase
from app import db, User, Policy, UserPolicy, active_reminders


class TestPolicyPurchaseEmailReminder(BaseTestCase):

    def setUp(self):
        super().setUp()

        # User setup
        u = User(email="buyer@test.com", username="buyer", password="pass", kyc_status="Verified")
        db.session.add(u)
        db.session.commit()

        with self.client.session_transaction() as sess:
            sess["user_id"] = u.id
            sess["username"] = u.username

        self.user_id = u.id

        # One policy
        p = Policy(name="RemindPolicy", description="desc", premium=100, coverage_amount=1000)
        db.session.add(p)
        db.session.commit()

        self.policy_id = p.id

    def test_buy_policy_page_loads(self):
        resp = self.client.get(f"/buy/{self.policy_id}")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Buy", resp.data)

    def test_pay_policy_creates_purchase_and_thread(self):
        prev_thread_count = len(active_reminders)

        resp = self.client.post(f"/pay/{self.policy_id}", follow_redirects=True)

        # user should now own this policy
        up = UserPolicy.query.filter_by(user_id=self.user_id, policy_id=self.policy_id).first()
        self.assertIsNotNone(up)

        # new reminder thread should be added
        self.assertGreater(len(active_reminders), prev_thread_count)

        # successful payment flash + redirect
        self.assertIn(b"Payment successful", resp.data)
        self.assertIn(b"payment", resp.data.lower())
