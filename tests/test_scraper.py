import unittest
from unittest.mock import patch

from core.scraper import raw_data_scraper


class ScraperTests(unittest.TestCase):
    @patch("core.scraper._fetch_all")
    @patch("core.scraper.SOURCES", [
        "https://source-a.example/http.txt",
        "https://source-b.example/http.txt",
    ])
    def test_source_stats_track_retries_and_duplicates(self, fetch_all):
        proxy = ("http", "1.2.3.4:8080")
        fetch_all.side_effect = [
            {
                "https://source-a.example/http.txt": ({proxy}, None, 15),
                "https://source-b.example/http.txt": (None, "timeout", 25),
            },
            {
                "https://source-b.example/http.txt": ({proxy}, None, 30),
            },
        ]

        proxies, reports = raw_data_scraper(set(), include_stats=True)

        self.assertEqual(proxies, [proxy])
        self.assertEqual(reports[0]["new_count"], 1)
        self.assertEqual(reports[1]["new_count"], 0)
        self.assertEqual(reports[1]["duplicate_count"], 1)
        self.assertEqual(reports[1]["duration_ms"], 55)
        self.assertEqual(reports[1]["retries"], 1)


if __name__ == "__main__":
    unittest.main()
