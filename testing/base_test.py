import unittest
import warnings
from app import app, db, Admin

# Silence SQLAlchemy warnings for cleaner test logs
warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", category=UserWarning)


class BaseTestCase(unittest.TestCase):
    def setUp(self):
        # ✅ Flask app context
        self.app_context = app.app_context()
        self.app_context.push()

        # ✅ Disable CSRF for testing
        app.config['WTF_CSRF_ENABLED'] = False

        # ✅ Flask test client
        self.client = app.test_client()
        self.app = self.client  # backward compatibility

        # ✅ Reset database
        db.drop_all()
        db.create_all()

        # ✅ Add default admin
        if not Admin.query.filter_by(username="admin").first():
            admin = Admin(username="admin", password="admin123")
            db.session.add(admin)
            db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()