import pandas as pd
from datetime import datetime, timezone
from decimal import Decimal


def prepare_bulk_dataframes(customers, orders, products, merchant):
    customers_df = pd.DataFrame(customers)
    orders_df = pd.DataFrame(orders)
    products_df = pd.DataFrame(products)

    def format_consent(row):
        if pd.notnull(row) and isinstance(row, dict):
            if 'consentUpdatedAt' in row and row['consentUpdatedAt']:
                row['consentUpdatedAt'] = pd.to_datetime(
                    row['consentUpdatedAt'])
        return row

    # --- Customers ---
    if not customers_df.empty:
        customers_df['emailMarketingConsent'] = customers_df['emailMarketingConsent'].apply(
            format_consent)
        customers_df['numberOfOrders'] = customers_df['numberOfOrders'].astype(
            int)
        customers_df['createdAt'] = pd.to_datetime(customers_df['createdAt'])
        customers_df.drop(columns=['updatedAt'], inplace=True, errors='ignore')
        customers_df['connectorRunTime'] = datetime.now(timezone.utc)
        customers_df['tags'] = customers_df['tags'].apply(
            lambda x: x if isinstance(x, list) else [])
        customers_df['merchant'] = merchant

        # Flatten phone and default address (blank if Shopify returned none)
        def _get(obj, key):
            return obj.get(key) if isinstance(obj, dict) else None

        blank = pd.Series([None] * len(customers_df), index=customers_df.index)
        phone_obj = customers_df['defaultPhoneNumber'] if 'defaultPhoneNumber' in customers_df else blank
        address = customers_df['defaultAddress'] if 'defaultAddress' in customers_df else blank
        customers_df['phone'] = [_get(p, 'phoneNumber') or _get(a, 'phone') or None
                                 for p, a in zip(phone_obj, address)]
        customers_df['default_address_zip'] = [_get(a, 'zip') for a in address]
        customers_df['default_address_country_code'] = [_get(a, 'countryCodeV2') for a in address]
        customers_df.drop(columns=['defaultPhoneNumber', 'defaultAddress'], inplace=True, errors='ignore')

    # --- Orders ---
    if not orders_df.empty:
        # Extract customer_id from the customer field
        if 'customer' in orders_df.columns:
            orders_df['customer_id'] = orders_df['customer'].apply(
                lambda x: x.get('id') if isinstance(x, dict) else None
            )
            orders_df.drop('customer', axis=1, inplace=True)

        # Flatten order-level money fields
        def _money_amount(row, field):
            val = row.get(field)
            if isinstance(val, dict):
                return val.get("shopMoney", {}).get("amount")
            return None

        for src, dst in [
            ("totalPriceSet", "total_price_amount"),
            ("subtotalPriceSet", "subtotal_price_amount"),
            ("totalDiscountsSet", "total_discounts_amount"),
            ("totalShippingPriceSet", "total_shipping_price_amount"),
            ("totalRefundedSet", "total_refunded_amount"),
            ("totalTaxSet", "total_tax_amount"),
        ]:
            orders_df[dst] = orders_df.apply(lambda row, s=src, d=dst: _money_amount(row, s), axis=1)
            orders_df.drop(columns=[src], inplace=True, errors='ignore')

        # tags
        orders_df['tags'] = orders_df['tags'].apply(
            lambda x: x if isinstance(x, list) else [])

        def _to_decimal(val):
            if val is None or (isinstance(val, float) and pd.isna(val)):
                return None
            return Decimal(str(val))

        # Handle line items
        orders_df['lineItems'] = orders_df['lineitems'].apply(lambda lineitems: [
            {
                "id": item.get("id"),
                "title": item.get("title"),
                "quantity": item.get("quantity"),
                "original_unit_price_amount": _to_decimal(
                    item.get("originalUnitPriceSet", {}).get("shopMoney", {}).get("amount")
                    if item.get("originalUnitPriceSet") else None),
                "discounted_unit_price_amount": _to_decimal(
                    item.get("discountedUnitPriceSet", {}).get("shopMoney", {}).get("amount")
                    if item.get("discountedUnitPriceSet") else None),
                "discounted_total_amount": _to_decimal(
                    item.get("discountedTotalSet", {}).get("shopMoney", {}).get("amount")
                    if item.get("discountedTotalSet") else None),
                "variantId": item.get("variant", {}).get("id") if item.get("variant") else None,
                "variantTitle": item.get("variant", {}).get("title") if item.get("variant") else None,
                "variantSku": item.get("variant", {}).get("sku") if item.get("variant") else None,
                "productId": item.get("variant", {}).get("product", {}).get("id")
                if item.get("variant") and item.get("variant").get("product") else None,
                "productTitle": item.get("variant", {}).get("product", {}).get("title")
                if item.get("variant") and item.get("variant").get("product") else None,
                "productType": item.get("variant", {}).get("product", {}).get("productType")
                if item.get("variant") and item.get("variant").get("product") else None,
                "productVendor": item.get("variant", {}).get("product", {}).get("vendor")
                if item.get("variant") and item.get("variant").get("product") else None,
            }
            for item in lineitems
        ])
        orders_df.drop('lineitems', axis=1, inplace=True)
        for amt_field in [
            "total_price_amount", "subtotal_price_amount", "total_discounts_amount",
            "total_shipping_price_amount", "total_refunded_amount", "total_tax_amount",
        ]:
            orders_df[amt_field] = orders_df[amt_field].apply(_to_decimal)

        orders_df['createdAt'] = pd.to_datetime(orders_df['createdAt'])
        orders_df['cancelledAt'] = pd.to_datetime(orders_df['cancelledAt'], errors='coerce')
        orders_df['connectorRunTime'] = datetime.now(timezone.utc)
        orders_df['merchant'] = merchant

    # --- Products ---
    if not products_df.empty:
        products_df['variants'] = products_df['variants'].apply(lambda variants: [
            {
                "id": variant.get("id"),
                "title": variant.get("title"),
                "price": variant.get("price"),
                "sku": variant.get("sku")
            }
            for variant in variants
        ])
        products_df['createdAt'] = pd.to_datetime(products_df['createdAt'])
        products_df.drop(columns=['updatedAt'], inplace=True, errors='ignore')
        products_df['connectorRunTime'] = datetime.now(timezone.utc)
        products_df['tags'] = products_df['tags'].apply(
            lambda x: x if isinstance(x, list) else [])
        products_df['merchant'] = merchant

    return customers_df, orders_df, products_df
