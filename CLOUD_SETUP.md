# Running daily in Google Cloud

The job runs as a **Cloud Run Job** (`shopify-to-bq`, project `your-gcp-project`, region `europe-west2`).
**Cloud Scheduler** (`shopify-to-bq-daily`) starts it at 05:15 London time. Shopify credentials live in **Secret Manager**,
not in files. Clients are listed in `cloud/clients.txt` (no secrets in it).

Clone or fork this repo to get started.

## What it collects

| Table (in each client's `_bronze` dataset) | Notes |
|---|---|
| `shopify_Customers` | Includes email, names, email consent, and **`phone`** (default phone, falling back to the default address phone), **`default_address_zip`** and **`default_address_country_code`** |
| `shopify_Orders` | Includes totals, discounts, shipping, refunds and **`total_tax_amount`** (tax before refunds), plus line items |
| `shopify_Products` | Active products and variants |

Each run replaces the tables in full. Shopify counts phone, address, name and email as "protected customer data".
If those columns ever come back blank for a store, see "Blank phone or address" below.

## Who can do what (least privilege)

| Account | What it's for | Access |
|---|---|---|
| `shopify-ingest@your-gcp-project.iam.gserviceaccount.com` | The job runs as this, and the scheduler starts the job as it | Run BigQuery jobs. **Write to each client's `_bronze` dataset only.** **Read each client's own Shopify secret only.** It can't read `demo_staging`, `demo_audiences` or any other secret. |
| Default compute account (`PROJECT_NUMBER-compute@…`) | Cloud Build uses it to turn the code into a container on deploy | Build roles only (Run Builder, Artifact Registry Writer, Log Writer, Storage Object Viewer). **No Editor.** |

`cloud/deploy.sh` sets these permissions itself every time it runs. It never grants anything project-wide except
"run BigQuery jobs".

## One-time setup

### 1. Get Shopify access for the store
This setup uses a Shopify app called **"BigQuery Connector"**:

| | |
|---|---|
| Where it lives | Shopify **Dev Dashboard** (dev.shopify.com), *not* the store's own admin |
| Distribution | **Custom distribution** (installable on the named store only, not listed in the App Store) |
| Scopes | `read_customers`, `read_orders`, `read_products`, **`read_all_orders`** (approved by Shopify; without it only the last 60 days of orders are visible) |
| Protected customer data | Access granted for **Name, Email, Phone and Address** |
| Token | A permanent offline access token (`shpca_...`), stored as the latest version of the secret **`demo-shopify-token`** |

Only the token is stored in Google Cloud. The app's Client ID and Client secret stay in the Dev Dashboard
(app → Settings) and are only needed if the token has to be replaced (see below).

For a new client, do the same: create an app in the Dev Dashboard with custom distribution for their store, the same
scopes and protected-data access, then get a token as described in **"Replacing the Shopify token"**.
You also need the store's `.myshopify.com` address (Settings → Domains).

### Replacing the Shopify token
The token doesn't expire by itself. You only need a new one if the app is uninstalled, its scopes change, or the token
leaks. It's made in three steps: an **authorise link**, which gives you a one-time **code**, which you **exchange** for the token.

1. **Get the Client ID and Client secret:** Dev Dashboard → *BigQuery Connector* → Settings.
2. **Open the authorise link** in a browser while logged in to the store's admin (fill in the Client ID and the app's redirect URL,
   which must exactly match one of the *Allowed redirection URLs* in the app's configuration):
   ```
   https://demo-store.myshopify.com/admin/oauth/authorize?client_id=CLIENT_ID&scope=read_customers,read_orders,read_products,read_all_orders&redirect_uri=REDIRECT_URL&state=any-random-text
   ```
   Approve the install. The browser is sent to the redirect URL with `?code=...&shop=...&state=...` on the end.
   Copy the `code` value. It works once and only for a few minutes, so do step 3 straight away.
3. **Exchange the code for the token** (in Terminal):
   ```bash
   curl -sS -X POST "https://demo-store.myshopify.com/admin/oauth/access_token" \
     -d client_id=CLIENT_ID -d client_secret=CLIENT_SECRET -d code=CODE
   ```
   The reply contains `"access_token":"shpca_..."` and the granted `scope`. Check the scope includes `read_all_orders`.
4. **Save it** as a new version of the secret, with no line break on the end:
   ```bash
   printf '%s' 'shpca_...' | gcloud secrets versions add demo-shopify-token \
     --data-file=- --project your-gcp-project
   ```
   (Or run `bash cloud/add_client.sh` with the same client name and choose option 1, which also checks the token against Shopify.)
   No redeploy is needed: every run reads the latest version. Then **disable** (don't destroy) the previous version:
   console → Security → Secret Manager → `demo-shopify-token` → Versions → ⋮ → Disable.
   It can be re-enabled if something goes wrong.

The pipeline strips spaces and line breaks from every secret it reads, so a stray trailing line break no longer breaks it.

### 2. Get the code
On your laptop:
```bash
git clone https://github.com/ThreeofUs-Co/shopify-bigquery-ingest-template && cd shopify-bigquery-ingest-template
```

You need `gcloud` signed in as an owner of `your-gcp-project` (`gcloud auth login`). The scripts point themselves at
`your-gcp-project` and **don't** change your default gcloud project.

### 3. Add each client
```bash
bash cloud/add_client.sh
```
It asks for the short name, store address, dataset and credentials, checks them against Shopify, and saves them.
Run it once per client.

### 4. Deploy and schedule
```bash
bash cloud/deploy.sh
```
This creates or updates `shopify-ingest` and its permissions, creates any missing `_bronze` dataset (in London), builds
and deploys the job, and schedules it. Say `y` at the end to run it once straight away. When it says *Success*,
check the dataset in BigQuery for `shopify_Customers`, `shopify_Orders`, `shopify_Products`.

If you see `RATE_LIMIT_EXCEEDED`, it's a shared Google limit. The script retries by itself. If it still stops, just run it again,
because it's safe to re-run.

## Later
- **Add a client:** `bash cloud/add_client.sh` → `bash cloud/deploy.sh`, then commit `cloud/clients.txt`.
- **Replace the token:** see "Replacing the Shopify token" above (no redeploy needed, it always uses the latest secret version)
- **Changed the code:** `git commit` and `git push`, then `bash cloud/deploy.sh`.
- **See what happened:** console → Cloud Run → Jobs → `shopify-to-bq` → Logs / History
- **Run it now:** `gcloud run jobs execute shopify-to-bq --region europe-west2 --project your-gcp-project`

## Alerts
- Set up a Cloud Monitoring alert that emails you whenever a run of `shopify-to-bq` fails (metric
  `run.googleapis.com/job/completed_execution_count` with `result="failed"`). `deploy.sh` doesn't create it for you.
- The audience project (`your-gcp-project` Dataform, 06:00) also refuses to run on data that wasn't loaded today, and
  sends its own failure email. So a failed or late Shopify run is caught twice.

## Blank phone or address
If `phone` / `default_address_zip` are suddenly empty for a store while email still works, Shopify has stopped returning
protected customer data to the app. In the store's **Dev Dashboard → the app → Configuration / API access →
Protected customer data access**, make sure **Name, Email, Phone and Address** are all selected, save, and run the job again.

## Safety
- Each run replaces the tables in full. If a pull comes back with less than half the rows already in BigQuery, the job
  refuses to overwrite and fails instead (protects history if Shopify access shrinks). Set the env var `ALLOW_SHRINK=true` to override.
- One client failing doesn't stop the others, but the run is marked failed.
- Deleted Shopify customers drop out of `_bronze` on the next run, because of the full replace. The audience project
  relies on this for GDPR deletions, so keep the full-replace behaviour.
