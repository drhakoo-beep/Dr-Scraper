import argparse
import math
import os
import sqlite3
import sys
from collections import Counter

from config.settings import (
    GREEN,
    BLUE,
    YELLOW,
    RED,
    CYAN,
    WHITE,
    BOLD,
    WORKERS,
    RETRY_DELAY,
    HISTORY_DB,
    show_banner,
)
from core.scraper import raw_data_scraper
from core.validator import calibrate_target
from core.validation_runner import validate_many
from utils.file_manager import (
    read_old_proxies,
    load_saved_candidates,
    prepare_output_file,
    append_proxy,
    rewrite_proxies,
)
from utils.history import HistoryStore
from utils.url_tools import normalize_target


def parse_args():
    parser = argparse.ArgumentParser(
        description="Dr-Scraper collects public proxies and validates them against a selected target."
    )
    parser.add_argument("--prune", action="store_true", help="Re-test saved proxies and remove confirmed failures")
    parser.add_argument("--retry-delay", type=float, default=RETRY_DELAY, help="Delay in seconds before retrying temporary failures")
    parser.add_argument("--no-retry", action="store_true", help="Disable delayed retry for temporary failures")
    parser.add_argument("--include-flaky", action="store_true", help="Also save proxies recovered by the delayed retry")
    parser.add_argument("--history-db", default=HISTORY_DB, help="SQLite history database path")
    parser.add_argument("--no-history", action="store_true", help="Do not save validation history")
    parser.add_argument("--stats", action="store_true", help="Show saved proxy history statistics")
    return parser.parse_args()


def print_history(path):
    try:
        history = HistoryStore(path)
    except (OSError, sqlite3.Error) as error:
        print(f"{RED}[!] Could not open history database: {error}{WHITE}")
        return

    try:
        totals, recent, sources = history.summary()
        print(f"{CYAN}{BOLD}Dr-Scraper History{WHITE}")
        print("-" * 60)
        for status in ("passed", "flaky", "failed", "unavailable"):
            print(f"{status.capitalize():14} {totals.get(status, 0)}")
        if recent:
            print("\nRecent runs:")
            for target, started, candidates, passed, flaky, failed, unavailable in recent:
                print(
                    f"{started} | {target} | {candidates} checked | "
                    f"passed {passed} | flaky {flaky} | failed {failed} | unavailable {unavailable}"
                )
        else:
            print("No validation history found yet.")
        if sources:
            print("\nSource performance (lifetime):")
            for (
                url, checks, successes, total, unique, duplicates, duration,
                tested, passed, flaky, failed, unavailable,
            ) in sources:
                average = duration // max(1, checks)
                usable = passed + flaky
                rate = (usable / tested * 100) if tested else 0.0
                print(
                    f"{url}\n  runs {checks} | non-empty {successes} | proxies {total} | "
                    f"new {unique} | duplicates {duplicates} | avg {average} ms\n  "
                    f"validated {tested} | usable {usable} ({rate:.1f}%) | "
                    f"failed {failed} | unavailable {unavailable}"
                )
    finally:
        history.close()


def progress_report(done, total, result, phase):
    if phase == "retry_wait":
        print(
            f"\n{YELLOW}[*]{WHITE} {total} temporary failures queued for a delayed retry. "
            f"Waiting before rechecking..."
        )
        return

    if result is not None and result.status == "passed":
        sys.stdout.write(
            f"\r\033[K{GREEN}[ PASS ]{WHITE} {result.protocol}://{result.address} "
            f"({result.response_ms} ms)\n"
        )
    elif phase == "retry" and result is not None and result.status == "flaky":
        sys.stdout.write(
            f"\r\033[K{YELLOW}[ FLAKY ]{WHITE} {result.protocol}://{result.address} "
            f"recovered after retry ({result.response_ms} ms)\n"
        )

    label = "Retry progress" if phase == "retry" else "Progress"
    sys.stdout.write(
        f"\r\033[K{YELLOW}{label}: [{done}/{total}]{WHITE}"
    )
    sys.stdout.flush()


