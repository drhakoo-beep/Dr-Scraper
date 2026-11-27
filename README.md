# Dr-Scraper
Professional IP address scraper.


<p align="center">
  <img src="IP-Address-and-Proxy-Scraper.jpg.webp" width="600">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-yellow?logo=python&logoColor=black">
</p>

# Target-Oriented Stealth Proxy Checker & Scraper (`drscraper.py`)

A concurrent, stealthy proxy scraper and verification tool written in Python. It scrapes raw HTTP/HTTPS proxies from multiple cybersecurity sources and validates them directly against a user-defined target domain using browser human-simulation techniques.

---

## 🚀 Key Features

* **Direct Page Testing:** Hits the target's homepage directly instead of standard endpoints to ensure the proxy actually works for live web scraping.
* **Smart Anti-Bot Detection:** Filters out fake `200 OK` responses by scanning HTML content for blockages, captchas, Cloudflare turnstiles, and drops non-working logs on `402`, `403`, or `429` status codes.
* **Human Browser Simulation:** Rotates random modern User-Agents, simulates realistic connection headers (`Sec-Fetch`, `Accept-Language`, etc.), and adds randomized human-like delays.
* **Duplicate Prevention:** Reads your existing output file before scraping to prevent processing and saving duplicate IPs.
* **Multi-Threaded Performance:** Powered by Python's `ThreadPoolExecutor` for concurrent scanning.

---



# 🐉 Linux Setup
​Open your Kali Linux terminal and execute these commands:

```bash
sudo apt update

sudo apt install git python3-pip -y

pip install requests beautifulsoup4 --break-system-packages

python3 drscraper.py

```
---




# 📱 Termux (Android) Setup
Open your Termux terminal and execute the following commands in order:

```bash
pkg update && pkg upgrade -y

pkg install python git -y

pip install requests beautifulsoup4

python drscraper.py

```
---


# 🛠️ How to Use
​Launch the script using python drscraper.py or python3 drscraper.py.
​Target Platform: Enter your target domain when prompted (e.g., example.com). Do not worry about adding https:// or www., the tool formats it automatically.
​Output File: Specify the output text file name (Press Enter to default to proxy.txt).
​Processing: The tool will clean duplicates, scrape fresh candidates, and test them concurrently. Live proxies will log as [ SUCCESS ] and automatically append to your text file.


# 📥 How to Download (Repository Cloning)

To download this project directly onto your system using the terminal, run the following command:

```bash
git clone https://github.com/drhakoo-beep/Dr-Scraper

cd Dr-Scraper
```
​
## ⚖️ License & Disclaimer
​This project is licensed under the MIT License. This tool is designed purely for educational purposes, ethical web scraping, and authorized network optimization. The developer is not responsible for any misuse.

## Support

gokaltinhakan68@gmail.com
