# EasyTravel 项目统一编码规范

本文件定义 EasyTravel 三个子项目（frontend / backend / agentic）的统一编码规范，供 Claude Code、Codex 及其他 AI 编码助手遵从。

---

## 一、前端规范 (easytravel-frontend · Vue 3 + TypeScript)

### 1.1 图标规范 —— 禁止 Emoji 作为图标

**必须**使用 `lucide-vue-next` 图标库，**禁止**在任何 UI 组件中使用 emoji 作为功能图标。

```vue
<!-- ❌ 错误 -->
<button>🔍 搜索</button>

<!-- ✅ 正确 -->
<script setup>
import { Search } from 'lucide-vue-next';
</script>
<button><Search class="w-5 h-5" /> 搜索</button>
```

例外：Agent 思考流（`AgentThoughtStream`）中的节点类型标识可使用 emoji（因其为动态数据内容，非 UI 控件）。

### 1.2 组件封装与复用

- **单一职责**：每个组件只做一件事，超过 300 行必须拆分
- **Props 类型化**：所有 props 必须有 TypeScript 类型定义
- **Composables 优先**：可复用的有状态逻辑抽离为 `composables/` 下的组合函数
- **命名规范**：
  - 组件文件：PascalCase（`GlassButton.vue`）
  - Composables：`use` 前缀（`useSSE.ts`）
  - Stores：`use` 前缀 + `Store` 后缀（`useAuthStore.ts`）
- **组件分层**：
  - `components/common/` — 通用 UI 组件（低耦合，无业务逻辑）
  - `components/plan/` — 规划业务组件（依赖 plan 类型/状态）
  - `components/map/` — 地图组件
- **每个组件必须具备 Loading / Empty / Error 三态**

### 1.3 样式规范

- 使用 Tailwind CSS 4 优先，仅复杂毛玻璃效果写自定义 CSS
- 自定义属性统一在 `src/assets/styles/variables.css` 定义，不得在组件内硬编码色值
- 动效使用 CSS `transition` / `animation`，复杂场景使用 GSAP
- 毛玻璃效果使用 `glassmorphism.css` 中的预定义类（`.glass-panel`、`.glass-panel-heavy`、`.glass-nav`）

### 1.4 TypeScript 规范

- 所有 API 返回数据必须有对应的 interface / type 定义
- 类型定义集中在 `src/types/` 目录
- 使用 `strict: true` 编译模式
- Props、Emits、Template Ref 必须显式类型标注
- 禁止 `any`，最多使用 `unknown` + 类型守卫

---

## 二、后端规范 (easytravel-backend · Spring Boot 3 + Java 21)

### 2.1 高并发处理

- **WebClient 非阻塞代理**：与 agentic 通信**必须**使用 `WebClient`（Spring WebFlux），**禁止**使用 `RestTemplate`
- **虚拟线程**：Spring Boot 3 已启用 virtual threads，Controller 方法天然异步
- **Redis 分布式锁**：规划任务状态变更时使用 Redis `SET NX EX` 防并发冲突
- **数据库连接池**：HikariCP 合理配置 `max-lifetime` / `max-pool-size`
- **SSE 流代理**：`WebClient` 对 agentic 的 SSE 流做响应式代理转发，零线程阻塞

### 2.2 设计模式运用

| 模式 | 应用场景 | 位置 |
|------|---------|------|
| **策略模式** | 登录方式（密码/验证码/微信） | `user/strategy/LoginStrategy.java` + 三个实现 + `LoginRouter.java` |
| **模板方法模式** | SMS 服务（阿里云 / Mock） | `user/service/sms/SmsService.java` → `AliyunSmsServiceImpl` / `MockSmsServiceImpl` |
| **责任链模式** | 请求校验链 | `core/aop/RateLimitAspect` → `UserAspect` → `LogInterceptor` |
| **代理模式** | SSE 流代理 | `agent/proxy/AgentSSEProxy.java` |
| **观察者模式** | Agent 状态变更通知 | Spring Event 解耦 |
| **工厂模式** | 文件上传业务 | `FileUploadBizEnum` + 对应处理器 |

### 2.3 代码结构规范

