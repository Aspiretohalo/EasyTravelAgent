import pytest
from app.agents.state import AgentState
from app.agents.nodes.planning import planning_node


@pytest.mark.asyncio
async def test_planning_generates_daily_plans():
    state: AgentState = {
        "destination": "北京",
        "days": 2,
        "tags": ["历史文化", "美食"],
        "avoid": [],
        "user_profile": {"preferences": {"pace": "适中"}},
        "search_results": [{"result": "故宫、长城、颐和园、天坛"}],
        "candidate_spots": [],
        "day_plans": [],
        "outline": None,
        "audit_errors": [],
        "retry_count": 0,
        "status": "planning",
        "error_message": None,
        "messages": [],
        "approved": None,
        "feedback": None,
        "plan_id": "test-3",
        "user_id": None,
    }
    result = await planning_node(state)
    assert len(result.get("day_plans", [])) > 0
