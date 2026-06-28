import os

from crewai import LLM
from dotenv import load_dotenv

load_dotenv()


def get_llm() -> LLM:
    """
    Create an OpenAI-compatible LLM client.

    For VectorEngine:
    OPENAI_API_KEY=<your_key>
    OPENAI_BASE_URL=https://api.vectorengine.ai/v1
    MODEL_NAME=openai/gpt-5-nano
    """
    return LLM(
        model=os.getenv("MODEL_NAME", "openai/gpt-5-nano"),
        api_key=os.getenv("OPENAI_API_KEY"),
        base_url=os.getenv("OPENAI_BASE_URL"),
    )