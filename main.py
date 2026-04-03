"""Main entrypoint: scrape PCComponentes prices and display as a table."""
from __future__ import annotations

import json
from pathlib import Path

from rich.console import Console
from rich.table import Table

from scrapers.es.pccomponentes import fetch_prices

BASE = Path(__file__).parent


def load_json(path: Path) -> list | dict:
    with path.open() as f:
        return json.load(f)


def main() -> None:
    retailers = load_json(BASE / "data" / "retailers.json")
    skus = load_json(BASE / "data" / "skus.json")

    pccomponentes = next(r for r in retailers if r["id"] == "pccomponentes")

    console = Console()
    console.print("\n[bold cyan]Fetching prices from PCComponentes…[/bold cyan]\n")

    results = fetch_prices(skus, pccomponentes)

    # Build a lookup for sku names
    sku_map = {s["id"]: s["name"] for s in skus}

    table = Table(title="PCComponentes Prices", show_lines=True)
    table.add_column("SKU", style="bold white", no_wrap=True)
    table.add_column("Price (EUR)", justify="right", style="green")
    table.add_column("URL", style="dim", overflow="fold")

    for row in results:
        name = sku_map.get(row["sku_id"], row["sku_id"])
        price = f"€{row['price']:.2f}" if row["price"] is not None else "[red]N/A[/red]"
        table.add_row(name, price, row["url"] or "")

    console.print(table)


if __name__ == "__main__":
    main()
