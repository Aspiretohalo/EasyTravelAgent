# EasyTravel SSE 流式协议设计

## 一、通信架构

```
easytravel-frontend          easytravel-backend           easytravel-agentic
(Vue 3)                      (Spring Boot 3)              (FastAPI + LangGraph)
    │                              │                              │
    │  POST /api/agent/plan/stream │                              │
    │  {destination, days, tags}   │                              │
    │─────────────────────────────>│                              │
    │                              │  POST /agent/plan/stream     │
    │                              │─────────────────────────────>│
    │                              │                              │
    │                              │  ◄── SSE text/event-stream ──│
    │  ◄── SSE text/event-stream ──│  (WebClient 响应式代理转发)    │
    │  (fetchEventSource 解析)     │                              │
    │                              │                              │
```

- 前端 → 后端：`POST` 请求，JSON body 携带规划参数
- 后端 → AI端：`POST` 请求，WebClient 非阻塞代理转发
- AI端 → 后端 → 前端：`text/event-stream` (SSE) 透传

---

## 二、SSE 事件类型定义

### 2.1 事件一览

| event 类型 | 触发时机 | 携带数据 |
|-----------|---------|---------|
| `agent:start` | 某个 Agent 节点开始执行 | `node`, `timestamp` |
| `agent:thought` | Agent 思考过程流式输出 | `node`, `content` (delta) |
| `agent:tool_call` | Agent 调用外部工具 | `node`, `tool`, `args` |
| `agent:tool_result` | 工具调用返回结果 | `node`, `tool`, `ok`, `summary` |
| `agent:end` | 某个 Agent 节点执行完毕 | `node`, `duration_ms` |
| `agent:error` | Agent 节点异常/熔断 | `node`, `code`, `message`, `retry` |
| `plan:outline` | 行程大纲生成完成 | `outline`: `{days, spots_per_day}` |
| `plan:day_update` | 某天行程增量更新 | `day_index`, `spots[]` |
| `plan:complete` | 全量规划完成 | `PlanTask` 完整对象 |
| `system:heartbeat` | 长连接保活 | `timestamp` (每 15s) |
| `system:interrupt` | 等待人工确认 | `interrupt_type`, `prompt` |
| `system:error` | 系统级错误 | `code`, `message` |

### 2.2 TypeScript 类型定义

```typescript
// ===== Agent 事件 =====
interface AgentStartEvent {
  type: 'agent:start';
  node: 'profiling' | 'retrieval' | 'planning' | 'audit';
  timestamp: number;
}

interface AgentThoughtEvent {
  type: 'agent:thought';
  node: 'profiling' | 'retrieval' | 'planning' | 'audit';
  content: string;  // 增量文本 delta
}

interface AgentToolCallEvent {
  type: 'agent:tool_call';
  node: 'retrieval' | 'planning' | 'audit';
  tool: 'WebSearchTool' | 'TravelPlatformScraper' | 'RealtimeTrafficAPI'
      | 'GeoCodingAPI' | 'AmapRoutingAPI';
  args: Record<string, unknown>;
}

interface AgentToolResultEvent {
  type: 'agent:tool_result';
  node: 'retrieval' | 'planning' | 'audit';
  tool: string;
  ok: boolean;
  summary: string;
}

interface AgentEndEvent {
  type: 'agent:end';
  node: 'profiling' | 'retrieval' | 'planning' | 'audit';
  duration_ms: number;
}

interface AgentErrorEvent {
  type: 'agent:error';
  node: string;
  code: 'MAX_RETRY_EXCEEDED' | 'TOOL_FAILURE' | 'TIMEOUT';
  message: string;
  retry: boolean;  // 是否支持重试
}

// ===== 规划数据事件 =====
interface PlanOutlineEvent {
  type: 'plan:outline';
  outline: {
    destination: string;
    days: number;
    spots_per_day: number[];
  };
}

interface PlanDayUpdateEvent {
  type: 'plan:day_update';
  day_index: number;
  spots: RouteSpot[];
}

interface PlanCompleteEvent {
  type: 'plan:complete';
  data: PlanTask;
}

// ===== 系统事件 =====
interface SystemHeartbeatEvent {
  type: 'system:heartbeat';
  timestamp: number;
}

interface SystemInterruptEvent {
  type: 'system:interrupt';
  interrupt_type: 'outline_approval' | 'user_feedback';
  prompt: string;
}

interface SystemErrorEvent {
  type: 'system:error';
  code: string;
  message: string;
}

type SSEEvent =
  | AgentStartEvent | AgentThoughtEvent | AgentToolCallEvent
  | AgentToolResultEvent | AgentEndEvent | AgentErrorEvent
  | PlanOutlineEvent | PlanDayUpdateEvent | PlanCompleteEvent
  | SystemHeartbeatEvent | SystemInterruptEvent | SystemErrorEvent;
```

