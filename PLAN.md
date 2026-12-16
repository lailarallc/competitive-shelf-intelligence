# competitive-shelf-intelligence — Current Work Plan

The current arc of work. Updated when the arc changes, not every
session. For session-by-session state, see HANDOFF.md.

---

## Goal — 2026-05-28

Build a web scraping framework and Dash dashboard that monitors
competitor pricing, promo activity, availability, and reviews for real
artisan sauce/condiment brands on Amazon and Walmart — with standalone
Postgres storage and always-on deployment on Fly.io.

## Why this arc, why now

First arc: get the core working end-to-end (scraper → Postgres → dashboard
→ Fly.io). Scheduling, additional retailers, and case study content are
all deferred until the technical core is proven.

## Business question this arc answers

What are competitors doing on shelf right now — and how does a specialty
food brand's price, promo, and availability stack up against them?

## Scope

**In:**
- Python scrapers for Amazon.com and Walmart.com (both from day one)
- Real artisan sauce/condiment brands as the competitive set (scoped during build)
- Standalone Postgres for scraped data storage
- Dash dashboard: price positioning, promo activity, OOS/availability, reviews
  (Dash chosen: already deployed on Fly.io in retail-velocity-decision-tool, uses Plotly natively)
- Fly.io deployment (always-on)
- Synthetic Cinderhaven brand data as a plausible portfolio participant
- Public GitHub repo

**Out:**
- Lead-gen assets (landing pages, social posts, email sequences) — out of scope
- Cinderhaven Data Platform integration — standalone Postgres only
- Automated scraping schedule — manual runs for v1
- 90-day competitive audit as a content piece — evaluated later after data accumulates
- Instacart, Target.com — v2
- Pre-engineered findings — real data tells the real story

## Definition of done for this arc

- [x] Walmart.com proof-of-concept: retrieve product name + price for one product without being blocked
- [x] Postgres schema designed: tables, columns, scrape-run tracking, deduplication strategy
- [x] Entity resolution strategy decided: how products are matched across Amazon and Walmart
- [x] Amazon scraper runs manually and populates Postgres without errors
- [x] Walmart.com scraper runs manually and populates Postgres without errors
- [x] Competitor set defined — 5 brands × 2 retailers filled in (Competitor A, Competitor B, Competitor C, Competitor D, Competitor E)
- [x] Dash dashboard shows: price positioning map, promo activity, OOS/availability, review pulse
- [x] "Last scraped" timestamp visible on dashboard
- [x] Scraper error handling: bad/missing data logged as warning, not silently inserted
- [x] Cinderhaven synthetic data loads into dashboard alongside real competitor data
- [x] Dashboard deployed and live on Fly.io (Dockerfile + fly.toml complete; actual flyctl deploy pending)
- [x] README documents how to run a scrape manually and view the dashboard

## Next arc — code review fixes (2026-05-28)

Code review complete. Three confirmed P1 bugs to fix, five P2 issues, plus maintainability polish.

### P1 — Fix immediately (wrong behavior today)

- [x] **F4** `app/data.py:152` — alias was already `ps.` in committed code; no change needed.
- [x] **F1** `app/data.py:164` — promo depth formula fixed: `(price_cents − sale_price_cents) / price_cents`.
- [x] **REL-001** `scrape.py:91–94` — wrapped `_run_scrape` in try/except; crashes now mark run `'failed'` and re-raise.

### P2 — Fix in same session

- [x] **F5** `walmart.py:342` — removed `availability != ''` guard; missing `availabilityStatus` + no cart now correctly signals OOS.
- [x] **REL-004** `app/data.py` — added `logger.exception()` to all 8 silent `except Exception` blocks.
- [x] **REL-005** `base.py:185` — replaced `rp.read()` with `urllib.request.urlopen(..., timeout=10)` + `rp.parse()`.
- [x] **SEC-002** `entity_resolution.py:120` — replaced f-string column interpolation with `psycopg2.sql.Identifier`.
- [x] **SEC-007** `app/run.py:47` — `debug` now gated on `FLASK_DEBUG` env var.

### P3 — Polish pass

- [x] M01: Removed shadowed `CHART_PALETTE` from `review_pulse.py`; imports from `app.constants`.
- [x] M02: Removed dead imports from `scrape.py` (`hashlib`, `datetime`, `timezone`).
- [x] M05: Replaced all hardcoded Playfair Display strings with `FONT_SERIF` constant (6 files).
- [x] M06: Added `OWN_BRAND = "Cinderhaven"` to `app/constants.py`; used in `data.py`, `price_positioning.py`, `oos_tracker.py`.
- [x] M09: Removed unused `listing_id` param from `fetch_product` in both scrapers and all callers.

---

## Arc history

### 2026-05-28 — Project initialized
- Outcome: Repo scaffolded, state files created, GitHub remote live
- Tag: v0.1-foundation

---

## Arc — Visual overhaul + data fix (2026-06-23)

- [x] Extend synthetic data to 90 days
- [x] Add scrape runs for Assortment Monitor demo
- [x] Fix promo/OOS flags in both loaders
- [x] Fix RadioItems int coercion
- [x] Apply Lailara Design System v2 (tab nav, cards, toggles, AG Grid, empty states)
- [x] Reseed Fly Postgres
- [x] Deploy
- [x] Fix Price Positioning multi-product aggregation bug
- [x] Fix OOS Tracker oos_signal column bug
- [x] Fix Assortment Monitor Status column truncation
- [x] Rewrite Review Pulse to 2-column card grid with compact charts

