# Dr-Scraper

**A modular, multi-protocol proxy scraper and validator written in Python.**

Dr-Scraper collects public HTTP, SOCKS4 and SOCKS5 proxies from multiple sources, validates them against a user-defined target, classifies connection results and stores validation history locally.

<p align="center">
&#x20; /<img src="amblem.png" width="300" alt="Dr-Scraper Logo">
</p>

<p align="center">
&#x20; \<img src="[https://img.shields.io/badge/Proxy-HTTP%20%7C%20SOCKS4%20%7C%20SOCKS5-orange?style=flat-square](https://img.shields.io/badge/Proxy-HTTP%20%7C%20SOCKS4%20%7C%20SOCKS5-orange?style=flat-square)">
&#x20; \<img src="[https://img.shields.io/badge/License-MIT-green?style=flat-square](https://img.shields.io/badge/License-MIT-green?style=flat-square)">
&#x20; \<img src="[https://img.shields.io/badge/Platform-Cross--Platform-lightgrey?style=flat-square](https://img.shields.io/badge/Platform-Cross--Platform-lightgrey?style=flat-square)">
&#x20; \<img src="[https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square\&logo=python\&logoColor=white)">
&#x20; \<img src="[https://img.shields.io/badge/Tests-22%20Passed-success?style=flat-square](https://img.shields.io/badge/Tests-22%20Passed-success?style=flat-square)">
</p>

## Overview

Dr-Scraper automates proxy collection and target-based validation through a modular workflow.

It retrieves proxy candidates from configured public sources, parses different list formats, removes duplicates and tests each candidate against a selected website.

Its validation engine distinguishes working proxies, unstable connections, permanent validation failures and temporarily unavailable endpoints.

## Features

- **Multi-Protocol Support** — HTTP, SOCKS4 and SOCKS5.
- **Multiple Sources** — Collect proxies from 8 configured public sources.
- **Concurrent Scraping** — Fetch multiple sources simultaneously.
- **Concurrent Validation** — Validate multiple proxies in parallel.
- **Smart Retry System** — Retry temporarily unavailable sources and proxy connections.
- **Advanced Parsing** — Parse raw proxy lists, HTML tables and bracketed IPv6 addresses.
- **Target-Based Validation** — Test proxies against a user-defined website.
- **Content Verification** — Compare proxy responses against the calibrated target host, page title and content marker.
- **Challenge Detection** — Identify common CAPTCHA and anti-bot challenge pages.
- **Fail-Closed Calibration** — Stop validation if the genuine target page cannot be identified.
- **Duplicate Filtering** — Avoid collecting previously saved entries.
- **Automatic Saving** — Save newly validated working proxies.
- **Proxy State Classification** — Separate PASS, FLAKY, FAILED and UNAVAILABLE results.
- **Flaky Proxy Handling** — Identify proxies that recover after a delayed retry.
- **Prune Mode** — Revalidate saved proxies and remove confirmed failures.
- **SQLite History** — Store validation runs and proxy state history locally.
- **Source Statistics** — Track source yield, duplicates, retries and validation results.
- **Timeout Protection** — Control request duration and response size.

\<p align="center">   \<img src="temsili.png" width="600" alt="Dr-Scraper terminal preview"> \</p>

## Validation Results

Dr-Scraper uses four validation states:

| Status        | Description                                                                                                                      |
| ------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| `PASS`        | Proxy passed the first validation attempt.                                                                                       |
| `FLAKY`       | Proxy initially encountered a temporary issue but recovered during the delayed retry.                                            |
| `FAILED`      | Proxy failed a permanent validation check.                                                                                       |
| `UNAVAILABLE` | Proxy could not be validated successfully. When retries are enabled, this means it remained unavailable after one delayed retry. |

Flaky proxies are excluded from the output file by default. Use `--include-flaky` to include them.

During `--prune`, previously saved proxies that receive a FLAKY result are preserved in the saved list.

An `UNAVAILABLE` result does not necessarily mean that a proxy is permanently dead. Temporary network conditions and target availability can affect validation results. When `--no-retry` is used, temporary failures are classified without a second attempt.

## Installation

### Requirements

- Python 3.10+
- pip

Clone the repository:

