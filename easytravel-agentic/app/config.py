from pydantic_settings import BaseSettings
from pydantic import Field
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    # LLM configuration
    LLM_API_KEY: str = Field(default="xxx", description="API key for LLM provider")
    LLM_BASE_URL: str = Field(default="xxx", description="Base URL for LLM API endpoint")
    LLM_MODEL: str = Field(default="xxx", description="Default LLM model name")

    # External API keys
    AMAP_API_KEY: str = Field(default="xxx", description="Amap (高德地图) API key for geocoding and routing")

    # Web search — SerpAPI (100 free searches/month, international)
    SERPAPI_API_KEY: str = Field(default="xxx", description="SerpAPI key for web search")
    SERPAPI_ENGINE: str = Field(default="google", description="Search engine: google, bing, baidu")

    # Web search — Bocha / LangSearch (domestic, free tier available)
    BOCHA_API_KEY: str = Field(default="xxx", description="Bocha (博查) API key for domestic web search")
    BOCHA_API_BASE: str = Field(default="xxx", description="Bocha LangSearch free API endpoint")

    WEB_SEARCH_TOP_K: int = Field(default=5, ge=1, le=20, description="Max search results")
    WEB_SEARCH_TIMEOUT_MS: int = Field(default=5000, ge=1000, le=30000, description="Search request timeout")
    WEB_SEARCH_CACHE_ENABLED: bool = Field(default=True, description="Enable search result cache")
    WEB_SEARCH_CACHE_EXPIRE_SECONDS: int = Field(default=3600, ge=60, description="Expiry for cached results")

    # Redis configuration
    REDIS_URL: str = Field(default="xxx", description="Redis connection URL for state persistence")

    # ChromaDB configuration
    CHROMA_PATH: str = Field(default="./chroma_data", description="Local path for ChromaDB persistent storage")

    # LangSmith observability
    LANGSMITH_API_KEY: str = Field(default="xxx", description="LangSmith API key for tracing")
    LANGSMITH_PROJECT: str = Field(default="easytravel-agentic", description="LangSmith project name")
    LANGSMITH_ENDPOINT: str = Field(default="xxx", description="LangSmith API endpoint")
    LANGCHAIN_TRACING_V2: bool = Field(default=False, description="Enable LangChain tracing v2")

    # Planner strategy
    PLANNER_STRATEGY: str = Field(default="optimizer", description="Planner strategy: 'llm', 'geo', or 'optimizer'")
    OPTIMIZER_MAX_CANDIDATES: int = Field(default=8, ge=4, le=30, description="Max POIs sent into OptimizerPlanner normalization and solver")
    AMAP_GEOCODE_INTERVAL_SECONDS: float = Field(default=0.5, ge=0.1, le=3.0, description="Interval between Amap geocode requests to avoid QPS limits")

    # Agent configuration
    AGENT_MAX_RETRIES: int = Field(default=3, ge=1, le=10, description="Maximum retry attempts for agent planning loop")

    # SSE configuration
    SSE_HEARTBEAT_INTERVAL: int = Field(default=15, ge=5, le=60, description="SSE heartbeat interval in seconds")

    model_config = {
        "env_file": str(PROJECT_ROOT / ".env"),
        "env_file_encoding": "utf-8",
        "case_sensitive": True,
    }


# Global singleton
settings = Settings()
