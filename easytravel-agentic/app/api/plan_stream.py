import asyncio
import json
import logging
import re
import time
import uuid
from fastapi import APIRouter, Request
from starlette.responses import StreamingResponse
from app.models.schemas import PlanRequest
from app.models.sse_events import SseEventType
from app.config import settings
from app.agents.state import AgentState
from app.agents.nodes.extract_slots import extract_slots
from app.agents.nodes.enrich_profile import enrich_profile
from app.agents.nodes.retrieval import retrieval_node
from app.agents.planner import get_planner

logger = logging.getLogger("easytravel.plan_stream")
router = APIRouter(prefix="/agent/plan", tags=["plan"])


def _sse_frame(event_type: str, data: dict | str) -> str:
    """Format a single SSE frame manually, ensuring immediate flush."""
    if isinstance(data, dict):
        data = json.dumps(data, ensure_ascii=False)
    return f"event: {event_type}\ndata: {data}\n\n"


def _state_to_serializable(state: AgentState) -> dict:
    """Extract serializable fields from AgentState for Redis persistence."""
    return {
        "plan_id": state.get("plan_id"),
        "destination": state.get("destination"),
        "days": state.get("days"),
        "tags": state.get("tags", []),
        "avoid": state.get("avoid", []),
        "free_text": state.get("free_text", ""),
        "user_id": state.get("user_id"),
        "travel_month": state.get("travel_month"),
        "budget": state.get("budget"),
        "companions": state.get("companions"),
        "user_slots": state.get("user_slots", {}),
        "user_profile": state.get("user_profile", {}),
        "search_results": state.get("search_results", []),
        "candidate_spots": state.get("candidate_spots", []),
        "candidate_pois": state.get("candidate_pois", []),
        "normalized_pois": state.get("normalized_pois", []),
        "scored_pois": state.get("scored_pois", []),
        "route_matrix": state.get("route_matrix", {}),
        "day_plans": state.get("day_plans", []),
        "outline": state.get("outline"),
        "routes": state.get("routes", []),
        "active_route_index": state.get("active_route_index", 0),
        "audit_errors": state.get("audit_errors", []),
        "audit_report": state.get("audit_report", {}),
        "repair_logs": state.get("repair_logs", []),
        "metrics": state.get("metrics", {}),
        "strategy": state.get("strategy"),
        "stream_events": state.get("stream_events", []),
        "retry_count": state.get("retry_count", 0),
        "pitfalls": state.get("pitfalls", []),
        "status": state.get("status"),
        "error_message": state.get("error_message"),
        "approved": state.get("approved"),
        "feedback": state.get("feedback"),
    }


async def _save_checkpoint(state: AgentState) -> None:
    """Persist current agent state to Redis so progress survives restarts."""
    try:
        import redis.asyncio as aioredis
        r = aioredis.from_url(settings.REDIS_URL)
        plan_id = state.get("plan_id", "unknown")
        key = f"easytravel:checkpoint:{plan_id}"
        payload = _state_to_serializable(state)
        await r.setex(key, 3600, json.dumps(payload, ensure_ascii=False, default=str))
        await r.aclose()
    except Exception as e:
        logger.warning(f"Redis checkpoint save failed (non-fatal): {e}")


