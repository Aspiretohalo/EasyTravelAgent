import pytest
from app.agents.state import AgentState
from app.agents.nodes.profiling import profiling_node


@pytest.mark.asyncio
async def test_profiling_extracts_preferences():
    state: AgentState = {
        "destination": "杭州",
        "days": 3,
        "tags": ["自然", "美食"],
        "avoid": ["购物"],
        "user_profile": {},
        "search_results": [],
        "candidate_spots": [],
        "day_plans": [],
        "outline": None,
        "audit_errors": [],
        "retry_count": 0,
        "status": "profiling",
        "error_message": None,
        "messages": [],
        "approved": None,
        "feedback": None,
        "plan_id": "test-1",
        "user_id": None,
    }
    result = await profiling_node(state)
    assert result["user_profile"] is not None
    assert result["status"] == "retrieving"


@pytest.mark.asyncio
async def test_profiling_degradation():
    """Test that profiling degrades gracefully with bad input."""
    state: AgentState = {
        "destination": "",
        "days": 0,
        "tags": [],
        "avoid": [],
        "user_profile": {},
        "search_results": [],
        "candidate_spots": [],
        "day_plans": [],
        "outline": None,
        "audit_errors": [],
        "retry_count": 0,
        "status": "profiling",
        "error_message": None,
        "messages": [],
        "approved": None,
        "feedback": None,
        "plan_id": "test-2",
        "user_id": None,
    }
    result = await profiling_node(state)
    assert result["status"] == "retrieving"
    assert result["user_profile"] is not None
