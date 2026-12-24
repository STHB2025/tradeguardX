# Database operations

The demo uses Alembic revisions `0001_demo` and `0002_beacon`. The second revision creates normalized Beacon events, provider refresh state and acknowledgement records. All Beacon events in this branch come from synthetic fixtures. CI tests revisions against an isolated PostgreSQL service. Downgrading drops the associated tables and their contents.

## Schema decisions outstanding

The demo uses UUID trade identifiers and numbered versions. Each preflight references one trade version. Check results reference their preflight, and decisions reference the preflight they evaluated. Buyer, supplier and product are demonstration text fields. Production data modeling, tenant separation and an independently assessed audit ledger remain open.

## Migrations

With Compose running, use `docker compose run --rm api alembic upgrade head` and `docker compose run --rm api alembic current`. CI also runs `alembic downgrade base` followed by `alembic upgrade head` against its disposable PostgreSQL service. Never downgrade a database containing data you need. For staging, run the upgrade from the deployed image with the staging environment configured. Record the command result and application commit.

Check `/ready` to verify the application can execute a database query. `/live` checks only the API process.

## Backup and restore

Render paid PostgreSQL supports point-in-time recovery and logical exports. In the database dashboard, open Recovery and create an export. Record its timestamp and verify the export completes. A recovery creates a separate database instance. Review the cost of that instance before creating it.

For a logical backup with PostgreSQL client tools configured for the intended database, run `pg_dump --format=custom --file=tradeguard.dump`. Restore into a separate, empty database using `pg_restore --dbname=<restore_database> tradeguard.dump`. Verify the restored schema and application readiness before any cutover. Keep the original database until the restored instance has been verified and the cutover approved.

For point-in-time recovery, choose an available recovery timestamp in Render, create the recovery instance, and verify it before updating the application database target. Follow [Render recovery documentation](https://render.com/docs/postgresql-backups) for current limits. No restore has been performed for this project.
