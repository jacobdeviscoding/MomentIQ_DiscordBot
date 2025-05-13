import hashlib
import hmac
from urllib.parse import parse_qs, urlparse

def generate_signature(url, body, app_secret):
    """
    Generate a signature for TikTok Shop API requests.

    Args:
        url: The full API URL (including query parameters).
        body: The request body as a string (for POST requests).
        app_secret: The TikTok Shop secret key.

    Returns:
        str: The generated signature.
    """
    parsed_url = urlparse(url)
    query_params = parse_qs(parsed_url.query)

    query_params = {
        key: value[0]
        for key, value in query_params.items()
        if key not in ["sign", "access_token"]
    }

    sorted_keys = sorted(query_params.keys())

    parameter_str = parsed_url.path
    for key in sorted_keys:
        parameter_str += key + query_params[key]

    if body:
        # body_str = json.dumps(body, separators=(',', ':'))
        parameter_str += body

    signature_string = f"{app_secret}{parameter_str}{app_secret}"
    hmac_obj = hmac.new(
        app_secret.encode("utf-8"), signature_string.encode("utf-8"), hashlib.sha256
    )

    return hmac_obj.hexdigest()
