import json
import logging
from langchain_core.messages import SystemMessage, HumanMessage

from app.agents.state import AgentState
from app.services.llm_factory import create_light_llm

logger = logging.getLogger("easytravel.audit")

HARD_RULES = {
    "max_daily_hours": 10,
    "max_commute_minutes": 60,
    "min_spots_per_day": 2,
    "max_spots_per_day": 6,
}


async def audit_node(state: AgentState) -> AgentState:
    """Dual-check audit: hard rule validation followed by LLM review.

    Hard rules check structural constraints (spot count, total duration).
    If hard rules pass, an LLM reviews the plan for logical consistency.
    Failed audits trigger a retry loop back to the planning node.
    """
    errors: list[str] = []
    day_plans = state.get("day_plans", [])
    days = state.get("days", 1)

    optimizer_report = state.get("audit_report", {})
    if state.get("strategy") == "optimizer" and optimizer_report.get("status") == "PASS":
        state["audit_errors"] = []
        state["status"] = "complete"
        logger.info("优化器硬规则审核已通过，跳过 LLM 软审核")
        return state

    # ---- Hard Rule Checks ----

    if len(day_plans) != days:
        errors.append(f"天数不匹配: 计划{len(day_plans)}天, 期望{days}天")

    for day in day_plans:
        day_idx = day.get("day_index", "?")
        spots = day.get("spots", [])
        total_duration = sum(s.get("duration_minutes", 0) for s in spots)

        if len(spots) < HARD_RULES["min_spots_per_day"]:
            errors.append(
                f"Day {day_idx}: 景点数量不足 "
                f"(最少{HARD_RULES['min_spots_per_day']}个)"
            )
        if len(spots) > HARD_RULES["max_spots_per_day"]:
            errors.append(
                f"Day {day_idx}: 景点数量过多 "
                f"(最多{HARD_RULES['max_spots_per_day']}个)"
            )
        if total_duration > HARD_RULES["max_daily_hours"] * 60:
            hours = total_duration / 60
            errors.append(
                f"Day {day_idx}: 总时长{hours:.1f}小时, "
                f"超过{HARD_RULES['max_daily_hours']}小时限制"
            )

    # ---- LLM Review (soft check, only for non-optimizer legacy planners) ----
    if not errors and state.get("strategy") != "optimizer":
        try:
            llm = create_light_llm()
            system = SystemMessage(content="审查以下旅行计划是否合理。只回答 PASS 或 REJECT，如果REJECT，说明原因。")
            plan_text = json.dumps(day_plans, ensure_ascii=False)
            human = HumanMessage(content=plan_text)
            response = await llm.ainvoke([system, human])
            if "REJECT" in response.content.upper():
                errors.append(f"LLM审查不通过: {response.content}")
        except Exception:
            # LLM check is soft; if it fails, still pass
            pass

    state["audit_errors"] = errors

    if errors and state.get("retry_count", 0) < 3:
        state["retry_count"] = state.get("retry_count", 0) + 1
        state["status"] = "planning"
        logger.warning(f"审计不通过, 重试 {state['retry_count']}/3: {'; '.join(errors)}")
    elif errors:
        state["status"] = "error"
        state["error_message"] = (
            f"审计失败(已重试{state.get('retry_count', 0)}次): {'; '.join(errors)}"
        )
        logger.error(f"审计最终失败: {state['error_message']}")
    else:
        state["status"] = "complete"
        logger.info("审计通过, 规划完成")

    return state
