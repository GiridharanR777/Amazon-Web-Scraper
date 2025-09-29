import random
import time
from typing import Optional

import requests
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import WebDriverException
from webdriver_manager.chrome import ChromeDriverManager

from .proxies import ProxyRotator
from .user_agents import UserAgentRotator


class RequestsFetcher:
	def __init__(self, timeout: int, retry_count: int, proxy_rotator: Optional[ProxyRotator], ua_rotator: UserAgentRotator, delay_range: tuple[float, float]) -> None:
		self.timeout = timeout
		self.retry_count = retry_count
		self.proxy_rotator = proxy_rotator
		self.ua_rotator = ua_rotator
		self.delay_range = delay_range

	def get(self, url: str) -> Optional[str]:
		last_error: Optional[Exception] = None
		for _ in range(self.retry_count + 1):
			try:
				headers = {"User-Agent": self.ua_rotator.next(), "Accept-Language": "en-US,en;q=0.9"}
				proxies = self.proxy_rotator.requests_proxy() if self.proxy_rotator else None
				resp = requests.get(url, headers=headers, proxies=proxies, timeout=self.timeout)
				if resp.status_code == 200 and '<title dir="ltr">Robot Check</title>' not in resp.text:
					return resp.text
				time.sleep(random.uniform(*self.delay_range))
			except Exception as e:
				last_error = e
				time.sleep(random.uniform(*self.delay_range))
		return None


class SeleniumFetcher:
	def __init__(self, headless: bool, timeout: int, proxy_rotator: Optional[ProxyRotator], ua_rotator: UserAgentRotator) -> None:
		self.headless = headless
		self.timeout = timeout
		self.proxy_rotator = proxy_rotator
		self.ua_rotator = ua_rotator

	def _build_driver(self) -> webdriver.Chrome:
		options = Options()
		if self.headless:
			options.add_argument("--headless=new")
		options.add_argument("--disable-gpu")
		options.add_argument("--no-sandbox")
		options.add_argument("--disable-dev-shm-usage")
		options.add_argument(f"--user-agent={self.ua_rotator.next()}")
		proxy = self.proxy_rotator.next_proxy() if self.proxy_rotator else None
		if proxy:
			options.add_argument(f"--proxy-server={proxy}")
		service = Service(ChromeDriverManager().install())
		return webdriver.Chrome(service=service, options=options)

	def get(self, url: str) -> Optional[str]:
		driver: Optional[webdriver.Chrome] = None
		try:
			driver = self._build_driver()
			driver.set_page_load_timeout(self.timeout)
			driver.get(url)
			time.sleep(2)
			html = driver.page_source
			if '<title dir="ltr">Robot Check</title>' in html:
				return None
			return html
		except WebDriverException:
			return None
		finally:
			if driver is not None:
				driver.quit()
