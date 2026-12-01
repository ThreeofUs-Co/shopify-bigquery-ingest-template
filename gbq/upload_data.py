import os
from google.cloud import bigquery
from client.gbq_client import gbq_client

# Safety net: refuse to replace a table with less than half its current rows
# (e.g. if Shopify access shrinks to 60 days of orders). Set ALLOW_SHRINK=true to override.
MIN_RATIO = 0.5


def upload_dataframes_to_bigquery(dataframes: dict, dataset_id: str, schemas: dict):
    allow_shrink = os.getenv("ALLOW_SHRINK", "").lower() == "true"
    for name, df in dataframes.items():
        table_id = f"{gbq_client.project}.{dataset_id}.{name}"
        if df.empty:
            print(f"Skipped '{name}' - DataFrame is empty.")
            continue

        existing = gbq_client.get_table(table_id).num_rows or 0
        if not allow_shrink and existing > 100 and len(df) < existing * MIN_RATIO:
            raise RuntimeError(
                f"{table_id}: new pull has {len(df)} rows vs {existing} in BigQuery. "
                "Refusing to overwrite. Set ALLOW_SHRINK=true if this is expected.")

        job_config = bigquery.LoadJobConfig(
            schema=schemas[name],
            write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
        )
        gbq_client.load_table_from_dataframe(df, table_id, job_config=job_config).result()
        print(f"Loaded {gbq_client.get_table(table_id).num_rows} rows to {table_id}")
