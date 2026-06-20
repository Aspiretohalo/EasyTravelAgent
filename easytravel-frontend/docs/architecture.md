# EasyTravel Frontend 架构设计

## 一、定位

前端不只展示聊天结果，而是展示"为什么这条路线可信"：

- Agent 工程事件流 —— `AgentThoughtStream` 实时展示流水线进度
- 地图路线可视化 —— `RouteMap` 按天分色展示高德地图路线
- 质量评分面板 —— `PlanStatistics` 展示结构化质量指标
- Human-in-the-Loop —— `PlanOutlineApproval` 支持审批与局部修改

路线顺序由 agentic 的 `OptimizerPlanner` 决定，前端只消费结构化结果，不做任何路线计算。

---

## 二、目录结构

```text
easytravel-frontend/
├── index.html                     # 入口 HTML
├── vite.config.ts                 # Vite 配置（插件、别名、SSE 代理）
├── tsconfig.json                  # TypeScript 配置（strict: true）
├── postcss.config.js              # PostCSS（autoprefixer）
├── .env.development               # 开发环境变量
├── env.d.ts                       # TypeScript 环境声明
│
└── src/
    ├── main.ts                    # 应用入口：Pinia + Router 初始化
    ├── App.vue                    # 根组件：<Transition> + <Toast>
    │
    ├── api/                       # API 请求层
    │   ├── client.ts              # Axios 实例（拦截器：JWT 注入、错误处理）
    │   ├── auth.ts                # 认证 API（login/logout/sendSms）
    │   └── plan.ts                # 规划 API（create/resume/save/delete）
    │
    ├── assets/styles/             # 样式系统
    │   ├── variables.css          # CSS 自定义属性（色值、渐变、毛玻璃、字体）
    │   ├── glassmorphism.css      # 毛玻璃预设类（.glass-panel/.glass-nav）
    │   └── base.css               # CSS 重置 + 气泡渐变背景动画
    │
    ├── components/                # 组件
    │   ├── common/                # 通用 UI 组件（低耦合）
    │   │   ├── GlassButton.vue    # 毛玻璃按钮
    │   │   ├── GlassCard.vue      # 毛玻璃卡片
    │   │   ├── GlassInput.vue     # 毛玻璃输入框
    │   │   ├── GlassNav.vue       # 毛玻璃导航栏
    │   │   ├── LoadingSpinner.vue # 加载动画
    │   │   ├── SkeletonCard.vue   # 骨架屏占位
    │   │   └── Toast.vue          # 全局消息提示
    │   ├── map/
    │   │   └── RouteMap.vue       # 高德地图路线（按天分色）
    │   └── plan/                  # 规划业务组件
    │       ├── AgentThoughtStream.vue  # Agent 工程事件流展示
    │       ├── PlanInputPanel.vue      # 规划输入面板
    │       ├── PlanOutlineApproval.vue # 大纲审批与局部修改
    │       ├── PlanStatistics.vue      # 质量评分面板
    │       ├── PlanTimeline.vue        # 日计划时间线
    │       ├── RouteCard.vue           # 路线备选卡片
    │       └── SearchSources.vue       # 搜索来源展示
    │
    ├── composables/               # 可复用组合函数
    │   ├── useSSE.ts              # SSE 连接管理（connect/disconnect/重试/心跳）
    │   ├── useGeocoder.ts         # 高德地图 JS API 动态加载 + 地理编码
    │   ├── useToast.ts            # 全局 Toast 状态（模块级 ref 共享）
    │   ├── useResponsive.ts       # 响应式断点检测（xs ~ 2xl）
    │   └── useDebounce.ts         # 通用防抖
    │
    ├── router/
    │   └── index.ts               # 路由表 + 导航守卫（鉴权检查）
    │
    ├── stores/                    # Pinia 状态管理
    │   ├── useAuthStore.ts        # 认证状态（user/token/login/logout/init）
    │   └── usePlanStore.ts        # 规划状态（SSE 事件处理/路线切换/状态管理）
    │
    ├── types/                     # TypeScript 类型定义
    │   ├── plan.ts                # PlanTask/DayPlan/RouteNode/PlanQualityMetrics 等
    │   ├── sse.ts                 # SSE 事件类型枚举 + 事件数据接口
    │   └── user.ts                # User/LoginRequest/LoginResult
    │
    └── views/                     # 页面视图
        ├── HomeView.vue           # 首页（Hero 搜索区 + 特性卡片 + Demo 展示）
        ├── LoginView.vue          # 登录页（毛玻璃卡片 + Tab 切换）
        ├── PlanCreateView.vue     # 规划创建页（左右分栏：输入 + 实时流）
        ├── PlanDetailView.vue     # 规划详情页（时间线 + 地图 + 审批面板）
        └── PlanHistoryView.vue    # 历史规划列表
```

