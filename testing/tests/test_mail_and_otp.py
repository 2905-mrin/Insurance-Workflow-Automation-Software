from testing.base_test import BaseTestCase
from app import gen_otp

class TestMailAndOTP(BaseTestCase):
    def test_otp_length_and_digits(self):
        otp = gen_otp()
        self.assertEqual(len(otp), 6)
        self.assertTrue(otp.isdigit())