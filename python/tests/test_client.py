import json
import unittest
from email.message import Message
from unittest.mock import patch
from uuid import uuid4

from findahead import FindAhead, FindAheadError


class Response:
    def __init__(self, value, status=200, stream=False):
        self.headers = Message()
        self.headers["Content-Type"] = "text/event-stream" if stream else "application/json"
        data = json.dumps(value) if value is not None else ""
        self.data = (f"event: message\r\ndata: {data}\r\n\r\n" if stream else data).encode()
        self.status = status

    def read(self):
        return self.data


class ClientTests(unittest.TestCase):
    @patch("findahead.HTTPSConnection")
    def test_guest_call_sends_no_token_and_preserves_uuid(self, connection):
        # // Arrange
        request_id = uuid4()
        action = {"continueLabel": "Compare listings", "continueUrl": "https://findahead.ru/en/#search?view=compare&preview=example"}
        http = connection.return_value
        http.getresponse.side_effect = [
            Response({"id": 1, "result": {"protocolVersion": "2025-06-18"}}, stream=True),
            Response(None, 202),
            Response({"id": 2, "result": {"tools": [{"name": "guest_search"}]}}),
            Response({"id": 3, "result": {"structuredContent": {"offers": [], "remainingSearches": 2, **action}}}),
        ]

        # // Act
        result = FindAhead("unused").guest_search("SSD", request_id=request_id, max_price=20000, view="compare")

        # // Assert
        self.assertEqual(2, result["remainingSearches"])
        self.assertEqual(action["continueUrl"], result["continueUrl"])
        self.assertEqual(action["continueLabel"], result["continueLabel"])
        self.assertEqual(4, http.request.call_count)
        for call in http.request.call_args_list:
            self.assertNotIn("Authorization", call.args[3])
        self.assertEqual({"query": "SSD", "requestId": str(request_id), "maxPrice": 20000, "view": "compare"},
                         json.loads(http.request.call_args.args[2])["params"]["arguments"])

    @patch("findahead.HTTPSConnection")
    def test_workspace_reads(self, connection):
        # // Arrange
        http = connection.return_value
        http.getresponse.return_value = Response({"items": []})
        api = FindAhead("test")

        # // Act
        api.offers(search="a & b")
        api.price_history("00123")
        api.price_drops()

        # // Assert
        first, second, third = http.request.call_args_list
        self.assertIn("search=a+%26+b", first.args[1])
        self.assertEqual("Bearer test", first.args[3]["Authorization"])
        self.assertEqual("/api/offers/avito-ru/00123/history", second.args[1])
        self.assertIn("type=PriceDecreased", third.args[1])

    @patch("findahead.HTTPSConnection")
    def test_quote_does_not_start_and_retry_is_never_automatic(self, connection):
        # // Arrange
        api = FindAhead("test")
        http = connection.return_value
        caps = dict(maxRequests=1, maxCredits=0, usesRequestBalance=False, maxUsd=0)
        http.getresponse.side_effect = [Response(dict(**caps, includedRequests=1)), Response({"code": "Denied"}, 403)]
        search = {"query": "bike", "maxItems": 50}
        key = uuid4()

        # // Act
        estimate = api.quote(search)
        with self.assertRaises(FindAheadError) as error:
            api.start_search(search, request_id=key, limit=estimate)

        # // Assert
        self.assertEqual("Denied", error.exception.code)
        quote, start = http.request.call_args_list
        self.assertEqual("/api/collections/quote", quote.args[1])
        self.assertEqual(dict(**search, requestId=str(key), limit=caps), json.loads(start.args[2]))

    @patch("findahead.HTTPSConnection")
    def test_group_requires_a_quote_for_every_search_and_preserves_legacy_phrases(self, connection):
        # // Arrange
        api = FindAhead("test")
        http = connection.return_value
        old = {"maxRequests": 2, "maxCredits": 0, "usesRequestBalance": True}
        full = dict(old, maxRequests=3, requestsPerSearch=[1, 2])
        http.getresponse.side_effect = [Response(old), Response(old), Response(full), Response({"id": "run"})]
        shared = {"query": "HDD", "filters": {"additionalQueries": ["Exos"]}}
        group = {"query": "HDD", "filters": {"additionalSearches": [{"query": "Exos", "maxItems": 100}]}}
        key = uuid4()

        # // Act
        legacy = api.quote(shared)
        with self.assertRaises(FindAheadError) as error:
            api.quote(group)
        with self.assertRaises(FindAheadError):
            api.start_search(group, request_id=key, limit=old)
        result = api.start_search(group, request_id=key, limit=api.quote(group))

        # // Assert
        self.assertEqual(old, legacy)
        self.assertEqual("IncompleteSearchQuote", error.exception.code)
        self.assertEqual({"id": "run"}, result)
        self.assertEqual(4, http.request.call_count)
        self.assertEqual(dict(**group, requestId=str(key), limit=dict(old, maxRequests=3)),
                         json.loads(http.request.call_args.args[2]))

    @patch("findahead.HTTPSConnection")
    def test_invalid_view_stops_before_search(self, connection):
        # // Arrange
        client = FindAhead()

        # // Act
        with self.assertRaises(ValueError):
            client.guest_search("SSD", request_id=uuid4(), view="unknown")

        # // Assert
        connection.assert_not_called()

    @patch("findahead.HTTPSConnection")
    def test_allowance_and_recovery_use_only_guest_read_tools(self, connection):
        # // Arrange
        client = FindAhead("unused")
        request_id = uuid4()
        http = connection.return_value
        handshake = [
            Response({"id": 1, "result": {"protocolVersion": "2025-06-18"}}),
            Response(None, 202),
            Response({"id": 2, "result": {"tools": [{"name": "get_guest_allowance"}, {"name": "get_guest_result"}]}}),
        ]
        http.getresponse.side_effect = [
            *handshake, Response({"id": 3, "result": {"structuredContent": {"remainingSearches": 0}}}),
            *handshake, Response({"id": 3, "result": {"isError": True, "structuredContent": {"code": "GuestSearchPending"}}}),
        ]

        # // Act
        budget = client.guest_allowance()
        with self.assertRaises(FindAheadError) as pending:
            client.guest_result(request_id)

        # // Assert
        self.assertEqual(0, budget["remainingSearches"])
        self.assertEqual("GuestSearchPending", pending.exception.code)
        requests = [json.loads(call.args[2]) for call in http.request.call_args_list]
        self.assertEqual([
            {"name": "get_guest_allowance", "arguments": {}},
            {"name": "get_guest_result", "arguments": {"requestId": str(request_id)}},
        ], [request["params"] for request in requests if request["method"] == "tools/call"])
        for call in http.request.call_args_list:
            self.assertNotIn("Authorization", call.args[3])

    @patch("findahead.HTTPSConnection")
    def test_guest_draft_sends_only_selected_previews_without_a_key(self, connection):
        # // Arrange
        ids = [uuid4() for _ in range(3)]
        links = [f"https://findahead.ru/ru/?utm_source=chat#search?q=ssd&guest={uuid4()}&preview={i}" for i in ids]
        tool = {"name": "prepare_monitor", "inputSchema": {"properties": {"previewIds": {"type": "array"}}}}
        draft = {"monitorUrl": "https://findahead.ru/ru/dashboard#monitors/new?guest=1&previews=example",
                 "requestsPerRun": 1, "searches": [{"search": {"query": "ssd"}}, {"search": None}]}
        http = connection.return_value
        http.getresponse.side_effect = [
            Response({"id": 1, "result": {"protocolVersion": "2025-06-18"}}),
            Response(None, 202),
            Response({"id": 2, "result": {"tools": [tool]}}),
            Response({"id": 3, "result": {"structuredContent": draft}}),
        ]

        # // Act
        result = FindAhead("unused").prepare_monitor([links[0], links[2]], interval_minutes=1440, target_max_price=0)

        # // Assert
        self.assertEqual(draft, result)
        self.assertEqual({"name": "prepare_monitor", "arguments": {
            "previewIds": [str(ids[0]), str(ids[2])], "intervalMinutes": 1440, "targetMaxPrice": 0,
        }}, json.loads(http.request.call_args.args[2])["params"])
        self.assertEqual(4, http.request.call_count)
        for call in http.request.call_args_list:
            self.assertNotIn("Authorization", call.args[3])

    @patch("findahead.HTTPSConnection")
    def test_draft_rejects_missing_ambiguous_and_foreign_links(self, connection):
        # // Arrange
        link = f"https://findahead.ru/en/#search?preview={uuid4()}"
        client = FindAhead()

        # // Act
        for selection in ([], [link, link], [link.replace("preview", "guest")], [link.replace("#", "?")],
                          [link.replace(".ru/", ".ru.example/")], [link + "&preview=" + str(uuid4())]):
            with self.subTest(selection=selection), self.assertRaises(ValueError):
                client.prepare_monitor(selection)

        # // Assert
        connection.assert_not_called()

    @patch("findahead.HTTPSConnection")
    def test_monitor_estimate_changes_and_all_are_separate_from_activation(self, connection):
        # // Arrange
        client = FindAhead("test")
        monitor, run = uuid4(), uuid4()
        settings = {"query": "HDD 12TB", "maxItems": 50, "intervalMinutes": 1440, "timeZone": "Europe/Moscow",
                    "additionalSearches": [{"query": "Exos 12TB", "maxItems": 100, "filters": {"maxPrice": 15000}}]}
        body = {"marketId": "avito-ru", "settings": settings}
        change = {"monitorRunId": str(run), "reasons": ["PriceDecreased", "TargetReached"], "priceDelta": -1600}
        http = connection.return_value
        http.getresponse.side_effect = [
            Response({"searches": [{"units": 1}, {"units": 2}], "unitsPerRun": 3}),
            Response({"items": [{"id": str(run), "processing": False}]}),
            Response({"items": [change], "sources": [], "snapshot": 42, "hasMore": True}),
            Response({"items": [], "sources": [], "snapshot": 42, "hasMore": False}),
            Response({"items": [{"matchedCollectionIds": [str(uuid4())]}]}),
        ]

        # // Act
        forecast = client.monitor_forecast(body)
        latest = client.monitor_runs(monitor, page_size=1)["items"][0]
        changes = client.monitor_changes(monitor, monitor_run_id=latest["id"])
        client.monitor_changes(monitor, monitor_run_id=run, page=2, snapshot=changes["snapshot"])
        client.offers(monitor_id=monitor)

        # // Assert
        self.assertEqual(3, forecast["unitsPerRun"])
        self.assertEqual([change], changes["items"])
        estimate, history, first, second, offers = http.request.call_args_list
        self.assertEqual(("POST", "/api/monitors/forecast"), estimate.args[:2])
        self.assertEqual(body, json.loads(estimate.args[2]))
        self.assertEqual(f"/api/monitors/{monitor}/runs?page=1&pageSize=1", history.args[1])
        self.assertIn(f"monitorId={monitor}&changesOnly=true", first.args[1])
        self.assertIn(f"page=2&pageSize=25&monitorRunId={run}&snapshot=42", second.args[1])
        self.assertIn(f"monitorId={monitor}", offers.args[1])
        self.assertNotIn("latestOnly", offers.args[1])
        for call in [history, first, second, offers]:
            self.assertEqual("GET", call.args[0])
            self.assertEqual("Bearer test", call.args[3]["Authorization"])

    @patch("findahead.HTTPSConnection")
    def test_legacy_replies_cannot_undercount_or_expand_the_monitor_scope(self, connection):
        # // Arrange
        client = FindAhead("test")
        http = connection.return_value
        http.getresponse.side_effect = [
            Response({"unitsPerRun": 1}),
            Response({"items": [{"type": "NewOffer"}], "sources": []}),
            Response({"items": [{"externalId": "123"}]}),
        ]

        # // Act
        with self.assertRaises(FindAheadError) as forecast:
            client.monitor_forecast({"settings": {"query": "HDD", "additionalSearches": [{"query": "Exos"}]}})
        with self.assertRaises(FindAheadError) as events:
            client.monitor_changes(uuid4())
        with self.assertRaises(FindAheadError) as offers:
            client.offers(monitorId=uuid4())

        # // Assert
        self.assertEqual("IncompleteMonitorForecast", forecast.exception.code)
        self.assertEqual("MonitorChangesUnavailable", events.exception.code)
        self.assertEqual("MonitorScopeUnavailable", offers.exception.code)
        self.assertEqual(3, http.request.call_count)

    @patch("findahead.HTTPSConnection")
    def test_guest_previews_stay_private_on_a_server_without_group_support(self, connection):
        # // Arrange
        preview = str(uuid4())
        legacy = {"name": "prepare_monitor", "inputSchema": {"properties": {"requestId": {"type": "string"}}}}
        http = connection.return_value
        http.getresponse.side_effect = [
            Response({"id": 1, "result": {"protocolVersion": "2025-06-18"}}),
            Response(None, 202),
            Response({"id": 2, "result": {"tools": [legacy]}}),
        ]

        # // Act
        with self.assertRaises(FindAheadError) as error:
            FindAhead().prepare_monitor(["https://findahead.ru/en/#search?preview=" + preview])

        # // Assert
        self.assertEqual("GuestGroupsUnavailable", error.exception.code)
        self.assertEqual(3, http.request.call_count)
        for call in http.request.call_args_list:
            self.assertNotIn(preview, call.args[2].decode())

    @patch("findahead.HTTPSConnection")
    def test_changes_for_a_different_check_are_rejected(self, connection):
        # // Arrange
        event = {"monitorRunId": str(uuid4()), "reasons": ["NewOffer"]}
        connection.return_value.getresponse.return_value = Response({"sources": [], "items": [event]})

        # // Act
        with self.assertRaises(FindAheadError) as error:
            FindAhead("test").monitor_changes(uuid4(), monitor_run_id=uuid4())

        # // Assert
        self.assertEqual("MonitorScopeUnavailable", error.exception.code)
