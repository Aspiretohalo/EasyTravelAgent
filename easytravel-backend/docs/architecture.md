# EasyTravel Backend 架构设计

## 一、定位

`easytravel-backend` 是业务中台与 SSE 代理层，不负责路线算法。路线决策由 `easytravel-agentic` 的 `OptimizerPlanner` 完成；后端负责：

- 用户鉴权（多策略登录 + JWT + AOP）与限流
- 规划任务状态持久化（状态机驱动）
- WebClient 非阻塞代理 Python SSE 流
- Checkpoint / Result / Snapshot 中台存储
- Human-in-the-Loop 恢复与局部修改入口

---

## 二、目录结构

```text
easytravel-backend/
├── pom.xml                            # Maven 项目定义（Spring Boot 3.5 + Java 21）
├── sql/
│   └── schema.sql                     # 数据库建表脚本
│
└── src/main/java/com/busymango/easytravel/
    ├── MainApplication.java           # Spring Boot 入口（@MapperScan + @EnableAsync）
    │
    ├── agent/                         # Agent SSE 代理模块
    │   ├── controller/
    │   │   └── AgentController.java   # SSE 代理端点（/stream, /resume）
    │   ├── proxy/
    │   │   └── AgentSSEProxy.java     # WebClient 非阻塞 SSE 代理实现
    │   ├── fallback/
    │   │   └── AgentFallbackHandler.java  # Agentic 不可用时的降级 SSE 响应
    │   └── model/
    │       ├── dto/
    │       │   ├── AgentPlanRequest.java      # 规划请求 DTO
    │       │   └── AgentResumeRequest.java    # 恢复请求 DTO
    │       └── event/
    │           ├── AgentEvent.java            # Agent 事件模型
    │           └── AgentEventType.java        # 37 种事件类型枚举
    │
    ├── plan/                          # 规划任务模块
    │   ├── controller/
    │   │   └── PlanController.java   # 规划 CRUD + 恢复 + 反馈
    │   ├── service/
    │   │   ├── PlanService.java      # 规划服务接口
    │   │   └── impl/
    │   │       └── PlanServiceImpl.java  # 规划核心逻辑
    │   ├── mapper/
    │   │   ├── PlanTaskMapper.java   # 规划任务 Mapper
    │   │   └── RouteNodeMapper.java  # 路线节点 Mapper
    │   └── model/
    │       ├── entity/
    │       │   ├── PlanTask.java     # 规划任务实体
    │       │   └── RouteNode.java    # 路线节点实体
    │       ├── dto/
    │       │   ├── PlanCreateRequest.java  # 创建规划请求
    │       │   ├── PlanResumeRequest.java  # 恢复规划请求
    │       │   └── PlanSaveRequest.java    # 保存规划请求
    │       ├── vo/
    │       │   ├── PlanTaskVO.java   # 规划任务视图
    │       │   ├── DayPlanVO.java    # 日计划视图
    │       │   └── RouteNodeVO.java  # 路线节点视图
    │       └── enums/
    │           └── PlanStatus.java   # 规划状态枚举（13 种状态）
    │
    ├── user/                          # 用户模块
    │   ├── controller/
    │   │   └── UserController.java   # 用户 API（登录/注册/信息/管理）
    │   ├── service/
    │   │   ├── UserService.java      # 用户服务接口
    │   │   ├── impl/UserServiceImpl.java  # 用户核心逻辑
    │   │   ├── SmsCodeService.java   # 验证码服务
    │   │   ├── RegisterLockService.java   # 注册并发锁（ConcurrentHashMap）
    │   │   └── sms/
    │   │       ├── SmsService.java          # SMS 接口
    │   │       ├── AliyunSmsServiceImpl.java # 阿里云 SMS 实现
    │   │       └── MockSmsServiceImpl.java   # Mock SMS 实现
    │   ├── strategy/                 # 登录策略模式
    │   │   ├── LoginStrategy.java           # 策略接口
    │   │   ├── LoginRouter.java             # 策略路由器
    │   │   ├── PasswordLoginStrategy.java   # 密码登录
    │   │   ├── PhoneCodeLoginStrategy.java  # 验证码登录
    │   │   └── WechatLoginStrategy.java     # 微信登录（预留）
    │   ├── mapper/
    │   │   └── UserMapper.java      # 用户 Mapper
    │   └── model/
    │       ├── context/UserContext.java      # ThreadLocal 用户上下文
    │       ├── entity/User.java              # 用户实体
    │       ├── dto/                          # 请求/响应 DTO
    │       └── vo/                           # 视图对象
    │
    └── core/                          # 核心基础设施
        ├── annotation/
        │   ├── AuthCheck.java        # 鉴权注解（支持角色检查）
        │   ├── PublicApi.java        # 公开接口注解
        │   └── RateLimit.java        # 限流注解
        ├── aop/
        │   ├── RateLimitAspect.java  # 限流切面（Order 0，内存滑动窗口）
        │   ├── UserAspect.java       # 鉴权切面（Order 1，JWT 解析 + ThreadLocal）
        │   └── LogInterceptor.java   # 日志切面（Order 2，请求/响应日志 + 计时）
        ├── config/
        │   ├── CorsConfig.java       # CORS 配置
        │   ├── WebClientConfig.java  # WebClient 连接池配置
        │   ├── JwtProperties.java    # JWT 密钥配置
        │   ├── PasswordEncoderConfig.java     # BCrypt 编码器（strength=12）
        │   ├── CosClientConfig.java  # 腾讯云 COS 客户端
        │   ├── RedisConfig.java      # Redis 配置
        │   ├── SmsProperties.java    # SMS 提供商配置
        │   ├── JsonConfig.java       # JSON 序列化配置
        │   ├── WebMvcConfig.java     # Web MVC 配置
        │   └── MyBatisPlusMetaObjectHandler.java  # 自动填充时间戳
        ├── common/
        │   ├── BaseResponse.java     # 统一响应封装
        │   ├── ErrorCode.java        # 错误码枚举
        │   ├── ResultUtils.java      # 响应构建工具
        │   ├── PageRequest.java      # 分页请求
        │   └── DeleteRequest.java    # 删除请求
        ├── exception/
        │   ├── BusinessException.java      # 业务异常
        │   ├── GlobalExceptionHandler.java # 全局异常处理
        │   └── ThrowUtils.java             # 异常抛出工具
        ├── utils/
        │   ├── JwtUtils.java         # JWT 工具（生成/验证）
        │   └── SpringContextUtils.java     # Spring 上下文工具
        ├── constant/
        │   └── CommonConstant.java   # 通用常量
        ├── manager/
        │   └── CosManager.java       # COS 文件管理
        ├── controller/
        │   └── FileController.java   # 文件上传接口
        └── mapper/
            └── FileInfoMapper.java   # 文件信息 Mapper
```

