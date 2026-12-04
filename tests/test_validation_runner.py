import unittest
from unittest.mock import patch

from core.validator import ValidationResult
from core.validation_runner import validate_many


class ValidationRunnerTests(unittest.TestCase):
    @patch("core.validation_runner.time.sleep")
    @patch("core.validation_runner.validate_proxy_attempt")
    def test_recovers_temporary_failure_as_flaky(self, validate, sleep):
        proxy = ("http", "1.2.3.4:8080")
        validate.side_effect = [
            ValidationResult("http", "1.2.3.4:8080", "unavailable", "timeout", retryable=True),
            ValidationResult("http", "1.2.3.4:8080", "passed", "ok", response_ms=35),
        ]

        results = validate_many([proxy], "https://example.com", retry_delay=20)

        self.assertEqual(results[0].status, "flaky")
        self.assertEqual(results[0].reason, "recovered_after_retry")
        self.assertEqual(results[0].attempts, 2)
        sleep.assert_called_once_with(20)

    @patch("core.validation_runner.time.sleep")
    @patch("core.validation_runner.validate_proxy_attempt")
    def test_keeps_unavailable_after_two_temporary_failures(self, validate, sleep):
        proxy = ("http", "1.2.3.4:8080")
        validate.side_effect = [
            ValidationResult("http", "1.2.3.4:8080", "unavailable", "timeout", retryable=True),
            ValidationResult("http", "1.2.3.4:8080", "unavailable", "connection_error", retryable=True),
        ]

        results = validate_many([proxy], "https://example.com", retry_delay=0)

        self.assertEqual(results[0].status, "unavailable")
        self.assertEqual(results[0].attempts, 2)
        self.assertFalse(results[0].retryable)
        sleep.assert_not_called()

    @patch("core.validation_runner.validate_proxy_attempt")
    def test_does_not_retry_permanent_failure(self, validate):
        proxy = ("http", "1.2.3.4:8080")
        validate.return_value = ValidationResult(
            "http", "1.2.3.4:8080", "failed", "content_mismatch", retryable=False
        )

        results = validate_many([proxy], "https://example.com", retry_delay=0)

        self.assertEqual(results[0].status, "failed")
        self.assertEqual(results[0].attempts, 1)
        validate.assert_called_once()

    @patch("core.validation_runner.validate_proxy_attempt")
    def test_disables_retry_when_delay_is_none(self, validate):
        proxy = ("http", "1.2.3.4:8080")
        validate.return_value = ValidationResult(
            "http", "1.2.3.4:8080", "unavailable", "timeout", retryable=True
        )

        results = validate_many([proxy], "https://example.com", retry_delay=None)

        self.assertEqual(len(results), 1)
        validate.assert_called_once()

    def test_keyboard_interrupt_cancels_queued_work(self):
        import threading
        from core.validation_runner import _run_batch

        started = []
        lock = threading.Lock()

        def fake_validate(proxy, target_url, marker):
            with lock:
                started.append(proxy)
            return ValidationResult(proxy[0], proxy[1], "passed", "ok")

        def interrupt_after_first(done, total, result, phase):
            if done == 1:
                raise KeyboardInterrupt

        with patch("core.validation_runner.validate_proxy_attempt", side_effect=fake_validate):
            with self.assertRaises(KeyboardInterrupt):
                _run_batch(
                    [("http", f"192.0.2.{i}:8080") for i in range(1, 20)],
                    "https://example.com",
                    "example",
                    1,
                    interrupt_after_first,
                    "initial",
                )

        self.assertEqual(len(started), 1)


if __name__ == "__main__":
    unittest.main()
