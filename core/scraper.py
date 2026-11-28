import concurrent.futures
import random
import requests

from config.sources import SOURCES
from config.settings import (
    BLUE, WHITE, GREEN, YELLOW, RED,
    SOURCE_TIMEOUT, SOURCE_RETRY_TIMEOUT, SOURCE_WORKERS,
)
from core.parser import parse_raw_proxies, parse_html_proxies
from utils.headers import USER_AGENTS


def get_source_protocol(url):
    lowered = url.lower()
    if "socks5" in lowered:
        return "socks5"
    if "socks4" in lowered:
        return "socks4"
    return "http"


def is_html_source(url):
    return not ("raw.githubusercontent" in url or "api." in url or url.endswith(".txt"))


def short_name(url):
    name = url.replace("https://", "").replace("http://", "")
    return name.replace("raw.githubusercontent.com/", "gh:")


def _is_retryable(reason):
    """Temporary problems are worth a second, more patient attempt. A 404 is not."""
    return reason in ("timeout", "connection error", "HTTP 429") or reason.startswith("HTTP 5")


def fetch_source(url, headers, timeout=SOURCE_TIMEOUT):
    """Download and parse one source.

    Returns (found, reason): `found` is a set of (protocol, address) or None on
    failure, and `reason` says why it failed (None on success).
    """
    protocol = get_source_protocol(url)

    try:
        response = requests.get(url, headers=headers, timeout=timeout)
    except requests.Timeout:
        return None, "timeout"
    except requests.ConnectionError:
        return None, "connection error"
    except requests.RequestException as error:
        return None, type(error).__name__

    if not response.ok:
        return None, f"HTTP {response.status_code}"

    try:
        if is_html_source(url):
            found = parse_html_proxies(response.text, protocol)
        else:
            found = parse_raw_proxies(response.text, protocol)
    except Exception:
        return None, "parse error"

    return found, None


def _fetch_all(urls, headers, timeout):
    results = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=SOURCE_WORKERS) as executor:
        future_to_url = {executor.submit(fetch_source, url, headers, timeout): url for url in urls}
        for future in concurrent.futures.as_completed(future_to_url):
            results[future_to_url[future]] = future.result()
    return results


def raw_data_scraper(old_ips):
    print(f"{BLUE}[+]{WHITE} Scraping raw IPs from {len(SOURCES)} sources...")

    headers = {"User-Agent": random.choice(USER_AGENTS)}
    results = _fetch_all(SOURCES, headers, SOURCE_TIMEOUT)

    
    retry_urls = [u for u, (found, reason) in results.items() if found is None and _is_retryable(reason)]
    if retry_urls:
        print(f"{YELLOW}[*]{WHITE} Retrying {len(retry_urls)} slow/unreachable sources "
              f"with a {SOURCE_RETRY_TIMEOUT}s timeout...")
        results.update(_fetch_all(retry_urls, headers, SOURCE_RETRY_TIMEOUT))

    raw_proxies = set()
    failed = []   
    empty = []    

    for url in SOURCES:
        found, reason = results[url]
        if found is None:
            failed.append((url, reason))
            continue
        if not found:
            empty.append(url)
            continue
        for protocol, address in found:
            if f"{protocol}://{address}" in old_ips or address in old_ips:
                continue
            raw_proxies.add((protocol, address))

    if failed:
        print(f"{RED}[-]{WHITE} {len(failed)}/{len(SOURCES)} sources did not respond:")
        for url, reason in failed:
            print(f"      {short_name(url)}  ->  {reason}")
    if empty:
        print(f"{YELLOW}[*]{WHITE} {len(empty)} sources responded but contained no proxies "
              f"(list empty or page layout changed):")
        for url in empty:
            print(f"      {short_name(url)}")

    raw_list = list(raw_proxies)
    random.shuffle(raw_list)

    print(f"{GREEN}[+]{WHITE} Pool synchronized. Total {len(raw_list)} unique raw IPs collected.")
    return raw_list
