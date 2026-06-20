import logging
from app.config import settings  # 触发 .env 加载，必须在其他 import 之前

# LangSmith tracing — must be set before any LangChain/LangGraph import
if settings.LANGSMITH_API_KEY:
    import os
    os.environ["LANGSMITH_API_KEY"] = settings.LANGSMITH_API_KEY
    os.environ["LANGSMITH_PROJECT"] = settings.LANGSMITH_PROJECT
    os.environ["LANGSMITH_ENDPOINT"] = settings.LANGSMITH_ENDPOINT
    os.environ["LANGCHAIN_TRACING_V2"] = "true" if settings.LANGCHAIN_TRACING_V2 else "false"
    logging.getLogger("easytravel").info("LangSmith tracing enabled (project: %s)", settings.LANGSMITH_PROJECT)
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.plan_stream import router as plan_stream_router
from app.api.plan_resume import router as plan_resume_router
from app.models.schemas import HealthResponse

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("easytravel")

app = FastAPI(
    title="EasyTravel Agentic Service",
    description="AI-powered travel planning service using LangGraph",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(plan_stream_router)
app.include_router(plan_resume_router)


@app.get("/health", response_model=HealthResponse)
async def health_check():
    return HealthResponse(status="healthy", version="0.1.0")
