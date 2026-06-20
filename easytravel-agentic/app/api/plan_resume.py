import asyncio
import json
import logging
import time
from fastapi import APIRouter, Request
from starlette.responses import StreamingResponse
from app.models.schemas import ResumeRequest
from app.models.sse_events import SseEventType
from app.config import settings
from app.agents.state import AgentState
from app.agents.planner import get_planner
from app.agents.nodes.audit import audit_node

logger = logging.getLogger("easytravel.plan_resume")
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
        "audit_errors": state.get("audit_errors", []),
        "audit_report": state.get("audit_report", {}),
        "repair_logs": state.get("repair_logs", []),
        "metrics": state.get("metrics", {}),
        "strategy": state.get("strategy"),
        "stream_events": state.get("stream_events", []),
        "retry_count": state.get("retry_count", 0),
        "status": state.get("status"),
        "error_message": state.get("error_message"),
        "approved": state.get("approved"),
        "feedback": state.get("feedback"),
    }


async def _save_checkpoint(state: AgentState) -> None:
    """Persist current agent state to Redis."""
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


async def _load_checkpoint(plan_id: str) -> AgentState | None:
    """Load agent state from Redis."""
    try:
        import redis.asyncio as aioredis
        r = aioredis.from_url(settings.REDIS_URL)
        key = f"easytravel:checkpoint:{plan_id}"
        raw = await r.get(key)
        await r.aclose()
        if raw:
            data = json.loads(raw)
            state: AgentState = {
                "plan_id": data.get("plan_id", plan_id),
                "destination": data.get("destination", ""),
                "days": data.get("days", 1),
                "tags": data.get("tags", []),
                "avoid": data.get("avoid", []),
                "free_text": data.get("free_text", ""),
                "user_id": data.get("user_id"),
                "user_slots": data.get("user_slots", {}),
                "user_profile": data.get("user_profile", {}),
                "search_results": data.get("search_results", []),
                "candidate_spots": data.get("candidate_spots", []),
                "candidate_pois": data.get("candidate_pois", []),
                "normalized_pois": data.get("normalized_pois", []),
                "scored_pois": data.get("scored_pois", []),
                "route_matrix": data.get("route_matrix", {}),
                "day_plans": data.get("day_plans", []),
                "outline": data.get("outline"),
                "audit_errors": data.get("audit_errors", []),
                "audit_report": data.get("audit_report", {}),
                "repair_logs": data.get("repair_logs", []),
                "metrics": data.get("metrics", {}),
                "strategy": data.get("strategy"),
                "stream_events": data.get("stream_events", []),
                "retry_count": data.get("retry_count", 0),
                "status": data.get("status", "pending_approval"),
                "error_message": data.get("error_message"),
                "messages": [],
                "approved": data.get("approved"),
                "feedback": data.get("feedback"),
            }
            return state
    except Exception as e:
        logger.warning(f"Redis checkpoint load failed: {e}")
    return None


def _build_routes_full(state: AgentState) -> list[dict]:
    """Build full routes data with spots for frontend switching."""
    routes = state.get("routes", [])
    result = []
    for r in routes:
        r_days = r.get("days", [])
        result.append({
            "style": r.get("style", ""),
            "tagline": r.get("tagline", ""),
            "highlights": r.get("outline", {}).get("highlights", []),
            "days": [
                {
                    "day_index": d.get("day_index", 0),
                    "theme": d.get("theme", ""),
                    "spots": d.get("spots", []),
                }
                for d in r_days
            ],
        })
    return result


