from amazon_scraper import AmazonScraper


def main() -> None:
	scraper = AmazonScraper()
	products = scraper.search(
		keyword="laptops",
		max_pages=3,
		min_price=None,
		max_price=None,
		min_rating=4.0,
		require_available=False,
		sort_key="price",
		sort_desc=False,
		enrich_details=False,
	)
	out_path, saved_count = scraper.save(products, fmt="csv", path="output/amazon_laptops.csv", add_timestamp=True)
	print(f"Saved {saved_count} items to {out_path}")


if __name__ == "__main__":
	main()