---

## 三、规划任务状态机

```text
CREATED ────────────────────────────────────────── 任务创建
  ↓
PROFILING ──────────────────────────────────────── 用户画像分析中
  ↓
RETRIEVING ─────────────────────────────────────── 动态检索中
  ↓
NORMALIZING_POI ────────────────────────────────── POI 标准化中
  ↓
BUILDING_ROUTE_MATRIX ──────────────────────────── 通勤矩阵构建中
  ↓
OPTIMIZING_ROUTE ───────────────────────────────── VRP/TOPTW 求解中
  ↓
AUDITING ───────────────────────────────────────── 审核中
  ↓                                      ↓
REPAIRING (审核不通过)                  PENDING_APPROVAL (审核通过)
  ↓                                      ↓
AUDITING (重新审核)                      POLISHING ──→ FINISHED
                                         ↓
                                       FAILED ──────→ 失败
                                       FALLBACK ────→ 降级
```

旧状态 `DRAFT / IN_PROGRESS / COMPLETED` 保留为兼容别名。

---

## 四、核心数据库表

### 4.1 plan_task（规划任务主表）

```sql
CREATE TABLE plan_task (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    plan_id VARCHAR(64) NOT NULL UNIQUE,    -- UUID
    user_id BIGINT NOT NULL,
    destination VARCHAR(255),
    days INT DEFAULT 1,
    tags JSON,                               -- 偏好标签
    avoid_tags JSON,                         -- 排除标签
    status VARCHAR(32) DEFAULT 'CREATED',   -- 状态机当前状态
    strategy VARCHAR(32) DEFAULT 'optimizer',
    outline JSON,                            -- 大纲
    routes JSON,                             -- 路线详情
    pitfalls JSON,                           -- 风险提示
    audit_report JSON,                       -- 审核报告
    metrics JSON,                            -- 质量指标
    agent_events JSON,                       -- Agent 事件历史
    agent_thread_id VARCHAR(255),
    feedback JSON,                           -- 用户反馈
    error_message TEXT,
    created_at DATETIME,
    updated_at DATETIME,
    deleted_at DATETIME                      -- 软删除
);
```

