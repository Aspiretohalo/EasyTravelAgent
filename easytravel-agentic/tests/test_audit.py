import pytest
from app.agents.state import AgentState
from app.agents.nodes.audit import audit_node


@pytest.mark.asyncio
async def test_audit_catches_overcrowded_day():
    state: AgentState = {
        "destination": "上海",
        "days": 1,
        "tags": [],
        "avoid": [],
        "user_profile": {},
        "search_results": [],
        "candidate_spots": [],
        "day_plans": [{
            "day_index": 1,
            "date_label": "Day 1",
            "spots": [
                {"name": "景点A", "duration_minutes": 300},
                {"name": "景点B", "duration_minutes": 300},
                {"name": "景点C", "duration_minutes": 300},
            ]
        }],
        "outline": None,
        "audit_errors": [],
        "retry_count": 0,
        "status": "auditing",
        "error_message": None,
        "messages": [],
        "approved": None,
        "feedback": None,
        "plan_id": "test-4",
        "user_id": None,
    }
    result = await audit_node(state)
    # Total duration 900 min > 600 min (10h), should flag
    assert len(result.get("audit_errors", [])) > 0


@pytest.mark.asyncio
async def test_audit_passes_valid_plan():
    state: AgentState = {
        "destination": "杭州",
        "days": 1,
        "tags": [],
        "avoid": [],
        "user_profile": {},
        "search_results": [],
        "candidate_spots": [],
        "day_plans": [{
            "day_index": 1,
            "date_label": "Day 1",
            "spots": [
                {"name": "西湖", "duration_minutes": 180},
                {"name": "灵隐寺", "duration_minutes": 120},
                {"name": "河坊街", "duration_minutes": 90},
            ]
        }],
        "outline": None,
        "audit_errors": [],
        "retry_count": 0,
        "status": "auditing",
        "error_message": None,
        "messages": [],
        "approved": None,
        "feedback": None,
        "plan_id": "test-5",
        "user_id": None,
    }
    result = await audit_node(state)
    # Total 390 min < 600 min, should pass
    assert result.get("status") in ("complete", "auditing")
