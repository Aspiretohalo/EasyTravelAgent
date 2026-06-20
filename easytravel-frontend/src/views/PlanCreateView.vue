<template>
  <div class="plan-create">
    <GlassNav>
      <router-link to="/history">
        <GlassButton variant="ghost">
          <Clock :size="18" />
          历史规划
        </GlassButton>
      </router-link>
      <GlassButton
        v-if="planStore.isStreaming"
        variant="primary"
        class="stop-btn"
        @click="handleStop"
      >
        <StopCircle :size="18" />
        停止规划
      </GlassButton>
    </GlassNav>

    <div class="plan-create__layout">
      <aside class="plan-create__aside">
        <PlanInputPanel :loading="planStore.isStreaming" @submit="handleStartPlan" />
      </aside>
      <main class="plan-create__main">
        <AgentThoughtStream
          :events="visibleEvents"
          :is-streaming="planStore.isStreaming"
        />
        <div class="plan-create__results">
          <SearchSources />
          <PlanTimeline
            v-if="planStore.timeline.length > 0"
            :days="planStore.timeline"
            :pitfalls="planStore.pitfalls"
            @locate-spot="(lng, lat) => routeMapRef?.focusOn(lng, lat)"
          />
          <PlanStatistics v-if="planStore.timeline.length > 0" :days="planStore.timeline" />
          <RouteMap ref="routeMapRef" v-if="planStore.timeline.length > 0" :days="planStore.timeline" />
        </div>
      </main>
    </div>

    <PlanOutlineApproval
      v-if="showApproval"
      :visible="showApproval"
      :destination="planStore.outline?.destination || lastRequest?.destination || ''"
      :days="planStore.outline?.days || lastRequest?.days || 0"
      :highlights="planStore.outline?.highlights || []"
      :daily-outlines="planStore.outline?.daily_outlines || []"
      @dismiss="showApproval = false"
      @approve="handleApprove"
      @tweak="handleTweak"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Clock, StopCircle } from 'lucide-vue-next'
import GlassNav from '@/components/common/GlassNav.vue'
import GlassButton from '@/components/common/GlassButton.vue'
import PlanInputPanel from '@/components/plan/PlanInputPanel.vue'
import AgentThoughtStream from '@/components/plan/AgentThoughtStream.vue'
import PlanTimeline from '@/components/plan/PlanTimeline.vue'
import PlanOutlineApproval from '@/components/plan/PlanOutlineApproval.vue'
import PlanStatistics from '@/components/plan/PlanStatistics.vue'
import RouteMap from '@/components/map/RouteMap.vue'
import SearchSources from '@/components/plan/SearchSources.vue'
import { usePlanStore } from '@/stores/usePlanStore'
import { useSSE } from '@/composables/useSSE'
import { savePlanResult } from '@/api/plan'

const route = useRoute()
const router = useRouter()
const planStore = usePlanStore()
const { connect, disconnect } = useSSE()
const showApproval = ref(false)
const currentPlanId = ref('')
const routeMapRef = ref<InstanceType<typeof RouteMap>>()
const lastRequest = ref<{ destination: string; days: number; tags: string[]; avoid: string[]; free_text?: string; travel_month?: number; budget?: string; companions?: string } | null>(null)

// Auto-start if navigated from HomeView with query params
onMounted(() => {
  const q = route.query
  if (q.destination) {
    const data = {
      destination: q.destination as string,
      days: parseInt(q.days as string) || 3,
      tags: (q.tags as string)?.split(',').filter(Boolean) || [],
      avoid: (q.avoid as string)?.split(',').filter(Boolean) || [],
      free_text: q.free_text as string || '',
      travel_month: q.travel_month ? parseInt(q.travel_month as string) : undefined,
      budget: q.budget as string || undefined,
      companions: q.companions as string || undefined,
    }
    // Clear query params immediately to prevent re-trigger on refresh
    router.replace({ query: {} })
    handleStartPlan(data)
  }
})

const visibleEvents = computed(() =>
  planStore.agentEvents.filter(e =>
    e.type === 'agent:start' || e.type === 'agent:thought' || e.type === 'plan:day_update'
      || e.type === 'plan:outline' || e.type === 'plan:complete'
      || e.type === 'agent:error' || e.type === 'plan:error'
  )
)

