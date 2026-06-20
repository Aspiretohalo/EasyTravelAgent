"""GeoPlanner — itinerary builder driven by geographic proximity and real routing.

Replaces LLM spatial decisions with:
1. Extract candidate spot names from search results
2. Parallel geocode → (name, lng, lat)
3. Greedy geographic clustering by day
4. Intra-day TSP ordering validated by Amap routing API
5. Light LLM pass for enrichment only (notes, themes, highlights, pitfalls)
"""

import json
import logging
import math
import re
import asyncio
from langchain_core.messages import SystemMessage, HumanMessage

from app.agents.state import AgentState
from app.agents.planner.base import PlannerStrategy
from app.config import settings
from app.agents.schemas import SpotNames
from app.services.llm_factory import create_strong_llm, create_light_llm
from app.tools.geocoding import geocode
from app.tools.routing import get_route

logger = logging.getLogger("easytravel.geo_planner")

# ── spot name extraction ─────────────────────────────────────────────


def _extract_spot_names_fallback(search_results: list[dict], destination: str) -> list[str]:
    """Regex-based fallback when LLM NER fails."""

    _SPOT_SUFFIXES = (
        "公园", "山", "寺", "庙", "塔", "湖", "海", "河", "园", "林", "街", "巷", "城",
        "广场", "博物馆", "纪念馆", "故居", "书院", "遗址", "古城", "古镇", "村", "岛", "屿",
        "峰", "岭", "洞", "窟", "瀑布", "温泉", "峡谷", "草原", "沙漠", "湿地", "保护区",
        "景区", "风景区", "名胜区", "步行街", "美食街", "夜市", "大厦", "大楼", "中心",
        "商场", "购物中心", "大学", "学院", "乐园", "宋城", "小镇",
    )

    _CN_WORD = re.compile(
        rf'[\u4e00-\u9fffA-Za-z0-9·]{{1,24}}(?:{"|".join(map(re.escape, _SPOT_SUFFIXES))})'
    )

    _DESCRIPTION_SPLITTER = re.compile(
        r"(?:是一座|是一个|是中国|位于|坐落|以.+?为主题|拥有|被誉为|开放时间|门票|地址|电话|推荐|攻略|，|。|；|、|\s)"
    )

    _NON_NAME_MARKERS = (
        "这里", "您", "可以", "大量", "一体", "俯瞰", "远处", "壮丽", "保留", "国家级",
        "老房子", "江景", "文化湿地", "农耕湿地", "旅游景点", "景点之一", "特色",
        "携程", "旅游网", "提供", "旅游线路", "线路", "攻略", "酒店", "门票", "预订",
        "自由行", "跟团游", "评价", "点评", "价格", "开放时间",
        "方便", "短距离", "出行", "游览", "参观", "前往", "周边", "附近",
        "是", "为", "于", "到", "了", "的", "和", "与",
    )

    _LEADING_NOISE_SPLITTER = re.compile(
        r"(?:游览|参观|前往|打卡|逛|去|到|经过|靠近|方便在|方便|出行或游览)"
    )

    _ADDRESS_MARKERS = ("省", "市", "区", "县", "镇", "街道")

    def _clean_spot_name(name: str) -> str:
        """Keep only the place name, never a descriptive sentence."""
        cleaned = _DESCRIPTION_SPLITTER.split(name.strip())[0]
        if _LEADING_NOISE_SPLITTER.search(cleaned):
            cleaned = _LEADING_NOISE_SPLITTER.split(cleaned)[-1]
        cleaned = cleaned.strip(" -_:：,，.。;；（）()[]【】")
        if destination and cleaned.startswith(destination) and len(cleaned) > len(destination) + 1:
            return cleaned
        return cleaned

    def _split_concatenated_spots(name: str) -> list[str]:
        """Split strings like '杭州武林广场浙江工业大学' into separate POI names."""
        pieces: list[str] = []
        remaining = name
        while remaining:
            best_end = None
            for suffix in sorted(_SPOT_SUFFIXES, key=len, reverse=True):
                idx = remaining.find(suffix)
                if idx >= 1:
                    end = idx + len(suffix)
                    if best_end is None or end < best_end:
                        best_end = end
            if best_end is None:
                break
            piece = remaining[:best_end]
            if len(piece) >= 2:
                pieces.append(piece)
            remaining = remaining[best_end:]
        return pieces or [name]

    def _looks_like_address(name: str) -> bool:
        marker_count = sum(1 for marker in _ADDRESS_MARKERS if marker in name)
        return marker_count >= 3

    seen: set[str] = set()
    names: list[str] = []

    for r in search_results:
        text = r.get("result", "")
        matches = _CN_WORD.findall(text)
        for raw_match in matches:
            if any(marker in raw_match for marker in _NON_NAME_MARKERS):
                continue
            raw_match = _clean_spot_name(raw_match)
            for m in _split_concatenated_spots(raw_match):
                m = _clean_spot_name(m)
                if len(m) < 2 or m in seen:
                    continue
                if len(m) > 18:
                    continue
                if any(ch.isdigit() for ch in m):
                    continue
                if any(marker in m for marker in _NON_NAME_MARKERS):
                    continue
                if _looks_like_address(m):
                    continue
                if m in ("地址", "电话", "时间", "门票", "交通", "简介", "攻略", "推荐", "点评",
                         "开放时间", "景点", "酒店", "餐厅", "美食", "购物", "广场", "中心"):
                    continue
                seen.add(m)
                names.append(m)

    # Deduplicate substrings (e.g. "西湖" vs "西湖风景区")
    deduped: list[str] = []
    for n in sorted(names, key=len, reverse=True):
        if not any(n in d for d in deduped):
            deduped.append(n)

    logger.info(f"从搜索结果提取到 {len(deduped)} 个候选景点名 (fallback)")
    return deduped[:settings.OPTIMIZER_MAX_CANDIDATES]


