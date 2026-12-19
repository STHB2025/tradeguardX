# Staging readiness

Status is **REQUIRES JACKSON'S APPROVAL**. No staging resources or public endpoint have been created. Independent security assessment remains outstanding. Phase 1 and production are outside this scope.

## Proposed resources and cost

Use a Render Docker web service and a paid managed PostgreSQL instance in the same region. The existing Dockerfile listens on port 8000. Use the Render-generated address. The earlier small-instance estimate was $13.30 per month before storage growth, bandwidth and taxes, approximately R236 at R17.71 per dollar. Confirm current pricing and the selected region before approval. Recovery instances can add charges. See [Render pricing](https://render.com/pricing).

The proposed starting plans are `0.5c-512mb` for the web service and `0.1c-256mb` for PostgreSQL. With 1 GB of database storage, the illustrative monthly total is $7 + $6 + $0.30. Render's default disk size for a new paid database can be larger, so confirm the selected disk size and total in the dashboard. Frankfurt is a candidate region for evaluation. Render also lists Oregon, Ohio, Virginia and Singapore, with no South African region listed. Jackson must approve the region and spending limit before provisioning. See [Render regions](https://render.com/docs/regions) and the [Blueprint reference](https://render.com/docs/blueprint-spec).

## Before provisioning

- Obtain Jackson's approval for the provider, region, budget and any recovery resources.
- Complete the independent security assessment and resolve its findings before accepting real data.
- Confirm the target commit has a successful CI run. Record its SHA and the intended database and service names.
- Confirm the staging environment values described in [environment-configuration.md](environment-configuration.md).

## After approval

1. Create the database and paid Docker web service for staging only. Keep automatic deployment disabled until the release process is approved. Set the HTTP health check path to `/ready` and the pre-deploy command to `alembic upgrade head`.
2. Deploy the selected commit and verify the pre-deploy command succeeded. Run `alembic current` in the staging application environment and record the results. The demo revision is `0001_demo`.
3. Check the generated HTTPS address at `/live` and `/ready`. Both should return HTTP 200 with the documented JSON. Review deployment and application logs for startup failures.
4. Record the URL, commit, migration output and verification time. Confirm the previous successful deploy is available for rollback.
5. Review the recovery procedure in [database-operations.md](database-operations.md). Obtain approval before creating a recovery instance and record any restore verification separately.

Follow [rollback.md](rollback.md) if verification fails. No deployment or recovery exercise has been performed for this project.
