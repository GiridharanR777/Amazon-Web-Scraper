from __future__ import annotations

import re
import urllib.parse
from dataclasses import dataclass
from typing import List, Optional

from bs4 import BeautifulSoup


@dataclass
class Product:
	title: Optional[str]
	name: Optional[str]
	price: Optional[float]
	rating: Optional[float]
	reviews: Optional[int]
	availability: Optional[str]
	image_url: Optional[str]
	product_url: Optional[str]
	asin: Optional[str]
	currency: Optional[str]
	image_urls: Optional[List[str]]


_PRICE_RE = re.compile(r"([0-9]+(?:\.[0-9]{1,2})?)")
_RATING_RE = re.compile(r"([0-9]+(?:\.[0-9])?) out of 5")
_REVIEW_DIGITS_RE = re.compile(r"[^0-9]")
_BRAND_RE = re.compile(r'^[\s"\'\-]*(?P<brand>[A-Za-z][A-Za-z0-9+&\-]*)')


def _parse_price(text: str) -> Optional[float]:
	m = _PRICE_RE.search(text.replace(",", ""))
	if not m:
		return None
	try:
		return float(m.group(1))
	except ValueError:
		return None


def _parse_rating(text: str) -> Optional[float]:
	m = _RATING_RE.search(text)
	if not m:
		return None
	try:
		return float(m.group(1))
	except ValueError:
		return None


def _parse_reviews(text: str) -> Optional[int]:
	clean = _REVIEW_DIGITS_RE.sub("", text)
	if not clean:
		return None
	try:
		return int(clean)
	except ValueError:
		return None


def _extract_title_and_url(item, base_url: str) -> tuple[Optional[str], Optional[str]]:
	# Common title span inside H2 link
	title_span = item.select_one("h2 a span")
	if title_span and title_span.get_text(strip=True):
		title_link = title_span.find_parent("a")
		name = title_span.get_text(strip=True)
		product_href = title_link.get("href") if title_link else None
	else:
		# Fallback to direct link
		title_link = item.select_one("h2 a.a-link-normal, h2 a")
		name = title_link.get_text(strip=True) if title_link else None
		product_href = title_link.get("href") if title_link else None

	product_url = None
	if product_href:
		# Make absolute URL robustly
		abs_url = urllib.parse.urljoin(base_url.rstrip("/") + "/", product_href)
		# Canonicalize to /dp/ASIN when possible to avoid redirect/advert links
		asin_match = re.search(r"/dp/([A-Z0-9]{10})", abs_url)
		if not asin_match:
			asin_match = re.search(r"[?&/]asin=([A-Z0-9]{10})", abs_url, re.IGNORECASE)
		if asin_match:
			asin = asin_match.group(1)
			product_url = f"{base_url.rstrip('/')}/dp/{asin}"
		else:
			product_url = abs_url
	else:
		# Try to construct via ASIN present on container
		asin = item.get("data-asin")
	if asin:
			product_url = f"{base_url.rstrip('/')}/dp/{asin}"
	return name, product_url


def _extract_price(item) -> Optional[float]:
	# Preferred: a-offscreen contains full formatted price
	offscreen = item.select_one("span.a-price > span.a-offscreen, span[data-a-color='price'] span.a-offscreen")
	if offscreen and offscreen.get_text(strip=True):
		val = _parse_price(offscreen.get_text())
		if val is not None:
			return val
	# Fallback: whole + fraction
	whole = item.select_one("span.a-price-whole")
	frac = item.select_one("span.a-price-fraction")
	if whole:
		whole_text = whole.get_text(strip=True).replace(",", "")
		frac_text = (frac.get_text(strip=True) if frac else "00").strip()
		candidate = f"{whole_text}.{frac_text}"
		val = _parse_price(candidate)
		if val is not None:
			return val
	return None


def _is_sponsored(item) -> bool:
	# Look for Sponsored badge
	badge = item.select_one("span.s-label-popover-default, span.puis-sponsored-label-text, span.a-color-secondary")
	if badge and "Sponsored" in badge.get_text(strip=True):
		return True
	# Another common marker near the title
	near_title = item.select_one("h2 ~ div span:contains('Sponsored')")
	if near_title and "Sponsored" in near_title.get_text(strip=True):
		return True
	return False


def _extract_brand(name: Optional[str]) -> Optional[str]:
	if not name:
		return None
	text = name.strip().strip('"').strip()
	# Split by common separators and take the first segment
	first_part = re.split(r"[|,\-\u2013\u2014]", text, maxsplit=1)[0]
	# Brand is typically the first 1-2 tokens before model words/numbers
	tokens = first_part.split()
	# Remove leading generic words like Sponsored/Ad
	while tokens and tokens[0].lower() in {"sponsored", "ad", "brand"}:
		tokens.pop(0)
	if not tokens:
		return None
	# If first token is enclosed (e.g., ASUS), keep it; else combine first two if both alphabetic and short
	first = tokens[0]
	# If second token is all-caps brand extension (e.g., ROG, ThinkPad), include it
	if len(tokens) > 1 and tokens[1].isalpha() and (tokens[1].isupper() or tokens[1].istitle()) and len(tokens[1]) <= 8 and not re.search(r"\d", tokens[1]):
		candidate = f"{first} {tokens[1]}"
	else:
		candidate = first
	# Strip lingering quotes
	return candidate.strip('"').strip()


