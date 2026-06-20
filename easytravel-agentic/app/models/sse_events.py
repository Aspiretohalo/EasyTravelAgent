import json
from typing import Any, Optional

from pydantic import BaseModel, Field, Field


class SseEventType:
    """SSE event type constants for the agent communication protocol."""

    # Agent lifecycle events
    AGENT_START: str = "agent:start"
    AGENT_THOUGHT: str = "agent:thought"
    AGENT_TOOL_CALL: str = "agent:tool_call"
    AGENT_TOOL_RESULT: str = "agent:tool_result"
    AGENT_END: str = "agent:end"
    AGENT_ERROR: str = "agent:error"

    # Plan progress events
    PLAN_OUTLINE: str = "plan:outline"
    PLAN_DAY_UPDATE: str = "plan:day_update"
    PLAN_PITFALLS: str = "plan:pitfalls"
    PLAN_SOURCES: str = "plan:sources"
    PLAN_METRICS: str = "plan:metrics"
    PLAN_COMPLETE: str = "plan:complete"

    # Optimizer engineering events
    PROFILE_DONE: str = "profile_done"
    RETRIEVAL_STARTED: str = "retrieval_started"
    RETRIEVAL_DONE: str = "retrieval_done"
    POI_NORMALIZE_STARTED: str = "poi_normalize_started"
    POI_NORMALIZE_DONE: str = "poi_normalize_done"
    POI_SCORING_DONE: str = "poi_scoring_done"
    ROUTE_MATRIX_STARTED: str = "route_matrix_started"
    ROUTE_MATRIX_PROGRESS: str = "route_matrix_progress"
    ROUTE_MATRIX_DONE: str = "route_matrix_done"
    OPTIMIZATION_STARTED: str = "optimization_started"
    OPTIMIZATION_PROGRESS: str = "optimization_progress"
    AUDIT_REJECT: str = "audit_reject"
    REPAIR_STARTED: str = "repair_started"
    REPAIR_DONE: str = "repair_done"
    AUDIT_PASS: str = "audit_pass"
    POLISH_STARTED: str = "polish_started"
    FINAL_RESULT: str = "final_result"
    FALLBACK_TRIGGERED: str = "fallback_triggered"

    # System events
    SYSTEM_HEARTBEAT: str = "system:heartbeat"
    SYSTEM_INTERRUPT: str = "system:interrupt"


# ---- Event Data Models ----


class AgentStartEvent(BaseModel):
    """Emitted when agent begins processing a plan."""
    plan_id: str
    timestamp: float
    message: str


class AgentThoughtEvent(BaseModel):
    """Emitted when agent transitions between stages."""
    node: str
    content: str
    timestamp: float


class AgentToolCallEvent(BaseModel):
    """Emitted when agent invokes an external tool."""
    node: str
    tool_name: str
    arguments: dict[str, Any]
    timestamp: float


class AgentToolResultEvent(BaseModel):
    """Emitted when a tool call completes."""
    node: str
    tool_name: str
    result_summary: str
    success: bool
    timestamp: float


class AgentEndEvent(BaseModel):
    """Emitted when agent completes all processing."""
    plan_id: str
    summary: str
    timestamp: float


class AgentErrorEvent(BaseModel):
    """Emitted when an error occurs during agent processing."""
    node: str
    error_type: str
    message: str
    timestamp: float


class PlanOutlineEvent(BaseModel):
    """Emitted when the plan outline is ready for user preview."""
    destination: str
    days: int
    highlights: list[str]
    daily_outlines: list[dict[str, Any]]
    routes: list[dict[str, Any]] = Field(default_factory=list)


class PlanDayUpdateEvent(BaseModel):
    """Emitted when a single day's itinerary is generated."""
    day_index: int
    spots: list[dict[str, Any]]
    progress: str


class PlanPitfallsEvent(BaseModel):
    """Emitted when pitfalls/warnings for the plan are ready."""
    pitfalls: list[dict[str, Any]] = Field(default_factory=list)


class PlanMetricsEvent(BaseModel):
    """Emitted when optimizer quality metrics are available."""
    metrics: dict[str, Any] = Field(default_factory=dict)


class PlanCompleteEvent(BaseModel):
    """Emitted when the full plan is complete and audited."""
    plan_id: str
    total_days: int
    spot_count: int


class SystemHeartbeatEvent(BaseModel):
    """Periodic heartbeat to keep SSE connection alive."""
    timestamp: float


class SystemInterruptEvent(BaseModel):
    """Emitted when agent needs user input before continuing."""
    node: str
    question: str
    options: Optional[list[str]] = None


class PlanSourcesEvent(BaseModel):
    """Emitted when search sources (queries + engines) are available."""
    sources: list[dict[str, Any]] = Field(default_factory=list)


# ---- Utility Functions ----


def to_sse_message(event_type: str, data: BaseModel) -> dict[str, str]:
    """Format a Pydantic model as an SSE message dict for sse-starlette.

    Returns a dict compatible with EventSourceResponse format:
    {"event": event_type, "data": json_string}
    """
    return {
        "event": event_type,
        "data": data.model_dump_json(),
    }
