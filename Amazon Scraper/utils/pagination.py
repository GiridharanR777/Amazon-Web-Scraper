import urllib.parse
from typing import Generator, Optional


def build_search_url(base_url: str, keyword: str, page: int = 1) -> str:
	query = {"k": keyword}
	qs = urllib.parse.urlencode(query)
	url = f"{base_url.rstrip('/')}/s?{qs}"
	if page > 1:
		url += f"&page={page}"
	return url


def paginate(base_url: str, keyword: str, start_page: int = 1) -> Generator[str, None, None]:
	page = start_page
	while True:
		yield build_search_url(base_url, keyword, page)
		page += 1