def parse_search_results(html: str, base_url: str, exclude_sponsored: bool = True, brand_only: bool = False) -> List[Product]:
	soup = BeautifulSoup(html, "html.parser")
	results: List[Product] = []
	for item in soup.select("div.s-main-slot div.s-result-item[data-component-type='s-search-result']"):
		if exclude_sponsored and _is_sponsored(item):
			continue
		name, product_url = _extract_title_and_url(item, base_url)
		# Enforce canonical product URL using ASIN; skip if no valid ASIN
		asin = (item.get("data-asin") or "").strip().upper() or None
		if (not asin) and product_url:
			m_asin = re.search(r"/DP/([A-Z0-9]{10})", product_url.upper())
			if m_asin:
				asin = m_asin.group(1)
		if not asin or len(asin) != 10:
			continue
		product_url = f"{base_url.rstrip('/')}/dp/{asin}/"

		# image url (and possible name fallback via alt)
		img_el = item.select_one("img.s-image")
		image_url = None
		image_urls: List[str] = []
		if img_el:
			# Prefer the highest quality available
			srcset = img_el.get("srcset")
			if srcset:
				# Use all entries as image_urls; last is highest density
				parts = [p.strip().split(" ")[0] for p in srcset.split(",") if p.strip()]
				if parts:
					image_urls = [urllib.parse.urljoin(base_url.rstrip("/") + "/", p) for p in parts]
					image_url = image_urls[-1]
			if not image_url:
				# Try common lazy-load attributes
				for attr in ("data-image-src", "data-src", "data-lazy-src", "src"):
					val = img_el.get(attr)
					if val:
						image_url = urllib.parse.urljoin(base_url.rstrip("/") + "/", val)
						break
		if not name and img_el and img_el.get("alt"):
			alt_text = img_el.get("alt").strip()
			if alt_text:
				# Reduce alt text to brand
				m = _BRAND_RE.match(alt_text)
				name = m.group("brand") if (m and m.group("brand")) else alt_text

		# brand option
		if brand_only:
			brand = _extract_brand(name)
			if brand:
				name = brand

		# price
		price = _extract_price(item)
		# currency symbol from offscreen text if present
		currency = None
		off = item.select_one("span.a-price > span.a-offscreen, span[data-a-color='price'] span.a-offscreen")
		if off and off.get_text(strip=True):
			mcur = re.match(r"\s*([^0-9\s]+)", off.get_text())
			if mcur:
				currency = mcur.group(1)

		# rating and reviews
		rating_el = item.select_one("span.a-icon-alt")
		rating = _parse_rating(rating_el.get_text()) if rating_el else None
		if rating is None:
			# Fallback to aria-label on rating span
			aria_rating_el = item.select_one("span[aria-label*='out of 5']")
			if aria_rating_el:
				text = aria_rating_el.get("aria-label") or aria_rating_el.get_text()
				rating = _parse_rating(text) if text else None
		reviews_el = (
			item.select_one("span[aria-label$='ratings'], span[aria-label$='rating'] + span")
			or item.select_one("span.a-size-base.s-underline-text")
			or item.select_one("span[aria-label*='ratings']")
			or item.select_one("span[dir='auto']")
		)
		reviews = _parse_reviews(reviews_el.get_text()) if reviews_el else None

		# availability (approximation; Amazon search page rarely shows)
		availability = None
		availability_el = item.select_one("span.a-color-success")
		if availability_el:
			availability = availability_el.get_text(strip=True)

		# title (full) from h2 span if available
		title_el = item.select_one("h2 a span")
		title = title_el.get_text(strip=True) if title_el else name

		# asin already extracted above

		results.append(Product(
			title=title,
			name=name,
			price=price,
			rating=rating,
			reviews=reviews,
			availability=availability,
			image_url=image_url,
			product_url=product_url,
			asin=asin,
			currency=currency,
			image_urls=image_urls or ([image_url] if image_url else None),
		))
	return results


def parse_product_detail(html: str) -> tuple[Optional[float], Optional[str]]:
	"""Parse product detail page HTML for price and availability."""
	soup = BeautifulSoup(html, "html.parser")
	price_text = None
	# Try core price blocks
	candidates = [
		"#corePriceDisplay_desktop_feature_div span.a-offscreen",
		"#apex_desktop span.a-offscreen",
		"span.a-price a-offscreen",
		"span.a-price > span.a-offscreen",
	]
	for sel in candidates:
		el = soup.select_one(sel)
		if el and el.get_text(strip=True):
			price_text = el.get_text(strip=True)
			break
	price_val = _parse_price(price_text) if price_text else None

	availability = None
	avail_el = soup.select_one("#availability .a-color-success, #availability span")
	if avail_el:
		availability = avail_el.get_text(strip=True)

	return price_val, availability


def find_next_page_url(html: str, base_url: str) -> Optional[str]:
	soup = BeautifulSoup(html, "html.parser")
	next_link = soup.select_one("a.s-pagination-next")
	if not next_link or "disabled" in next_link.get("class", []):
		return None
	href = next_link.get("href")
	if not href:
		return None
	if href.startswith("/"):
		return base_url.rstrip("/") + href
	return href
