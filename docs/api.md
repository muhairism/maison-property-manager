# Application API

Base URL: `http://127.0.0.1:5055`. All write requests require JSON object bodies, `Content-Type: application/json` and `X-Requested-With: Maison`. Browser writes must be same-origin. No user authentication is implemented. Responses use JSON; CSV is the export exception. Successful creates return `{ "id": 9 }` with HTTP 201. Errors return `{ "error": "explanation" }`. Monetary request values are decimal strings in AED; snapshot values ending `_minor` are integer fils.

| Method | Path | Body / response |
|---|---|---|
| GET | `/api/health` | Status and app version |
| GET | `/api/snapshot` | Properties, units, tenants, leases, invoices, payments, tickets, latest 50 events and derived metrics |
| GET | `/api/ledger.csv` | All charges and balances; formula-leading text escaped |
| POST | `/api/properties` | `name`, `address`, `city` |
| POST | `/api/units` | Integer `property_id`, `label`, integer `bedrooms`, `rent` |
| POST | `/api/tenants` | `name`, `email` |
| POST | `/api/leases` | Integer `unit_id`, integer `tenant_id`, `start_date`, `end_date`, `rent` |
| PATCH | `/api/leases/{id}/end` | `end_date` within original term and not after reporting date |
| POST | `/api/invoices` | Integer `lease_id`, `period` YYYY-MM, `due_date` YYYY-MM-DD; amount derived from lease |
| POST | `/api/payments` | Integer `invoice_id`, `amount`, `paid_date`, globally unique `reference`; returns `id`, `created`; identical replay HTTP 200 |
| POST | `/api/tickets` | Integer `unit_id`, nullable integer `tenant_id`, `title`, `description`, `category`, `priority` |
| POST | `/api/assistant` | Integer `unit_id`, `message` (1–2000 characters); returns read-only answer or draft for review; 503 if the configured AI service fails |
| PATCH | `/api/tickets/{id}` | `status`; `resolution` required when resolving |

Categories: plumbing, electrical, air_conditioning, heating (legacy), general, payment. Payment requires a current tenant; a unit-only service may use null tenant. Payment category routes to Accounts, all services to Maintenance. Priorities: normal, high, urgent. Statuses: open, in_progress, resolved. Allowed transitions: open→in_progress; in_progress→resolved/open; resolved→open. All writes and their audit records are committed atomically. Reporting date is configured at application startup.

Example against a separately seeded disposable portfolio:

```sh
curl -X POST http://127.0.0.1:5055/api/tenants \
  -H 'Content-Type: application/json' -H 'X-Requested-With: Maison' \
  -d '{"name":"Élodie Rousseau","email":"elodie@example.test"}'
```

In cloud demo mode, API records are scoped to a signed browser cookie. Snapshot responses add `mode` and `workspace_expires`. Quota exhaustion returns 429; workspace capacity returns 503. See [cloud deployment](cloud-deployment.md).
