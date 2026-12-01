# shopify-bigquery-ingest — context for coding assistants

## What this is
A Python job that loads Shopify customers, orders and products into BigQuery using GraphQL bulk
operations, then fully replaces the raw ("bronze") tables. Runs daily as a Cloud Run job, one
deployment for many stores (`run_all.py` reads `cloud/clients.txt`).

## How it works
1. `config/settings.py` reads `ACTIVE_CLIENT`, uppercases it, and loads `<CLIENT>_SHOPIFY_DOMAIN`,
   `<CLIENT>_BQ_DATASET` and either `<CLIENT>_SHOPIFY_TOKEN` or a Dev Dashboard app's
   `<CLIENT>_SHOPIFY_CLIENT_ID` + `<CLIENT>_SHOPIFY_CLIENT_SECRET`.
2. `services/bulk_operations.py` starts one bulk operation per object, polls until it's ready,
   and downloads the JSONL file.
3. `transformations/prepare_bulk_data.py` flattens it into DataFrames.
4. `gbq/` creates tables if missing and loads with WRITE_TRUNCATE (full replace).

## Rules
- Never commit secrets. Locally they live in `.env` (git-ignored); in Google Cloud, in Secret Manager.
- Keep full replace. It means refunds and edits to old orders are always picked up.
- `connectorRunTime` is when the pipeline ran, not Shopify's updatedAt.
- The job's service account may only write each client's `_bronze` dataset and read that client's
  own Shopify secret. `cloud/deploy.sh` sets this up; don't widen it.
- Pause and ask before anything that creates cloud resources or changes permissions.

## Placeholders to replace
`your-gcp-project`, `demo` / `demo_bronze` / `demo-store.myshopify.com`, region `europe-west2`,
and the alert email in `cloud/deploy.sh` if you add one.

## Layout
- `main.py` single store, `run_all.py` all stores in `cloud/clients.txt`
- `client/` Shopify and BigQuery clients · `graphql/` bulk queries · `services/` bulk operations
- `transformations/` flattening · `gbq/` schemas, table creation, upload · `cloud/` deploy scripts
