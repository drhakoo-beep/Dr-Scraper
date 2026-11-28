import ipaddress
import re
from bs4 import BeautifulSoup



PROXY_PATTERN = re.compile(
    r"(?<![0-9.])(?:(socks5h?|socks4a?|https?)://)?"
    r"((?:[0-9]{1,3}\.){3}[0-9]{1,3}:[0-9]{1,5})(?![0-9])",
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


def is_valid_proxy(value):
    try:
        ip, port = value.rsplit(":", 1)
        ipaddress.IPv4Address(ip)
        port_number = int(port)
        return 1 <= port_number <= 65535
    except (ValueError, TypeError):
        return False


def parse_raw_proxies(content, default_protocol="http"):
    """Return {(protocol, 'ip:port')}.

    If a line carries its own scheme (socks5://1.2.3.4:1080) that wins over the
    protocol guessed from the source URL, so mixed lists are classified right.
    """
    found = set()
    for scheme, address in PROXY_PATTERN.findall(content):
        if not is_valid_proxy(address):
            continue
        protocol = SCHEME_ALIASES.get(scheme.lower(), default_protocol) if scheme else default_protocol
        found.add((protocol, address))
    return found


_CELL_IP_PORT = re.compile(r"(?<![0-9.])((?:[0-9]{1,3}\.){3}[0-9]{1,3}):([0-9]{1,5})(?![0-9])")
_CELL_IP_ONLY = re.compile(r"^(?:[0-9]{1,3}\.){3}[0-9]{1,3}$")
_PROTOCOL_CELLS = {"http", "https", "socks4", "socks5"}


def parse_html_proxies(content, default_protocol="http"):
    """free-proxy-list.net style tables -> {(protocol, 'ip:port')}.

    Works from cell *content*, not column positions, so it survives layout
    changes. Both known layouts are handled:
      old: IP | Port | Code | Country | Anonymity | Google | Https | Last Checked
      new: IP:Port | Protocol | Code | Country | Anonymity | Https | Last Checked
    Transparent proxies are skipped; if a table has no anonymity column the
    row is kept.
    """
    proxies = set()
    soup = BeautifulSoup(content, "html.parser")

    for row in soup.find_all("tr"):
        cells = [cell.get_text(" ", strip=True) for cell in row.find_all("td")]
        if len(cells) < 2:
            continue

        address = None
        for index, text in enumerate(cells):
            match = _CELL_IP_PORT.search(text)
            if match:
                address = f"{match.group(1)}:{match.group(2)}"
                break
            if _CELL_IP_ONLY.match(text) and index + 1 < len(cells) and cells[index + 1].isdigit():
                address = f"{text}:{cells[index + 1]}"
                break

        if not address or not is_valid_proxy(address):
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
