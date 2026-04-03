"""Scraper for PCComponentes (Spain) — static HTML with JSON-LD structured data.

Uses curl_cffi to impersonate a Chrome TLS fingerprint, which is required to
bypass the WAF that blocks plain httpx/requests traffic.
"""
from __future__ import annotations

import json
import time
import random
import urllib.parse

from bs4 import BeautifulSoup
from curl_cffi import requests as cffi_requests

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "es-ES,es;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}


def _build_url(search_url_template: str, name: str) -> str:
    return search_url_template.replace("{name}", urllib.parse.quote_plus(name))


def _extract_first_result(html: str) -> dict | None:
    """Parse the JSON-LD ItemList and return the first product's data."""
    soup = BeautifulSoup(html, "lxml")
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or "")
        except (json.JSONDecodeError, AttributeError):
            continue
        if data.get("@type") == "ItemList":
            items = data.get("itemListElement", [])
            if not items:
                return None
            product = items[0].get("item", {})
            # Price lives inside offers.price
            price = (product.get("offers") or {}).get("price")
            url = product.get("url")
            name = product.get("name")
            if price is not None:
                return {"name": name, "price": float(price), "url": url}
    return None


def fetch_prices(skus: list[dict], retailer: dict) -> list[dict]:
    """Fetch the best-match price for each SKU from PCComponentes.

    Returns a list of dicts with keys: sku_id, retailer_id, price, url.
    price is None when no result was found.
    """
    retailer_id = retailer["id"]
    search_url_template = retailer["search_url"]
    results: list[dict] = []

    session = cffi_requests.Session(impersonate="chrome124")
    session.headers.update(_HEADERS)

    try:
        for sku in skus:
            if retailer_id in (sku.get("non_available_at") or []):
                continue

            url = _build_url(search_url_template, sku["name"])
            try:
                response = session.get(url, timeout=15)
                response.raise_for_status()
                hit = _extract_first_result(response.text)
            except Exception:
                hit = None

            results.append(
                {
                    "sku_id": sku["id"],
                    "retailer_id": retailer_id,
                    "price": hit["price"] if hit else None,
                    "url": hit["url"] if hit else url,
                }
            )

            # polite delay between requests
            time.sleep(random.uniform(1.0, 2.0))
    finally:
        session.close()

    return results
