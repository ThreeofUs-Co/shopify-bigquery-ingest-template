import argparse
import os
from dotenv import load_dotenv


def main():
    load_dotenv()  # don't override --client or cloud env vars

    parser = argparse.ArgumentParser(description="Shopify to BigQuery pipeline")
    parser.add_argument("--client", help="Client name (overrides ACTIVE_CLIENT in .env)")
    parser.add_argument("--tables", nargs="+", choices=["customers", "orders", "products"],
                        help="Tables to run (default: all)")
    args = parser.parse_args()

    if args.client:
        os.environ["ACTIVE_CLIENT"] = args.client
    elif not os.environ.get("ACTIVE_CLIENT"):
        parser.error("No client specified. Pass --client <name> or set ACTIVE_CLIENT in .env.")

    from gbq.schemas import customers_schema, orders_schema, products_schema
    from gbq.create_tables import create_table
    from gbq.upload_data import upload_dataframes_to_bigquery
    from client.shopify_client import get_shopify_client
    from config.settings import SHOPIFY_DOMAIN, BQ_DATASET
    from graphql.customers import customers_query
    from graphql.orders import orders_query
    from graphql.products import products_query
    from transformations.prepare_bulk_data import prepare_bulk_dataframes
    from services.bulk_operations import start_bulk_operation, wait_for_bulk_completion, fetch_bulk_data

    def run_bulk_and_get_data(query, data_type: str, merchant: str):
        print(f"\nStarting {data_type} bulk operation...")
        operation_id = start_bulk_operation(query)
        operation = wait_for_bulk_completion(operation_id)
        print(f"{data_type.capitalize()} bulk operation completed.")

        raw_customers, raw_orders, raw_products = fetch_bulk_data(operation)
        return prepare_bulk_dataframes(raw_customers, raw_orders, raw_products, merchant)

    tables = args.tables or ["customers", "orders", "products"]

    print(f"Running client: {os.environ['ACTIVE_CLIENT']}")
    get_shopify_client()

    # --- Pull and transform data ---
    dataframes = {}
    schemas = {}

    if "customers" in tables:
        df_customers, _, _ = run_bulk_and_get_data(customers_query, "customers", SHOPIFY_DOMAIN)
        dataframes["shopify_Customers"] = df_customers
        schemas["shopify_Customers"] = customers_schema

    if "orders" in tables:
        _, df_orders, _ = run_bulk_and_get_data(orders_query, "orders", SHOPIFY_DOMAIN)
        dataframes["shopify_Orders"] = df_orders
        schemas["shopify_Orders"] = orders_schema

    if "products" in tables:
        _, _, df_products = run_bulk_and_get_data(products_query, "products", SHOPIFY_DOMAIN)
        dataframes["shopify_Products"] = df_products
        schemas["shopify_Products"] = products_schema

    # --- Create BigQuery tables if needed ---
    for table in schemas:
        create_table(BQ_DATASET, table, schemas[table])

    # --- Upload to BigQuery ---
    upload_dataframes_to_bigquery(dataframes, BQ_DATASET, schemas)


if __name__ == "__main__":
    main()
