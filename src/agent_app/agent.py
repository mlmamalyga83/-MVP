import json

from .router import classify_intent, extract_params
from .prompts import FORMATTING_PROMPT
from .tools.budget_tool import calculate_budget
from .tools.exchange_tool import get_exchange_rate
from .router import _call_llm_text

KNOWLEDGE_BOUNDARY_MSG = (
    "Я могу только рассчитывать бюджет поездки. "
    "Попробуйте ввести запрос вроде: "
    '"Рассчитай бюджет поездки в Москву на 3 дня"'
)


class TravelBudgetAgent:
    def __init__(self):
        self.last_tool_calls = []

    def process_request(self, user_input):
        self.last_tool_calls = []

        if not user_input or not user_input.strip():
            return "Запрос не может быть пустым.", []

        intent = classify_intent(user_input)
        if intent != "budget_calculation":
            return KNOWLEDGE_BOUNDARY_MSG, []

        params = extract_params(user_input)
        if not params:
            return "Не удалось разобрать параметры. Укажите город, дни, стоимость отеля, питания и транспорта.", []

        required = ["days", "hotel_per_night", "food_per_day", "transport"]
        missing = [k for k in required if params.get(k) is None]
        if missing:
            names_map = {"days": "количество дней", "hotel_per_night": "стоимость отеля", "food_per_day": "стоимость питания", "transport": "транспорт"}
            missing_names = [names_map.get(k, k) for k in missing]
            return f"Не указаны обязательные параметры: {', '.join(missing_names)}.", []

        currency = params.get("currency", "RUB").upper().strip()
        if currency != "RUB":
            rate_result = get_exchange_rate(currency, "RUB")
            self.last_tool_calls.append("get_exchange_rate")
            if rate_result["status"] == "error":
                return (
                    f"Не удалось получить курс {currency} к рублю: {rate_result['error']}. "
                    f"Укажите стоимость в рублях.",
                    self.last_tool_calls,
                )
            rate = rate_result["rate"]
        else:
            rate = 1.0

        try:
            days = int(params["days"])
            hotel = float(params["hotel_per_night"]) * rate
            food = float(params["food_per_day"]) * rate
            transport = float(params["transport"]) * rate
        except (ValueError, TypeError):
            return "Некорректные числовые параметры.", self.last_tool_calls

        budget_result = calculate_budget(days, hotel, food, transport)
        self.last_tool_calls.append("calculate_budget")

        if budget_result["status"] == "error":
            return budget_result["error"], self.last_tool_calls

        try:
            prompt = FORMATTING_PROMPT.format(data=json.dumps(budget_result, ensure_ascii=False, indent=2))
            answer = _call_llm_text(prompt, "Составь ответ для пользователя")
            if not answer:
                raise ValueError("LLM вернула пустой ответ")
        except Exception:
            data = budget_result
            total = data["total"]
            details = data["details"]
            answer = (
                f"Итоговый бюджет поездки: {total:.0f} руб.\n"
                f"Разбивка:\n"
                f"  Проживание: {details['hotel']:.0f} руб.\n"
                f"  Питание: {details['food']:.0f} руб.\n"
                f"  Транспорт: {details['transport']:.0f} руб."
            )

        return answer, self.last_tool_calls