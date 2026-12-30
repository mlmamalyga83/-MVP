import json
import math
import os
import sys
from unittest.mock import patch, MagicMock, call

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from agent_app.tools.budget_tool import calculate_budget


class TestCalculateBudget:
    def test_normal_case(self):
        result = calculate_budget(3, 5000, 1500, 8000)
        assert result["status"] == "success"
        assert result["total"] == 22500
        assert result["details"]["hotel"] == 10000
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
        assert "отрицательным" in result["error"]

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

    def test_bool_days(self):
        result = calculate_budget(True, 5000, 1500, 8000)
        assert result["status"] == "error"

    def test_bool_expenses(self):
        result = calculate_budget(3, True, 1500, 8000)
        assert result["status"] == "error"

    def test_nan_value(self):
        result = calculate_budget(3, float("nan"), 1500, 8000)
        assert result["status"] == "error"

    def test_inf_value(self):
        result = calculate_budget(3, float("inf"), 1500, 8000)
        assert result["status"] == "error"

    def test_float_input_values(self):
        result = calculate_budget(3, 5000.5, 1500.2, 8000.7)
        assert result["status"] == "success"
        expected_hotel = (3 - 1) * 5000.5
        expected_food = 3 * 1500.2
        expected_total = expected_hotel + expected_food + 8000.7
        assert abs(result["total"] - expected_total) < 0.01


import pytest


class TestExchangeTool:
    @patch("agent_app.tools.exchange_tool.requests.get")
    def test_success(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "result": "success",
            "rates": {"RUB": 82.06},
            "time_last_update_utc": "Wed, 30 Dec 2026 00:00:00 +0000",
        }
        mock_get.return_value = mock_resp

        from agent_app.tools.exchange_tool import get_exchange_rate

        result = get_exchange_rate("USD", "RUB")
        assert result["status"] == "success"
        assert result["rate"] == 82.06
        assert result["date"] is not None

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

    @patch("agent_app.tools.exchange_tool.requests.get")
    def test_unsupported_currency(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"result": "success", "rates": {"EUR": 0.85}}
        mock_get.return_value = mock_resp

        from agent_app.tools.exchange_tool import get_exchange_rate

        result = get_exchange_rate("USD", "XYZ")
        assert result["status"] == "error"

    @patch("agent_app.tools.exchange_tool.requests.get")
    def test_rate_nan(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "result": "success",
            "rates": {"RUB": float("nan")},
        }
        mock_get.return_value = mock_resp

        from agent_app.tools.exchange_tool import get_exchange_rate

        result = get_exchange_rate("USD", "RUB")
        assert result["status"] == "error"