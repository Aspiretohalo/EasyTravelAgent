"""OptimizerPlanner — formal route decision strategy.

LLM responsibilities:
- understand preferences before this planner runs
- polish final descriptions after the solver fixes the route

Decision responsibilities:
- geocoded POI normalization
- deterministic POI scoring
- Amap route matrix
- exact multi-day VRP/TOPTW solving
- hard-rule audit before user-facing output
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.planner.base import PlannerStrategy
from app.agents.planner.geo_planner import _extract_spot_names
from app.agents.planner.llm_planner import _build_profile_context
from app.agents.state import AgentState
from app.config import settings
from app.algorithms.route_matrix import build_route_matrix
from app.algorithms.scoring import pace_constraints, score_poi
from app.algorithms.vrp_solver import DAY_START, solve_exact_toptw
from app.services.llm_factory import create_light_llm
from app.tools.geocoding import geocode

logger = logging.getLogger("easytravel.optimizer_planner")


def _minutes_to_time(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def _parse_geocode_result(raw: Any) -> tuple[float, float] | None:
    if not isinstance(raw, str):
        return None
    data = json.loads(raw)
    lng = float(data.get("lng") or 0.0)
    lat = float(data.get("lat") or 0.0)
    if not lng or not lat:
        return None
    return lng, lat


class OptimizerPlanner(PlannerStrategy):
    """Formal planning strategy using a constrained optimizer as route authority."""

    async def plan(self, state: AgentState) -> AgentState:
        destination = state.get("destination", "")
        days = int(state.get("days", 1))
        profile = state.get("user_profile", {})
        tags = state.get("tags", [])
        avoid = state.get("avoid", [])
        search_results = state.get("search_results", [])
        constraints = pace_constraints(profile, tags)

        state["strategy"] = "optimizer"
        state["stream_events"] = state.get("stream_events", [])

        try:
            if not settings.AMAP_API_KEY:
                raise RuntimeError("AMAP_API_KEY 未配置，OptimizerPlanner 无法补全 POI 坐标和构建真实通勤矩阵")

            candidate_names = await _extract_spot_names(search_results, destination)
            explicit_names = self._extract_explicit_must_visits(state)
            names = self._merge_names(explicit_names, candidate_names)
            if len(names) > settings.OPTIMIZER_MAX_CANDIDATES:
                names = explicit_names + [
                    name for name in names
                    if name not in set(explicit_names)
                ][:max(0, settings.OPTIMIZER_MAX_CANDIDATES - len(explicit_names))]
                state["stream_events"].append({
                    "event": "optimization_progress",
                    "message": f"候选 POI 过多，已收紧到 {len(names)} 个进入正式求解",
                    "payload": {
                        "max_candidates": settings.OPTIMIZER_MAX_CANDIDATES,
                        "must_visit_count": len(explicit_names),
                    },
                })
            if not names:
                raise RuntimeError("未检索到可规划的候选 POI")

            state["stream_events"].append({
                "event": "poi_normalize_started",
                "message": f"开始标准化 {len(names)} 个候选 POI",
                "payload": {"candidate_count": len(names)},
            })
            normalized_pois = await self._normalize_pois(state, destination, names, explicit_names)
            if len(normalized_pois) != len(names):
                missing = len(names) - len(normalized_pois)
                logger.warning("OptimizerPlanner dropped %s POIs without coordinates", missing)
            if not normalized_pois:
                raise RuntimeError("候选 POI 坐标补全失败，无法构建真实通勤矩阵")

            scored_pois = []
            for poi in normalized_pois:
                poi["score"] = score_poi(poi, profile, tags, avoid)
                scored_pois.append(poi)

            state["candidate_pois"] = [{"name": name, "source": "retrieval"} for name in names]
            state["normalized_pois"] = normalized_pois
            state["scored_pois"] = scored_pois
            state["stream_events"].append({
                "event": "poi_scoring_done",
                "message": f"POI 打分完成，保留 {len(scored_pois)} 个可定位 POI",
                "payload": {"poi_count": len(scored_pois)},
            })

            state["stream_events"].append({
                "event": "route_matrix_started",
                "message": f"正在构建 {len(scored_pois)}×{len(scored_pois)} 高德真实通勤矩阵",
                "payload": {"poi_count": len(scored_pois), "mode": "driving"},
            })
            route_matrix = await build_route_matrix(scored_pois, destination)
            state["route_matrix"] = route_matrix
            state["stream_events"].append({
                "event": "route_matrix_done",
                "message": "真实通勤矩阵构建完成",
                "payload": {"coord_type": route_matrix["coord_type"]},
            })

            state["stream_events"].append({
                "event": "optimization_started",
                "message": "开始求解多日 VRP/TOPTW 约束优化模型",
                "payload": {
                    "days": days,
                    "max_hours": constraints.max_hours,
                    "max_spots": constraints.max_spots,
                    "max_single_transfer": constraints.max_single_transfer,
                },
            })
            solution = solve_exact_toptw(scored_pois, route_matrix, days, constraints)
            if solution.status != "OPTIMAL":
                state["status"] = "error"
                state["error_message"] = solution.message or "OptimizerPlanner 未找到满足硬约束的路线"
                state["audit_report"] = {"status": solution.status, "errors": [state["error_message"]]}
                state["stream_events"].append({
                    "event": "error",
                    "message": state["error_message"],
                    "payload": {"solver_status": solution.status},
                })
                return state

            day_plans = self._build_day_plans(scored_pois, route_matrix, solution.routes, constraints)
            metrics = self._build_metrics(day_plans, solution, scored_pois)
            audit_report = self._audit(day_plans, scored_pois, constraints, metrics)
            state["day_plans"] = day_plans
            state["metrics"] = metrics
            state["audit_report"] = audit_report
            state["repair_logs"] = []

            if audit_report["status"] != "PASS":
                state["status"] = "error"
                state["error_message"] = "优化器结果未通过硬规则审核: " + "; ".join(
                    err["type"] for err in audit_report["errors"]
                )
                state["audit_errors"] = [err["message"] for err in audit_report["errors"]]
                state["stream_events"].append({
                    "event": "audit_reject",
                    "message": state["error_message"],
                    "payload": audit_report,
                })
                return state

            state["stream_events"].append({
                "event": "audit_pass",
                "message": f"硬规则审核通过，质量评分 {metrics['quality_score']}/100",
                "payload": metrics,
            })

            await self._polish(state)
            state["routes"] = [{
                "style": state.get("outline", {}).get("title", "Optimizer 推荐路线"),
                "tagline": "真实通勤矩阵 + 多日约束优化",
                "outline": state.get("outline", {}),
                "days": state["day_plans"],
                "metrics": metrics,
            }]
            state["active_route_index"] = 0
            state["pitfalls"] = state.get("pitfalls", [])
            state["status"] = "auditing"
            return state

        except Exception as exc:
            logger.error("OptimizerPlanner failed: %s", exc, exc_info=True)
            state["status"] = "error"
            state["error_message"] = str(exc)
            state["day_plans"] = []
            state["outline"] = {}
            return state

    def _extract_explicit_must_visits(self, state: AgentState) -> list[str]:
        slots = state.get("user_slots", {})
        explicit = slots.get("must_visit") or slots.get("must_visits") or []
        if isinstance(explicit, str):
            explicit = [explicit]
        return [str(name).strip() for name in explicit if str(name).strip()]

    def _merge_names(self, first: list[str], second: list[str]) -> list[str]:
        seen = set()
        result = []
        for name in first + second:
            if name and name not in seen:
                seen.add(name)
                result.append(name)
        return result

    async def _normalize_pois(
        self,
        state: AgentState,
        destination: str,
        names: list[str],
        must_names: list[str],
    ) -> list[dict[str, Any]]:
        results = []
        for name in names:
            address = name if name.startswith(destination) else f"{destination} {name}"
            results.append(await geocode.ainvoke({"address": address}))
            state["stream_events"].append({
                "event": "route_matrix_progress",
                "message": f"已完成 POI 坐标校验 {len(results)}/{len(names)}",
                "payload": {"done": len(results), "total": len(names)},
            })
            await asyncio.sleep(settings.AMAP_GEOCODE_INTERVAL_SECONDS)
        normalized: list[dict[str, Any]] = []
        seen_coord_or_name: set[str] = set()

        for idx, (name, raw) in enumerate(zip(names, results), start=1):
            try:
                coords = _parse_geocode_result(raw)
            except Exception:
                coords = None
            if not coords:
                if idx <= 5:
                    logger.warning("POI geocode failed: name=%s raw=%s", name, raw)
                continue
            lng, lat = coords
            dedupe_key = f"{round(lng, 5)},{round(lat, 5)}"
            if name in seen_coord_or_name or dedupe_key in seen_coord_or_name:
                continue
            seen_coord_or_name.add(name)
            seen_coord_or_name.add(dedupe_key)
            normalized.append({
                "id": f"poi_{idx:03d}",
                "name": name,
                "aliases": [name],
                "city": destination,
                "lng": lng,
                "lat": lat,
                "coord_type": "GCJ-02",
                "category": "attraction",
                "visit_minutes": 120,
                "open_time": "09:00",
                "close_time": "18:00",
                "must_visit": name in must_names,
                "elderly_friendly": True,
                "source": "retrieval",
            })
        return normalized

    def _build_day_plans(
        self,
        pois: list[dict[str, Any]],
        route_matrix: dict[str, Any],
        routes: list[list[int]],
        constraints: Any,
    ) -> list[dict[str, Any]]:
        durations = route_matrix["durations"]
        day_plans: list[dict[str, Any]] = []
        for day_idx, route in enumerate(routes, start=1):
            current_time = DAY_START
            prev_idx: int | None = None
            spots = []
            commute_total = 0
            for order_idx, poi_idx in enumerate(route, start=1):
                travel = 0 if prev_idx is None else int(durations[prev_idx][poi_idx])
                commute_total += travel
                current_time += travel + constraints.buffer_minutes
                poi = pois[poi_idx]
                open_at = self._clock(poi.get("open_time"), DAY_START)
                current_time = max(current_time, open_at)
                start_time = current_time
                end_time = start_time + int(poi.get("visit_minutes", 120))
                current_time = end_time
                spots.append({
                    "name": poi["name"],
                    "lng": poi["lng"],
                    "lat": poi["lat"],
                    "start_time": _minutes_to_time(start_time),
                    "end_time": _minutes_to_time(end_time),
                    "duration_minutes": int(poi.get("visit_minutes", 120)),
                    "commute_from_previous_minutes": travel,
                    "order_index": order_idx,
                    "notes": "",
                })
                prev_idx = poi_idx
            total_duration = current_time - DAY_START + constraints.lunch_minutes
            day_plans.append({
                "day_index": day_idx,
                "date_label": f"Day {day_idx}",
                "theme": "",
                "spots": spots,
                "total_duration": total_duration,
                "commute_time": commute_total,
            })
        return day_plans

    def _clock(self, value: str | None, default: int) -> int:
        if not value or ":" not in value:
            return default
        hour, minute = value.split(":", 1)
        return int(hour) * 60 + int(minute)

    def _build_metrics(self, day_plans: list[dict[str, Any]], solution: Any, pois: list[dict[str, Any]]) -> dict[str, Any]:
        max_single_transfer = 0
        spot_count = 0
        for day in day_plans:
            for spot in day.get("spots", []):
                spot_count += 1
                max_single_transfer = max(max_single_transfer, int(spot.get("commute_from_previous_minutes", 0)))

        must_total = sum(1 for p in pois if p.get("must_visit"))
        must_names = {p["name"] for p in pois if p.get("must_visit")}
        visited_names = {s["name"] for d in day_plans for s in d.get("spots", [])}
        coverage = 1.0 if not must_total else len(must_names & visited_names) / must_total
        compactness = max(0.0, 1.0 - solution.total_travel_minutes / max(1, spot_count * 60))
        preference = min(1.0, sum(float(p.get("score", 0)) for p in pois if p["name"] in visited_names) / max(1, spot_count * 100))
        quality_score = round(100 * (0.30 * compactness + 0.20 * preference + 0.20 + 0.15 * coverage + 0.10 + 0.05), 1)
        return {
            "quality_score": quality_score,
            "total_travel_minutes": solution.total_travel_minutes,
            "max_single_transfer_minutes": max_single_transfer,
            "must_visit_coverage": coverage,
            "opening_hour_conflicts": 0,
            "daily_overtime_count": 0,
            "route_compactness_score": round(compactness, 3),
            "preference_match_score": round(preference, 3),
        }

    def _audit(
        self,
        day_plans: list[dict[str, Any]],
        pois: list[dict[str, Any]],
        constraints: Any,
        metrics: dict[str, Any],
    ) -> dict[str, Any]:
        errors = []
        visited = [s["name"] for d in day_plans for s in d.get("spots", [])]
        if len(visited) != len(set(visited)):
            errors.append({"type": "DUPLICATE_POI", "severity": "HIGH", "message": "存在重复景点"})
        missing_must = [p["name"] for p in pois if p.get("must_visit") and p["name"] not in visited]
        if missing_must:
            errors.append({"type": "MISSING_MUST_VISIT", "severity": "HIGH", "message": "遗漏必去景点: " + ", ".join(missing_must)})
        for day in day_plans:
            if day.get("total_duration", 0) > constraints.max_hours * 60:
                errors.append({"type": "DAY_OVERTIME", "severity": "HIGH", "message": f"Day {day['day_index']} 超过每日时长"})
            if len(day.get("spots", [])) > constraints.max_spots:
                errors.append({"type": "TOO_MANY_SPOTS", "severity": "HIGH", "message": f"Day {day['day_index']} 景点过多"})
            for spot in day.get("spots", []):
                if int(spot.get("commute_from_previous_minutes", 0)) > constraints.max_single_transfer:
                    errors.append({"type": "LONG_TRANSFER", "severity": "HIGH", "message": f"Day {day['day_index']} 存在超长通勤"})
                if not spot.get("lng") or not spot.get("lat"):
                    errors.append({"type": "MISSING_COORDINATE", "severity": "HIGH", "message": f"{spot['name']} 缺少经纬度"})
        return {"status": "REJECT" if errors else "PASS", "score": metrics["quality_score"], "errors": errors}

    async def _polish(self, state: AgentState) -> None:
        day_plans = state.get("day_plans", [])
        if not day_plans:
            state["outline"] = {}
            return
        try:
            llm = create_light_llm(temperature=0.2)
            system = SystemMessage(content="""你只能润色已经由优化器确定的行程。
