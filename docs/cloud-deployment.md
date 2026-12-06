# Cloud extension (after the report submission)

The report's submitted commit is `626568edf27b836364b1c4f2908e9333836e908f`. Its local results remain the grading evidence for that version. This extension adds a hosted demonstration and does not retroactively change the submitted report.

Live demo: **https://maison-property-manager.vercel.app**. Runtime source: [`7e8ea58567f06ff558a5bb3585e452ab41d6025e`](https://github.com/muhairism/maison-property-manager/tree/7e8ea58567f06ff558a5bb3585e452ab41d6025e). Later documentation commits may add observations without changing deployed code. The exact runtime file hashes and separate live observations are in [cloud-verification.json](../results/cloud-verification.json).

## Architecture and access

Browser → Vercel web container (Flask/Waitress) → Neon PostgreSQL.
For AI: web → private service binding → n8n → Vercel AI Gateway → validated draft → explicit review and form submission.

`vercel.json` exposes only the web service. The n8n service has no public rewrite. The editor is disabled. A fresh n8n instance imports the versioned workflow into ephemeral SQLite at startup; no business records or execution payloads depend on that filesystem. PostgreSQL holds the persistent portfolio and transactionally saved audit events. Waitress trusts the host/protocol headers supplied by Vercel; this entry point must remain behind Vercel ingress and must not be exposed directly. The adapter retries transient startup responses (404/502/503) at most six times within a 120-second deadline; authentication failures are not retried. The application reads balances after inference to avoid returning values read before a slow model response.

This is a fictional public demo, not a production tenancy system. Each browser gets its own signed-cookie workspace, retained for seven days from creation. Losing the cookie loses access to that workspace. No account recovery or real-user identity is provided. Do not enter real personal data. Workspace creation is capped at 100; each workspace allows 1,000 API requests and 20 AI requests per UTC day. These bounds reduce resource consumption but are not comprehensive abuse protection. No load or penetration test is claimed.

## Reproducible deployment

Prerequisites: a Vercel project supporting Services and the Container Runtime (both Beta), a Neon PostgreSQL database, and Vercel AI Gateway access/credits. No local computer, Ollama or local n8n process is required after deployment. The local README workflow remains available without paid APIs.

1. Import this repository into Vercel and select **`codex/cloud-deployment`** as the deployment branch (the default branch preserves the local submission). Connect a **Neon Free** database through Storage; accept the provider terms using your own account. Use the same region for both services and database (tested deployment: `iad1`).
2. Set `MAISON_CLOUD_DEMO=1`, `MAISON_AS_OF=2026-12-06` and `PORT=8080` in the deployment environment. Neon supplies `DATABASE_URL_UNPOOLED` (preferred here for session-scoped namespaces). Use TLS; never commit database URLs.
3. Generate separate random values for `MAISON_SESSION_SECRET` and `N8N_ENCRYPTION_KEY` and store them as sensitive Vercel environment variables. Example generator: `python -c 'import secrets; print(secrets.token_urlsafe(48))'`. Do not save its output in Git or chat.
4. Enable project OIDC. The function reads `x-vercel-oidc-token` on each invocation and passes it only through the private binding to the fixed Gateway endpoint. There is no permanent LLM API key in source. `N8N_INTERNAL_URL` is injected by the binding; do not set it manually.
5. Deploy the repository. The web Dockerfile installs `requirements.txt` with hashes. Both base images are pinned by digest. n8n uses its official GitHub registry mirror with the same digest as the local Docker image. There are no scheduled/background workflows in this edition.
6. Verify `/api/health`, load the sample portfolio, create a record, reload it, and exercise an AI draft followed by explicit submission. Publish production only after these checks. Keep preview deployment protection; expose the fictional production demo separately.

Core cloud dependencies: Python 3.12.14, Flask 3.1.2, Waitress 3.0.2, Psycopg 3.2.13 and n8n 3.4.4. Cloud model: `openai/gpt-4.1-mini`, centralized in `maison/ai-config.json`; the Gateway model slug is not an immutable weights digest. A later provider revision can change outputs. The local model remains digest-checked separately.

## Cost controls

Neon was provisioned on Free. The Maison project has a **USD 1 monthly AI Gateway budget**, with no credit purchase or automatic top-up configured by this work. Gateway budgets are soft caps: a request crossing the limit can finish. At the catalog checked on 6 December 2026, the selected model lists USD 0.40 per million input tokens and USD 1.60 per million output tokens. Typical short intake calls cost a fraction of a cent; actual usage is metered. Vercel compute/storage/transfer and provider plans may have separate charges. Credits, free allowances and prices may change. Budget exhaustion or an unavailable model leaves direct forms available.

## Local PostgreSQL verification

The following uses a disposable, loopback-only database with trust authentication. Never use this configuration for an internet-accessible database.

```sh
docker run -d --name maison-pg-test \
  -e POSTGRES_HOST_AUTH_METHOD=trust \
  -p 127.0.0.1:55438:5432 \
  postgres:17@sha256:ff87138949ad9a46f32ff23bd6852b52ce024a13dffe9b4087be98292cdd3b4f
uv sync --locked
MAISON_TEST_POSTGRES=postgresql://postgres@127.0.0.1:55438/postgres \
  uv run --locked python scripts/verify.py
docker stop maison-pg-test
docker rm maison-pg-test
```

Tested PostgreSQL: 17.11, Linux container on Docker Engine 29.7.2. The tests exercise concurrent payments, restart persistence, duplicate email handling, lease conflicts, identity sequences, visitor isolation, cookie tampering, the cloud AI transport contract and its daily limit. Gateway calls are mocked in this deterministic suite. The cloud-extension suite recorded 109 passing tests (including four real PostgreSQL integration tests). Without `MAISON_TEST_POSTGRES`, those four are explicitly skipped. Live cloud checks are recorded separately; local Ollama smoke results are not cloud accuracy results.

## Public HTTPS smoke check

From this branch, run `uv run --locked python scripts/smoke_cloud.py`. It creates two fresh fictional workspaces and checks anonymous access, a real cloud AI payment draft, explicit submission, payment persistence, identical-payment replay and visitor isolation. It writes `results/cloud-http.json`. One AI call uses metered Gateway inference. This command never transfers funds and must only target the fictional cloud demo. The first call can take roughly a minute while n8n starts; the adapter has a bounded startup retry.

## References

- [Vercel Services and private bindings](https://vercel.com/docs/services)
- [Vercel Container Runtime](https://vercel.com/docs/functions/runtimes/container)
- [Gateway OIDC for Python](https://vercel.com/docs/ai-gateway/authentication-and-byok/oidc)
- [Gateway budgets](https://vercel.com/docs/ai-gateway/observability-and-spend/budgets)
- [Psycopg transactions](https://www.psycopg.org/psycopg3/docs/basic/transactions.html)
