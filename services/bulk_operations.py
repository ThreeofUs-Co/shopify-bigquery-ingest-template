import json
import time
import urllib.request

import shopify

POLL_SECONDS = 10
TIMEOUT_SECONDS = 3 * 60 * 60  # give up after 3 hours


def _gql(query: str, variables: dict = None) -> dict:
    """Run a GraphQL call and fail loudly on errors instead of carrying on with bad data."""
    response = json.loads(shopify.GraphQL().execute(query, variables=variables))
    if response.get("errors"):
        raise RuntimeError(f"Shopify GraphQL error: {response['errors']}")
    return response["data"]


START_MUTATION = """
mutation run($query: String!) {
  bulkOperationRunQuery(query: $query) {
    bulkOperation { id status }
    userErrors { field message }
  }
}
"""


def start_bulk_operation(query: str) -> str:
    """Submits the bulk query and returns its ID. Waits and retries if another one is running."""
    for attempt in range(30):
        result = _gql(START_MUTATION, {"query": query})["bulkOperationRunQuery"]
        errors = result.get("userErrors") or []
        if not errors:
            return result["bulkOperation"]["id"]
        if any("in progress" in (e.get("message") or "").lower() for e in errors):
            print("Another bulk operation is running on this store; waiting 30s...")
            time.sleep(30)
            continue
        raise RuntimeError(f"Shopify rejected the bulk operation: {errors}")
    raise RuntimeError("Gave up waiting for another bulk operation to finish.")


STATUS_QUERY = """
query status($id: ID!) {
  node(id: $id) {
    ... on BulkOperation { id status errorCode objectCount url partialDataUrl }
  }
}
"""


def wait_for_bulk_completion(operation_id: str) -> dict:
    """Polls this specific bulk operation until it finishes."""
    print("Waiting for Shopify bulk operation to complete...")
    started = time.time()
    while True:
        op = _gql(STATUS_QUERY, {"id": operation_id})["node"]
        print(f"Status: {op['status']} ({op.get('objectCount')} objects)")
        if op["status"] == "COMPLETED":
            return op
        if op["status"] in ("FAILED", "CANCELED", "CANCELING", "EXPIRED"):
            raise RuntimeError(f"Bulk operation {op['status']}: {op.get('errorCode')}")
        if time.time() - started > TIMEOUT_SECONDS:
            raise TimeoutError("Bulk operation took longer than 3 hours.")
        time.sleep(POLL_SECONDS)


def fetch_bulk_data(operation: dict):
    customers, orders, products = [], [], []
    orders_dict, products_dict = {}, {}

    url = operation.get("url")
    if not url:  # Shopify returns no file when there are zero results
        return customers, orders, products

    with urllib.request.urlopen(url, timeout=600) as data:
        for line in data:
            line_dict = json.loads(line.decode("utf8"))
            if "__parentId" not in line_dict:
                gid = line_dict.get("id", "")
                if "/Product/" in gid:
                    line_dict["variants"] = []
                    products.append(line_dict)
                    products_dict[gid] = line_dict
                elif "/Customer/" in gid:
                    customers.append(line_dict)
                elif "/Order/" in gid:
                    line_dict["lineitems"] = []
                    orders.append(line_dict)
                    orders_dict[gid] = line_dict
            else:
                parent_id = line_dict["__parentId"]
                if parent_id in orders_dict:
                    orders_dict[parent_id]["lineitems"].append(line_dict)
                elif parent_id in products_dict:
                    products_dict[parent_id]["variants"].append(line_dict)

    return customers, orders, products
