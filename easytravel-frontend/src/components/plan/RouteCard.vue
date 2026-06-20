<template>
  <div class="route-card" @click="handleClick">
    <div class="route-card__index">{{ index }}</div>
    <div class="route-card__body">
      <h4 class="route-card__name">{{ spot.spotName }}</h4>
      <div class="route-card__meta">
        <span v-if="spot.startTime" class="route-card__time">
          <Clock :size="14" />
          {{ spot.startTime }} - {{ spot.endTime }}
        </span>
        <span v-if="spot.ticketPrice" class="route-card__ticket">
          <Ticket :size="14" />
          {{ spot.ticketPrice }}
        </span>
        <span v-if="spot.crowdLevel" class="route-card__crowd">
          <Users :size="14" />
          {{ spot.crowdLevel }}
        </span>
      </div>
      <p v-if="spot.notes" class="route-card__notes">{{ spot.notes }}</p>
      <div v-if="spotPitfall" class="route-card__pitfall">
        <AlertTriangle :size="14" />
        <span class="route-card__pitfall-warning">{{ spotPitfall.warning }}</span>
        <span class="route-card__pitfall-tip">{{ spotPitfall.tip }}</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Clock, Ticket, Users, AlertTriangle } from 'lucide-vue-next'
import type { RouteNode } from '@/types/plan'

const props = defineProps<{
  spot: RouteNode
  index: number
  pitfalls?: Array<{ spot_name: string; warning: string; tip: string; severity: string }>
}>()

const emit = defineEmits<{ locate: [lng: number, lat: number] }>()

function handleClick() {
  if (props.spot.lng && props.spot.lat) {
    emit('locate', props.spot.lng, props.spot.lat)
  }
}

const spotPitfall = computed(() => {
  if (!props.pitfalls || props.pitfalls.length === 0) return null
  return props.pitfalls.find(p => p.spot_name === props.spot.spotName) || null
})
</script>

<style scoped>
.route-card {
  display: flex;
  gap: 16px;
  padding: 16px;
  margin-bottom: 12px;
  background: #fafbfc;
  border-radius: var(--radius-md);
  border: 1px solid rgba(0,0,0,0.06);
  transition: all 0.2s;
  cursor: pointer;
}

.route-card:hover {
  background: #f5f6f9;
  border-color: rgba(0,0,0,0.1);
}

.route-card__index {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: linear-gradient(135deg, var(--color-sakura-pink), var(--color-mist-blue));
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 14px;
  color: #fff;
  flex-shrink: 0;
  margin-top: 2px;
}

.route-card__name {
  font-size: 16px;
  font-weight: 600;
  color: #4a3f6b;
  margin-bottom: 8px;
}

.route-card__meta {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
  margin-bottom: 6px;
}

.route-card__meta span {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 13px;
  color: #6a5f8c;
}

.route-card__notes {
  font-size: 13px;
  color: #7a6f9c;
  line-height: 1.5;
  margin-top: 4px;
}

.route-card__pitfall {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  margin-top: 8px;
  padding: 8px 12px;
  background: rgba(245,158,11,0.08);
  border-radius: var(--radius-sm);
  font-size: 12px;
  color: #b45309;
}

.route-card__pitfall-warning {
  font-weight: 600;
  flex-shrink: 0;
}

.route-card__pitfall-tip {
  opacity: 0.8;
}
</style>
