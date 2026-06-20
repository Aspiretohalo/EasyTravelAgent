"""Exact multi-day prize-collecting VRP/TOPTW solver.

This pure-Python backend is intentionally exact, not heuristic. It exhaustively
searches feasible day routes with branch-and-bound pruning. For larger city
instances, install OR-Tools and replace this backend with CP-SAT/routing model
without changing OptimizerPlanner's contract.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.algorithms.route_matrix import UNREACHABLE_MINUTES
from app.algorithms.scoring import PaceConstraints


EXACT_SOLVER_MAX_POIS = 12
DAY_START = 9 * 60
DAY_END = 21 * 60


@dataclass
class SolverResult:
    status: str
    routes: list[list[int]]
    objective: float
    total_travel_minutes: int
    message: str = ""


def _time_to_minutes(value: str | None, default: int) -> int:
    if not value or ":" not in value:
        return default
    hour, minute = value.split(":", 1)
    return int(hour) * 60 + int(minute)


def solve_exact_toptw(
    pois: list[dict[str, Any]],
    route_matrix: dict[str, Any],
    days: int,
    constraints: PaceConstraints,
) -> SolverResult:
    """Solve the complete candidate set exactly under hard route constraints."""
    n = len(pois)
    if n == 0:
        return SolverResult("INFEASIBLE", [], 0.0, 0, "no candidate POIs")
    if n > EXACT_SOLVER_MAX_POIS:
        return SolverResult(
            "REQUIRES_EXTERNAL_SOLVER",
            [],
            0.0,
            0,
            f"exact pure-Python backend supports <= {EXACT_SOLVER_MAX_POIS} POIs, got {n}; install OR-Tools for production-scale VRP/TOPTW",
        )

    durations = route_matrix["durations"]
    scores = [float(p.get("score", 0.0)) for p in pois]
    must_mask = 0
    for i, poi in enumerate(pois):
        if poi.get("must_visit"):
            must_mask |= 1 << i

    remaining_score_suffix: dict[int, float] = {}
    full_mask = (1 << n) - 1
    for mask in range(full_mask + 1):
        remaining_score_suffix[mask] = sum(scores[i] for i in range(n) if not (mask & (1 << i)))

    best = SolverResult("INFEASIBLE", [], float("-inf"), 0)
    routes: list[list[int]] = [[] for _ in range(days)]

    def feasible_arrival(current_idx: int | None, next_idx: int, current_time: int) -> tuple[bool, int, int]:
        travel = 0 if current_idx is None else int(durations[current_idx][next_idx])
        if travel >= UNREACHABLE_MINUTES or travel > constraints.max_single_transfer:
            return False, current_time, travel
        poi = pois[next_idx]
        open_at = _time_to_minutes(poi.get("open_time"), DAY_START)
        close_at = _time_to_minutes(poi.get("close_time"), DAY_END)
        visit = int(poi.get("visit_minutes", 120))
        arrival = max(current_time + travel + constraints.buffer_minutes, open_at)
        depart = arrival + visit
        if depart > close_at:
            return False, depart, travel
        if depart > DAY_START + constraints.max_hours * 60:
            return False, depart, travel
        return True, depart, travel

    def evaluate(visited_mask: int, objective: float, travel_total: int) -> None:
        nonlocal best
        if (visited_mask & must_mask) != must_mask:
            return
        if all(len(day_route) >= constraints.min_spots for day_route in routes):
            if objective > best.objective:
                best = SolverResult(
                    "OPTIMAL",
                    [list(day_route) for day_route in routes if day_route],
                    objective,
                    travel_total,
                )

    def dfs(
        day_idx: int,
        current_idx: int | None,
        current_time: int,
        visited_mask: int,
        objective: float,
        travel_total: int,
    ) -> None:
        if objective + remaining_score_suffix[visited_mask] <= best.objective:
            return

        evaluate(visited_mask, objective, travel_total)

        if day_idx >= days:
            return

        if day_idx + 1 < days:
            dfs(day_idx + 1, None, DAY_START, visited_mask, objective, travel_total)

        if len(routes[day_idx]) >= constraints.max_spots:
            return

        for next_idx in range(n):
            bit = 1 << next_idx
            if visited_mask & bit:
                continue
            ok, depart, travel = feasible_arrival(current_idx, next_idx, current_time)
            if not ok:
                continue
            routes[day_idx].append(next_idx)
            dfs(
                day_idx,
                next_idx,
                depart,
                visited_mask | bit,
                objective + scores[next_idx] - travel * 0.08,
                travel_total + travel,
            )
            routes[day_idx].pop()

    dfs(0, None, DAY_START, 0, 0.0, 0)
    if best.status == "OPTIMAL":
        return best
    return SolverResult("INFEASIBLE", [], 0.0, 0, "no route satisfies hard constraints")