```bash
git clone https://github.com/drhakoo-beep/Dr-Scraper.git
cd Dr-Scraper
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Usage

Start Dr-Scraper:

```bash
python drscraper.py
```

Enter the target website and output filename when prompted.

The default output filename is:

```text
proxy.txt
```

### Command-Line Options

| Option                  | Description                                                  |
| ----------------------- | ------------------------------------------------------------ |
| `--prune`               | Re-test saved proxies and remove confirmed failures.         |
| `--include-flaky`       | Include proxies recovered after delayed retry in the output. |
| `--no-retry`            | Disable delayed retries for temporary failures.              |
| `--retry-delay SECONDS` | Set the delay before retrying temporary failures.            |
| `--stats`               | Display saved proxy history statistics.                      |
| `--history-db PATH`     | Set a custom SQLite history database path.                   |
| `--no-history`          | Disable validation history storage.                          |

### Revalidate Saved Proxies

Use `--prune` to include previously saved proxies in the validation process:

```bash
python drscraper.py --prune
```

Confirmed failures are removed from the saved list. Proxies that remain unavailable are preserved.

### Retry Configuration

Disable delayed retries:

```bash
python drscraper.py --no-retry
```

Set a custom retry delay:

```bash
python drscraper.py --retry-delay 30
```

### Include Flaky Proxies

Include proxies that recover after a delayed retry:

```bash
python drscraper.py --include-flaky
```

### View Validation Statistics

Display locally stored validation statistics:

```bash
python drscraper.py --stats
```

### Custom History Database

Choose a custom SQLite database path:

```bash
python drscraper.py --stats --history-db ./data/proxy-history.db
```

Disable history storage:

```bash
python drscraper.py --no-history
```

## Configuration

Adjust scraper settings in:

```text
config/settings.py
```

| Setting                | Description                                    |
| ---------------------- | ---------------------------------------------- |
| `WORKERS`              | Concurrent proxy validation workers            |
| `SOURCE_WORKERS`       | Concurrent source download workers             |
| `SOURCE_TIMEOUT`       | Initial source request timeout                 |
| `SOURCE_RETRY_TIMEOUT` | Timeout used during source retries             |
| `TEST_TIMEOUT`         | Individual proxy request timeout               |
| `TOTAL_TIMEOUT`        | Maximum validation response duration           |
| `CALIBRATION_TIMEOUT`  | Direct target calibration timeout              |
| `MAX_BODY_BYTES`       | Maximum response body size                     |
| `RETRY_DELAY`          | Delay before retrying temporary proxy failures |
| `HISTORY_DB`           | Local SQLite history database path             |

Proxy sources can be managed in:

```text
config/sources.py
```

## Project Structure

```text
Dr-Scraper/
│
├── config/
│   ├── __init__.py
│   ├── settings.py
│   └── sources.py
│
├── core/
│   ├── __init__.py
│   ├── parser.py
│   ├── scraper.py
│   ├── validation_runner.py
│   └── validator.py
│
├── utils/
│   ├── __init__.py
│   ├── file_manager.py
│   ├── headers.py
│   ├── history.py
│   └── url_tools.py
│
├── tests/
│   ├── test_history.py
│   ├── test_parser.py
│   ├── test_scraper.py
│   ├── test_validation_runner.py
│   └── test_validator.py
│
├── amblem.png
├── temsili.png
├── drscraper.py
├── requirements.txt
├── LICENSE
├── .gitignore
└── README.md
```

## Validation Tests

Dr-Scraper includes automated tests covering:

- Proxy parsing and address validation
- HTML table parsing
- Source scraping and duplicate handling
- Retry behavior
- Proxy state classification
- Target calibration
- Content and redirect validation
- SQLite history
- Keyboard interruption handling

Run the test suite:

```bash
python -m unittest discover -s tests -v
```

The current test suite contains 22 tests.

## Local Data

Dr-Scraper stores validation history in a local SQLite database:

```text
drscraper.db
```

The database stores validation runs, proxy states and source statistics.

Working proxy addresses are saved separately in the selected output file, which defaults to:

```text
proxy.txt
```

Both files are generated locally. They are not required to be committed to the repository.

## Disclaimer

Dr-Scraper collects publicly available proxy addresses. Public proxies may be unreliable, insecure or operated by unknown parties.

**Never use public proxies for sensitive information, account credentials or private communications.**

Use this tool responsibly and only test websites you own or have permission to access.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

## Support

For questions, feedback or suggestions:

- [gokaltinhakan68@gmail.com](mailto\:gokaltinhakan68@gmail.com)
- [drhako42@gmail.com](mailto\:drhako42@gmail.com)

---

<p align="center">
&#x20; \<b>Dr-Scraper\</b>
&#x20; \<br>
&#x20; \<i>Collect. Validate. Track.\</i>
</p>
