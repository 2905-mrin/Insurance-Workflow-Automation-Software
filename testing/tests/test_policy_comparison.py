# testing/tests/test_policy_comparison.py

import unittest
from testing.base_test import BaseTestCase
from app import db, Policy


class TestPolicyComparison(BaseTestCase):

    def setUp(self):
        super().setUp()
        p1 = Policy(name="A1", description="d", premium=10, coverage_amount=100)
        p2 = Policy(name="A2", description="d", premium=20, coverage_amount=200)
        db.session.add_all([p1, p2])
        db.session.commit()
        self.id1 = p1.id
        self.id2 = p2.id

    def test_compare_less_than_two(self):
        resp = self.client.get(f"/compare?policy_ids={self.id1}", follow_redirects=True)
        self.assertIn(b"Select at least two policies", resp.data)

    def test_compare_two(self):
        resp = self.client.get(f"/compare?policy_ids={self.id1}&policy_ids={self.id2}")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"A1", resp.data)
        self.assertIn(b"A2", resp.data)
