# ============================================================
# 01_extract_bronze.py
# Downloads the latest ONS Retail Sales Index CSV from the
# ONS Beta API and saves it untouched to data/bronze/.
# ============================================================

import requests
import pandas as pd
from pathlib import Path

# API base URL and a User-Agent header (some APIs reject
# requests with no User-Agent, so we set a generic one).
BASE = "https://api.beta.ons.gov.uk/v1"
HEADERS = {"User-Agent": "Mozilla/5.0"}

# Make sure the Bronze folder exists before writing to it.
Path("data/bronze").mkdir(parents=True, exist_ok=True)

# ------------------------------------------------------------
# STEP 1: Ask the API for the list of versions of this dataset
# ------------------------------------------------------------
versions_url = f"{BASE}/datasets/retail-sales-index/editions/time-series/versions"
resp = requests.get(versions_url, headers=HEADERS)
resp.raise_for_status()  # raises an error if the API returns 4xx/5xx

# The response has an "items" list. We pick the one with the
# highest version number, so a new ONS release is picked up
# automatically without changing this script.
items = resp.json()["items"]
latest = max(items, key=lambda v: v["version"])

# ------------------------------------------------------------
# STEP 2: Read the CSV download link from the API response
# ------------------------------------------------------------
# We do NOT hard-code the CSV URL. We read it from the API,
# so this script keeps working when a new version is published.
csv_url = latest["downloads"]["csv"]["href"]
print(f"Latest version: {latest['version']}, CSV: {csv_url}")

# ------------------------------------------------------------
# STEP 3: Download the CSV and save it raw to Bronze
# ------------------------------------------------------------
# We save the exact bytes the API returned, with no filtering
# or renaming. This is the raw source of truth for the project.
csv_resp = requests.get(csv_url, headers=HEADERS, timeout=120)
csv_resp.raise_for_status()

with open("data/bronze/retail-sales-index.csv", "wb") as f:
    f.write(csv_resp.content)

# ------------------------------------------------------------
# STEP 4: Quick sanity check
# ------------------------------------------------------------
# Read the saved file back and print its row count and columns.
# If these look wrong, stop before running Silver.
df = pd.read_csv("data/bronze/retail-sales-index.csv")
print(f"Bronze rows: {len(df)}")
print(f"Columns: {df.columns.tolist()}")