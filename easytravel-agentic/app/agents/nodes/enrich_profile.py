"""Stage 2: Enrich profile with implicit inference.

Takes explicit slots and applies common-sense reasoning:
- "带父母" → pace: relaxed, accessibility: true, meal: 清淡
- "亲子游" → pace: relaxed, crowd: tolerant, accessibility: true
- "蜜月" → vibe: romantic, budget: luxury, crowd: low
"""

import logging
from langchain_core.messages import SystemMessage, HumanMessage

from app.agents.state import AgentState
from app.agents.schemas import EnrichedProfile
from app.services.llm_factory import create_light_llm

logger = logging.getLogger("easytravel.enrich_profile")

# Common-sense inference rules as few-shot examples
INFERENCE_EXAMPLES = """
示例1:
  输入: {companions: "family_elders", tags: ["自然风光"], constraints: ["不吃辣"]}
  输出: {pace: "relaxed", accessibility_needed: true, meal_preferences: ["清淡","当地特色"],
         crowd_tolerance: "low", budget_level: "unspecified", trip_vibe: "nature",
         hidden_constraints: ["避免长时间步行","需要休息点","避开高温时段"],
         traveller_summary: "带父母出行，偏好自然风光，需要轻松节奏和无障碍设施，饮食清淡不辣",
         search_themes: ["适合老人","平路好走","自然风光","清淡餐厅","无障碍景点"]}

示例2:
  输入: {companions: "family_kids", tags: ["亲子游乐","户外运动"]}
  输出: {pace: "moderate", accessibility_needed: true, meal_preferences: ["儿童友好","卫生干净"],
         crowd_tolerance: "medium", budget_level: "unspecified", trip_vibe: "adventure",
         hidden_constraints: ["需要亲子设施","避开危险项目","备选室内活动"],
         traveller_summary: "亲子出行，喜欢户外和游乐，需要安全友好的环境和儿童设施",
         search_themes: ["亲子乐园","动物园","海洋馆","儿童友好餐厅","户外公园"]}

示例3:
  输入: {companions: "couple", tags: ["浪漫约会","美食探店"]}
  输出: {pace: "moderate", accessibility_needed: false, meal_preferences: ["精致餐厅","当地美食","浪漫晚餐"],
         crowd_tolerance: "low", budget_level: "moderate", trip_vibe: "romantic",
         hidden_constraints: ["避开嘈杂环境","偏好氛围好的场所"],
         traveller_summary: "情侣出行，追求浪漫体验和美食，偏好精致氛围",
         search_themes: ["浪漫餐厅","网红打卡","夜景","特色美食","情侣景点"]}

示例4:
  输入: {companions: "solo", tags: ["户外运动","小众秘境"], constraints: ["预算3000以内"]}
  输出: {pace: "intensive", accessibility_needed: false, meal_preferences: ["当地小吃","性价比高"],
         crowd_tolerance: "high", budget_level: "budget", trip_vibe: "adventure",
         hidden_constraints: ["公共交通优先","青旅或民宿","免费景点优先"],
         traveller_summary: "独自出行，预算有限，热爱户外和小众探索，不在意拥挤",
         search_themes: ["免费景点","青旅推荐","当地小吃","徒步路线","小众打卡"]}
"""


async def enrich_profile(state: AgentState) -> AgentState:
    """Infer implicit preferences from explicit slots."""
    slots = state.get("user_slots", {})
    if not slots:
        logger.warning("无 user_slots, 跳过 enrich")
        state["user_profile"] = _default_profile(state)
        state["status"] = "retrieving"
        return state

    logger.info(f"推理隐式偏好: companions={slots.get('companions')}, tags={slots.get('tags')}")

    try:
        llm = create_light_llm()
        structured_llm = llm.with_structured_output(EnrichedProfile)

        system = SystemMessage(content=f"""你是旅行偏好推理专家。根据用户的显式信息推理隐式需求。

{INFERENCE_EXAMPLES}

规则：
- 基于生活常识推理，不要凭空想象
- hidden_constraints 是用户没明说但合理推断的约束
- search_themes 是为搜索引擎准备的短关键词（3-5个），帮助找到匹配的景点/餐厅/住宿""")

        travel_month = state.get("travel_month")
        month_info = f"\ntravel_month: {travel_month}月" if travel_month else ""

        human = HumanMessage(content=f"""请推理以下用户的隐式偏好:

companions: {slots.get('companions', 'unspecified')}
tags: {slots.get('tags', [])}
constraints: {slots.get('constraints', [])}
free_text: {slots.get('free_text_summary', '')}{month_info}
""")
        response = await structured_llm.ainvoke([system, human])
        profile = response  # EnrichedProfile instance

        # Override with explicit frontend values if provided
        explicit_budget = state.get("budget")
        explicit_companions = state.get("companions")

        state["user_profile"] = {
            "pace": profile.pace,
            "accessibility_needed": profile.accessibility_needed,
            "meal_preferences": profile.meal_preferences,
            "crowd_tolerance": profile.crowd_tolerance,
            "budget_level": explicit_budget if explicit_budget else profile.budget_level,
            "trip_vibe": profile.trip_vibe,
            "hidden_constraints": profile.hidden_constraints,
            "traveller_summary": profile.traveller_summary,
            "search_themes": profile.search_themes,
            # Retain explicit slots for downstream nodes
            "explicit_tags": slots.get("tags", []),
            "explicit_constraints": slots.get("constraints", []),
            "companions": explicit_companions if explicit_companions else slots.get("companions", "unspecified"),
        }

        state["status"] = "retrieving"
        logger.info(
            f"推理完成: pace={profile.pace}, vibe={profile.trip_vibe}, "
            f"accessibility={profile.accessibility_needed}, themes={profile.search_themes}"
        )

    except Exception as e:
        logger.warning(f"隐式推理失败, 使用默认值: {e}")
        state["user_profile"] = _default_profile(state)
        state["status"] = "retrieving"

    return state


def _default_profile(state: AgentState) -> dict:
    return {
        "pace": "moderate",
        "accessibility_needed": False,
        "meal_preferences": [],
        "crowd_tolerance": "medium",
        "budget_level": "unspecified",
        "trip_vibe": "balanced",
        "hidden_constraints": [],
        "traveller_summary": f"{state.get('destination', '')} {state.get('days', 3)}天行程",
        "search_themes": state.get("tags", []),
        "explicit_tags": state.get("tags", []),
        "explicit_constraints": state.get("avoid", []),
        "companions": "unspecified",
    }
