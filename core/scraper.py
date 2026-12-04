import concurrent.futures
import random
import time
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
    return bool(reason) and (
        reason in ("timeout", "connection error", "HTTP 408", "HTTP 425", "HTTP 429")
        or reason.startswith("HTTP 5")
    )


def fetch_source(url, headers, timeout=SOURCE_TIMEOUT):
    started = time.monotonic()
    protocol = get_source_protocol(url)

    try:
        response = requests.get(url, headers=headers, timeout=timeout)
    except requests.Timeout:
        return None, "timeout", int((time.monotonic() - started) * 1000)
    except requests.ConnectionError:
        return None, "connection error", int((time.monotonic() - started) * 1000)
    except requests.RequestException as error:
        return None, type(error).__name__, int((time.monotonic() - started) * 1000)

    try:
        if not response.ok:
            return None, f"HTTP {response.status_code}", int((time.monotonic() - started) * 1000)
        if is_html_source(url):
            found = parse_html_proxies(response.text, protocol)
        else:
            found = parse_raw_proxies(response.text, protocol)
        return found, None, int((time.monotonic() - started) * 1000)
    except Exception:
        return None, "parse error", int((time.monotonic() - started) * 1000)
    finally:
        response.close()


def _fetch_all(urls, headers, timeout):
    results = {}
    executor = concurrent.futures.ThreadPoolExecutor(max_workers=SOURCE_WORKERS)
    future_to_url = {}

    try:
        for url in urls:
            future = executor.submit(fetch_source, url, headers, timeout)
            future_to_url[future] = url

        for future in concurrent.futures.as_completed(future_to_url):
            url = future_to_url[future]
            try:
                results[url] = future.result()
            except Exception as error:
                results[url] = (None, type(error).__name__, 0)
    except KeyboardInterrupt:
        for future in future_to_url:
            future.cancel()
        executor.shutdown(wait=True, cancel_futures=True)
        raise
    except BaseException:
        for future in future_to_url:
            future.cancel()
        executor.shutdown(wait=True, cancel_futures=True)
        raise
    else:
        executor.shutdown(wait=True)

    return results


def raw_data_scraper(old_ips, include_stats=False):
    print(f"{BLUE}[+]{WHITE} Scraping raw IPs from {len(SOURCES)} sources...")
    headers = {"User-Agent": random.choice(USER_AGENTS)}
    results = _fetch_all(SOURCES, headers, SOURCE_TIMEOUT)
    retry_urls = [
        url for url, (found, reason, _) in results.items()
        if found is None and _is_retryable(reason)
    ]

    retried = set(retry_urls)
    if retry_urls:
        print(
            f"{YELLOW}[*]{WHITE} Retrying {len(retry_urls)} slow/unreachable sources "
            f"with a {SOURCE_RETRY_TIMEOUT}s timeout..."
        )
        retry_results = _fetch_all(retry_urls, headers, SOURCE_RETRY_TIMEOUT)
        for url, retry_result in retry_results.items():
            original = results[url]
            results[url] = (
                retry_result[0],
                retry_result[1],
                original[2] + retry_result[2],
            )

    raw_proxies = set()
    seen = set()
    failed = []
    empty = []
    source_reports = []

    for url in SOURCES:
        found, reason, duration_ms = results[url]
        if found is None:
            failed.append((url, reason))
            source_reports.append({
                "url": url,
                "status": "failed",
                "proxy_count": 0,
                "new_count": 0,
                "duplicate_count": 0,
                "duration_ms": duration_ms,
                "retries": int(url in retried),
                "reason": reason or "unknown_error",
                "proxies": [],
            })
            continue

        if not found:
            empty.append(url)
            source_reports.append({
                "url": url,
                "status": "empty",
                "proxy_count": 0,
                "new_count": 0,
                "duplicate_count": 0,
                "duration_ms": duration_ms,
                "retries": int(url in retried),
                "reason": "empty_source",
                "proxies": [],
            })
            continue

        new_count = 0
        duplicate_count = 0
        new_proxies = []
        for protocol, address in found:
            key = (protocol, address)
            formatted = f"{protocol}://{address}"
            if formatted in old_ips or address in old_ips or key in seen:
                duplicate_count += 1
                continue
            seen.add(key)
            raw_proxies.add(key)
            new_proxies.append(key)
            new_count += 1

        source_reports.append({
            "url": url,
            "status": "ok",
            "proxy_count": len(found),
            "new_count": new_count,
            "duplicate_count": duplicate_count,
            "duration_ms": duration_ms,
            "retries": int(url in retried),
            "reason": "",
            "proxies": new_proxies,
        })

    if failed:
        print(f"{RED}[-]{WHITE} {len(failed)}/{len(SOURCES)} sources did not respond:")
        for url, reason in failed:
            print(f"      {short_name(url)}  ->  {reason}")
    if empty:
        print(
            f"{YELLOW}[*]{WHITE} {len(empty)} sources responded but contained no proxies "
            f"(list empty or page layout changed):"
        )
        for url in empty:
            print(f"      {short_name(url)}")

    raw_list = list(raw_proxies)
    random.shuffle(raw_list)
    print(f"{GREEN}[+]{WHITE} Pool synchronized. Total {len(raw_list)} unique raw IPs collected.")
    if include_stats:
        return raw_list, source_reports
    return raw_list
