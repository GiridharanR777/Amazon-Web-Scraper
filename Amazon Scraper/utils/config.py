import os
from dataclasses import dataclass
from typing import List, Optional, Tuple

from dotenv import load_dotenv

try:
	import yaml  # type: ignore
except Exception:
	yaml = None


@dataclass
class ScraperConfig:
	amazon_base_url: str = "https://www.amazon.com"
	max_workers: int = 8
	request_timeout: int = 15
	retry_count: int = 2
	delay_range: Tuple[float, float] = (0.7, 2.1)
	proxy_list: List[str] = None  # type: ignore
	user_agents: List[str] = None  # type: ignore
	headless: bool = True
	download_images: bool = False
	inr_rate: float = 83.0


DEFAULT_USER_AGENTS: List[str] = [
	"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
	"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
	"Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:125.0) Gecko/20100101 Firefox/125.0",
]


def _parse_bool(value: Optional[str], default: bool) -> bool:
	if value is None:
		return default
	return value.strip().lower() in {"1", "true", "yes", "y"}


def _parse_float_pair(value: Optional[str], default: Tuple[float, float]) -> Tuple[float, float]:
	if not value:
		return default
	try:
		parts = [p.strip() for p in value.split(",") if p.strip()]
		if len(parts) != 2:
			return default
		return float(parts[0]), float(parts[1])
	except Exception:
		return default


def _parse_csv(value: Optional[str]) -> List[str]:
	if not value:
		return []
	return [p.strip() for p in value.split(",") if p.strip()]


def load_config(config_path: Optional[str] = None) -> ScraperConfig:
	"""Load configuration from environment and an optional YAML file.

	Environment variables override YAML values.
	"""
	# Load .env if present
	load_dotenv()

	yaml_data = {}
	if config_path and os.path.exists(config_path) and yaml is not None:
		with open(config_path, "r", encoding="utf-8") as f:
			yaml_data = yaml.safe_load(f) or {}

	def yget(key: str, default=None):
		return yaml_data.get(key, default)

	amazon_base_url = os.getenv("AMAZON_BASE_URL", yget("AMAZON_BASE_URL", "https://www.amazon.com"))
	max_workers = int(os.getenv("MAX_WORKERS", yget("MAX_WORKERS", 8)))
	request_timeout = int(os.getenv("REQUEST_TIMEOUT", yget("REQUEST_TIMEOUT", 15)))
	retry_count = int(os.getenv("RETRY_COUNT", yget("RETRY_COUNT", 2)))
	delay_range = _parse_float_pair(os.getenv("DELAY_RANGE", yget("DELAY_RANGE", None)), (0.7, 2.1))
	proxy_list = _parse_csv(os.getenv("PROXY_LIST", yget("PROXY_LIST", "")))
	user_agents = _parse_csv(os.getenv("USER_AGENTS", yget("USER_AGENTS", ""))) or DEFAULT_USER_AGENTS
	headless = _parse_bool(os.getenv("HEADLESS", str(yget("HEADLESS", True))), True)
	download_images = _parse_bool(os.getenv("DOWNLOAD_IMAGES", str(yget("DOWNLOAD_IMAGES", False))), False)
	inr_rate = float(os.getenv("INR_RATE", yget("INR_RATE", 83.0)))

	return ScraperConfig(
		amazon_base_url=amazon_base_url,
		max_workers=max_workers,
		request_timeout=request_timeout,
		retry_count=retry_count,
		delay_range=delay_range,
		proxy_list=proxy_list,
		user_agents=user_agents,
		headless=headless,
		download_images=download_images,
		inr_rate=inr_rate,
	)
