# EasyTravel Agentic 架构设计

## 一、架构定位

`easytravel-agentic` 是 EasyTravel 的 AI 与算法核心层。系统不依赖 LLM 直接编排行程，而是把职责拆成五层：

```text
语义层 (LLM)      → 理解用户、提取槽位与偏好、润色文案
事实层 (地图 API)  → 提供真实坐标、通勤距离与时间
决策层 (算法)      → 确定性评分 + 通勤矩阵 + 约束优化求解
质量层 (规则审核)  → 硬规则验证 + 自愈修复
体验层 (SSE)       → 实时推送工程事件给前端
```

**核心设计原则：LLM 不做路线决策。** 路线顺序、每日分配、时间窗、必去覆盖、单段通勤上限全部由 `OptimizerPlanner` 的约束求解器决定。LLM 只负责语义理解（槽位提取/偏好补全）、NER 辅助提取、和最终文案润色。

---

## 二、目录结构

```text
easytravel-agentic/
├── .env                              # 环境变量（LLM/AMAP/SerpAPI/Bocha/Redis 密钥）
├── pyproject.toml                    # 项目定义（Python >= 3.11）
├── requirements.txt                  # 依赖声明
├── README.md                         # 项目说明
│
├── app/
│   ├── __init__.py
│   ├── main.py                       # FastAPI 入口（CORS + 路由 + /health）
│   ├── config.py                     # Pydantic Settings（从 .env 加载全配置）
│   │
│   ├── api/                          # API 路由层
│   │   ├── plan_stream.py            # POST /agent/plan/stream — SSE 规划流
│   │   └── plan_resume.py            # POST /agent/plan/resume — SSE 恢复流
│   │
│   ├── models/                       # 数据模型
│   │   ├── schemas.py                # Pydantic 请求/响应模型
│   │   └── sse_events.py             # SSE 事件类型 + 事件数据模型 + 格式化
│   │
│   ├── agents/                       # Agent 编排层
│   │   ├── state.py                  # AgentState TypedDict（全部字段定义）
│   │   ├── workflow.py               # StateGraph 定义（节点 + 条件边）
│   │   ├── checkpointer.py           # 检查点工厂（RedisSaver / MemorySaver）
│   │   ├── schemas.py                # Agent 内部 Pydantic 模型
│   │   │
│   │   ├── nodes/                    # Agent 节点
│   │   │   ├── extract_slots.py      # 阶段 1：显式槽位提取（强 LLM + 结构化输出）
│   │   │   ├── enrich_profile.py     # 阶段 2：隐式偏好补全（轻 LLM + 少样本示例）
│   │   │   ├── profiling.py          # 旧节点（逐步淘汰，被上述两阶段替代）
│   │   │   ├── retrieval.py          # 阶段 3：多源动态检索（SerpAPI + Bocha 并行）
│   │   │   ├── planning.py           # 规划节点（委派给策略工厂）
│   │   │   └── audit.py              # 审核节点（硬规则 + LLM 软审核）
│   │   │
│   │   └── planner/                  # 规划器策略
│   │       ├── __init__.py           # get_planner() 策略工厂
│   │       ├── base.py               # PlannerStrategy 抽象基类
│   │       ├── optimizer_planner.py  # OptimizerPlanner（主策略，11 步精确流水线）
│   │       ├── geo_planner.py        # GeoPlanner（对照策略，贪心聚类 + LLM 润色）
│   │       └── llm_planner.py        # LLMPlanner（旧方案，纯 LLM 生成）
│   │
│   ├── algorithms/                   # 算法层
│   │   ├── scoring.py                # 确定性 POI 评分（7 因子加权）
│   │   ├── route_matrix.py           # 非对称通勤矩阵构建器
│   │   └── vrp_solver.py             # 精确分支定界 TOPTW 求解器
│   │
│   ├── services/                     # 服务层
│   │   ├── llm_factory.py            # LLM 工厂（create_strong_llm / create_light_llm）
│   │   ├── token_compressor.py       # 实时数据压缩器（结构化提取）
│   │   └── fallback_service.py       # 降级服务（ChromaDB 向量检索）
│   │
│   └── tools/                        # 工具层
│       ├── web_search.py             # SerpAPI 搜索工具（@tool，含缓存）
│       ├── bocha_search.py           # 博查搜索工具（国内搜索）
│       ├── geocoding.py              # 高德地理编码工具（地名 → GCJ-02 坐标）
│       ├── routing.py                # 高德驾驶路线工具（两点间通勤）
│       ├── scraper.py                # 网页爬虫工具（Jina Reader + httpx 降级）
│       └── traffic_api.py            # 人流预测工具（模拟数据）
│
├── docs/                             # 文档
│   ├── architecture.md               # 本架构文档
│   ├── planner-strategy.md           # Planner 策略详解
│   ├── three-stage-understanding-pipeline.md  # 三阶段理解流水线设计
│   └── 需求清单.md                    # 功能需求清单
│
└── tests/                            # 测试
    ├── __init__.py
    ├── test_workflow.py              # StateGraph 构建测试
    ├── test_profiling.py             # Profiling 节点测试（正常 + 降级）
    ├── test_planning.py              # Planning 节点测试
    └── test_audit.py                 # Audit 节点测试（正常 + 超载）
```

