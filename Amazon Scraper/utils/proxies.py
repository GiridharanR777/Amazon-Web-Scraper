import itertools
import random
from typing import Dict, Iterable, Iterator, List, Optional


class ProxyRotator:
	"""Round-robin proxy selection with random starting offset."""

	def __init__(self, proxies: Optional[List[str]] = None) -> None:
		self._proxies: List[str] = proxies or []
		self._cycle: Optional[Iterator[str]] = None
		if self._proxies:
			random.shuffle(self._proxies)
			self._cycle = itertools.cycle(self._proxies)

	def next_proxy(self) -> Optional[str]:
		if not self._cycle:
			return None
		return next(self._cycle)

	def requests_proxy(self) -> Optional[Dict[str, str]]:
		proxy = self.next_proxy()
		if not proxy:
			return None
		return {"http": proxy, "https": proxy}
