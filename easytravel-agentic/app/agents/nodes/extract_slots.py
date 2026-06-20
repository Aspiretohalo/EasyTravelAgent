"""Stage 1: Extract explicit slots from raw user input.

Uses a strong LLM with structured output to parse free text.
Only extracts what the user *said* — no inference.
"""

import logging
from langchain_core.messages import SystemMessage, HumanMessage

from app.agents.state import AgentState
from app.agents.schemas import ExplicitSlots
from app.services.llm_factory import create_strong_llm

logger = logging.getLogger("easytravel.extract_slots")


async def extract_slots(state: AgentState) -> AgentState:
    """Extract explicit slots from user's free_text.

    The free_text is the primary source of truth.
    Structured fields (destination, days, tags) from the frontend are
    treated as hints, not authoritative — the LLM can correct them.
    """
    free_text = state.get("free_text", "")
    if not free_text:
        # No free text: just pass through the frontend-provided fields
        logger.info("无 free_text, 使用前端字段")
        state["user_slots"] = {
            "destination": state.get("destination", ""),
            "days": state.get("days", 3),
            "tags": state.get("tags", []),
            "constraints": state.get("avoid", []),
            "companions": "unspecified",
            "free_text_summary": f"{state.get('destination')} {state.get('days')}天",
        }
        state["status"] = "enriching"
        return state

    logger.info(f"提取显式槽位: free_text={free_text[:120]}...")

    try:
        llm = create_strong_llm(temperature=0.1)
        structured_llm = llm.with_structured_output(ExplicitSlots)

        system = SystemMessage(content="""你是信息提取专家。只从用户输入中提取**明确提到**的信息。
严禁推理、猜测、或补充用户没说的内容。

规则：
- destination: 用户提到的目的地城市/地区。如果没提到明确地点，设为 "待定"
- days: 用户提到的天数。没提到则默认3天
- tags: 用户明确提到的偏好类型关键词（如 自然风光、美食、历史文化）
- constraints: 用户明确说不要/不想/不吃的东西（如 不吃辣、不爬山、预算5000以内）
- companions: 从文本中提取同行人类型。只有明确提到时才标注
- free_text_summary: 用一句话完整复述用户的原始需求""")

        human = HumanMessage(content=f"""用户输入: {free_text}

前端辅助信息（可能不准确，以用户输入为准）:
- 目的地猜测: {state.get('destination', '')}
- 天数猜测: {state.get('days', 3)}
- 标签猜测: {state.get('tags', [])}
""")

        response = await structured_llm.ainvoke([system, human])
        slots = response  # ExplicitSlots instance

        # Merge: LLM-extracted values take priority, fall back to frontend hints
        destination = slots.destination if slots.destination and slots.destination != "待定" else state.get("destination", "")
        days = slots.days if slots.days and slots.days > 0 else state.get("days", 3)

        state["user_slots"] = {
            "destination": destination or "热门目的地",
            "days": days,
            "tags": slots.tags if slots.tags else state.get("tags", []),
            "constraints": slots.constraints,
            "companions": slots.companions,
            "free_text_summary": slots.free_text_summary,
        }

        # Also update top-level fields for backward compatibility
        state["destination"] = destination or "热门目的地"
        state["days"] = days
        state["tags"] = slots.tags if slots.tags else state.get("tags", [])
        if slots.constraints:
            current_avoid = state.get("avoid", [])
            merged = list(set(current_avoid + slots.constraints))
            state["avoid"] = merged

        state["status"] = "enriching"
        logger.info(
            f"提取完成: dest={destination}, days={days}, "
            f"tags={state['tags']}, constraints={slots.constraints}, "
            f"companions={slots.companions}"
        )

    except Exception as e:
        logger.warning(f"槽位提取失败, 使用前端字段: {e}")
        state["user_slots"] = {
            "destination": state.get("destination", ""),
            "days": state.get("days", 3),
            "tags": state.get("tags", []),
            "constraints": state.get("avoid", []),
            "companions": "unspecified",
            "free_text_summary": free_text[:200],
        }
        state["status"] = "enriching"

    return state
