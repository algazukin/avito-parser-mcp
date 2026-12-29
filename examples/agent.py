"""Check a temporary FindAhead allowance and quote one search. Never execute it."""

import json
import re
import warnings
from getpass import GetPassWarning, getpass
from http.client import HTTPSConnection


def preview(link):
    match = re.fullmatch(r"https://findahead\.ru/(?:ru|en)/agent/?#(fa_agent_[A-Za-z0-9_-]{32,247})", link)
    if not match:
        raise ValueError("Use the complete temporary AI access link from FindAhead.")

    # Use a fixed HTTPS origin. Do not follow redirects or send the URL fragment in the path.
    headers = {"Authorization": f"Bearer {match[1]}", "Accept": "application/json"}
    connection = HTTPSConnection("findahead.ru", timeout=30)

    def request(path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        connection.request("POST" if data else "GET", path, data, headers)
        response = connection.getresponse()
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status}. Check the link, permissions and remaining budget.")
        return json.load(response)

    try:
        budget = request("/api/agent/budget")
        print("Requests available:", budget["remainingRequests"], "Expires:", budget["expiresAt"])
        if budget["hasUncertainSpend"] or not budget["limits"]["allowSearch"] or budget["remainingRequests"] <= 0:
            print("Check the spending status and search permission with the link owner.")
            return

        headers["Content-Type"] = "application/json"
        quote = request("/api/agent/quote", {
            "operation": "Search", "query": "ESP32 USB Type-C", "maxItems": 50,
        })
        print("Maximum cost:", quote["maxRequests"], "Minimum left:", quote["remainingAfter"])
    finally:
        connection.close()


if __name__ == "__main__":
    # Refuse the fallback that would echo the link in an unprotected terminal.
    warnings.simplefilter("error", GetPassWarning)
    try:
        preview(getpass("Private AI access link (hidden): "))
    except GetPassWarning:
        raise SystemExit("Use an interactive terminal with hidden input.") from None
    except (ValueError, RuntimeError, OSError) as error:
        raise SystemExit(str(error)) from None
