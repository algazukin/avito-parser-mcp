"""Check temporary FindAhead access. Add --quote to estimate an ESP32 search without running it."""

import json
import re
import sys
import warnings
from getpass import GetPassWarning, getpass
from http.client import HTTPSConnection


def preview(link, *, quote_search=False):
    match = re.fullmatch(r"https://findahead\.ru/(?:ru|en)/agent/?#(fa_agent_[A-Za-z0-9_-]{32,247})", link)
    if not match:
        raise ValueError("Paste only the complete FindAhead link, including # and the fa_agent_ prefix.")

    # Use a fixed HTTPS origin. Do not follow redirects or send the URL fragment in the path.
    headers = {"Authorization": f"Bearer {match[1]}", "Accept": "application/json"}
    connection = HTTPSConnection("findahead.ru", timeout=30)

    def request(path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        connection.request("POST" if data else "GET", path, data, headers)
        response = connection.getresponse()
        if response.status == 401:
            raise RuntimeError("HTTP 401. Check the fa_agent_ prefix and whether the link expired or was revoked.")
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status}. Check the link, permissions and remaining budget.")
        return json.load(response)

    try:
        budget = request("/api/agent/budget")
        limits = budget["limits"]
        print("Expires:", budget["expiresAt"])
        print("Requests available:", budget["remainingRequests"], "of", limits["totalRequests"],
              "Spent:", budget["spentRequests"], "Reserved:", budget["reservedRequests"])
        print("Search:", limits["allowSearch"], "Next page:", limits["allowNextPage"],
              "Past research:", limits["allowHistory"], "Monitor drafts:", limits["allowMonitorDrafts"])
        print("Descriptions left:", budget["remainingDetails"], "Sellers left:", budget["remainingSellers"],
              "Reviews left:", budget["remainingReviews"])

        if budget["hasUncertainSpend"]:
            print("Spending is uncertain. Check the previous operation with the link owner.")
            return
        if not quote_search:
            return
        if not limits["allowSearch"] or budget["remainingRequests"] <= 0:
            print("Search is disabled or no requests remain.")
            return

        headers["Content-Type"] = "application/json"
        quote = request("/api/agent/quote", {
            "operation": "Search", "query": "ESP32 USB Type-C", "maxItems": 50,
        })
        print("Maximum cost:", quote["maxRequests"], "Minimum left:", quote["remainingAfter"])
    finally:
        connection.close()


if __name__ == "__main__":
    # Never echo unexpected arguments, which could contain a private link.
    if sys.argv[1:] not in ([], ["--quote"]):
        raise SystemExit("Usage: python examples/agent.py [--quote]. Paste the link only at the hidden prompt.")

    # Refuse the fallback that would echo the link in an unprotected terminal.
    warnings.simplefilter("error", GetPassWarning)
    try:
        preview(getpass("Private AI access link (hidden): "), quote_search="--quote" in sys.argv[1:])
    except GetPassWarning:
        raise SystemExit("Use an interactive terminal with hidden input.") from None
    except EOFError:
        raise SystemExit("No access link supplied.") from None
    except (ValueError, RuntimeError, OSError) as error:
        raise SystemExit(str(error)) from None
