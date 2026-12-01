#!/usr/bin/env bash
# Builds the app, deploys it as a Cloud Run Job and schedules it daily.
# Safe to re-run any time (e.g. after adding a client or changing code).
set -euo pipefail

PROJECT_ID="${PROJECT_ID:-your-gcp-project}"   # change here (or set PROJECT_ID) to deploy elsewhere
REGION="europe-west2"            # London - same region as the BigQuery warehouse
JOB="shopify-to-bq"
SA_NAME="shopify-ingest"     # dedicated, least-privilege service account the job runs as
SCHEDULE="15 5 * * *"            # 05:15 every day
TIMEZONE="Europe/London"

cd "$(dirname "$0")/.."
SA="${SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"
step() { echo; echo "==> $*"; }
# Retry a command a few times. gcloud's shared sign-in sometimes hits a
# per-minute rate limit (RATE_LIMIT_EXCEEDED) on project-level calls.
retry() { local n; for n in 1 2 3 4 5; do "$@" && return 0; echo "  (busy, retrying in 20s...)" >&2; sleep 20; done; return 1; }

export CLOUDSDK_CORE_PROJECT="$PROJECT_ID"   # applies to this script only; your gcloud default is untouched

# --- Read the client list ---
ENV_VARS="VERSION=2026-10,BQ_LOCATION=$REGION"
SECRETS=""
DATASETS=""
SECRET_NAMES=""
ARGS="run_all.py"
NAMES=""
while read -r name domain dataset auth || [[ -n "${name:-}" ]]; do
  [[ -z "${name:-}" || "$name" == \#* ]] && continue
  P=$(echo "$name" | tr '[:lower:]' '[:upper:]')
  ENV_VARS+=",${P}_SHOPIFY_DOMAIN=$domain,${P}_BQ_DATASET=$dataset"
  DATASETS+=" $dataset"
  if [[ "$auth" == "token" ]]; then
    SECRETS+="${P}_SHOPIFY_TOKEN=${name}-shopify-token:latest,"
    SECRET_NAMES+=" ${name}-shopify-token"
  else
    SECRETS+="${P}_SHOPIFY_CLIENT_ID=${name}-shopify-client-id:latest,${P}_SHOPIFY_CLIENT_SECRET=${name}-shopify-client-secret:latest,"
    SECRET_NAMES+=" ${name}-shopify-client-id ${name}-shopify-client-secret"
  fi
  ARGS+=",$name"; NAMES+=" $name"
done < cloud/clients.txt
SECRETS=${SECRETS%,}
[[ -n "$NAMES" ]] || { echo "No clients yet. Run: bash cloud/add_client.sh"; exit 1; }
echo "Clients in this deploy:$NAMES"

step "Turning on the Google Cloud services we need (first time takes a minute or two)"
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com \
  secretmanager.googleapis.com cloudscheduler.googleapis.com bigquery.googleapis.com --quiet

step "Setting up permissions (least privilege)"
# The job's service account can ONLY: run BigQuery jobs, write to each client's own
# dataset, and read each client's own Shopify secret. Nothing project-wide beyond jobUser.
gcloud iam service-accounts describe "$SA" >/dev/null 2>&1 || \
  gcloud iam service-accounts create "$SA_NAME" --display-name="Shopify ingest (shopify-to-bq)" \
    --description="Runs the shopify-to-bq Cloud Run job. Writes client _bronze datasets only." --quiet
retry gcloud projects add-iam-policy-binding "$PROJECT_ID" --member="serviceAccount:$SA" \
  --role=roles/bigquery.jobUser --condition=None --quiet >/dev/null
for ds in $DATASETS; do
  # The service account can't create datasets, so create any missing one here (London region).
  bq --project_id="$PROJECT_ID" show "$ds" >/dev/null 2>&1 || \
    bq --project_id="$PROJECT_ID" --location="$REGION" mk --dataset "$PROJECT_ID:$ds" >/dev/null
  TMP=$(mktemp)
  bq --project_id="$PROJECT_ID" show --format=prettyjson "$ds" > "$TMP"
  python3 - "$TMP" "$SA" <<'PY'
import json, sys
path, sa = sys.argv[1:]
d = json.load(open(path))
if not any(a.get("userByEmail") == sa for a in d["access"]):
    d["access"].append({"role": "WRITER", "userByEmail": sa})
json.dump({"access": d["access"]}, open(path, "w"))
PY
  bq --project_id="$PROJECT_ID" update --source "$TMP" "$ds" >/dev/null && echo "  $ds: write access"
  rm -f "$TMP"
done
for s in $SECRET_NAMES; do
  gcloud secrets add-iam-policy-binding "$s" --member="serviceAccount:$SA" \
    --role=roles/secretmanager.secretAccessor --quiet >/dev/null && echo "  $s: read access"
done
# Lets Cloud Build turn the code into a container (the build runs as the default compute account)
PROJECT_NUMBER=$(retry gcloud projects describe "$PROJECT_ID" --format='value(projectNumber)')
retry gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:${PROJECT_NUMBER}-compute@developer.gserviceaccount.com" \
  --role=roles/run.builder --condition=None --quiet >/dev/null 2>&1 || true

step "Building and deploying the job (about 3-5 minutes)"
gcloud run jobs deploy "$JOB" \
  --source . \
  --region "$REGION" \
  --service-account "$SA" \
  --memory 4Gi --cpu 2 \
  --task-timeout 6h \
  --max-retries 0 \
  --command python --args "$ARGS" \
  --set-env-vars "$ENV_VARS" \
  --set-secrets "$SECRETS" \
  --quiet

step "Scheduling it daily at 05:15 London time"
gcloud run jobs add-iam-policy-binding "$JOB" --region "$REGION" \
  --member="serviceAccount:$SA" --role=roles/run.invoker --quiet >/dev/null
URI="https://run.googleapis.com/v2/projects/$PROJECT_ID/locations/$REGION/jobs/$JOB:run"
if gcloud scheduler jobs describe "$JOB-daily" --location "$REGION" >/dev/null 2>&1; then VERB=update; else VERB=create; fi
gcloud scheduler jobs "$VERB" http "$JOB-daily" --location "$REGION" \
  --schedule "$SCHEDULE" --time-zone "$TIMEZONE" \
  --uri "$URI" --http-method POST \
  --oauth-service-account-email "$SA" --quiet >/dev/null

echo
echo "All set. The job runs every day at 05:15 for:$NAMES"
read -rp "Run it once now to test? (y/n): " RUN_NOW
if [[ "$RUN_NOW" == "y" ]]; then
  step "Running now - this waits until it finishes (a few minutes per store)"
  gcloud run jobs execute "$JOB" --region "$REGION" --wait && echo "Success - check BigQuery." || \
    echo "It failed. Open Cloud Run > Jobs > $JOB > Logs to see why."
fi
