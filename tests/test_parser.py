import unittest

from core.parser import is_valid_proxy, parse_html_proxies, parse_raw_proxies


class ParserTests(unittest.TestCase):
    def test_parses_mixed_protocols(self):
        content = "http://1.2.3.4:8080\nsocks4://2.3.4.5:1080\nsocks5h://3.4.5.6:9050"
        self.assertEqual(
            parse_raw_proxies(content),
            {
                ("http", "1.2.3.4:8080"),
                ("socks4", "2.3.4.5:1080"),
                ("socks5", "3.4.5.6:9050"),
            },
        )

    def test_parses_ipv6(self):
        self.assertEqual(
            parse_raw_proxies("socks5://[2001:0db8::1]:1080"),
            {("socks5", "[2001:db8::1]:1080")},
        )

    def test_rejects_invalid_addresses(self):
        self.assertFalse(is_valid_proxy("999.1.1.1:80"))
        self.assertFalse(is_valid_proxy("1.2.3.4:70000"))
        self.assertFalse(is_valid_proxy("[2001:db8::gg]:80"))

    def test_parses_html_table(self):
        html = "<table><tr><td>1.2.3.4</td><td>8080</td><td>HTTP</td><td>Elite</td></tr></table>"
        self.assertEqual(parse_html_proxies(html), {("http", "1.2.3.4:8080")})

    def test_skips_transparent_html_rows(self):
        html = "<table><tr><td>1.2.3.4</td><td>8080</td><td>HTTP</td><td>Transparent</td></tr></table>"
        self.assertEqual(parse_html_proxies(html), set())


if __name__ == "__main__":
    unittest.main()