- **分层清晰**：
  - `controller` — 入参校验 + 结果返回，**禁止**包含业务逻辑
  - `service` — 业务逻辑，接口 + 实现分离
  - `mapper` — 数据访问，仅做 SQL 映射
  - `model/entity` — 数据库实体
  - `model/dto` — 请求/响应传输对象
  - `model/vo` — 视图展示对象
  - `model/context` — 线程级上下文（如 `UserContext`）
- **异常处理**：统一使用 `BusinessException`，由 `GlobalExceptionHandler` 兜底
- **返回值**：统一封装为 `BaseResponse<T>`，通过 `ResultUtils` 构建
- **注解驱动**：`@AuthCheck` (鉴权)、`@PublicApi` (公开接口)、`@RateLimit` (限流)

### 2.4 安全规范

- 密码使用 BCrypt 加密存储（`PasswordEncoderConfig`，strength=12）
- JWT Token 管理，敏感接口必须鉴权（7 天过期）
- SQL 使用 MyBatis-Plus 参数化查询，禁止拼接 SQL
- COS 密钥不得硬编码，使用环境变量或配置中心
- `.env`、`credentials.json`、`application-local.yml` 不得提交

---

## 三、AI/算法端规范 (easytravel-agentic · Python + LangGraph + FastAPI)

### 3.1 异步与性能

- FastAPI 路由使用 `async def`，工具调用使用 `asyncio` 异步模式
- Playwright 爬虫使用异步 API (`async_playwright`)
- SSE 流使用 `sse-starlette` 的 `EventSourceResponse`
- LLM 调用使用 LangChain 的异步回调
- 高德 API 调用必须做限流控制（顺序调用 + 间隔），避免并行超过配额

### 3.2 LangGraph 编排规范

- **全局 State**：使用 `TypedDict` 严格定义 AgentState 字段（`app/agents/state.py`）
- **节点独立性**：每个 Agent 节点为独立函数，仅通过 State 通信
- **条件边**：基于 State 字段判断路由方向，禁止节点内部硬编码跳转逻辑
- **熔断器**：条件边必须定义最大重试次数（`max_iterations = 3`），带递增等待
- **Checkpointer**：优先使用 RedisSaver（生产），降级为 MemorySaver（本地开发）
- **异常兜底**：每个 Agent 节点包裹 try-except，失败后写入 State 触发降级

### 3.3 工具 (Tools) 规范

- 每个 Tool 定义为独立函数，使用 `@tool` 装饰器
- Tool 必须声明清晰的 `name`、`description`、`args_schema`
- 网络请求 Tool 必须设置 timeout 和重试逻辑
- 高德 API Tool 返回空字段时必须有明确的错误日志
- 爬虫 Tool 遵守 robots.txt 和网站合规要求

### 3.4 核心设计原则

- **LLM 不做路线决策**：路线顺序、每日分配、时间窗由 OptimizerPlanner 的约束求解器决定
- **确定性打分优先**：POI 评分使用公式计算，不依赖 LLM 主观判断
- **精确求解器优先**：TOPTW 使用分支定界精确解，不静默降级为启发式
- **LLM 只做三件事**：语义理解（槽位/偏好）、文案润色（标题/主题/备注）、NER 辅助提取

---

## 四、通用规范（全部子项目）

### 4.1 Git 规范

- 分支命名：`feat/xxx`、`fix/xxx`、`docs/xxx`
- Commit message：中文，格式为 `类型:简述`，如 `feat:重构地理规化+LLM推理`
- 禁止提交 `.env`、密钥、二进制文件、`node_modules/`、`target/`、`__pycache__/`

### 4.2 接口规范

- RESTful 风格，JSON 格式通信
- 后端统一返回格式：
```json
{
  "code": 0,
  "message": "success",
  "data": {}
}
```
- 前端请求用 Axios 拦截器统一处理 token 过期刷新和错误提示

### 4.3 文档规范

- 每个子项目 `docs/` 下维护架构文档 `architecture.md`
- 关键设计决策写入对应架构文档
- `README.md` 包含快速启动、技术栈、项目结构说明
- 需求变更同步更新 `需求清单.md`
