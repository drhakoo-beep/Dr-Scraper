import ipaddress
from urllib.parse import urlparse


_SECOND_LEVEL = {"co", "com", "org", "net", "gov", "edu", "ac", "or", "go", "gen", "web"}


def normalize_target(user_input):
    """Turn user input into a testable URL. Returns None if it is not usable.

    Keeps the host exactly as typed (no forced 'www.'), keeps path/query,
    and defaults to https:// when no scheme is given.
    """
    value = (user_input or "").strip()
    if not value or any(ch.isspace() for ch in value):
        return None

    if "://" not in value:
        value = "https://" + value

    try:
        parsed = urlparse(value)
        _ = parsed.port  
    except ValueError:
        return None

    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return None

    return value


def extract_brand(url):
    """'https://www.example.co.uk/x' -> 'example'. None for IPs / too short."""
    host = (urlparse(url).hostname or "").lower()
    if not host or ":" in host:
        return None

    try:
        ipaddress.ip_address(host)
        return None
    except ValueError:
        pass

    labels = [label for label in host.split(".") if label]
    if labels and labels[0] == "www":
        labels = labels[1:]
    if len(labels) < 2:
        return None

    if len(labels) >= 3 and labels[-2] in _SECOND_LEVEL and len(labels[-1]) == 2:
        brand = labels[-3]
    else:
        brand = labels[-2]

    return brand if len(brand) >= 3 else None
