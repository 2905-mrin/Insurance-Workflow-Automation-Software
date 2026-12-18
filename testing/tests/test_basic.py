from testing.base_test import BaseTestCase

class TestBasicRoutes(BaseTestCase):
    def test_index_redirects(self):
        resp = self.client.get('/')
        self.assertIn(resp.status_code, [200, 302])

    def test_login_page_loads(self):
        resp = self.client.get('/login')
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'Login', resp.data)