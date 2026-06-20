<template>
  <div class="glass-panel thought-stream">
    <div class="thought-stream__header">
      <h3>AI 规划过程</h3>
      <span v-if="isStreaming" class="thought-stream__badge">进行中</span>
    </div>

    <div class="thought-stream__list" ref="listRef">
      <div v-if="events.length === 0 && !isStreaming" class="thought-stream__empty">
        <Compass :size="48" stroke-width="1" />
        <p>AI 思考过程将在此展示</p>
      </div>

      <TransitionGroup name="thought">
        <template v-for="(event, idx) in events" :key="idx">

          <!-- agent:start -->
          <div v-if="event.type === 'agent:start'" class="thought-stream__start">
            <Zap :size="16" />
            <span>{{ (event.data as any).message }}</span>
          </div>

          <!-- agent:thought -->
          <div
            v-else-if="event.type === 'agent:thought'"
            class="thought-stream__item"
            :class="`thought-stream__item--${getNodeColor((event.data as any).node)}`"
          >
            <div class="thought-stream__node-badge">
              {{ getNodeLabel((event.data as any).node) }}
            </div>
            <p class="thought-stream__content">{{ (event.data as any).content }}</p>
            <span class="thought-stream__time">{{ formatTime((event.data as any).timestamp) }}</span>
          </div>

          <!-- plan:day_update -->
          <div v-else-if="event.type === 'plan:day_update'" class="thought-stream__day">
            <div class="thought-stream__day-header">
              <span class="thought-stream__day-label">Day {{ (event.data as any).day_index }}</span>
              <span class="thought-stream__day-progress">{{ (event.data as any).progress }}</span>
            </div>
            <div
              v-for="(spot, si) in (event.data as any).spots"
              :key="si"
              class="thought-stream__spot"
            >
              <div class="thought-stream__spot-time">
                <Clock :size="12" />
                <span>{{ spot.start_time }} - {{ spot.end_time }}</span>
              </div>
              <div class="thought-stream__spot-name">{{ spot.name }}</div>
              <div v-if="spot.notes" class="thought-stream__spot-notes">{{ spot.notes }}</div>
            </div>
          </div>

          <!-- plan:outline -->
          <div v-else-if="event.type === 'plan:outline'" class="thought-stream__outline">
            <div class="thought-stream__outline-header">
              <MapPin :size="16" />
              <span>{{ (event.data as any).destination }}</span>
              <span class="thought-stream__outline-days">{{ (event.data as any).days }}天</span>
            </div>
            <div v-if="(event.data as any).highlights?.length" class="thought-stream__outline-highlights">
              <span v-for="(h, i) in (event.data as any).highlights" :key="i" class="thought-stream__outline-highlight">{{ h }}</span>
            </div>
            <div class="thought-stream__outline-daily">
              <div v-for="d in (event.data as any).daily_outlines" :key="d.day_index" class="thought-stream__outline-day">
                <span class="thought-stream__outline-day-label">Day {{ d.day_index }}</span>
                <span class="thought-stream__outline-day-theme">{{ d.theme }}</span>
                <span class="thought-stream__outline-day-spots">{{ d.spots_preview?.join(', ') }}</span>
              </div>
            </div>
          </div>

          <div v-else-if="isOptimizerEvent(event.type)" class="thought-stream__optimizer">
            <div class="thought-stream__optimizer-icon">
              <Route :size="16" />
            </div>
            <div class="thought-stream__optimizer-main">
              <div class="thought-stream__optimizer-title">{{ getOptimizerLabel(event.type) }}</div>
              <p class="thought-stream__content">{{ (event.data as any).message }}</p>
            </div>
          </div>

          <div v-else-if="event.type === 'plan:metrics'" class="thought-stream__metrics">
            <div class="thought-stream__metrics-header">
              <Gauge :size="16" />
              <span>质量评分 {{ (event.data as any).metrics?.quality_score }}/100</span>
            </div>
            <div class="thought-stream__metrics-grid">
              <span>总通勤 {{ (event.data as any).metrics?.total_travel_minutes }} 分钟</span>
              <span>最长单段 {{ (event.data as any).metrics?.max_single_transfer_minutes }} 分钟</span>
              <span>必去覆盖 {{ Math.round(((event.data as any).metrics?.must_visit_coverage ?? 0) * 100) }}%</span>
            </div>
          </div>

          <!-- agent:error / plan:error -->
          <div v-else-if="event.type === 'agent:error' || event.type === 'plan:error'" class="thought-stream__error">
            <XCircle :size="18" />
            <span>{{ (event.data as any).message || '规划过程出错' }}</span>
          </div>

          <!-- plan:complete -->
          <div v-else-if="event.type === 'plan:complete'" class="thought-stream__complete">
            <CheckCircle :size="18" />
            <span>规划完成 — {{ (event.data as any).total_days }}天 · {{ (event.data as any).spot_count }}个景点</span>
          </div>

        </template>
      </TransitionGroup>

      <div v-if="isStreaming" class="thought-stream__typing">
        <span></span><span></span><span></span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, nextTick } from 'vue'
