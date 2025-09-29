from __future__ import annotations

import os
from datetime import datetime
from typing import Iterable, List, Optional

import pandas as pd

from utils.parsing import Product
from utils.config import load_config


def _to_records(products: Iterable[Product], timestamp: Optional[datetime] = None) -> List[dict]:
	config = load_config(None)
	records: List[dict] = []
	for p in products:
		# Currency defaulting: assume $ for Amazon US if missing
		currency_value = p.currency or "$"
		# Compute INR only when base currency is not already INR
		inr_price = None
		if p.price is not None:
			if str(currency_value).strip().upper() in {"INR", "₹"}:
				inr_price = p.price
			else:
				inr_price = p.price * config.inr_rate
		# Prefer a fuller title over brand-only names
		title_value = p.title or p.name
		if p.name and title_value:
			short_brand_candidates = {"HP", "ASUS", "LENOVO", "DELL", "ACER", "APPLE", "MSI", "GIGABYTE", "INHONLAP", "KAIGERR"}
			if (len(title_value) <= 6) or (title_value.strip().upper() in short_brand_candidates):
				if len(p.name) > len(title_value):
					title_value = p.name
		# Format price as "$price" (convert all to USD)
		formatted_price = None
		if p.price is not None:
			# Convert to USD if needed
			usd_price = p.price
			if str(currency_value).strip().upper() in {"INR", "₹"}:
				# Convert INR to USD using the exchange rate
				usd_price = p.price / config.inr_rate
			formatted_price = f"${usd_price:.2f}"
		
		records.append({
			"title": title_value,
			"price": formatted_price,
			"rating": p.rating,
			"reviews": p.reviews,
			"availability": p.availability,
			"product_url": p.product_url,
			"image_url": p.image_url,
			"timestamp": timestamp.isoformat() if timestamp else None,
		})
	return records


def save_csv(products: Iterable[Product], path: str, timestamp: Optional[datetime] = None) -> str:
	os.makedirs(os.path.dirname(path), exist_ok=True)
	df = pd.DataFrame(_to_records(products, timestamp))
	# Always remove 'availability' column from CSV output if present
	if 'availability' in df.columns:
		df = df.drop(columns=['availability'])
	# Drop duplicate rows by product_url
	if not df.empty and 'product_url' in df.columns:
		df = df.drop_duplicates(subset=['product_url'], keep='first')
	# Filter out products without prices (remove N/A and missing prices)
	if 'price' in df.columns:
		# Remove rows where price is NaN, None, or "N/A"
		df = df[df['price'].notna()]
		df = df[df['price'] != 'N/A']
		df = df[df['price'] != '']
	# Drop columns that are entirely empty/NaN or blank strings
	if not df.empty:
		# 1) Remove columns that are all NaN
		df = df.dropna(axis=1, how='all')
		# 2) Remove columns where all non-NaN values are blank strings
		empty_cols: List[str] = []
		for col in df.columns:
			series = df[col]
			non_na = series.dropna()
			if len(non_na) == 0:
				continue
			if all((str(v).strip() == "") for v in non_na):
				empty_cols.append(col)
		if empty_cols:
			df = df.drop(columns=empty_cols)
		# 3) Optionally remove columns with high missing ratio (NaN or blank strings)
		# Configure via env var DROP_EMPTY_COL_THRESHOLD (0.0-1.0). Default 1.0 (only drop if 100% empty)
		try:
			threshold_str = os.getenv("DROP_EMPTY_COL_THRESHOLD", "1.0").strip()
			missing_threshold = max(0.0, min(1.0, float(threshold_str)))
		except Exception:
			missing_threshold = 1.0
		if missing_threshold < 1.0:
			cols_to_drop: List[str] = []
			row_count = len(df)
			for col in df.columns:
				series = df[col]
				missing_count = series.isna().sum() + series.fillna("").apply(lambda v: str(v).strip() == "").sum()
				# Values that are NaN are already counted once; the blank-string check runs on fillna("")
				missing_ratio = float(missing_count) / float(row_count) if row_count else 1.0
				if missing_ratio >= missing_threshold:
					cols_to_drop.append(col)
			if cols_to_drop:
				df = df.drop(columns=cols_to_drop)
	df.to_csv(path, index=False)
	return path, len(df)


def save_json(products: Iterable[Product], path: str, timestamp: Optional[datetime] = None) -> str:
	os.makedirs(os.path.dirname(path), exist_ok=True)
	df = pd.DataFrame(_to_records(products, timestamp))
	df.to_json(path, orient="records", indent=2)
	return path, len(df)


def save_excel(products: Iterable[Product], path: str, timestamp: Optional[datetime] = None) -> str:
	os.makedirs(os.path.dirname(path), exist_ok=True)
	df = pd.DataFrame(_to_records(products, timestamp))
	df.to_excel(path, index=False)
	return path, len(df)
