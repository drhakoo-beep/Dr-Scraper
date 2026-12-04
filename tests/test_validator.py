import unittest
from unittest.mock import patch

import requests

from core.validator import validate_proxy_attempt


class ValidatorTests(unittest.TestCase):
    def setUp(self):
        self.proxy = ("http", "127.0.0.1:8080")
        self.target = "https://example.com"

    @patch("core.validator._fetch", return_value=(200, "<title>Example</title>example page", 42, "https://example.com/"))
    def test_valid_response_passes(self, fetch):
        result = validate_proxy_attempt(self.proxy, self.target, "example")
        self.assertEqual(result.status, "passed")
        self.assertEqual(result.response_ms, 42)
        self.assertEqual(result.reason, "ok")

    @patch("core.validator._fetch", return_value=(200, "<title>Just a moment</title>checking", 22, "https://example.com/"))
    def test_challenge_page_fails(self, fetch):
        result = validate_proxy_attempt(self.proxy, self.target, "example")
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.reason, "challenge_page")

    @patch("core.validator._fetch", return_value=(200, "<title>Unrelated page</title>generic body", 22, "https://example.com/"))
    def test_missing_calibration_fails_closed(self, fetch):
        result = validate_proxy_attempt(self.proxy, self.target, None)
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.reason, "calibration_unavailable")
        fetch.assert_not_called()

    @patch("core.validator._fetch", side_effect=requests.Timeout())
    def test_timeout_is_retryable(self, fetch):
        result = validate_proxy_attempt(self.proxy, self.target, "example")
        self.assertEqual(result.status, "unavailable")
        self.assertTrue(result.retryable)
        self.assertEqual(result.reason, "timeout")

    @patch("core.validator._fetch", return_value=(200, "unrelated page", 30, "https://example.com/"))
    def test_content_mismatch_fails(self, fetch):
        result = validate_proxy_attempt(self.proxy, self.target, "example")
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.reason, "content_mismatch")

    @patch("core.validator._fetch", return_value=(503, "", 10, "https://example.com/"))
    def test_server_error_is_retryable(self, fetch):
        result = validate_proxy_attempt(self.proxy, self.target, "example")
        self.assertEqual(result.status, "unavailable")
        self.assertTrue(result.retryable)
        self.assertEqual(result.http_status, 503)

    @patch("core.validator._fetch", return_value=(200, "<html><title>Product Portal</title><body>Welcome</body></html>", 80, "https://example.com/"))
    @patch("core.validator.extract_brand", return_value=None)
    def test_calibration_falls_back_to_specific_page_title(self, brand, fetch):
        from core.validator import calibrate_target
        fingerprint = calibrate_target(self.target)
        self.assertEqual(fingerprint.marker, "product portal")
        self.assertEqual(fingerprint.title, "product portal")
        self.assertEqual(fingerprint.host, "example.com")

    @patch("core.validator._fetch", return_value=(200, "<title>Different page</title>instagram", 30, "https://example.com/"))
    def test_fingerprint_rejects_title_mismatch(self, fetch):
        from core.validator import TargetFingerprint
        result = validate_proxy_attempt(
            self.proxy, self.target, TargetFingerprint("example.com", "example", "expected title")
        )
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.reason, "title_mismatch")

    @patch("core.validator._fetch", return_value=(200, "<title>Example</title>example page", 30, "https://other.example.net/"))
    def test_fingerprint_rejects_redirect_to_other_host(self, fetch):
        from core.validator import TargetFingerprint
        result = validate_proxy_attempt(
            self.proxy, self.target, TargetFingerprint("example.com", "example", "example")
        )
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.reason, "redirect_host_mismatch")

    @patch("core.validator._fetch", return_value=(200, "<title>Example Domain</title>example", 30, "https://unrelated.test/"))
    def test_calibration_rejects_cross_host_redirect(self, fetch):
        from core.validator import calibrate_target
        self.assertIsNone(calibrate_target(self.target))


if __name__ == "__main__":
    unittest.main()