async function handlePlanComplete(planId: string) {
  const req = lastRequest.value
  if (!req) return

  try {
    await savePlanResult({
      planId,
      destination: req.destination,
      days: req.days,
      tags: req.tags,
      avoid: req.avoid,
      agentEvents: planStore.agentEvents.map(e => ({ type: e.type, data: e.data as Record<string, unknown> })),
      routes: planStore.routes.length > 0 ? planStore.routes.map(r => ({
        style: r.style,
        tagline: r.tagline,
        highlights: r.highlights,
        days: r.days,
      })) : undefined,
      pitfalls: planStore.pitfalls.length > 0 ? planStore.pitfalls : undefined,
      dayPlans: planStore.timeline.map(day => ({
        dayIndex: day.dayIndex,
        dateLabel: day.dateLabel,
        theme: day.theme,
        spots: day.spots.map(s => ({
          name: s.spotName,
          lng: s.lng || undefined,
          lat: s.lat || undefined,
          startTime: s.startTime,
          endTime: s.endTime,
          durationMinutes: s.durationMinutes,
          ticketPrice: s.ticketPrice || undefined,
          crowdLevel: s.crowdLevel || undefined,
          notes: s.notes || undefined,
        })),
        totalDuration: day.totalDuration,
      })),
    })
  } catch (e) {
    console.error('Failed to save plan:', e)
  }
}

function handleStartPlan(data: { destination: string; days: number; tags: string[]; avoid: string[]; free_text?: string; travel_month?: number; budget?: string; companions?: string }) {
  lastRequest.value = data
  showApproval.value = false
  connect({
    url: '/api/agent/plan/stream',
    body: {
      destination: data.destination,
      days: data.days,
      tags: data.tags,
      avoid: data.avoid,
      free_text: data.free_text || '',
      travel_month: data.travel_month || null,
      budget: data.budget || null,
      companions: data.companions || null,
    },
    onComplete: handlePlanComplete,
    onInterrupt: () => {
      // Extract plan_id from the agent:start event
      const startEvent = planStore.agentEvents.find(e => e.type === 'agent:start')
      if (startEvent && 'plan_id' in startEvent.data) {
        currentPlanId.value = (startEvent.data as { plan_id: string }).plan_id
      }
      showApproval.value = true
    },
  })
}

function handleApprove() {
  showApproval.value = false
  if (!currentPlanId.value) return
  resumeAndStream({ action: 'approve', feedback: '' })
}

function handleTweak(dayIndex: number, feedback: string) {
  showApproval.value = false
  if (!currentPlanId.value) return
  resumeAndStream({ action: 'tweak_day', day_index: dayIndex, feedback })
}

function handleStop() {
  disconnect()
  planStore.endStream()
  showApproval.value = false
}

function resumeAndStream(body: Record<string, unknown>) {
  body.plan_id = currentPlanId.value
  connect({
    url: '/api/agent/plan/resume',
    body,
    isResume: true,
    onComplete: handlePlanComplete,
    onInterrupt: () => {
      showApproval.value = true
    },
  })
}
</script>

<style scoped>
.plan-create {
  padding-top: 80px;
  padding-bottom: 40px;
}

.plan-create__layout {
  display: grid;
  grid-template-columns: 40% 60%;
  gap: 24px;
  max-width: 1200px;
  margin: 24px auto;
  padding: 0 24px;
  min-height: calc(100vh - 80px - 24px - 24px - 40px);
}

@media (max-width: 768px) {
  .plan-create__layout {
    grid-template-columns: 1fr;
    min-height: auto;
  }
}

.plan-create__aside {
  position: sticky;
  top: 88px;
  align-self: start;
}

.plan-create__main {
  display: flex;
  flex-direction: column;
}

.plan-create__results {
  display: flex;
  flex-direction: column;
  gap: 20px;
  padding-top: 24px;
}

.stop-btn {
  background: linear-gradient(135deg, #f14668, #e07b39) !important;
  animation: stop-pulse 2s ease-in-out infinite;
}

@keyframes stop-pulse {
  0%, 100% { box-shadow: 0 0 0 0 rgba(241, 70, 104, 0.4); }
  50% { box-shadow: 0 0 12px 3px rgba(241, 70, 104, 0.25); }
}
</style>
