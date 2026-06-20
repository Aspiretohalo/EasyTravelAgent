# EasyTravel Agentic - AI 与算法核心层

基于 **FastAPI + LangGraph** 的旅游规划服务。当前主线已从“LLM/ReAct 直接生成路线”升级为：

```text
LLM 槽位解析
→ 动态检索候选 POI
→ POI 标准化与确定性打分
→ 高德真实通勤矩阵
→ OptimizerPlanner 多日 VRP/TOPTW 约束优化
→ 硬规则 Audit
→ LLM 只做文案润色
```

核心原则：**LLM 不决定路线顺序**。景点访问顺序、每日分配、时间窗、必去覆盖、单段通勤上限由优化器决定。

## 项目结构

```text
easytravel-agentic/
├── app/
│   ├── main.py
│   ├── config.py
│   ├── api/
│   │   ├── plan_stream.py
│   │   └── plan_resume.py
│   ├── agents/
│   │   ├── state.py
│   │   ├── workflow.py
│   │   ├── nodes/
│   │   │   ├── extract_slots.py
│   │   │   ├── enrich_profile.py
│   │   │   ├── retrieval.py
│   │   │   └── audit.py
│   │   └── planner/
│   │       ├── base.py
│   │       ├── llm_planner.py       # 对照/兜底策略
│   │       ├── geo_planner.py       # MVP 对照策略
│   │       └── optimizer_planner.py # 正式主策略
│   ├── algorithms/
│   │   ├── route_matrix.py
│   │   ├── scoring.py
│   │   └── vrp_solver.py
│   ├── models/
│   │   ├── schemas.py
│   │   └── sse_events.py
│   ├── services/
│   └── tools/
│       ├── geocoding.py
│       └── routing.py
└── docs/
```

## Planner 策略

`.env` 中通过 `PLANNER_STRATEGY` 切换：

```env
PLANNER_STRATEGY=optimizer
```

| 策略 | 作用 | 是否允许 LLM 决定路线 |
|------|------|----------------------|
| `optimizer` | 正式主策略，多日 VRP/TOPTW 约束优化 | 否 |
| `geo` | 对照策略，地理优先规划 | 否 |
| `llm` | 旧方案，仅用于对照和兜底 | 是 |

`optimizer` 依赖 `AMAP_API_KEY` 构建真实通勤矩阵，并在 `requirements.txt` 中声明 `ortools` 作为生产级约束求解器依赖。纯 Python 后端保留为小规模完整候选集的精确搜索路径。候选规模超过内置精确求解上限且 OR-Tools 不可用时，系统会明确报错，不会静默退回启发式算法。

## SSE 工程事件

前端展示的是工程事件流，不展示模型私有推理：

```text
profile_done
retrieval_started / retrieval_done
poi_normalize_started / poi_scoring_done
route_matrix_started / route_matrix_done
optimization_started / optimization_progress
audit_reject / audit_pass
repair_started / repair_done
polish_started
plan:metrics
plan:outline
plan:day_update
```

## 快速启动

```bash
cd easytravel-agentic
conda create -n easytravel python=3.11 -y
conda activate easytravel
pip install -r requirements.txt
```

`.env` 示例：

```env
LLM_API_KEY=sk-xxx
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-v4-flash
AMAP_API_KEY=xxx
SERPAPI_API_KEY=xxx
REDIS_URL=redis://localhost:6379/0
PLANNER_STRATEGY=optimizer
```

启动：

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8100 --reload
```

## API

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/health` | 健康检查 |
| POST | `/agent/plan/stream` | 创建规划并输出 SSE |
| POST | `/agent/plan/resume` | Human-in-the-Loop 恢复执行 |

## 质量指标

最终路线会输出：

```json
{
  "quality_score": 92,
  "total_travel_minutes": 148,
  "max_single_transfer_minutes": 32,
  "must_visit_coverage": 1.0,
  "opening_hour_conflicts": 0,
  "daily_overtime_count": 0,
  "route_compactness_score": 0.91,
  "preference_match_score": 0.86
}
```

这些指标由优化器与规则审核生成，不由 LLM 编造。
