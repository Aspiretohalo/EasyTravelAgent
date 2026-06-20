import logging
from langchain_openai import ChatOpenAI
from app.config import settings

logger = logging.getLogger("easytravel.llm")


def create_llm(model_name: str = None, temperature: float = 0.7, max_tokens: int = 4096) -> ChatOpenAI:
    model = model_name or settings.LLM_MODEL
    logger.info(f"创建LLM: model={model}, temperature={temperature}, max_tokens={max_tokens}, base_url={settings.LLM_BASE_URL}")
    return ChatOpenAI(
        model=model,
        temperature=temperature,
        max_tokens=max_tokens,
        api_key=settings.LLM_API_KEY,
        base_url=settings.LLM_BASE_URL or None,
    )


def create_light_llm(temperature: float = None) -> ChatOpenAI:
    """Fast/cheap model for simple tasks like profiling and auditing."""
    temp = temperature if temperature is not None else 0.3
    return create_llm(temperature=temp, max_tokens=1024)


def create_strong_llm(temperature: float = None) -> ChatOpenAI:
    """Powerful model for planning and complex reasoning."""
    temp = temperature if temperature is not None else 0.7
    return create_llm(temperature=temp, max_tokens=8192)
