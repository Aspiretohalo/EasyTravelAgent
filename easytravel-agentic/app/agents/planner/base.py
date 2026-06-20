"""Abstract base for planner strategies."""

from abc import ABC, abstractmethod
from app.agents.state import AgentState


class PlannerStrategy(ABC):
    """Planner strategy interface — swap LLM / Geo planning via config."""

    @abstractmethod
    async def plan(self, state: AgentState) -> AgentState:
        """Generate day-by-day itinerary from enriched profile and search results."""
        ...