async def _extract_spot_names(search_results: list[dict], destination: str) -> list[str]:
    """Extract candidate Chinese place names from search result text using LLM NER.

    Falls back to regex-based extraction if the LLM call fails.
    """
    # Build combined prompt from search results
    texts: list[str] = []
    for r in search_results[:10]:
        text = r.get("result", "")[:500]
        if text.strip():
            texts.append(text)

    if not texts:
        logger.warning("No search result text available for NER extraction")
        return []

    combined_text = "\n---\n".join(texts)

    try:
        llm = create_strong_llm(temperature=0.1).with_structured_output(SpotNames)

        system = SystemMessage(content="""你是一个中文命名实体识别专家。从以下旅游搜索结果的文本中，提取出真实的旅游景点、地标、名胜古迹、自然景观等地点名称。

规则：
1. 只提取具体的地点/景点名称，不要提取描述性文字、广告语、攻略建议等
2. 不要提取行政区划名称（如"西湖区"中的"区"），但景点本身（如"西湖"）要提取
3. 不要提取"酒店"、"餐厅"、"购物中心"等商业场所，除非它们是知名景点
4. 每个名称长度应在2-18个字符之间
5. 只返回真实存在的地点名称""")

        human = HumanMessage(content=f"目的地: {destination}\n\n搜索结果:\n{combined_text}")

        result: SpotNames = await llm.ainvoke([system, human])
        names = result.spots
        logger.info(f"LLM NER提取到 {len(names)} 个候选景点名")
    except Exception as e:
        logger.warning(f"LLM NER extraction failed, falling back to regex: {e}")
        names = _extract_spot_names_fallback(search_results, destination)

    # Post-process: deduplicate, filter by length, cap
    seen: set[str] = set()
    processed: list[str] = []
    for name in names:
        name = name.strip()
        if len(name) < 2 or len(name) > 18:
            continue
        if name in seen:
            continue
        seen.add(name)
        processed.append(name)

    return processed[:settings.OPTIMIZER_MAX_CANDIDATES]


