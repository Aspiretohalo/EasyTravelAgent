"""Planner strategy factory."""

from app.config import settings
from app.agents.planner.base import PlannerStrategy
from app.agents.planner.llm_planner import LLMPlanner
from app.agents.planner.geo_planner import GeoPlanner
from app.agents.planner.optimizer_planner import OptimizerPlanner


def get_planner() -> PlannerStrategy:
    """Return the configured planner strategy."""
    if settings.PLANNER_STRATEGY == "optimizer":
        return OptimizerPlanner()
    if settings.PLANNER_STRATEGY == "geo":
        return GeoPlanner()
    return LLMPlanner()
