import json
import os
import sys
import pytest
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from agent_app.tools.budget_tool import calculate_budget


class TestCalculateBudget:
    def test_normal_case(self):
        result = calculate_budget(3, 5000, 1500, 8000)
        assert result["status"] == "success"
        assert result["total"] == 27500
        assert result["details"]["hotel"] == 15000
        assert result["details"]["food"] == 4500
        assert result["details"]["transport"] == 8000

    def test_negative_days(self):
        result = calculate_budget(-3, 5000, 1500, 8000)
        assert result["status"] == "error"
        assert "положительным" in result["error"]

    def test_zero_days(self):
        result = calculate_budget(0, 5000, 1500, 8000)
        assert result["status"] == "error"

    def test_negative_expenses(self):
        result = calculate_budget(3, -100, 1500, 8000)
        assert result["status"] == "error"
        assert "отрицательными" in result["error"]

    def test_zero_expenses(self):
        result = calculate_budget(5, 0, 0, 0)
        assert result["status"] == "success"
        assert result["total"] == 0

    def test_days_exceeds_limit(self):
        result = calculate_budget(400, 1000, 500, 2000)
        assert result["status"] == "error"
        assert "365" in result["error"]

    def test_empty_input(self):
        with pytest.raises(TypeError):
            calculate_budget()

    def test_float_days(self):
        result = calculate_budget(3.5, 5000, 1500, 8000)
        assert result["status"] == "error"


class TestExchangeTool:
    @patch("agent_app.tools.exchange_tool.requests.get")
    def test_success(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"rates": {"RUB": 92.5}}
        mock_get.return_value = mock_resp

        sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
        from agent_app.tools.exchange_tool import get_exchange_rate

        result = get_exchange_rate("USD", "RUB")
        assert result["status"] == "success"
        assert result["rate"] == 92.5

    @patch("agent_app.tools.exchange_tool.requests.get")
    def test_api_error(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.status_code = 500
        mock_get.return_value = mock_resp

        from agent_app.tools.exchange_tool import get_exchange_rate

        result = get_exchange_rate("USD", "RUB")
        assert result["status"] == "error"

    @patch("agent_app.tools.exchange_tool.requests.get")
    def test_timeout(self, mock_get):
        import requests
        mock_get.side_effect = requests.exceptions.Timeout

        from agent_app.tools.exchange_tool import get_exchange_rate

        result = get_exchange_rate("USD", "RUB")
        assert result["status"] == "error"
        assert "вовремя" in result["error"]

    def test_same_currency(self):
        from agent_app.tools.exchange_tool import get_exchange_rate

        result = get_exchange_rate("RUB", "RUB")
        assert result["status"] == "success"
        assert result["rate"] == 1.0