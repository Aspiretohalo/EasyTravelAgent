"""Planning node — backward-compatibility wrapper.

Delegates to the configured planner strategy (LLM or Geo) via the factory.
All existing callers (plan_stream, plan_resume, etc.) continue to work
without changes.
"""

import logging
from app.agents.state import AgentState
from app.agents.planner import get_planner

logger = logging.getLogger("easytravel.planning")


async def planning_node(state: AgentState) -> AgentState:
    """Plan itinerary using the configured strategy."""
    planner = get_planner()
    logger.info(f"planning_node → strategy={type(planner).__name__}")
    return await planner.plan(state)