def _haversine_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Haversine distance in km between two (lng, lat) points."""
    lon1, lat1 = math.radians(a[0]), math.radians(a[1])
    lon2, lat2 = math.radians(b[0]), math.radians(b[1])
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    a_val = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 6371.0 * 2 * math.atan2(math.sqrt(a_val), math.sqrt(1 - a_val))


def _geographic_center(spots: list[dict]) -> tuple[float, float]:
    """Compute the geographic center (mean lng, mean lat)."""
    if not spots:
        return (0.0, 0.0)
    lngs = [s["lng"] for s in spots]
    lats = [s["lat"] for s in spots]
    return (sum(lngs) / len(lngs), sum(lats) / len(lats))


def _cluster_by_distance(spots: list[dict], num_clusters: int) -> list[list[dict]]:
    """Greedy geographic clustering: assign nearest unassigned spots to each day."""
    if num_clusters <= 0:
        return [list(spots)]

    remaining = list(spots)
    clusters: list[list[dict]] = [[] for _ in range(num_clusters)]

    # Seed: pick the spot furthest from center as first cluster seed
    center = _geographic_center(remaining)
    remaining.sort(key=lambda s: _haversine_km(center, (s["lng"], s["lat"])), reverse=True)

    # Round-robin assignment: assign nearest spots to each cluster
    for i in range(num_clusters):
        if remaining:
            clusters[i].append(remaining.pop(0))

    # Greedy: for each remaining spot, assign to nearest cluster
    for spot in remaining:
        best_cluster = 0
        best_dist = float("inf")
        for i, cluster in enumerate(clusters):
            if not cluster:
                continue
            cc = _geographic_center(cluster)
            d = _haversine_km(cc, (spot["lng"], spot["lat"]))
            if d < best_dist:
                best_dist = d
                best_cluster = i
        clusters[best_cluster].append(spot)

    return clusters


def _tsp_order(spots: list[dict]) -> list[dict]:
    """Greedy nearest-neighbour TSP ordering within a single day."""
    if len(spots) <= 1:
        return list(spots)

    ordered: list[dict] = [spots[0]]
    remaining = list(spots[1:])

    while remaining:
        last = ordered[-1]
        best_idx = 0
        best_dist = float("inf")
        for i, s in enumerate(remaining):
            d = _haversine_km((last["lng"], last["lat"]), (s["lng"], s["lat"]))
            if d < best_dist:
                best_dist = d
                best_idx = i
        ordered.append(remaining.pop(best_idx))

    return ordered


# ── main planner ─────────────────────────────────────────────────────

class GeoPlanner(PlannerStrategy):
    """Geography-first planner using Amap routing for real-world constraints."""

    async def plan(self, state: AgentState) -> AgentState:
        destination = state.get("destination", "")
        days = state.get("days", 1)
        profile = state.get("user_profile", {})
        search_results = state.get("search_results", [])

        # 1. Extract candidate spot names from search results
        names = await _extract_spot_names(search_results, destination)
        if not names:
            state["error_message"] = "No candidate spots extracted from search results"
            state["status"] = "error"
            state["day_plans"] = []
            state["outline"] = {}
            return state

        # 2. Parallel geocode all candidates
        logger.info(f"GeoPlanner: geocoding {len(names)} candidate spots...")
        geocode_tasks = [geocode.ainvoke({"address": f"{destination} {name}"}) for name in names]
        geocode_results = await asyncio.gather(*geocode_tasks, return_exceptions=True)

        spots_with_coords: list[dict] = []
        for name, result in zip(names, geocode_results):
            try:
                if isinstance(result, str):
                    data = json.loads(result)
                    lng = data.get("lng", 0)
                    lat = data.get("lat", 0)
                    if lng and lat:
                        spots_with_coords.append({"name": name, "lng": lng, "lat": lat})
            except Exception:
                pass

        logger.info(f"GeoPlanner: {len(spots_with_coords)}/{len(names)} spots geocoded successfully")

        if len(spots_with_coords) < days:
            logger.warning(f"Only {len(spots_with_coords)} spots for {days} days — adjusting days")
            days = max(1, len(spots_with_coords))

        # 3. Calculate pace constraints
        _, max_spots, min_spots = 5, 5, 3  # defaults
        if profile.get("pace") == "relaxed":
            max_spots, min_spots = 4, 2
        elif profile.get("pace") == "intensive":
            max_spots, min_spots = 6, 3

        # 4. Cluster spots into days
        clusters = _cluster_by_distance(spots_with_coords, days)

        # Rebalance: limit each cluster to max_spots
        overflow: list[dict] = []
        for i, cluster in enumerate(clusters):
            if len(cluster) > max_spots:
                # Sort by distance from center, keep closest max_spots
                cc = _geographic_center(cluster)
                cluster.sort(key=lambda s: _haversine_km(cc, (s["lng"], s["lat"])))
                overflow.extend(cluster[max_spots:])
                clusters[i] = cluster[:max_spots]

        # Distribute overflow to days with room
        for spot in overflow:
            for cluster in clusters:
                if len(cluster) < max_spots:
                    cluster.append(spot)
                    break

        # 5. Intra-day TSP ordering with routing validation
        day_plans: list[dict] = []
        all_pitfalls: list[dict] = []

        start_times = ["09:00", "09:00", "09:00", "09:30", "09:30", "10:00"]
        end_times = ["17:00", "17:00", "17:00", "17:30", "17:30", "18:00"]

        for day_idx, cluster in enumerate(clusters):
            if not cluster:
                continue

            ordered = _tsp_order(cluster)

            # Validate routing between consecutive spots
            spots_for_day: list[dict] = []
            prev = None
            for i, spot in enumerate(ordered):
                if prev:
                    try:
                        route_result = await get_route.ainvoke({
                            "origin": prev["name"],
                            "destination": spot["name"],
                        })
                        route_data = json.loads(route_result)
                        commute_min = route_data.get("duration_min", 60)
                        commute_km = route_data.get("distance_km", 50)

                        if commute_min > 60 and i > 0:
                            logger.warning(
                                f"Spot {spot['name']} too far from {prev['name']} "
                                f"({commute_min}min, {commute_km}km) — skipping"
                            )
                            continue
                    except Exception:
                        pass  # routing failed, still include the spot

                start_h = 9 + i * 2
                start_m = 0 if i == 0 else 30
                end_h = start_h + 1 + (1 if i < len(ordered) - 1 else 2)
                start_str = f"{start_h:02d}:{start_m:02d}"
                end_str = f"{min(end_h, 20):02d}:00"

                spots_for_day.append({
                    "name": spot["name"],
                    "lng": spot["lng"],
                    "lat": spot["lat"],
                    "start_time": start_str,
                    "end_time": end_str,
                    "duration_minutes": 120,
                    "notes": "",
                })
                prev = spot

            if spots_for_day:
                day_plans.append({
                    "day_index": day_idx + 1,
                    "date_label": f"Day {day_idx + 1}",
                    "theme": "",
                    "spots": spots_for_day,
                })

        # 6. Light LLM pass for enrichment
        if day_plans:
            try:
                enriched = await self._enrich_with_llm(state, day_plans)
                if enriched:
                    day_plans = enriched.get("days", day_plans)
                    state["outline"] = enriched.get("outline", {})
                    all_pitfalls = enriched.get("pitfalls", [])
            except Exception as e:
                logger.warning(f"LLM enrichment failed (non-fatal): {e}")

        state["day_plans"] = day_plans
        state["routes"] = []
        state["active_route_index"] = 0
        state["pitfalls"] = all_pitfalls
        state["candidate_spots"] = []

        n_spots = sum(len(d.get("spots", [])) for d in day_plans)
        logger.info(f"GeoPlanner完成: {len(day_plans)}天, {n_spots}个景点")
        state["status"] = "auditing"

        return state

    async def _enrich_with_llm(self, state: AgentState, day_plans: list[dict]) -> dict | None:
        """Use a light LLM call to add themes, highlights, notes, and pitfalls."""
        from app.agents.planner.llm_planner import _build_profile_context

        destination = state.get("destination", "")
        days = state.get("days", 1)
        profile_context = _build_profile_context(state)

        # Build a compact summary for the LLM
        days_summary = []
        for d in day_plans:
            spot_names = [s["name"] for s in d.get("spots", [])]
            days_summary.append(f"  Day {d['day_index']}: {', '.join(spot_names)}")

        system = SystemMessage(content=f"""你是资深旅行规划师。以下是已经按地理聚类排好的{days}天行程，请为其补充以下内容：

