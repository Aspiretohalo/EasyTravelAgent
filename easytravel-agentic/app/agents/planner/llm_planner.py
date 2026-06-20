"""LLM-based planner — original strategy that delegates entirely to the LLM.

Moved from app/agents/nodes/planning.py.  The standalone planning_node()
wrapper in that file continues to work for backward compatibility.
"""

import json
import logging
import asyncio
from langchain_core.messages import SystemMessage, HumanMessage

from app.agents.state import AgentState
from app.agents.planner.base import PlannerStrategy
from app.services.llm_factory import create_strong_llm
from app.tools.geocoding import geocode

logger = logging.getLogger("easytravel.llm_planner")


def _try_fix_json(text: str) -> str | None:
    """Attempt to repair malformed JSON from LLM output."""
    import re
    fixed = re.sub(r',(\s*[}\]])', r'\1', text)
    open_braces = fixed.count('{') - fixed.count('}')
    open_brackets = fixed.count('[') - fixed.count(']')
    if open_braces > 0 or open_brackets > 0:
        fixed = fixed.rstrip()
        if fixed.endswith(','):
            fixed = fixed[:-1]
        fixed += ']' * open_brackets + '}' * open_braces
    if fixed != text:
        return fixed
    return None


def _build_profile_context(state: AgentState) -> str:
    """Build rich profile context string from state."""
    destination = state.get("destination", "")
    days = state.get("days", 1)
    profile = state.get("user_profile", {})
    tags = state.get("tags", [])
    avoid = state.get("avoid", [])
    feedback = state.get("feedback", "")

    profile_parts = [f"行程目的地: {destination}", f"天数: {days}天"]

    if profile.get("traveller_summary"):
        profile_parts.append(f"旅客画像: {profile['traveller_summary']}")

    if profile.get("pace"):
        pace_labels = {"relaxed": "轻松（每天不超过4个景点）", "moderate": "适中（每天3-5个景点）", "intensive": "紧凑（充分利用时间）"}
        profile_parts.append(f"节奏偏好: {pace_labels.get(profile['pace'], profile['pace'])}")

    if profile.get("trip_vibe"):
        vibe_labels = {
            "cultural": "侧重历史文化体验", "nature": "侧重自然风光",
            "foodie": "侧重美食体验", "relaxation": "侧重休闲放松",
            "adventure": "侧重户外探险", "romantic": "侧重浪漫氛围",
            "balanced": "各方面均衡",
        }
        profile_parts.append(f"行程风格: {vibe_labels.get(profile['trip_vibe'], profile['trip_vibe'])}")

    if profile.get("meal_preferences"):
        profile_parts.append(f"饮食偏好: {', '.join(profile['meal_preferences'])}")

    if profile.get("budget_level") and profile["budget_level"] != "unspecified":
        budget_labels = {"budget": "预算有限", "moderate": "中等预算", "luxury": "高端享受"}
        profile_parts.append(f"预算水平: {budget_labels.get(profile['budget_level'], profile['budget_level'])}")

    travel_month = state.get("travel_month")
    if travel_month and 1 <= travel_month <= 12:
        season_labels = {3: "春季(3-5月)", 4: "春季(3-5月)", 5: "春季(3-5月)",
                         6: "夏季(6-8月)", 7: "夏季(6-8月)", 8: "夏季(6-8月)",
                         9: "秋季(9-11月)", 10: "秋季(9-11月)", 11: "秋季(9-11月)",
                         12: "冬季(12-2月)", 1: "冬季(12-2月)", 2: "冬季(12-2月)"}
        profile_parts.append(f"出行季节: {season_labels.get(travel_month, f'{travel_month}月')}")

    if profile.get("hidden_constraints"):
        profile_parts.append(f"隐性约束: {', '.join(profile['hidden_constraints'])}")

    if profile.get("accessibility_needed"):
        profile_parts.append("需要无障碍设施（轮椅/婴儿车友好）")

    if tags:
        profile_parts.append(f"偏好标签: {', '.join(tags)}")
    if avoid:
        profile_parts.append(f"明确避讳: {', '.join(avoid)}")
    if feedback:
        profile_parts.append(f"用户反馈: {feedback}")

    return "\n".join(profile_parts)


def _get_pace_constraints(profile: dict) -> tuple[int, int, int]:
    """Return (max_hours, max_spots, min_spots) based on pace preference."""
    max_hours, max_spots, min_spots = 10, 5, 3
    if profile.get("pace") == "relaxed":
        max_hours, max_spots, min_spots = 7, 4, 2
    elif profile.get("pace") == "intensive":
        max_hours, max_spots, min_spots = 12, 6, 3
    return max_hours, max_spots, min_spots


