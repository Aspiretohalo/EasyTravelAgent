# 三阶段用户理解流水线

## 设计动机

原有 `profiling_node` 存在以下问题：

1. **单次 LLM 调用承担过多职责** — 意图分类、槽位提取、搜索词生成混在一个 prompt 里
2. **出参太薄** — 只输出 `{pace, focus}`，大量用户信息在管道中丢失
3. **隐式推理缺失** — "带父母" 不会自动推导出 relaxed pace / accessibility / 清淡饮食
4. **检索与 profile 脱钩** — `retrieval_node` 只用 tags 拼搜索词，不用 profile
5. **前端正则解析不可靠** — 用户说"想去一个有海的地方"，提取不到目的地

## 设计原则

遵循 LangGraph 官方推荐的多节点分解模式：

> **每个节点只做一件事，状态在节点间传递，LLM 的输出用 structured output 约束。**

参考：LangGraph docs — Agentic RAG (`generate_query_or_respond → retrieve → grade_documents → rewrite_question → generate_answer`)

## 流水线架构

```
用户输入 "杭州3天带父母不吃辣，不要太累"
  ↓
┌──────────────────────────────────────────────────┐
│  Stage 1: extract_slots                           │
│  ─────────────────────────────────────────────── │
│  LLM: strong (temp=0.1) + structured_output      │
│  Schema: ExplicitSlots                            │
│  输入: free_text + 前端辅助字段                      │
│  输出: {destination, days, tags, constraints,       │
│         companions, free_text_summary}             │
│  职责: 只提取用户"说了什么"，不做推理                  │
│  容错: 失败时 fallback 到前端字段                     │
└──────────────────────────────────────────────────┘
  ↓
┌──────────────────────────────────────────────────┐
│  Stage 2: enrich_profile                          │
│  ─────────────────────────────────────────────── │
│  LLM: light (temp=0.3) + structured_output       │
│  Schema: EnrichedProfile                          │
│  输入: explicit slots                              │
│  输出: {pace, accessibility_needed,               │
│         meal_preferences, crowd_tolerance,         │
│         budget_level, trip_vibe,                   │
│         hidden_constraints, traveller_summary,    │
│         search_themes}                             │
│  职责: 从显式信息推理隐式需求                         │
│  方法: few-shot examples 注入 prompt                │
│  容错: 失败时使用默认通用 profile                    │
└──────────────────────────────────────────────────┘
  ↓
┌──────────────────────────────────────────────────┐
│  Stage 3: retrieval (改造后)                       │
│  ─────────────────────────────────────────────── │
│  输入: enriched profile (search_themes)            │
│  查询: 每个 theme 生成一个搜索 query                │
│       + destination + 餐饮偏好 query               │
│       → 最多 6 个 query × 2 引擎 = 12 路并行        │
│  引擎: SerpAPI + Bocha，asyncio.gather             │
└──────────────────────────────────────────────────┘
  ↓
┌──────────────────────────────────────────────────┐
│  Stage 4: planning (改造后)                        │
│  ─────────────────────────────────────────────── │
│  输入: 完整 enriched profile + search_results      │
│  约束根据 profile 动态调整:                          │
│    - relaxed pace → max 7h, 2-4 spots             │
│    - intensive pace → max 12h, up to 6 spots      │
│    - accessibility → 提示优先无障碍场所              │
│    - meal_preferences → 传递给 prompt               │
│    - hidden_constraints → 纳入约束规则              │
└──────────────────────────────────────────────────┘
  ↓
audit → 审查 → (passed) plan:complete / (failed) 回 planning
```

## Pydantic Schemas

### ExplicitSlots（Stage 1 输出）

```python
class ExplicitSlots(BaseModel):
    destination: str          # 从 free_text 纠正/提取的目的地
    days: int                 # 提取或默认 3
    tags: list[str]           # 显式偏好标签
    constraints: list[str]    # 显式约束：不吃辣、不爬山、预算5000
    companions: str           # solo/couple/family_kids/family_elders/friends
    free_text_summary: str    # 一句话复述用户需求
```

### EnrichedProfile（Stage 2 输出）

```python
class EnrichedProfile(BaseModel):
    pace: str                 # relaxed / moderate / intensive
    accessibility_needed: bool
    meal_preferences: list[str]
    crowd_tolerance: str      # low / medium / high
    budget_level: str         # budget / moderate / luxury / unspecified
    trip_vibe: str            # cultural / nature / foodie / relaxation / adventure / romantic / balanced
    hidden_constraints: list[str]
    traveller_summary: str    # 一段话的旅客画像 for planning prompt
    search_themes: list[str]  # 搜索主题关键词 for retrieval
```