---

## 三、路由设计

| 路径 | 名称 | 视图 | 权限 |
|------|------|------|------|
| `/` | Home | `HomeView` | 公开 |
| `/login` | Login | `LoginView` | 公开 |
| `/create` | PlanCreate | `PlanCreateView` | 需登录 |
| `/plan/:planId` | PlanDetail | `PlanDetailView` | 需登录 |
| `/history` | History | `PlanHistoryView` | 需登录 |
| `/:pathMatch(.*)*` | — | 重定向至 `/` | — |

**导航守卫**：`beforeEach` 检查 `requiresAuth` 路由，未登录跳转 `/login?redirect=<path>`。

---

## 四、状态管理架构

### useAuthStore

```text
State:  user (User | null), token (string | null), isInitialized
Getters: isLoggedIn, isAdmin
Actions: init() → login() → fetchUser() → logout()
```

- `token` 持久化到 localStorage，初始化时恢复
- `init()` 有去重保护（`initPromise` 防并发）
- 登录成功自动调用 `fetchUser()` 获取用户信息

### usePlanStore

```text
State:  currentPlan, agentEvents[], isStreaming, timeline (DayPlan[]),
        outline, routes (RouteAlternative[]), activeRouteIndex,
        pitfalls, sources
Getters: thoughtNodes (过滤 agent:thought), errors (过滤 agent:error)
Actions: startStream() → addEvent() → endStream() →
         setCurrentPlan() → setOutline() → switchRoute()
```

- `addEvent()` 根据 SSE 事件类型分派处理：
  - `plan:day_update` → 更新 timeline 对应天
  - `plan:sources` → 更新搜索来源
  - `plan:pitfalls` → 更新风险提示
  - `plan:outline` → 更新大纲
- `switchRoute(index)` → 切换路线备选方案并重建 timeline

---

## 五、SSE 通信架构

```text
Vue (useSSE) ──fetch-event-source──> Spring Boot (WebClient proxy)
                                            │
                                            └──> FastAPI/LangGraph (SSE Stream)
```

### 连接管理

- 库：`@microsoft/fetch-event-source`
- 重试：最多 3 次，间隔 3s
- 心跳超时：90s
- Token 过期自动跳转登录
- 支持 `system:interrupt` 中断
- `plan:complete` 回调 endStream

### 主要 SSE 事件类型

| 事件 | 触发时机 | 前端处理 |
|------|---------|---------|
| `agent:start` | 流水线启动 | 初始化进度动画 |
| `agent:thought` | 节点思考输出 | `AgentThoughtStream` 追加节点 |
| `agent:tool_call` | 工具调用开始 | 显示调用详情 |
| `agent:tool_result` | 工具调用完成 | 更新调用结果 |
| `agent:end` | Agent 节点完成 | 节点标记完成 |
| `agent:error` | 节点异常 | 显示错误 + 重试/降级 |
| `profile_done` | 用户画像完成 | 进度更新 |
| `retrieval_started/done` | 检索开始/完成 | 进度更新 |
| `poi_normalize_started` | POI 标准化开始 | 进度更新 |
| `poi_scoring_done` | POI 打分完成 | 进度更新 |
| `route_matrix_started/done` | 通勤矩阵构建 | 进度更新 |
| `optimization_started/progress` | 路线优化 | 实时进度 |
| `audit_pass/audit_reject` | 审核结果 | 状态展示 |
| `plan:outline` | 大纲生成 | 更新 `PlanOutlineApproval` |
| `plan:day_update` | 每日路线更新 | 更新 `PlanTimeline` + `RouteMap` |
| `plan:metrics` | 质量指标 | 更新 `PlanStatistics` |
| `plan:complete` | 计划完成 | 结束流、展示完整结果 |
| `system:heartbeat` | 心跳 | 重置超时计时器 |
| `system:interrupt` | 人工介入等待 | 展示审批界面 |
| `fallback_triggered` | 降级触发 | 降级提示 |

