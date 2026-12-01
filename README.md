# Shopify to BigQuery ingest

A small Python job that copies a Shopify store's customers, orders and products into BigQuery every day, using Shopify's GraphQL bulk operations. It runs on Cloud Run, and one deployment can load several stores.

This is step 1 of a two-part template. Step 2, which turns the data into customer segments and syncs them to Meta and Google, is [shopify-audience-sync-template](https://github.com/ThreeofUs-Co/shopify-audience-sync-template). The full walkthrough is in our blog post (link to come).

Built by [Three of Us](https://threeofus.co). Shared as is under the MIT licence: use it, change it, no support promised.

**Before you start:** your Shopify app needs the `read_all_orders` scope (approved by Shopify) to see orders older than 60 days, and it has to declare the protected customer data fields it reads (email, name, phone, address).

---

## How it works

1. Authenticates with Shopify using a private app token
2. Submits GraphQL bulk operation mutations for customers, orders, and products
3. Polls until each bulk operation completes, then downloads the resulting JSONL file from Shopify's CDN
4. Parses and transforms the nested JSONL into flat pandas DataFrames
5. Creates BigQuery tables if they don't exist, then uploads with `WRITE_TRUNCATE` (full replace)

Each entity (customers, orders, products) is run as its own separate bulk operation.

---

## Project structure

```
main.py                        # Entry point — orchestrates the full pipeline
config/settings.py             # Loads and validates env variables
client/
  shopify_client.py            # Initialises the Shopify API session
  gbq_client.py                # Initialises the BigQuery client
graphql/
  customers.py                 # Bulk GraphQL query for customers
  orders.py                    # Bulk GraphQL query for orders (with line items)
  products.py                  # Bulk GraphQL query for products (with variants)
services/
  bulk_operations.py           # Submits bulk ops, polls status, downloads JSONL
transformations/
  prepare_bulk_data.py         # Parses JSONL results into DataFrames, cleans data
gbq/
  schemas.py                   # BigQuery table schemas
  create_tables.py             # Creates dataset/table if missing
  upload_data.py               # Loads DataFrames into BigQuery (WRITE_TRUNCATE)
secrets/
  gbq_service_account.json     # GCP service account key (not committed)
```

---

## Setup

### 1. Install dependencies

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure `.env`

Copy the structure below and fill in values for each client you want to run:

```env
VERSION=2026-10
GOOGLE_APPLICATION_CREDENTIALS=secrets/gbq_service_account.json
ACTIVE_CLIENT=clientname

CLIENTNAME_SHOPIFY_TOKEN=shpat_...
CLIENTNAME_SHOPIFY_DOMAIN=clientname.myshopify.com
CLIENTNAME_BQ_DATASET=clientname
```

`ACTIVE_CLIENT` controls which client's variables are loaded. The value is uppercased and used as a prefix to look up `_SHOPIFY_TOKEN`, `_SHOPIFY_DOMAIN`, and `_BQ_DATASET`.

### 3. GCP service account

- Create a service account in GCP with the **BigQuery Data Editor** and **BigQuery Job User** roles
- Download the JSON key and place it at `secrets/gbq_service_account.json`
- The client is initialised automatically from the path in `GOOGLE_APPLICATION_CREDENTIALS`

---

## Usage

Run for a specific client by passing `--client`:

```bash
python main.py --client demo
```

`--client` overrides `ACTIVE_CLIENT` in `.env`. If neither is provided, the script exits with an error.

---

## Adding a new client

1. **Get a Shopify API token** — in the Shopify admin for the store, go to Settings → Apps and sales channels → Develop apps. Create a private app and grant it read access to orders, customers, and products. Copy the Admin API access token.

2. **Add variables to `.env`**:

```env
NEWCLIENT_SHOPIFY_TOKEN=shpat_...
NEWCLIENT_SHOPIFY_DOMAIN=newclient.myshopify.com
NEWCLIENT_BQ_DATASET=newclient
```

3. **Run**:

```bash
python main.py --client newclient
```

The pipeline will create the BigQuery dataset and tables automatically on first run.

---

## Running daily in Google Cloud

See [CLOUD_SETUP.md](CLOUD_SETUP.md). Cloud Run Job + Cloud Scheduler + Secret Manager, multi-client via `run_all.py`. Stores can use a static token (`_SHOPIFY_TOKEN`) or a Dev Dashboard app's `_SHOPIFY_CLIENT_ID` + `_SHOPIFY_CLIENT_SECRET` (a fresh 24h token is fetched each run).

---

## Building it with Claude Code

`CLAUDE.md` gives a coding assistant the context it needs. Start with a single store on your laptop, check the tables land in BigQuery, then follow `CLOUD_SETUP.md` to deploy.
