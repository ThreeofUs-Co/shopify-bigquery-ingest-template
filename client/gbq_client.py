import os
from dotenv import load_dotenv
from google.cloud import bigquery

load_dotenv()

# Locally: uses the key file in GOOGLE_APPLICATION_CREDENTIALS (set in .env).
# In Google Cloud: uses the service account attached to the job — no key file needed.
_project = os.getenv("GCP_PROJECT")
gbq_client = bigquery.Client(project=_project) if _project else bigquery.Client()