---

## 三、完整流水线

```text
POST /agent/plan/stream (PlanRequest)
  │
  ↓
阶段 1 — extract_slots
  │ 强 LLM (temp=0.1) + with_structured_output(ExplicitSlots)
  │ 从自由文本提取：目的地/天数/标签/排除/同行人/预算/月份
  │ 失败 → 回退到前端显式字段
  │ SSE: agent:start → profile_done
  ↓
阶段 2 — enrich_profile
  │ 轻 LLM (temp=0.3) + with_structured_output(EnrichedProfile) + 少样本示例
  │ 推断隐式偏好：节奏/可达性/餐饮/人群容忍度/预算/氛围/隐藏约束/搜索主题
  │ 失败 → 回退到默认 Profile
  ↓
阶段 3 — retrieval
  │ 从 Profile.search_themes 生成 ≤10 个查询
  │ 每个查询双路搜索：SerpAPI + 博查 LangSearch（最多 20 个并行请求）
  │ 附加：小红书/OTA/季节性/人群/天气特定查询
  │ SSE: retrieval_started → retrieval_done
  ↓
阶段 4 — planning (OptimizerPlanner, 默认策略)
  │
  ├─ Step 1: 提取候选 POI 名称（LLM NER + 正则回退）
  ├─ Step 2: 合并必去景点为硬约束
  ├─ Step 3: POI 标准化（并行高德地理编码 → GCJ-02 坐标）
  │   SSE: poi_normalize_started → poi_normalize_done
  ├─ Step 4: 按名称/坐标去重 + 别名处理
  ├─ Step 5: 确定性评分（7 因子加权公式，无 LLM）
  │   SSE: poi_scoring_done
  ├─ Step 6: 通勤矩阵（高德驾驶路线 API → 非对称 OD 矩阵）
  │   SSE: route_matrix_started → route_matrix_done
  ├─ Step 7: 精确 TOPTW 求解（分支定界，≤12 POI）
  │   SSE: optimization_started → optimization_progress
  ├─ Step 8: 构建 DayPlan（求解结果 → 结构化日计划）
  ├─ Step 9: 计算质量指标 (PlanQualityMetrics)
  │   SSE: plan:day_update → plan:metrics → plan:outline
  ├─ Step 10: 硬规则审核
  │   SSE: audit_pass / audit_reject → (repair → re-audit, 最多 3 轮)
  └─ Step 11: LLM 润色（仅主题/备注/亮点/坑点，不改任何路线数据）
  │
  ↓
PENDING_APPROVAL (Human-in-the-Loop)
  │
  ├─ approve  → 继续
  ├─ tweak_day → 根据反馈重算指定天
  └─ reject_spot → 移除景点并重算
  │
  ↓
plan:complete
```

---

## 四、AgentState 核心字段

```python
class AgentState(TypedDict, total=False):
    # 请求信息
    plan_id: str
    destination: str
    days: int
    tags: list[str]
    avoid_tags: list[str]
    free_text: str
    travel_month: str
    budget: str
    companions: str
    user_id: int

    # 理解阶段
    user_slots: dict                    # 显式槽位
    user_profile: dict                  # 隐式偏好补全
    profile_raw: str

    # 检索阶段
    search_queries: list[str]
    search_results: list[dict]
    search_sources: list[dict]

    # 规划阶段
    candidate_pois: list[dict]          # 候选 POI（未标准化）
    normalized_pois: list[dict]         # 标准化后的 POI（含坐标）
    scored_pois: list[dict]             # 打分排序后的 POI
    route_matrix: dict                  # 通勤矩阵 {i: {j: {duration, distance}}}
    day_plans: list[DayPlan]            # 日计划列表

    # 质量控制
    audit_report: dict
    repair_logs: list[dict]
    metrics: PlanQualityMetrics
    pitfalls: list[dict]

    # 流程控制
    status: str                         # 当前阶段
    strategy: str                       # 规划器策略（optimizer/geo/llm）
    error_message: str
    stream_events: list[dict]           # 事件历史
    resume_context: dict                # HITL 恢复上下文
```