1. 为每天添加 theme（主题，如"西湖文化游"）
2. 为每个景点添加 notes（简短游览建议，20字以内）
3. 为整个行程添加 outline（title + 3条 highlights）
4. 为每个景点添加 1 条 pitfalls（避坑提示）

输出JSON格式：
{{
  "outline": {{"title": "行程标题", "highlights": ["亮点1", "亮点2", "亮点3"]}},
  "days": [
    {{
      "day_index": 1,
      "theme": "当日主题",
      "spots": [
        {{"name": "景点名", "notes": "游览建议"}}
      ]
    }}
  ],
  "pitfalls": [
    {{"spot_name": "景点名", "warning": "避坑提醒", "tip": "实用建议", "severity": "medium"}}
  ]
}}

只输出JSON，不要其他内容。""")

        human = HumanMessage(content=f"""目的地: {destination}
用户画像:
{profile_context}

按地理聚类排好的行程:
{chr(10).join(days_summary)}""")

        llm = create_light_llm(temperature=0.3)
        response = await llm.ainvoke([system, human])
        content = response.content.strip()

        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()

        enriched = json.loads(content)

        # Merge enriched data back into geographic day_plans
        enriched_days = enriched.get("days", [])
        for i, day in enumerate(day_plans):
            if i < len(enriched_days):
                day["theme"] = enriched_days[i].get("theme", day.get("theme", ""))
                enriched_spots = {s["name"]: s for s in enriched_days[i].get("spots", [])}
                for spot in day.get("spots", []):
                    es = enriched_spots.get(spot["name"], {})
                    spot["notes"] = es.get("notes", spot.get("notes", ""))

        return {
            "outline": enriched.get("outline", {}),
            "days": day_plans,
            "pitfalls": enriched.get("pitfalls", []),
        }
