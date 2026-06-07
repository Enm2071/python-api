# Salesforce Concept CRUD API

FastAPI demo backend showing:

- CRUD APIs for six tables.
- `1:1`, `1:*`, and `*:*` relational patterns.
- Mixed identifier strategy: compact autoincrement integers and sortable UUIDv7 identifiers.
- Conceptual Salesforce-style external IDs, sync status, and integration timestamps.
- Dockerized PostgreSQL with a named volume for persistent data.
- Swagger UI at `/docs` and OpenAPI JSON at `/openapi.json`.
- Pytest coverage for every API route.
- Middleware authentication and role-based authorization.
- Rate limiting and attack-probe detection middleware.

## Identifier Strategy

Integer autoincrement IDs are used for records that are mostly internal and join-heavy, such as
`accounts`, `opportunities`, and `opportunity_products`. They are compact, fast to index, and easy
to read in demos and operational dashboards.

UUIDv7 IDs are used for records likely to be created in distributed systems before central database
coordination, such as `account_profiles`, `contacts`, and `products`. UUIDv7 keeps global uniqueness
while preserving time order, which is friendlier to database indexes than random UUIDv4.

## Relationships

- `accounts` -> `account_profiles`: one-to-one.
- `accounts` -> `contacts`: one-to-many.
- `opportunities` <-> `products`: many-to-many through `opportunity_products`.

## Demo Configuration

This project does not use a real `.env` file. All values are fake demo values:

- Local Python defaults live in [app/core/config.py](app/core/config.py).
- Docker demo values are inline in [docker-compose.yml](docker-compose.yml).
- No Salesforce credentials are stored or required.
- The Salesforce integration is conceptual: the database includes fields that would support sync,
  such as `sf_account_id`, `sf_contact_id`, `last_synced_at`, and `sync_status`.

## Run

```bash
docker compose up --build
```

Open:

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- Relationship notes: http://localhost:8000/schema/relationships

## Authentication

CRUD routes require either a bearer token or `X-API-Key`. Demo tokens are fake and configured in
code/Docker as `token:role` pairs.

Default roles:

- `demo-admin-token`: full CRUD.
- `demo-sales-token`: create, read, and update.
- `demo-read-token`: read-only.
- `demo-sync-token`: create, read, and update for integration jobs.

Example:

```bash
curl -H "Authorization: Bearer demo-admin-token" http://localhost:8000/accounts
```

## Security Shield

The app includes a demo security middleware layer before the CRUD API:

- Per-client rate limiting with `X-RateLimit-*` and `Retry-After` headers.
- Temporary blocking after repeated authentication failures.
- Detection for common probes: SQL injection, script injection, path traversal, command injection,
  and oversized requests.

These fake demo settings can be overridden by process environment variables or by editing Docker
Compose, but no `.env` file is needed:

- `RATE_LIMIT_REQUESTS`
- `RATE_LIMIT_WINDOW_SECONDS`
- `AUTH_FAILURE_LIMIT`
- `AUTH_FAILURE_WINDOW_SECONDS`
- `MAX_REQUEST_BYTES`

For production, move rate-limit counters and security events to Redis or another shared store, and
put this behind a managed WAF/API gateway. In this project it is intentionally local and readable so
the concepts are easy to demonstrate.

## Test

```bash
python -m pip install ".[dev]"
pytest
```