---

## 五、规划器策略对比

| 维度 | OptimizerPlanner | GeoPlanner | LLMPlanner |
|------|-----------------|------------|------------|
| 定位 | 生产主策略 | 对照实验 | 旧方案（逐步淘汰） |
| 路线决策 | 精确 TO PTW 约束求解 | 贪心最近邻 + TSP 排序 | LLM 一次生成 |
| 坐标来源 | 高德地理编码 | 高德地理编码 | LLM 推测 |
| 通勤数据 | 高德驾驶路线 API | 高德驾驶路线 API | LLM 估算 |
| 评分方式 | 确定性 7 因子公式 | 基础排序 | LLM 判断 |
| 审核 | 硬规则 | LLM 软审核 | LLM 软审核 |
| 润色 | LLM（仅文案） | LLM | LLM |
| 可控性 | 高（约束可调） | 中 | 低 |
| 最优性 | 精确（≤12 POI） | 近似 | 无保证 |

策略切换：设置环境变量 `PLANNER_STRATEGY=optimizer|geo|llm`

---

## 六、算法详解

### 6.1 POI 确定性评分 (`scoring.py`)

```python
score = (
    0.30 * interest_score       # 与用户偏好匹配度
    + 0.25 * popularity_score   # 热度/搜索排名
    + 0.20 * must_visit_score   # 必去景点加分
    + 0.10 * novelty_score      # 新鲜度/非典型景点
    + 0.10 * accessibility_score # 公共交通可达性
    + 0.05 * diversity_score    # 景点类型多样性
    - 0.15 * crowd_penalty      # 人群惩罚
    - 0.10 * booking_risk       # 预订风险惩罚
)
```

**LLM 不参与评分**，公式权重可调整但逻辑确定。

### 6.2 通勤矩阵 (`route_matrix.py`)

- 输入：N 个 POI 的 GCJ-02 坐标
- 每对 (i, j) 通过高德驾车路线 API 获取 `duration_minutes` 和 `distance_km`
- 非对称矩阵：`matrix[i][j] ≠ matrix[j][i]`（受单行道/环路影响）
- 不可达边标记为 `UNREACHABLE_MINUTES = 10000`（不假设默认可达）
- API 调用限流：顺序执行 + 间隔控制

### 6.3 精确 TO PTW 求解器 (`vrp_solver.py`)

**问题建模**：Team Orienteering Problem with Time Windows (TO PTW)

**约束条件**：
- 每个 POI 最多访问一次
- 必去 POI（`must_visit`）必须访问
- 每天最多 `max_spots_per_day` 个景点
- 每天最多 `max_hours_per_day` 小时
- 单段通勤最多 `max_single_transfer_minutes`
- 到达时间必须落在 POI 营业时间窗内

**目标函数**：最大化 `Σ(scores) - 0.08 × Σ(travel_minutes)`
（鼓励多游景点，同时惩罚过长通勤）

**求解方法**：
- 精确分支定界 DFS（Branch & Bound）
- 上限：`EXACT_SOLVER_MAX_POIS = 12`
- 超限返回 `SolverStatus.REQUIRES_EXTERNAL_SOLVER`（不静默降级）
- 返回状态：`OPTIMAL` | `INFEASIBLE` | `REQUIRES_EXTERNAL_SOLVER`

### 6.4 步伐约束 (`scoring.py`)

根据用户 Profile 动态计算：

```python
class PaceConstraints:
    max_hours_per_day: int       # 每日最大游览小时数
    max_spots_per_day: int       # 每日最大景点数
    min_spots_per_day: int       # 每日最少景点数
    max_single_transfer: int     # 单段最长通勤（分钟）
```

无障碍标签（`tags` 含 "无障碍"）时自动降低强度。

---

## 七、审核规则 (`audit.py`)

### 硬规则（所有策略共用）

| 规则 | 条件 | 级别 |
|------|------|------|
| 坐标完整率 | `coordinate_completeness < 1.0` | ERROR |
| 必去覆盖 | `must_visit_coverage < 1.0` | FATAL |
| 重复景点 | 同日出现同名 POI | ERROR |
| 闭馆冲突 | 到达时间不在营业窗口内 | WARNING |
| 单日超时 | `day_total_minutes > max_hours_per_day` | ERROR |
| 单段超长 | `single_transfer > max_single_transfer` | ERROR |
| 每日景点数量 | `spots_in_day ∉ [min, max]` | WARNING |
| 过长通勤链 | 连续 2+ 段超长通勤 | WARNING |

