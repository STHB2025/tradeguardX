# TradeGuard

**Prepare. Verify. Protect. Execute. Track.**

TradeGuard is an API-first platform for helping businesses prepare, verify, protect, and manage international trade transactions. The first planned corridor is South African agricultural exports to Tripoli, Libya, with an architecture intended to support additional corridors and products.

This repository currently contains **Phase 0 infrastructure only**: a FastAPI health endpoint, PostgreSQL development service, environment configuration, Alembic migration scaffolding, and automated tests. It does not yet implement trade workflows, screening, payment controls, authentication, or banking integrations.

> This repository is currently public. Do not commit credentials, customer information, trade documents, or other confidential material. Values in `.env.example` are for local development only.

## Local development

Requirements: Docker Engine with the Docker Compose plugin.

1. Copy the example environment file:

   ```powershell
   Copy-Item .env.example .env
   ```

2. Start the API and PostgreSQL:

   ```shell
   docker compose up --build
   ```

3. Check readiness:

   ```shell
   curl http://localhost:8000/health
   ```

   The response is `{"status":"ok","database":"ok"}` when the API can reach PostgreSQL. OpenAPI documentation is available at `http://localhost:8000/docs` during local development.

4. Run the test suite against the Compose PostgreSQL service:

   ```shell
   docker compose run --rm api pytest
   ```

Stop services with `docker compose down`. The named PostgreSQL volume persists data across restarts. Remove it with `docker compose down --volumes` only when you intentionally want to discard local database data.

## Configuration

`DATABASE_URL` is read from the environment (and from an untracked `.env` file for local development). If you change the database credentials in `.env`, keep `DATABASE_URL` in sync. Compose supplies a local-only default when it is unset. Do not reuse the development database credentials outside a local machine.

Alembic is initialized for future schema migrations. No domain tables or migrations are included in Phase 0.

## Phase boundary

The initial scope is repository and infrastructure setup. Tenant isolation, authentication, database role separation, trade records, audit events, screening, payment controls, and integrations belong to later approved phases. No live banking integration or escrow capability is claimed.

