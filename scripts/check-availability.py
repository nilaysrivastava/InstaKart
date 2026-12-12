"""Read-only production checks. Uses only the public, RLS-restricted API key."""
import json
import sys
import time
from urllib.request import Request, urlopen

SUPABASE_URL = "https://rapspqgzwtyfiabsyker.supabase.co"
# Publishable keys identify the app; database RLS still restricts access.
PUBLISHABLE_KEY = "sb_publishable_jO29VKTdP9yt6deWdvUtIg_U5lBioTS"
SITE_URL = "https://instakart-nilay.onrender.com"


def check(name, url, validate, headers=None, timeout=30):
    for attempt in range(3):
        try:
            request = Request(url, headers=headers or {})
            with urlopen(request, timeout=timeout) as response:
                data = json.load(response)
            if not validate(data):
                raise ValueError("Unexpected or empty response")
            print(f"PASS: {name}", flush=True)
            return True
        except Exception as error:
            print(f"Attempt {attempt + 1}/3: {name}: {error}", flush=True)
            if attempt < 2:
                time.sleep(10 * (attempt + 1))
    return False


def main():
    # Direct database access matters: /health alone does not exercise Postgres,
    # and the storefront API may serve cached inventory.
    database = check(
        "Supabase public catalog database read",
        SUPABASE_URL + "/rest/v1/commerce_entities?select=id&entity_type=eq.PRODUCT&limit=1",
        lambda data: isinstance(data, list) and len(data) == 1 and bool(data[0].get("id")),
        {"apikey": PUBLISHABLE_KEY},
    )
    storefront = check(
        "Live storefront catalog",
        SITE_URL + "/api/now/products",
        lambda data: data.get("success") is True and bool(data.get("products")),
        timeout=90,  # Render Free may need to cold-start.
    )
    return 0 if database and storefront else 1


if __name__ == "__main__":
    sys.exit(main())
