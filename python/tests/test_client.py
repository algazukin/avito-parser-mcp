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
        http = connection.return_value
        http.getresponse.side_effect = [
            Response({"id": 1, "result": {"protocolVersion": "2025-06-18"}}, stream=True),
            Response(None, 202),
            Response({"id": 2, "result": {"tools": [{"name": "guest_search"}]}}),
            Response({"id": 3, "result": {"structuredContent": {"offers": [], "remainingSearches": 2}}}),
        ]

        # // Act
        result = FindAhead("unused").guest_search("SSD", request_id=request_id, max_price=20000)

        # // Assert
        self.assertEqual(2, result["remainingSearches"])
        self.assertEqual(4, http.request.call_count)
        for call in http.request.call_args_list:
            self.assertNotIn("Authorization", call.args[3])
        self.assertEqual({"query": "SSD", "requestId": str(request_id), "maxPrice": 20000},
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
