import itertools
import random
from typing import Iterator, List


class UserAgentRotator:
	def __init__(self, user_agents: List[str]) -> None:
		if not user_agents:
			raise ValueError("user_agents must not be empty")
		random.shuffle(user_agents)
		self._cycle: Iterator[str] = itertools.cycle(user_agents)

	def next(self) -> str:
		return next(self._cycle)
