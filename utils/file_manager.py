import os

from config.settings import YELLOW, WHITE
from core.parser import parse_raw_proxies


def read_old_proxies(file_name):
    """Return a set holding every saved line both with and without its scheme."""
    old_set = set()
    line_count = 0

    if os.path.exists(file_name):
        try:
            with open(file_name, "r", encoding="utf-8", errors="replace") as file:
                for line in file:
                    clean_line = line.strip()
                    if not clean_line:
                        continue
                    line_count += 1
                    old_set.add(clean_line)
                    if "://" in clean_line:
                        old_set.add(clean_line.split("://", 1)[1])

            print(f"{YELLOW}[*]{WHITE} Loaded {line_count} existing IP entries from '{file_name}'. Skipping duplicates.")
        except OSError:
            pass

    return old_set


def load_saved_candidates(file_name):
    """Saved entries as [(protocol, address)] so they can be re-tested (--prune)."""
    candidates = set()
    try:
        with open(file_name, "r", encoding="utf-8", errors="replace") as file:
            for line in file:
                candidates |= parse_raw_proxies(line, "http")
    except OSError:
        pass
    return sorted(candidates)


def prepare_output_file(file_name):
    """Make sure appending can't glue a new entry onto an unterminated last line."""
    try:
        if os.path.exists(file_name) and os.path.getsize(file_name) > 0:
            with open(file_name, "rb") as file:
                file.seek(-1, os.SEEK_END)
                last = file.read(1)
            if last not in (b"\n", b"\r"):
                with open(file_name, "a", encoding="utf-8") as file:
                    file.write("\n")
    except OSError:
        pass


def append_proxy(file_name, saved, protocol, address):
    """Write one proxy immediately (so Ctrl+C / crashes lose nothing).

    `saved` is the in-memory set of what the file already holds. Returns True
    if a new line was written.
    """
    entry = f"{protocol}://{address}"
    if entry in saved or address in saved:
        return False

    with open(file_name, "a", encoding="utf-8") as file:
        file.write(f"{entry}\n")

    saved.add(entry)
    saved.add(address)
    return True


def rewrite_proxies(file_name, entries):
    """Atomically replace the file content (used by --prune)."""
    temp_name = f"{file_name}.tmp"
    with open(temp_name, "w", encoding="utf-8") as file:
        for entry in entries:
            file.write(f"{entry}\n")
    os.replace(temp_name, file_name)