import { Compass, Zap, Clock, CheckCircle, XCircle, MapPin, Route, Gauge } from 'lucide-vue-next'
import type { ParsedSSEEvent } from '@/types/sse'

const props = defineProps<{
  events: ParsedSSEEvent[]
  isStreaming: boolean
}>()

const listRef = ref<HTMLElement>()

watch(() => props.events.length, () => {
  nextTick(() => {
    if (listRef.value) {
      listRef.value.scrollTop = listRef.value.scrollHeight
    }
  })
})

function getNodeLabel(node: string): string {
  const labels: Record<string, string> = {
    extract_slots: '理解需求',
    enrich_profile: '深度分析',
    profiling: '需求分析',
    retrieval: '搜集信息',
    planning: '行程规划',
    audit: '质量审查',
  }
  return labels[node] || node
}

function getNodeColor(node: string): string {
  const colors: Record<string, string> = {
    extract_slots: 'pink',
    enrich_profile: 'pink',
    profiling: 'pink',
    retrieval: 'blue',
    planning: 'purple',
    audit: 'peach',
  }
  return colors[node] || 'blue'
}

function isOptimizerEvent(type: string): boolean {
  return [
    'profile_done',
    'retrieval_started',
    'retrieval_done',
    'poi_normalize_started',
    'poi_normalize_done',
    'poi_scoring_done',
    'route_matrix_started',
    'route_matrix_progress',
    'route_matrix_done',
    'optimization_started',
    'optimization_progress',
    'audit_reject',
    'repair_started',
    'repair_done',
    'audit_pass',
    'polish_started',
    'final_result',
    'fallback_triggered',
  ].includes(type)
}

function getOptimizerLabel(type: string): string {
  const labels: Record<string, string> = {
    profile_done: '槽位解析',
    retrieval_started: '动态检索',
    retrieval_done: '检索完成',
    poi_normalize_started: 'POI 标准化',
    poi_normalize_done: 'POI 标准化',
    poi_scoring_done: 'POI 打分',
    route_matrix_started: '通勤矩阵',
    route_matrix_progress: '坐标校验',
    route_matrix_done: '通勤矩阵',
    optimization_started: '约束优化',
    optimization_progress: '优化进度',
    audit_reject: '审核未通过',
    repair_started: '自愈修复',
    repair_done: '修复完成',
    audit_pass: '审核通过',
    polish_started: '文案润色',
    final_result: '最终结果',
    fallback_triggered: '降级策略',
  }
  return labels[type] || '工程事件'
}

function formatTime(ts: number): string {
  if (!ts || isNaN(ts)) return ''
  return new Date(ts * 1000).toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit', second: '2-digit' })
}
</script>

<style scoped>
.thought-stream {
  padding: 24px;
  flex: none;
  display: flex;
  flex-direction: column;
  min-height: 300px;
  max-height: 65vh;
}

.thought-stream__header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.thought-stream__header h3 {
  font-size: 18px;
  font-weight: 700;
  color: #4a3f6b;
}

.thought-stream__badge {
  padding: 4px 12px;
  background: rgba(168,200,232,0.25);
  border-radius: 20px;
  font-size: 12px;
  color: #3d5a80;
  animation: pulse 2s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.6; }
}

.thought-stream__list {
  flex: 1;
  overflow-y: auto;
  min-height: 0;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.thought-stream__empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 48px 24px;
  color: rgba(0,0,0,0.3);
  gap: 12px;
}

.thought-stream__item {
  padding: 14px;
  border-radius: var(--radius-sm);
  border-left: 3px solid;
  background: #f8f9fb;
}

.thought-stream__item--pink { border-color: var(--color-sakura-pink); }
.thought-stream__item--blue { border-color: var(--color-mist-blue); }
.thought-stream__item--purple { border-color: var(--color-lavender-purple); }
.thought-stream__item--peach { border-color: var(--color-peach-orange); }

.thought-stream__node-badge {
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-bottom: 6px;
}

