# Scraping Free Money

Price intelligence and arbitrage toolkit for PC components. Scrapes a configurable set of retailers, computes net margins after fees, and identifies buy opportunities across a fixed catalog of SKUs.

---

## Business model

JIT (just-in-time) inventory arbitrage. The flow is:

1. Run the scraper across the SKU catalog to identify which components have strong margin potential
2. Acquire one unit of the top candidates, shoot professional photos, build listings on buy_sell platforms
3. Wait for a confirmed buyer
4. Only then purchase the cheapest available unit from a buy-side source and ship

No capital is locked up in inventory until a sale is confirmed. The scraper's job on the buy side is to give real-time floor prices so you know your margin is still positive before committing to a confirmed sale.

Professional presentation (clean photos, full specs visible) is a deliberate moat — it lets you price 5–10% above competing private listings and still win.

---

## Two operating modes

### Catalog mode
```bash
python main.py --catalog
```
Scrapes all 50 fixed SKUs across all available retailers. Used for periodic market monitoring and identifying which SKUs are worth listing.

### Query mode
```bash
python main.py --query
```
Interactive attribute-based search. You select a category (e.g. RAM), then filter by attributes (DDR type, CL, MHz) with multi-select. The tool generates all combinations via cartesian product and fetches prices for each from all retailers. Outputs a per-combination price table and a summary ranking all combinations by estimated net margin.

Example session:
```
Category: ['ssd', 'ram', 'gpu']
Select: ram

DDR:
  [0] DDR4
  [1] DDR5
Select (comma-separated, enter = all): 0,1

CL:
  [0] 16  [1] 18  [2] 20 ...
Select: 0,1

MHZ:
  [0] 3200  [1] 3600  [2] 4800  [3] 5600
Select: 0,1

8 combinations to fetch.
```

Output per combination:
```
RAM · DDR4 · CL16 · 3200MHz
──────────────────────────────────────────────
Retailer        Raw        After fee    Role
pccomponentes   €67.99     €67.99       reference
coolmod         €65.49     €65.49       reference
amazon          €62.00     €62.00       reference
ebay            €55.00     €48.04       buy_sell
wallapop        €45.00     €42.75       buy_sell
──────────────────────────────────────────────
Best buy:    Wallapop €45.00
Best ref:    Amazon €62.00
Est. margin: €17.00 (27.4%)
```

Followed by a summary table ranking all combinations by margin.

---

## Directory structure

```
pc-arb/
├── data/
│   ├── skus.json          # catalog of 50 tracked SKUs
│   ├── retailers.json     # retailer metadata and fee profiles
│   └── categories.json    # filterable attributes per category (for query mode)
├── scrapers/
│   ├── es/
│   │   ├── pccomponentes.py
│   │   └── coolmod.py
│   └── global/
│       ├── amazon.py
│       ├── ebay.py
│       └── wallapop.py
├── analyze.py             # margin math, ranking, report generation
├── query.py               # interactive prompt + cartesian product logic
├── main.py                # entry point, --catalog and --query modes
└── requirements.txt
```

Scrapers are grouped by geography because currency conversion and shipping cost estimation differ by region. Adding a new Spanish retailer is a new file in `scrapers/es/`. Adding a UK retailer is a new folder `scrapers/uk/` with a new file. Nothing existing changes.

---

## Data schemas

### `data/skus.json`

Fixed catalog of tracked components. `non_available_at` lists retailer IDs that do not carry this SKU — all other retailers in `retailers.json` are assumed available. Empty list means available everywhere.

```json
[
  {
    "id": "samsung-970-evo-plus-1tb",
    "name": "Samsung 970 EVO Plus 1TB NVMe",
    "category": "ssd",
    "non_available_at": ["coolmod"]
  }
]
```

Fields:

| Field | Type | Description |
|---|---|---|
| `id` | string | Unique slug identifier |
| `name` | string | Canonical product name used as search query |
| `category` | string | One of: `ssd`, `ram`, `gpu` |
| `non_available_at` | string[] | Retailer IDs that do not carry this SKU |

### `data/retailers.json`

Retailer metadata and fee profiles. Currency is always EUR for now — non-EUR retailers will require a conversion field when added.

```json
[
  { "id": "pccomponentes", "region": "es",     "currency": "EUR", "sell_fee_pct": 0.0,    "role": "reference" },
  { "id": "coolmod",       "region": "es",     "currency": "EUR", "sell_fee_pct": 0.0,    "role": "reference" },
  { "id": "amazon",        "region": "global", "currency": "EUR", "sell_fee_pct": 0.0,    "role": "reference" },
  { "id": "ebay",          "region": "global", "currency": "EUR", "sell_fee_pct": 0.1275, "role": "buy_sell"  },
  { "id": "wallapop",      "region": "global", "currency": "EUR", "sell_fee_pct": 0.05,   "role": "buy_sell"  }
]
```

