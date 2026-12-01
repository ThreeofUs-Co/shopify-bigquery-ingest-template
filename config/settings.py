import os
from dotenv import load_dotenv

# Locally, values come from .env. In Google Cloud they are set on the job itself.
# Never override variables that are already set (e.g. ACTIVE_CLIENT from --client).
load_dotenv()


def _env(name, default=None):
    """Read a setting with leading/trailing whitespace (spaces, line breaks) removed.

    Secrets pasted into Secret Manager often pick up a trailing line break, which
    breaks the Shopify request header ("Invalid header value"). Empty -> None.
    """
    value = os.getenv(name)
    if value is None:
        return default
    value = value.strip()
    return value or default


VERSION = _env("VERSION", "2026-10")
BQ_LOCATION = _env("BQ_LOCATION", "europe-west2")

ACTIVE_CLIENT = _env("ACTIVE_CLIENT")
if not ACTIVE_CLIENT:
    raise ValueError("Missing environment variable: ACTIVE_CLIENT")

_prefix = ACTIVE_CLIENT.upper()
SHOPIFY_DOMAIN = _env(f"{_prefix}_SHOPIFY_DOMAIN")
BQ_DATASET = _env(f"{_prefix}_BQ_DATASET")

# Either a long-lived Admin API token (shpat_...) ...
SHOPIFY_TOKEN = _env(f"{_prefix}_SHOPIFY_TOKEN")
# ... or a Dev Dashboard app's client ID + secret (a fresh 24h token is fetched each run)
SHOPIFY_CLIENT_ID = _env(f"{_prefix}_SHOPIFY_CLIENT_ID")
SHOPIFY_CLIENT_SECRET = _env(f"{_prefix}_SHOPIFY_CLIENT_SECRET")

_has_auth = SHOPIFY_TOKEN or (SHOPIFY_CLIENT_ID and SHOPIFY_CLIENT_SECRET)
if not (SHOPIFY_DOMAIN and BQ_DATASET and _has_auth):
    raise ValueError(
        f"Missing config for client '{ACTIVE_CLIENT}'. Need {_prefix}_SHOPIFY_DOMAIN, "
        f"{_prefix}_BQ_DATASET and either {_prefix}_SHOPIFY_TOKEN or "
        f"{_prefix}_SHOPIFY_CLIENT_ID + {_prefix}_SHOPIFY_CLIENT_SECRET"
    )
