import argparse
import concurrent.futures
import os
import sys

from config.settings import (
    GREEN,
    BLUE,
    YELLOW,
    RED,
    CYAN,
    WHITE,
    BOLD,
    WORKERS,
    show_banner,
)

from core.scraper import raw_data_scraper
from core.validator import dynamic_platform_test, calibrate_target
from utils.file_manager import (
    read_old_proxies,
    load_saved_candidates,
    prepare_output_file,
    append_proxy,
    rewrite_proxies,
)
from utils.url_tools import normalize_target


def parse_args():
    parser = argparse.ArgumentParser(
        description="Dr-Scraper: scrape free proxies and test them against a specific site."
    )
    parser.add_argument(
        "--prune",
        action="store_true",
        help="also re-test proxies already in the output file and remove the dead "
             "ones when the run finishes (only the proxies that pass are kept)",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    if os.name == "nt":
        os.system("")  

    print(f"{CYAN}{BOLD}", end="")
    show_banner()
    print(f"                {YELLOW}[ github:drhakoo-beep ]{WHITE}\n")

    user_input = input(
        f"{CYAN}[?] Target platform (e.g., example.com): {WHITE}"
    ).strip()

    if not user_input:
        print(f"{RED}[!] Target platform cannot be empty!{WHITE}")
        return

    target_url = normalize_target(user_input)
    if not target_url:
        print(f"{RED}[!] '{user_input}' is not a valid domain or URL.{WHITE}")
        return

    file_name = input(
        f"{YELLOW}[?] Output file name (Default: proxy.txt): {WHITE}"
    ).strip()

    if not file_name:
        file_name = "proxy.txt"

    if not file_name.endswith(".txt"):
        file_name += ".txt"

    print("-" * 60)

    old_ips = read_old_proxies(file_name)
    raw_list = raw_data_scraper(old_ips)

    old_candidates = []
    if args.prune:
        old_candidates = load_saved_candidates(file_name)
        old_set = set(old_candidates)
        raw_list = old_candidates + [item for item in raw_list if item not in old_set]
        print(f"{YELLOW}[*]{WHITE} --prune: re-testing {len(old_candidates)} saved proxies too.")

    if not raw_list:
        print(f"{RED}[-]{WHITE} No valid IP candidates found.")
        return

    print(
        f"{BLUE}[+]{WHITE} Testing connection directly to: "
        f"{CYAN}{target_url}{WHITE}"
    )

    marker = calibrate_target(target_url)
    if marker:
        print(f"{BLUE}[+]{WHITE} Content check active (real page contains '{marker}').")
    else:
        print(
            f"{YELLOW}[*]{WHITE} Could not calibrate content check "
            f"(site not reachable directly / no usable name). Using block-page detection only."
        )

    prepare_output_file(file_name)
    saved = set(old_ips)

    working_proxies = []
    total_tested = 0
    executor = concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS)

    try:
        futures = [
            executor.submit(dynamic_platform_test, proxy, target_url, marker)
            for proxy in raw_list
        ]

        for completed_future in concurrent.futures.as_completed(futures):
            total_tested += 1

            try:
                result = completed_future.result()
            except Exception:
                result = None

            if result:
                working_proxies.append(result)
                protocol, address = result
                append_proxy(file_name, saved, protocol, address)  
                sys.stdout.write(
                    f"\r\033[K{GREEN}[ SUCCESS ] -> "
                    f"{protocol}://{address}{WHITE}\n"
                )

            sys.stdout.write(
                f"\r\033[K{YELLOW}Progress: "
                f"[{total_tested}/{len(raw_list)}] | "
                f"Active: {len(working_proxies)}{WHITE}"
            )
            sys.stdout.flush()

    except KeyboardInterrupt:
        executor.shutdown(wait=False, cancel_futures=True)
        print(
            f"\n\n{RED}[!] Interrupted by user.{WHITE} "
            f"{len(working_proxies)} working proxies were already saved to '{file_name}'."
        )
        os._exit(0)

    executor.shutdown(wait=True)

    print(
        f"\n\n{GREEN}[+]{WHITE} Scan Finished. Total "
        f"{GREEN}{len(working_proxies)}{WHITE} live IPs filtered."
    )

    if not working_proxies:
        print(
            f"{RED}[-]{WHITE} No working IPs detected "
            f"for this specific platform."
        )
        return

    if args.prune:
        verified = sorted({f"{protocol}://{address}" for protocol, address in working_proxies})
        verified_old = {f"{p}://{a}" for p, a in old_candidates} & set(verified)
        removed = len(old_candidates) - len(verified_old)
        rewrite_proxies(file_name, verified)
        print(f"{GREEN}[+]{WHITE} Pruned {removed} dead entries; {len(verified)} proxies kept.")

    print(
        f"{GREEN}[+]{WHITE} Saved successfully to "
        f"'{YELLOW}{file_name}{WHITE}'!\n"
    )


if __name__ == "__main__":
    if sys.version_info < (3, 9):
        sys.exit("Python 3.9 or newer is required.")
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n\n{RED}[!] Terminated.{WHITE}\n")
        os._exit(0)
