<template>
  <div class="history">
    <GlassNav>
      <router-link to="/create">
        <GlassButton variant="primary">
          <Plus :size="18" />
          新建规划
        </GlassButton>
      </router-link>
    </GlassNav>

    <div class="history__container">
      <h1 class="history__title">历史规划</h1>

      <div v-if="loading" class="history__grid">
        <SkeletonCard v-for="i in 3" :key="i" />
      </div>

      <div v-else-if="plans.length === 0" class="history__empty">
        <Compass :size="64" stroke-width="1" />
        <p>暂无历史规划</p>
        <router-link to="/create">
          <GlassButton variant="primary">开始规划</GlassButton>
        </router-link>
      </div>

      <div v-else class="history__grid">
        <div
          v-for="plan in plans"
          :key="plan.planId"
          class="history__card glass-panel"
          @click="$router.push(`/plan/${plan.planId}`)"
        >
          <div class="history__card-header">
            <h2>{{ plan.destination }}</h2>
            <span
              class="history__status"
              :class="`history__status--${plan.status?.toLowerCase()}`"
            >{{ plan.statusLabel || plan.status }}</span>
          </div>
          <div class="history__card-meta">
            <span>{{ plan.days }}天行程</span>
            <span v-if="plan.dayPlans?.length">{{ plan.dayPlans.length }}天已规划</span>
          </div>
          <div v-if="plan.tags?.length" class="history__card-tags">
            <span v-for="tag in plan.tags" :key="tag" class="history__tag">{{ tag }}</span>
          </div>
          <div class="history__card-time">
            {{ plan.createdAt ? new Date(plan.createdAt).toLocaleDateString('zh-CN') : '' }}
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { Plus, Compass } from 'lucide-vue-next'
import GlassNav from '@/components/common/GlassNav.vue'
import GlassButton from '@/components/common/GlassButton.vue'
import SkeletonCard from '@/components/common/SkeletonCard.vue'
import { listHistory } from '@/api/plan'
import type { PlanTask } from '@/types/plan'

const plans = ref<PlanTask[]>([])
const loading = ref(true)

onMounted(async () => {
  try {
    const { data } = await listHistory()
    plans.value = (data as any).data || []
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.history {
  min-height: 100vh;
  padding-top: 72px;
}

.history__container {
  max-width: 900px;
  margin: 0 auto;
  padding: 32px 24px;
}

.history__title {
  font-size: 28px;
  font-weight: 700;
  color: #4a3f6b;
  margin-bottom: 24px;
}

.history__grid {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.history__card {
  padding: 20px 24px;
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;
}

.history__card:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 30px rgba(0,0,0,0.08);
}

.history__card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.history__card-header h2 {
  font-size: 18px;
  font-weight: 600;
  color: #4a3f6b;
}

.history__status {
  padding: 3px 10px;
  border-radius: 20px;
  font-size: 12px;
  font-weight: 600;
}

.history__status--completed { background: rgba(72,199,142,0.15); color: #257953; }
.history__status--draft { background: rgba(168,200,232,0.2); color: #3d5a80; }
.history__status--in_progress { background: rgba(255,184,77,0.2); color: #946c34; }
.history__status--failed { background: rgba(241,70,104,0.2); color: #c0392b; }

.history__card-meta {
  font-size: 13px;
  color: #6a5f8c;
  display: flex;
  gap: 16px;
  margin-bottom: 8px;
}

.history__card-tags {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.history__tag {
  padding: 2px 8px;
  border-radius: 12px;
  font-size: 11px;
  background: rgba(168,200,232,0.15);
  color: #3d5a80;
}

.history__card-time {
  font-size: 12px;
  color: rgba(0,0,0,0.3);
  margin-top: 8px;
}

.history__empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
  padding: 80px 24px;
  color: rgba(74,63,107,0.3);
}

.history__empty p {
  font-size: 18px;
}
</style>
