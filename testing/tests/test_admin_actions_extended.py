from testing.base_test import BaseTestCase
from app import db, User


class TestAdminActionsExtended(BaseTestCase):
    def setUp(self):
        super().setUp()
        u = User(email="a@a.com", username="alpha", password="123")
        db.session.add(u)
        db.session.commit()
        self.user = u
        with self.app.session_transaction() as sess:
            sess["admin_id"] = 1

    def test_admin_suspend_user(self):
        resp = self.app.post(f"/admin/user/{self.user.id}/suspend", follow_redirects=True)
        self.assertIn(b"User suspended", resp.data)

    def test_admin_activate_user(self):
        self.user.active = False
        db.session.commit()
        resp = self.app.post(f"/admin/user/{self.user.id}/activate", follow_redirects=True)
        self.assertIn(b"User activated", resp.data)

    def test_admin_kyc_reject_then_approve(self):
        self.user.kyc_status = "Pending"
        db.session.commit()
        r1 = self.app.post(f"/admin/kyc/{self.user.id}/reject", follow_redirects=True)
        self.assertIn(b"KYC rejected", r1.data)
        self.user.kyc_status = "Pending"
        db.session.commit()
        r2 = self.app.post(f"/admin/kyc/{self.user.id}/approve", follow_redirects=True)
        self.assertIn(b"KYC approved", r2.data)