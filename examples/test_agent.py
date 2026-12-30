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
    budget = {
        "remainingRequests": 10, "spentRequests": 0, "reservedRequests": 0,
        "remainingDetails": 0, "remainingSellers": 0, "remainingReviews": 0,
        "expiresAt": "2030-01-01T00:00:00Z", "hasUncertainSpend": False,
        "limits": {"totalRequests": 10, "allowSearch": True, "allowNextPage": True,
                   "allowHistory": False, "allowMonitorDrafts": True},
    }

    @patch("agent.HTTPSConnection")
    def test_default_reports_actual_limits_without_quoting(self, connect):
        # // Arrange
        http = connect.return_value
        http.getresponse.return_value = response(self.budget)
        link = self.link.replace("/ru/", "/en/")

        # // Act
        with patch("sys.stdout", new_callable=StringIO) as output:
            preview(link)

        # // Assert
        http.request.assert_called_once_with("GET", "/api/agent/budget", None, {
            "Authorization": "Bearer " + link.split("#")[1], "Accept": "application/json",
        })
        text = output.getvalue()
        self.assertIn("Requests available: 10 of 10 Spent: 0 Reserved: 0", text)
        self.assertIn("Search: True Next page: True Past research: False Monitor drafts: True", text)
        self.assertIn("Descriptions left: 0 Sellers left: 0 Reviews left: 0", text)
        self.assertNotIn("fa_agent_", text)
        http.close.assert_called_once()

    @patch("agent.HTTPSConnection")
    def test_missing_prefix_and_rejected_grants_never_fall_back_to_guest_search(self, connect):
        # // Arrange
        http = connect.return_value
        http.getresponse.return_value = response({}, 401)

        # // Act
        with self.assertRaises(ValueError) as incomplete:
            preview(self.link.replace("fa_agent_", ""))
        with self.assertRaises(RuntimeError) as denied:
            preview(self.link, quote_search=True)

        # // Assert
        self.assertIn("fa_agent_", str(incomplete.exception))
        self.assertIn("HTTP 401", str(denied.exception))
        for error in (incomplete.exception, denied.exception):
            self.assertNotIn("x" * 40, str(error))
        connect.assert_called_once()
        http.request.assert_called_once()
        self.assertEqual(("GET", "/api/agent/budget"), http.request.call_args.args[:2])
        http.close.assert_called_once()

    @patch("agent.HTTPSConnection")
    def test_only_checks_budget_and_quotes(self, connect):
        # // Arrange
        http = connect.return_value
        http.getresponse.side_effect = [
            response(self.budget), response({"maxRequests": 1, "remainingAfter": 9}),
        ]

        # // Act
        with patch("sys.stdout", new_callable=StringIO) as output:
            preview(self.link, quote_search=True)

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
        for changes in ({"hasUncertainSpend": True}, {"remainingRequests": 0}, {"limits": {**self.budget["limits"], "allowSearch": False}}):
            http.reset_mock()
            http.getresponse.return_value = response({**self.budget, **changes})

            # // Act
            with patch("sys.stdout", new_callable=StringIO):
                preview(self.link, quote_search=True)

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
            preview(self.link, quote_search=True)

        # // Assert
        self.assertNotIn("x" * 40, str(invalid.exception))
        self.assertNotIn("fa_agent_", str(redirect.exception))
        connect.assert_called_once_with("findahead.ru", timeout=30)
        http.request.assert_called_once()
