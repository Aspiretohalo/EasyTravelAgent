import { ref, onUnmounted } from 'vue'
import { fetchEventSource } from '@microsoft/fetch-event-source'
import type { ParsedSSEEvent, SSEEventType, SSEEventData } from '@/types/sse'
import { usePlanStore } from '@/stores/usePlanStore'
import { useAuthStore } from '@/stores/useAuthStore'
import { showToast } from '@/composables/useToast'

export interface SSEConnectOptions {
  url: string
  body: Record<string, unknown>
  onComplete?: (planId: string) => void
  onInterrupt?: () => void
  isResume?: boolean
}

export function useSSE() {
  const controller = ref<AbortController | null>(null)
  const error = ref<string | null>(null)
  const retryCount = ref(0)
  const maxRetries = 3
  let heartbeatTimer: ReturnType<typeof setInterval> | null = null

  function connect(options: SSEConnectOptions) {
    const { url, body, onComplete, onInterrupt, isResume } = options
    const planStore = usePlanStore()
    const authStore = useAuthStore()
    const abortController = new AbortController()
    controller.value = abortController

    if (isResume) {
      planStore.startResume()
    } else {
      planStore.startStream()
    }
    error.value = null
    retryCount.value = 0

    startHeartbeatTimer()

    fetchEventSource(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${authStore.token}`,
      },
      body: JSON.stringify(body),
      signal: abortController.signal,
      openWhenHidden: true,

      onopen(response) {
        console.log('[SSE] 连接已建立, status:', response.status, 'content-type:', response.headers.get('content-type'))
        if (!response.ok) {
          if (response.status === 401) {
            const authStore = useAuthStore()
            authStore.logout()
            showToast('登录已过期，请重新登录', 'warning', 3000)
            setTimeout(() => { window.location.href = '/login' }, 1500)
            throw new Error('token_expired')
          }
          throw new Error(`SSE connection failed: ${response.status}`)
        }
      },

      onmessage(event) {
        console.log('[SSE] 收到事件:', event.event, 'data前80字符:', (event.data || '').substring(0, 80))
        resetHeartbeat()

        // Silently handle heartbeats - just reset the timer
        if (event.event === 'system:heartbeat') {
          return
        }

        if (event.event === 'system:interrupt') {
          console.log('[SSE] 收到interrupt, 暂停流程')
          planStore.endStream()
          disconnect()
          if (onInterrupt) onInterrupt()
          return
        }

        if (event.event === 'done' || event.data === '[DONE]') {
          console.log('[SSE] 收到DONE信号, 关闭连接')
          planStore.endStream()
          disconnect()
          return
        }

        try {
          const parsed: ParsedSSEEvent = {
            type: event.event as SSEEventType,
            data: JSON.parse(event.data) as SSEEventData,
          }
          planStore.addEvent(parsed)

          // Immediately stop streaming on error events
          if (event.event === 'agent:error' || event.event === 'plan:error') {
            planStore.endStream()
            disconnect()
            return
          }

          // Trigger save when plan is complete
          if (event.event === 'plan:complete' && onComplete) {
            const planId = (parsed.data as { plan_id: string }).plan_id
            if (planId) onComplete(planId)
          }
        } catch {
          console.warn('[SSE] JSON解析失败, data:', event.data?.substring(0, 100))
        }
      },

      onerror(err) {
        console.error('[SSE] 错误:', err)
        // Don't retry on auth errors
        if ((err as Error)?.message === 'token_expired') {
          planStore.endStream()
          throw err
        }
        retryCount.value++
        if (retryCount.value >= maxRetries) {
          error.value = '连接失败，已重试多次'
          planStore.endStream()
          throw err
        }
        return 3000 // Retry delay
      },
    }).catch(() => {
      planStore.endStream()
    })
  }

  function disconnect() {
    controller.value?.abort()
    controller.value = null
    clearHeartbeatTimer()
  }

  function startHeartbeatTimer() {
    resetHeartbeat()
    heartbeatTimer = setInterval(() => {
      error.value = '连接超时，请重试'
      disconnect()
    }, 90000) // 90s timeout
  }

  function resetHeartbeat() {
    clearHeartbeatTimer()
    heartbeatTimer = setInterval(() => {
      error.value = '连接超时，请重试'
      disconnect()
    }, 90000) // 90s — enough for slow LLM calls
  }

  function clearHeartbeatTimer() {
    if (heartbeatTimer) {
      clearInterval(heartbeatTimer)
      heartbeatTimer = null
    }
  }

  onUnmounted(() => {
    disconnect()
  })

  return { connect, disconnect, error }
}
