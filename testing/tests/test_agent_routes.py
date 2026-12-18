from testing.base_test import BaseTestCase
from app import db, Agent

class TestAgentRoutes(BaseTestCase):
    def setUp(self):
        super().setUp()
        agent = Agent(username="agent1", email="agent1@test.com", password="123456",
                      company_name="TestCo", agent_code="AGT001")
        db.session.add(agent)
        db.session.commit()

    def login_agent(self):
        with self.client as c:
            c.post('/agent/login', data={'username': 'agent1', 'password': '123456'}, follow_redirects=True)
            return c

    def test_agent_dashboard(self):
        c = self.login_agent()
        resp = c.get('/agent/dashboard', follow_redirects=True)
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'Agent', resp.data)