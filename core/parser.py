import ipaddress
import re
from bs4 import BeautifulSoup

PROXY_PATTERN = re.compile(
    r"(?<![\w.])(?:(?P<scheme>socks5h?|socks4a?|https?)://)?"
    r"(?P<host>\[[0-9a-f:.]+\]|(?:[0-9]{1,3}\.){3}[0-9]{1,3}):"
    r"(?P<port>[0-9]{1,5})(?![0-9])",
    re.IGNORECASE,
)

SCHEME_ALIASES = {
    "http": "http",
    "https": "http",
    "socks4": "socks4",
    "socks4a": "socks4",
    "socks5": "socks5",
    "socks5h": "socks5",
}


def normalize_address(host, port):
    try:
        port_number = int(port)
        if not 1 <= port_number <= 65535:
            return None
        raw_host = host[1:-1] if host.startswith("[") and host.endswith("]") else host
        parsed = ipaddress.ip_address(raw_host)
        if parsed.version == 6:
            return f"[{parsed.compressed}]:{port_number}"
        return f"{parsed.compressed}:{port_number}"
    except (ValueError, TypeError):
        return None


def is_valid_proxy(value):
    if not isinstance(value, str) or ":" not in value:
        return False
    host, port = value.rsplit(":", 1)
    return normalize_address(host, port) is not None


def parse_raw_proxies(content, default_protocol="http"):
    found = set()
    for match in PROXY_PATTERN.finditer(content or ""):
        address = normalize_address(match.group("host"), match.group("port"))
        if not address:
            continue
        scheme = match.group("scheme")
        protocol = SCHEME_ALIASES.get(scheme.lower(), default_protocol) if scheme else default_protocol
        found.add((protocol, address))
    return found


_CELL_IP_PORT = re.compile(
    r"(?<![\w.])(\[[0-9a-f:.]+\]|(?:[0-9]{1,3}\.){3}[0-9]{1,3}):([0-9]{1,5})(?![0-9])",
    re.IGNORECASE,
)
_CELL_IP_ONLY = re.compile(r"^(?:[0-9]{1,3}\.){3}[0-9]{1,3}$")
_PROTOCOL_CELLS = {"http", "https", "socks4", "socks5"}


def parse_html_proxies(content, default_protocol="http"):
    proxies = set()
    soup = BeautifulSoup(content or "", "html.parser")

    for row in soup.find_all("tr"):
        cells = [cell.get_text(" ", strip=True) for cell in row.find_all("td")]
        if len(cells) < 2:
            continue

        address = None
        for index, text in enumerate(cells):
            match = _CELL_IP_PORT.search(text)
            if match:
                address = normalize_address(match.group(1), match.group(2))
                break
            if _CELL_IP_ONLY.match(text) and index + 1 < len(cells) and cells[index + 1].isdigit():
                address = normalize_address(text, cells[index + 1])
                break

        if not address:
            continue

        lowered = [text.lower() for text in cells]
        anonymity = next(
            (text for text in lowered if "elite" in text or "anonymous" in text or "transparent" in text),
            "",
        )
        if "transparent" in anonymity:
            continue

        protocol_cell = next((text for text in lowered if text in _PROTOCOL_CELLS), "")
        protocol = SCHEME_ALIASES.get(protocol_cell, default_protocol)
        proxies.add((protocol, address))

    return proxies