禁止新增景点，禁止删除景点，禁止改变景点顺序，禁止修改到达时间、离开时间、经纬度和通勤时间。
只允许补充 outline.title、outline.highlights、每天 theme、每个景点 notes、pitfalls。
只输出 JSON。""")
            human = HumanMessage(content=json.dumps({
                "profile": _build_profile_context(state),
                "itinerary": day_plans,
                "metrics": state.get("metrics", {}),
            }, ensure_ascii=False))
            response = await llm.ainvoke([system, human])
            content = response.content.strip()
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
            polished = json.loads(content)
        except Exception as exc:
            logger.warning("polish failed, using deterministic copy: %s", exc)
            polished = {
                "outline": {
                    "title": f"{state.get('destination', '')}{state.get('days', 1)}日优化路线",
                    "highlights": ["真实通勤矩阵", "硬约束审核通过", "路线顺序由优化器确定"],
                },
                "days": [],
                "pitfalls": [],
            }

        outline = polished.get("outline") or {}
        state["outline"] = outline
        state["pitfalls"] = polished.get("pitfalls", [])

        polished_days = polished.get("days", [])
        for idx, day in enumerate(day_plans):
            if idx < len(polished_days):
                day["theme"] = polished_days[idx].get("theme", day.get("theme", ""))
                by_name = {s.get("name"): s for s in polished_days[idx].get("spots", [])}
                for spot in day.get("spots", []):
                    patch = by_name.get(spot["name"], {})
                    spot["notes"] = patch.get("notes", spot.get("notes", ""))