---

## 三、前端 SSE 消费实现

### 3.1 useSSE composable

```typescript
// src/composables/useSSE.ts
import { fetchEventSource } from '@microsoft/fetch-event-source';

interface UseSSEOptions {
  url: string;
  body: Record<string, unknown>;
  onEvent: (event: SSEEvent) => void;
  onError?: (err: Error) => void;
  onClose?: () => void;
}

export function useSSE(options: UseSSEOptions) {
  const isConnected = ref(false);
  const abortController = new AbortController();

  async function connect() {
    isConnected.value = true;
    await fetchEventSource(options.url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${getToken()}`,
      },
      body: JSON.stringify(options.body),
      signal: abortController.signal,
      openWhenHidden: true,

      onopen(response) {
        if (!response.ok) throw new Error(`SSE 连接失败: ${response.status}`);
      },

      onmessage(event) {
        if (event.data === '[DONE]') {
          disconnect();
          options.onClose?.();
          return;
        }
        const parsed: SSEEvent = JSON.parse(event.data);
        options.onEvent(parsed);
      },

      onerror(err) {
        options.onError?.(err);
        throw err;  // 抛出以触发重连
      },
    });
  }

  function disconnect() {
    isConnected.value = false;
    abortController.abort();
  }

  onUnmounted(disconnect);

  return { isConnected, connect, disconnect };
}
```

### 3.2 PlanCreateView 中的事件分发

```typescript
// views/PlanCreateView.vue <script setup>
const planStore = usePlanStore();
const thoughtStream = ref<AgentThoughtEvent[]>([]);
const timeline = ref<DayPlan[]>([]);

const { connect, disconnect } = useSSE({
  url: '/api/agent/plan/stream',
  body: { destination, days, tags, avoid },
  onEvent(event) {
    switch (event.type) {
      case 'agent:thought':
        thoughtStream.value.push(event);
        break;
      case 'agent:tool_call':
        // 显示 "[正在调用 {tool}...]"
        thoughtStream.value.push({
          type: 'agent:thought',
          node: event.node,
          content: `[正在调用 ${event.tool}...]`,
        });
        break;
      case 'agent:tool_result':
        // 显示结果摘要
        thoughtStream.value.push({
          type: 'agent:thought',
          node: event.node,
          content: event.ok ? `✓ ${event.summary}` : `✗ ${event.summary}`,
        });
        break;
      case 'agent:error':
        if (event.retry) {
          // 显示重试提示
        }
        break;
      case 'plan:outline':
        planStore.setOutline(event.outline);
        break;
      case 'plan:day_update':
        timeline.value[event.day_index] = event.spots;
        break;
      case 'plan:complete':
        planStore.setPlan(event.data);
        router.push(`/plan/${event.data.id}`);
        disconnect();
        break;
      case 'system:interrupt':
        // 暂停，显示确认面板
        planStore.pauseForApproval(event);
        break;
      case 'system:error':
        // Toast 错误提示
        break;
    }
  },
});
```

---

## 四、Agent 节点与前端视觉映射

| Agent 节点 | 图标 | 气泡色 | 显示名称 |
|-----------|------|--------|---------|
| `profiling` | 🧠 | 樱花粉 `#F0C4D0` | 意图解析 |
| `retrieval` | 🔍 | 雾霾蓝 `#A8C8E8` | 实时检索 |
| `planning` | 🗺 | 薰衣草紫 `#B8A9C9` | 路线排程 |
| `audit` | 🛡 | 蜜桃橙 `#F5D5C0` | 审核质检 |

AgentThoughtStream 中每个节点消息渲染时使用对应气泡色作为左侧装饰条和背景色。

---

## 五、异常处理策略

| 异常场景 | 前端行为 |
|---------|---------|
| SSE 连接断开 | 显示重连提示，5s 后自动重连（最多 3 次） |
| `agent:error` (retry=true) | Toast 提示，10s 倒计时自动恢复 |
| `agent:error` (MAX_RETRY_EXCEEDED) | 降级方案提示，提供"使用离线推荐"按钮 |
| `system:error` | Toast 错误信息 + "重新规划"按钮 |
| 用户主动关闭页面 | 后端保留任务快照，下次进入可恢复 |
| 15s 无消息 | heartbeat 保活，超时 30s 则断开重连 |
