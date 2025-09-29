# Amazon Scraper

A Python tool to scrape Amazon search results for product data: name, price, rating, number of reviews, availability, and image URLs. Supports pagination, filtering/sorting, proxy usage, multi-threaded scraping, and export to CSV/JSON/Excel. Includes optional periodic price tracking.

## Important Notice
Scrape responsibly. Follow Amazon's Terms of Service and robots.txt. Use delays, proxies, and reasonable request rates. This project is for educational and research purposes only.

## Features
- Product search and extraction from Amazon search results
- Pagination handling across multiple pages
- Filtering and sorting by price, rating, availability
- Save to CSV, JSON, Excel
- Multi-threaded scraping
- Proxy support and user-agent rotation
- Optional image downloading
- Optional periodic price tracking

## Requirements
- Python 3.9+

Install dependencies:

```bash
pip install -r requirements.txt
```

## Quick Start
1. Create a `.env` (or edit `config.yaml`) for proxies and settings. See `.env.example`.
2. Run the example to scrape laptops and export to CSV:

```bash
python example_run.py
```

This will save a file under `output/amazon_laptops.csv`.

## Configuration
Configuration is read from environment variables (via `.env`) or a `config.yaml` (optional). Environment variables override `config.yaml`.

- `AMAZON_BASE_URL` (default: `https://www.amazon.com`)
- `MAX_WORKERS` (default: `8`)
- `REQUEST_TIMEOUT` seconds (default: `15`)
- `RETRY_COUNT` (default: `2`)
- `DELAY_RANGE` (default: `0.7,2.1`) random seconds between requests
- `PROXY_LIST` comma-separated HTTP proxies, e.g. `http://user:pass@host:port,http://host2:port`
- `USER_AGENTS` comma-separated UA strings; a default rotating list is included
- `HEADLESS` (default: `true`)
- `DOWNLOAD_IMAGES` (default: `false`)

## Running With Proxies
Add a comma-separated list of proxies in `.env`:

```
PROXY_LIST=http://user:pass@proxy1:8080,http://proxy2:8080
```

## Price Tracking
You can schedule periodic scraping by running `amazon_scraper.py` with the `--track` flag or using Windows Task Scheduler/cron to invoke `example_run.py` at intervals. Results will be appended with a timestamp column.

## Legal
This software is provided "as is" without warranty. You are responsible for how you use it.
