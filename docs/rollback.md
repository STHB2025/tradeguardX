# Rollback

Record the deployed commit SHA and migration revision before a staging release. If `/ready` fails, inspect application and deployment logs and identify the affected revision. Use the provider's deployment history to select the last known working application revision. Verify `/live` and `/ready` after rollback and record the outcome.

In Render, open the service's Deploys page, select a retained successful deploy and choose Rollback. Dashboard rollbacks disable automatic deploys. Check the current settings before the next release. See [Render rollback documentation](https://render.com/docs/rollbacks) for retention and configuration details.

Application rollback does not reverse database migrations. This phase has no schema revisions. For future revisions, check compatibility before rolling back. If database recovery is needed, follow [database-operations.md](database-operations.md) and verify a separate restored instance before switching the application over. Recovery may incur additional charges and requires approval.
