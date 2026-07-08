import requests
from bs4 import BeautifulSoup
import concurrent.futures
import sys
import time
import random
import os
import re
from urllib.parse import urlparse

GREEN = "\033[92m"
BLUE = "\033[94m"
YELLOW = "\033[93m"
RED = "\033[91m"
CYAN = "\033[96m"
WHITE = "\033[0m"
BOLD = "\033[1m"

RAW_BANNER = r"""
 ___________________________________________________________
/                                                           \
|   ______         _____                                    |
|   |  _  \       /  ___|                                   |
|   | | | |_ __   \ `--.  ___ _ __ __ _ _ __   ___ _ __     |
|   | | | | '__|   `--. \/ __| '__/ _` | '_ \ / _ \ '__|    |
|   | |/ /| |     /\__/ / (__| | | (_| | |_) |  __/ |       |
|   |___/ |_|     \____/ \___|_|  \__,_| .__/ \___|_|       |
|                                      | |                  |
|                                      |_|                  |
\___________________________________________________________/
"""

SOURCES = [
    "https://free-proxy-list.net/",
    "https://www.sslproxies.org/",
    "https://www.us-proxy.org/",
    "https://free-proxy-list.net/uk-proxy.html",
    "https://free-proxy-list.net/anonymous-proxy.html",
    "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt",
    "https://raw.githubusercontent.com/ShiftyTR/Proxy-List/master/http.txt",
    "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt",
    "https://raw.githubusercontent.com/mmpx12/proxy-list/master/http.txt",
    "https://raw.githubusercontent.com/proxifly/free-proxy-list/main/proxies/protocols/http/data.txt",
    "https://raw.githubusercontent.com/Zaeem20/FREE_PROXY_LIST/master/http.txt",
    "https://raw.githubusercontent.com/officialputuid/UKO-Proxy/master/http.txt",
    "https://raw.githubusercontent.com/Anonym0usWork12/Free-Proxy/master/http.txt",
    "https://raw.githubusercontent.com/ErcinDedeoglu/proxies/main/proxies/http.txt",
    "https://raw.githubusercontent.com/roosterkid/openproxylist/main/HTTPS_RAW.txt",
    "https://raw.githubusercontent.com/sunny9577/proxy-list/master/proxy-list-raw.txt",
    "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=http&timeout=10000&country=all&ssl=all&anonymity=all",
    "https://raw.githubusercontent.com/B4RC0D37/proxy-list/main/HTTP.txt",
    "https://raw.githubusercontent.com/hendrikbgr/Proxy-List/master/proxy-list.txt",
    "https://raw.githubusercontent.com/jetkai/proxy-list/main/online-proxies/txt/proxies-http.txt",
    "https://raw.githubusercontent.com/rdavydov/proxy-list/main/proxies/http.txt",
    "https://raw.githubusercontent.com/hookzof/socks5_list/master/proxy.txt",
    "https://raw.githubusercontent.com/vakhov/fresh-proxy-list/master/http.txt",
    "https://api.openproxylist.xyz/http.txt",
    "https://alexa.lrb.icu/http.txt",
    "https://raw.githubusercontent.com/andrei632/proxy-list/main/http.txt",
    "https://raw.githubusercontent.com/roma8n/proxy-list/main/proxies.txt",
    "https://raw.githubusercontent.com/MuRongPIG/Proxy-Master/main/http.txt",
    "https://raw.githubusercontent.com/asifrizme/proxy-list/master/http.txt",
    "https://raw.githubusercontent.com/saisuiu/uiu/main/free.txt"
]

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0"
]

def get_human_headers(base_domain):
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Sec-Fetch-User": "?1",
        "DNT": "1",
        "Referer": f"{base_domain}/"
    }

def read_old_proxies(file_name):
    old_set = set()
    if os.path.exists(file_name):
        try:
            with open(file_name, "r") as f:
                for line in f:
                    clean_line = line.strip()
                    if clean_line:
                        old_set.add(clean_line)
            print(f"{YELLOW}[*]{WHITE} Loaded {len(old_set)} existing IPs from '{file_name}'. Skipping duplicates.")
        except:
            pass
    return old_set

