from __future__ import annotations

from typing import Callable, Iterable, List, Optional

from .parsing import Product


def filter_by_price(products: Iterable[Product], min_price: Optional[float] = None, max_price: Optional[float] = None) -> List[Product]:
	result: List[Product] = []
	for p in products:
		if p.price is None:
			continue
		if min_price is not None and p.price < min_price:
			continue
		if max_price is not None and p.price > max_price:
			continue
		result.append(p)
	return result


def filter_by_rating(products: Iterable[Product], min_rating: Optional[float] = None) -> List[Product]:
	result: List[Product] = []
	for p in products:
		if p.rating is None:
			continue
		if min_rating is not None and p.rating < min_rating:
			continue
		result.append(p)
	return result


def filter_by_availability(products: Iterable[Product], required_substring: str = "in stock") -> List[Product]:
	needle = required_substring.lower()
	return [p for p in products if (p.availability or "").lower().find(needle) >= 0]


def sort_products(products: Iterable[Product], key: str = "price", reverse: bool = False) -> List[Product]:
	key_fn: Callable[[Product], tuple] | Callable[[Product], float] | Callable[[Product], int]
	if key == "price":
		return sorted(products, key=lambda p: (p.price is None, p.price or 0.0), reverse=reverse)
	if key == "rating":
		return sorted(products, key=lambda p: (p.rating is None, p.rating or 0.0), reverse=reverse)
	if key == "reviews":
		return sorted(products, key=lambda p: (p.reviews is None, p.reviews or 0), reverse=reverse)
	return list(products)
