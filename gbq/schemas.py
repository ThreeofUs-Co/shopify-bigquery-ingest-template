from google.cloud import bigquery

# Schema for Customers
customers_schema = [
    bigquery.SchemaField("id", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("email", "STRING"),
    # Default phone number, falling back to the default address's phone
    bigquery.SchemaField("phone", "STRING"),
    bigquery.SchemaField("default_address_zip", "STRING"),
    bigquery.SchemaField("default_address_country_code", "STRING"),
    bigquery.SchemaField("emailMarketingConsent", "RECORD", mode="NULLABLE", fields=[
        bigquery.SchemaField("consentUpdatedAt", "TIMESTAMP"),
        bigquery.SchemaField("marketingOptInLevel", "STRING"),
        bigquery.SchemaField("marketingState", "STRING"),
    ]),
    bigquery.SchemaField("createdAt", "TIMESTAMP"),
    bigquery.SchemaField("connectorRunTime", "TIMESTAMP"),
    bigquery.SchemaField("merchant", "STRING"),
    bigquery.SchemaField("firstName", "STRING"),
    bigquery.SchemaField("lastName", "STRING"),
    bigquery.SchemaField("numberOfOrders", "INTEGER"),
    bigquery.SchemaField("amountSpent", "RECORD", mode="NULLABLE", fields=[
        bigquery.SchemaField("amount", "STRING"),
        bigquery.SchemaField("currencyCode", "STRING"),
    ]),
    bigquery.SchemaField("lastOrder", "RECORD", mode="NULLABLE", fields=[
        bigquery.SchemaField("id", "STRING"),
    ]),
    bigquery.SchemaField("tags", "STRING", mode="REPEATED"),
]

# Schema for Orders
orders_schema = [
    bigquery.SchemaField("id", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("customer_id", "STRING"),
    bigquery.SchemaField("createdAt", "TIMESTAMP"),
    bigquery.SchemaField("connectorRunTime", "TIMESTAMP"),
    bigquery.SchemaField("merchant", "STRING"),
    bigquery.SchemaField("currencyCode", "STRING"),
    bigquery.SchemaField("displayFinancialStatus", "STRING"),
    bigquery.SchemaField("displayFulfillmentStatus", "STRING"),
    bigquery.SchemaField("cancelledAt", "TIMESTAMP"),
    bigquery.SchemaField("tags", "STRING", mode="REPEATED"),
    bigquery.SchemaField("sourceName", "STRING"),
    bigquery.SchemaField("total_price_amount", "NUMERIC"),
    bigquery.SchemaField("subtotal_price_amount", "NUMERIC"),
    bigquery.SchemaField("total_discounts_amount", "NUMERIC"),
    bigquery.SchemaField("total_shipping_price_amount", "NUMERIC"),
    bigquery.SchemaField("total_refunded_amount", "NUMERIC"),
    bigquery.SchemaField("total_tax_amount", "NUMERIC"),  # tax before refunds (totalTaxSet)
    bigquery.SchemaField("lineItems", "RECORD", mode="REPEATED", fields=[
        bigquery.SchemaField("id", "STRING", mode="REQUIRED"),
        bigquery.SchemaField("title", "STRING"),
        bigquery.SchemaField("quantity", "INTEGER"),
        bigquery.SchemaField("original_unit_price_amount", "NUMERIC"),
        bigquery.SchemaField("discounted_unit_price_amount", "NUMERIC"),
        bigquery.SchemaField("discounted_total_amount", "NUMERIC"),
        bigquery.SchemaField("variantId", "STRING"),
        bigquery.SchemaField("variantTitle", "STRING"),
        bigquery.SchemaField("variantSku", "STRING"),
        bigquery.SchemaField("productId", "STRING"),
        bigquery.SchemaField("productTitle", "STRING"),
        bigquery.SchemaField("productType", "STRING"),
        bigquery.SchemaField("productVendor", "STRING"),
    ]),
]

# Schema for Products
products_schema = [
    bigquery.SchemaField("id", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("title", "STRING"),
    bigquery.SchemaField("bodyHtml", "STRING"),
    bigquery.SchemaField("vendor", "STRING"),
    bigquery.SchemaField("productType", "STRING"),
    bigquery.SchemaField("createdAt", "TIMESTAMP"),
    bigquery.SchemaField("handle", "STRING"),
    bigquery.SchemaField("connectorRunTime", "TIMESTAMP"),
    bigquery.SchemaField("merchant", "STRING"),
    bigquery.SchemaField("tags", "STRING", mode="REPEATED"),
    bigquery.SchemaField("variants", "RECORD", mode="REPEATED", fields=[
        bigquery.SchemaField("id", "STRING", mode="REQUIRED"),
        bigquery.SchemaField("title", "STRING"),
        bigquery.SchemaField("price", "STRING"),
        bigquery.SchemaField("sku", "STRING"),
    ]),
]
