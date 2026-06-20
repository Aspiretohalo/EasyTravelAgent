from typing import TypedDict, Optional, Any


class RouteSpot(TypedDict, total=False):
    """A single attraction within a day's itinerary."""
    name: str
    lng: float
    lat: float
    start_time: str
    end_time: str
    ticket_price: Optional[str]
    crowd_level: Optional[int]
    notes: Optional[str]
    duration_minutes: int


class DayPlan(TypedDict, total=False):
    """A single day's complete itinerary."""
    day_index: int
    date_label: str
    spots: list[RouteSpot]
    total_duration: int
    commute_time: int


class AgentState(TypedDict, total=False):
    """Complete agent state passed between LangGraph nodes.

    This serves as the shared state for the entire travel planning workflow,
    carrying user input, intermediate results, and final output across all nodes.
    """
    plan_id: str
    destination: str
    days: int
    tags: list[str]
    avoid: list[str]
    free_text: str
    user_id: Optional[str]
    travel_month: Optional[int]
    budget: Optional[str]
    companions: Optional[str]

    # Stage 1: Explicit slots extracted from user input
    user_slots: dict[str, Any]

    # Stage 2: Enriched user profile with implicit inference
    user_profile: dict[str, Any]

    # Search and retrieval results
    search_results: list[dict[str, Any]]
    candidate_spots: list[dict[str, Any]]
    candidate_pois: list[dict[str, Any]]
    normalized_pois: list[dict[str, Any]]
    scored_pois: list[dict[str, Any]]
    route_matrix: dict[str, Any]

    # Generated itinerary
    day_plans: list[dict[str, Any]]
    outline: Optional[dict[str, Any]]
    routes: list[dict[str, Any]]
    active_route_index: int

    # Audit results
    audit_errors: list[str]
    audit_report: dict[str, Any]
    repair_logs: list[dict[str, Any]]
    metrics: dict[str, Any]
    strategy: str
    stream_events: list[dict[str, Any]]
    retry_count: int
    pitfalls: list[dict[str, Any]]

    # Status tracking
    status: str  # "extracting" | "enriching" | "retrieving" | "planning" | "auditing" | "pending_approval" | "complete" | "error"
    error_message: Optional[str]

    # LangChain conversation history
    messages: list[Any]

    # User interaction flags
    approved: Optional[bool]
    feedback: Optional[str]
