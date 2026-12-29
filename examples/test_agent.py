import json
import unittest
from io import BytesIO, StringIO
from unittest.mock import patch

from agent import preview


def response(payload, status=200):
    stream = BytesIO(json.dumps(payload).encode())
    stream.status = status
    return stream


class AgentPreviewTests(unittest.TestCase):
    link = "https://findahead.ru/ru/agent/#fa_agent_" + "x" * 40
    budget = {"remainingRequests": 10, "expiresAt": "2030-01-01T00:00:00Z",
              "hasUncertainSpend": False, "limits": {"allowSearch": True}}

    @patch("agent.HTTPSConnection")
    def test_only_checks_budget_and_quotes(self, connect):
        # // Arrange
        http = connect.return_value
        http.getresponse.side_effect = [
            response(self.budget), response({"maxRequests": 1, "remainingAfter": 9}),
        ]

        # // Act
        with patch("sys.stdout", new_callable=StringIO) as output:
            preview(self.link)

        # // Assert
        connect.assert_called_once_with("findahead.ru", timeout=30)
        calls = http.request.call_args_list
        self.assertEqual([("GET", "/api/agent/budget"), ("POST", "/api/agent/quote")],
                         [call.args[:2] for call in calls])
        for call in calls:
            self.assertEqual("Bearer " + self.link.split("#")[1], call.args[3]["Authorization"])
            self.assertNotIn("fa_agent_", str(call.args[:3]))
        self.assertEqual("Search", json.loads(calls[1].args[2])["operation"])
        self.assertNotIn("fa_agent_", output.getvalue())
        self.assertIn("Minimum left: 9", output.getvalue())
        http.close.assert_called_once()

    @patch("agent.HTTPSConnection")
    def test_stops_on_uncertainty_exhaustion_or_denied_search(self, connect):
        # // Arrange
        http = connect.return_value
        for changes in ({"hasUncertainSpend": True}, {"remainingRequests": 0}, {"limits": {"allowSearch": False}}):
            http.reset_mock()
            http.getresponse.return_value = response({**self.budget, **changes})

            # // Act
            with patch("sys.stdout", new_callable=StringIO):
                preview(self.link)

            # // Assert
            http.request.assert_called_once()
            self.assertEqual("GET", http.request.call_args.args[0])

    @patch("agent.HTTPSConnection")
    def test_rejects_other_origins_and_refuses_redirects(self, connect):
        # // Arrange
        foreign = self.link.replace("findahead.ru", "findahead.ru.example.org")
        http = connect.return_value
        http.getresponse.return_value = response({}, 302)

        # // Act
        with self.assertRaises(ValueError) as invalid:
            preview(foreign)
        with self.assertRaises(RuntimeError) as redirect:
            preview(self.link)

        # // Assert
        self.assertNotIn("fa_agent_", str(invalid.exception))
        self.assertNotIn("fa_agent_", str(redirect.exception))
        connect.assert_called_once_with("findahead.ru", timeout=30)
        http.request.assert_called_once()
