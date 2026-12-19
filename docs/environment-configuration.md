# Environment configuration

The application reads `APP_NAME`, `ENVIRONMENT` and `DATABASE_URL` through `app/core/config.py`. The defaults target local development. An untracked `.env` file is supported locally.

For staging, set `ENVIRONMENT` to `staging` and supply the staging PostgreSQL URL as `DATABASE_URL` through the hosting platform's environment settings. Render's `postgresql://` connection string is accepted and converted to the SQLAlchemy `postgresql+psycopg://` driver format by the application. Explicit `postgresql+psycopg://` URLs also remain supported. Production is outside this phase and has no provisioned database. Do not copy local database values into staging.

Compose supplies a local database URL by default. If changing local database values, update the URL to match. See [database-operations.md](database-operations.md) for migration commands.
