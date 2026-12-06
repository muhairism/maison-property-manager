# Maison — property and tenant management

A working local application for a property manager: properties and units, tenants and dated leases, rent charges and partial payments, maintenance intake and resolution, CSV export and an audit log. The interface uses orange and black; all monetary values are **AED**, stored exactly in **fils**.

![Maison overview](docs/screenshots/overview.png)

## Individual project and contributions

- **Project owner:** GitHub account [@muhairism](https://github.com/muhairism). Individual project; no other student team members were identified. The student chose the problem, scope, visual direction, fictional French tenant names and AED currency, and reviewed the deliverable.
- **AI assistance:** Codex assisted with design, implementation, automated tests, browser verification, documentation and report generation. This is disclosed rather than attributing all implementation work to the student.
- The full student name is omitted at the student's request. The course rubric explicitly requests names; this omission is an unresolved submission requirement.
- The intake-to-resolution concept draws on the earlier campus-helpdesk exercise. This project has its own new implementation; no private CCAO or Rally source or data is included. This is a Software Engineering project, not an AI prediction system.

## Tested environment and prerequisites

Tested on **macOS 26.5.1, arm64, Python 3.12.14**, Apple M5 Pro, 24 GiB RAM. Browser checks used the ChatGPT in-app browser at 1280 px desktop width and 390 × 844 px mobile viewport. Linux and Windows are not claimed as tested environments.

Required: Git, [uv](https://docs.astral.sh/uv/getting-started/installation/) **0.13.0** (tested) and a modern browser. uv can obtain Python 3.12 automatically if it is missing. No Node.js installation or frontend build is required. Practical setup allowance: a normal CPU laptop, 2 GiB available RAM and 500 MB free disk; this is a conservative allowance, not a measured minimum. No GPU is required.

Internet access is needed for the initial repository/dependency download. **No paid APIs, API keys, external services, models or large dataset downloads are required.** The app itself makes only same-origin local requests. The fictional dataset is committed as `data/sample.json` (version `fictional-v1`), with eight French-named tenants and reserved `example.test` emails. Names, addresses and monetary values are illustrative; AED values are not an exchange-rate conversion or market-rent estimate.

## Installation and first run

Run in Terminal. If uv is not installed, the official installer is:

```sh
curl -LsSf https://astral.sh/uv/0.13.0/install.sh | sh
```

Open a new terminal so uv is on PATH. Then:

```sh
git clone https://github.com/muhairism/maison-property-manager.git
cd maison-property-manager
uv sync --locked
uv run --locked python -m maison seed
uv run --locked python -m maison serve
```

Open **http://127.0.0.1:5055**. Keep the terminal running; press Ctrl+C to stop. `seed` is idempotent and preserves an existing portfolio. The SQLite database is created at `instance/maison.sqlite3`; it is excluded from Git. The default sample shows 12 units, 8 occupied, AED 9,480 charged, AED 6,530 collected, AED 2,950 overdue and 3 open maintenance requests.

To reproduce the exact submitted version, use the **40-character commit hash printed in section 4 of the submitted PDF**, before installation:

```sh
git checkout <exact-commit-hash-from-report>
uv sync --locked
```

The placeholder must be replaced with that printed hash. The default branch may later advance; the report identifies the immutable version.

## Configuration

The default `config.example.json` contains no secrets. It fixes the reporting date at **2026-12-06** so the sample results can be reproduced. To customize a separate local configuration:

```sh
cp config.example.json config.local.json
uv run --locked python -m maison seed --config config.local.json
uv run --locked python -m maison serve --config config.local.json
```

Edit the JSON `database`, `as_of`, `host` and `port` fields as needed. `currency` must be `AED`; other currencies are rejected. Set `as_of` to the desired valid YYYY-MM-DD reporting date. Paths are relative to the repository root, so run commands from that directory. Optional environment overrides are `MAISON_CONFIG`, `MAISON_DATABASE` and `MAISON_AS_OF`; command-line `--config` selects the config file. Use a new database path for an empty or separate portfolio. Run `serve` without `seed` to start empty.

Only loopback hosts (`127.0.0.1`, `localhost`, `::1`) are supported by the CLI. This edition has **no authentication** and must not be exposed through a tunnel, reverse proxy or shared network. Cross-origin write checks and a content-security policy are input/browser protections, not access control.

If port 5055 is occupied:

```sh
uv run --locked python -m maison serve --port 5056
```

Open http://127.0.0.1:5056 instead. If a form fails, its error explains the conflict; do not retry an uncertain payment with a new reference. Retrying the identical reference and payload is safe. For a database-lock error, stop duplicate app processes and retry. Do not copy a live SQLite file for backup: stop the app first, then copy `instance/maison.sqlite3` to a safe location.

## Main workflow

1. **Properties:** add a building and units; inspect occupancy and filter units by building.
2. **Tenants & leases:** add a resident, create a lease for an available date range and set the agreed monthly rent. Dates are inclusive; overlaps are rejected even at one shared boundary date. View details to inspect lease history or end a lease.
3. **Rent & payments:** explicitly create one charge per lease/month. Record a full or partial payment with an actual payment date and a unique reference. Overpayments, future payment dates and duplicate/conflicting references are checked on the server. Export the entire ledger as CSV.
4. **Maintenance:** create a request linked to a current resident and unit, choose a priority, start work and resolve it with a written outcome. Reopen if necessary. The detail dialog retains previous resolutions in the audit history.
5. **Overview / Activity log:** monitor balances and pending actions, or inspect the latest 50 audit events. Search filters the current view. Mobile navigation and wide tables scroll horizontally within their own containers.

There are no deposits, refunds, prorating, legal notices, automated billing, email delivery or tenant accounts. Ending a lease preserves its existing charges; it does not automatically settle or prorate rent. See [scope and design decisions](docs/requirements.md) for precise definitions and limitations.

## Testing

```sh
uv run --locked python scripts/verify.py
```

This runs pytest, branch/statement coverage and JUnit output with fresh temporary SQLite databases, then removes the machine hostname from the XML. It does not touch the running application database. The committed `results/tests.xml` and `results/coverage.json` contain the submitted run. Current run: **78 passed, 0 failed**; core Python statements **337/337**, branches **79/80**. Combined coverage is **99.76%**. The CLI entry point is excluded from the coverage denominator but separately exercised through subprocess seed/idempotency and network-bind rejection tests. JavaScript coverage is not measured; browser checks are recorded separately.

For a focused test:

```sh
uv run --locked pytest tests/test_api.py -k full_journey -v
```

The full API journey creates a tenant, lease, charge, payment and maintenance request, resolves it and reopens the application on the same database to verify persistence. Other tests cover boundary dates, malformed types, duplicate payments, simultaneous payments, rollback, invalid transitions, CSV formula escaping, configuration and error handling. These are behavioral assertions, not a guarantee of defect-free software.

## Evaluation and recorded results

```sh
uv run --locked python scripts/evaluate.py
```

Configuration: `evaluation.json`. Output: `results/evaluation.json`. Each run checks independent ledger oracles and measures 100 sequential snapshot requests after 10 warmups at 12, 100 and 1,000 units. The API uses real temporary SQLite files through Flask's test client. Timings exclude the network, browser rendering and concurrent users. Raw timings, platform, data version and source SHA-256 values are retained. Results will vary by hardware; the command exits nonzero if the p95 exceeds the configured 200 ms engineering target. This target is an interactive-response budget, not a validated usability threshold or production SLA.

The sample oracle independently expects AED 9,480 charged, AED 6,530 paid and AED 2,950 outstanding; collection is 68.9%, occupancy 66.7%. The scale fixture uses exactly AED 1,000 per unit with AED 500 paid. Comparisons are against these arithmetic oracles, not an invented accuracy or productivity baseline. No real-user time-saving claim is made. See [browser verification](docs/browser-verification.md) for the UI test procedure and observed limits.

## Project structure

```text
maison/
  __init__.py          Application factory, HTTP routes, error/security headers
  __main__.py          Seed/serve CLI using Waitress
  domain.py            Money/date/text validation and maintenance state rules
  service.py           Use cases, balance calculations and atomic audit events
  db.py                Connection lifecycle, transactions and sample import
  schema.sql           Relational tables, foreign keys, checks and indexes
  static/              HTML, CSS and JavaScript; no build tool required
data/sample.json       Small fictional-v1 input
config.example.json    Local config template; no credentials
evaluation.json        Repeatable workload and acceptance target
tests/                 Domain, API, concurrency, restart and CLI tests
scripts/               Seed generator, verification, evaluation and PDF generation
results/               Submitted test, coverage and evaluation results
docs/                  Requirements, API reference, browser checks and screenshots
pyproject.toml         Direct dependency versions and tool settings
uv.lock                Complete dependency lock
```

## Report reproduction

The report is generated after the code/evidence commit is frozen, so it can include that exact hash without a self-referential commit. Generated PDFs live in ignored `output/`; they are not required to run the application. Times New Roman must be lawfully installed locally; font files are not redistributed. The following macOS example uses the tested font directory:

```sh
uv sync --locked --group report
uv run --locked --group report python scripts/make_report.py \
  --commit "$(git rev-parse HEAD)" \
  --font-dir '/System/Library/Fonts/Supplemental' \
  --output output/pdf/Maison_Final_Report.pdf
```

The script reads committed evaluation and test outputs and creates four main pages plus appendices. The submission is **one PDF under 100 MB**, not the source-code folder or a ZIP. The public repository supplies the code and reproducibility evidence. The report intentionally omits the student's full name at the student's request, so that one rubric requirement remains unmet.

## Primary technical references

- [Flask application factories](https://flask.palletsprojects.com/en/stable/patterns/appfactories/)
- [Flask testing](https://flask.palletsprojects.com/en/stable/testing/)
- [SQLite transactions](https://www.sqlite.org/lang_transaction.html)
- [Python Decimal](https://docs.python.org/3/library/decimal.html)