### 4.2 travel_plan_snapshot（状态快照表）

```sql
CREATE TABLE travel_plan_snapshot (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    task_id VARCHAR(64) NOT NULL,
    state_json JSON,                         -- AgentState 完整快照
    version INT DEFAULT 1,
    created_at DATETIME
);
```

### 4.3 travel_plan_result（最终结果表）

```sql
CREATE TABLE travel_plan_result (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    task_id VARCHAR(64) NOT NULL,
    itinerary_json JSON,                     -- 最终行程
    audit_report_json JSON,                  -- 最终审核报告
    metrics_json JSON,                       -- 最终质量指标
    created_at DATETIME
);
```

### 4.4 route_node（路线节点表）

```sql
CREATE TABLE route_node (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    plan_id VARCHAR(64) NOT NULL,
    day_index INT,                           -- 第几天（从 0 开始）
    order_index INT,                         -- 当天顺序
    spot_name VARCHAR(255),
    lng DECIMAL(10, 7),                      -- GCJ-02 经度
    lat DECIMAL(10, 7),                      -- GCJ-02 纬度
    start_time VARCHAR(8),                   -- 到达时间 HH:mm
    end_time VARCHAR(8),                     -- 离开时间 HH:mm
    duration_minutes INT,                    -- 游玩时长（分钟）
    ticket_price DECIMAL(10, 2),
    crowd_level VARCHAR(16),
    notes TEXT,
    created_at DATETIME
);
```

---

## 五、API 接口表

| 方法 | 路径 | 权限 | 说明 |
|------|------|------|------|
| **认证** | | | |
| POST | `/api/user/sms/send` | 公开 | 发送短信验证码 |
| POST | `/api/user/register/password` | 公开 | 密码注册 |
| POST | `/api/user/login` | 公开 | 策略路由登录 |
| POST | `/api/user/logout` | 需登录 | 退出登录 |
| GET | `/api/user/info` | 需登录 | 获取当前用户信息 |
| PUT | `/api/user/info` | 需登录 | 修改个人信息 |
| POST | `/api/user/avatar` | 需登录 | 上传头像（COS） |
| **Agent 代理** | | | |
| POST | `/api/agent/plan/stream` | 需登录 | SSE 代理规划流 |
| POST | `/api/agent/plan/resume` | 需登录 | SSE 代理恢复流 |
| **规划管理** | | | |
| POST | `/api/plan` | 需登录 | 保存规划结果 |
| GET | `/api/plan/{planId}` | 需登录 | 查询规划详情 |
| GET | `/api/plan/history` | 需登录 | 查询历史列表 |
| DELETE | `/api/plan/{planId}` | 需登录 | 软删除规划 |
| PUT | `/api/plan/resume` | 需登录 | 提交反馈恢复 |
| **文件** | | | |
| POST | `/api/file/upload` | 需登录 | 文件上传（COS） |

---

## 六、SSE 代理架构

### 6.1 通信流程

```text
Frontend (fetch-event-source)
  │ POST /api/agent/plan/stream
  ↓
AgentController
  │ create SseEmitter (300s timeout)
  ↓
AgentSSEProxy
  │ WebClient.post() → http://localhost:8100/agent/plan/stream
  ↓
easytravel-agentic (SSE Stream)
  │
  ↓ (逐帧转发)
WebClient Response Body
  │ TCP buffer → 按 \n\n 分割 → 解析 event: / data: 行
  │ → SseEmitter.send(AgentEvent)
  ↓
Frontend (事件分派至 usePlanStore)
```

### 6.2 代理特性