Fields:

| Field | Type | Description |
|---|---|---|
| `id` | string | Unique identifier, matches scraper filename |
| `region` | string | `es`, `uk`, `us`, `global` |
| `currency` | string | ISO 4217 currency code |
| `sell_fee_pct` | float | Platform fee as a decimal (e.g. 0.1275 = 12.75%) |
| `role` | string | `reference`, `buy`, or `buy_sell` (see below) |

**Retailer roles:**

- `reference` — price signal only. Used to establish market price ceiling. You never buy from or list on these retailers. Examples: PCComponentes, Coolmod, Amazon.
- `buy` — source cheap units only, never list. Reserved for liquidation sellers and wholesale sources.
- `buy_sell` — source cheap units AND list to sell. Examples: eBay, Wallapop.

Margin is always computed as: `reference_price - buy_price - (buy_price * sell_fee_pct)`.

### `data/categories.json`

Defines filterable attributes per category, used exclusively by query mode.

```json
{
  "ram": {
    "attributes": {
      "ddr":  ["DDR4", "DDR5"],
      "cl":   [16, 18, 20, 22, 32, 36, 38, 40],
      "mhz":  [3200, 3600, 4000, 4800, 5200, 5600, 6000, 6400]
    }
  },
  "ssd": {
    "attributes": {
      "interface": ["NVMe", "SATA"],
      "capacity":  ["500GB", "1TB", "2TB", "4TB"]
    }
  },
  "gpu": {
    "attributes": {
      "brand": ["NVIDIA", "AMD"],
      "vram":  ["8GB", "12GB", "16GB", "24GB"]
    }
  }
}
```

---

## Scraper interface

Every scraper exposes a single function with the same signature:

```python
def fetch_prices(skus: list[dict], retailer: dict) -> list[dict]:
    ...
    return [
        {
            "sku_id": "samsung-970-evo-plus-1tb",
            "retailer_id": "pccomponentes",
            "price": 67.99,
            "url": "https://..."
        }
    ]
```

`main.py` loads all retailers, loads all SKUs, calls each scraper with the filtered list of SKUs available at that retailer, and collects results into a flat list passed to `analyze.py`.

Scraping strategy is search-based: each retailer in `retailers.json` will carry a `search_url` template (e.g. `https://www.pccomponentes.com/buscar/?query={name}`) and the scraper constructs requests from the SKU's `name` field. No hardcoded product URLs in `skus.json`. The scraper is responsible for matching the top result to the correct product variant.

---

## Planned retailer coverage

### Spain (`scrapers/es/`)
PCComponentes, Coolmod, Alternate, LDLC, MediaMarkt, PCBox, APP Informática, Wipoid, Aussar, VS Gamers, Xtremmedia, MasComponentes, Neobyte, Life Informática, Izar Micro, 4Frags, Red Computer, MSI Store, Hardware Online, Neobyte

### UK (`scrapers/uk/`)
Overclockers UK, Scan Computers, eBuyer

### US (`scrapers/us/`)
Newegg, Micro Center

### Global (`scrapers/global/`)
Amazon, eBay, Wallapop, El Corte Inglés, Game, Cyberpuerta, Caseking, Abctic

---

## Engineering principles

**YAGNI** — build for today's requirements only. No base classes, no interfaces, no utility files unless the Rule of Three demands them.

**KISS** — prefer a 20-line function over a 5-file design pattern. Locality of behavior: related logic lives together.

**AHA** — duplication is cheaper than the wrong abstraction. Wait until a pattern appears three times before extracting it. The correct abstraction will be obvious at that point.

---

## Current status

- [ ] `data/skus.json` — SSDs only (first batch)
- [ ] `data/retailers.json` — 5 retailers (pccomponentes, coolmod, amazon, ebay, wallapop)
- [ ] `data/categories.json` — ssd, ram, gpu attribute definitions
- [ ] `scrapers/es/pccomponentes.py`
- [ ] `scrapers/es/coolmod.py`
- [ ] `scrapers/global/amazon.py`
- [ ] `scrapers/global/ebay.py`
- [ ] `scrapers/global/wallapop.py`
- [ ] `analyze.py`
- [ ] `query.py`
- [ ] `main.py`