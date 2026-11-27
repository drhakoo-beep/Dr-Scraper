import random

class RequestHelper:
    """
    provides basic request needs.
    [User-Agent, Headers,...ETC]
    """

    def __init__(self):
        self.blocked_words: list[str] = [
            # cloudflare / turnstile / ray
            "attention required! | cloudflare",
            "cf-browser-verification",
            "cf-challenge",
            "just a moment...",
            "enable cookies and reload the page",
            "checking your browser before accessing",
            "security check",

            # datadome
            "datadome",
            "geo.captcha-delivery.com",
            "block.datadome.co",
            "please enable javascript to pass the security check",

            # akamai / imperva / incapsula
            "access denied",
            "incapsula_resource",
            "action show_security_check",
            "powered by imperva",

            # generic waf / captcha / bot status
            "bot detected",
            "automated access denied",
            "captcha-delivery",
            "g-recaptcha",
            "hcaptcha",
            "turnstile",
            "press & hold to confirm you are a human",
            "pardon our interruption",
            "verify you are a human",
            "too many requests",
            "rate limit exceeded",
            "ip has been temporarily blocked",
            "request blocked by security rules"
        ]

        self.referers: list[str] = [
        # search engines (most realistic organic entry)
        "https://www.google.com/",
        "https://www.google.com/search?q=",
        "https://www.bing.com/",
        "https://duckduckgo.com/",
        "https://search.yahoo.com/",
        "https://yandex.com/",

        # social media
        "https://t.co/",                 # x/twitter shortener
        "https://www.facebook.com/",
        "https://l.instagram.com/",
        "https://www.linkedin.com/",
        "https://www.reddit.com/",
        "https://news.ycombinator.com/", # hacker news
        "https://www.youtube.com/",
        ]


        self.user_agents = {
            "WINDOWS": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36",
            "MACOS": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36",
            "LINUX": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36",
            "ANDROID": "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Mobile Safari/537.36",
            "IOS": "Mozilla/5.0 (iPhone; CPU iPhone OS 18_3_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.3.1 Mobile/15E148 Safari/604.1",
            "CHROME OS": "Mozilla/5.0 (X11; CrOS x86_64 14541.0.0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36"
        }


    def get_human_headers(self,referer:str|None = None, ua_name:str|None = None) -> dict:
        """

        :param referer: specific referer, otherwise its chosen randomly
        :param ua_name: specific user-agent, otherwise its chosen randomly
        :return: dict with the full headers
        """


        # argument checks
        if referer is None:
            referer = random.choice(random.choice(self.referers))
        if ua_name is None or ua_name.upper() not in self.user_agents:
            ua_name = random.choice(random.choice( list ( self.user_agents.values() ) ) )


        # the logic
        headers = {
            "User-Agent": ua_name,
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
            "Referer": f"{referer}/"
        }

        return headers