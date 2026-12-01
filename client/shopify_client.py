import json
import urllib.parse
import urllib.request

import shopify
from config.settings import (SHOPIFY_DOMAIN, SHOPIFY_TOKEN, SHOPIFY_CLIENT_ID,
                             SHOPIFY_CLIENT_SECRET, VERSION)


def _get_access_token() -> str:
    """Use the static token if there is one, otherwise swap client ID + secret for a 24h token."""
    if SHOPIFY_TOKEN:
        return SHOPIFY_TOKEN
    body = urllib.parse.urlencode({
        "grant_type": "client_credentials",
        "client_id": SHOPIFY_CLIENT_ID,
        "client_secret": SHOPIFY_CLIENT_SECRET,
    }).encode()
    req = urllib.request.Request(
        f"https://{SHOPIFY_DOMAIN}/admin/oauth/access_token", data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())["access_token"]


def get_shopify_client():
    """Initialise and return a Shopify GraphQL client."""
    session = shopify.Session(shop_url=SHOPIFY_DOMAIN, version=VERSION, token=_get_access_token())
    shopify.ShopifyResource.activate_session(session)
    return shopify.GraphQL()
