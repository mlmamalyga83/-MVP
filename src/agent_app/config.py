import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    llm_model: str = os.getenv("LLM_MODEL", "gpt-4o-mini")

    @property
    def is_valid(self) -> bool:
        return bool(self.openai_api_key)


config = Config()