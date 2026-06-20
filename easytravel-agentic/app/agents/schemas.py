"""Pydantic schemas for structured agent I/O.

Stage 1 (extract_slots): explicit extraction — what the user *said*
Stage 2 (enrich_profile): implicit inference — what the user *meant*
"""

from pydantic import BaseModel, Field


# ---- Stage 1: Explicit Extraction ----

class ExplicitSlots(BaseModel):
    """Only what the user literally stated in their input.
    Do NOT infer, guess, or assume anything beyond the text.
    """

    destination: str = Field(description="Destination city or region extracted from text")
    days: int = Field(default=3, ge=1, le=14, description="Number of days mentioned, default 3")
    tags: list[str] = Field(default_factory=list, description="Explicitly mentioned preference tags")
    constraints: list[str] = Field(default_factory=list, description="Explicit don't-wants: 不吃辣, 不爬山, 预算5000")
    companions: str = Field(
        default="unspecified",
        description="Companion type mentioned: solo, couple, family_kids, family_elders, friends",
    )
    free_text_summary: str = Field(default="", description="Concise restatement of the user's raw input")


# ---- Stage 2: Implicit Enrichment ----

class EnrichedProfile(BaseModel):
    """Inferred preferences from combining explicit slots with common-sense reasoning."""

    pace: str = Field(default="moderate", description="relaxed / moderate / intensive")
    accessibility_needed: bool = Field(default=False, description="Wheelchair/stroller/elevator needed")
    meal_preferences: list[str] = Field(default_factory=list, description="e.g. 清淡, 不辣, 当地特色, 海鲜")
    crowd_tolerance: str = Field(default="medium", description="low / medium / high")
    budget_level: str = Field(default="unspecified", description="budget / moderate / luxury / unspecified")
    trip_vibe: str = Field(default="balanced", description="cultural / nature / foodie / relaxation / adventure / balanced")
    hidden_constraints: list[str] = Field(default_factory=list, description="Inferred constraints not explicitly stated")
    traveller_summary: str = Field(default="", description="One-paragraph profile for the planning prompt")
    search_themes: list[str] = Field(default_factory=list, description="Search themes for retrieval: e.g. '无障碍景点', '老人友好', '不辣餐厅'")


# ---- NER output ----

class SpotNames(BaseModel):
    """Named Entity Recognition output for attraction/place names."""

    spots: list[str] = Field(default_factory=list, description="Extracted attraction/place names")
