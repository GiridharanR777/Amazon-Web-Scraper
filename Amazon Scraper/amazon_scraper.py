from __future__ import annotations

import concurrent.futures
import random
import time
from dataclasses import asdict
from datetime import datetime, UTC
from typing import List, Optional

from utils.config import ScraperConfig, load_config
from utils.filters import filter_by_availability, filter_by_price, filter_by_rating, sort_products
from utils.pagination import build_search_url, paginate
from utils.parsing import Product, find_next_page_url, parse_search_results, parse_product_detail
from utils.proxies import ProxyRotator
from utils.user_agents import UserAgentRotator
from utils.fetchers import RequestsFetcher, SeleniumFetcher
from storage.exporters import save_csv, save_excel, save_json


class AmazonScraper:
	def __init__(self, config: Optional[ScraperConfig] = None) -> None:
		self.config = config or load_config(None)
		self.ua_rotator = UserAgentRotator(self.config.user_agents)
		self.proxy_rotator = ProxyRotator(self.config.proxy_list)
		self.requests_fetcher = RequestsFetcher(
			timeout=self.config.request_timeout,
			retry_count=self.config.retry_count,
			proxy_rotator=self.proxy_rotator,
			ua_rotator=self.ua_rotator,
			delay_range=self.config.delay_range,
		)
		self.selenium_fetcher = SeleniumFetcher(
			headless=self.config.headless,
			timeout=self.config.request_timeout,
			proxy_rotator=self.proxy_rotator,
			ua_rotator=self.ua_rotator,
		)

	def _fetch_page(self, url: str) -> Optional[str]:
		# Try requests first; fall back to Selenium if likely blocked
		html = self.requests_fetcher.get(url)
		if html:
			return html
		return self.selenium_fetcher.get(url)

	def _enrich_product(self, product: Product) -> Product:
		if not product.product_url:
			return product
		html = self._fetch_page(product.product_url)
		if not html:
			return product
		price, availability = parse_product_detail(html)
		if price is not None:
			product.price = price
		if availability:
			product.availability = availability
		return product

	def search(self, keyword: str, max_pages: int = 3, min_price: Optional[float] = None, max_price: Optional[float] = None, min_rating: Optional[float] = None, require_available: bool = False, sort_key: Optional[str] = None, sort_desc: bool = False, max_workers: Optional[int] = None, enrich_details: bool = False, include_sponsored: bool = False, brand_only: bool = False) -> List[Product]:
		base_url = self.config.amazon_base_url
		urls: List[str] = []
		page = 1
		while page <= max_pages:
			urls.append(build_search_url(base_url, keyword, page))
			page += 1

		results: List[Product] = []
		workers = max_workers or self.config.max_workers
		with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
			future_to_url = {executor.submit(self._fetch_page, url): url for url in urls}
			for future in concurrent.futures.as_completed(future_to_url):
				url = future_to_url[future]
				try:
					html = future.result()
					if not html:
						continue
					page_products = parse_search_results(html, base_url, exclude_sponsored=not include_sponsored, brand_only=brand_only)
					results.extend(page_products)
				except Exception:
					continue
				time.sleep(random.uniform(*self.config.delay_range))

		if enrich_details:
			with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
				list(executor.map(self._enrich_product, results))

		# Filtering
		filtered: List[Product] = list(results)
		if min_price is not None or max_price is not None:
			filtered = filter_by_price(filtered, min_price, max_price)
		if min_rating is not None:
			filtered = filter_by_rating(filtered, min_rating)
		if require_available:
			filtered = filter_by_availability(filtered)
		if sort_key:
			filtered = sort_products(filtered, key=sort_key, reverse=sort_desc)
		return filtered

	def save(self, products: List[Product], fmt: str, path: str, add_timestamp: bool = False) -> tuple[str, int]:
		ts = datetime.now(UTC) if add_timestamp else None
		if fmt == "csv":
			return save_csv(products, path, timestamp=ts)
		if fmt == "json":
			return save_json(products, path, timestamp=ts)
		if fmt == "xlsx" or fmt == "excel":
			return save_excel(products, path, timestamp=ts)
		raise ValueError("Unsupported format: " + fmt)


if __name__ == "__main__":
	import argparse

	parser = argparse.ArgumentParser(description="Amazon search scraper")
	parser.add_argument("keyword", type=str, nargs="?", default=None, help="Search keyword (optional; prompts if omitted)")
	parser.add_argument("--pages", type=int, default=3)
	parser.add_argument("--min-price", type=float)
	parser.add_argument("--max-price", type=float)
	parser.add_argument("--min-rating", type=float)
	parser.add_argument("--available", action="store_true")
	parser.add_argument("--sort", type=str, choices=["price", "rating", "reviews"]) 
	parser.add_argument("--desc", action="store_true")
	parser.add_argument("--fmt", type=str, default="csv", choices=["csv", "json", "xlsx"]) 
	parser.add_argument("--out", type=str, default="output/results.csv")
	parser.add_argument("--track", action="store_true", help="Enable timestamp column for price tracking")
	parser.add_argument("--enrich-details", action="store_true", help="Visit product pages to improve price/availability")
	parser.add_argument("--include-sponsored", action="store_true", help="Include sponsored items in results")
	parser.add_argument("--brand-only", action="store_true", help="Use brand-only names instead of full titles")
	args = parser.parse_args()

	# Interactive prompts when keyword is not provided
	if not args.keyword:
		try:
			args.keyword = input("What item would you like to fetch? ").strip()
			if not args.keyword:
				raise ValueError
		except Exception:
			print("A keyword is required. Exiting.")
			raise SystemExit(2)
		# Optional quick prompt for pages
		try:
			pages_in = input(f"How many pages? [default {args.pages}]: ").strip()
			if pages_in:
				args.pages = int(pages_in)
		except Exception:
			pass

	scraper = AmazonScraper()
	products = scraper.search(
		keyword=args.keyword,
		max_pages=args.pages,
		min_price=args.min_price,
		max_price=args.max_price,
		min_rating=args.min_rating,
		require_available=args.available,
		sort_key=args.sort,
		sort_desc=args.desc,
		enrich_details=args.enrich_details,
		include_sponsored=args.include_sponsored,
		brand_only=args.brand_only,
	)
	path, saved_count = scraper.save(products, fmt=args.fmt, path=args.out, add_timestamp=args.track)
	print(f"Saved {saved_count} products to {path}")
