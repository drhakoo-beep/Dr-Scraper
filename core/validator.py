import html
import random
import re
import socket
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from urllib.parse import urlparse

import requests

from config.settings import TEST_TIMEOUT, TOTAL_TIMEOUT, CALIBRATION_TIMEOUT, MAX_BODY_BYTES
from utils.headers import get_human_headers
from utils.url_tools import extract_brand

TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
TAG_RE = re.compile(r"<[^>]+>")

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

GENERIC_TITLES = {
    "home",
    "homepage",
    "welcome",
    "index",
    "untitled",
    "error",
    "not found",
    "page not found",
    "404",
    "403 forbidden",
    "500 internal server error",
}

SMALL_PAGE_LIMIT = 60_000
SCHEME_MAP = {"http": "http", "socks4": "socks4a", "socks5": "socks5h"}


@dataclass(frozen=True)
class TargetFingerprint:
    host: str
    marker: str
    title: str | None


@dataclass
class ValidationResult:
    protocol: str
    address: str
    status: str
    reason: str = ""
    response_ms: int = 0
    http_status: int = 0
    attempts: int = 1
    retryable: bool = False
    checked_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds"))

    @property
    def proxy(self):
        return self.protocol, self.address


def looks_like_challenge(text):
    low = (text or "").lower()
    match = TITLE_RE.search(low)
    if match:
        title = " ".join(match.group(1).split())
        if any(token in title for token in CHALLENGE_TITLES):
            return True
    return len(low) <= SMALL_PAGE_LIMIT and any(phrase in low for phrase in CHALLENGE_PHRASES)


def _abort_connection(response):
    try:
        response.raw._fp.fp.raw._sock.shutdown(socket.SHUT_RDWR)
    except Exception:
        pass
    try:
        response.close()
    except Exception:
        pass


def _fetch(session, url, timeout):
    started = time.monotonic()
    deadline = started + timeout
    response = session.get(
        url,
        timeout=(min(TEST_TIMEOUT, timeout), min(TEST_TIMEOUT, timeout)),
        allow_redirects=True,
        stream=True,
    )

    watchdog = None
    try:
        if response.status_code != 200:
            return response.status_code, "", int((time.monotonic() - started) * 1000), response.url

        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise requests.Timeout("total time limit exceeded")

        watchdog = threading.Timer(remaining, _abort_connection, args=(response,))
        watchdog.daemon = True
        watchdog.start()

        chunks = []
        size = 0
        for chunk in response.iter_content(chunk_size=1024):
            if not chunk:
                continue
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
        return 200, text, int((time.monotonic() - started) * 1000), response.url
    finally:
        if watchdog is not None:
            watchdog.cancel()
        response.close()


def _extract_title(text):
    match = TITLE_RE.search(text or "")
    if not match:
        return None
    title = html.unescape(TAG_RE.sub(" ", match.group(1)))
    title = " ".join(title.split()).strip().lower()
    if len(title) < 4 or title in GENERIC_TITLES:
        return None
    return title


def _normalized_host(url):
    host = (urlparse(url).hostname or "").lower().rstrip(".")
    return host[4:] if host.startswith("www.") else host


def calibrate_target(target_url):
    brand = extract_brand(target_url)
    session = requests.Session()
    try:
        session.trust_env = False
        session.headers.update(get_human_headers(target_url))
        status, text, _, final_url = _fetch(session, target_url, CALIBRATION_TIMEOUT)
    except requests.RequestException:
        return None
    finally:
        session.close()

    if status != 200 or not text or looks_like_challenge(text):
        return None
    if _normalized_host(final_url) != _normalized_host(target_url):
        return None

    low = text.lower()
    title = _extract_title(text)
    marker = brand if brand and brand in low else title
    if not marker:
        return None

    return TargetFingerprint(_normalized_host(target_url), marker, title)


def validate_proxy_attempt(proxy, target_url, marker=None):
    protocol, address = proxy
    proxy_url = f"{SCHEME_MAP.get(protocol, protocol)}://{address}"
    started = time.monotonic()

    if not marker:
        return ValidationResult(protocol, address, "failed", "calibration_unavailable")

    session = requests.Session()
    try:
        session.trust_env = False
        session.proxies = {"http": proxy_url, "https": proxy_url}
        session.headers.update(get_human_headers(target_url))
        time.sleep(random.uniform(0.05, 0.2))
        status, text, response_ms, final_url = _fetch(session, target_url, TOTAL_TIMEOUT)

        if status != 200:
            retryable = status in (408, 425, 429) or 500 <= status <= 599
            state = "unavailable" if retryable else "failed"
            return ValidationResult(
                protocol, address, state, f"http_{status}", response_ms, status, 1, retryable
            )

        if not text.strip():
            return ValidationResult(protocol, address, "failed", "empty_response", response_ms, status)
        if looks_like_challenge(text):
            return ValidationResult(protocol, address, "failed", "challenge_page", response_ms, status)

        if isinstance(marker, TargetFingerprint):
            if _normalized_host(final_url) != marker.host:
                return ValidationResult(protocol, address, "failed", "redirect_host_mismatch", response_ms, status)
            if marker.title and _extract_title(text) != marker.title:
                return ValidationResult(protocol, address, "failed", "title_mismatch", response_ms, status)
            expected_marker = marker.marker
        else:
            expected_marker = marker

        if expected_marker.lower() not in text.lower():
            return ValidationResult(protocol, address, "failed", "content_mismatch", response_ms, status)

        return ValidationResult(protocol, address, "passed", "ok", response_ms, status)
    except requests.Timeout:
        return ValidationResult(
            protocol, address, "unavailable", "timeout",
            int((time.monotonic() - started) * 1000), 0, 1, True
        )
    except requests.ProxyError:
        return ValidationResult(
            protocol, address, "unavailable", "proxy_error",
            int((time.monotonic() - started) * 1000), 0, 1, True
        )
    except requests.SSLError:
        return ValidationResult(
            protocol, address, "unavailable", "tls_error",
            int((time.monotonic() - started) * 1000), 0, 1, True
        )
    except requests.ConnectionError:
        return ValidationResult(
            protocol, address, "unavailable", "connection_error",
            int((time.monotonic() - started) * 1000), 0, 1, True
        )
    except requests.RequestException as error:
        return ValidationResult(
            protocol, address, "unavailable", type(error).__name__.lower(),
            int((time.monotonic() - started) * 1000), 0, 1, True
        )
    finally:
        session.close()


def dynamic_platform_test(proxy, target_url, marker=None):
    result = validate_proxy_attempt(proxy, target_url, marker)
    return result.proxy if result.status == "passed" else None
