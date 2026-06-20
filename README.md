# EasyTravel 轻旅

基于确定性多智能体协同的动态时效性旅游规划平台。

EasyTravel 不是让大模型直接编攻略的旅游助手，它的核心流水线是：

```text
三阶段语义理解（显式槽位 → 隐式偏好 → 动态检索）
→ POI 标准化与确定性打分
→ 高德真实通勤矩阵
→ 多日 VRP/TOPTW 约束优化
→ 硬规则审核与自愈
→ LLM 文案润色（仅文案，不改路线）
```

最关键的架构决策：

```text
LLM 不做路线决策 —— 优化器决定一切。
语义归 LLM，事实归地图 API，决策归算法，质量归规则审核，体验归 SSE。
```

## 项目结构

```text
EasyTravel/
├── easytravel-frontend/     # Vue 3 + TypeScript + Vite + Tailwind CSS 4
├── easytravel-backend/      # Spring Boot 3 + Java 21 + MyBatis-Plus
├── easytravel-agentic/      # FastAPI + Python + LangGraph + OptimizerPlanner
├── docs/                    # 根级文档
├── AGENTS.md                # 统一编码规范
└── README.md
```

## 三端职责

### easytravel-agentic — AI 与算法核心层

- **三阶段理解流水线**：`extract_slots`（显式槽位提取）→ `enrich_profile`（隐式偏好补全）→ `retrieval`（多源动态检索）
- **POI 标准化**：高德地理编码补齐坐标、按名称与坐标去重、GCJ-02 坐标系统一
- **确定性打分**：7 因子加权（兴趣/热度/必去/新鲜度/可达性/人群惩罚/预订风险），不依赖 LLM 主观判断
- **通勤矩阵**：基于高德驾驶路线 API 的非对称 OD 矩阵
- **精确求解器**：纯 Python 分支定界 TOPTW 求解器（≤12 候选 POI），超限返回 `REQUIRES_EXTERNAL_SOLVER`，不静默降级
- **硬规则 Audit**：必去覆盖、闭馆冲突、单日超时、单段超长通勤、每日景点上下限
- **LLM Polish**：仅补全标题/主题/备注/亮点/坑点，禁止修改路线顺序、时间、经纬度

默认策略：

```env
PLANNER_STRATEGY=optimizer
```

备选策略：`geo`（GeoPlanner，对照用）、`llm`（LLMPlanner，旧方案）

### easytravel-backend — 业务中台与 SSE 代理层

- **用户系统**：多策略登录（密码/验证码/微信）、JWT 鉴权、BCrypt 密码加密
- **AOP 拦截链**：限流（`@RateLimit`）→ 鉴权（`@AuthCheck`/`@PublicApi`）→ 日志
- **SSE 代理**：基于 WebClient 的非阻塞 SSE 流代理，前端断开时取消上游订阅
- **任务持久化**：`plan_task`（任务主表）、`travel_plan_snapshot`（状态快照）、`travel_plan_result`（最终结果）
- **Human-in-the-Loop**：中断审批、反馈恢复、局部修改入口

规划状态机：

```text
CREATED → PROFILING → RETRIEVING → NORMALIZING_POI
→ BUILDING_ROUTE_MATRIX → OPTIMIZING_ROUTE → AUDITING
→ PENDING_APPROVAL → POLISHING → FINISHED
```

### easytravel-frontend — 可信规划体验层

- **Agent 工程事件流**：`AgentThoughtStream` 实时展示流水线进度，不暴露模型私有推理
- **地图路线可视化**：基于高德地图的按天分色路线展示
- **质量评分面板**：`PlanStatistics` 展示结构化质量指标
- **Human-in-the-Loop**：`PlanOutlineApproval` 支持审批、局部修改、恢复执行
- **毛玻璃视觉系统**：CSS 自定义属性 + Tailwind CSS 4 + GSAP 动画

## SSE 事件体系

主要工程事件：