@router.post("/resume")
async def plan_resume(request: ResumeRequest, http_request: Request):
    plan_id = request.plan_id
    logger.info(f"[{plan_id}] 恢复规划: action={request.action}, feedback={request.feedback}")

    async def event_generator():
        # --- Load state ---
        state = await _load_checkpoint(plan_id)
        if state is None:
            yield _sse_frame(SseEventType.AGENT_ERROR, {
                "node": "resume",
                "error_type": "state_not_found",
                "message": f"未找到规划状态: {plan_id}，请重新发起规划",
                "timestamp": time.time(),
            })
            yield _sse_frame("done", "[DONE]")
            return

        yield _sse_frame(SseEventType.AGENT_START, {
            "plan_id": plan_id,
            "timestamp": time.time(),
            "message": f"恢复规划 — {request.action}",
        })
        await _save_checkpoint(state)
        logger.info(f"[{plan_id}] SSE已发送: agent:start (resume)")

        try:
            if request.action == "approve":
                # --- Approve: run audit ---
                state["approved"] = True
                state["feedback"] = request.feedback or ""
                state["status"] = "auditing"

                yield _sse_frame(SseEventType.AGENT_THOUGHT, {
                    "node": "audit",
                    "content": "正在进行质量审查...",
                    "timestamp": time.time(),
                })
                logger.info(f"[{plan_id}] >>> 进入节点: audit (resume)")

                audit_task = asyncio.ensure_future(audit_node(state))
                while not audit_task.done():
                    await asyncio.sleep(8)
                    if not audit_task.done():
                        yield _sse_frame("system:heartbeat", {
                            "timestamp": time.time(),
                            "node": "audit",
                            "message": "正在审查行程质量...",
                        })
                state = await audit_task
                state["retry_count"] = state.get("retry_count", 0) + 1
                await _save_checkpoint(state)

                errors = state.get("audit_errors", [])
                audit_status = state.get("status", "")

                if audit_status == "complete" and not errors:
                    logger.info(f"[{plan_id}] <<< audit → PASS")
                    yield _sse_frame(SseEventType.AGENT_THOUGHT, {
                        "node": "audit",
                        "content": "质量审查通过",
                        "timestamp": time.time(),
                    })

                    n_spots = sum(len(d.get("spots", [])) for d in state.get("day_plans", []))
                    yield _sse_frame(SseEventType.PLAN_COMPLETE, {
                        "plan_id": plan_id,
                        "total_days": state.get("days", 0),
                        "spot_count": n_spots,
                    })

                    yield _sse_frame(SseEventType.AGENT_END, {
                        "plan_id": plan_id,
                        "summary": f"Finished planning {state.get('days')}-day trip to {state.get('destination')}",
                        "timestamp": time.time(),
                    })
                else:
                    # Audit failed — re-plan
                    logger.warning(f"[{plan_id}] audit → REJECT, re-planning")
                    yield _sse_frame(SseEventType.AGENT_ERROR, {
                        "node": "audit",
                        "error_type": "audit_retry",
                        "message": f"审查发现问题: {'; '.join(errors)}，正在重新规划...",
                        "timestamp": time.time(),
                    })

                    state["status"] = "planning"
                    planner = get_planner()
                    planning_task = asyncio.ensure_future(planner.plan(state))
                    while not planning_task.done():
                        await asyncio.sleep(8)
                        if not planning_task.done():
                            yield _sse_frame("system:heartbeat", {
                                "timestamp": time.time(),
                                "node": "planning",
                                "message": "正在审查并重新规划...",
                            })
                    state = await planning_task
                    state["status"] = "pending_approval"
                    await _save_checkpoint(state)

                    # Re-emit all day plans (audit re-plan)
                    day_plans = state.get("day_plans", [])
                    n_days = len(day_plans)
                    for day in day_plans:
                        yield _sse_frame(SseEventType.PLAN_DAY_UPDATE, {
                            "day_index": day.get("day_index", 0),
                            "spots": day.get("spots", []),
                            "progress": f"{day.get('day_index', 0)}/{n_days}",
                        })

                    # Re-emit outline (audit re-plan)
                    outline = state.get("outline", {})
                    daily_outlines = [
                        {
                            "day_index": d.get("day_index", 0),
                            "theme": d.get("theme", ""),
                            "spots_preview": [s.get("name", "") for s in d.get("spots", [])],
                        }
                        for d in day_plans
                    ]
                    yield _sse_frame(SseEventType.PLAN_OUTLINE, {
                        "destination": state.get("destination", ""),
                        "days": state.get("days", 0),
                        "highlights": outline.get("highlights", []),
                        "daily_outlines": daily_outlines,
                        "routes": _build_routes_full(state),
                    })

                    yield _sse_frame(SseEventType.SYSTEM_INTERRUPT, {
                        "node": "planning",
                        "question": "行程已根据审查意见重新规划，请确认",
                        "options": ["approve", "tweak"],
                    })

            elif request.action == "tweak_day":
                # --- Tweak: re-plan with feedback ---
                state["approved"] = False
                state["feedback"] = request.feedback or ""
                state["status"] = "planning"
                if request.day_index is not None:
                    state["feedback"] = f"Day {request.day_index}: {request.feedback}"

                yield _sse_frame(SseEventType.AGENT_THOUGHT, {
                    "node": "planning",
                    "content": f"正在根据反馈调整行程...",
                    "timestamp": time.time(),
                })
                logger.info(f"[{plan_id}] >>> 进入节点: planning (tweak)")

                tweaker = get_planner()
                tweak_task = asyncio.ensure_future(tweaker.plan(state))
                while not tweak_task.done():
                    await asyncio.sleep(8)
                    if not tweak_task.done():
                        yield _sse_frame("system:heartbeat", {
                            "timestamp": time.time(),
                            "node": "planning",
                            "message": "正在根据反馈调整行程...",
                        })
                state = await tweak_task
                state["status"] = "pending_approval"
                await _save_checkpoint(state)

                # Emit updated day plans (tweak)
                day_plans = state.get("day_plans", [])
                n_days = len(day_plans)
                logger.info(f"[{plan_id}] <<< planning (tweak) → {n_days}天")

                for day in day_plans:
                    yield _sse_frame(SseEventType.PLAN_DAY_UPDATE, {
                        "day_index": day.get("day_index", 0),
                        "spots": day.get("spots", []),
                        "progress": f"{day.get('day_index', 0)}/{n_days}",
                    })

                # Re-emit outline (tweak)
                outline = state.get("outline", {})
                daily_outlines = [
                    {
                        "day_index": d.get("day_index", 0),
                        "theme": d.get("theme", ""),
                        "spots_preview": [s.get("name", "") for s in d.get("spots", [])],
                    }
                    for d in day_plans
                ]
                yield _sse_frame(SseEventType.PLAN_OUTLINE, {
                    "destination": state.get("destination", ""),
                    "days": state.get("days", 0),
                    "highlights": outline.get("highlights", []),
                    "daily_outlines": daily_outlines,
                    "routes": _build_routes_full(state),
                })

                yield _sse_frame(SseEventType.SYSTEM_INTERRUPT, {
                    "node": "planning",
                    "question": "行程已根据您的反馈调整，请确认",
                    "options": ["approve", "tweak"],
                })

            elif request.action == "reject_spot":
                # --- Reject spot: remove from day and re-plan ---
                state["approved"] = False
                day_idx = request.day_index
                spot_name = request.spot_name
                feedback_parts = [f"移除景点: {spot_name}"]
                if request.feedback:
                    feedback_parts.append(request.feedback)
                state["feedback"] = "; ".join(feedback_parts)

                # Remove the spot from the specified day
                if day_idx is not None and spot_name:
                    day_plans = state.get("day_plans", [])
                    for day in day_plans:
                        if day.get("day_index") == day_idx:
                            day["spots"] = [
                                s for s in day.get("spots", [])
                                if s.get("name", "") != spot_name
                            ]
                            break
                    state["day_plans"] = day_plans

                state["status"] = "planning"

                yield _sse_frame(SseEventType.AGENT_THOUGHT, {
                    "node": "planning",
                    "content": f"正在移除 {spot_name} 并重新规划...",
                    "timestamp": time.time(),
                })
                logger.info(f"[{plan_id}] >>> 进入节点: planning (reject_spot: {spot_name})")

                rejector = get_planner()
                reject_task = asyncio.ensure_future(rejector.plan(state))
                while not reject_task.done():
                    await asyncio.sleep(8)
                    if not reject_task.done():
                        yield _sse_frame("system:heartbeat", {
                            "timestamp": time.time(),
                            "node": "planning",
                            "message": f"正在移除 {spot_name} 并重新规划...",
                        })
                state = await reject_task
                state["status"] = "pending_approval"
                await _save_checkpoint(state)

                # Emit updated day plans (reject)
                day_plans = state.get("day_plans", [])
                n_days = len(day_plans)
                logger.info(f"[{plan_id}] <<< planning (reject_spot) → {n_days}天")

                for day in day_plans:
                    yield _sse_frame(SseEventType.PLAN_DAY_UPDATE, {
                        "day_index": day.get("day_index", 0),
                        "spots": day.get("spots", []),
                        "progress": f"{day.get('day_index', 0)}/{n_days}",
                    })

                # Re-emit outline (reject)
                outline = state.get("outline", {})
                daily_outlines = [
                    {
                        "day_index": d.get("day_index", 0),
                        "theme": d.get("theme", ""),
                        "spots_preview": [s.get("name", "") for s in d.get("spots", [])],
                    }
                    for d in day_plans
                ]
                yield _sse_frame(SseEventType.PLAN_OUTLINE, {
                    "destination": state.get("destination", ""),
                    "days": state.get("days", 0),
                    "highlights": outline.get("highlights", []),
                    "daily_outlines": daily_outlines,
                    "routes": _build_routes_full(state),
                })

                yield _sse_frame(SseEventType.SYSTEM_INTERRUPT, {
                    "node": "planning",
                    "question": f"已移除 {spot_name} 并重新规划，请确认",
                    "options": ["approve", "tweak"],
                })

            else:
                yield _sse_frame(SseEventType.AGENT_ERROR, {
                    "node": "resume",
                    "error_type": "unknown_action",
                    "message": f"未知操作: {request.action}",
                    "timestamp": time.time(),
                })

        except Exception as e:
            logger.error(f"[{plan_id}] resume 异常: {e}", exc_info=True)
            yield _sse_frame(SseEventType.AGENT_ERROR, {
                "node": "resume",
                "error_type": "resume_error",
                "message": str(e),
                "timestamp": time.time(),
            })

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
