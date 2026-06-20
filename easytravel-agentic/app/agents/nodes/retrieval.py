"""Retrieval node — multi-query search driven by enriched profile.

Generates diverse search queries from the user's enriched profile
(search_themes + destination), then fires all searches in parallel
across SerpAPI and Bocha engines.
"""

import logging
import asyncio

from app.agents.state import AgentState
from app.tools.web_search import web_search
from app.tools.bocha_search import bocha_search

logger = logging.getLogger("easytravel.retrieval")


def _get_seasonal_keywords(month: int) -> str:
    """Return seasonal search keywords based on travel month (FR2.5)."""
    if 3 <= month <= 5:
        return "赏花 踏青 春季"
    elif 6 <= month <= 8:
        return "避暑 水上乐园 夏季"
    elif 9 <= month <= 11:
        return "赏枫 红叶 秋季"
    else:
        return "滑雪 温泉 冬季"


async def retrieval_node(state: AgentState) -> AgentState:
    destination = state.get("destination", "")
    profile = state.get("user_profile", {})

    # Build search queries from enriched profile themes
    search_themes = profile.get("search_themes", [])
    if not search_themes:
        # Fallback: use tags
        tags = state.get("tags", [])
        search_themes = tags if tags else ["热门景点"]

    # Generate queries: one per theme, plus a general one
    queries = [f"{destination} {theme}" for theme in search_themes]
    general_query = f"{destination} 旅游攻略 景点推荐"
    if general_query not in queries:
        queries.insert(0, general_query)

    # Add constraint-aware queries if available
    explicit_tags = profile.get("explicit_tags", [])
    if explicit_tags:
        tag_query = f"{destination} {' '.join(explicit_tags)} 推荐"
        if tag_query not in queries:
            queries.append(tag_query)

    meal_prefs = profile.get("meal_preferences", [])
    if meal_prefs:
        meal_query = f"{destination} {' '.join(meal_prefs)} 餐厅"
        queries.append(meal_query)

    # OTA platform targeted queries (FR2.2)
    ota_query = f"{destination} 携程攻略 美团 去哪儿"
    queries.append(ota_query)

    # Social platform targeted queries (FR2.3)
    social_query = f"{destination} 小红书推荐 抖音"
    queries.append(social_query)

    # Seasonal awareness queries (FR2.5)
    travel_month = state.get("travel_month")
    if travel_month and 1 <= travel_month <= 12:
        seasonal_kw = _get_seasonal_keywords(travel_month)
        queries.append(f"{destination} {seasonal_kw}")
        queries.append(f"{destination} {travel_month}月 旅游攻略")
        # Crowd + weather queries (FR2.8, FR2.9)
        queries.append(f"{destination} {travel_month}月 天气 穿衣指南")
        queries.append(f"{destination} {travel_month}月 人多 拥挤 排队")

    # Limit to avoid excessive API calls (raised from 6 to 10 for platform coverage)
    queries = queries[:10]

    logger.info(f"检索查询 ({len(queries)}路): {queries}")

    search_results: list[dict] = []

    async def do_search(name: str, coro, query: str):
        try:
            logger.info(f"[{name}] 搜索: {query[:80]}")
            result = await coro
            logger.info(f"[{name}] 完成, {len(result)} 字符")
            return {"query": query, "result": result, "source": name}
        except Exception as e:
            logger.warning(f"[{name}] 失败: {e}")
            return {"query": query, "result": f"Search failed: {e}", "source": f"{name}_error"}

    # Fire all queries in parallel across both engines
    tasks = []
    for q in queries:
        tasks.append(do_search("serpapi", web_search.ainvoke({"query": q}), q))
        tasks.append(do_search("bocha", bocha_search.ainvoke({"query": q}), q))

    results = await asyncio.gather(*tasks)
    search_results.extend(results)

    state["search_results"] = search_results
    state["status"] = "planning"
    return state
