import os
import tempfile
import unittest

from core.validator import ValidationResult
from utils.history import HistoryStore


class HistoryTests(unittest.TestCase):
    def test_records_runs_and_latest_proxy_state(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "history.db")
            history = HistoryStore(path)
            run_id = history.start_run("https://example.com", 1)
            result = ValidationResult("http", "1.2.3.4:8080", "passed", "ok", 25)
            history.record_result(run_id, "https://example.com", result)
            history.record_source_results(run_id, [{
                "url": "https://source.example/proxies.txt",
                "status": "ok",
                "proxy_count": 5,
                "new_count": 4,
                "duplicate_count": 1,
                "duration_ms": 120,
                "retries": 0,
                "reason": "",
                "proxies": [("http", "1.2.3.4:8080")],
            }])
            history.record_source_validations(
                run_id,
                [{"url": "https://source.example/proxies.txt", "proxies": [("http", "1.2.3.4:8080")]}],
                [result],
            )
            history.finish_run(run_id, {"passed": 1})
            totals, recent, sources = history.summary()
            history.close()

            self.assertEqual(totals.get("passed"), 1)
            self.assertEqual(len(recent), 1)
            self.assertEqual(recent[0][3], 1)
            self.assertEqual(sources[0][4], 4)
            self.assertEqual(sources[0][7], 1)
            self.assertEqual(sources[0][8], 1)


if __name__ == "__main__":
    unittest.main()