@router.post("/stream")
async def plan_stream(request: PlanRequest, http_request: Request):
    plan_id = str(uuid.uuid4())[:8]
    t0 = time.time()
    logger.info(f"[{plan_id}] 收到规划请求: destination={request.destination}, days={request.days}")

    initial_state: AgentState = {
        "plan_id": plan_id,
        "destination": request.destination,
        "days": request.days,
        "tags": request.tags or [],
        "avoid": request.avoid or [],
        "free_text": request.free_text or "",
        "user_id": request.user_id,
        "travel_month": request.travel_month,
        "budget": request.budget,
        "companions": request.companions,
        "user_slots": {},
        "user_profile": {},
        "search_results": [],
        "candidate_spots": [],
        "candidate_pois": [],
        "normalized_pois": [],
        "scored_pois": [],
        "route_matrix": {},
        "day_plans": [],
        "outline": None,
        "routes": [],
        "active_route_index": 0,
        "audit_errors": [],
        "audit_report": {},
        "repair_logs": [],
        "metrics": {},
        "strategy": settings.PLANNER_STRATEGY,
        "stream_events": [],
        "retry_count": 0,
        "pitfalls": [],
        "status": "extracting",
        "error_message": None,
        "messages": [],
        "approved": None,
        "feedback": None,
    }

    async def event_generator():
        nonlocal initial_state
        state = initial_state
        logger.info(f"[{plan_id}] event_generator 开始, 即将发送第一个SSE事件")

        # --- 1. Agent Start ---
        yield _sse_frame(SseEventType.AGENT_START, {
            "plan_id": plan_id,
            "timestamp": time.time(),
            "message": f"开始规划 {request.destination} {request.days}日游",
        })
        await asyncio.sleep(0)  # flush
        logger.info(f"[{plan_id}] SSE已发送: agent:start")

        try:
            # --- 2. Extract Slots ---
            logger.info(f"[{plan_id}] >>> 进入节点: extract_slots")
            yield _sse_frame(SseEventType.AGENT_THOUGHT, {
                "node": "extract_slots",
                "content": "正在理解您的需求...",
                "timestamp": time.time(),
            })
            await asyncio.sleep(0)

            state = await extract_slots(state)
            await _save_checkpoint(state)

            slots = state.get("user_slots", {})
            logger.info(f"[{plan_id}] <<< 节点完成: extract_slots → dest={slots.get('destination')}, companions={slots.get('companions')}")
            yield _sse_frame(SseEventType.AGENT_THOUGHT, {
                "node": "extract_slots",
                "content": f"需求理解完成 — 目的地: {slots.get('destination', state.get('destination'))}, {state.get('days')}天",
                "timestamp": time.time(),
            })
            yield _sse_frame(SseEventType.PROFILE_DONE, {
                "node": "profile",
                "message": "槽位解析完成",
                "payload": slots,
            })
            await asyncio.sleep(0)

            # --- 3. Enrich Profile ---
            logger.info(f"[{plan_id}] >>> 进入节点: enrich_profile")
            yield _sse_frame(SseEventType.AGENT_THOUGHT, {
                "node": "enrich_profile",
                "content": "正在深度分析您的偏好...",
                "timestamp": time.time(),
            })
            await asyncio.sleep(0)

            state = await enrich_profile(state)
            await _save_checkpoint(state)

            profile = state.get("user_profile", {})
            logger.info(f"[{plan_id}] <<< 节点完成: enrich_profile → pace={profile.get('pace')}, vibe={profile.get('trip_vibe')}")
            yield _sse_frame(SseEventType.AGENT_THOUGHT, {
                "node": "enrich_profile",
                "content": f"偏好分析完成 — {profile.get('traveller_summary', '')}",
                "timestamp": time.time(),
            })
            await asyncio.sleep(0)

            # --- 4. Retrieval ---
            logger.info(f"[{plan_id}] >>> 进入节点: retrieval")
            yield _sse_frame(SseEventType.RETRIEVAL_STARTED, {
                "node": "retrieval",
                "message": "开始动态检索候选 POI 与时效信息",
                "payload": {"destination": state.get("destination")},
            })
            yield _sse_frame(SseEventType.AGENT_THOUGHT, {
                "node": "retrieval",
                "content": "正在搜索景点、攻略和实时信息...",
                "timestamp": time.time(),
            })
            await asyncio.sleep(0)

            state = await retrieval_node(state)
            await _save_checkpoint(state)

            n_results = len(state.get("search_results", []))
            logger.info(f"[{plan_id}] <<< 节点完成: retrieval → {n_results}条搜索结果")
            yield _sse_frame(SseEventType.AGENT_THOUGHT, {
                "node": "retrieval",
                "content": f"信息检索完成，找到 {n_results} 组搜索结果",
                "timestamp": time.time(),
            })
            yield _sse_frame(SseEventType.RETRIEVAL_DONE, {
                "node": "retrieval",
                "message": f"检索完成，找到 {n_results} 组搜索结果",
                "payload": {"result_count": n_results},
            })
            await asyncio.sleep(0)

            # Emit search sources for frontend display
            sources_data = []
            url_pat = re.compile(r'https?://[^\s<>"]+')
            for r in state.get("search_results", []):
                q = r.get("query", "")
                engine = r.get("source", "unknown")
                result_text = r.get("result", "")
                # Extract unique domains from result text
                urls = url_pat.findall(result_text)
                domains = list(set(
                    u.split("/")[2] if len(u.split("/")) > 2 else u
                    for u in urls[:10]
                ))[:5]
                # Deduplicate entries with same query + engine
                if not any(s["query"] == q and s["engine"] == engine for s in sources_data):
                    sources_data.append({
                        "query": q,
                        "engine": engine,
                        "domains": domains,
                    })
            yield _sse_frame(SseEventType.PLAN_SOURCES, {"sources": sources_data})
            await asyncio.sleep(0)

            # --- 5. Planning (Phase 1 ends here; Phase 2 via /resume) ---
            logger.info(f"[{plan_id}] >>> 进入节点: planning")
            yield _sse_frame(SseEventType.AGENT_THOUGHT, {
                "node": "planning",
                "content": "正在为您规划每日行程...",
                "timestamp": time.time(),
            })
            await asyncio.sleep(0)

            # Run planning with heartbeat to keep SSE alive during slow LLM
            planner = get_planner()
            emitted_optimizer_events = 0
            planning_task = asyncio.ensure_future(planner.plan(state))
            while not planning_task.done():
                for optimizer_event in state.get("stream_events", [])[emitted_optimizer_events:]:
                    yield _sse_frame(optimizer_event.get("event", "optimization_progress"), {
                        "node": optimizer_event.get("node", "optimizer"),
                        "message": optimizer_event.get("message", ""),
                        "payload": optimizer_event.get("payload", {}),
                        "timestamp": time.time(),
                    })
                    await asyncio.sleep(0)
                    emitted_optimizer_events += 1
                await asyncio.sleep(2)
                if not planning_task.done():
                    yield _sse_frame("system:heartbeat", {
                        "timestamp": time.time(),
                        "node": "planning",
                        "message": "优化器正在筛选候选 POI、校验坐标并构建路线...",
                    })
            state = await planning_task
            for optimizer_event in state.get("stream_events", [])[emitted_optimizer_events:]:
                yield _sse_frame(optimizer_event.get("event", "optimization_progress"), {
                    "node": optimizer_event.get("node", "optimizer"),
                    "message": optimizer_event.get("message", ""),
                    "payload": optimizer_event.get("payload", {}),
                    "timestamp": time.time(),
                })
                await asyncio.sleep(0)
            if state.get("status") == "error":
                yield _sse_frame(SseEventType.AGENT_ERROR, {
                    "node": "planning",
                    "error_type": "planning_error",
                    "message": state.get("error_message", "规划失败"),
                    "timestamp": time.time(),
                })
                yield _sse_frame("done", "[DONE]")
                return
            state["status"] = "pending_approval"
            await _save_checkpoint(state)

            day_plans = state.get("day_plans", [])
            n_days = len(day_plans)
            n_spots = sum(len(d.get("spots", [])) for d in day_plans)
            logger.info(f"[{plan_id}] <<< 节点完成: planning → {n_days}天, {n_spots}个景点")
            yield _sse_frame(SseEventType.AGENT_THOUGHT, {
                "node": "planning",
                "content": f"行程规划完成，共 {n_days} 天 {n_spots} 个景点",
                "timestamp": time.time(),
            })
            await asyncio.sleep(0)

            # Emit each day's plan
            for day in day_plans:
                yield _sse_frame(SseEventType.PLAN_DAY_UPDATE, {
                    "day_index": day.get("day_index", 0),
                    "spots": day.get("spots", []),
                    "progress": f"{day.get('day_index', 0)}/{n_days}",
                })
                await asyncio.sleep(0)

            # Emit pitfalls
            pitfalls = state.get("pitfalls", [])
            if pitfalls:
                yield _sse_frame(SseEventType.PLAN_PITFALLS, {
                    "pitfalls": pitfalls,
                })
                await asyncio.sleep(0)

            if state.get("metrics"):
                yield _sse_frame(SseEventType.PLAN_METRICS, {
                    "metrics": state.get("metrics", {}),
                })
                await asyncio.sleep(0)

            # Emit plan outline for user approval
            outline = state.get("outline") or {}
            daily_outlines = [
                {
                    "day_index": d.get("day_index", 0),
                    "theme": d.get("theme", ""),
                    "spots_preview": [s.get("name", "") for s in d.get("spots", [])],
                }
                for d in day_plans
            ]
            # Build single route wrapper from day_plans
            routes_full = [{
                "style": state["outline"].get("title", "推荐路线") if state.get("outline") else "推荐路线",
                "tagline": "",
                "highlights": (state.get("outline") or {}).get("highlights", []),
                "days": [
                    {
                        "day_index": d.get("day_index", 0),
                        "theme": d.get("theme", ""),
                        "spots": d.get("spots", []),
                    }
                    for d in day_plans
                ],
            }] if day_plans else []

            yield _sse_frame(SseEventType.PLAN_OUTLINE, {
                "destination": state.get("destination", ""),
                "days": state.get("days", 0),
                "highlights": outline.get("highlights", []),
                "daily_outlines": daily_outlines,
                "routes": routes_full,
            })
            await asyncio.sleep(0)

            # Interrupt — wait for user action before proceeding to audit
            yield _sse_frame(SseEventType.SYSTEM_INTERRUPT, {
                "node": "planning",
                "question": "请确认行程大纲，或选择需要调整的天数",
                "options": ["approve", "tweak"],
            })
            await asyncio.sleep(0)

        except Exception as e:
            logger.error(f"[{plan_id}] 工作流异常: {e}", exc_info=True)
            yield _sse_frame(SseEventType.AGENT_ERROR, {
                "node": "workflow",
                "error_type": "workflow_error",
                "message": str(e),
                "timestamp": time.time(),
            })

        # Always send DONE
        yield _sse_frame("done", "[DONE]")

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
