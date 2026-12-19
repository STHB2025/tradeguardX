# Database operations

The project has an Alembic environment and no schema revisions yet. No business tables are created in Phase 0.5.

## Migrations

With Compose running, use `docker compose run --rm api alembic upgrade head` and `docker compose run --rm api alembic current`. An empty revision history is expected until a migration is added. For staging, run the same Alembic commands from the deployed image with the staging environment configured. Record the command result and application commit.

Check `/ready` to verify the application can execute a database query. `/live` checks only the API process.

## Backup and restore

Render paid PostgreSQL supports point-in-time recovery and logical exports. In the database dashboard, open Recovery and create an export. Record its timestamp and verify the export completes. A recovery creates a separate database instance. Review the cost of that instance before creating it.

For a logical backup with PostgreSQL client tools configured for the intended database, run `pg_dump --format=custom --file=tradeguard.dump`. Restore into a separate, empty database using `pg_restore --dbname=<restore_database> tradeguard.dump`. Verify the restored schema and application readiness before any cutover. Keep the original database until the restored instance has been verified and the cutover approved.

For point-in-time recovery, choose an available recovery timestamp in Render, create the recovery instance, and verify it before updating the application database target. Follow [Render recovery documentation](https://render.com/docs/postgresql-backups) for current limits. No restore has been performed for this project.
