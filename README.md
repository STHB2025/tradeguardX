# TradeGuard

**Prepare. Verify. Protect. Execute. Track.**

TradeGuard is an API-first platform for helping businesses prepare, verify, protect, and manage international trade transactions. The first planned corridor is South African agricultural exports to Tripoli, Libya, with an architecture intended to support additional corridors and products.

The `demo-submission` branch contains a **synthetic, single-workspace demonstration** of trade versioning, basic preflight checks and review decisions. The existing infrastructure provides FastAPI, PostgreSQL, Alembic and CI. The demo has no banking integrations or payment execution. See [the demo guide](docs/demo.md) for examples and limitations.

The `beacon-sandbox` branch adds a synthetic transaction provider and local Beacon state API. It does not connect to Investec. See [the Beacon guide](docs/beacon.md) for example scenarios.

> This repository is currently public. Do not commit credentials, customer information, trade documents, or other confidential material. Values in `.env.example` are for local development only.

## Local development

Requirements: Docker Engine with the Docker Compose plugin.

1. Copy the example environment file:

   ```powershell
   Copy-Item .env.example .env
   ```

2. Start PostgreSQL, apply migrations, then start the API:

   ```shell
   docker compose up -d db
   docker compose run --rm --build api alembic upgrade head
   docker compose up -d api
   ```

3. Check readiness:

   ```shell
   curl http://localhost:8000/health
   ```

   The response is `{"status":"ok","database":"ok"}` when the API can reach PostgreSQL. OpenAPI documentation is available at `http://localhost:8000/docs` during local development.

4. Run the test suite against a separate, disposable PostgreSQL service:

   ```shell
   docker compose --profile test run --rm --build test
   ```

Stop services with `docker compose down`. The named PostgreSQL volume persists data across restarts. Remove it with `docker compose down --volumes` only when you intentionally want to discard local database data.

## Configuration

`DATABASE_URL` is read from the environment (and from an untracked `.env` file for local development). If you change the database credentials in `.env`, keep `DATABASE_URL` in sync. Compose supplies a local-only default when it is unset. Do not reuse the development database credentials outside a local machine.

The demo and Beacon schemas are created by Alembic revisions `0001_demo` and `0002_beacon`. See [database operations](docs/database-operations.md) for migration and recovery procedures.

## Phase boundary

The demo uses synthetic data in one workspace. Authentication, tenant isolation, database role separation and a protected audit ledger are outstanding. It is unsuitable for real customer data or public multi-user deployment. No live banking integration or escrow capability is claimed.

