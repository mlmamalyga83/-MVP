import requests


EXCHANGE_API_URL = "https://api.frankfurter.app/latest"


def get_exchange_rate(from_currency, to_currency):
    from_currency = from_currency.upper().strip()
    to_currency = to_currency.upper().strip()

    if from_currency == to_currency:
        return {"status": "success", "rate": 1.0, "from": from_currency, "to": to_currency}

    try:
        resp = requests.get(EXCHANGE_API_URL, params={"from": from_currency, "to": to_currency}, timeout=10)
        if resp.status_code != 200:
            return {"status": "error", "error": f"Курс валют временно недоступен (код {resp.status_code})"}
        data = resp.json()
        rate = data["rates"][to_currency]
        return {"status": "success", "rate": rate, "from": from_currency, "to": to_currency}
    except requests.exceptions.Timeout:
        return {"status": "error", "error": "Сервис курсов валют не ответил вовремя"}
    except requests.exceptions.ConnectionError:
        return {"status": "error", "error": "Нет подключения к сервису курсов валют"}
    except (KeyError, ValueError) as e:
        return {"status": "error", "error": f"Ошибка при обработке курса валют: {str(e)}"}