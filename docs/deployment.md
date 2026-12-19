# Deployment

The demo branch adds a synthetic trade-review workflow. No provider resources have been provisioned. Hosting requires Jackson's approval and an independent review of the outstanding security requirements.

See [staging-readiness.md](staging-readiness.md) for the approval checklist and verification evidence to collect.

## Local development

Copy `.env.example` to `.env` and run `docker compose up --build`. Check `http://localhost:8000/live` and `http://localhost:8000/ready`. The existing `/health` endpoint remains available. Stop with `docker compose down`.

## Proposed staging architecture

The proposed architecture uses one Render Docker web service connected to one managed PostgreSQL instance. Use the provider-generated HTTPS address. Run `alembic upgrade head` against the staging database before verifying the new application revision. Provider setup and charges require Jackson's approval. Revision `0001_demo` creates the demo tables.

After approval, connect `STHB2025/tradeguardX` and select the approved demo commit and Docker. Configure the variables described in [environment-configuration.md](environment-configuration.md). For the paid web service, set the pre-deploy command to `alembic upgrade head` and the HTTP health check path to `/ready`. The container listens on port 8000. Deploy the selected commit and record its SHA from the deployment history. Check `/live` and `/ready` on the generated URL, and inspect the deployment and application logs. Record the results and URL. Follow [rollback.md](rollback.md) if verification fails.

CI runs migrations against a temporary PostgreSQL service, runs tests, builds the image and checks container startup and readiness on pull requests and pushes to `main`. Provider deployment is not configured. Do not enable automatic deployment until the provider configuration and test gate have been approved. See [Render deployment documentation](https://render.com/docs/deploys) and [health checks](https://render.com/docs/health-checks).

## Hosting comparison

Render offers Docker web services, managed PostgreSQL, GitHub deployment, logs and health checks. Paid Postgres includes point-in-time recovery. Free Postgres expires after 30 days and lacks managed backups. Render's fixed small-instance prices make initial budgeting straightforward. Its service configuration and recovery tooling are provider-specific.

Railway supports container builds, GitHub deployment, PostgreSQL services, logs and health checks. Usage is metered, and volume backups can be scheduled. Database backup defaults depend on the plan. Its volume and service settings are provider-specific. Both platforms can run the repository's Docker image and PostgreSQL, which helps with portability.

Estimate as of 18 December 2026, using approximately R17.71 per US dollar. Render Hobby workspace with a $7 web service, $6 database and 1 GB of database storage at $0.30 per month is about $13.30 or R236 monthly. Railway Hobby has a $5 minimum usage commitment. An illustrative combined 1 GB RAM, 0.1 vCPU average and 1 GB volume for 730 hours is about $12.33 or R218 monthly before egress and backups. Actual usage can differ. Estimates exclude taxes, extra storage, bandwidth and other charges. No charges have been incurred or confirmed by this work.

Sources include [Render pricing](https://render.com/pricing), [Render backups](https://render.com/docs/postgresql-backups), [Railway pricing](https://railway.com/pricing), [Railway backups](https://docs.railway.com/volumes/backups), and the [18 December exchange rate](https://currencyapi.com/central-bank-exchange-rates/sarb/usd).
