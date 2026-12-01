#!/usr/bin/env bash
# Adds (or updates) one Shopify store. Stores its credentials in Secret Manager
# and records it in cloud/clients.txt. Run deploy.sh afterwards.
set -euo pipefail
PROJECT_ID="${PROJECT_ID:-your-gcp-project}"   # change here (or set PROJECT_ID) to deploy elsewhere
cd "$(dirname "$0")/.."

export CLOUDSDK_CORE_PROJECT="$PROJECT_ID"   # applies to this script only
gcloud services enable secretmanager.googleapis.com --quiet

read -rp "Client short name, lowercase letters/numbers only (e.g. demo): " NAME
[[ "$NAME" =~ ^[a-z0-9]+$ ]] || { echo "Use lowercase letters and numbers only, no spaces."; exit 1; }
read -rp "Shopify store address ending .myshopify.com: " DOMAIN
DOMAIN=${DOMAIN#https://}; DOMAIN=${DOMAIN%/}
[[ "$DOMAIN" == *.myshopify.com ]] || { echo "Needs the .myshopify.com address, not the public website."; exit 1; }
read -rp "BigQuery dataset name (e.g. demo_bronze): " DATASET
echo "How does this store give API access?"
echo "  1) An Admin API access token (starts shpat_ or shpca_)"
echo "  2) A Client ID + Client secret from a Shopify Dev Dashboard app"
read -rp "Type 1 or 2: " CHOICE

if [[ "$CHOICE" == "1" ]]; then
  read -rsp "Paste the access token (it won't show on screen), then press Enter: " TOKEN; echo
  AUTH=token
else
  read -rp "Paste the Client ID: " CID
  read -rsp "Paste the Client secret (it won't show on screen), then press Enter: " CSECRET; echo
  echo "Asking Shopify for a token to check these work..."
  TOKEN=$(curl -sS -X POST "https://$DOMAIN/admin/oauth/access_token" \
    -H "Content-Type: application/x-www-form-urlencoded" \
    --data-urlencode grant_type=client_credentials \
    --data-urlencode "client_id=$CID" --data-urlencode "client_secret=$CSECRET" \
    | python3 -c 'import sys,json
try: print(json.load(sys.stdin).get("access_token",""))
except Exception: print("")')
  [[ -n "$TOKEN" ]] || { echo "Shopify didn't accept that Client ID/secret. Check them, and that the app is installed on the store."; exit 1; }
  AUTH=app
fi

echo "Testing access to $DOMAIN..."
RESP=$(curl -sS "https://$DOMAIN/admin/api/2026-10/graphql.json" \
  -H "X-Shopify-Access-Token: $TOKEN" -H "Content-Type: application/json" \
  -d '{"query":"{ shop { name } currentAppInstallation { accessScopes { handle } } }"}')
python3 - "$RESP" <<'PY'
import json, sys
try:
    r = json.loads(sys.argv[1])
except Exception:
    sys.exit("Shopify sent back something unexpected: " + sys.argv[1][:200])
if not isinstance(r.get("data"), dict) or not r["data"].get("shop"):
    sys.exit(f"Shopify rejected the credentials: {r.get('errors')}")
scopes = {s["handle"] for s in r["data"]["currentAppInstallation"]["accessScopes"]}
print(f"  Connected to: {r['data']['shop']['name']}")
missing = [s for s in ["read_customers", "read_orders", "read_products"] if s not in scopes]
if missing:
    sys.exit(f"  The Shopify app is missing these permissions: {', '.join(missing)}")
if "read_all_orders" in scopes:
    print("  Permissions look good, including full order history.")
else:
    print("  WARNING: no read_all_orders permission, so only the last 60 days of orders are visible.")
PY

save_secret() {
  gcloud secrets describe "$1" >/dev/null 2>&1 || \
    gcloud secrets create "$1" --replication-policy=automatic --quiet >/dev/null
  printf '%s' "$2" | gcloud secrets versions add "$1" --data-file=- --quiet >/dev/null
  echo "  Saved secret: $1"
}
if [[ "$AUTH" == "token" ]]; then
  save_secret "$NAME-shopify-token" "$TOKEN"
else
  save_secret "$NAME-shopify-client-id" "$CID"
  save_secret "$NAME-shopify-client-secret" "$CSECRET"
fi

touch cloud/clients.txt
grep -v "^$NAME " cloud/clients.txt > cloud/clients.tmp || true
mv cloud/clients.tmp cloud/clients.txt
echo "$NAME $DOMAIN $DATASET $AUTH" >> cloud/clients.txt
echo
echo "Added $NAME. Add another client the same way, or run:  bash cloud/deploy.sh"