.thought-stream__item--pink .thought-stream__node-badge { color: #c7889a; }
.thought-stream__item--blue .thought-stream__node-badge { color: #6a9fc0; }
.thought-stream__item--purple .thought-stream__node-badge { color: #8b7da3; }
.thought-stream__item--peach .thought-stream__node-badge { color: #d49a7a; }

.thought-stream__content {
  font-size: 14px;
  color: #4a3f6b;
  line-height: 1.6;
}

.thought-stream__time {
  font-size: 11px;
  color: rgba(0,0,0,0.3);
  margin-top: 6px;
  display: block;
}

.thought-stream__typing {
  display: flex;
  gap: 4px;
  padding: 8px 14px;
}

.thought-stream__typing span {
  width: 8px;
  height: 8px;
  background: var(--color-mist-blue);
  border-radius: 50%;
  animation: bounce 1.4s ease-in-out infinite;
}

.thought-stream__typing span:nth-child(2) { animation-delay: 0.2s; }
.thought-stream__typing span:nth-child(3) { animation-delay: 0.4s; }

/* agent:start */
.thought-stream__start {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 16px;
  background: linear-gradient(135deg, rgba(168,200,232,0.15), rgba(184,169,201,0.15));
  border-radius: var(--radius-sm);
  font-size: 14px;
  font-weight: 600;
  color: #4a3f6b;
}

/* plan:day_update */
.thought-stream__day {
  padding: 16px;
  background: #fdfcff;
  border-radius: var(--radius-sm);
  border: 1px solid rgba(184,169,201,0.2);
}

.thought-stream__day-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.thought-stream__day-label {
  font-size: 15px;
  font-weight: 700;
  color: #4a3f6b;
}

.thought-stream__day-progress {
  font-size: 12px;
  color: #6a5f8c;
  background: rgba(168,200,232,0.2);
  padding: 2px 10px;
  border-radius: 12px;
}

.thought-stream__spot {
  padding: 8px 0;
  border-bottom: 1px dashed rgba(0,0,0,0.06);
}

.thought-stream__spot:last-child { border-bottom: none; }

.thought-stream__spot-time {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: #6a5f8c;
  margin-bottom: 2px;
}

.thought-stream__spot-name {
  font-size: 14px;
  font-weight: 600;
  color: #4a3f6b;
}

.thought-stream__spot-notes {
  font-size: 12px;
  color: #8b7da3;
  margin-top: 2px;
  line-height: 1.5;
}

/* plan:outline */
.thought-stream__outline {
  padding: 16px;
  background: #fdfcff;
  border-radius: var(--radius-sm);
  border: 1px solid rgba(184,169,201,0.25);
}

.thought-stream__outline-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
  font-size: 15px;
  font-weight: 700;
  color: #4a3f6b;
}

.thought-stream__outline-days {
  padding: 2px 10px;
  background: rgba(168,200,232,0.2);
  border-radius: 12px;
  font-size: 12px;
  font-weight: 600;
}

.thought-stream__outline-highlights {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 12px;
}

.thought-stream__outline-highlight {
  font-size: 12px;
  padding: 3px 10px;
  background: rgba(168,200,232,0.12);
  border-radius: 10px;
  color: #6a5f8c;
}

.thought-stream__outline-daily {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.thought-stream__outline-day {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 6px 10px;
  background: #f8f9fb;
  border-radius: 6px;
  font-size: 13px;
}

.thought-stream__outline-day-label {
  font-weight: 600;
  color: #4a3f6b;
  min-width: 48px;
}

.thought-stream__outline-day-theme {
  color: #6a5f8c;
  min-width: 72px;
}

.thought-stream__outline-day-spots {
  color: rgba(0,0,0,0.35);
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* agent:error */
.thought-stream__error {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 14px 18px;
  background: rgba(241,70,104,0.1);
  border-radius: var(--radius-sm);
  font-size: 14px;
  font-weight: 600;
  color: #c0392b;
}

/* plan:complete */
.thought-stream__complete {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 14px 18px;
  background: rgba(72,199,142,0.1);
  border-radius: var(--radius-sm);
  font-size: 14px;
  font-weight: 600;
  color: #257953;
}

.thought-stream__optimizer {
  display: flex;
  gap: 12px;
  padding: 14px;
  background: #f8fbfa;
  border: 1px solid rgba(82, 152, 132, 0.16);
  border-radius: var(--radius-sm);
}

.thought-stream__optimizer-icon {
  width: 28px;
  height: 28px;
  display: grid;
  place-items: center;
  color: #3f7f6b;
  background: rgba(82, 152, 132, 0.12);
  border-radius: 6px;
  flex: 0 0 auto;
}

.thought-stream__optimizer-main {
  min-width: 0;
}

.thought-stream__optimizer-title {
  font-size: 12px;
  font-weight: 700;
  color: #3f7f6b;
  margin-bottom: 4px;
}

.thought-stream__metrics {
  padding: 14px;
  background: #f8f9fb;
  border-radius: var(--radius-sm);
  border-left: 3px solid #3f7f6b;
}

.thought-stream__metrics-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  font-weight: 700;
  color: #3f7f6b;
  margin-bottom: 8px;
}

.thought-stream__metrics-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 4px;
  font-size: 12px;
  color: #6a5f8c;
}

@keyframes bounce {
  0%, 80%, 100% { transform: scale(0.6); opacity: 0.4; }
  40% { transform: scale(1); opacity: 1; }
}

.thought-enter-active { animation: slideIn 0.3s ease; }
@keyframes slideIn {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}
</style>
