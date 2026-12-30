import json
import math
import re

from .router import classify_intent, extract_params, _call_llm_text
from .prompts import FORMATTING_PROMPT
from .tools.budget_tool import calculate_budget
from .tools.exchange_tool import get_exchange_rate
from .models import ExtractedParams


def _is_finite_number(val):
    return type(val) in (int, float) and math.isfinite(val)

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

        try:
            intent = classify_intent(user_input)
        except Exception:
            return "Сервис временно недоступен. Попробуйте позже.", []

        if intent != "budget_calculation":
            return KNOWLEDGE_BOUNDARY_MSG, []

        try:
            raw_params = extract_params(user_input)
        except Exception:
            return "Сервис временно недоступен. Попробуйте позже.", []

        if not raw_params:
            return "Не удалось разобрать параметры. Укажите город, дни, стоимость отеля, питания и транспорта.", []

        try:
            params = ExtractedParams(**raw_params)
        except Exception:
            return "Не удалось обработать параметры. Проверьте запрос.", []

        required = ["days", "hotel_per_night", "food_per_day", "transport"]
        missing = []
        for k in required:
            if getattr(params, k) is None:
                missing.append(k)

        if missing:
            names_map = {"days": "количество дней", "hotel_per_night": "стоимость отеля", "food_per_day": "стоимость питания", "transport": "транспорт"}
            missing_names = [names_map.get(k, k) for k in missing]
            return f"Не указаны обязательные параметры: {', '.join(missing_names)}.", []

        days = params.days
        hotel_val = params.hotel_per_night
        food_val = params.food_per_day
        transport_val = params.transport
        currency = str(params.currency or "RUB").upper().strip()

        if type(days) is not int or days <= 0:
            return "Количество дней должно быть целым положительным числом.", []
        if days > 365:
            return "Количество дней не может превышать 365.", []

        for name, val in [("hotel_per_night", hotel_val), ("food_per_day", food_val), ("transport", transport_val)]:
            if not _is_finite_number(val):
                return f"Некорректное значение для '{name}'.", []
            if val < 0:
                return f"Стоимость '{name}' не может быть отрицательной.", []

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
            rate_date = rate_result.get("date", None)

            hotel_rub = hotel_val * rate
            food_rub = food_val * rate
            transport_rub = transport_val * rate
        else:
            rate = 1.0
            rate_date = None
            hotel_rub = hotel_val
            food_rub = food_val
            transport_rub = transport_val

        budget_result = calculate_budget(days, hotel_rub, food_rub, transport_rub)
        self.last_tool_calls.append("calculate_budget")

        if budget_result["status"] == "error":
            return budget_result["error"], self.last_tool_calls

        data = budget_result
        total = data["total"]
        details = data["details"]

        date_line = ""
        if rate_date:
            date_line = f"\nКурс валют от {rate_date}."

        answer_template = (
            f"Итоговый бюджет поездки: {total:.0f} руб.\n"
            f"Разбивка:\n"
            f"  Проживание: {details['hotel']:.0f} руб.\n"
            f"  Питание: {details['food']:.0f} руб.\n"
            f"  Транспорт: {details['transport']:.0f} руб."
            f"{date_line}"
        )

        try:
            prompt = FORMATTING_PROMPT.format(
                data=json.dumps(budget_result, ensure_ascii=False, indent=2),
                template=answer_template,
            )
            llm_answer = _call_llm_text(prompt, "Оформи ответ для пользователя")
            if llm_answer and llm_answer.strip():
                numbers_in_answer = [int(float(x)) for x in re.findall(r"\d+\.?\d*", llm_answer.replace(" ", ""))]
                expected_numbers = [int(total), int(details["hotel"]), int(details["food"]), int(details["transport"])]
                if len(numbers_in_answer) >= 4:
                    if all(abs(a - b) == 0 for a, b in zip(sorted(numbers_in_answer[:4]), sorted(expected_numbers))):
                        return llm_answer.strip(), self.last_tool_calls
        except Exception:
            pass

        return answer_template, self.last_tool_calls