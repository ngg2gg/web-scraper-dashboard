# PricePilot · web-scraper-dashboard

A self-hosted competitor price monitor for e-commerce teams. Match listings by SKU, compare offers over time, check availability, and receive an alert when a competitor changes a price.

**[Quick start](#quick-start) · [Try a price change](#try-a-price-change) · [Architecture](#architecture) · [Tests](#tests) · [MIT license](LICENSE)**

![PricePilot market overview showing four price series, recent changes and the competitor comparison table](docs/overview.png)

[Scraper configuration](docs/scraper.png) · [Mobile dashboard](docs/mobile.png)

## Quick start

Install Docker with the Compose v2 or later CLI and Linux container support. Start Docker, open a terminal in the repository root, and run the following commands. The first build downloads Chromium and the application dependencies.

```sh
cp .env.example .env
docker compose up --build -d --wait
docker compose ps
```

In PowerShell, use `Copy-Item .env.example .env` for the first command. Keep your existing `.env` on subsequent runs.

| Service | Address |
| --- | --- |
| Dashboard | [127.0.0.1:8180](http://127.0.0.1:8180) |
| Local demonstration store | [127.0.0.1:8181](http://127.0.0.1:8181) |
| FastAPI documentation | [127.0.0.1:8180/docs](http://127.0.0.1:8180/docs) |
| Database and Redis health | [127.0.0.1:8180/api/health](http://127.0.0.1:8180/api/health) |

The one-shot `setup` service runs Alembic and seeds an empty database with 24 products, 96 listings and 14,164 observations. An exit code of 0 is expected for this service. The demo uses invented prices and retailer names for illustration. **All demo scraping targets the local store.** No retailer credentials or outside requests are required for collection.

Stop the stack with `docker compose down`. PostgreSQL data persists in a named volume. Start it again with `docker compose up -d --wait`. Discounts on the fixture site reset when the store process restarts.

## Try a price change

1. Open the [rendered headphone offer](http://127.0.0.1:8181/products/0/3) and select **Toggle $10 discount**. The initial $339.99 price becomes $329.99.
2. In **Scrapers**, search for `WH-1000XM5`. Select **Run** on the Walmart row. This offer inserts its fields with JavaScript. The [Amazon fixture](http://127.0.0.1:8181/products/0/1) serves static HTML.
3. Watch **Job history** until the worker reports success. Open **Price alerts** to inspect the change. Select the product to see its offers, source links and chart.
4. Toggle the discount again and run the scraper to record the restoration.

For an automated round trip, run `python scripts/smoke.py` with Python 3.12 or later on the host. This test requires a running demo without outbound channels. It queues four real jobs, verifies the price change, and restores the starting price in a cleanup step. The observations and job records remain available for inspection.

## Using the dashboard

- **Overview** shows 7, 14, 30 or 90 UTC days. Hover over a chart, change products, or toggle individual stores in the legend. Each point represents the last observation of that day. Lines connect sampled values across gaps. The database retains individual observations, including intraday changes.
- **Products** supports SKU, title and store search, stock and market-position filters, column sorting, and pagination. Click a row to inspect all of its sources. **Export** includes the latest offer for every matching SKU across all pages, in CSV or XLSX.
- **Competitors** summarizes coverage and availability. Store names link to the matching products.
- **Price alerts** shows up to 200 recent competitor changes. The navigation badge counts unseen changes in the last 24 hours from this feed. Read state and the workspace display name are local to the browser.
- **Scrapers** controls selectors, rendering, frequency and scheduling. Pausing stops future scheduled checks. Already queued jobs and manual runs can still execute.
- **Job history** shows the latest 200 jobs, attempt counts and error messages. Select **Retry** after correcting a failed source. **Settings** displays delivery status and the last 50 outbound records.

### Reading the metrics

A product is a distinct SKU. Each store can have one listing per SKU. Use the exact store name `Your store` for the baseline. Price rises and drops count competitor observations whose price differs from the previous observation. An initial observation establishes a baseline.

Price gap equals `100 × (your price / mean competitor price − 1)`. A positive number means your offer is more expensive. The KPI averages the gaps of comparable SKUs with equal weight. Displayed prices contribute even when a product is out of stock. Counts compare with the preceding period of equal length. The gap change is expressed in percentage points.

## Configure an authorized site

Use only public pages you own or have permission to monitor. Check terms, permitted paths, traffic limits and any applicable data license before enabling an origin. A robots allowance alone does not grant permission.

1. For a separate empty workspace, set `DEMO_MODE=false` in a fresh environment and use a separate Compose project, for example `docker compose -p pricepilot-live up --build -d --wait` after stopping the demo. Changing the flag on an existing database preserves its data. Continue using the same project flag for that stack.
2. Set `ALLOWED_ORIGINS` to a comma-separated list of exact authorized HTTPS origins, without paths. Use lowercase hostnames. Adjust `REQUEST_INTERVAL` in seconds to the site's limits. Apply environment changes with `docker compose up -d --wait`.
3. Choose **Scrapers → Add scraper**. Enter a SKU, store name, final public product URL, CSS selectors, out-of-stock phrase and interval of 1–720 hours. Confirm permission. Enabling JavaScript runs the page in Chromium. Saving queues the first observation.
4. Reuse the SKU with a different store and URL to compare equivalent items. Match variants, currency, pack size and tax treatment before comparing.

The collector monitors individual product pages. It records the exact configured product URL, name, price and availability. The demo uses `h1`, `.price`, `.stock` and `Out of stock`. Extraction accepts a single positive USD amount with US number formatting, such as `$1,249.99`, from visible text or a `content` attribute. English stock text must be recognizable. Ambiguous values fail the job to avoid misleading alerts.

### Collection boundaries

- The crawler identifies itself as `PricePilotBot/1.0`. It caches robots rules for 30 minutes and applies them to product pages and supported script/data requests. A missing file (404 or 410) is treated as absent. Other access failures stop collection or trigger a bounded retry for a transient failure.
- Redis coordinates workers per hostname with a minimum two-second interval. Longer crawl delays and request-rate directives take precedence. Unsupported time windows or delays above 60 seconds stop the run. HTTP 429 and Retry-After responses create a cooldown.
- Requests use GET, reject redirects and cap responses at 3 MB. Playwright permits same-origin scripts and GET requests for data through the same collector. Third-party assets, WebSockets and service workers are blocked. Sites that require those resources may fail extraction.
- No authentication flows, CAPTCHA solving, identity rotation or anti-bot workarounds are provided. Pause a source if it challenges the crawler or its terms change.

## Notifications and Google Sheets

Leave integration variables blank to keep the demo local. Configure credentials in `.env`, restart with `docker compose up -d --wait`, then use **Settings** to choose channels and the minimum absolute percentage change. Zero sends every price change. The threshold applies to email and Telegram, including baseline-store listings. The first observation and unchanged prices generate no price alert.

| Channel | Required configuration |
| --- | --- |
| Telegram | Set `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` for a chat that can receive bot messages. |
| Email | Set `SMTP_HOST`, `SMTP_PORT` (default 587), `EMAIL_FROM` and `EMAIL_TO`. Use `SMTP_USERNAME` and `SMTP_PASSWORD` for authenticated STARTTLS. |
| Google Sheets | Enable the Sheets API for a service account. Share the spreadsheet with its email as Editor. Put the key at `secrets/sheets.json`, readable by the worker, and set `SHEET_ID` to the spreadsheet ID. |

Sheets synchronization appends each new collected observation to columns A–H of the first tab using RAW values. The order is observation ID, UTC timestamp, SKU, product, store, USD price, availability and URL. Existing history is not backfilled. Use observation ID to reconcile duplicates after interrupted deliveries. Configuration indicators check variable presence. The delivery log shows actual outcomes.

## Architecture

```mermaid
flowchart LR
  UI["React · TypeScript<br/>Tailwind CSS · Recharts"] -->|HTTP| API["FastAPI<br/>Dashboard and exports"]
  API <--> DB[("PostgreSQL<br/>Listings, quotes, jobs, deliveries")]
  Setup["Alembic + demo seed"] --> DB
  Beat["Celery Beat"] -->|poll every 5 s| R[("Redis<br/>Broker and host limits")]
  R <--> W["Celery workers"]
  W <--> DB
  W --> G["Origin and robots checks<br/>Rate limiter"]
  G --> HTML["HTTPX + BeautifulSoup"]
  G --> JS["Playwright + Chromium"]
  HTML --> Store["Demo store or authorized origin"]
  JS --> Store
  W --> Providers["Telegram · SMTP · Google Sheets"]
```

FastAPI serves the compiled frontend and JSON API on one origin. Creating or running a listing writes a job to PostgreSQL. A periodic task claims due listings and pending work with row locks. Workers record a quote, the previous price, the job outcome and any pending deliveries in a transaction. Delivery runs separately so an unavailable provider does not discard collected prices.

Transient collection errors get up to three attempts with 30- and 60-second delays. Policy denials and extraction failures are terminal for that run. Abandoned jobs can be reclaimed after five minutes. Outbound delivery also has three attempts and at-least-once semantics. Run one Beat scheduler per stack.

| Path | Responsibility |
| --- | --- |
| `backend/app/collector.py` | Origin checks, robots, throttling, rendering, parsing |
| `backend/app/tasks.py` and `notifications.py` | Scheduling, retries and delivery |
| `backend/app/models.py` and `backend/migrations/` | SQLAlchemy models and Alembic schema |
| `backend/app/main.py`, `analytics.py`, `exports.py` | API, comparisons and spreadsheet exports |
| `backend/app/store.py`, `catalog.py`, `seed.py` | Local retail fixture and synthetic history |
| `frontend/src/` | Typed data model, views, forms, charts and comparison table |
| `scripts/` | Live collection test and browser acceptance checks |

API mutations require the header `X-PricePilot: 1`. The header helps prevent accidental cross-origin form submissions. It provides no authentication.

## Tests

GitHub Actions runs the Python tests, Ruff, Vitest, the frontend build, a Compose startup, Alembic schema check, live collection test and browser workflows. For local development, use Python 3.12 and Node.js 22 with npm. Run the commands below from the repository root with a Python virtual environment activated.

```sh
cd backend
python -m pip install -r requirements.txt
python -m ruff check .
python -m ruff format --check .
python -m pytest -q
cd ../frontend
npm ci
npm test
npm run build
cd ..
```

Backend tests use a temporary SQLite database and mocked outbound providers. Run the full integration checks with the demo stack running.

```sh
docker compose exec -T api alembic check
python scripts/smoke.py
python -m playwright install chromium
python scripts/browser.py
```

To use installed Chrome instead, set `BROWSER_CHANNEL=chrome`. To refresh the images in this README, use `python scripts/browser.py --screenshots`. For frontend development, run `npm run dev` in `frontend/` with the Compose API running.

## Operations and scope

This is a single-workspace application for a trusted operator. Compose binds both HTTP services to loopback and keeps PostgreSQL and Redis on its private network. Before hosting on a network, add authenticated access and TLS at a reverse proxy, configure `TRUSTED_HOSTS`, use a strong URL-safe database password on first boot, and set backup and retention policies. Do not expose the demo store to the internet. Keep browser workers isolated and enforce outbound network restrictions outside the application. Only allow origins you trust to execute in the worker.

Use `docker compose logs --tail=100 setup api worker beat` to diagnose startup or queue problems. Check the exact origin and final path for access failures, then inspect the selectors against the permitted page. The job log intentionally limits exception details so provider secrets are not displayed.

## License

[MIT](LICENSE). Product names and retailer names belong to their respective owners. The demo is unaffiliated with those companies.
