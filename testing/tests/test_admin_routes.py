from testing.base_test import BaseTestCase

class TestAdminRoutes(BaseTestCase):
    def login_admin(self):
        with self.client as c:
            c.post('/admin/login', data={'username': 'admin', 'password': 'admin123'}, follow_redirects=True)
            return c

    def test_admin_dashboard(self):
        c = self.login_admin()
        resp = c.get('/admin/dashboard', follow_redirects=True)
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'Admin', resp.data)