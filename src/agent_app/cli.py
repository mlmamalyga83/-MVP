import sys

from .config import config
from .agent import TravelBudgetAgent


def main():
    if not config.is_valid:
        print("Ошибка: OPENAI_API_KEY не настроен.")
        print("Скопируйте .env.example в .env и укажите ваш API-ключ.")
        sys.exit(1)

    agent = TravelBudgetAgent()

    print("Агент для расчёта бюджета поездки")
    print("Введите 'exit' или 'quit' для выхода.")
    print()

    while True:
        try:
            user_input = input(">>> ").strip()

            if user_input.lower() in ("exit", "quit"):
                print("До свидания!")
                break

            answer, tool_calls = agent.process_request(user_input)
            print(answer)
            print()

        except KeyboardInterrupt:
            print("\nДо свидания!")
            break
        except Exception as e:
            print(f"Произошла ошибка: {str(e)}")
            print()


if __name__ == "__main__":
    main()