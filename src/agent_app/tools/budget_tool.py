import math


def _is_finite_number(val):
    return type(val) in (int, float) and math.isfinite(val)


def calculate_budget(days, hotel_per_night, food_per_day, transport):
    if type(days) is not int or days <= 0:
        return {"status": "error", "error": "Количество дней должно быть целым положительным числом"}

    if days > 365:
        return {"status": "error", "error": "Количество дней не может превышать 365"}

    for name, val in [("hotel_per_night", hotel_per_night), ("food_per_day", food_per_day), ("transport", transport)]:
        if not _is_finite_number(val):
            return {"status": "error", "error": f"Поле '{name}' должно быть конечным числом"}
        if val < 0:
            return {"status": "error", "error": f"Поле '{name}' не может быть отрицательным"}

    total_hotel = (days - 1) * hotel_per_night
    total_food = days * food_per_day
    total = total_hotel + total_food + transport

    return {
        "status": "success",
        "total": total,
        "details": {
            "hotel": total_hotel,
            "food": total_food,
            "transport": transport,
        },
    }