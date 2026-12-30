import json
import os
import sys
from unittest.mock import patch, MagicMock, call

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
        mock_call_llm_text.return_value = "Итоговый бюджет поездки: 22500 руб. Разбивка: ..."

        agent = TravelBudgetAgent()
        answer, calls = agent.process_request("Рассчитай бюджет поездки в Москву на 3 дня")
        assert "22500" in answer
        assert "calculate_budget" in calls
        assert len(calls) == 1

        expected_format_data = json.dumps(
            {"status": "success", "total": 22500, "details": {"hotel": 10000, "food": 4500, "transport": 8000}},
            ensure_ascii=False,
            indent=2,
        )
        assert mock_call_llm_text.call_count == 1
        call_args = mock_call_llm_text.call_args[0][0]
        assert "22500" in call_args
        assert "10000" in call_args
        assert "4500" in call_args
        assert "8000" in call_args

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
        assert calls == []

    @patch("agent_app.agent.classify_intent")
    @patch("agent_app.agent.extract_params")
    @patch("agent_app.agent.get_exchange_rate")
    @patch("agent_app.agent._call_llm_text")
    def test_foreign_currency(
        self, mock_call_llm_text, mock_get_exchange_rate, mock_extract_params, mock_classify_intent
    ):
        rate = 82.06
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
            "status": "success",
            "rate": rate,
            "date": "Wed, 30 Dec 2026 00:00:00 +0000",
        }
        mock_call_llm_text.return_value = "Итоговый бюджет: 36927 руб."

        agent = TravelBudgetAgent()
        answer, calls = agent.process_request("Рассчитай бюджет в Стамбул в долларах")
        assert "get_exchange_rate" in calls
        assert "calculate_budget" in calls
        assert mock_get_exchange_rate.call_args == call("USD", "RUB")

        expected_hotel_total = (5 - 1) * 50 * rate
        expected_food_total = 5 * 20 * rate
        expected_transport = 150 * rate
        expected_total = expected_hotel_total + expected_food_total + expected_transport
        assert str(int(expected_total)) in answer or str(round(expected_total)) in answer

        assert mock_call_llm_text.call_count == 1
        call_prompt = mock_call_llm_text.call_args[0][0]
        assert str(int(expected_total)) in call_prompt or str(round(expected_total)) in call_prompt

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

    @patch("agent_app.agent.classify_intent")
    def test_llm_error_at_classify(self, mock_classify_intent):
        mock_classify_intent.side_effect = RuntimeError("LLM недоступна")

        agent = TravelBudgetAgent()
        answer, calls = agent.process_request("Рассчитай бюджет поездки")
        assert "недоступен" in answer or "позже" in answer

    @patch("agent_app.agent.classify_intent")
    @patch("agent_app.agent.extract_params")
    def test_llm_error_at_extract(self, mock_extract_params, mock_classify_intent):
        mock_classify_intent.return_value = "budget_calculation"
        mock_extract_params.side_effect = RuntimeError("LLM недоступна")

        agent = TravelBudgetAgent()
        answer, calls = agent.process_request("Рассчитай бюджет поездки")
        assert "недоступен" in answer or "позже" in answer

    @patch("agent_app.agent.classify_intent")
    @patch("agent_app.agent.extract_params")
    def test_missing_params(self, mock_extract_params, mock_classify_intent):
        mock_classify_intent.return_value = "budget_calculation"
        mock_extract_params.return_value = {
            "city": "Москва",
            "days": 3,
            "hotel_per_night": None,
            "food_per_day": 1500,
            "transport": 8000,
            "currency": "RUB",
        }

        agent = TravelBudgetAgent()
        answer, calls = agent.process_request("Рассчитай бюджет")
        assert "отеля" in answer or "обязательные" in answer
        assert calls == []

    @patch("agent_app.agent.classify_intent")
    @patch("agent_app.agent.extract_params")
    @patch("agent_app.agent._call_llm_text")
    def test_fallback_template_used(
        self, mock_call_llm_text, mock_extract_params, mock_classify_intent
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
        mock_call_llm_text.return_value = ""

        agent = TravelBudgetAgent()
        answer, calls = agent.process_request("Рассчитай бюджет поездки в Москву на 3 дня")
        assert "22500" in answer
        assert "calculate_budget" in calls

    @patch("agent_app.agent.classify_intent")
    @patch("agent_app.agent.extract_params")
    def test_float_days_rejected(self, mock_extract_params, mock_classify_intent):
        mock_classify_intent.return_value = "budget_calculation"
        mock_extract_params.return_value = {
            "city": "Москва",
            "days": 3.7,
            "hotel_per_night": 5000,
            "food_per_day": 1500,
            "transport": 8000,
            "currency": "RUB",
        }

        agent = TravelBudgetAgent()
        answer, calls = agent.process_request("Рассчитай бюджет на 3.7 дня")
        assert "обработать" in answer or "параметр" in answer or "целым" in answer
        assert calls == []