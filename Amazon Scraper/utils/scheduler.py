import threading
import time
from datetime import timedelta
from typing import Callable


class RepeatingTimer:
	"""A simple repeating timer that runs a function at fixed intervals.

	Not precise for sub-minute timing but sufficient for periodic scraping.
	"""

	def __init__(self, interval_seconds: int, function: Callable[[], None]) -> None:
		self.interval_seconds = interval_seconds
		self.function = function
		self._stop_event = threading.Event()
		self._thread = threading.Thread(target=self._run, daemon=True)

	def _run(self) -> None:
		while not self._stop_event.is_set():
			start = time.time()
			try:
				self.function()
			except Exception:
				pass
			elapsed = time.time() - start
			remaining = max(0.0, self.interval_seconds - elapsed)
			self._stop_event.wait(remaining)

	def start(self) -> None:
		self._thread.start()

	def stop(self) -> None:
		self._stop_event.set()
		self._thread.join(timeout=5)