### Agent 节点视觉映射

| 节点 | 图标 | 颜色 |
|------|------|------|
| profiling | 🔍 | 粉色 |
| retrieval | 📡 | 蓝色 |
| planning | 🧩 | 紫色 |
| audit | 🛡️ | 橙色 |

---

## 六、组件设计

### 6.1 通用组件

| 组件 | 职责 | Props |
|------|------|-------|
| `GlassButton` | 毛玻璃按钮 | variant, size, loading, disabled |
| `GlassCard` | 毛玻璃卡片容器 | padding, hover |
| `GlassInput` | 毛玻璃输入框 | modelValue, placeholder, error |
| `GlassNav` | 毛玻璃导航栏 | transparent |
| `LoadingSpinner` | 加载动画 | size, text |
| `SkeletonCard` | 骨架屏占位 | lines, animated |
| `Toast` | 全局消息提示 | 通过 useToast() 共享状态 |

### 6.2 业务组件

| 组件 | 职责 | 关键行为 |
|------|------|---------|
| `PlanInputPanel` | 收集规划参数 | 目的地/天数/标签/同行人/预算/自由文本 |
| `AgentThoughtStream` | 实时展示 Agent 事件流 | 按节点分组、折叠/展开、颜色映射 |
| `PlanTimeline` | 按天展示路线详情 | 景点卡片、时间轴、通勤信息 |
| `PlanOutlineApproval` | 大纲审批面板 | 接受/修改/拒绝景点 |
| `PlanStatistics` | 质量指标仪表盘 | 评分/通勤/覆盖率/冲突 |
| `RouteMap` | 高德地图按天路线 | 分色标注、信息窗、路线连线 |
| `RouteCard` | 路线备选方案卡片 | 切换、对比 |
| `SearchSources` | 搜索来源列表 | 按主题分组 |

---

## 七、数据流

```text
用户输入 PlanInputPanel
  → usePlanStore.startStream()
  → POST /api/agent/plan/stream (via plan.ts API)
  → useSSE.connect() 建立 SSE 连接
  → 事件到来 → usePlanStore.addEvent() 分派
  → 各组件响应式更新（AgentThoughtStream / PlanTimeline / RouteMap / PlanStatistics）
  → plan:complete → usePlanStore.endStream()
  → 用户审批 → PlanOutlineApproval → POST /api/agent/plan/resume
```

---

## 八、技术依赖

| 类别 | 库 | 版本 | 用途 |
|------|-----|------|------|
| 框架 | vue | ^3.5 | 渐进式 UI 框架 |
| 语言 | typescript | ^5.6 | 类型安全 |
| 构建 | vite | ^6.0 | 开发服务器 + 构建 |
| 路由 | vue-router | ^4.4 | SPA 路由 |
| 状态 | pinia | ^2.2 | 响应式状态管理 |
| HTTP | axios | ^1.7 | HTTP 请求 |
| SSE | @microsoft/fetch-event-source | ^2.0 | SSE 流客户端 |
| 样式 | tailwindcss | ^4.0 | 原子化 CSS |
| 图标 | lucide-vue-next | ^0.460 | 图标库 |
| 动效 | gsap | ^3.12 | 高性能动画 |
| 图表 | echarts + vue-echarts | ^6.1 / ^8.0 | 统计图表 |
| 地图 | 高德 JS API v2 | — | 地图展示 + 地理编码 |

---

## 九、设计模式

| 模式 | 位置 | 职责 |
|------|------|------|
| 模块级单例 | `useToast.ts` | 全局 Toast 状态共享（模块级 ref） |
| 观察者 | `usePlanStore.addEvent()` | SSE 事件分派至各组件 |
| 策略 | `useSSE.ts` | 按事件类型分派处理函数 |
| 代理 | `vite.config.ts` | 开发环境 API 代理 |
| 拦截器链 | `client.ts` | Axios 请求/响应拦截 |
| 工厂 | `useGeocoder.ts` | 高德 JS API 按需加载 |