- **非阻塞**：WebClient（WebFlux）实现，零线程阻塞
- **缓冲解析**：TCP 分块 → 完整 SSE 事件（`\n\n` 分隔）
- **超时控制**：SseEmitter 300s，WebClient connect 30s / response 120s
- **流控制**：前端断开 → 取消上游 WebClient 订阅
- **内存管理**：16MB WebClient 缓冲区
- **连接池**：Netty 连接池，最大 50 连接
- **降级**：Agentic 不可用 → AgentFallbackHandler 返回降级 SSE 事件

### 6.3 AgentEventType（37 种事件类型）

| 分类 | 事件 |
|------|------|
| Agent 生命周期 | `agent:start`, `agent:thought`, `agent:tool_call`, `agent:tool_result`, `agent:end`, `agent:error` |
| 规划阶段 | `profile_done`, `retrieval_started`, `retrieval_done`, `poi_normalize_started`, `poi_normalize_done`, `poi_scoring_done`, `route_matrix_started`, `route_matrix_progress`, `route_matrix_done`, `optimization_started`, `optimization_progress` |
| 审核 | `audit_reject`, `repair_started`, `repair_done`, `audit_pass` |
| 完成 | `polish_started`, `final_result` |
| Plan 结果 | `plan:outline`, `plan:day_update`, `plan:pitfalls`, `plan:sources`, `plan:metrics`, `plan:complete` |
| 系统 | `system:heartbeat`, `system:interrupt` |
| 降级 | `fallback_triggered` |

---

## 七、AOP 拦截链

```text
HTTP Request
  ↓
RateLimitAspect (Order 0)      — 内存滑动窗口限流（IP / USER / GLOBAL）
  ↓ 放行
UserAspect (Order 1)            — @PublicApi 跳过；否则 JWT 解析 → 加载用户 → UserContext 设置
  ↓ 放行
LogInterceptor (Order 2)       — 请求参数记录 + 执行计时 + 响应日志
  ↓
Controller 方法
  ↓
GlobalExceptionHandler          — BusinessException → 业务错误码
                                — MethodArgumentNotValidException → 参数校验错误
                                — RuntimeException → 500
```

---

## 八、设计模式

| 模式 | 位置 | 职责 |
|------|------|------|
| 策略模式 | `user/strategy/LoginStrategy.java` + `LoginRouter.java` | 登录方式路由（密码/验证码/微信） |
| 模板方法 | `user/service/sms/SmsService.java` | SMS 发送流程骨架 |
| 代理模式 | `agent/proxy/AgentSSEProxy.java` | WebClient 非阻塞 SSE 代理 |
| 观察者模式 | Spring Event | Agent 状态变更通知 |
| 责任链模式 | `core/aop/`（RateLimit → UserAspect → LogInterceptor） | 请求校验链 |
| 工厂模式 | `FileUploadBizEnum` + `CosManager` | 文件上传业务处理 |
| 建造者模式 | `core/common/ResultUtils.java` | 统一响应构建 |

---

## 九、技术依赖

| 类别 | 技术 | 版本 | 用途 |
|------|------|------|------|
| 框架 | Spring Boot | 3.5.8 | 应用框架 |
| 语言 | Java | 21 | 虚拟线程原生支持 |
| ORM | MyBatis-Plus | 3.5.9 | 数据库访问 |
| 数据库 | MySQL | — | 主数据存储 |
| 缓存 | Redis | — | Session + 分布式锁 |
| HTTP 客户端 | WebClient (WebFlux) | — | 非阻塞 SSE 代理 |
| AI 集成 | LangChain4j | 1.0.0-alpha1 | LLM 抽象层 |
| 向量库 | Qdrant | 1.16.1 | 知识库检索 |
| 对象存储 | 腾讯云 COS | 5.6.89 | 文件/头像存储 |
| 短信 | 阿里云 SMS | 3.0.0 | 验证码发送 |
| 安全 | Spring Security Crypto | — | BCrypt 密码加密 |
| API 文档 | Knife4j | 4.5.0 | OpenAPI 文档 |
| 工具 | HuTool | 5.8.40 | JWT + 通用工具 |
| PDF | PDFBox | 3.0.4 | PDF 处理 |
| WebSocket | Java-WebSocket | 1.5.7 | WebSocket 客户端 |
