# Dr-Scraper

**A modular, multi-protocol proxy scraper and validator written in Python.**

Dr-Scraper collects public HTTP, SOCKS4 and SOCKS5 proxies from multiple sources, validates them against a user-defined target and stores working results locally.

\<p align="center">   \<img src="amblem.png" width="300" alt="Dr-Scraper logo"> \</p>

\<p align="center">   \<img src="[https://img.shields.io/badge/Proxy-HTTP%20%7C%20SOCKS4%20%7C%20SOCKS5-orange?style=flat-square](https://img.shields.io/badge/Proxy-HTTP%20%7C%20SOCKS4%20%7C%20SOCKS5-orange?style=flat-square)">   \<img src="[https://img.shields.io/badge/License-MIT-green?style=flat-square](https://img.shields.io/badge/License-MIT-green?style=flat-square)">   \<img src="[https://img.shields.io/badge/Platform-Cross--Platform-lightgrey?style=flat-square](https://img.shields.io/badge/Platform-Cross--Platform-lightgrey?style=flat-square)">   \<img src="[https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square\&logo=python\&logoColor=white)">   \<img src="[https://img.shields.io/badge/Tests-22%20Passed-success?style=flat-square](https://img.shields.io/badge/Tests-22%20Passed-success?style=flat-square)"> \</p>

## Overview

Dr-Scraper is designed to automate proxy collection and validation through a modular workflow.

It retrieves proxy candidates from configured public sources, parses different list formats, removes duplicates and tests each candidate against a target website.

Validation results are classified into separate states to distinguish working proxies from unstable connections and permanent failures.

## Features

- **Multi-Protocol Support** — HTTP, SOCKS4 and SOCKS5.
- **Multiple Sources** — Collect proxies from 8 configured public source URLs.
- **Concurrent Scraping** — Fetch multiple sources simultaneously.
- **Concurrent Validation** — Validate multiple proxies in parallel.
- **Smart Retry System** — Retry temporarily unavailable sources and proxy connections.
- **Advanced Parsing** — Parse raw proxy lists and HTML tables.
- **Target-Based Validation** — Test proxies against a user-defined website.
- **Content Verification** — Compare proxy responses with the calibrated target page.
- **Challenge Detection** — Identify common CAPTCHA and anti-bot challenge pages.
- **Duplicate Filtering** — Remove duplicate proxy entries.
- **Automatic Saving** — Save newly validated working proxies.
- **Proxy State Classification** — Separate PASS, FLAKY, FAILED and UNAVAILABLE results.
- **Flaky Proxy Handling** — Identify proxies that recover after a delayed retry.
- **Prune Mode** — Revalidate saved proxies and remove confirmed failures.
- **SQLite History** — Store validation runs and proxy state history locally.
- **Source Statistics** — Track source collection and validation results.
- **Timeout Protection** — Control request duration and response size.

\<p align="center">
&#x20; \<img src="temsili.png" width="600" alt="Dr-Scraper terminal preview">
\</p>

## Validation Results

Dr-Scraper uses four result states:

| Status        | Description                                                    |
| ------------- | -------------------------------------------------------------- |
| `PASS`        | Proxy passed the validation process.                           |
| `FLAKY`       | Proxy failed initially but recovered during the delayed retry. |
| `FAILED`      | Proxy failed a permanent validation check.                     |
| `UNAVAILABLE` | Proxy remained unavailable after retry attempts.               |

Flaky proxies are not included in the output list by default. Use `--include-flaky` to save them as well.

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
│   ├── scraper.py
│   ├── parser.py
│   ├── validator.py
│   └── validation_runner.py
│
├── utils/
│   ├── __init__.py
│   ├── headers.py
│   ├── file_manager.py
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
├── drscraper.py
├── requirements.txt
├── LICENSE
└── README.md
```

## Installation

**Requirements**

- Python 3.9+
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
| `--prune`               | Revalidate saved proxies and remove confirmed failures.      |
| `--include-flaky`       | Include proxies recovered after delayed retry in the output. |
| `--no-retry`            | Disable delayed retries for temporary failures.              |
| `--retry-delay SECONDS` | Set the delay before retrying temporary failures.            |
| `--stats`               | Display saved validation history statistics.                 |
| `--history-db PATH`     | Set a custom SQLite history database path.                   |
| `--no-history`          | Disable validation history storage.                          |

### Revalidate Saved Proxies

Use `--prune` to include previously saved proxies in the validation process:

```bash
python drscraper.py --prune
```

Confirmed failures are removed from the saved list when pruning completes.

### Include Flaky Proxies

To also save proxies that recover after a delayed retry:

```bash
python drscraper.py --include-flaky
```

### View Validation Statistics

Display statistics from previous validation runs:

```bash
python drscraper.py --stats
```

### Disable Retry

Run validation without delayed retries:

```bash
python drscraper.py --no-retry
```

## Configuration

Adjust scraper settings in:

```text
config/settings.py
```

Available settings include:

| Setting                | Description                              |
| ---------------------- | ---------------------------------------- |
| `WORKERS`              | Concurrent proxy validation workers      |
| `SOURCE_WORKERS`       | Concurrent source download workers       |
| `SOURCE_TIMEOUT`       | Initial source request timeout           |
| `SOURCE_RETRY_TIMEOUT` | Timeout used during source retries       |
| `TEST_TIMEOUT`         | Individual proxy connection timeout      |
| `TOTAL_TIMEOUT`        | Maximum validation duration              |
| `CALIBRATION_TIMEOUT`  | Target calibration timeout               |
| `MAX_BODY_BYTES`       | Maximum response body size               |
| `RETRY_DELAY`          | Delay before retrying temporary failures |

Proxy sources can be managed in:

```text
config/sources.py
```

## Validation Tests

Dr-Scraper includes an automated test suite covering parsing, scraping, validation, retry handling and history storage.

Run all tests with:

```bash
python -m unittest discover -s tests -v
```

The current test suite contains **22 tests**.

## Local Data

Dr-Scraper stores validation history in a local SQLite database:

```text
drscraper.db
```

The database contains validation runs, proxy states and source statistics.

Working proxy addresses are saved separately in the selected output file, which defaults to `proxy.txt`.

These files are generated locally and are not required to be committed to the repository.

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

\<p align="center">
&#x20; \<b>Dr-Scraper\</b>
&#x20; \<br>
&#x20; \<i>Collect. Validate. Track.\</i>
\</p>
