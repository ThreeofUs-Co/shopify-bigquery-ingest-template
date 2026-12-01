from google.api_core.exceptions import NotFound
from google.cloud import bigquery
from client.gbq_client import gbq_client
from config.settings import BQ_LOCATION


def create_table(dataset_id: str, table_id: str, schema: list):
    # Ensure dataset exists (in the same region as the rest of the warehouse)
    full_dataset_id = f"{gbq_client.project}.{dataset_id}"
    try:
        gbq_client.get_dataset(full_dataset_id)
    except NotFound:
        dataset = bigquery.Dataset(full_dataset_id)
        dataset.location = BQ_LOCATION
        gbq_client.create_dataset(dataset)
        print(f"Created dataset '{full_dataset_id}' in {BQ_LOCATION}.")

    full_table_id = f"{gbq_client.project}.{dataset_id}.{table_id}"
    try:
        gbq_client.get_table(full_table_id)
        print(f"Table '{full_table_id}' already exists.")
    except NotFound:
        gbq_client.create_table(bigquery.Table(full_table_id, schema=schema))
        print(f"Created table '{full_table_id}'.")
