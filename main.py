import sys
import time
from pathlib import Path
import random


try:
    import argparse
    import asyncio
    import aiofiles
    from modules.validator import ProxyValidator
except (ModuleNotFoundError, ImportError) as e:
    print(f"\033[31m[CRITICAL]\033[0m missing dependency: {e}")
    sys.exit(1)


# ansi colors for verbose terminal output
CLR_CYAN = "\033[36m"
CLR_GREEN = "\033[32m"
CLR_YELLOW = "\033[33m"
CLR_RED = "\033[31m"
CLR_RESET = "\033[0m"


def parse_args() -> argparse.Namespace:
    """parse command line arguments for proxy validation."""
    parser = argparse.ArgumentParser(
        description="Dr-Scraper: High-performance Async Proxy Validator",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )

    parser.add_argument(
        "-u",
        "--url",
        type=str,
        default="http://httpbin.org/ip",
        help="target URL to validate proxies against",
    )
    parser.add_argument(
        "-t",
        "--timeout",
        type=float,
        default=random.uniform(1.0, 5.0),
        help="connection timeout per request in seconds",
    )
    parser.add_argument(
        "-pf",
        "--proxy-file",
        type=str,
        default=".data/proxies.txt",
        help="path to text file containing proxy list",
    )
    parser.add_argument(
        "--headers",
        type=str,
        default=None,
        help="custom request headers string (randomized if omitted)",
    )
    parser.add_argument(
        "-ua",
        "--user-agent",
        type=str,
        default=None,
        help="specify static User-Agent (randomized if omitted)",
    )
    parser.add_argument("--log", action="store_true", help="write to a logfile besides STDOUT")

    return parser.parse_args()


async def read_proxies(file_path: str) -> list[str]:
    """read and sanitize proxies asynchronously from file."""
    path = Path(file_path)
    if not path.is_file():
        print(f"{CLR_RED}[ERROR]{CLR_RESET} proxy file not found: '{file_path}'")
        return []

    try:
        async with aiofiles.open(path, mode="r", encoding="utf-8", errors="replace") as f:
            content = await f.read()
            # filter out empty lines and whitespaces
            proxies = [line.strip() for line in content.splitlines() if line.strip()]
            return proxies
    except Exception as e:
        print(f"{CLR_RED}[ERROR]{CLR_RESET} failed to read '{file_path}': {e}")
        return []


async def check_single_proxy(
    validator: ProxyValidator,
    url: str,
    proxy: str,
    timeout: float,
    headers: str | None,
    user_agent: str | None,
) -> str | None:
    """validate individual proxy and print status real-time."""
    is_valid = await validator.validate(
        url,
        proxy,
        timeout,
        headers,
        user_agent,
    )

    if is_valid:
        print(f"{CLR_GREEN}[VALID]{CLR_RESET} -> {proxy}")
        return proxy
    else:
        return None


async def main() -> None:
    args = parse_args()
    validator = ProxyValidator()

    # verbose banner startup info
    print(f"\n{CLR_CYAN}=== Dr-Scraper Proxy Validation Engine ==={CLR_RESET}")
    print(f"{CLR_CYAN}[CONFIG]{CLR_RESET} Target URL  : {args.url}")
    print(f"{CLR_CYAN}[CONFIG]{CLR_RESET} Timeout     : {args.timeout:.1f}s")
    print(f"{CLR_CYAN}[CONFIG]{CLR_RESET} Proxy File  : {args.proxy_file}")
    print(f"{CLR_CYAN}[CONFIG]{CLR_RESET} User-Agent  : {args.user_agent or 'RANDOMIZED (ACTIVE)'}")
    print(f"{CLR_CYAN}[CONFIG]{CLR_RESET} Headers     : {args.headers or 'RANDOMIZED (ACTIVE)'}")

    proxies = await read_proxies(args.proxy_file)

    if not proxies:
        print(f"\n{CLR_YELLOW}[WARN]{CLR_RESET} zero proxies loaded, exiting...")
        return

    print(f"{CLR_CYAN}[INIT]{CLR_RESET} loaded {len(proxies)} proxies. starting async verification loop...\n")

    # schedule tasks concurrently with asyncio.gather
    tasks = [
        check_single_proxy(
            validator=validator,
            url=args.url,
            proxy=p,
            timeout=args.timeout,
            headers=args.headers,
            user_agent=args.user_agent,
        )
        for p in proxies
    ]

    results = await asyncio.gather(*tasks)

    # filter out None values to keep valid proxies
    valid_proxies = [p for p in results if p is not None]

    if args.log:
      async with aiofiles.open("valid-proxies-log.txt", mode="w", errors="replace") as logfile:
        await logfile.write(f"({time.asctime()}) +> target {args.url}")
        for valid_proxy in valid_proxies:
          await logfile.write(f"({time.asctime}) {valid_proxy}\n")                                                                                                                                                                                                                                                          
    print(f"\n{CLR_CYAN}=== Validation Summary ==={CLR_RESET}")
    print(f"{CLR_GREEN}[STATS]{CLR_RESET} Total Passed : {len(valid_proxies)} / {len(proxies)}")
    print(f"{CLR_RED}[STATS]{CLR_RESET} Total Failed : {len(proxies) - len(valid_proxies)} / {len(proxies)}")


if __name__ == "__main__":
    asyncio.run(main())