### 审核通过条件

- `OptimizerPlanner` 策略：`audit_report.passed == true`（硬规则全通过）
- 非 `optimizer` 策略：硬规则 + LLM 软审核（最多 3 轮重试）

---

## 八、SSE 事件体系

### 事件流

```text
POST /agent/plan/stream
  │
agent:start              # 流水线启动
agent:thought (×N)       # 各节点思考过程
  │
profile_done             # 阶段 1+2 完成
retrieval_started        # 阶段 3 开始
retrieval_done           # 阶段 3 完成
  │
poi_normalize_started    # POI 标准化开始
poi_normalize_done       # POI 标准化完成
poi_scoring_done         # POI 打分完成
  │
route_matrix_started     # 通勤矩阵构建开始
route_matrix_done        # 通勤矩阵构建完成
  │
optimization_started     # 约束优化开始
optimization_progress (×N) # 优化进度更新
  │
plan:day_update (×N)     # 每日路线更新
plan:metrics             # 质量指标
plan:outline             # 大纲
  │
audit_pass / audit_reject # 审核结果
repair_started / repair_done (×N) # 修复过程
  │
system:interrupt         # 等待 Human-in-the-Loop 审批
  │
polish_started           # LLM 润色
final_result             # 最终结果
plan:complete            # 规划完成
  │
system:heartbeat (×N)    # 心跳（15s 间隔）
```

### 事件格式化

```python
def to_sse_message(event_type: str, data: dict) -> str:
    return f"event: {event_type}\ndata: {json.dumps(data)}\n\n"
```

---

## 九、Human-in-the-Loop 恢复协议

### 恢复请求

```json
{
  "plan_id": "uuid",
  "action": "approve | tweak_day | reject_spot",
  "feedback": "用户补充说明",
  "day_index": 2,
  "spot_name": "故宫博物院"
}
```

### 恢复行为

| Action | 行为 |
|--------|------|
| `approve` | 继续审核通过后的流程 → polish → complete |
| `tweak_day` | 根据反馈重新规划指定天（保留其他天不变） |
| `reject_spot` | 从候选池移除指定 POI → 重新优化该天 |

### 检查点机制

- **生产**：RedisSaver（`redis://...`），支持跨进程恢复
- **本地**：MemorySaver，仅单进程
- 每个节点执行后自动保存快照

---

## 十、技术依赖

| 类别 | 库 | 版本 | 用途 |
|------|-----|------|------|
| Web 框架 | FastAPI | >= 0.115.0 | HTTP API + SSE |
| ASGI | Uvicorn | >= 0.44.0 | ASGI 服务器 |
| AI 编排 | LangGraph | >= 1.0.0 | 状态机 Agent 编排 |
| AI 框架 | LangChain / LangChain-OpenAI | — | LLM 抽象层 |
| SSE | sse-starlette | >= 2.0.0 | SSE 事件流响应 |
| HTTP 客户端 | httpx | >= 0.28.0 | 异步 HTTP 请求 |
| 数据验证 | Pydantic / Pydantic-Settings | >= 2.0.0 | 数据模型 + 配置管理 |
| 搜索 | Tavily-Python | >= 0.5.0 | 国际网络搜索 |
| 网页抓取 | Playwright | >= 1.50.0 | 异步浏览器爬虫 |
| 向量存储 | ChromaDB | >= 0.6.0 | 降级知识库 |
| 缓存/状态 | Redis | >= 5.0.0 | 检查点 + 分布式状态 |
| 约束求解 | OR-Tools | >= 9.10.0 | 生产级 VRP/TOPTW 求解（可选） |
| 内存缓存 | 内置 LRU | — | API 调用结果缓存 |

---

## 十一、设计模式

| 模式 | 位置 | 职责 |
|------|------|------|
| 策略模式 | `agents/planner/__init__.py` → `get_planner()` | 规划器策略切换 |
| 工厂模式 | `services/llm_factory.py` | LLM 实例创建（强/轻） |
| 管道模式 | `api/plan_stream.py` | 多阶段顺序流水线 |
| 状态机 | `agents/workflow.py` + `state.py` | LangGraph 节点编排 |
| 观察者模式 | `models/sse_events.py` | SSE 事件发布/订阅 |
| 缓存模式 | `tools/web_search.py` | 内存 LRU 搜索结果缓存 |
| 降级模式 | `services/fallback_service.py` | ChromaDB 降级（API 不可用时） |
| 熔断器 | 各节点 try-except + 最大重试 3 次 | 节点异常保护 |
