"""Generic Agmarknet HTTP transport; provider mapping remains pending."""

import os
import requests


class AgmarknetError(Exception):
    """Agmarknet configuration or request error."""


def fetch_market_prices(params=None, session=None):
    url = os.environ.get("AGMARKNET_API_URL", "").strip()
    if not url:
        raise AgmarknetError("AGMARKNET_API_URL must be configured.")

    try:
        timeout = float(os.environ.get("AGMARKNET_TIMEOUT", "30"))
    except ValueError as error:
        raise AgmarknetError("AGMARKNET_TIMEOUT must be numeric.") from error

    if timeout <= 0:
        raise AgmarknetError("AGMARKNET_TIMEOUT must be positive.")

    client = session if session is not None else requests
    headers = {}
    api_key = os.environ.get("AGMARKNET_API_KEY", "").strip()
    if api_key:
        headers["Authorization"] = "Bearer " + api_key

    try:
        response = client.get(
            url, params=dict(params or {}), headers=headers, timeout=timeout
        )
        response.raise_for_status()
        payload = response.json()
    except requests.RequestException as error:
        raise AgmarknetError("Agmarknet API request failed.") from error
    except ValueError as error:
        raise AgmarknetError("Agmarknet API returned invalid JSON.") from error

    if not isinstance(payload, (dict, list)):
        raise AgmarknetError("Agmarknet response must be a JSON object or list.")

    return {"source": "Agmarknet", "raw_response": payload}
