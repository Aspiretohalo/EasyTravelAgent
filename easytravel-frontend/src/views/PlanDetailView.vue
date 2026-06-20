<template>
  <div class="plan-detail">
    <GlassNav>
      <GlassButton variant="ghost" @click="$router.push('/create')">
        <Plus :size="18" />
        新建规划
      </GlassButton>
    </GlassNav>

    <div v-if="loading" class="plan-detail__loading">
      <SkeletonCard />
      <SkeletonCard />
    </div>

    <template v-else-if="plan">
      <div class="plan-detail__header glass-panel">
        <h1>{{ plan.destination }}</h1>
        <div class="plan-detail__meta">
          <span>{{ plan.days }}天行程</span>
          <span :class="`plan-detail__status plan-detail__status--${plan.status.toLowerCase()}`">
            {{ plan.statusLabel }}
          </span>
        </div>
      </div>

      <div class="plan-detail__layout">
        <div class="plan-detail__timeline">
          <PlanTimeline v-if="plan.dayPlans" :days="plan.dayPlans" @locate-spot="(lng, lat) => routeMapRef?.focusOn(lng, lat)" />
        </div>
        <RouteMap ref="routeMapRef" v-if="plan.dayPlans && plan.dayPlans.length > 0" :days="plan.dayPlans" />
      </div>

      <AgentThoughtStream v-if="plan.agentEvents?.length" :events="plan.agentEvents" :is-streaming="false" />
    </template>

    <div v-else class="plan-detail__empty">
      <Compass :size="64" stroke-width="1" />
      <p>找不到该规划</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { Plus, Compass } from 'lucide-vue-next'
import GlassNav from '@/components/common/GlassNav.vue'
import GlassButton from '@/components/common/GlassButton.vue'
import SkeletonCard from '@/components/common/SkeletonCard.vue'
import PlanTimeline from '@/components/plan/PlanTimeline.vue'
import RouteMap from '@/components/map/RouteMap.vue'
import AgentThoughtStream from '@/components/plan/AgentThoughtStream.vue'
import { getPlan } from '@/api/plan'
import { usePlanStore } from '@/stores/usePlanStore'
import { useGeocoder } from '@/composables/useGeocoder'
import type { PlanTask } from '@/types/plan'

const route = useRoute()
const planStore = usePlanStore()

const plan = ref<PlanTask | null>(null)
const loading = ref(true)
const routeMapRef = ref<InstanceType<typeof RouteMap>>()
const { batchGeocode } = useGeocoder()

onMounted(async () => {
  try {
    const planId = route.params.planId as string
    const { data } = await getPlan(planId)
    const p = data.data
    plan.value = p
    planStore.setCurrentPlan(p)
  } finally {
    loading.value = false
  }

  // Backfill missing coordinates for old plans (fire-and-forget)
  const missing: string[] = []
  plan.value?.dayPlans?.forEach(d => d.spots?.forEach(s => {
    if ((s.lng === null || s.lng === undefined || s.lng === 0) && s.spotName) {
      missing.push(s.spotName)
    }
  }))
  if (missing.length > 0) {
    batchGeocode(missing).then(coords => {
      if (!plan.value || coords.size === 0) return
      plan.value.dayPlans?.forEach(d => d.spots?.forEach(s => {
        const c = coords.get(s.spotName)
        if (c) { s.lng = c.lng; s.lat = c.lat }
      }))
      plan.value = { ...plan.value }
    }).catch(() => {})
  }
})
</script>

<style scoped>
.plan-detail {
  min-height: 100vh;
  padding-top: 72px;
  max-width: 1200px;
  margin: 0 auto;
  padding-left: 24px;
  padding-right: 24px;
}

.plan-detail__header {
  padding: 24px 32px;
  margin-bottom: 24px;
}

.plan-detail__header h1 {
  font-size: 28px;
  font-weight: 700;
  color: #4a3f6b;
  margin-bottom: 8px;
}

.plan-detail__meta {
  display: flex;
  gap: 16px;
  align-items: center;
  font-size: 14px;
  color: #6a5f8c;
}

.plan-detail__status {
  padding: 4px 12px;
  border-radius: 20px;
  font-size: 12px;
  font-weight: 600;
}

.plan-detail__status--completed { background: rgba(72,199,142,0.2); color: #257953; }
.plan-detail__status--draft { background: rgba(168,200,232,0.2); color: #3d5a80; }
.plan-detail__status--in_progress { background: rgba(255,184,77,0.2); color: #946c34; }
.plan-detail__status--failed { background: rgba(241,70,104,0.2); color: #c0392b; }

.plan-detail__layout {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 24px;
  padding-bottom: 40px;
}

@media (max-width: 768px) {
  .plan-detail__layout { grid-template-columns: 1fr; }
}

.plan-detail__map {
  min-height: 500px;
}

.plan-detail__map-placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  min-height: 400px;
  color: rgba(74,63,107,0.3);
  gap: 12px;
}

.plan-detail__map-placeholder p { font-size: 18px; }
.plan-detail__map-placeholder span { font-size: 14px; }

.plan-detail__loading, .plan-detail__empty {
  display: flex;
  flex-direction: column;
  gap: 24px;
  max-width: 600px;
  margin: 80px auto;
}

.plan-detail__empty {
  align-items: center;
  color: rgba(74,63,107,0.3);
}

.plan-detail__empty p { font-size: 18px; margin-top: 12px; }
</style>
