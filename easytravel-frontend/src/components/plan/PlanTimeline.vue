<template>
  <div class="timeline">
    <div class="timeline__tabs">
      <button
        v-for="day in days"
        :key="day.dayIndex"
        :class="['timeline__tab', { 'timeline__tab--active': activeDay === day.dayIndex }]"
        @click="activeDay = day.dayIndex"
      >
        {{ day.dateLabel }}
        <span v-if="day.theme" class="timeline__tab-theme">{{ day.theme }}</span>
      </button>
    </div>

    <div class="timeline__content">
      <Transition name="fade" mode="out-in">
        <div :key="activeDay" class="timeline__day">
          <div v-if="!currentDaySpots || currentDaySpots.length === 0" class="timeline__empty">
            <MapPin :size="24" />
            <p>暂无景点安排</p>
          </div>
          <RouteCard
            v-for="(spot, index) in currentDaySpots"
            :key="index"
            :spot="spot"
            :index="index + 1"
            :pitfalls="pitfalls"
            @locate="(lng, lat) => emit('locateSpot', lng, lat)"
          />
        </div>
      </Transition>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { MapPin } from 'lucide-vue-next'
import RouteCard from './RouteCard.vue'
import type { DayPlan } from '@/types/plan'

const props = defineProps<{ days: DayPlan[]; pitfalls?: Array<{ spot_name: string; warning: string; tip: string; severity: string }> }>()
const emit = defineEmits<{ locateSpot: [lng: number, lat: number] }>()

const activeDay = ref(1)

const currentDaySpots = computed(() => {
  const day = props.days.find(d => d.dayIndex === activeDay.value)
  return day?.spots || []
})
</script>

<style scoped>
.timeline__tabs {
  display: flex;
  gap: 8px;
  margin-bottom: 20px;
  flex-wrap: wrap;
}

.timeline__tab {
  padding: 10px 20px;
  border: 1px solid rgba(0,0,0,0.08);
  border-radius: var(--radius-md);
  background: #f5f6f9;
  cursor: pointer;
  font-size: 14px;
  color: #5a4f7c;
  transition: all 0.2s;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
}

.timeline__tab--active {
  background: linear-gradient(135deg, rgba(240,196,208,0.35), rgba(168,200,232,0.35));
  border-color: var(--color-mist-blue);
  font-weight: 600;
}

.timeline__tab-theme {
  font-size: 11px;
  font-weight: 400;
  opacity: 0.7;
}

.timeline__content {
  min-height: 200px;
}

.timeline__empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 48px;
  color: rgba(0,0,0,0.25);
}

.fade-enter-active, .fade-leave-active { transition: opacity 0.2s ease; }
.fade-enter-from, .fade-leave-to { opacity: 0; }
</style>
