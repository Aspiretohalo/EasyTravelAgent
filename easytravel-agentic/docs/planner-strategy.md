# Planner 策略模式

## 核心决策

EasyTravel 保留策略模式，但正式主线改为：

```text
PLANNER_STRATEGY=optimizer
```

路线顺序不再由 LLM/ReAct 决定，而由 `OptimizerPlanner` 基于真实通勤矩阵和硬约束求解。

## 策略清单

| 策略 | 文件 | 定位 |
|------|------|------|
| `optimizer` | `app/agents/planner/optimizer_planner.py` | 正式生产策略，多日 VRP/TOPTW |
| `geo` | `app/agents/planner/geo_planner.py` | MVP/对照策略 |
| `llm` | `app/agents/planner/llm_planner.py` | 旧方案，对比和兜底 |

## OptimizerPlanner 流程

```text
search_results
→ 提取候选 POI 名称
→ 高德 geocode 补齐 GCJ-02 坐标
→ 别名/坐标去重
→ POI 确定性打分
→ 高德 routing 构建非对称 travel_time matrix
→ 精确 VRP/TOPTW 求解
→ 硬规则 Audit
→ LLM polish
```

LLM polish 的 Prompt 明确禁止：

```text
不能新增景点
不能删除景点
不能改变景点顺序
不能修改到达时间、离开时间、经纬度、通勤时间
```

## 约束模型

当前内置求解器覆盖：

- 每个景点最多访问一次
- 必去景点必须访问
- 每天总时间不能超过 `max_hours`
- 每天景点数量不能超过 `max_spots`
- 相邻景点通勤不能超过 `max_single_transfer`
- 景点必须在营业时间内访问
- 老人/无障碍模式自动降低强度

目标函数：

```text
maximize:
  Σ poi_score[i] * visited[i]
  - α * Σ travel_time[i][j] * x[i][j]
```

其中 `poi_score` 来自兴趣匹配、必去奖励、热度、时效、适老化、拥挤和预约风险等确定性字段。

## 求解器边界

仓库已在 `requirements.txt` 声明 OR-Tools 依赖。内置 `vrp_solver.py` 是精确搜索后端，适合小规模完整候选集验证正式约束模型。

如果候选 POI 超过内置上限，系统返回：

```text
REQUIRES_EXTERNAL_SOLVER
```

这表示当前运行环境缺少可用 OR-Tools 或生产级 CP-SAT/VRP 求解器。系统不会自动降级到启发式算法。

## 对比实验

建议竞赛 Demo 保留三组对比：

```text
方案 A：LLMPlanner
方案 B：GeoPlanner
方案 C：OptimizerPlanner
```

指标：

- 平均总通勤时间
- 最长单段通勤时间
- 必去覆盖率
- 闭馆冲突数量
- 审核通过率
- 生成稳定性
- Token 消耗
