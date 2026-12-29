import json
import os
import sys
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from agent_app.agent import TravelBudgetAgent


class TestAgent:
    @patch("agent_app.agent.classify_intent")
    @patch("agent_app.agent.extract_params")
    @patch("agent_app.agent.get_exchange_rate")
    @patch("agent_app.agent._call_llm_text")
    def test_main_scenario(
        self, mock_call_llm_text, mock_get_exchange_rate, mock_extract_params, mock_classify_intent
    ):
        mock_classify_intent.return_value = "budget_calculation"
        mock_extract_params.return_value = {
            "city": "Москва",
            "days": 3,
            "hotel_per_night": 5000,
            "food_per_day": 1500,
            "transport": 8000,
            "currency": "RUB",
        }
        mock_call_llm_text.return_value = "Итоговый бюджет поездки: 27500 руб. Разбивка: ..."

        agent = TravelBudgetAgent()
        answer, calls = agent.process_request("Рассчитай бюджет поездки в Москву на 3 дня")
        assert "27500" in answer
        assert "calculate_budget" in calls
        assert len(calls) == 1

    @patch("agent_app.agent.classify_intent")
    def test_off_topic(self, mock_classify_intent):
        mock_classify_intent.return_value = "unknown"

        agent = TravelBudgetAgent()
        answer, calls = agent.process_request("Напиши стих")
        assert "только рассчитывать бюджет" in answer
        assert calls == []

    @patch("agent_app.agent.classify_intent")
    @patch("agent_app.agent.extract_params")
    def test_negative_days(self, mock_extract_params, mock_classify_intent):
        mock_classify_intent.return_value = "budget_calculation"
        mock_extract_params.return_value = {
            "city": "Москва",
            "days": -3,
            "hotel_per_night": 5000,
            "food_per_day": 1500,
            "transport": 8000,
            "currency": "RUB",
        }

        agent = TravelBudgetAgent()
        answer, calls = agent.process_request("Рассчитай бюджет на -3 дня")
        assert "положительным" in answer or "больше нуля" in answer

    @patch("agent_app.agent.classify_intent")
    @patch("agent_app.agent.extract_params")
    @patch("agent_app.agent.get_exchange_rate")
    @patch("agent_app.agent._call_llm_text")
    def test_foreign_currency(
        self, mock_call_llm_text, mock_get_exchange_rate, mock_extract_params, mock_classify_intent
    ):
        mock_classify_intent.return_value = "budget_calculation"
        mock_extract_params.return_value = {
            "city": "Стамбул",
            "days": 5,
            "hotel_per_night": 50,
            "food_per_day": 20,
            "transport": 150,
            "currency": "USD",
        }
        mock_get_exchange_rate.return_value = {"status": "success", "rate": 92.5}
        mock_call_llm_text.return_value = "Итоговый бюджет: ..."

        agent = TravelBudgetAgent()
        answer, calls = agent.process_request("Рассчитай бюджет в Стамбул в долларах")
        assert "get_exchange_rate" in calls
        assert "calculate_budget" in calls

    @patch("agent_app.agent.classify_intent")
    @patch("agent_app.agent.extract_params")
    @patch("agent_app.agent.get_exchange_rate")
    def test_exchange_api_error(
        self, mock_get_exchange_rate, mock_extract_params, mock_classify_intent
    ):
        mock_classify_intent.return_value = "budget_calculation"
        mock_extract_params.return_value = {
            "city": "Стамбул",
            "days": 5,
            "hotel_per_night": 50,
            "food_per_day": 20,
            "transport": 150,
            "currency": "USD",
        }
        mock_get_exchange_rate.return_value = {
            "status": "error",
            "error": "Сервис курсов валют не ответил вовремя",
        }

        agent = TravelBudgetAgent()
        answer, calls = agent.process_request("Рассчитай бюджет в Стамбул в долларах")
        assert "рублях" in answer
        assert "calculate_budget" not in calls

    @patch("agent_app.agent.classify_intent")
    def test_empty_input(self, mock_classify_intent):
        agent = TravelBudgetAgent()
        answer, calls = agent.process_request("")
        assert "пустым" in answer
        assert calls == []

        answer, calls = agent.process_request("   ")
        assert "пустым" in answer