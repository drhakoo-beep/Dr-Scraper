import random
import re
import socket
import threading
import time
import requests

from config.settings import (
    TEST_TIMEOUT,
    TOTAL_TIMEOUT,
    CALIBRATION_TIMEOUT,
    MAX_BODY_BYTES,
)
from utils.headers import get_human_headers
from utils.url_tools import extract_brand

TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)


CHALLENGE_TITLES = (
    "just a moment",
    "attention required",
    "access denied",
    "robot check",
    "security check",
    "are you a robot",
    "are you human",
    "verify you are human",
    "checking your browser",
    "ddos protection",
    "captcha",
)




CHALLENGE_PHRASES = (
    "checking your browser before accessing",
    "verify you are human",
    "please complete the security check",
    "enable javascript and cookies to continue",
    "unusual traffic from your computer network",
    "ddos protection by",
    "sucuri website firewall",
    "cloudflare ray id",
    "access denied",
    "robot check",
)
SMALL_PAGE_LIMIT = 60_000



SCHEME_MAP = {"http": "http", "socks4": "socks4a", "socks5": "socks5h"}


def looks_like_challenge(text):
    low = text.lower()

    match = TITLE_RE.search(low)
    if match:
        title = " ".join(match.group(1).split())
        if any(token in title for token in CHALLENGE_TITLES):
            return True

    if len(low) <= SMALL_PAGE_LIMIT and any(phrase in low for phrase in CHALLENGE_PHRASES):
        return True

    return False


def _abort_connection(response):
    """Watchdog action: forcibly break a read that is stuck on a trickling proxy.

    A blocking recv() is only woken up by shutting the socket down, so we try
    that first (best effort: it reaches into urllib3 internals) and then close.
    """
    try:
        response.raw._fp.fp.raw._sock.shutdown(socket.SHUT_RDWR)
    except Exception:
        pass
    try:
        response.close()
    except Exception:
        pass


def _fetch(session, url, timeout):
    """GET with a hard wall-clock limit and a body size cap.

    Returns (status_code, text). Raises requests exceptions on network errors.
    """
    deadline = time.monotonic() + timeout
    response = session.get(
        url,
        timeout=(TEST_TIMEOUT, TEST_TIMEOUT),
        allow_redirects=True,
        stream=True,
    )

    watchdog = None
    try:
        if response.status_code != 200:
            return response.status_code, ""

        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise requests.Timeout("total time limit exceeded")

        
        
        watchdog = threading.Timer(remaining, _abort_connection, args=(response,))
        watchdog.daemon = True
        watchdog.start()

        chunks, size = [], 0
        for chunk in response.iter_content(chunk_size=1024):
            chunks.append(chunk)
            size += len(chunk)
            if size >= MAX_BODY_BYTES:
                break

        if time.monotonic() > deadline:
            raise requests.Timeout("total time limit exceeded")

        body = b"".join(chunks)
        try:
            text = body.decode(response.encoding or "utf-8", errors="replace")
        except LookupError:
            text = body.decode("utf-8", errors="replace")
        return 200, text
    finally:
        if watchdog is not None:
            watchdog.cancel()
        response.close()


def calibrate_target(target_url):
    """Fetch the target directly (no proxy) to learn what a *real* page looks like.

    Returns a lowercase marker (the site's brand name, e.g. 'example') if it
    appears in the genuine page, otherwise None. A proxy answer that lacks the
    marker is then rejected (ad pages, captive portals, hijacked responses).
    """
    brand = extract_brand(target_url)
    if not brand:
        return None

    session = requests.Session()
    try:
        session.trust_env = False
        session.headers.update(get_human_headers(target_url))
        status, text = _fetch(session, target_url, CALIBRATION_TIMEOUT)
    except Exception:
        return None
    finally:
        session.close()

    if status != 200 or not text or looks_like_challenge(text):
        return None

    return brand if brand in text.lower() else None


def dynamic_platform_test(proxy, target_url, marker=None):
    protocol, address = proxy
    proxy_url = f"{SCHEME_MAP.get(protocol, protocol)}://{address}"

    time.sleep(random.uniform(0.1, 0.5))

    session = None
    try:
        session = requests.Session()
        session.trust_env = False
        session.proxies = {"http": proxy_url, "https": proxy_url}
        session.headers.update(get_human_headers(target_url))

        status, text = _fetch(session, target_url, TOTAL_TIMEOUT)

        if status != 200 or not text.strip():
            return None
        if looks_like_challenge(text):
            return None
        if marker and marker not in text.lower():
            return None

        return proxy

    except Exception:
        return None
    finally:
        if session is not None:
            session.close()
