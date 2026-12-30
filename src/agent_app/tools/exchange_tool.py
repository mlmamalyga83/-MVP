import math
import requests


EXCHANGE_API_URL = "https://open.er-api.com/v6/latest"


def get_exchange_rate(from_currency, to_currency):
    from_currency = from_currency.upper().strip()
    to_currency = to_currency.upper().strip()

    if from_currency == to_currency:
        return {
            "status": "success",
            "rate": 1.0,
            "from": from_currency,
            "to": to_currency,
            "date": None,
        }

    try:
        resp = requests.get(f"{EXCHANGE_API_URL}/{from_currency}", timeout=15)
        if resp.status_code != 200:
            return {"status": "error", "error": f"Курс валют временно недоступен (код {resp.status_code})"}
        data = resp.json()

        if data.get("result") != "success":
            return {"status": "error", "error": f"API вернул ошибку: {data.get('error-type', 'неизвестная')}"}

        if to_currency not in data.get("rates", {}):
            return {"status": "error", "error": f"Валюта {to_currency} не поддерживается"}

        rate = data["rates"][to_currency]
        date = data.get("time_last_update_utc", None)

        if not isinstance(rate, (int, float)) or not math.isfinite(rate) or rate <= 0:
            return {"status": "error", "error": "Получен некорректный курс валюты"}

        return {
            "status": "success",
            "rate": rate,
            "from": from_currency,
            "to": to_currency,
            "date": date,
        }
    except requests.exceptions.Timeout:
        return {"status": "error", "error": "Сервис курсов валют не ответил вовремя"}
    except requests.exceptions.ConnectionError:
        return {"status": "error", "error": "Нет подключения к сервису курсов валют"}
    except (KeyError, ValueError, TypeError) as e:
        return {"status": "error", "error": f"Ошибка при обработке курса валют: {str(e)}"}