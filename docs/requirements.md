# Scope, requirements and design decisions

Maison is an individual Software Engineering project requested on 6 December 2026: real-estate and tenant management, a simple orange/black interface, and a public repository with fictional French tenants. It is separate from Rally and the private CCAO platform. The earlier campus helpdesk inspired the intake / validate / save / progress / resolve pattern; its source code was not copied. No formal real-estate proposal was supplied. There is no claim of an approved earlier proposal or validated customer research.

## Acceptance criteria

| ID | Requirement and acceptance rule | Evidence |
|---|---|---|
| R1 | Create linked property, unit, tenant and dated lease records; reject missing references and inclusive date overlaps | API integration tests; browser journey |
| R2 | Monthly charge is exactly the agreed lease rent; at most one charge per lease/month | Invoice tests; database uniqueness |
| R3 | Exact-fils partial/full payments; reject overpayment and conflicting references; identical retry records only one payment | Payment, replay and concurrent-write tests |
| R4 | Maintenance follows open → in progress → resolved; resolution required; reopening retains audit history | Domain/API tests; browser journey |
| R5 | Occupancy, collection and overdue totals agree exactly with an independent arithmetic oracle; empty data does not divide by zero | Seed oracle; scale oracles; empty database test |
| R6 | Valid changes and events persist after application restart; rejected requests leave no partial writes | Full journey, restart and atomic rollback tests |
| R7 | Grader can install locked dependencies, seed, run, test and evaluate using the README | Clean checkout verification and recorded environment |
| R8 | Local snapshot p95 <200 ms at sample, 100 and 1000 units over 100 sequential requests after 10 warmups | `evaluation.json`, `scripts/evaluate.py`, measured JSON |
| R9 | Forms, navigation, search and status feedback work at desktop and a narrow viewport | Recorded browser checks; limited accessibility inspection |
| R10 | UAE locations/AED; vacant unit services and current-tenant payment issues route to distinct queues without modifying payments | Seed oracle; issue/migration tests |
| R11 | Local LLM through n8n returns validated drafts or verified ledger/status answers; writes require user submission; service failure leaves direct forms usable | AI contract tests, real workflow smoke evaluation and browser confirmation |

R8 is an engineering budget chosen before running this benchmark, reserving room for rendering in a roughly one-second interaction. It is not a measured human-usability threshold, statistical claim, or service-level guarantee. A later real-user study should replace this assumption.

## Explicit scope assumptions

- One trusted manager on one local computer. No accounts, roles, tenant login, network hosting or production authorization.
- AED only. Monetary inputs use decimal parsing and are stored as integer fils. The AED 1,000,000 input cap is a defensive validation bound, not a financial or legal eligibility policy.
- Dates are inclusive; a new lease may start the day after the preceding lease ends. One tenant can lease multiple units. The directory shows a current lease; the detail dialog shows all lease history.
- Reporting date defaults through `config.example.json` to 2026-12-06 for reproducibility. It governs occupancy, overdue classification and accepted payment dates. It is not a fully historical accounting reconstruction: lease termination edits the stored end date.
- Charges are created explicitly, one full agreed monthly rent, with no automated billing, tax, proration, refunds, deposits, penalties or payment gateway. Ending a lease retains existing charges and payment history; financial adjustments require a future feature.
- Overdue means a positive remaining charge whose due date is strictly before the reporting date. Paid-on-due-date is not late. Collection is payments applied to charges of the reporting month, not total cash received during that calendar month.
- Request priority is selected by the manager; AI may propose a category/priority for review. No SLA is asserted. The dashboard's 60-day lease-expiry view is an interface filter, not an eviction or notice rule.
- Audit events are persisted transactionally. The UI shows the latest 50 events and does not provide a complete searchable archive or tamper resistance.
- No deletion, tenant editing, attachments, notifications, messaging or cloud integration is claimed. This is a bounded working core, not a commercial property-management suite.

## Architecture decisions

1. **Flask factory + thin routes + service/domain layers + SQLite:** isolate transport, business invariants and persistence. App factories support fresh temporary databases per test. Separate services reduce rule duplication across UI actions.
2. **SQLite instead of a separate database server:** zero service setup for a local single-user deployment. Foreign keys, unique constraints and `BEGIN IMMEDIATE` protect linked data and read-check-write operations. It serializes writers; a shared multi-user deployment would need authentication, operational controls and a reviewed database strategy.
3. **Integer fils rather than binary floating point:** exact balances and deterministic overpayment checks. Currency display is separate from stored values.
4. **Vanilla HTML/CSS/JavaScript:** no frontend package or build service. Labels, native controls, focus styling and responsive layout support a simple workflow. Large full snapshots are a scaling trade-off; pagination is future work.
5. **Maintenance state machine and transactional events:** a completed internal request is observable, traceable and reversible through reopening. The previous resolution remains in its audit event.
6. **Local LLM through n8n (explicit user addition):** Qwen2.5 3B proposes an intake action and category; server-side validation limits it to a fixed schema. The UI requires review and an ordinary request submission before any write. SQLite-derived balances and ticket statuses replace generated numerical claims. Direct forms continue when the optional AI services are offline.
7. **UAE sample and queues:** geography follows the user request; properties/rents are illustrative, not market observations. Payment issues map to Accounts; unit services map to Maintenance. These are local queues, not messages sent to an external organization. Migration 002 preserves earlier tickets while allowing vacant-unit work.

## Component interfaces

`Browser → same-origin JSON/CSV HTTP → Flask routes → service use cases → domain validators + SQLite repository → SQLite file`

The browser never decides whether a payment, date range or state change is valid. The server repeats validation. JSON errors use 400 for malformed/invalid inputs, 403 for disallowed browser write origin/header, 404 for absent records, 409 for conflicting state, 413 for oversized input, 415 for incorrect media type and 503 for database unavailability. These safeguards are not authentication.

Data links: Property 1:N Unit; Tenant 1:N Lease; Unit 1:N Lease over non-overlapping dates; Lease 1:N Invoice; Invoice 1:N Payment; Unit 1:N Ticket; Tenant 1:N Ticket with optional tenant for vacant-unit work. Events identify entity, ID, action, detail and UTC time. Dates in the business records use the configured reporting date; audit timestamps use the actual UTC clock.

## Cloud extension after submission

Explicit user decision: move data, workflow execution and AI inference to cloud services and publish on Vercel. The submitted PDF remains tied to commit 626568edf27b836364b1c4f2908e9333836e908f.

The later public demo gives each browser a separate Neon PostgreSQL schema selected by a signed, Secure, HttpOnly, SameSite=Lax cookie. This is demo isolation, not user identity or production tenant authorization. Workspaces expire seven days after creation; expired demo schemas are removed when another workspace is created. There are at most 100 active workspaces, 1,000 API requests per workspace, and 20 AI requests per workspace per UTC day. These are resource controls for a fictional demo, not tenancy policy.

PostgreSQL advisory transaction locks serialize writes per workspace; repeatable-read snapshots keep cross-table reads consistent. Cloud n8n is a private Vercel service with no public rewrite or editor UI. Its immutable workflow is imported at startup; execution payloads are not retained, and business records/audit events live in Neon. The LLM uses Vercel AI Gateway through per-request OIDC credentials. The model still only proposes a draft.
