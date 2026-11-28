# Dr-Scraper

**A modular proxy scraper and platform-based proxy validator written in Python.**

Dr-Scraper collects public HTTP, SOCKS4 and SOCKS5 proxies from multiple sources, validates them against a user-defined target and saves working results automatically.

<p align="center">
  <img src="IP-Address-and-Proxy-Scraper.jpg.webp" width="600">
</p>

```html
<div align="center">

[![Proxy](https://img.shields.io/badge/Proxy-HTTP%20%7C%20SOCKS4%20%7C%20SOCKS5-orange?style=flat-square)](https://img.shields.io/badge/Proxy-HTTP%20%7C%20SOCKS4%20%7C%20SOCKS5-orange?style=flat-square)
[![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)](https://img.shields.io/badge/License-MIT-green?style=flat-square)
[![Platform](https://img.shields.io/badge/Platform-Cross--Platform-lightgrey?style=flat-square)](https://img.shields.io/badge/Platform-Cross--Platform-lightgrey?style=flat-square)
[![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white)

</div>
```

## Features

- **35 Source URLs** — Collect proxies from multiple public sources.
- **Multi-Protocol Support** — HTTP, SOCKS4 and SOCKS5.
- **Concurrent Scraping** — Fetch multiple sources simultaneously.
- **Smart Retry System** — Retry temporarily unreachable sources.
- **Advanced Parsing** — Supports raw proxy lists and HTML tables.
- **Target-Based Validation** — Test proxies against a specific website.
- **Content Verification** — Compare proxy responses with the original target page.
- **Challenge Detection** — Identify common CAPTCHA and anti-bot challenge pages.
- **Duplicate Filtering** — Avoid collecting previously saved entries.
- **Instant Saving** — Save each working proxy immediately.
- **Prune Mode** — Re-test previously saved proxies and remove entries that fail validation.
- **Timeout Protection** — Limit request duration and response size.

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
│   └── validator.py
│
├── utils/
│   ├── __init__.py
│   ├── headers.py
│   ├── file_manager.py
│   └── url_tools.py
│
├── drscraper.py
├── requirements.txt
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

### Revalidate Saved Proxies

Use `--prune` to include previously saved proxies in the validation process:

```bash
python drscraper.py --prune
```

Only proxies that pass the validation process are retained when pruning completes.

## Configuration

Adjust scraper settings in:

```text
config/settings.py
```

Available settings include:

| Setting | Description |
|---|---|
| `WORKERS` | Concurrent proxy validation workers |
| `SOURCE_WORKERS` | Concurrent source download workers |
| `SOURCE_TIMEOUT` | Initial source request timeout |
| `SOURCE_RETRY_TIMEOUT` | Timeout used during retries |
| `TEST_TIMEOUT` | Individual connection timeout |
| `TOTAL_TIMEOUT` | Maximum validation duration |
| `MAX_BODY_BYTES` | Maximum response body size |

Proxy sources can be managed in:

```text
config/sources.py
```

## Disclaimer

Dr-Scraper collects publicly available proxy addresses. Public proxies may be unreliable, insecure or operated by unknown parties.

**Never use public proxies for sensitive information, account credentials or private communications.**

Use this tool responsibly and only test websites you own or have permission to access.

## License

This project is licensed under the MIT License.

## Support

gokaltinhakan68@gmail.com
drhako42@gmail.com