## 推理示例

### 示例 1: 带父母出行

```
输入: 杭州3天带父母不吃辣
  ↓ extract_slots
  显式: {destination:"杭州", days:3, constraints:["不吃辣"], companions:"family_elders"}
  ↓ enrich_profile (few-shot 推理)
  隐式: {pace:"relaxed", accessibility_needed:true,
         meal_preferences:["清淡","当地特色"],
         crowd_tolerance:"low", trip_vibe:"nature",
         hidden_constraints:["避免长时间步行","需要休息点"],
         search_themes:["适合老人","平路好走","自然风光","清淡餐厅","无障碍景点"]}
```

### 示例 2: 情侣蜜月

```
输入: 三亚蜜月，要浪漫的酒店和海景餐厅
  ↓ extract_slots
  显式: {destination:"三亚", tags:["浪漫约会","美食探店"], companions:"couple"}
  ↓ enrich_profile
  隐式: {pace:"moderate", accessibility_needed:false,
         meal_preferences:["精致餐厅","海鲜","浪漫晚餐"],
         crowd_tolerance:"low", budget_level:"luxury", trip_vibe:"romantic",
         hidden_constraints:["避开嘈杂环境","偏好私密场所"],
         search_themes:["浪漫餐厅","海景酒店","网红打卡","日落景点","情侣SPA"]}
```

### 示例 3: 背包穷游

```
输入: 云南7天一个人背包游，预算3000
  ↓ extract_slots
  显式: {destination:"云南", days:7, companions:"solo", constraints:["预算3000以内"]}
  ↓ enrich_profile
  隐式: {pace:"intensive", accessibility_needed:false,
         meal_preferences:["当地小吃","性价比高"],
         crowd_tolerance:"high", budget_level:"budget", trip_vibe:"adventure",
         hidden_constraints:["公共交通","青旅或民宿","免费景点优先"],
         search_themes:["免费景点","青旅推荐","当地小吃","徒步路线","穷游攻略"]}
```

## 容错设计

| 故障点 | 降级策略 |
|---|---|
| extract_slots LLM 失败 | 使用前端解析的字段作为 user_slots |
| enrich_profile LLM 失败 | 使用默认通用 profile (moderate pace, balanced vibe) |
| 无 free_text | 跳过 extract_slots，用前端字段；enrich_profile 依然运行 |
| search_themes 为空 | 回退到用 tags 拼搜索词（与旧逻辑兼容） |
| Redis 不可用 | checkpoint 静默跳过，不影响流程 |

## 文件清单

| 文件 | 状态 | 说明 |
|---|---|---|
| `app/agents/schemas.py` | 新增 | ExplicitSlots + EnrichedProfile Pydantic models |
| `app/agents/nodes/extract_slots.py` | 新增 | Stage 1: 显式槽位提取 |
| `app/agents/nodes/enrich_profile.py` | 新增 | Stage 2: 隐式偏好推理 |
| `app/agents/nodes/retrieval.py` | 重写 | 使用 search_themes 多路并行搜索 |
| `app/agents/nodes/planning.py` | 重写 | 接收完整 enriched profile，动态约束 |
| `app/agents/nodes/profiling.py` | 保留 | 旧节点，逐步废弃 |
| `app/agents/state.py` | 更新 | 新增 user_slots 字段 |
| `app/api/plan_stream.py` | 更新 | profiling → extract_slots + enrich_profile |
| `app/api/plan_resume.py` | 更新 | 序列化新增 user_slots |
| `app/models/schemas.py` | 更新 | PlanRequest 新增 free_text |

## 与旧架构对比

| 维度 | 旧架构 | 新架构 |
|---|---|---|
| 理解步骤 | 1 步 (profiling) | 2 步 (extract → enrich) |
| 提取方式 | 手写 JSON prompt | structured_output + Pydantic |
| 隐式推理 | 依赖 LLM 自发想到 | 独立 enrich 节点 + few-shot |
| 输出厚度 | {pace, focus} | 10+ 维度的完整画像 |
| 搜索查询 | tags 拼接 | profile 驱动的多路搜索 |
| 规划 prompt | 只收 pace/focus | 收完整画像 + 动态约束 |
| 容错 | 无 | 每步有 fallback |