def raw_data_scraper(old_ips):
    print(f"{BLUE}[+]{WHITE} Scraping raw IPs from {len(SOURCES)} sources...")
    raw_proxies = set()
    default_headers = {"User-Agent": random.choice(USER_AGENTS)}
    ip_port_pattern = re.compile(r'\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}:[0-9]{1,5}\b')

    for url in SOURCES:
        try:
            response = requests.get(url, headers=default_headers, timeout=5)
            if not response.ok:
                continue

            if "raw.githubusercontent" in url or "api." in url or url.endswith(".txt"):
                found_ips = ip_port_pattern.findall(response.text)
                for ip_port in found_ips:
                    if ip_port not in old_ips:
                        raw_proxies.add(ip_port)
            else:
                soup = BeautifulSoup(response.text, 'html.parser')
                table = soup.find("tbody")
                if table:
                    for row in table.find_all("tr"):
                        columns = row.find_all("td")
                        if columns and len(columns) > 4:
                            ip = columns[0].text.strip()
                            port = columns[1].text.strip()
                            combined = f"{ip}:{port}"
                            anonymity = columns[4].text.lower()
                            if ("elite" in anonymity or "anonymous" in anonymity) and (combined not in old_ips):
                                raw_proxies.add(combined)
        except:
            continue

    raw_list = list(raw_proxies)
    random.shuffle(raw_list)
    print(f"{GREEN}[+]{WHITE} Pool synchronized. Total {len(raw_list)} unique raw IPs collected.")
    return raw_list

def dynamic_platform_test(proxy, target_url):
    proxy_format = {"http": f"http://{proxy}", "https": f"http://{proxy}"}

    time.sleep(random.uniform(0.1, 0.5))

    try:
        session = requests.Session()
        session.proxies = proxy_format
        session.headers.update(get_human_headers(target_url))

        res = session.get(target_url, timeout=4.0, allow_redirects=True)

        if res.status_code == 200:
            page_content = res.text.lower()

            bot_triggers = [
                "captcha", "robot check", "recaptcha", "hcaptcha",
                "cloudflare", "sucuri", "ddos protection", "access denied",
                "security check", "unusual traffic"
            ]

            if any(trigger in page_content for trigger in bot_triggers):
                return None

            return proxy

        elif res.status_code in [402, 403, 429]:
            return None

    except:
        pass
    return None

def main():
    print(f"{CYAN}{BOLD}{RAW_BANNER}")
    print(f"                {YELLOW}[ github:drhakoo-beep ]{WHITE}\n")

    user_input = input(f"{CYAN}[?] Target platform (e.g., example.com): {WHITE}").strip()
    if not user_input:
        print(f"{RED}[!] Target platform cannot be empty!{WHITE}")
        return

    user_input = user_input.replace("https://", "").replace("http://", "").replace("www.", "")
    target_url = f"https://www.{user_input}"

    file_name = input(f"{YELLOW}[?] Output file name (Default: proxy.txt): {WHITE}").strip()
    if not file_name:
        file_name = "proxy.txt"
    if not file_name.endswith(".txt"):
        file_name += ".txt"

    print("-" * 60)

    old_ips = read_old_proxies(file_name)
    raw_list = raw_data_scraper(old_ips)

    if not raw_list:
        print(f"{RED}[-]{WHITE} No valid IP candidates found.")
        return

    print(f"{BLUE}[+]{WHITE} Testing connection directly to: {CYAN}{target_url}{WHITE}")
    working_proxies = []
    total_tested = 0

    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=50) as executor:
            futures = {executor.submit(dynamic_platform_test, proxy, target_url): proxy for proxy in raw_list}

            for completed_future in concurrent.futures.as_completed(futures):
                total_tested += 1
                result = completed_future.result()

                if result:
                    working_proxies.append(result)
                    sys.stdout.write(f"\r\033[K{GREEN}[ SUCCESS ] -> {result}{WHITE}\n")

                sys.stdout.write(f"\r\033[K{YELLOW}Progress: [{total_tested}/{len(raw_list)}] | Active: {len(working_proxies)}{WHITE}")
                sys.stdout.flush()

    except KeyboardInterrupt:
        print(f"\n\n{RED}[!] Interrupted by user. Exiting...{WHITE}")
        os._exit(0)

    print(f"\n\n{GREEN}[+]{WHITE} Scan Finished. Total {GREEN}{len(working_proxies)}{WHITE} live IPs filtered.")

    if working_proxies:
        with open(file_name, "a") as f:
            for p in working_proxies:
                f.write(f"{p}\n")
        print(f"{GREEN}[+]{WHITE} Saved successfully to '{YELLOW}{file_name}{WHITE}'!\n")
    else:
        print(f"{RED}[-]{WHITE} No working IPs detected for this specific platform.")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n\n{RED}[!] Terminated.{WHITE}\n")
        os._exit(0)