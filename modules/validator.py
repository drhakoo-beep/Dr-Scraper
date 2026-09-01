import aiohttp
import asyncio
from modules.requests_helper import RequestHelper

class ProxyValidator:
    def __init__(self,semaphore_count:int=500):
        self.request_helper = RequestHelper()
        self.semaphore = asyncio.Semaphore(semaphore_count)

    async def  validate(self, site:str, proxy:str, timeout:float, headers:dict|None = None, ua_name:str|None = None) -> bool:
        """
        valides a proxy against a given website

        :param site: the target website
        :param proxy: the proxy server
        :param timeout: timeout in seconds
        :param headers: headers
        :param ua_name: user agent name ( for specific user agents )
        :return: True if 200 and no blocked words found in the html, False otherwise
        """

        # argument checks
        if headers is None:
            if ua_name:
                headers = self.request_helper.get_human_headers(ua_name)
            else:
                headers = self.request_helper.get_human_headers()


        # the logic
        try:
            async with self.semaphore:
                async with aiohttp.ClientSession() as session:
                    async with session.get(site, headers=headers, timeout=timeout, proxy=proxy) as resp:

                        resp.raise_for_status()
                        html = await resp.text()

                        if html.lower() in self.request_helper.blocked_words:
                            return False
                        else:
                            return True


        except (asyncio.TimeoutError, aiohttp.ClientError):
            return False