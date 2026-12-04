import shutil

GREEN = "\033[92m"
BLUE = "\033[94m"
YELLOW = "\033[93m"
RED = "\033[91m"
CYAN = "\033[96m"
WHITE = "\033[0m"
BOLD = "\033[1m"

WORKERS = 50
SOURCE_WORKERS = 10
SOURCE_TIMEOUT = 5
SOURCE_RETRY_TIMEOUT = 8
TEST_TIMEOUT = 2.5
TOTAL_TIMEOUT = 5.0
CALIBRATION_TIMEOUT = 7.0
MAX_BODY_BYTES = 300_000
RETRY_DELAY = 5.0
HISTORY_DB = "drscraper.db"

RAW_BANNER = r"""
    _
 __| |  _ _    ___ __  _ _  __ _  _ __  ___  _ _
/ _` | | '_|  (_-</ _|| '_|/ _` || '_ \/ -_)| '_|
\__,_| |_|    /__/\__||_|  \__,_|| .__/\___||_|
                                 |_|
"""


def show_banner():
    width = shutil.get_terminal_size((80, 24)).columns
    lines = RAW_BANNER.strip("\n").splitlines()
    max_width = max(map(len, lines))

    if width >= max_width:
        print(RAW_BANNER)
        return

    for line in lines:
        print(line.rstrip())