```text
agent:start / agent:thought / agent:end / agent:error
profile_done
retrieval_started / retrieval_done
poi_normalize_started / poi_scoring_done
route_matrix_started / route_matrix_done
optimization_started / optimization_progress
audit_pass / audit_reject
repair_started / repair_done
polish_started
plan:outline / plan:day_update / plan:metrics / plan:complete
system:heartbeat / system:interrupt
fallback_triggered
```

## 质量指标

每份路线生成结构化指标：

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

## 技术栈总览

| 层 | 技术 |
|----|------|
| 前端框架 | Vue 3.5 + TypeScript 5.6 + Vite 6 |
| 前端 UI | Tailwind CSS 4 + GSAP + ECharts 6 |
| 前端状态 | Pinia 2 + Vue Router 4 |
| 前端通信 | Axios + @microsoft/fetch-event-source (SSE) |
| 后端框架 | Spring Boot 3.5 + Java 21 (Virtual Threads) |
| 后端 ORM | MyBatis-Plus 3.5 |
| 后端通信 | WebClient (WebFlux) + WebSocket |
| 后端存储 | MySQL + Redis + Qdrant (向量库) |
| AI 编排 | LangGraph 1.0 + LangChain |
| AI 模型 | DeepSeek V4 (via OpenAI-compatible API) |
| 算法 | 精确分支定界 TOPTW + 确定性 POI 打分 |
| 地图 | 高德地图 API (地理编码 + 驾驶路线) |
| 搜索 | SerpAPI + 博查 LangSearch |
| 爬虫 | Playwright + Jina Reader |
| 对象存储 | 腾讯云 COS |
| 短信 | 阿里云 SMS |

## 环境变量配置

数据库、Redis、JWT、COS 与 AI 服务均通过环境变量注入，仓库内默认值统一为 `xxx`，部署前必须替换为实际配置。`REDIS_PORT` 等数字类型变量也需要设置为有效数字。

### Backend

```env
DATABASE_URL=xxx
DATABASE_USERNAME=xxx
DATABASE_PASSWORD=xxx
REDIS_HOST=xxx
REDIS_PORT=xxx
REDIS_PASSWORD=xxx
JWT_SECRET=xxx
COS_ACCESS_KEY=xxx
COS_SECRET_KEY=xxx
COS_REGION=xxx
COS_BUCKET=xxx
QDRANT_URL=xxx
QDRANT_API_KEY=xxx
QDRANT_COLLECTION_NAME=xxx
AI_PROVIDER=xxx
AI_EMBEDDING_PROVIDER=xxx
AI_CHAT_MODEL=xxx
AI_EMBEDDING_MODEL=xxx
AI_API_KEY=xxx
AI_EMBEDDING_API_KEY=xxx
AI_BASE_URL=xxx
AI_EMBEDDING_BASE_URL=xxx
EASYTRAVEL_AGENTIC_URL=xxx
```

### Agentic

```env
LLM_API_KEY=xxx
LLM_BASE_URL=xxx
LLM_MODEL=xxx
AMAP_API_KEY=xxx
SERPAPI_API_KEY=xxx
BOCHA_API_KEY=xxx
BOCHA_API_BASE=xxx
REDIS_URL=xxx
LANGSMITH_API_KEY=xxx
LANGSMITH_ENDPOINT=xxx
```

### Frontend

```env
VITE_AMAP_KEY=xxx
VITE_AMAP_SECURITY_CODE=xxx
VITE_AMAP_WEB_KEY=xxx
```

## 文档索引

- [统一编码规范](AGENTS.md)
- [Agentic 架构](easytravel-agentic/docs/architecture.md)
- [Agentic Planner 策略](easytravel-agentic/docs/planner-strategy.md)
- [Agentic 三阶段理解流水线](easytravel-agentic/docs/three-stage-understanding-pipeline.md)
- [Backend 架构](easytravel-backend/docs/architecture.md)
- [Frontend 架构](easytravel-frontend/docs/architecture.md)
- [Frontend 页面布局](easytravel-frontend/docs/page-layouts.md)
- [Frontend SSE 协议](easytravel-frontend/docs/sse-protocol.md)