def main():
    args = parse_args()

    if not math.isfinite(args.retry_delay) or args.retry_delay < 0:
        print(f"{RED}[!] Retry delay must be a finite, non-negative number.{WHITE}")
        return

    if args.stats:
        print_history(args.history_db)
        return

    if os.name == "nt":
        os.system("")

    print(f"{CYAN}{BOLD}", end="")
    show_banner()
    print(f"                {YELLOW}[ github:drhakoo-beep ]{WHITE}\n")

    user_input = input(f"{CYAN}[?] Target platform (e.g., example.com): {WHITE}").strip()
    if not user_input:
        print(f"{RED}[!] Target platform cannot be empty!{WHITE}")
        return

    target_url = normalize_target(user_input)
    if not target_url:
        print(f"{RED}[!] '{user_input}' is not a valid domain or URL.{WHITE}")
        return

    file_name = input(f"{YELLOW}[?] Output file name (Default: proxy.txt): {WHITE}").strip()
    if not file_name:
        file_name = "proxy.txt"
    if not file_name.lower().endswith(".txt"):
        file_name += ".txt"

    print("-" * 60)
    old_ips = read_old_proxies(file_name)
    raw_list, source_reports = raw_data_scraper(old_ips, include_stats=True)
    old_candidates = load_saved_candidates(file_name) if args.prune else []

    if args.prune:
        old_set = set(old_candidates)
        raw_list = old_candidates + [item for item in raw_list if item not in old_set]
        print(f"{YELLOW}[*]{WHITE} --prune: re-testing {len(old_candidates)} saved proxies too.")

    if not raw_list:
        if not args.no_history:
            try:
                empty_history = HistoryStore(args.history_db)
                empty_run = empty_history.start_run(target_url, 0)
                empty_history.record_source_results(empty_run, source_reports)
                empty_history.record_source_validations(empty_run, source_reports, [])
                empty_history.finish_run(empty_run, {})
                empty_history.close()
            except (OSError, sqlite3.Error) as error:
                print(f"{YELLOW}[!]{WHITE} Could not save source history: {error}")
        print(f"{RED}[-]{WHITE} No proxy candidates found.")
        return

    print(
        f"{BLUE}[+]{WHITE} Testing connection directly to: "
        f"{CYAN}{target_url}{WHITE}"
    )
    marker = calibrate_target(target_url)
    if marker:
        print(
            f"{BLUE}[+]{WHITE} Content check active (host, page title, and '{marker.marker}')."
        )
    else:
        print(
            f"{RED}[!] Could not identify the real target page. Validation stopped "
            f"to avoid false-positive results. Try a stable page with a recognizable title or brand."
        )
        return

    retry_delay = None if args.no_retry else args.retry_delay
    if retry_delay is not None:
        print(f"{BLUE}[+]{WHITE} Temporary connection failures will be retried after {retry_delay:g}s.")

    history = None
    run_id = None
    if not args.no_history:
        try:
            history = HistoryStore(args.history_db)
            run_id = history.start_run(target_url, len(raw_list))
        except (OSError, sqlite3.Error) as error:
            print(f"{YELLOW}[!]{WHITE} History disabled for this run: {error}")
            history = None

    if history and run_id is not None:
        try:
            history.record_source_results(run_id, source_reports)
        except sqlite3.Error as error:
            print(f"{YELLOW}[!]{WHITE} Source history could not be saved: {error}")

    try:
        results = validate_many(
            raw_list,
            target_url,
            marker,
            workers=WORKERS,
            retry_delay=retry_delay,
            progress=progress_report,
        )
    except KeyboardInterrupt:
        print(f"\n{RED}[!] Validation interrupted.{WHITE}")
        if history:
            history.close()
        return

    print()
    counts = Counter(result.status for result in results)
    result_by_proxy = {result.proxy: result for result in results}

    if history and run_id is not None:
        for result in results:
            history.record_result(run_id, target_url, result)
        history.record_source_validations(run_id, source_reports, results)
        history.finish_run(run_id, counts)
        history.close()

    passed = [result for result in results if result.status == "passed"]
    flaky = [result for result in results if result.status == "flaky"]
    unavailable = [result for result in results if result.status == "unavailable"]
    failed = [result for result in results if result.status == "failed"]

    print(f"\n{GREEN}[+]{WHITE} Validation finished.")
    print(f"{GREEN}Passed:      {len(passed)}{WHITE}")
    print(f"{YELLOW}Flaky:       {len(flaky)}{WHITE}")
    print(f"{RED}Failed:      {len(failed)}{WHITE}")
    print(f"{YELLOW}Unavailable: {len(unavailable)}{WHITE}")

    if flaky:
        print(
            f"{YELLOW}[*]{WHITE} Flaky proxies recovered after a delayed retry. "
            f"Use --include-flaky to add them to the output list."
        )

    prepare_output_file(file_name)
    saved = set(old_ips)
    new_saved = 0
    for result in results:
        if result.status == "passed" or (args.include_flaky and result.status == "flaky"):
            if append_proxy(file_name, saved, result.protocol, result.address):
                new_saved += 1

    if args.prune:
        old_set = set(old_candidates)
        retained = set()
        for proxy in old_candidates:
            result = result_by_proxy.get(proxy)
            if result and result.status != "failed":
                retained.add(f"{proxy[0]}://{proxy[1]}")
        for result in results:
            if result.proxy not in old_set and (
                result.status == "passed" or (args.include_flaky and result.status == "flaky")
            ):
                retained.add(f"{result.protocol}://{result.address}")
        rewrite_proxies(file_name, sorted(retained))
        removed = len(old_candidates) - sum(
            1 for proxy in old_candidates
            if result_by_proxy.get(proxy) and result_by_proxy[proxy].status != "failed"
        )
        print(
            f"{GREEN}[+]{WHITE} Pruned {removed} confirmed failures; "
            f"{len(retained)} entries retained. Unavailable entries were preserved."
        )

    print(f"{GREEN}[+]{WHITE} Added {new_saved} new entries to '{file_name}'.")
    if history and not args.no_history:
        print(f"{BLUE}[+]{WHITE} Validation history saved to '{args.history_db}'.")

    if failed:
        reasons = Counter(result.reason for result in failed)
        print(f"\n{CYAN}Failure details:{WHITE}")
        for reason, count in reasons.most_common(8):
            print(f"  {reason}: {count}")


if __name__ == "__main__":
    if sys.version_info < (3, 9):
        sys.exit("Python 3.9 or newer is required.")
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n\n{RED}[!] Terminated.{WHITE}\n")