class LLMPlanner(PlannerStrategy):
    """Original LLM-based planner — moved from planning_node()."""

    async def plan(self, state: AgentState) -> AgentState:
        llm = create_strong_llm()

        destination = state.get("destination", "")
        days = state.get("days", 1)
        profile = state.get("user_profile", {})
        search_results = state.get("search_results", [])

        profile_context = _build_profile_context(state)
        max_hours, max_spots, min_spots = _get_pace_constraints(profile)

        search_context = "\n".join([r.get("result", "")[:1500] for r in search_results])

        system = SystemMessage(content=f"""你是资深旅行规划师。根据用户画像和搜索信息规划{days}天行程。

用户画像:
{profile_context}

约束规则：
1. 每天总活动时间不超过{max_hours}小时（含交通）
2. 相邻景点间通勤时间不超过1小时
3. 每天安排{min_spots}-{max_spots}个景点，含午餐和晚餐时间
4. 严格遵守用户的饮食偏好、隐性约束和避讳
5. 如需无障碍设施，优先选择有电梯/坡道的场所
6. 如用户偏好轻松节奏，安排充足的休息时间和合适的休息点
7. 考虑景点开放时间和最佳游览时段

输出JSON格式：
{{
  "outline": {{"title": "行程标题", "highlights": ["亮点1", "亮点2"]}},
  "days": [
    {{
      "day_index": 1,
      "date_label": "Day 1",
      "theme": "当日主题",
      "spots": [
        {{"name": "景点名", "start_time": "09:00", "end_time": "11:30", "duration_minutes": 150, "notes": "游览建议"}}
      ]
    }}
  ],
  "pitfalls": [
    {{"spot_name": "景点名", "warning": "避坑提醒", "tip": "实用建议", "severity": "high"}}
  ]
}}

pitfalls根据搜索结果中真实评论，为每个景点提供1-2条避坑指南，severity为high/medium/low。""")

        human = HumanMessage(content=(
            f"请为 {destination} 规划 {days} 天行程。\n\n"
            f"用户画像:\n{profile_context}\n\n"
            f"搜索信息:\n{search_context}"
        ))

        try:
            logger.info(f"开始LLM规划 {days}天行程 (pace={profile.get('pace')}, vibe={profile.get('trip_vibe')})...")
            response = await llm.ainvoke([system, human])
            content = response.content.strip()
            logger.info(f"LLM响应长度: {len(content)} 字符")

            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()

            plan = json.loads(content)
            state["outline"] = plan.get("outline", {})
            state["day_plans"] = plan.get("days", [])
            state["routes"] = plan.get("routes", [])
            state["active_route_index"] = 0
            state["pitfalls"] = plan.get("pitfalls", [])
            state["candidate_spots"] = []

            # Collect all spots across all days for geocoding
            all_spot_names: set[str] = set()
            for day in state["day_plans"]:
                for spot in day.get("spots", []):
                    all_spot_names.add(spot["name"])
                    state["candidate_spots"].append({
                        "name": spot["name"],
                        "day": day["day_index"],
                    })

            # Geocode all spots in parallel
            spot_names = list(all_spot_names)
            geocode_tasks = [geocode.ainvoke({"address": f"{destination} {name}"}) for name in spot_names]
            geocode_results = await asyncio.gather(*geocode_tasks, return_exceptions=True)

            geocode_map: dict[str, tuple[float, float]] = {}
            for name, result in zip(spot_names, geocode_results):
                try:
                    if isinstance(result, str):
                        data = json.loads(result)
                        lng = data.get("lng", 0)
                        lat = data.get("lat", 0)
                        if lng and lat:
                            geocode_map[name] = (lng, lat)
                except Exception:
                    pass

            for day in state["day_plans"]:
                for spot in day.get("spots", []):
                    if spot["name"] in geocode_map:
                        spot["lng"] = geocode_map[spot["name"]][0]
                        spot["lat"] = geocode_map[spot["name"]][1]

            logger.info(f"地理编码完成: {len(geocode_map)}/{len(spot_names)} 个景点已定位")

            state["status"] = "auditing"
            logger.info(f"规划完成: {len(state['day_plans'])}天, {len(state['candidate_spots'])}个景点")

        except json.JSONDecodeError as e:
            logger.error(f"JSON解析失败, 尝试修复: {e}")
            fixed = _try_fix_json(content)
            if fixed:
                try:
                    plan = json.loads(fixed)
                    state["outline"] = plan.get("outline", {})
                    state["day_plans"] = plan.get("days", [])
                    state["routes"] = plan.get("routes", [])
                    state["active_route_index"] = 0
                    state["pitfalls"] = plan.get("pitfalls", [])
                    state["status"] = "planning_repaired"
                    logger.warning("JSON修复成功")
                    return state
                except json.JSONDecodeError:
                    logger.error("JSON修复后仍无法解析")
            state["outline"] = {}
            state["day_plans"] = []
            state["routes"] = []
            state["pitfalls"] = []
            state["error_message"] = f"LLM返回格式异常: {str(e)[:200]}"
            state["status"] = "error"
        except Exception as e:
            logger.error(f"规划失败: {e}", exc_info=True)
            state["outline"] = state.get("outline") or {}
            state["day_plans"] = state.get("day_plans") or []
            state["routes"] = state.get("routes") or []
            state["pitfalls"] = state.get("pitfalls") or []
            state["error_message"] = f"Planning failed: {e}"
            state["status"] = "error"

        return state
