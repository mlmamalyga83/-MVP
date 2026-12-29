import json
from openai import OpenAI

from .config import config
from .prompts import CLASSIFICATION_PROMPT, EXTRACTION_PROMPT


def _call_llm(system_prompt, user_text):
    if not config.is_valid:
        raise RuntimeError("OPENAI_API_KEY не настроен. Проверьте .env файл.")

    client = OpenAI(api_key=config.openai_api_key)

    kwargs = {
        "model": config.llm_model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_text},
        ],
        "temperature": 0.1,
        "max_tokens": 500,
    }

    try:
        resp = client.chat.completions.create(**kwargs)
        content = resp.choices[0].message.content.strip()

        if content.startswith("```json"):
            content = content.replace("```json", "").replace("```", "").strip()
        if content.startswith("```"):
            content = content.replace("```", "").strip()

        return json.loads(content)
    except json.JSONDecodeError:
        return None
    except Exception as e:
        raise RuntimeError(f"Ошибка при обращении к LLM: {str(e)}") from e


def _call_llm_text(system_prompt, user_text):
    if not config.is_valid:
        raise RuntimeError("OPENAI_API_KEY не настроен. Проверьте .env файл.")

    client = OpenAI(api_key=config.openai_api_key)

    kwargs = {
        "model": config.llm_model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_text},
        ],
        "temperature": 0.5,
        "max_tokens": 500,
    }

    try:
        resp = client.chat.completions.create(**kwargs)
        return resp.choices[0].message.content.strip()
    except Exception as e:
        raise RuntimeError(f"Ошибка при обращении к LLM: {str(e)}") from e


def classify_intent(user_input):
    if not user_input or not user_input.strip():
        return "unknown"

    result = _call_llm(CLASSIFICATION_PROMPT, user_input)
    if result and "intent" in result:
        return result["intent"]
    return "unknown"


def extract_params(user_input):
    if not user_input or not user_input.strip():
        return None

    result = _call_llm(EXTRACTION_PROMPT, user_input)
    if result:
        return result
    return None