---

## Arc — Improvement pass (2026-12-16)

**Goal:** Improvement pass: fix the two critical findings left open by the 2026-09-23 audit and bring the workflow files current.

**Why this arc, why now:** Scheduled /improve batch on 2026-12-16 (review was due 2026-12-22). No owner interview (batch run); open items from the 2026-09-23 audit count as owner concerns. Audit found: the Walmart scraper still imports the deleted Google Shopping module; the five windowed dashboard queries raise into Dash callbacks on an empty DB; the copied client-mode.yml has a stale version comment and a repo-level secret hint; the vendored lailara-frame is v1.5.0 with the weight-200 Source Sans files; CI runs 10 of 138 tests.

**Tasks:**
- [x] Walmart scraper falls back to plain Playwright instead of importing the deleted `google_shopping` module; a failed camoufox launch stops the Playwright camoufox started before falling back
- [x] Windowed dashboard queries call `_date_cutoff` inside their `try`, so an empty or unreachable DB renders empty states
- [x] client-mode.yml: version comment matches the v0.2.2 pin; secret hint points at the org-level secret
- [x] Tests for both code fixes (tests/scrapers/test_walmart.py, tests/test_data.py)
- [x] DECISIONS: Walmart transport order superseded; HANDOFF entry for the August to December work gap

**Out of scope:**
- Re-vendoring lailara-frame v1.5.1 (fonts render at weight 200): vendored copies change only from their source repo; owner item
- A CI job for the full suite: needs the full requirements install (camoufox, Playwright) on the runner and cannot be verified without pushing
- Fixing `lailara_engagement` install URL (`MsShawnP/lailara-engagement`): works through GitHub's redirect; the fix belongs in engagement-template
- Playwright driver leak when `BaseProductScraper.__enter__` fails after `sync_playwright().start()` (pre-existing, base.py)
- Empty frames cached for an hour by `@cache.memoize` after a DB outage (pre-existing behaviour, now also reached on an empty DB)

**Definition of done:**
- `python -m pytest` passes with the two new Walmart tests and six data-layer tests; each fails on the pre-fix code
- CI commands (drift gate, golden, brand gate, client-mode) pass unchanged
- `grep -rn google_shopping src` finds nothing

## Improvement history

### 2026-05-28 — Improvement pass
- **Trigger:** User-initiated after project shipped
- **What was reviewed:** Security, code quality, dead code, dependencies, documentation, git hygiene
- **What was fixed:** Hardcoded credentials in 3 debug scripts; f-string SQL in 5 query functions; days param validation in 3 callbacks; security headers (X-Frame-Options, X-Content-Type-Options, Referrer-Policy); Flask secret key; generic /health error; PROXY_URL validation; LIMIT on unbounded queries; non-root Dockerfile user; deleted google_shopping.py and 2 POC scripts
- **Deferred:** requirements.txt hash-pinning (needs pip-tools + pip-compile run); FLASK_SECRET_KEY Fly secret (manual step, noted above)
- **Next review:** 2026-06-28

### 2026-06-01 — Dependency audit (pip-audit 2.10.0)
- **Result:** No known vulnerabilities found across all packages in requirements.txt
- **Next audit:** 2026-08-01

### 2026-09-23 — Audit (health check only)
- **Findings:** 2 critical, 5 important, 2 nice-to-have
- **Top concerns:** The Walmart scraper imports src/scrapers/google_shopping.py, which was deleted, so any scrape without SCRAPERAPI_KEY and a working camoufox crashes with ModuleNotFoundError. ScraperAPI request errors embed the full request URL (including the api_key query param) in the exception text, which is logged and written to scrape_failures.error_message. Dashboard query functions raise ValueError on an empty or unreachable DB instead of rendering empty states, and HANDOFF.md has no entry since 2026-06-23 despite the August client-mode/CI work.
- **Action taken:** Audit only — no fixes this session
- **Next review:** 2026-12-22

### 2026-12-16 — Improvement pass
- **Trigger:** Scheduled review (/improve batch, due 2026-12-22)
- **What was reviewed:** Workflow files, scrapers, dashboard data layer, tests, CI workflows, vendored assets, secrets in history (gitleaks), ce-code-review (6 reviewers)
- **What was fixed:** Walmart scraper no longer imports the deleted Google Shopping module and cleans up camoufox's Playwright after a failed launch; windowed dashboard queries return empty states on an empty DB; client-mode.yml version comment and secret hint; 8 new tests; test conventions in tests/test_data.py
- **Deferred:** lailara-frame re-vendor (owner, source repo); full-suite CI job; base.py Playwright leak on failed launch; hour-long caching of empty frames
- **Next review:** 2027-01-13

## Later

- **Production-DB guard (deferred 2026-09-30).** The fleet guard (`fleet-ops/prod_guard`) is not
  vendored here. `src/db.py` would block the scraper on Fly (its DATABASE_URL is a `.flycast`/`.internal`
  host). Do it when the Fly scraper cron actually exists: first `flyctl secrets set ALLOW_PROD_DB=1`
  on the app, then guard `src/db.py` `get_pool()`. `scripts/_apply_schema.py` and `_patch_weight.py`
  are gitignored (`scripts/_*.py`), so they can only be guarded locally.
