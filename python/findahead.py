"""FindAhead client for Avito. All operations are explicit, with no background retries."""

import json
from http.client import HTTPSConnection
from urllib.parse import parse_qs, quote, urlencode, urlsplit
from uuid import UUID


class FindAheadError(Exception):
    """An API or MCP failure, with the original error code and structured details."""

    def __init__(self, status, details):
        self.status = status
        self.details = details
        self.code = details.get("code", "RequestFailed")
        super().__init__(f"FindAhead HTTP {status} ({self.code})")


class FindAhead:
    """Pass a workspace key for REST. Guest MCP calls never send that key."""

    def __init__(self, token=None, *, timeout=320):
        self._token = token
        self._timeout = timeout

    def _send(self, path, body=None, *, public=False, protocol=None):
        headers = {"Accept": "application/json", "User-Agent": "findahead-python/0.1.0"}
        if not public:
            if not self._token:
                raise ValueError("A FindAhead workspace token is required")
            headers["Authorization"] = f"Bearer {self._token}"
        if path == "/mcp":
            headers["Accept"] += ", text/event-stream"
            if protocol:
                headers["MCP-Protocol-Version"] = protocol
        data = None
        if body is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(body, allow_nan=False).encode("utf-8")

        connection = HTTPSConnection("findahead.ru", timeout=self._timeout)
        try:
            connection.request("POST" if body is not None else "GET", path, data, headers)
            response = connection.getresponse()
            raw = response.read()
            if not 200 <= response.status < 300:
                try:
                    error = json.loads(raw)
                except (ValueError, UnicodeError):
                    error = {}
                raise FindAheadError(response.status, error if isinstance(error, dict) else {})
            if response.headers.get_content_type() == "text/event-stream":
                # The stateless server closes the stream after one RPC result.
                for event in raw.decode().replace("\r\n", "\n").split("\n\n"):
                    payload = "\n".join(line[5:] for line in event.splitlines() if line.startswith("data:"))
                    if payload:
                        reply = json.loads(payload)
                        if reply.get("id") == body.get("id"):
                            return reply
                raise FindAheadError(response.status, {"code": "MissingReply"})
            return json.loads(raw) if raw else None
        finally:
            connection.close()

    def _rpc(self, method, params, number, protocol=None):
        body = {"jsonrpc": "2.0", "method": method, "params": params}
        if number is not None:
            body["id"] = number
        reply = self._send("/mcp", body, public=True, protocol=protocol)
        if number is None:
            return
        if not reply or reply.get("id") != number:
            raise FindAheadError(200, {"code": "MissingReply"})
        if "error" in reply:
            raise FindAheadError(200, reply["error"])
        return reply["result"]

    def _connect_guest(self):
        hello = self._rpc("initialize", {
            "protocolVersion": "2025-06-18", "capabilities": {},
            "clientInfo": {"name": "findahead-python", "version": "0.1.0"},
        }, 1)
        protocol = hello["protocolVersion"]
        self._rpc("notifications/initialized", {}, None, protocol)
        tools = self._rpc("tools/list", {}, 2, protocol)
        return protocol, tools["tools"]

    def guest_tools(self):
        """Check availability without using a guest search."""
        return self._connect_guest()[1]

    def _guest_call(self, name, args):
        protocol, tools = self._connect_guest()
        tool = next((item for item in tools if item["name"] == name), None)
        if tool is None:
            raise FindAheadError(200, {"code": "GuestUnavailable"})
        if "previewIds" in args and "previewIds" not in tool.get("inputSchema", {}).get("properties", {}):
            raise FindAheadError(200, {"code": "GuestGroupsUnavailable"})
        result = self._rpc("tools/call", {"name": name, "arguments": args}, 3, protocol)
        payload = result.get("structuredContent") or json.loads(result["content"][0]["text"])
        if result.get("isError"):
            raise FindAheadError(200, payload)
        return payload

    def guest_allowance(self):
        """Read the remaining guest allowance without starting a search."""
        return self._guest_call("get_guest_allowance", {})

    def guest_result(self, request_id):
        """Recover one saved page on the original network without using a search."""
        return self._guest_call("get_guest_result", {"requestId": str(UUID(str(request_id)))})

    def guest_search(self, query, *, request_id, min_price=None, max_price=None, view=None):
        """Use one guest search. Keep the UUID for guest_result on a lost response."""
        args = {"query": query, "requestId": str(UUID(str(request_id)))}
        if view is not None:
            if view not in ("table", "compare", "prices", "monitor", "python"):
                raise ValueError("Choose table, compare, prices, monitor or python for view")
            args["view"] = view
        if min_price is not None:
            args["minPrice"] = min_price
        if max_price is not None:
            args["maxPrice"] = max_price
        return self._guest_call("guest_search", args)

    def prepare_monitor(self, continue_urls, *, interval_minutes=None, target_max_price=None):
        """Prepare a private draft from selected first pages. Never start a schedule."""
        previews = []
        for url in continue_urls:
            link = urlsplit(url)
            route, _, query = link.fragment.partition("?")
            ids = parse_qs(query, keep_blank_values=True).get("preview", [])
            if link.scheme != "https" or link.netloc != "findahead.ru" or route != "search" or len(ids) != 1:
                raise ValueError("Use the original FindAhead guest links with a preview")
            try:
                preview = UUID(ids[0])
            except ValueError:
                # The parser may include the private input in its error message.
                raise ValueError("Invalid FindAhead preview") from None
            if preview.version != 4:
                raise ValueError("Expected a UUIDv4 preview")
            previews.append(str(preview))
        if not previews or len(set(previews)) != len(previews):
            raise ValueError("Select distinct first pages")
        args = {"previewIds": previews}
        if interval_minutes is not None:
            args["intervalMinutes"] = interval_minutes
        if target_max_price is not None:
            args["targetMaxPrice"] = target_max_price
        return self._guest_call("prepare_monitor", args)

    def markets(self):
        return self._send("/api/markets")

    def offers(self, *, search=None, collection_id=None, monitor_id=None, page=1, page_size=10, **filters):
        """Use camelCase filter names from the API, such as excludeTitle or maxPrice."""
        params = {"page": page, "pageSize": page_size, "marketId": "avito-ru", **filters}
        if search:
            params["search"] = search
        if monitor_id is not None:
            params["monitorId"] = str(UUID(str(monitor_id)))
        path = "/api/offers"
        if collection_id is not None:
            path = f"/api/collections/{UUID(str(collection_id))}/offers"
        elif "monitorId" not in params:
            params.setdefault("latestOnly", True)
        result = self._send(path + "?" + urlencode(params))
        # Older servers can ignore monitorId and return unrelated workspace data.
        if "monitorId" in params and any(not row.get("matchedCollectionIds") for row in result["items"]):
            raise FindAheadError(200, {"code": "MonitorScopeUnavailable"})
        return result

    def price_history(self, external_id):
        """Read an Avito listing's saved price observations, oldest first."""
        if not isinstance(external_id, str) or not external_id.isascii() or not external_id.isdigit():
            raise ValueError("Use the numeric externalId as a string")
        return self._send(f"/api/offers/avito-ru/{quote(external_id)}/history")

    def quote(self, search):
        """Estimate usage for the supplied REST request body without starting a job."""
        result = self._send("/api/collections/quote", search)
        self._check_search_quote(search, result)
        return result

    @staticmethod
    def _check_search_quote(search, result):
        # Older servers may ignore unknown filters and quote just the first search.
        extra = (search.get("filters") or {}).get("additionalSearches")
        if extra and len(result.get("requestsPerSearch") or []) != 1 + len(extra):
            raise FindAheadError(200, {"code": "IncompleteSearchQuote"})

    def start_search(self, search, *, request_id, limit):
        """May spend requests. Pass the approved quote and the same search body."""
        self._check_search_quote(search, limit)
        caps = {key: limit[key] for key in ("maxRequests", "maxCredits", "usesRequestBalance")}
        if limit.get("maxUsd") is not None:
            caps["maxUsd"] = limit["maxUsd"]
        return self._send("/api/collections", {
            **search, "requestId": str(UUID(str(request_id))), "limit": caps,
        })

    def collection(self, collection_id):
        return self._send(f"/api/collections/{UUID(str(collection_id))}")

    def monitor_forecast(self, monitor):
        """Estimate all searches in the supplied REST body. This never activates a monitor."""
        result = self._send("/api/monitors/forecast", monitor)
        extra = monitor["settings"].get("additionalSearches")
        if extra and len(result.get("searches") or []) != 1 + len(extra):
            raise FindAheadError(200, {"code": "IncompleteMonitorForecast"})
        return result

    def monitor_runs(self, monitor_id, *, page=1, page_size=10):
        params = {"page": page, "pageSize": page_size}
        return self._send(f"/api/monitors/{UUID(str(monitor_id))}/runs?" + urlencode(params))

    def monitor_changes(self, monitor_id, *, monitor_run_id=None, page=1, page_size=25, snapshot=None):
        """Read one page of changes. Keep the first snapshot and filters for later pages."""
        params = {"monitorId": str(UUID(str(monitor_id))), "changesOnly": "true",
                  "page": page, "pageSize": page_size}
        if monitor_run_id is not None:
            params["monitorRunId"] = str(UUID(str(monitor_run_id)))
        if snapshot is not None:
            params["snapshot"] = snapshot
        result = self._send("/api/monitors/events?" + urlencode(params))
        if "sources" not in result or any(not row.get("reasons") for row in result["items"]):
            raise FindAheadError(200, {"code": "MonitorChangesUnavailable"})
        if monitor_run_id is not None and any(
                row.get("monitorRunId") != params["monitorRunId"] for row in result["items"]):
            raise FindAheadError(200, {"code": "MonitorScopeUnavailable"})
        return result

    def price_drops(self, *, monitor_id=None, page_size=10):
        params = {"type": "PriceDecreased", "pageSize": page_size}
        if monitor_id is not None:
            params["monitorId"] = str(UUID(str(monitor_id)))
        return self._send("/api/monitors/events?" + urlencode(params))
