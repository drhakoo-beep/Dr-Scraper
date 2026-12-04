import concurrent.futures
import time

from config.settings import WORKERS, RETRY_DELAY
from core.validator import ValidationResult, validate_proxy_attempt


def _run_batch(proxies, target_url, marker, workers, progress, phase):
    executor = concurrent.futures.ThreadPoolExecutor(max_workers=max(1, workers))
    future_map = {}
    results = {}
    total = len(proxies)

    try:
        for proxy in proxies:
            future = executor.submit(validate_proxy_attempt, proxy, target_url, marker)
            future_map[future] = proxy

        for completed, future in enumerate(concurrent.futures.as_completed(future_map), 1):
            proxy = future_map[future]
            try:
                result = future.result()
            except Exception as error:
                result = ValidationResult(
                    proxy[0], proxy[1], "unavailable", type(error).__name__.lower(), retryable=True
                )
            results[proxy] = result
            if progress:
                progress(completed, total, result, phase)
    except KeyboardInterrupt:
        for future in future_map:
            future.cancel()
        executor.shutdown(wait=True, cancel_futures=True)
        raise
    except BaseException:
        for future in future_map:
            future.cancel()
        executor.shutdown(wait=True, cancel_futures=True)
        raise
    else:
        executor.shutdown(wait=True)

    return results


def validate_many(proxies, target_url, marker=None, workers=WORKERS, retry_delay=RETRY_DELAY, progress=None):
    candidates = list(dict.fromkeys(proxies))
    if not candidates:
        return []

    results = _run_batch(candidates, target_url, marker, workers, progress, "initial")
    retry_candidates = [proxy for proxy in candidates if results[proxy].retryable]

    if retry_candidates and retry_delay is not None:
        if progress:
            progress(0, len(retry_candidates), None, "retry_wait")
        if retry_delay > 0:
            time.sleep(retry_delay)

        retried = _run_batch(retry_candidates, target_url, marker, workers, progress, "retry")
        for proxy, second in retried.items():
            if second.status == "passed":
                second.status = "flaky"
                second.reason = "recovered_after_retry"
            elif second.retryable:
                second.status = "unavailable"
            second.attempts = 2
            second.retryable = False
            results[proxy] = second

    return [results[proxy] for proxy in candidates]
