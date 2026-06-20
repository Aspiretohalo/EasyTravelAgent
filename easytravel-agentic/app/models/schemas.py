from pydantic import BaseModel, Field
from typing import Optional, Any, Literal


class PlanRequest(BaseModel):
    """Request to generate a new travel plan."""
    destination: str = Field(..., min_length=1, max_length=100, description="Travel destination city or region")
    days: int = Field(..., ge=1, le=14, description="Number of days for the trip")
    tags: list[str] = Field(default_factory=list, description="Preference tags (e.g. 自然, 美食, 历史文化)")
    avoid: list[str] = Field(default_factory=list, description="Types of activities/places to avoid")
    free_text: Optional[str] = Field(default=None, description="User's natural language description of preferences and requirements")
    travel_month: Optional[int] = Field(default=None, ge=1, le=12, description="Travel month (1-12) for seasonal awareness")
    budget: Optional[str] = Field(default=None, description="Budget level: budget/moderate/luxury")
    companions: Optional[str] = Field(default=None, description="Companion type: solo/couple/family_elders/family_kids/friends")
    user_id: Optional[str] = Field(default=None, description="Optional user identifier for personalization")


class ResumeRequest(BaseModel):
    """Request to resume a paused plan with user feedback."""
    plan_id: str = Field(..., min_length=1, description="ID of the plan to resume")
    action: Literal["approve", "tweak_day", "reject_spot"] = Field(default="approve", description="Resume action type")
    feedback: str = Field(default="", description="User feedback to guide plan revision")
    day_index: Optional[int] = Field(default=None, description="Target day index for tweak_day or reject_spot")
    spot_name: Optional[str] = Field(default=None, description="Target spot name for reject_spot")


class PlanResponse(BaseModel):
    """Response containing a completed or in-progress travel plan."""
    plan_id: str = Field(..., description="Unique plan identifier")
    status: str = Field(..., description="Current plan status")
    outline: dict[str, Any] = Field(default_factory=dict, description="Plan overview with title and highlights")
    days: list[dict[str, Any]] = Field(default_factory=list, description="Day-by-day itinerary details")


class HealthResponse(BaseModel):
    """Health check response."""
    status: str = Field(default="healthy", description="Service health status")
    version: str = Field(default="0.1.0", description="Service version")
